import { session, upload, rows, fixture, emit, testApi } from './common.mjs';

const { browser, page } = await session();
try {
  emit('reset', {}, await testApi(page, 'reset', {}));
  emit('pause-dispatcher', { paused: true }, await testApi(page, 'dispatcher', { paused: true }));
  const normal = Array.from({ length: 10 }, (_, i) => ({ name: `n_${i}.jpg`, path: fixture('slide.jpg') }));
  const ua = Array.from({ length: 5 }, (_, i) => ({ name: `u_a${i}.jpg`, path: fixture('slide.jpg') }));
  const ub = Array.from({ length: 5 }, (_, i) => ({ name: `u_b${i}.jpg`, path: fixture('slide.jpg') }));
  for (const [step, files, urgent] of [['G4-normal-10', normal, false], ['G4-urgent-a-5', ua, true], ['G4-urgent-b-5', ub, true]]) emit(step, { count: files.length, urgent }, await upload(page, files, urgent));
  emit('resume-dispatcher', { paused: false }, await testApi(page, 'dispatcher', { paused: false }));
  await page.waitForTimeout(12000);
  emit('G4-sequences', {}, await rows(page));
  emit('reset-for-retry', {}, await testApi(page, 'reset', {}));
  const retryFiles = ['r11_w1_p1_fail2.jpg', 'r11_w1_p1_poison.jpg', 'slide.jpg'].map((name) => ({ name }));
  emit('G5-submit', { files: retryFiles.map((x) => x.name) }, await upload(page, retryFiles));
  await page.waitForTimeout(12000);
  emit('G5-results', {}, await rows(page));
  emit('reset-for-capacity', {}, await testApi(page, 'reset', {}));
  emit('pause-capacity', { paused: true }, await testApi(page, 'dispatcher', { paused: true }));
  const fill = Array.from({ length: 199 }, (_, i) => ({ name: `capacity_${i}.jpg`, path: fixture('slide.jpg') }));
  for (let start = 0; start < fill.length; start += 30) emit(`G6-fill-${start}`, { count: Math.min(30, fill.length - start) }, await upload(page, fill.slice(start, start + 30)));
  emit('G6-200th', { count: 1 }, await upload(page, [{ name: 'capacity_199.jpg', path: fixture('slide.jpg') }]));
  emit('G6-201st', { count: 1 }, await upload(page, [{ name: 'capacity_200.jpg', path: fixture('slide.jpg') }]));
  emit('G6-urgent-while-full', { count: 1, urgent: true }, await upload(page, [{ name: 'capacity_urgent.jpg', path: fixture('slide.jpg') }], true));
  emit('resume-capacity', { paused: false }, await testApi(page, 'dispatcher', { paused: false }));
} finally { await browser.close(); }
