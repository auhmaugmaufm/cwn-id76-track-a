#!/usr/bin/env python3
"""Build TEST-REPORT.md from the TC plan and Playwright JSON results."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PLAN = HERE / 'TEST-PLAN.md'
JSON = HERE / 'test-results' / 'tc-results.json'
CLASSIFICATION = HERE / 'failure-classification.json'
REPORT = HERE / 'TEST-REPORT.md'


def walk(suites):
    for suite in suites:
        yield from walk(suite.get('suites', []))
        yield from suite.get('specs', [])


def main():
    plan = PLAN.read_text(encoding='utf-8').split('## 3. รายการ Test Case', 1)[1].split('## 4. Traceability', 1)[0]
    cases = [(m.group(1), m.group(2).strip()) for m in re.finditer(r'^\| (TC-[A-Z0-9-]+) \| ([^|]+) \|', plan, re.M)]
    data = json.loads(JSON.read_text(encoding='utf-8')) if JSON.exists() else {'suites': []}
    observed = {}
    for spec in walk(data.get('suites', [])):
        m = re.match(r'^(TC-[A-Z0-9-]+)\b', spec.get('title', ''))
        if not m:
            continue
        test_results = [r for t in spec.get('tests', []) for r in t.get('results', [])]
        if test_results:
            last = test_results[-1]
            observed[m.group(1)] = (last.get('status', 'unknown'), last.get('duration', 0))
    try:
        classification = json.loads(CLASSIFICATION.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        classification = {}
    if not isinstance(classification, dict):
        classification = {}
    rows = []
    passed = failed = 0
    for tc, title in cases:
        status, duration = observed.get(tc, ('no result', None))
        if status == 'passed':
            result = 'ผ่าน'; passed += 1
        elif status in ('failed', 'timedOut', 'interrupted'):
            result = 'ไม่ผ่าน'; failed += 1
        elif status == 'skipped':
            result = 'ข้าม'
        else:
            result = 'ยังไม่มีผล'
        gif = f'../evidence/gif/{tc}.gif' if (HERE.parent / 'evidence' / 'gif' / f'{tc}.gif').exists() else '—'
        reason = '—'
        if result == 'ไม่ผ่าน':
            item = classification.get(tc)
            if isinstance(item, dict) and item.get('category') in ('web', 'plan', 'script'):
                reason = f"{item['category']} · {item.get('note', '')}".rstrip(' ·')
            elif isinstance(item, dict) and item.get('type') in ('web', 'plan', 'script'):
                reason = f"{item['type']} · {item.get('note', '')}".rstrip(' ·')
            elif isinstance(item, str) and item.split(':', 1)[0] in ('web', 'plan', 'script'):
                reason = item
            else:
                reason = 'ยังไม่จัดสาเหตุ'
        elapsed = f'{duration / 1000:.2f}s' if duration is not None else '—'
        rows.append(f'| {tc} | {title} | {result} | {elapsed} | {gif} | {reason} |')
    total = len(observed)
    text = ['# Test Report · BloodCount', '', '| รหัส | ชื่อ | ผล | ระยะเวลา | GIF | สาเหตุ |', '|---|---|---|---:|---|---|', *rows, '', '## สรุป', '', f'- ผลที่มีใน JSON: {total}', f'- ผ่าน: {passed}', f'- ไม่ผ่าน: {failed}', f'- จำนวน TC ใน TEST-PLAN: {len(cases)}', '']
    first = HERE / 'evidence' / 'tc-run' / 'tc-results.json'
    if first.exists():  # history of the first run, before the test scripts were corrected
        first_data = json.loads(first.read_text(encoding='utf-8'))
        first_obs = {}
        for spec in walk(first_data.get('suites', [])):
            m = re.match(r'^(TC-[A-Z0-9-]+)\b', spec.get('title', ''))
            res = [r for t in spec.get('tests', []) for r in t.get('results', [])]
            if m and res:
                first_obs[m.group(1)] = res[-1].get('status', 'unknown')
        bad = [tc for tc, _ in cases if first_obs.get(tc) not in (None, 'passed')]
        text += ['', '## รอบที่ 1 (ก่อนแก้สคริปต์) · ไม่ผ่าน %d จาก %d' % (len(bad), len(first_obs)), '',
                 'แต่ละข้อจัดสาเหตุตาม เว็บผิด (web) / แผนผิด (plan) / สคริปต์ผิด (script) · ผลปัจจุบันของข้อนั้นอยู่ในตารางด้านบน', '',
                 '| รหัส | สาเหตุ | หมายเหตุ | ผลรอบสุดท้าย |', '|---|---|---|---|']
        for tc in bad:
            item = classification.get(tc, {}) if isinstance(classification, dict) else {}
            cat = item.get('category', 'ยังไม่จัดสาเหตุ') if isinstance(item, dict) else 'ยังไม่จัดสาเหตุ'
            note = item.get('note', '') if isinstance(item, dict) else ''
            now = observed.get(tc, ('no result', None))[0]
            text.append('| %s | %s | %s | %s |' % (tc, cat, note.replace('|', '/'), 'ผ่าน' if now == 'passed' else now))
        counts = {}
        for tc in bad:
            item = classification.get(tc, {}) if isinstance(classification, dict) else {}
            c = item.get('category', 'ยังไม่จัดสาเหตุ') if isinstance(item, dict) else 'ยังไม่จัดสาเหตุ'
            counts[c] = counts.get(c, 0) + 1
        text += ['', 'สรุปสาเหตุรอบที่ 1: ' + ' · '.join('%s %d ข้อ' % (k, v) for k, v in sorted(counts.items()))]
    REPORT.write_text('\n'.join(text), encoding='utf-8')
    print(f'เขียน {REPORT} · ผลใน JSON {total} · ผ่าน {passed} · ไม่ผ่าน {failed} · TC ในแผน {len(cases)}')


if __name__ == '__main__':
    main()
