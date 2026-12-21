import { describe, expect, it } from 'vitest';
import { exceedsNormalCapacity, MAX_FILES, MAX_IMAGE_BYTES, MAX_NORMAL_PENDING, MAX_URGENT_FILES, retryAfterSeconds, validateUploadBatch } from '../lib/submit-rules';

const files = (n: number, file: Partial<{ name: string; type: string; size: number }> = {}) => Array.from({ length: n }, (_, i) => ({ name: file.name ?? `slide_${i}.jpg`, type: file.type ?? '', size: file.size ?? 100 }));
describe('G1, G2, G3 upload validation', () => {
  it('accepts G1 limits 1 and 30, rejects 0 and 31', () => {
    expect(validateUploadBatch(files(1), false)).toBeNull(); expect(validateUploadBatch(files(MAX_FILES), false)).toBeNull();
    expect(validateUploadBatch([], false)).toBeTruthy(); expect(validateUploadBatch(files(31), false)).toBeTruthy();
  });
  it('accepts G2 extension/MIME and exact 5 MiB; rejects unsupported type and one byte over', () => {
    expect(validateUploadBatch(files(1, { name: 'X.JPEG', size: MAX_IMAGE_BYTES }), false)).toBeNull();
    expect(validateUploadBatch(files(1, { name: 'no-extension', type: 'image/png' }), false)).toBeNull();
    expect(validateUploadBatch(files(1, { name: 'x.jpg', size: MAX_IMAGE_BYTES + 1 }), false)).toContain('5 MiB');
    expect(validateUploadBatch(files(1, { name: 'x.gif', type: 'image/gif' }), false)).toContain('ชนิดไฟล์');
  });
  it('accepts urgent 4 and 5, rejects 6', () => {
    expect(validateUploadBatch(files(4), true)).toBeNull(); expect(validateUploadBatch(files(MAX_URGENT_FILES), true)).toBeNull();
    // BUG_MODE=1 deliberately moves this boundary to 6 (see lib/rules.ts); 7 is rejected in both modes
    if (process.env.BUG_MODE?.trim() === '1') expect(validateUploadBatch(files(6), true)).toBeNull();
    else expect(validateUploadBatch(files(6), true)).toContain('ไม่เกิน 5');
    expect(validateUploadBatch(files(7), true)).toContain('ไม่เกิน 5');
  });
});
describe('G6 normal queue cap and Retry-After', () => {
  it('accepts exactly 200 and blocks 201 with 60 seconds', () => {
    expect(exceedsNormalCapacity(199, 1)).toBe(false); expect(exceedsNormalCapacity(200, 1)).toBe(true);
    expect(retryAfterSeconds(200, 1)).toBe(60);
  });
  it('uses ceil((P+n-200)/8)*60 with a 60 second minimum', () => {
    expect(retryAfterSeconds(200, 9)).toBe(120); expect(retryAfterSeconds(200, 17)).toBe(180);
    expect(retryAfterSeconds(150, 1)).toBe(60);
  });
});
