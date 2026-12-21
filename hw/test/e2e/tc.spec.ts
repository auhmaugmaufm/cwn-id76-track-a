import { test, expect, type Page, type Browser, type BrowserContext } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const BASE = process.env.BASE_URL || 'http://127.0.0.1:3430';
const KEY = process.env.TEST_KEY || 'hw-test-key';
const PASS = 'Hw-test-pass';
const REAL = path.resolve(__dirname, '..', 'fixtures', 'real');
const FINAL = ['OK', 'WARN', 'ALERT', 'INVALID', 'ERROR'];
const ctxs: BrowserContext[] = [];
type FileArg = { name: string; mimeType: string; buffer: Buffer };
type Row = Record<string, string>;
const read = (name: string) => fs.readFileSync(path.join(REAL, name));
const file = (name: string, bytes?: Buffer): FileArg => ({ name, mimeType: /\.(jpe?g|png)$/i.test(name) ? 'image/jpeg' : name.endsWith('.gif') ? 'image/gif' : 'text/plain', buffer: bytes ?? read(fs.existsSync(path.join(REAL, name)) ? name : 'slide.jpg') });
const files = (names: string[]) => names.map(n => file(n));
const names = (prefix: string, n: number) => Array.from({ length: n }, (_, i) => `${prefix}${i + 1}.jpg`);
async function api(base: string, url: string, body?: unknown, headers: Record<string,string> = {}) {
  return fetch(`${base}${url}`, { method: 'POST', headers: { 'Content-Type':'application/json', ...headers }, body: body === undefined ? undefined : JSON.stringify(body) });
}
async function reset() { const r = await api(BASE, '/api/test/reset', undefined, { 'X-Test-Key': KEY }); expect(r.status).toBe(200); }
async function testPost(url: string, body?: unknown) { const r = await api(BASE, url, body, { 'X-Test-Key': KEY }); expect(r.status).toBe(200); return r; }
async function login(browser: Browser, username = 'staff1', password = PASS): Promise<Page> {
  const ctx = await browser.newContext({ baseURL: BASE, viewport: { width: 960, height: 720 }, recordVideo: { dir: test.info().outputDir, size: { width: 960, height: 720 } } }); ctxs.push(ctx); const p = await ctx.newPage(); await p.goto('/login');
  await p.getByTestId('login-username').fill(username); await p.getByTestId('login-password').fill(password); await p.getByTestId('login-submit').click();
  if (password === PASS) await p.waitForURL(u => !u.pathname.startsWith('/login'));
  return p;
}
async function submit(p: Page, fs: FileArg[], urgent = false) {
  await p.goto('/submit'); if (fs.length) await p.getByTestId('submit-files').setInputFiles(fs);
  if (urgent) await p.getByTestId('submit-urgent').check();
  const response = p.waitForResponse(r => r.url().includes('/api/submit') && r.request().method() === 'POST', { timeout: 120000 }).catch(() => null);
  await p.getByTestId('submit-send').click(); const r = await response; await p.waitForTimeout(250);
  return { status: r?.status() ?? 0, retry: r?.headers()['retry-after'] ?? null, error: (await p.getByTestId('submit-error').textContent() ?? '').trim() };
}
async function rows(p: Page): Promise<Row[]> { await p.goto('/results'); return p.getByTestId('result-row').evaluateAll(es => es.map(e => { const d=(e as HTMLElement).dataset; return Object.fromEntries(Object.entries(d).map(([k,v])=>[k,v??''])); })); }
async function waitRows(p: Page, n: number): Promise<Row[]> { let out: Row[]=[]; await expect.poll(async()=>{ out=await rows(p); return out.filter(r=>FINAL.includes(r.status??'')).length; }, { timeout:120000, intervals:[500,1000,2000] }).toBeGreaterThanOrEqual(n); return out; }
async function sendAndExpect(p: Page, inputs: Array<[string,string]>) { const r=await submit(p,files(inputs.map(x=>x[0]))); expect(r.status,r.error).toBe(201); const got=await waitRows(p,inputs.length); for(const [n,s] of inputs) expect(got.find(x=>x.item===n)?.status).toBe(s); }
async function queue(p: Page, batch: FileArg[], urgent=false) { const r=await submit(p,batch,urgent); expect(r.status,r.error).toBe(201); }
async function override(p: Page, status: string, reason: string, from?: string) { const row=(from ? p.locator(`[data-testid="result-row"][data-status="${from}"]`) : p.getByTestId('result-row')).first(); await row.getByTestId('override-open').click(); await p.getByTestId('override-status').selectOption(status); await p.getByTestId('override-reason').fill(reason); await p.getByTestId('override-submit').click(); }
async function loginStaff(browser: Browser, user='staff1') { return login(browser,user); }

