'use client';
import { useState } from 'react';

export default function SubmitForm() {
  const [message, setMessage] = useState('');
  const [accepted, setAccepted] = useState('');
  const [sending, setSending] = useState(false);
  async function send(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setMessage(''); setAccepted(''); setSending(true);
    const form = event.currentTarget;
    const data = new FormData();
    for (const file of Array.from((form.elements.namedItem('files') as HTMLInputElement).files || [])) data.append('files', file, file.name);
    data.set('urgent', String((form.elements.namedItem('urgent') as HTMLInputElement).checked));
    try {
      const response = await fetch('/api/submit', { method: 'POST', body: data });
      const result = await response.json();
      if (response.ok) setAccepted(`รับชุดงานแล้ว (ชุด ${result.batchId})`);
      else setMessage(`${result.error || 'ส่งงานไม่สำเร็จ'}${response.status === 429 ? ` · ลองใหม่ใน ${response.headers.get('Retry-After')} วินาที` : ''}`);
      if (response.ok) form.reset();
    } catch { setMessage('ส่งงานไม่สำเร็จ กรุณาลองใหม่'); }
    finally { setSending(false); }
  }
  return <form onSubmit={send} className="submit-form">
    <label htmlFor="files">ภาพสเมียร์เลือด (JPG, JPEG หรือ PNG; ไม่เกิน 5 MiB ต่อไฟล์)</label>
    <input id="files" name="files" type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" multiple data-testid="submit-files" />
    <label className="urgent-label"><input name="urgent" type="checkbox" data-testid="submit-urgent" /> ส่งด่วน (สูงสุด 5 ภาพ)</label>
    <button type="submit" disabled={sending} data-testid="submit-send">{sending ? 'กำลังส่ง…' : 'ส่งชุดภาพ'}</button>
    <p role="alert" data-testid="submit-error">{message}</p>
    <p role="status">{accepted}</p>
  </form>;
}
