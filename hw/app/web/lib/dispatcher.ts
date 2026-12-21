import defaultDb, { LOCK_CLAIM, type Db, type Queryable } from '@/lib/db';
import { classifyAnswer } from '@/lib/rules';
import { selectNext } from '@/lib/selection';
import { answerFromDetect, type Answer } from '@/lib/answer';

export type Claimed = { id: number; seq: number; attempts: number; filename: string; image: Uint8Array };
type Candidate = { id: number; urgent: boolean; created_at: Date; next_try_at: Date | null };
const wait = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));
let started = false;

/** DESIGN §6.2: one transaction holding pg_advisory_xact_lock(43); G4 decision; row taken with FOR UPDATE SKIP LOCKED. */
export async function claimOne(db: Db = defaultDb): Promise<Claimed | null> {
  return db.tx(async q => {
    await q.query('SELECT pg_advisory_xact_lock($1)', [LOCK_CLAIM]);
    const state = (await q.query<{ paused: boolean; urgent_streak: number; next_seq: number; now: Date }>(
      'SELECT paused,urgent_streak,next_seq,now() AS now FROM dispatcher_state WHERE id=1 FOR UPDATE')).rows[0];
    if (!state || state.paused) return null;
    // Candidates without image bytes: only the chosen item's bytes are read (a full queue can hold ~1 GB of images).
    const rows = (await q.query<Candidate>("SELECT id,urgent,created_at,next_try_at FROM items WHERE status='QUEUED'")).rows;
    const decision = selectNext(rows.map(r => ({ id: r.id, urgent: r.urgent, createdAt: r.created_at.toISOString(), nextTryAt: r.next_try_at ? r.next_try_at.toISOString() : null })),
      state.urgent_streak, state.now.toISOString());
    if (!decision.item) return null;
    const picked = (await q.query<{ id: number; seq: number | null; attempts: number; filename: string; image: Uint8Array }>(
      "SELECT id,seq,attempts,filename,image FROM items WHERE id=$1 AND status='QUEUED' FOR UPDATE SKIP LOCKED", [decision.item.id])).rows[0];
    if (!picked) return null;
    const seq = picked.seq ?? state.next_seq;
    const nextSeq = picked.seq === null ? state.next_seq + 1 : state.next_seq;
    await q.query("UPDATE items SET status='PROCESSING',attempts=attempts+1,seq=$2 WHERE id=$1", [picked.id, seq]);
    await q.query('UPDATE dispatcher_state SET urgent_streak=$1,next_seq=$2 WHERE id=1', [decision.urgentStreak, nextSeq]);
    return { id: picked.id, seq, attempts: picked.attempts + 1, filename: picked.filename, image: picked.image };
  });
}

/** DESIGN §6.4: "a, b" = earlier addresses failed, the last one answered. */
export async function recordUpstreams(db: Queryable, header: string | null, ok: boolean): Promise<void> {
  if (!header) return;
  const addresses = header.split(',').map(s => s.trim()).filter(Boolean);
  for (const [i, address] of addresses.entries()) {
    const answered = ok && i === addresses.length - 1;
    await db.query(`INSERT INTO upstream_stats(upstream,count_ok,last_ok_at,last_fail_at,last_failed)
      VALUES($1, $2, CASE WHEN $3 THEN now() END, CASE WHEN $3 THEN NULL ELSE now() END, NOT $3)
      ON CONFLICT (upstream) DO UPDATE SET count_ok=upstream_stats.count_ok+excluded.count_ok,
      last_ok_at=COALESCE(excluded.last_ok_at,upstream_stats.last_ok_at), last_fail_at=COALESCE(excluded.last_fail_at,upstream_stats.last_fail_at), last_failed=excluded.last_failed`,
    [address, answered ? 1 : 0, answered]);
  }
}

export async function completeItem(db: Queryable, id: number, answer: Answer, raw: string, upstream: string | null, requestId: string | null): Promise<void> {
  const status = classifyAnswer(answer);
  await db.query("UPDATE items SET status=$2,original_status=$2,rbc=$3,wbc=$4,plt=$5,raw=$6::jsonb,upstream=$7,request_id=$8,last_error=NULL,next_try_at=NULL,finished_at=now() WHERE id=$1 AND status='PROCESSING'",
    [id, status, answer.rbc, answer.wbc, answer.plt, raw, upstream, requestId]);
}

/** DESIGN §6.3 (G5): attempts < 3 → QUEUED with next_try_at = now + 1s (seq kept) · attempts = 3 → ERROR. */
export async function failItem(db: Queryable, id: number, message: string, upstream: string | null = null, requestId: string | null = null): Promise<void> {
  // data-upstream / data-request-id = headers of the latest response (DESIGN §7 part 4); keep previous values when no response.
  await db.query(`UPDATE items SET upstream=COALESCE($2,upstream), request_id=COALESCE($3,request_id),
    status=CASE WHEN attempts>=3 THEN 'ERROR' ELSE 'QUEUED' END,
    original_status=CASE WHEN attempts>=3 THEN 'ERROR' ELSE original_status END,
    next_try_at=CASE WHEN attempts>=3 THEN NULL ELSE now() + interval '1 second' END,
    last_error=$4, finished_at=CASE WHEN attempts>=3 THEN now() ELSE NULL END
    WHERE id=$1 AND status='PROCESSING'`, [id, upstream, requestId, message.slice(0, 500)]);
}

async function processOne(db: Db, item: Claimed) {
  let upstream: string | null = null;
  let requestId: string | null = null;
  let outcome: { answer: Answer; raw: string } | { error: string };
  try {
    const body = new FormData();
    body.append('file', new Blob([Uint8Array.from(item.image).buffer]), item.filename);
    const response = await fetch(`${process.env.AI_BASE_URL || 'http://nginx:8080'}/v1/detect`, {
      method: 'POST', body, signal: AbortSignal.timeout(60_000),
      headers: { Authorization: `Bearer ${process.env.AI_API_KEY || ''}`, 'X-Attempt': String(item.attempts) },
    });
    upstream = response.headers.get('X-Upstream') || null;
    requestId = response.headers.get('X-Request-Id') || null;
    const raw = await response.text();
    let answer: Answer | null = null;
    if (response.status === 200) {
      try { answer = answerFromDetect(JSON.parse(raw)); } catch { /* invalid JSON is a failed attempt */ }
    }
    outcome = answer ? { answer, raw } : { error: response.status === 200 ? 'bad_json' : `http_${response.status}` };
  } catch (error) {
    outcome = { error: error instanceof Error ? error.message : 'request failed' };
  }
  await recordUpstreams(db, upstream, 'answer' in outcome);
  if ('answer' in outcome) await completeItem(db, item.id, outcome.answer, outcome.raw, upstream, requestId);
  else await failItem(db, item.id, outcome.error, upstream, requestId);
}

async function worker(db: Db) {
  while (true) {
    let item: Claimed | null = null;
    try {
      item = await claimOne(db);
      if (!item) { await wait(200); continue; }
      await processOne(db, item);
    } catch (error) {
      // An unexpected DB error must not end this worker for the lifetime of the server.
      console.error('dispatcher worker error', error);
      if (item) await failItem(db, item.id, 'dispatcher_error').catch(() => undefined);
      await wait(1000);
    }
  }
}

export function startDispatcher(db: Db = defaultDb) {
  if (started) return;
  started = true;
  for (let i = 0; i < 8; i++) void worker(db);
}