const ruleCases: Array<[string,string,string]> = [
 ['TC-R1-1','R1 wbc=1','r11_w1_p1.jpg|OK'],['TC-R1-2','R1 wbc=2','r11_w2_p1.jpg|WARN'],['TC-R1-3','R1 wbc=3','r11_w3_p1.jpg|ALERT'],['TC-R1-4','R1 wbc=4','r11_w4_p1.jpg|ALERT'],
 ['TC-R2-1','R2 plt=3','r11_w1_p3.jpg|OK'],['TC-R2-2','R2 plt=4','r11_w1_p4.jpg|WARN'],['TC-R2-3','R2 plt=5','r11_w1_p5.jpg|WARN'],
 ['TC-R3-1','R3 rbc=4','r4_w1_p1.jpg|ALERT'],['TC-R3-2','R3 rbc=5','r5_w1_p1.jpg|WARN'],['TC-R3-3','R3 rbc=6','r6_w1_p1.jpg|WARN'],['TC-R3-4','R3 rbc=7','r7_w1_p1.jpg|WARN'],['TC-R3-5','R3 rbc=8','r8_w1_p1.jpg|OK'],['TC-R3-6','R3 rbc=9','r9_w1_p1.jpg|OK'],
 ['TC-R4-1','R4 T=0','r0_w0_p0.jpg|INVALID'],['TC-R4-2','R4 T=1','r0_w1_p0.jpg|ALERT'],['TC-R4-3','R4 T=39','r37_w1_p1.jpg|OK'],['TC-R4-4','R4 T=40','r38_w1_p1.jpg|OK'],['TC-R4-5','R4 T=41','r39_w1_p1.jpg|INVALID'],['TC-PRI-1','ลำดับสถานะ R4+R1','r39_w3_p0.jpg|INVALID'],['TC-MOCK-1','ชื่อไฟล์ไม่ตรงรูปแบบ','slide.jpg|OK'],['TC-R4-6','R4 T=2 (ค่าเพิ่ม)','r0_w1_p1.jpg|ALERT'],
];

const plan = fs.readFileSync(path.resolve(__dirname, '..', 'TEST-PLAN.md'),'utf8').split('## 3. รายการ Test Case')[1].split('## 4. Traceability')[0];
const cases = [...plan.matchAll(/^\| (TC-[A-Z0-9-]+) \| ([^|]+) \|/gm)].map(m=>[m[1],m[2].trim()] as const);

