import { NextResponse } from 'next/server';
import db from '@/lib/db';
import { validateUploadBatch } from '@/lib/submit-rules';
import { insertBatch } from '@/lib/submit';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

export async function POST(request: Request) {
  let form: FormData;
  try { form = await request.formData(); } catch { return NextResponse.json({ error: 'อ่านชุดไฟล์ไม่สำเร็จ' }, { status: 400 }); }
  const files = form.getAll('files').filter((entry): entry is File => entry instanceof File);
  const urgent = form.get('urgent') === 'true';
  const error = validateUploadBatch(files, urgent);
  if (error) return NextResponse.json({ error }, { status: 400 });

  const cookie = request.headers.get('cookie') || '';
  const token = cookie.split(';').map(v => v.trim()).find(v => v.startsWith('bloodcount_session='))?.slice('bloodcount_session='.length);
  if (!token) return NextResponse.json({ error: 'กรุณาเข้าสู่ระบบใหม่' }, { status: 401 });
  const { readSession } = await import('@/lib/auth');
  let user;
  try { user = readSession(decodeURIComponent(token)); } catch { user = null; }
  if (!user || user.role !== 'staff' || !user.unit) return NextResponse.json({ error: 'ไม่มีสิทธิ์ส่งงาน' }, { status: 403 });

  // Read bytes before opening the DB transaction (the advisory lock is held only for the count + INSERTs).
  const payloads = await Promise.all(files.map(async file => ({ name: file.name, bytes: Buffer.from(await file.arrayBuffer()) })));
  const result = await insertBatch(db, { id: user.id, unit: user.unit }, urgent, payloads);
  if ('retry' in result) return NextResponse.json({ error: 'คิวปกติเต็ม กรุณาลองใหม่ภายหลัง' }, { status: 429, headers: { 'Retry-After': String(result.retry) } });
  return NextResponse.json({ batchId: result.id }, { status: 201 });
}
