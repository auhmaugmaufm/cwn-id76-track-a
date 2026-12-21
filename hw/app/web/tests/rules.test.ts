import { afterEach, describe, expect, it, vi } from 'vitest';

const rows: Array<[string, number, number, number, string]> = [
  ['TC-R1-1', 11, 1, 1, 'OK'], ['TC-R1-2', 11, 2, 1, 'WARN'],
  ['TC-R1-3', 11, 3, 1, 'ALERT'], ['TC-R1-4', 11, 4, 1, 'ALERT'],
  ['TC-R2-1', 11, 1, 3, 'OK'], ['TC-R2-2', 11, 1, 4, 'WARN'],
  ['TC-R2-3', 11, 1, 5, 'WARN'], ['TC-R3-1', 4, 1, 1, 'ALERT'],
  ['TC-R3-2', 5, 1, 1, 'WARN'], ['TC-R3-3', 6, 1, 1, 'WARN'],
  ['TC-R3-4', 7, 1, 1, 'WARN'], ['TC-R3-5', 8, 1, 1, 'OK'],
  ['TC-R3-6', 9, 1, 1, 'OK'], ['TC-R4-1', 0, 0, 0, 'INVALID'],
  ['TC-R4-2', 0, 1, 0, 'ALERT'], ['TC-R4-3', 37, 1, 1, 'OK'],
  ['TC-R4-4', 38, 1, 1, 'OK'], ['TC-R4-5', 39, 1, 1, 'INVALID'],
  ['เพิ่ม', 0, 1, 1, 'ALERT'], ['TC-PRI-1', 39, 3, 0, 'INVALID'],
  ['G7-alert-over-warn', 6, 3, 1, 'ALERT'],
  ['G7-alert-over-warn-2', 11, 3, 4, 'ALERT'],
  ['TC-MOCK-1', 12, 1, 1, 'OK'],
];

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
});

describe.each([0, 1])('rules with BUG_MODE=%i', (mode) => {
  it('evaluates every case in TEST-DATA.md section 2', async () => {
    vi.stubEnv('BUG_MODE', String(mode));
    vi.resetModules();
    const { classifyAnswer } = await import('../lib/rules');
    for (const [name, rbc, wbc, plt, expected] of rows) {
      const actualExpected = mode === 1 && (name === 'TC-R1-3' || name === 'TC-R3-5' || name.startsWith('G7-'))
        ? 'WARN'
        : expected;
      expect(classifyAnswer({ rbc, wbc, plt }), name).toBe(actualExpected);
    }
  });

  it('applies the urgent batch limit at its boundary', async () => {
    vi.stubEnv('BUG_MODE', String(mode));
    vi.resetModules();
    const { acceptsUrgentBatch, MAX_URGENT_BATCH } = await import('../lib/rules');
    expect(acceptsUrgentBatch(5)).toBe(true);
    expect(acceptsUrgentBatch(6)).toBe(mode === 1);
    expect(acceptsUrgentBatch(7)).toBe(false);
    expect(MAX_URGENT_BATCH).toBe(5 + mode);
  });
});
