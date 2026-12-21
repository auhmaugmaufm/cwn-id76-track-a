/**
 * Smoke spec V1–V17 (DESIGN.md §7 ส่วนที่ 5 · "สิ่งที่ชุดทดสอบของผู้สอนตรวจ")
 * ข้อมูลทดสอบตาม docs/TEST-DATA.md · ต้องมีเว็บรันจริง (docker compose up -d --build)
 *
 * ตัวแปรแวดล้อม
 *   BASE_URL        เว็บหลัก (ค่าเริ่ม http://127.0.0.1:3430)  → ใน playwright.config.ts
 *   TEST_KEY        ค่า X-Test-Key (ค่าเริ่ม hw-test-key)
 *   NGINX_LOG       path ของ nginx_access.log (ค่าเริ่ม ../app/logs/nginx_access.log) · V15 ข้ามการตรวจ log ถ้าไม่มีไฟล์
 *   COMPOSE_DIR     โฟลเดอร์ docker-compose.yml (ค่าเริ่ม ../app) · V16 ใช้ `docker compose stop mock-ai-1`
 *   SKIP_DOCKER=1   ข้าม V16
 *   BUG_BASE_URL    เว็บอีก instance ที่ BUG_MODE=1 · ไม่ตั้ง → V17 ถูกข้าม
 *
 * ทุก V1–V14 รัน 2 รอบ: ภาพ JPG จริง (real) และไฟล์ชื่อเดียวกันที่เนื้อเป็นไบต์สุ่ม (fake) · ผลต้องเหมือนกัน
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

// ───────────────────────── ค่าคงที่ ─────────────────────────
const BASE = process.env.BASE_URL || 'http://127.0.0.1:3430';
const TEST_KEY = process.env.TEST_KEY || 'hw-test-key';
const PASSWORD = 'Hw-test-pass';
const STUDENT_TAG = 'hw-76a-vul8gd';
const FIXTURES = path.resolve(__dirname, '..', 'fixtures');
const NGINX_LOG = process.env.NGINX_LOG || path.resolve(__dirname, '..', '..', 'app', 'logs', 'nginx_access.log');
const COMPOSE_DIR = process.env.COMPOSE_DIR || path.resolve(__dirname, '..', '..', 'app');
const MAX_BYTES = 5 * 1024 * 1024; // 5,242,880
const FINAL = ['OK', 'WARN', 'ALERT', 'INVALID', 'ERROR'];

type Variant = 'real' | 'fake';
type Upload = { name: string; mimeType: string; buffer: Buffer };
type Row = { item: string; unit: string; urgent: string; status: string; originalStatus: string; seq: string; attempts: string; upstream: string; requestId: string };

// ───────────────────────── ไฟล์ทดสอบ ─────────────────────────
function mimeOf(name: string): string {
  const ext = path.extname(name).toLowerCase();
  if (ext === '.jpg' || ext === '.jpeg') return 'image/jpeg';
  if (ext === '.png') return 'image/png';
  if (ext === '.gif') return 'image/gif';
  return 'text/plain';
}

/** ไบต์ของไฟล์ชื่อ `name` ในชุด `variant` · ใช้ไฟล์ที่ make_fixtures.py สร้างถ้ามี ไม่มีก็ใช้ slide.jpg ของชุดเดียวกัน (mock ดูแค่ชื่อไฟล์) */
function bytesOf(variant: Variant, name: string, size?: number): Buffer {
  let buf: Buffer;
  const exact = path.join(FIXTURES, variant, name);
  const base = path.join(FIXTURES, variant, 'slide.jpg');
  if (fs.existsSync(exact)) buf = fs.readFileSync(exact);
  else if (fs.existsSync(base)) buf = fs.readFileSync(base);
  else throw new Error(`ไม่พบ fixtures ใน ${FIXTURES}/${variant} · รัน: python3 fixtures/make_fixtures.py`);
  if (size !== undefined) {
    // ขนาดตรงตามต้องการ: real → เติม 0 หลัง EOI · fake → ไบต์สุ่มจนครบ
    if (buf.length > size) buf = buf.subarray(0, size);
    else if (buf.length < size) {
      const pad = variant === 'real' ? Buffer.alloc(size - buf.length) : randomBytes(size - buf.length);
      buf = Buffer.concat([buf, pad]);
    }
  }
  return buf;
}

function randomBytes(n: number): Buffer {
  const b = Buffer.alloc(n);
  let x = 0x9e3779b9;
  for (let i = 0; i < n; i++) { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; x |= 0; b[i] = x & 0xff; }
  return b;
}

