import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';
import db from '@/lib/db';
import { readSession, canAccess, SESSION_COOKIE } from '@/lib/auth';
import OverrideButton from './override-dialog';

export const dynamic = 'force-dynamic';
type Row = { id: number; filename: string; unit: string; urgent: boolean; status: string; original_status: string | null; seq: number | null; attempts: number; upstream: string | null; request_id: string | null; rbc: number | null; wbc: number | null; plt: number | null };

export default async function ResultsPage() {
  const user = readSession((await cookies()).get(SESSION_COOKIE)?.value);
  if (!user) redirect('/login');
  const unit = user.role === 'staff' ? user.unit : null;
  const { rows } = await db.query<Row>(`SELECT id,filename,unit,urgent,status,original_status,seq,attempts,upstream,request_id,rbc,wbc,plt FROM items ${unit ? 'WHERE unit = $1' : ''} ORDER BY id DESC`, unit ? [unit] : []);
  const canOverride = canAccess(user, 'override', 'write');
  return <main><h1>ผลการตรวจ</h1><table><tbody>{rows.map(r => (
    <tr key={r.id} data-testid="result-row" data-item={r.filename} data-unit={r.unit} data-urgent={r.urgent ? 'true' : 'false'}
      data-status={r.status} data-original-status={r.original_status ?? ''} data-seq={r.seq ?? ''} data-attempts={r.attempts}
      data-upstream={r.upstream ?? ''} data-request-id={r.request_id ?? ''}>
      <td>{r.filename}</td><td>{r.unit}</td><td>{r.urgent ? 'ด่วน' : 'ปกติ'}</td><td>{r.status}</td><td>RBC {r.rbc ?? '–'} · WBC {r.wbc ?? '–'} · PLT {r.plt ?? '–'}</td>
      <td>{canOverride && ['OK', 'WARN', 'ALERT', 'INVALID'].includes(r.status) ? <OverrideButton itemId={r.id} current={r.status} /> : null}</td>
    </tr>))}</tbody></table></main>;
}
