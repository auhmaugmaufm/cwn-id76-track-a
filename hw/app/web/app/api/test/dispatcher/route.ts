import { NextResponse } from 'next/server';
import db from '@/lib/db';
export const runtime = 'nodejs';
export async function POST(request: Request) {
  if (process.env.ENABLE_TEST_API !== '1' || request.headers.get('X-Test-Key') !== (process.env.TEST_KEY || 'hw-test-key')) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  let body: { paused?: unknown };
  try { body = await request.json(); } catch { return NextResponse.json({ error: 'invalid body' }, { status: 400 }); }
  if (typeof body.paused !== 'boolean') return NextResponse.json({ error: 'paused must be boolean' }, { status: 400 });
  await db.query('UPDATE dispatcher_state SET paused=$1 WHERE id=1', [body.paused]);
  return NextResponse.json({ paused: body.paused });
}