function up(variant: Variant, names: string[]): Upload[] {
  return names.map(name => ({ name, mimeType: mimeOf(name), buffer: bytesOf(variant, name) }));
}
function seq(prefix: string, n: number, ext = 'jpg'): string[] {
  return Array.from({ length: n }, (_, i) => `${prefix}${i + 1}.${ext}`);
}

// ───────────────────────── Test API ─────────────────────────
async function testApi(base: string, p: string, body?: unknown): Promise<void> {
  const res = await fetch(`${base}${p}`, {
    method: 'POST',
    headers: { 'X-Test-Key': TEST_KEY, 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  expect(res.status, `POST ${p}`).toBe(200);
}
const reset = (base = BASE) => testApi(base, '/api/test/reset');
const pause = (paused: boolean, base = BASE) => testApi(base, '/api/test/dispatcher', { paused });

// ───────────────────────── UI helpers ─────────────────────────
async function login(browser: Browser, username: string, base = BASE, password = PASSWORD): Promise<Page> {
  const ctx = await browser.newContext({ baseURL: base });
  const page = await ctx.newPage();
  await page.goto('/login');
  await page.getByTestId('login-username').fill(username);
  await page.getByTestId('login-password').fill(password);
  await page.getByTestId('login-submit').click();
  await page.waitForURL(u => !u.pathname.startsWith('/login'));
  return page;
}

/** ส่งชุดผ่านหน้า /submit · คืน status ของ POST /api/submit */
async function submitUi(page: Page, files: Upload[], urgent = false): Promise<{ status: number; retryAfter: string | null; error: string }> {
  await page.goto('/submit');
  if (files.length) await page.getByTestId('submit-files').setInputFiles(files);
  const box = page.getByTestId('submit-urgent');
  if (urgent) await box.check(); else if (await box.isChecked()) await box.uncheck();
  const respPromise = page.waitForResponse(r => r.url().includes('/api/submit') && r.request().method() === 'POST', { timeout: 120_000 });
  await page.getByTestId('submit-send').click();
  let status = 0; let retryAfter: string | null = null;
  try {
    const r = await respPromise; status = r.status(); retryAfter = r.headers()['retry-after'] ?? null;
  } catch { /* ไม่มีคำขอ (เช่น 0 ไฟล์ แล้วฝั่งหน้าเว็บดักเอง) */ }
  await page.waitForTimeout(300);
  const error = ((await page.getByTestId('submit-error').textContent()) || '').trim();
  return { status, retryAfter, error };
}

/** ส่งชุดตรงที่ API ด้วย fetch ในหน้า (ใช้ cookie ของผู้ใช้ · เร็วกว่าผ่านฟอร์มเมื่อต้องส่งหลายชุด) */
async function submitApi(page: Page, names: string[], urgent = false): Promise<{ status: number; retryAfter: string | null }> {
  return page.evaluate(async ({ names, urgent }) => {
    const fd = new FormData();
    for (const n of names) fd.append('files', new File([new Uint8Array([0xff, 0xd8, 0xff, 0xd9])], n, { type: 'image/jpeg' }), n);
    fd.set('urgent', String(urgent));
    const r = await fetch('/api/submit', { method: 'POST', body: fd });
    return { status: r.status, retryAfter: r.headers.get('Retry-After') };
  }, { names, urgent });
}

async function rows(page: Page): Promise<Row[]> {
  await page.goto('/results');
  return page.getByTestId('result-row').evaluateAll(els => els.map(e => {
    const d = (e as HTMLElement).dataset;
    return { item: d.item ?? '', unit: d.unit ?? '', urgent: d.urgent ?? '', status: d.status ?? '', originalStatus: d.originalStatus ?? '', seq: d.seq ?? '', attempts: d.attempts ?? '', upstream: d.upstream ?? '', requestId: d.requestId ?? '' };
  }));
}

/** รอจนมี ≥ n แถวที่ได้สถานะสุดท้าย แล้วคืนทุกแถว */
async function waitFinal(page: Page, n: number, timeout = 90_000): Promise<Row[]> {
  let last: Row[] = [];
  await expect.poll(async () => { last = await rows(page); return last.filter(r => FINAL.includes(r.status)).length; }, { timeout, intervals: [1000] }).toBeGreaterThanOrEqual(n);
  return last;
}

const statusMap = (rs: Row[]) => Object.fromEntries(rs.map(r => [r.item, r.status]));

async function expectStatuses(page: Page, variant: Variant, table: Record<string, string>) {
  const names = Object.keys(table);
  const files = up(variant, names.map(n => `${n}.jpg`));
  const res = await submitUi(page, files);
  expect(res.status, res.error).toBe(201);
  const got = statusMap(await waitFinal(page, names.length));
  for (const n of names) expect(got[`${n}.jpg`], n).toBe(table[n]);
}

// ───────────────────────── V1–V14 (ทั้ง real / fake) ─────────────────────────
for (const variant of ['real', 'fake'] as Variant[]) {
  test.describe(`[${variant}]`, () => {
    test.describe.configure({ mode: 'serial' });
    test.beforeEach(async () => { await reset(); });

    test('V1 health · ล็อกอิน 4 บัญชี · รหัสผิด · slide.jpg → OK', async ({ browser, request }) => {
      const h = await request.get('/api/health');
      expect(h.status()).toBe(200);
      expect(await h.json()).toEqual({ status: 'ok' });

      for (const u of ['staff1', 'staff2', 'reviewer1', 'admin1']) {
        const p = await login(browser, u);
        await expect(p.getByTestId('build-stamp')).toContainText(STUDENT_TAG);
        await expect(p.getByTestId('build-stamp')).toContainText('mock');
        await p.context().close();
      }

      const bad = await browser.newContext({ baseURL: BASE });
      const bp = await bad.newPage();
      await bp.goto('/login');
      await bp.getByTestId('login-username').fill('staff1');
      await bp.getByTestId('login-password').fill('wrong-password');
      await bp.getByTestId('login-submit').click();
      await expect(bp.getByTestId('login-error')).not.toBeEmpty();
      expect(new URL(bp.url()).pathname).toMatch(/^\/login/);
      await bad.close();

      const s = await login(browser, 'staff1');
      const res = await submitUi(s, up(variant, ['slide.jpg']));
      expect(res.status, res.error).toBe(201);
      const got = await waitFinal(s, 1);
      expect(got[0]).toMatchObject({ item: 'slide.jpg', status: 'OK', unit: 'U1' });
      await s.context().close();
    });

    test('V2 R1 ที่ค่าขอบ (WBC ≥ 2 → WARN · ≥ 3 → ALERT)', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await expectStatuses(s, variant, { r11_w1_p1: 'OK', r11_w2_p1: 'WARN', r11_w3_p1: 'ALERT', r11_w4_p1: 'ALERT' });
    });

    test('V3 R2 ที่ค่าขอบ (PLT ≥ 4 → WARN)', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await expectStatuses(s, variant, { r11_w1_p3: 'OK', r11_w1_p4: 'WARN', r11_w1_p5: 'WARN' });
    });

    test('V4 R3 ที่ค่าขอบ (RBC ≤ 4 → ALERT · 5–7 → WARN · ≥ 8 → OK)', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await expectStatuses(s, variant, { r4_w1_p1: 'ALERT', r5_w1_p1: 'WARN', r6_w1_p1: 'WARN', r7_w1_p1: 'WARN', r8_w1_p1: 'OK', r9_w1_p1: 'OK' });
    });

    test('V5 R4 ที่ค่าขอบ (T ≥ 41 → INVALID) และลำดับ R4 เหนือ R1', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await expectStatuses(s, variant, {
        r0_w0_p0: 'INVALID', r0_w1_p0: 'ALERT', r0_w1_p1: 'ALERT',
        r37_w1_p1: 'OK', r38_w1_p1: 'OK', r39_w1_p1: 'INVALID', r39_w3_p0: 'INVALID',
      });
    });

    test('V6 G7 ใช้ความรุนแรงสูงสุดเมื่อหลายกติกาเข้า', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await expectStatuses(s, variant, { r6_w3_p1: 'ALERT', r11_w3_p4: 'ALERT' });
    });

    test('V7 G1 (1–30 ไฟล์) · G2 (ชนิด/ขนาด) ตรวจก่อนแตะ DB', async ({ browser }) => {
      const s = await login(browser, 'staff1');

      // G1: 0 ไฟล์ → ปฏิเสธ
      let r = await submitUi(s, []);
      expect(r.error, 'ส่ง 0 ไฟล์ต้องมีข้อความใน submit-error').not.toBe('');
      expect(await rows(s)).toHaveLength(0);

      // G1: 31 ไฟล์ → ปฏิเสธทั้งชุด
      r = await submitUi(s, up(variant, seq('slide_', 31)));
      expect(r.status).toBe(400);
      expect(r.error).not.toBe('');
      expect(await rows(s)).toHaveLength(0);

      // G2: ไฟล์ 5,242,881 ไบต์ + ภาพถูก 3 ภาพ → ปฏิเสธทั้งชุด ไม่มีแถวใดเข้า
      const over: Upload = { name: 'size_5242881.jpg', mimeType: 'image/jpeg', buffer: bytesOf(variant, 'size_5242881.jpg', MAX_BYTES + 1) };
      r = await submitUi(s, [...up(variant, ['slide_a.jpg', 'slide_b.jpg', 'slide_c.jpg']), over]);
      expect(r.status).toBe(400);
      expect(r.error).not.toBe('');
      expect(await rows(s)).toHaveLength(0);

      // G2: note.txt และ anim.gif → ปฏิเสธ
      for (const f of ['note.txt', 'anim.gif']) {
        r = await submitUi(s, up(variant, [f]));
        expect(r.status, f).toBe(400);
        expect(r.error, f).not.toBe('');
      }
      expect(await rows(s)).toHaveLength(0);

      // G2: 5,242,880 ไบต์ พอดี → รับ (เนื้อไฟล์จริง/สุ่ม ผลเหมือนกัน)
      const exact: Upload = { name: 'size_5242880.jpg', mimeType: 'image/jpeg', buffer: bytesOf(variant, 'size_5242880.jpg', MAX_BYTES) };
      expect(exact.buffer.length).toBe(MAX_BYTES);
      r = await submitUi(s, [exact]);
      expect(r.status, r.error).toBe(201);

      // G1: 30 ไฟล์ → รับ 30 แถว (รวมแถว size_5242880 ที่รับไปแล้วเป็น 31)
      r = await submitUi(s, up(variant, seq('slide_', 30)));
      expect(r.status, r.error).toBe(201);
      expect(await rows(s)).toHaveLength(31);

      // G2 (TC-G2-4): ชื่อ r11_w3_p1.jpg เนื้อจริงหรือสุ่ม → ALERT เหมือนกัน
      r = await submitUi(s, up(variant, ['r11_w3_p1.jpg']));
      expect(r.status, r.error).toBe(201);
      const got = await waitFinal(s, 32);
      expect(statusMap(got)['r11_w3_p1.jpg']).toBe('ALERT');
    });

    test('V8 G3 ด่วน ≤ 5 ไฟล์ · data-urgent', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await pause(true);
      for (const n of [4, 5]) {
        const r = await submitUi(s, up(variant, seq(`urg${n}_`, n)), true);
        expect(r.status, `ด่วน ${n}`).toBe(201);
      }
      let rs = await rows(s);
      expect(rs).toHaveLength(9);
      expect(rs.every(x => x.urgent === 'true')).toBe(true);

      const r6 = await submitUi(s, up(variant, seq('urg6_', 6)), true);
      expect(r6.status).toBe(400);
      expect(r6.error).not.toBe('');
      rs = await rows(s);
      expect(rs).toHaveLength(9); // ปฏิเสธทั้งชุด
      await pause(false);
    });

    test('V9 G4 ด่วนต่อเนื่องไม่เกิน 4 ขณะมีปกติรอ (หยุด → ส่ง → เปิด)', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await pause(true);
      expect((await submitUi(s, up(variant, seq('n_', 10)))).status).toBe(201);
      expect((await submitUi(s, up(variant, seq('u_a', 5)), true)).status).toBe(201);
      expect((await submitUi(s, up(variant, seq('u_b', 5)), true)).status).toBe(201);
      await pause(false);

      const all = await waitFinal(s, 20);
      const order = all.filter(r => r.seq !== '').sort((a, b) => Number(a.seq) - Number(b.seq));
      expect(order.map(r => Number(r.seq))).toEqual(Array.from({ length: 20 }, (_, i) => i + 1));
      const pattern = order.map(r => (r.urgent === 'true' ? 'U' : 'N')).join('');
      // ด่วน 4 · ปกติ 1 · ด่วน 4 · ปกติ 1 · ด่วน 2 · ปกติที่เหลือ
      expect(pattern).toBe('UUUUNUUUUNUUNNNNNNNN');

      // TC-G4-2: ด่วนอย่างเดียว 5 ไฟล์ → ติดกัน 5
      await reset();
      await pause(true);
      expect((await submitUi(s, up(variant, seq('only_u', 5)), true)).status).toBe(201);
      await pause(false);
      const only = (await waitFinal(s, 5)).sort((a, b) => Number(a.seq) - Number(b.seq));
      expect(only.map(r => r.seq)).toEqual(['1', '2', '3', '4', '5']);
    });

    test('V10 G5 ลองซ้ำ: fail2 → OK (3 ครั้ง) · poison → ERROR (3 ครั้ง)', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      const res = await submitUi(s, up(variant, ['r11_w1_p1_fail2.jpg', 'r11_w1_p1_poison.jpg', 'slide.jpg']));
      expect(res.status, res.error).toBe(201);
      const by = Object.fromEntries((await waitFinal(s, 3, 60_000)).map(r => [r.item, r]));
      expect(by['r11_w1_p1_fail2.jpg']).toMatchObject({ status: 'OK', attempts: '3' });
      expect(by['r11_w1_p1_poison.jpg']).toMatchObject({ status: 'ERROR', originalStatus: 'ERROR', attempts: '3' });
      expect(by['slide.jpg']).toMatchObject({ status: 'OK', attempts: '1' });
    });

    test('V11 G6 ค้าง 200 ปกติรับ · 201 → 429 Retry-After · ด่วนยังรับ', async ({ browser }) => {
      const s = await login(browser, 'staff1');
      await pause(true);
      // 30×6 + 19 = 199 ค้าง
      for (let b = 0; b < 6; b++) expect((await submitApi(s, seq(`f${b}_`, 30))).status, `ชุด ${b}`).toBe(201);
      expect((await submitApi(s, seq('f6_', 19))).status).toBe(201);

      // P + n = 200 → รับ
      expect((await submitApi(s, ['edge200.jpg'])).status).toBe(201);
      const before = (await rows(s)).length;
      expect(before).toBe(200);

      // P + n = 201 → 429 + Retry-After: 60 + submit-error (ผ่านฟอร์ม) · ไม่บันทึกแถว
      const ui = await submitUi(s, up(variant, ['over201.jpg']));
      expect(ui.status).toBe(429);
      expect(ui.retryAfter).toBe('60');
      expect(ui.error).not.toBe('');
      expect((await rows(s)).length).toBe(200);

      // TC-G6-4: เกิน 9 รายการ → 120 · 17 รายการ → 180
      expect(await submitApi(s, seq('x9_', 9))).toMatchObject({ status: 429, retryAfter: '120' });
      expect(await submitApi(s, seq('x17_', 17))).toMatchObject({ status: 429, retryAfter: '180' });
      expect((await rows(s)).length).toBe(200);

      // ชุดด่วนไม่นับ → รับ
      expect((await submitApi(s, ['urgent_ok.jpg'], true)).status).toBe(201);
      expect((await rows(s)).length).toBe(201);
      await pause(false);
    });

    test('V12 G8 เหตุผลแก้ผล ≥ 10 code points · original-status คงเดิม', async ({ browser }) => {
      const staff = await login(browser, 'staff1');
      const names = ['r11_w3_p1_a.jpg', 'r11_w3_p1_b.jpg', 'r11_w3_p1_c.jpg', 'r11_w3_p1_d.jpg'];
      expect((await submitUi(staff, up(variant, names))).status).toBe(201);
      await waitFinal(staff, 4);

      const rev = await login(browser, 'reviewer1');
      await rev.goto('/results');
      const rowOf = (n: string) => rev.locator(`[data-testid="result-row"][data-item="${n}"]`);
      const tryOverride = async (name: string, status: string, reason: string) => {
        await rowOf(name).getByTestId('override-open').click();
        await rev.getByTestId('override-status').selectOption(status);
        await rev.getByTestId('override-reason').fill(reason);
        await rev.getByTestId('override-submit').click();
      };
      const expectRejected = async () => { await expect(rev.getByTestId('override-error')).not.toBeEmpty(); };
      const expectAccepted = async (name: string, status: string) => {
        await expect.poll(async () => { await rev.reload(); return rowOf(name).getAttribute('data-status'); }, { timeout: 20_000 }).toBe(status);
        await expect(rowOf(name)).toHaveAttribute('data-original-status', 'ALERT');
      };

      // 9 code points → ปฏิเสธ (ไทยและละติน) · สถานะไม่เปลี่ยน
      await tryOverride(names[0], 'OK', 'แก้ผลด่วน'); await expectRejected();
      await rev.reload();
      await tryOverride(names[0], 'OK', 'abcdefghi'); await expectRejected();
      await rev.reload();
      await expect(rowOf(names[0])).toHaveAttribute('data-status', 'ALERT');

      // 10 → รับ
      await tryOverride(names[0], 'OK', 'แก้ผลด่วนจ'); await expectAccepted(names[0], 'OK');
      await tryOverride(names[1], 'WARN', 'abcdefghij'); await expectAccepted(names[1], 'WARN');
      // 11 → รับ
      await tryOverride(names[2], 'OK', 'แก้ผลด่วนจร'); await expectAccepted(names[2], 'OK');
      await tryOverride(names[3], 'OK', 'abcdefghijk'); await expectAccepted(names[3], 'OK');

      // ผู้ส่งงานไม่มีปุ่มแก้ผล
      await staff.goto('/results');
      await expect(staff.getByTestId('override-open')).toHaveCount(0);
    });

    test('V13 G9 G10 G11 รายงาน: ok_rate · ธงแดง · NA · CSV', async ({ browser }) => {
      const s1 = await login(browser, 'staff1');
      const s2 = await login(browser, 'staff2');
      const rev = await login(browser, 'reviewer1');

      // U1: OK 7 + WARN 3
      const u1 = [...seq('ok_', 7), ...seq('r11_w2_p1_', 3)];
      expect((await submitUi(s1, up(variant, u1))).status).toBe(201);
      // U2: INVALID 2
      expect((await submitUi(s2, up(variant, ['r39_w1_p1_a.jpg', 'r39_w1_p1_b.jpg']))).status).toBe(201);
      await waitFinal(s1, 10);
      await waitFinal(s2, 2);

      const rowOf = (p: Page, unit: string) => p.locator(`[data-testid="report-row"][data-unit="${unit}"]`);
      await rev.goto('/report');
      await expect(rev.getByTestId('report-date')).toBeVisible();
      await expect(rowOf(rev, 'U1')).toHaveAttribute('data-total', '10');
      await expect(rowOf(rev, 'U1')).toHaveAttribute('data-ok-rate', '70.0');
      await expect(rowOf(rev, 'U1')).toHaveAttribute('data-alert', 'none');
      await expect(rowOf(rev, 'U2')).toHaveAttribute('data-ok-rate', 'NA');
      await expect(rowOf(rev, 'U2')).toHaveAttribute('data-alert', 'none');
      await expect(rowOf(rev, 'U2')).toHaveAttribute('data-n-invalid', '2');

      // แก้ OK 1 รายการเป็น WARN → 60.0 · red
      await rev.goto('/results');
      await rev.locator('[data-testid="result-row"][data-item="ok_1.jpg"]').getByTestId('override-open').click();
      await rev.getByTestId('override-status').selectOption('WARN');
      await rev.getByTestId('override-reason').fill('แก้ผลเพื่อทดสอบรายงาน');
      await rev.getByTestId('override-submit').click();
      await expect.poll(async () => { await rev.goto('/report'); return rowOf(rev, 'U1').getAttribute('data-ok-rate'); }, { timeout: 20_000 }).toBe('60.0');
      await expect(rowOf(rev, 'U1')).toHaveAttribute('data-alert', 'red');
      await expect(rowOf(rev, 'U1')).toHaveAttribute('data-n-ok', '6');
      await expect(rowOf(rev, 'U1')).toHaveAttribute('data-n-warn', '4');

      // CSV: หัวตรงสเปก · ตัวเลขตรง report-row
      const [dl] = await Promise.all([rev.waitForEvent('download'), rev.getByTestId('report-export-csv').click()]);
      const csv = fs.readFileSync((await dl.path())!, 'utf8').replace(/^﻿/, '').trim().split(/\r?\n/);
      expect(csv[0]).toBe('date,unit,total,ok,warn,alert,invalid,error,ok_rate');
      const H = csv[0].split(',');
      for (const unit of ['U1', 'U2']) {
        const line = csv.slice(1).map(l => l.split(',')).find(c => c[H.indexOf('unit')] === unit);
        expect(line, `CSV ไม่มีแถว ${unit}`).toBeDefined();
        const r = rowOf(rev, unit);
        const attr = async (k: string) => (await r.getAttribute(k))!;
        expect(line![H.indexOf('total')]).toBe(await attr('data-total'));
        expect(line![H.indexOf('ok')]).toBe(await attr('data-n-ok'));
        expect(line![H.indexOf('warn')]).toBe(await attr('data-n-warn'));
        expect(line![H.indexOf('alert')]).toBe(await attr('data-n-alert'));
        expect(line![H.indexOf('invalid')]).toBe(await attr('data-n-invalid'));
        expect(line![H.indexOf('error')]).toBe(await attr('data-n-error'));
        expect(line![H.indexOf('ok_rate')]).toBe(await attr('data-ok-rate'));
      }
    });

    test('V14 G12 สิทธิ์: staff2 ไม่เห็น U1 · admin1 ส่ง/แก้ผลไม่ได้ · staff1 เปิด /telemetry ไม่ได้', async ({ browser }) => {
      const s1 = await login(browser, 'staff1');
      const s2 = await login(browser, 'staff2');
      const adm = await login(browser, 'admin1');
      expect((await submitUi(s1, up(variant, ['slide_u1.jpg']))).status).toBe(201);
      expect((await submitUi(s2, up(variant, ['slide_u2.jpg']))).status).toBe(201);
      await waitFinal(s1, 1);
      await waitFinal(s2, 1);

      const seen = await rows(s2);
      expect(seen.map(r => r.item)).toEqual(['slide_u2.jpg']);
      expect(seen.every(r => r.unit === 'U2')).toBe(true);

      const post = await adm.request.post('/api/submit', {
        multipart: { files: { name: 'slide.jpg', mimeType: 'image/jpeg', buffer: bytesOf(variant, 'slide.jpg') }, urgent: 'false' },
      });
      expect(post.status()).toBe(403);
      const ov = await adm.request.post('/api/items/1/override', { data: { status: 'OK', reason: 'ทดสอบสิทธิ์ผู้ดูแล' } });
      expect(ov.status()).toBe(403);

      const resp = await s1.goto('/telemetry');
      const denied = new URL(s1.url()).pathname.startsWith('/login') || resp?.status() === 403;
      expect(denied, `staff1 ต้องเปิด /telemetry ไม่ได้ (url=${s1.url()} status=${resp?.status()})`).toBe(true);

      await adm.goto('/telemetry');
      await expect(adm.getByTestId('telemetry-pending')).toBeVisible();
    });
  });
}

