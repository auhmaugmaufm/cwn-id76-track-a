import { session, upload, rows, emit, fixture } from './common.mjs';

const { browser, page } = await session('reviewer1');
try {
  emit('reviewer-results', {}, await rows(page));
  const first = page.getByTestId('result-row').first();
  const opener = first.getByTestId('override-open');
  if (await opener.count()) {
    await opener.click();
    await page.getByTestId('override-status').selectOption({ index: 1 });
    for (const reason of ['แก้ผลด่วน', 'แก้ผลด่วนจ', 'แก้ผลด่วนจร']) {
      await page.getByTestId('override-reason').fill(reason);
      await page.getByTestId('override-submit').click();
      const error = await page.getByTestId('override-error').innerText().catch(() => '');
      emit('G8-override', { reason, codePoints: [...reason.trim()].length }, { error, rows: await rows(page) });
      if ([...reason.trim()].length >= 10) break;
      await opener.click().catch(() => {});
    }
  } else emit('G8-no-result-to-override', {}, 'override-open unavailable');

  await page.goto(`${process.env.BASE_URL || 'http://127.0.0.1:3430'}/report`);
  emit('G9-G11-report', {}, await page.getByTestId('report-row').evaluateAll((els) => els.map((e) => ({
    unit: e.getAttribute('data-unit'), rate: e.getAttribute('data-ok-rate'), alert: e.getAttribute('data-alert'), total: e.getAttribute('data-total'),
    ok: e.getAttribute('data-n-ok'), warn: e.getAttribute('data-n-warn'), invalid: e.getAttribute('data-n-invalid'), error: e.getAttribute('data-n-error'),
  }))));
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByTestId('report-export-csv').click()]);
  emit('G11-csv', {}, { suggestedFilename: download.suggestedFilename() });

  await page.goto(`${process.env.BASE_URL || 'http://127.0.0.1:3430'}/telemetry`);
  emit('G12-reviewer-telemetry', {}, { url: page.url(), title: await page.title() });
  await browser.close();

  for (const username of ['staff1', 'admin1']) {
    const s = await session(username);
    try {
      const resultsResponse = await s.page.goto(`${process.env.BASE_URL || 'http://127.0.0.1:3430'}/results`);
      emit(`G12-${username}-results`, {}, { status: resultsResponse?.status(), url: s.page.url(), rows: await s.page.getByTestId('result-row').count().catch(() => 0), overrideButtons: await s.page.getByTestId('override-open').count().catch(() => 0) });
      const telResponse = await s.page.goto(`${process.env.BASE_URL || 'http://127.0.0.1:3430'}/telemetry`);
      emit(`G12-${username}-telemetry`, {}, { status: telResponse?.status(), url: s.page.url(), pending: await s.page.getByTestId('telemetry-pending').innerText().catch(() => null) });
      if (username === 'staff1') {
        await s.page.goto(`${process.env.BASE_URL || 'http://127.0.0.1:3430'}/submit`);
        emit('G12-staff-submit-access', {}, { url: s.page.url(), submitControl: await s.page.getByTestId('submit-files').count().catch(() => 0) });
      }
    } finally { await s.browser.close(); }
  }
} finally {
  // Browser may already have been closed before role-specific sessions.
  await browser.close().catch(() => {});
}
