import { acceptsUrgentBatch } from './rules';
export const MAX_FILES = 30;
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024;
export const MAX_URGENT_FILES = 5; // documented limit (G3); the enforced value lives in lib/rules.ts
export const MAX_NORMAL_PENDING = 200;

export type UploadCandidate = { name: string; type: string; size: number };
export function validateUploadBatch(files: UploadCandidate[], urgent: boolean): string | null {
  if (files.length < 1 || files.length > MAX_FILES) return 'เลือกไฟล์ 1–30 ไฟล์';
  if (urgent && !acceptsUrgentBatch(files.length)) return 'งานด่วนส่งได้ไม่เกิน 5 ไฟล์';
  for (const file of files) {
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!['jpg', 'jpeg', 'png'].includes(ext || '') && !['image/jpeg', 'image/png'].includes(file.type.toLowerCase())) return `ชนิดไฟล์ไม่รองรับ: ${file.name}`;
    if (file.size > MAX_IMAGE_BYTES) return `ไฟล์ต้องมีขนาดไม่เกิน 5 MiB: ${file.name}`;
  }
  return null;
}
export function retryAfterSeconds(pending: number, incoming: number): number {
  return Math.max(60, Math.ceil((pending + incoming - MAX_NORMAL_PENDING) / 8) * 60);
}
export function exceedsNormalCapacity(pending: number, incoming: number): boolean {
  return pending + incoming > MAX_NORMAL_PENDING;
}
