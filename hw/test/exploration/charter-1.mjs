import { session, upload, rows, fixture, emit } from './common.mjs';

const { browser, page } = await session();
try {
  for (const [step, files, urgent] of [
    ['G1-empty', [], false],
    ['G1-limit-30', Array.from({ length: 30 }, (_, i) => ({ name: `slide_${i}.jpg`, path: fixture('slide.jpg') })), false],
    ['G1-over-31', Array.from({ length: 31 }, (_, i) => ({ name: `slide_over_${i}.jpg`, path: fixture('slide.jpg') })), false],
    ['G2-exact-5MiB', [{ name: 'size_5242880.jpg' }], false],
    ['G2-over-5MiB-atomic', [{ name: 'r11_w1_p1.jpg' }, { name: 'r11_w2_p1.jpg' }, { name: 'r11_w3_p1.jpg' }, { name: 'size_5242881.jpg' }], false],
    ['G2-invalid-types', [{ name: 'note.txt' }, { name: 'anim.gif' }], false],
    ['G3-urgent-5', Array.from({ length: 5 }, (_, i) => ({ name: `urgent_${i}.jpg`, path: fixture('slide.jpg') })), true],
    ['G3-urgent-6', Array.from({ length: 6 }, (_, i) => ({ name: `urgent_over_${i}.jpg`, path: fixture('slide.jpg') })), true],
  ]) {
    const submitted = await upload(page, files, urgent);
    const observedRows = await rows(page);
    emit(step, { count: files.length, urgent }, { ...submitted, rows: observedRows.filter((r) => files.some((f) => f.name === r.item)) });
  }
} finally { await browser.close(); }