test.afterEach(async ({ browser }, testInfo) => {
  // Close every recorded context so Playwright finalises its video; non-UI checks get a rendered result page so every TC has a GIF source.
  for (const c of ctxs.splice(0)) await c.close().catch(() => {});
  const dir = testInfo.outputDir;
  const videos = () => fs.existsSync(dir) ? fs.readdirSync(dir).filter(f => f.endsWith('.webm')).map(f => path.join(dir, f)) : [];
  if (!videos().length) {
    const c = await browser.newContext({ viewport: { width: 960, height: 720 }, recordVideo: { dir, size: { width: 960, height: 720 } } });
    const pg = await c.newPage();
    const esc = (t: string) => t.replace(/[&<>]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[ch] as string));
    await pg.setContent(`<body style="font:20px monospace;background:#0b1220;color:#e8eef8;padding:32px"><h2>${esc(testInfo.title)}</h2><p>non-UI check (files / unit tests / results)</p><p>status: <b>${testInfo.status}</b></p><p>${new Date().toISOString()} UTC</p></body>`);
    await pg.waitForTimeout(2500); await c.close();
  }
  const best = videos().map(f => ({ f, size: fs.statSync(f).size })).sort((a, b) => b.size - a.size)[0];
  if (best) await testInfo.attach('video', { path: best.f, contentType: 'video/webm' });
});