// ───────────────────────── V15–V17 (รอบเดียว · ภาพจริง) ─────────────────────────
test.describe('V15–V17', () => {
  test.describe.configure({ mode: 'serial' });

  test('V15 least_conn: 30 รายการ → upstream-row 2 แถว count > 0 · log มี 2 upstream', async ({ browser }) => {
    await reset();
    const s = await login(browser, 'staff1');
    const res = await submitUi(s, up('real', seq('slide_', 30)));
    expect(res.status, res.error).toBe(201);
    const t0 = Date.now();
    const done = await waitFinal(s, 30, 60_000);
    expect(Date.now() - t0, 'ชุด 30 ต้องเสร็จภายใน 60 วินาที').toBeLessThan(60_000);
    expect(done.filter(r => r.status === 'ERROR')).toHaveLength(0);

    const adm = await login(browser, 'admin1');
    await adm.goto('/telemetry');
    const ups = adm.getByTestId('upstream-row');
    await expect(ups).toHaveCount(2);
    let total = 0;
    for (let i = 0; i < 2; i++) {
      const c = Number(await ups.nth(i).getAttribute('data-count'));
      expect(c).toBeGreaterThan(0);
      total += c;
    }
    expect(total).toBeGreaterThanOrEqual(30);
    const addrs = await ups.evaluateAll(els => els.map(e => (e as HTMLElement).dataset.upstream));
    expect(new Set(addrs).size).toBe(2);

    if (fs.existsSync(NGINX_LOG)) {
      // log_format hw: $request_id|$msec|$upstream_addr|... · นับ upstream_addr ที่ต่างกันของ /v1/detect
      const set = new Set(fs.readFileSync(NGINX_LOG, 'utf8').split('\n')
        .map(l => l.split('|')).filter(c => c.length >= 9 && c[7] === '/v1/detect' && c[5] === '200')
        .map(c => c[2].split(',').pop()!.trim()));
      expect(set.size, `upstream ใน ${NGINX_LOG}`).toBeGreaterThanOrEqual(2);
    } else {
      test.info().annotations.push({ type: 'note', description: `ไม่พบ ${NGINX_LOG} · ข้ามการตรวจ log` });
    }
  });

  test('V16 failover: stop mock-ai-1 → 20 รายการไม่มี ERROR', async ({ browser }) => {
    test.skip(process.env.SKIP_DOCKER === '1', 'SKIP_DOCKER=1');
    test.setTimeout(240_000);
    await reset();
    const compose = (...a: string[]) => execFileSync('docker', ['compose', ...a], { cwd: COMPOSE_DIR, stdio: 'pipe' });
    compose('stop', 'mock-ai-1');
    try {
      await new Promise(r => setTimeout(r, 10_000));
      const s = await login(browser, 'staff1');
      const res = await submitUi(s, up('real', seq('slide_', 20)));
      expect(res.status, res.error).toBe(201);
      const done = await waitFinal(s, 20, 120_000);
      expect(done.filter(r => r.status === 'ERROR')).toHaveLength(0);
      expect(done.filter(r => r.status === 'OK')).toHaveLength(20);
    } finally {
      compose('start', 'mock-ai-1');
    }
  });

  test('V17 BUG_MODE=1: ตรวจพบกติกาที่ผิด ≥ 3 ข้อ (ต้องตั้ง BUG_BASE_URL)', async ({ browser }) => {
    const bug = process.env.BUG_BASE_URL;
    test.skip(!bug, 'ไม่ตั้ง BUG_BASE_URL (เว็บ instance ที่ BUG_MODE=1)');
    test.setTimeout(300_000);
    const base = bug!;
    await reset(base);
    const s = await login(browser, 'staff1', base);
    const rev = await login(browser, 'reviewer1', base);
    const failed: string[] = [];
    const check = async (rule: string, fn: () => Promise<boolean>) => {
      let ok = false; try { ok = await fn(); } catch { ok = false; }
      if (!ok) failed.push(rule);
    };
    const fin = async (page: Page, n: number) => {
      const end = Date.now() + 60_000; let rs: Row[] = [];
      while (Date.now() < end) { rs = await rows(page); if (rs.filter(r => FINAL.includes(r.status)).length >= n) break; await page.waitForTimeout(1000); }
      return rs;
    };

    // กติกาสถานะ R1–R4 / G7 (ส่งชุดเดียว)
    const table: Record<string, string> = {
      r11_w1_p1: 'OK', r11_w2_p1: 'WARN', r11_w3_p1: 'ALERT', r11_w1_p3: 'OK', r11_w1_p4: 'WARN',
      r4_w1_p1: 'ALERT', r5_w1_p1: 'WARN', r7_w1_p1: 'WARN', r8_w1_p1: 'OK',
      r38_w1_p1: 'OK', r39_w1_p1: 'INVALID', r39_w3_p0: 'INVALID', r6_w3_p1: 'ALERT', r11_w3_p4: 'ALERT',
    };
    await submitUi(s, up('real', Object.keys(table).map(n => `${n}.jpg`)));
    const got = statusMap(await fin(s, Object.keys(table).length));
    const rulesOf: Record<string, string[]> = {
      R1: ['r11_w2_p1', 'r11_w3_p1'], R2: ['r11_w1_p3', 'r11_w1_p4'], R3: ['r4_w1_p1', 'r5_w1_p1', 'r7_w1_p1', 'r8_w1_p1'],
      R4: ['r38_w1_p1', 'r39_w1_p1', 'r39_w3_p0'], G7: ['r6_w3_p1', 'r11_w3_p4'],
    };
    for (const [rule, ns] of Object.entries(rulesOf)) await check(rule, async () => ns.every(n => got[`${n}.jpg`] === table[n]));

    await check('G1', async () => (await submitUi(s, up('real', seq('g1_', 31)))).status === 400);
    await check('G3', async () => (await submitUi(s, up('real', seq('g3_', 6)), true)).status === 400);
    await check('G2', async () => {
      const big: Upload = { name: 'size_5242881.jpg', mimeType: 'image/jpeg', buffer: bytesOf('real', 'size_5242881.jpg', MAX_BYTES + 1) };
      return (await submitUi(s, [big])).status === 400;
    });
    await check('G8', async () => {
      await rev.goto('/results');
      const row = rev.locator('[data-testid="result-row"][data-item="r11_w3_p1.jpg"]');
      await row.getByTestId('override-open').click();
      await rev.getByTestId('override-status').selectOption('OK');
      await rev.getByTestId('override-reason').fill('abcdefghi');
      await rev.getByTestId('override-submit').click();
      await expect(rev.getByTestId('override-error')).not.toBeEmpty({ timeout: 5000 });
      return true;
    });
    await check('G12', async () => {
      const s2 = await login(browser, 'staff2', base);
      return !(await rows(s2)).some(r => r.unit === 'U1');
    });

    test.info().annotations.push({ type: 'bug-mode-failed-rules', description: failed.join(',') });
    expect(failed.length, `กติกาที่ตรวจพบว่าผิด: ${failed.join(', ')}`).toBeGreaterThanOrEqual(3);
  });
});
