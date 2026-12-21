import { chromium } from 'playwright';
import fs from 'node:fs/promises';
import path from 'node:path';

export const baseURL = process.env.BASE_URL || 'http://127.0.0.1:3430';
const fixtureDir = new URL('../fixtures/real', import.meta.url).pathname;  // independent of the current working directory
export const fixture = (name) => path.join(fixtureDir, name);
export const emit = (step, input, observed) => console.log(JSON.stringify({ step, input, observed }));

export async function session(username = 'staff1') {
  if (!process.env.WEB_PASSWORD) throw new Error('WEB_PASSWORD environment variable is required');
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto(`${baseURL}/login`);
  await page.getByTestId('login-username').fill(username);
  await page.getByTestId('login-password').fill(process.env.WEB_PASSWORD);
  await page.getByTestId('login-submit').click();
  await page.waitForLoadState('domcontentloaded');
  return { browser, context, page };
}

export async function upload(page, files, urgent = false) {
  if (!new URL(page.url()).pathname.startsWith('/submit')) await page.goto(`${baseURL}/submit`);
  await page.goto(`${baseURL}/submit`);
  if (files.length) {
    await page.getByTestId('submit-files').setInputFiles(await Promise.all(files.map(async (f) => ({
      name: f.name,
      mimeType: f.name.endsWith('.png') ? 'image/png' : f.name.endsWith('.txt') ? 'text/plain' : f.name.endsWith('.gif') ? 'image/gif' : 'image/jpeg',
      buffer: f.buffer ?? await fs.readFile(f.path ?? fixture(f.name)),
    }))));
  }
  if (urgent) await page.getByTestId('submit-urgent').check();
  const responsePromise = page.waitForResponse((r) => r.request().method() === 'POST' && new URL(r.url()).pathname === '/api/submit').catch(() => null);
  await page.getByTestId('submit-send').click();
  const response = await responsePromise;
  const error = await page.getByTestId('submit-error').innerText().catch(() => '');
  return { status: response?.status() ?? null, retryAfter: response?.headers()['retry-after'] ?? null, error, url: page.url() };
}

export async function rows(page) {
  await page.goto(`${baseURL}/results`);
  return page.getByTestId('result-row').evaluateAll((els) => els.map((e) => Object.fromEntries(
    ['item','unit','urgent','status','original-status','seq','attempts','upstream','request-id'].map((k) => [k, e.getAttribute(`data-${k}`)])
  )));
}

export async function testApi(page, endpoint, body) {
  if (!process.env.TEST_KEY) throw new Error('TEST_KEY environment variable is required for Charter B test API calls');
  const res = await page.request.post(`${baseURL}/api/test/${endpoint}`, {
    headers: { 'X-Test-Key': process.env.TEST_KEY },
    data: body,
  });
  return { status: res.status(), body: await res.text() };
}
