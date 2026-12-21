import { LOCK_SUBMIT, type Db } from '@/lib/db';
import { exceedsNormalCapacity, retryAfterSeconds } from '@/lib/submit-rules';

export type SubmitFile = { name: string; bytes: Uint8Array };
export type SubmitResult = { id: number } | { retry: number };

/** DESIGN §6.1 steps 2–4: one transaction holding pg_advisory_xact_lock(42) so concurrent batches cannot both pass G6. */
export async function insertBatch(db: Db, user: { id: number; unit: string }, urgent: boolean, files: SubmitFile[]): Promise<SubmitResult> {
  return db.tx(async q => {
    await q.query('SELECT pg_advisory_xact_lock($1)', [LOCK_SUBMIT]);
    if (!urgent) {
      const { rows } = await q.query<{ n: number }>("SELECT count(*)::int AS n FROM items WHERE urgent=false AND status IN ('QUEUED','PROCESSING')");
      const pending = rows[0].n;
      // Returning (not throwing) commits an empty transaction: nothing was written, same effect as ROLLBACK.
      if (exceedsNormalCapacity(pending, files.length)) return { retry: retryAfterSeconds(pending, files.length) };
    }
    const batch = await q.query<{ id: number }>('INSERT INTO batches(user_id,unit,urgent,n_items) VALUES($1,$2,$3,$4) RETURNING id', [user.id, user.unit, urgent, files.length]);
    const batchId = batch.rows[0].id;
    for (const file of files) {
      await q.query('INSERT INTO items(batch_id,unit,urgent,filename,image) VALUES($1,$2,$3,$4,$5)', [batchId, user.unit, urgent, file.name, file.bytes]);
    }
    return { id: batchId };
  });
}
