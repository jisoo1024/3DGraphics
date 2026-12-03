// Real RAF/Three.js benchmark. Uses only existing Playwright and browser CDP.
import {chromium} from 'playwright';
import {mkdirSync,writeFileSync,readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const label=process.argv[2]||'before',out='../docs/performance';mkdirSync(out,{recursive:true});
const software=process.env.PERF_SOFTWARE==='1';
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl',...(software?['--use-angle=swiftshader','--enable-unsafe-swiftshader']:['--use-angle=d3d11'])]});
const page=await browser.newPage({viewport:{width:1280,height:720}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
const cdp=await page.context().newCDPSession(page);
await cdp.send('Performance.enable');
async function heap(){const {metrics}=await cdp.send('Performance.getMetrics');return Object.fromEntries(metrics.filter(m=>['JSHeapUsedSize','Nodes','Documents','JSEventListeners'].includes(m.name)).map(m=>[m.name,m.value]));}
async function frames(n){await page.evaluate(n=>new Promise(resolve=>{let i=0;const step=()=>++i>=n?resolve():requestAnimationFrame(step);requestAnimationFrame(step);}),n);}
try{
 await page.goto(process.env.BASE_URL||'http://127.0.0.1:5173/?test=1',{waitUntil:'domcontentloaded',timeout:90000});
 await page.waitForFunction(()=>window.__forest?.render,null,{timeout:120000});await page.locator('[data-do=new-character]').last().click();await page.waitForFunction(()=>window.__forest?.render?.actors.get('self'));
 console.log(label,'GPU',await page.evaluate(()=>{const gl=window.__forest.render.renderer.getContext(),e=gl.getExtension('WEBGL_debug_renderer_info');return e?gl.getParameter(e.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);}));
 await page.evaluate(()=>{
  const g=window.__forest,perf=window.__perf={record:false,frames:[],tick:[],draw:[],render:[],ui:[],longTasks:[],inputs:[],glStalls:[],network:0,domWrites:0};
  if(location.search.includes('test')){const gl=g.render.renderer.getContext();for(const name of ['compileShader','linkProgram','getProgramParameter','getShaderParameter','bufferData','bufferSubData','texImage2D','drawElements','drawElementsInstanced','drawArrays','useProgram','texSubImage2D']){const original=gl[name];gl[name]=function(...args){const t=performance.now();const r=original.apply(this,args),dt=performance.now()-t;if(perf.record&&dt>5)perf.glStalls.push({name,duration:dt});return r;};}}
  const wrap=(object,key,dest)=>{const orig=object[key];object[key]=function(...a){const t=performance.now();try{return orig.apply(this,a);}finally{if(perf.record)perf[dest].push(performance.now()-t);}};};
  wrap(g,'tick','tick');wrap(g,'draw','draw');wrap(g.render.renderer,'render','render');wrap(g.ui,'update','ui');
  const animate=g.animate;let last;
  g.animate=function(now){if(perf.record&&last!==undefined)perf.frames.push(now-last);last=now;return animate(now);};
  new PerformanceObserver(list=>{if(perf.record)perf.longTasks.push(...list.getEntries().map(e=>({start:e.startTime,duration:e.duration})));}).observe({type:'longtask',buffered:false});
  new PerformanceObserver(list=>{if(perf.record)perf.network+=list.getEntries().length;}).observe({type:'resource',buffered:false});
  new MutationObserver(list=>{if(perf.record)perf.domWrites+=list.length;}).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true});
  let pending;
  window.addEventListener('keydown',e=>{if(perf.record&&e.code==='KeyD')pending=performance.now();},true);
  const draw=g.draw;g.draw=function(...a){const ret=draw.apply(this,a);if(pending!==undefined&&g.player.velocity[0]>.01){perf.inputs.push(performance.now()-pending);pending=undefined;}return ret;};
 });
 const report=[];
 for(const scene of ['creation','town','stage2']){
  let diagnosticOrigin;
  if(scene==='stage2'&&label.startsWith('diagnose')){
   await cdp.send('Profiler.enable');diagnosticOrigin=await page.evaluate(()=>performance.now());await cdp.send('Profiler.start');
  }
  if(scene==='town'){
   await page.locator('[name=nickname]').fill('PerfHero');await page.getByRole('button',{name:'캐릭터 생성',exact:true}).click();
   await page.locator('[data-do=start-selected]').click();await page.getByRole('button',{name:'싱글플레이 시작'}).click();await page.waitForFunction(()=>window.__forest.ui.screen===null);
  }
  if(scene==='stage2')await page.evaluate(()=>{const g=window.__forest;g.setWorld(1);g.ui.screen=null;g.ui.overlay.hidden=true;});
  await frames(30);await cdp.send('HeapProfiler.collectGarbage');const initial=await heap();
  await page.evaluate(()=>{const p=window.__perf;for(const key of ['frames','tick','draw','render','ui','longTasks','inputs','glStalls'])p[key]=[];p.network=p.domWrites=0;p.record=true;});
  if(scene==='stage2')for(let i=0;i<3;i++){await frames(30);await page.keyboard.down('KeyD');await frames(4);await page.keyboard.up('KeyD');}
  await frames(scene==='stage2'?180:90);
  await page.evaluate(()=>window.__perf.record=false);const retained=await heap();await cdp.send('HeapProfiler.collectGarbage');const afterGC=await heap();
  const result=await page.evaluate(scene=>{
   const p=window.__perf,g=window.__forest,r=g.render.renderer,gl=r.getContext(),debug=gl.getExtension('WEBGL_debug_renderer_info');
   const stats=a=>{if(!a.length)return null;const s=[...a].sort((a,b)=>a-b),pct=n=>s[Math.min(s.length-1,Math.ceil(n*s.length)-1)];return {mean_ms:a.reduce((a,b)=>a+b,0)/a.length,p95_ms:pct(.95),p99_ms:pct(.99),max_ms:s.at(-1),count:a.length};};
   return {scene,resolution:[1280,720],renderer:debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER),
    timings:Object.fromEntries(['frames','tick','draw','render','ui','inputs'].map(k=>[k,stats(p[k])])),
    long_tasks:p.longTasks,gl_stalls:p.glStalls,resource_requests_during_measurement:p.network,dom_mutations:p.domWrites,
    render_info:structuredClone(r.info.render),gpu_resources:structuredClone(r.info.memory),actors:g.render.actors.size,
    blocks:Array.from({length:Math.ceil(p.frames.length/60)},(_,i)=>stats(p.frames.slice(i*60,i*60+60)))};
  },scene);
  result.memory={initial,retained,afterGC};report.push(result);
  if(diagnosticOrigin!==undefined){const {profile}=await cdp.send('Profiler.stop');writeFileSync(`${out}/web-${label}-stage2.cpuprofile`,JSON.stringify({origin:diagnosticOrigin,profile}));}
  await page.screenshot({path:`${out}/web-${label}-${scene}.png`});console.log(label,scene,JSON.stringify(result.timings),JSON.stringify(result.gpu_resources));
 }
 // Separate profiler capture so sampling overhead cannot bias the timings.
 await cdp.send('Profiler.enable');await cdp.send('Profiler.start');await frames(90);
 const {profile}=await cdp.send('Profiler.stop');writeFileSync(`${out}/web-${label}.cpuprofile`,JSON.stringify(profile));
 // Repeat restart transitions: inspect retained resources/DOM after GC, not allocations in flight.
 const cycles=[];
 for(let i=0;i<4;i++){
  await page.evaluate(()=>window.__forest.setWorld(1));await frames(3);await cdp.send('HeapProfiler.collectGarbage');
  cycles.push({heap:await heap(),gpu:await page.evaluate(()=>structuredClone(window.__forest.render.renderer.info.memory))});
 }
 const sources=Object.fromEntries(['src/main.js','src/render.js','src/assets.js','src/ui.js','shared/course.json'].map(p=>[p,createHash('sha256').update(readFileSync(p)).digest('hex')]));
 writeFileSync(`${out}/web-${label}.json`,JSON.stringify({report,cycles,errors,source_sha256:sources},null,2));
 if(errors.length)throw Error(errors.join('\n'));
}finally{await browser.close();}
