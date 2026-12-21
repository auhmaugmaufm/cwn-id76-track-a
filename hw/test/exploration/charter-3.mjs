import { session, upload, rows, emit } from './common.mjs';

const { browser, page } = await session();
try {
  const cases = [
    'r11_w1_p1.jpg','r11_w2_p1.jpg','r11_w3_p1.jpg','r11_w4_p1.jpg',
    'r11_w1_p3.jpg','r11_w1_p4.jpg','r11_w1_p5.jpg',
    'r4_w1_p1.jpg','r5_w1_p1.jpg','r6_w1_p1.jpg','r7_w1_p1.jpg','r8_w1_p1.jpg','r9_w1_p1.jpg',
    'r0_w0_p0.jpg','r0_w1_p0.jpg','r37_w1_p1.jpg','r38_w1_p1.jpg','r39_w1_p1.jpg',
    'r39_w3_p0.jpg','r6_w3_p1.jpg','r11_w3_p4.jpg',
  ];
  for (let start = 0; start < cases.length; start += 10) {
    const batch = cases.slice(start, start + 10).map((name) => ({ name }));
    emit(`submit-${start / 10 + 1}`, { files: batch.map((f) => f.name) }, await upload(page, batch));
    const all = await rows(page);
    emit(`statuses-${start / 10 + 1}`, {}, all.filter((r) => batch.some((f) => f.name === r.item)));
  }
} finally { await browser.close(); }
