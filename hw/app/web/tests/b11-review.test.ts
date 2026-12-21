// B11 code review: regression tests for the fixes and edge values listed in hw/test/CODE-REVIEW-B11.md
import { pgliteDb } from './helpers/pglite';
import { describe, expect, it } from 'vitest';
import { answerFromDetect } from '../lib/answer';
import { applyOverride, reasonLength } from '../lib/override';
import { exceedsNormalCapacity, MAX_IMAGE_BYTES, retryAfterSeconds, validateUploadBatch } from '../lib/submit-rules';

const files = (n: number, f: Partial<{ name: string; type: string; size: number }> = {}) =>
  Array.from({ length: n }, (_, i) => ({ name: f.name ?? `slide_${i}.jpg`, type: f.type ?? '', size: f.size ?? 100 }));

describe('H1 upload body limit (FR-02 ≥ 160 MB through middleware)', () => {
  it('raises middlewareClientMaxBodySize to at least 160 MB', async () => {
    const configPath: string = '../next.config.mjs';
    const nextConfig: unknown = (await import(configPath)).default;
    const v = String((nextConfig as { experimental?: { middlewareClientMaxBodySize?: string } }).experimental?.middlewareClientMaxBodySize);
    expect(v).toMatch(/^\d+mb$/);
    expect(parseInt(v, 10)).toBeGreaterThanOrEqual(160);
  });
});

describe('H2 answer counts only boxes with conf ≥ conf_threshold (DESIGN §5.3)', () => {
  it('filters per class at the threshold (equal counts)', () => {
    const boxes = [
      { cls: 'RBC', conf: 0.25, xyxy: [0, 0, 1, 1] }, { cls: 'RBC', conf: 0.2499, xyxy: [0, 0, 1, 1] }, { cls: 'RBC', conf: 0.9, xyxy: [0, 0, 1, 1] },
      { cls: 'WBC', conf: 0.1, xyxy: [0, 0, 1, 1] }, { cls: 'WBC', conf: 0.3, xyxy: [0, 0, 1, 1] },
      { cls: 'Platelets', conf: 0.1822, xyxy: [0, 0, 1, 1] },
    ];
    expect(answerFromDetect({ boxes, conf_threshold: 0.25, imgsz: 640 })).toEqual({ rbc: 2, wbc: 1, plt: 0 });
  });
  it('mock payload (conf 0.9, threshold 0.25) counts every box', () => {
    const boxes = [...Array(11)].map(() => ({ cls: 'RBC', conf: 0.9 })).concat([{ cls: 'WBC', conf: 0.9 }, { cls: 'Platelets', conf: 0.9 }]);
    expect(answerFromDetect({ boxes, conf_threshold: 0.25, imgsz: 640 })).toEqual({ rbc: 11, wbc: 1, plt: 1 });
  });
  it('rejects payloads that are not a detect response', () => {
    for (const p of [null, {}, { boxes: [] }, { boxes: 'x', conf_threshold: 0.25 }, { conf_threshold: 0.25 }]) expect(answerFromDetect(p)).toBeNull();
    expect(answerFromDetect({ boxes: [], conf_threshold: 0.25 })).toEqual({ rbc: 0, wbc: 0, plt: 0 });
  });
});

describe('H3 G8 length is counted after trimming leading/trailing whitespace', () => {
  it('padding does not count', () => {
    expect(reasonLength('  แก้ผลด่วน  ')).toBe(9);
    expect(reasonLength(' abcdefghij\n')).toBe(10);
  });
  it('rejects a 9-character reason padded with spaces; accepts padded 10 and stores trimmed text', async () => {
    const db = await pgliteDb();
    await db.exec("INSERT INTO users(id,username,password_hash,role,unit) VALUES(1,'staff1','x','staff','U1'),(2,'reviewer1','x','reviewer',NULL)");
    await db.exec("INSERT INTO batches(id,user_id,unit,urgent,n_items) VALUES(1,1,'U1',false,1)");
    const id = (await db.query<{ id: number }>("INSERT INTO items(batch_id,unit,urgent,filename,image,status,original_status) VALUES(1,'U1',false,'a.jpg','\\x00','OK','OK') RETURNING id")).rows[0].id;
    expect(await applyOverride(db, id, 2, 'WARN', '   แก้ผลด่วน   ')).toMatchObject({ ok: false, status: 400 });
    expect(await applyOverride(db, id, 2, 'WARN', '  แก้ผลด่วนจ  ')).toMatchObject({ ok: true });
    expect((await db.query('SELECT reason FROM overrides')).rows[0]).toEqual({ reason: 'แก้ผลด่วนจ' });
    await db.close();
  });
});

describe('Edge values from REQUIREMENTS/TEST-DATA not covered before', () => {
  it('G1: 2 and 29 accepted', () => {
    expect(validateUploadBatch(files(2), false)).toBeNull();
    expect(validateUploadBatch(files(29), false)).toBeNull();
  });
  it('G2: 5,242,879 bytes accepted; .png accepted; .txt rejected (no content check)', () => {
    expect(validateUploadBatch(files(1, { size: MAX_IMAGE_BYTES - 1 }), false)).toBeNull();
    expect(validateUploadBatch(files(1, { name: 'r11_w1_p1.png' }), false)).toBeNull();
    expect(validateUploadBatch(files(1, { name: 'note.txt', type: 'text/plain' }), false)).toContain('ชนิดไฟล์');
    expect(validateUploadBatch([{ name: 'a.jpg', type: '', size: 10 }, { name: 'size_5242881.jpg', type: '', size: MAX_IMAGE_BYTES + 1 }], false)).toBeTruthy();
  });
  it('G6: P+n = 199 and 200 accepted, 201 rejected; Retry-After group edges 8 → 60, 9 → 120, 17 → 180', () => {
    expect(exceedsNormalCapacity(198, 1)).toBe(false);
    expect(exceedsNormalCapacity(199, 1)).toBe(false);
    expect(exceedsNormalCapacity(200, 1)).toBe(true);
    expect(retryAfterSeconds(200, 8)).toBe(60);
    expect(retryAfterSeconds(200, 9)).toBe(120);
    expect(retryAfterSeconds(200, 16)).toBe(120);
    expect(retryAfterSeconds(200, 17)).toBe(180);
  });
});