for (const [id, title] of cases) {
  test(`${id} ${title}`, async ({ browser, request }) => {
    await reset();
    const simple = ruleCases.find(x=>x[0]===id);
    if (simple) { const [n,s]=simple[2].split('|'); const p=await loginStaff(browser); await sendAndExpect(p,[[n,s]]); await p.context().close(); return; }
    const p = await loginStaff(browser); const result = async()=>rows(p);
    switch(id) {
      case 'TC-G7-1': await sendAndExpect(p,[['r6_w3_p1.jpg','ALERT'],['r11_w3_p4.jpg','ALERT'],['r39_w3_p0.jpg','INVALID']]); break;
      case 'TC-LOGIN-1': { const q=await login(browser); const ck=(await q.context().cookies()).find(c=>c.name==='bloodcount_session'); expect(ck?.httpOnly).toBeTruthy(); const out=await q.evaluate(async()=>(await fetch('/api/auth/logout',{method:'POST'})).status); expect([200,204]).toContain(out); await q.goto('/results'); await expect(q).toHaveURL(/\/login/); await q.context().close(); break; }
      case 'TC-G8-1': case 'TC-G8-2': case 'TC-G8-3': { await sendAndExpect(p,[['r11_w1_p1.jpg','OK']]); const rev=await login(browser,'reviewer1'); await rev.goto('/results'); await override(rev,'WARN',id.endsWith('1')?'abcdefghi':'abcdefghij'); if(id.endsWith('1')) await expect(rev.getByTestId('override-error')).not.toBeEmpty(); else { let r: Row[]=[]; await expect.poll(async()=>{ r=await rows(rev); return r[0].status; }).toBe('WARN'); expect(r[0].originalStatus).toBe('OK'); if(id.endsWith('3')) { await override(rev,'ALERT','abcdefghijk'); await expect.poll(async()=>(await rows(rev))[0].status).toBe('ALERT'); } } break; }
      case 'TC-G9-1': case 'TC-G9-2': case 'TC-G9-3': { const inputs=id.endsWith('3')?[['r0_w0_p0.jpg','INVALID'],['r39_w1_p1.jpg','INVALID']]:[...Array.from({length:7},(_,i)=>[`r12_w1_p1_${i}.jpg`,'OK']),...Array.from({length:3},(_,i)=>[`r11_w2_p1_${i}.jpg`,'WARN'])] as [string,string][]; const actor=id.endsWith('3')?await loginStaff(browser,'staff2'):p; await sendAndExpect(actor,inputs as [string,string][]); const rev=await login(browser,'reviewer1'); if(id.endsWith('2')) { await rev.goto('/results'); await override(rev,'WARN','abcdefghij','OK'); await expect.poll(async()=>(await rows(rev)).filter(r=>r.status==='WARN').length).toBe(4); } await rev.goto('/report'); const rowsR=rev.getByTestId('report-row'); if(id.endsWith('3')) await expect(rev.locator('[data-testid="report-row"][data-unit="U2"]')).toHaveAttribute('data-ok-rate','NA'); else { const row=rowsR.first(); await expect(row).toHaveAttribute('data-ok-rate',id.endsWith('1')?'70.0':'60.0'); await expect(row).toHaveAttribute('data-alert',id.endsWith('1')?'none':'red'); } break; }
      case 'TC-G9-4': case 'TC-G10-1': { const {execFileSync}=await import('node:child_process'); const web=path.resolve(__dirname,'../../app/web'); if(!fs.existsSync(path.join(web,'node_modules'))) execFileSync('npm',['ci','--no-audit','--no-fund'],{cwd:web,stdio:'pipe',timeout:170000}); execFileSync('npm',['test','--','tests/report.test.ts'],{cwd:web,stdio:'pipe'}); const source=fs.readFileSync(path.join(web,'tests/report.test.ts'),'utf8'); expect(source).toContain("'66.7'"); expect(source).toContain("'0.1'"); if(id==='TC-G10-1') expect(source).toContain("'69.9'"); break; }
      case 'TC-G11-1': { await sendAndExpect(p,[['slide.jpg','OK']]); const rev=await login(browser,'reviewer1'); await rev.goto('/report'); const [download]=await Promise.all([rev.waitForEvent('download'),rev.getByTestId('report-export-csv').click()]); const target=path.join(test.info().outputDir,download.suggestedFilename()); await download.saveAs(target); const csv=fs.readFileSync(target,'utf8'); expect(csv.split(/\r?\n/)[0]).toBe('date,unit,total,ok,warn,alert,invalid,error,ok_rate'); break; }
      case 'TC-G12-3': { const response=await p.goto('/telemetry'); const finalUrl=new URL(p.url()).pathname; expect(response?.status()===403 || finalUrl.startsWith('/login')).toBeTruthy(); break; }
      case 'TC-RES-1': { for(let i=0;i<10;i++) { await queue(p,names(`res${i}_`,30).map(n=>file(n))); await expect.poll(async()=>(await rows(p)).filter(r=>FINAL.includes(r.status)).length,{timeout:120000}).toBe((i+1)*30); } const rr=await rows(p); expect(rr).toHaveLength(300); for(const k of ['item','unit','urgent','status','originalStatus','seq','attempts','upstream','requestId']) expect(rr[0]).toHaveProperty(k); expect(rr[0].item).toContain('res9_'); break; }
      case 'TC-RPT-1': { const rev=await login(browser,'reviewer1'); await sendAndExpect(p,[['r11_w1_p1.jpg','OK']]); await rev.goto('/report'); const d=await rev.getByTestId('report-date').inputValue(); expect(d).toMatch(/^\d{4}-\d\d-\d\d$/); const rr=rev.getByTestId('report-row').first(); for(const x of ['data-total','data-n-ok','data-n-warn','data-n-alert','data-n-invalid','data-n-error']) await expect(rr).toHaveAttribute(x); break; }
      case 'TC-TEL-1': { await sendAndExpect(p,Array.from({length:30},(_,i)=>['slide.jpg','OK'] as [string,string]).map((x,i)=>[`slide_${i}.jpg`,'OK'] as [string,string])); const admin=await loginStaff(browser,'admin1'); await admin.goto('/telemetry'); await expect(admin.getByTestId('telemetry-pending')).toHaveText('0'); const ups=admin.getByTestId('upstream-row'); await expect(ups).toHaveCount(2); for(let i=0;i<2;i++) { await expect(ups.nth(i)).toHaveAttribute('data-upstream'); await expect(ups.nth(i)).toHaveAttribute('data-state','up'); await expect(ups.nth(i)).toHaveAttribute('data-count'); } break; }
      case 'TC-LB-2': { const compose=process.env.COMPOSE_DIR||path.resolve(__dirname,'../../app'); const {execFileSync}=await import('node:child_process'); const ip=(svc:string)=>{ const id=execFileSync('docker',['compose','ps','-q',svc],{cwd:compose}).toString().trim(); return execFileSync('docker',['inspect','-f','{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}',id]).toString().trim(); }; const live=`${ip('mock-ai-0')}:8000`; try { execFileSync('docker',['compose','stop','mock-ai-1'],{cwd:compose}); await p.waitForTimeout(10000); await queue(p,names('failover_',20).map(n=>file(n))); const rr=await waitRows(p,20); expect(rr.every(x=>x.status!=='ERROR'&&x.upstream.split(',').pop()!.trim()===live),`final upstream must be ${live}; saw ${[...new Set(rr.map(x=>x.upstream))].join(' | ')} (earlier hops in the list are nginx retries of the stopped replica)`).toBeTruthy(); } finally { execFileSync('docker',['compose','start','mock-ai-1'],{cwd:compose}); } break; }
      case 'TC-AI-2': { const hw=path.resolve(__dirname,'../..'); const root=path.join(hw,'app/ai'); for(const f of ['eval','loadgen','serve']) expect(fs.existsSync(path.join(root,f))).toBeTruthy(); for(const f of ['results/serving/summary.json','results/serving/loadgen_raw.jsonl.gz','results/quality/predictions.jsonl','results/quality/baseline_predictions.jsonl']) expect(fs.existsSync(path.join(hw,f)),`rented-GPU result missing: ${f}`).toBeTruthy(); const sum=JSON.parse(fs.readFileSync(path.join(hw,'results/serving/summary.json'),'utf8')); for(const c of ['c1','c2','c3']) expect(sum.capacity).toHaveProperty(c); break; }
      case 'TC-LOGIN-2': { const q=await login(browser,'staff1','wrong-password'); await expect(q.getByTestId('login-error')).not.toBeEmpty(); expect((await q.context().cookies()).some(c=>c.name==='bloodcount_session')).toBeFalsy(); await q.context().close(); break; }
      case 'TC-G1-1': { const x=await submit(p,[]); expect(x.error).not.toBe(''); expect(await result()).toHaveLength(0); break; }
      case 'TC-G1-2': await queue(p,names('slide_',30).map(n=>file(n))); expect(await waitRows(p,30)).toHaveLength(30); break;
      case 'TC-G1-3': { const x=await submit(p,names('slide_',31).map(n=>file(n))); expect(x.status).toBe(400); expect(await result()).toHaveLength(0); break; }
      case 'TC-G1-4': await queue(p,[file('slide.jpg')]); expect(await waitRows(p,1)).toHaveLength(1); break;
      case 'TC-G2-1': { const b=read('size_5242880.jpg'); const x=await submit(p,[file('size_5242880.jpg',b)]); expect(x.status).toBe(201); break; }
      case 'TC-G2-2': { const x=await submit(p,[file('size_5242881.jpg',read('size_5242881.jpg')),...files(['a.jpg','b.jpg','c.jpg'])]); expect(x.status).toBe(400); expect(await result()).toHaveLength(0); break; }
      case 'TC-G2-3': for(const n of ['note.txt','anim.gif']) expect((await submit(p,[file(n)])).status).toBe(400); break;
      case 'TC-G2-4': { const x=await submit(p,[file('r11_w3_p1.jpg',Buffer.from([0,1,2,3,4]))]); expect(x.status).toBe(201); expect((await waitRows(p,1)).find(r=>r.item==='r11_w3_p1.jpg')?.status).toBe('ALERT'); break; }
      case 'TC-G3-1': case 'TC-G3-2': { const count=id.endsWith('1')?4:5; await queue(p,names('urgent_',count).map(n=>file(n)),true); expect((await waitRows(p,count)).every(r=>r.urgent==='true')).toBeTruthy(); break; }
      case 'TC-G3-3': { const x=await submit(p,names('urgent_',6).map(n=>file(n)),true); expect(x.status).toBe(400); expect(await result()).toHaveLength(0); break; }
      case 'TC-G4-1': { await testPost('/api/test/dispatcher',{paused:true}); await queue(p,names('n_',10).map(n=>file(n))); await queue(p,names('u_a',5).map(n=>file(n)),true); await queue(p,names('u_b',5).map(n=>file(n)),true); await testPost('/api/test/dispatcher',{paused:false}); const rr=await waitRows(p,20); const ordered=rr.sort((a,b)=>Number(a.seq)-Number(b.seq)); const urg=ordered.map(r=>r.urgent==='true'); expect(urg.slice(0,4).every(Boolean)).toBeTruthy(); expect(urg[4]).toBeFalsy(); expect(urg.slice(5,9).every(Boolean)).toBeTruthy(); expect(urg[9]).toBeFalsy(); expect(ordered.filter(r=>r.urgent==='true').every(r=>r.seq)).toBeTruthy(); break; }
      case 'TC-G4-2': { await testPost('/api/test/dispatcher',{paused:true}); await queue(p,names('u_',5).map(n=>file(n)),true); await testPost('/api/test/dispatcher',{paused:false}); const rr=await waitRows(p,5); expect(rr.every(r=>r.urgent==='true')).toBeTruthy(); break; }
      case 'TC-G5-1': { await queue(p,['r11_w1_p1_fail2.jpg','r11_w1_p1_poison.jpg','slide.jpg'].map(n=>file(n))); let rr=await waitRows(p,3); expect(rr.find(r=>r.item==='r11_w1_p1_fail2.jpg')).toMatchObject({status:'OK',attempts:'3'}); expect(rr.find(r=>r.item==='r11_w1_p1_poison.jpg')).toMatchObject({status:'ERROR',attempts:'3'}); expect(rr.find(r=>r.item==='slide.jpg')).toMatchObject({status:'OK',attempts:'1'}); await p.waitForTimeout(10000); rr=await rows(p); expect(rr.find(r=>r.item==='r11_w1_p1_poison.jpg')?.attempts).toBe('3'); break; }
      case 'TC-G6-1': { await testPost('/api/test/dispatcher',{paused:true}); for(let i=0;i<6;i++) await queue(p,names(`cap${i}_`,30).map(n=>file(n)));  await queue(p,names('caplast_',19).map(n=>file(n)));  expect((await submit(p,[file('slide.jpg')])).status).toBe(201); break; }
      case 'TC-G6-2': case 'TC-G6-3': case 'TC-G6-4': { await testPost('/api/test/dispatcher',{paused:true}); for(let i=0;i<6;i++) await queue(p,names(`full${i}_`,30).map(n=>file(n)));  await queue(p,names('fulltail_',20).map(n=>file(n))); 
        if(id==='TC-G6-2'){ const x=await submit(p,[file('extra.jpg')]); expect(x.status).toBe(429); expect(x.retry).toBe('60'); expect(x.error).not.toBe(''); expect(await result()).toHaveLength(200); }
        else if(id==='TC-G6-3'){ expect((await submit(p,[file('urgent.jpg')],true)).status).toBe(201); }
        else { const a=await submit(p,names('batch9_',9).map(n=>file(n))); expect(a.status).toBe(429); expect(a.retry).toBe('120'); expect(await result()).toHaveLength(200); const b=await submit(p,names('batch17_',17).map(n=>file(n))); expect(b.status).toBe(429); expect(b.retry).toBe('180'); }
        break; }
      case 'TC-G12-1': case 'TC-G12-5': { await queue(p,[file('u1.jpg')]); const p2=await loginStaff(browser,'staff2'); await queue(p2,[file('u2.jpg')]); const reviewer=await loginStaff(browser,'reviewer1'); const rr=await rows(reviewer); expect(rr.map(r=>r.unit).sort()).toEqual(['U1','U2']); if(!id.endsWith('5')) expect((await rows(p2)).every(r=>r.unit==='U2')).toBeTruthy(); if(id.endsWith('5')) { expect((await rows(p)).every(r=>r.unit==='U1')).toBeTruthy(); expect((await rows(p2)).every(r=>r.unit==='U2')).toBeTruthy(); await reviewer.goto('/report'); await expect(reviewer.getByTestId('report-row')).toHaveCount(2); } break; }
      case 'TC-G12-2': { const admin=await loginStaff(browser,'admin1'); await admin.goto('/submit'); const denied=await admin.evaluate(async()=>{const fd=new FormData();fd.append('files',new File(['x'],'slide.jpg'));return (await fetch('/api/submit',{method:'POST',body:fd})).status}); expect(denied).toBe(403); const overrideDenied=await admin.evaluate(async()=> (await fetch('/api/items/1/override',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({status:'WARN',reason:'test reason'})})).status); expect(overrideDenied).toBe(403); await admin.context().close(); break; }
      case 'TC-G12-4': { const r=await request.post(`${BASE}/api/items/1/override`,{data:{status:'WARN',reason:'test reason'}}); expect(r.status()).toBe(401); break; }
      case 'TC-OV-1': { await queue(p,[file('u1.jpg')]); const p2=await loginStaff(browser,'staff2'); await queue(p2,[file('u2.jpg')]); const reviewer=await loginStaff(browser,'reviewer1'); await reviewer.goto('/results'); await expect(reviewer.getByTestId('override-open')).toHaveCount(2); await p.goto('/results'); await expect(p.getByTestId('override-open')).toHaveCount(0); break; }
      case 'TC-OB-1': { await testPost('/api/test/dispatcher',{paused:true}); await queue(p,['slide.jpg','r11_w1_p1.jpg','r11_w2_p1.jpg'].map(n=>file(n))); const rr=await rows(p); expect(rr).toHaveLength(3); expect(rr.every(r=>r.status==='QUEUED'&&r.attempts==='0'&&!r.seq&&r.unit==='U1')).toBeTruthy(); break; }
      case 'TC-DISP-1': { await queue(p,[file('slide.jpg')]); const rr=await waitRows(p,1); expect(rr[0].upstream).not.toBe(''); expect(rr[0].requestId).not.toBe(''); expect(rr[0].seq).toBe('1'); break; }
      case 'TC-HEALTH-1': { const h=await request.get('/api/health'); expect(await h.json()).toEqual({status:'ok'}); for(const route of ['/login','/submit','/results','/report','/telemetry']) { await p.goto(route); await expect(p.getByTestId('build-stamp')).toContainText('hw-76a-vul8gd'); } break; }
      case 'TC-TESTAPI-1': { const ok=await api(BASE,'/api/test/reset',undefined,{'X-Test-Key':KEY}); expect(ok.status).toBe(200); const noKey=await api(BASE,'/api/test/dispatcher',{paused:true}); expect([401,403]).toContain(noKey.status); break; }
      case 'TC-LB-1': { await queue(p,names('lb_',30).map(n=>file(n))); await waitRows(p,30); const admin=await loginStaff(browser,'admin1'); await admin.goto('/telemetry'); const us=await admin.getByTestId('upstream-row').evaluateAll(es=>es.map(e=>(e as HTMLElement).dataset)); expect(us.filter(x=>Number(x.count)>0).length).toBe(2); break; }
      case 'TC-BUG-1': { for(const route of ['/login','/submit','/results','/report','/telemetry']) { await p.goto(route); await expect(p.locator('body')).not.toContainText(/BUG_MODE|BUG MODE|คำใบ้/); } break; }
      case 'TC-AI-1': { const root=path.resolve(__dirname,'../../app/ai'); for(const f of ['train','eval','serve']) expect(fs.existsSync(path.join(root,f))).toBeTruthy(); expect(fs.existsSync(path.join(root,'train','train.py'))).toBeTruthy(); break; }
      default: throw new Error(`No implementation for ${id}`);
    }
    await p.context().close();
  });
}
