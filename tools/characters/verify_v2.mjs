// Windows Chrome에서 실제 GLB·게임·군집 렌더링을 검증한다. 외부 패키지 불필요.
// node tools/characters/verify_v2.mjs (결과: docs/character-previews/v2/)
import {spawn,execFileSync} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import {setTimeout as sleep} from 'node:timers/promises';
const root=resolve(import.meta.dirname,'../..'),out=join(root,'docs/character-previews/v2');
await mkdir(out,{recursive:true});
const profile=await mkdtemp(join(tmpdir(),'pirate-v2-'));
const chrome=process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe';
const proc=spawn(chrome,['--headless=new','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore',windowsHide:true});
let ws;
try{
  let port;for(let i=0;i<100&&!port;i++){try{port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split(/\r?\n/)[0];}catch{await sleep(100);}}
  if(!port)throw Error('Chrome 디버깅 포트를 열지 못했어요.');
  const targets=await(await fetch('http://127.0.0.1:'+port+'/json/list')).json();
  ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let id=0;const pending=new Map(),errors=[];
  ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const [r,j]=pending.get(m.id);pending.delete(m.id);m.error?j(Error(m.error.message)):r(m.result);}
    if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);
    if(m.method==='Runtime.consoleAPICalled'&&['assert','error'].includes(m.params.type))errors.push(m.params.args.map(a=>a.value||a.description).join(' '));};
  const send=(method,params={})=>new Promise((r,j)=>{pending.set(++id,[r,j]);ws.send(JSON.stringify({id,method,params}));});
  const run=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description);return r.result.value;};
  await send('Page.enable');await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await send('Page.addScriptToEvaluateOnNewDocument',{source:'window.__nativeRAF=requestAnimationFrame.bind(window);window.requestAnimationFrame=()=>0;'});
  const open=async(path)=>{await send('Page.navigate',{url:path});for(let i=0;i<100;i++){if(await run('document.readyState==="complete"'))break;await sleep(50);}await sleep(100);};
  const file=path=>pathToFileURL(join(root,path)).href;
  const png=async(name,expression)=>{const data=await run(expression);await writeFile(join(out,name),Buffer.from(data.split(',')[1],'base64'));};
  const shot=async name=>{const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await writeFile(join(out,name),Buffer.from(r.data,'base64'));};
  await open(file('index.html')+'?artTest=1');
  console.log('초기화',await run('({renderer:!!characterRenderer,models:Object.keys(characterRenderer?.models||{}),units:units.length,enemies:enemies.length,fit:camera.fitScale})'));
  if(errors.length)throw Error(errors.join('\n'));
  // 네 방향 및 기존/V2, 애니메이션 시간표를 실제 WebGL로 렌더한다.
  await png('warrior-views.png',`(()=>{const c=document.createElement('canvas');c.width=1600;c.height=640;const p=c.getContext('2d');p.fillStyle='#26353c';p.fillRect(0,0,c.width,c.height);
    const r=new CharacterRenderer(document.createElement('canvas'),['warrior']);r.canvas.width=400;r.canvas.height=570;
    [0,Math.PI/2,Math.PI,-.65].forEach((a,i)=>{r.render('warrior',a,.22,1.08,'Idle',0);p.drawImage(r.canvas,i*400,20);p.fillStyle='#eee4cb';p.font='22px system-ui';p.fillText(['정면','측면','후면','사선'][i],i*400+160,620);});return c.toDataURL();})()`);
  await png('comparison.png',`(()=>{const c=document.createElement('canvas');c.width=900;c.height=640;const p=c.getContext('2d');p.fillStyle='#26353c';p.fillRect(0,0,900,640);const r=characterRenderer;r.canvas.width=450;r.canvas.height=570;
    ['warriorV1','warrior'].forEach((role,i)=>{r.render(role,-.45,.25,1.02,'Idle',0);p.drawImage(r.canvas,i*450,0);p.fillStyle='#eee4cb';p.font='22px system-ui';p.fillText(i?'V2 · 스킨 기사':'기존 업로드 GLB',i*450+120,620);});return c.toDataURL();})()`);
  for(const clip of ['Idle','Walk','Attack']){
    await png(clip.toLowerCase()+'-poses.png',`(()=>{const c=document.createElement('canvas');c.width=1440;c.height=430;const p=c.getContext('2d');p.fillStyle='#26353c';p.fillRect(0,0,1440,430);const r=characterRenderer;r.canvas.width=240;r.canvas.height=360;
      const duration=r.models.warrior.scene.animations.find(a=>a.name==='${clip}').duration;
      for(let i=0;i<6;i++){r.render('warrior',-.65,.28,1,'${clip}',duration*i/6);p.drawImage(r.canvas,i*240,0);p.fillStyle='#eee4cb';p.font='18px system-ui';p.fillText('${clip} '+(duration*i/6).toFixed(2)+'s',i*240+40,402);}return c.toDataURL();})()`);
  }
  for(const stage of [0,5])for(const zoom of [1,2.4]){
    await run(`buildArtLab({stage:${stage},zoom:${zoom},count:40,role:'mixed',grades:'mixed',enemies:90});draw();renderHud();`);
    await shot(`stage-${stage+1}-zoom-${zoom}.png`);
  }
  await run("buildArtLab({count:40,role:'warrior',stage:0,zoom:1,grades:'mixed'});draw();");await shot('warrior-crowd.png');
  await run("artLab.legacy=true;buildArtLab({count:40,role:'warrior',stage:0,zoom:1,grades:'mixed'});draw();");await shot('warrior-crowd-before.png');
  await run('artLab.legacy=false');
  const structural=await run(`(()=>{
    const scene=characterRenderer.models.warrior.scene;
    const idle0=scene.pose('Idle',0),idleEnd=scene.pose('Idle',2.8);
    const loop=Math.max(...idle0.flatMap((p,i)=>p.q.map((v,j)=>Math.abs(v-idleEnd[i].q[j]))));
    const poses=['Idle','Walk','Attack'].map(clip=>scene.sample(clip,.15));
    const blend=scene.sample('Walk',.2,{clip:'Idle',time:.4,amount:.5});
    const skinned=poses.every(p=>p.every(n=>n.joints?.length===320));
    const finite=poses.concat([blend]).every(p=>p.every(n=>[...n.matrix,...n.joints].every(Number.isFinite)));
    const physical=Array.from({length:11},(_,i)=>radOf({id:1,grade:i+1}));
    artLab.legacy=false;const visual=Array.from({length:11},(_,i)=>arenaUnitRadius({grade:i+1}));
    const p=screenToWorld(123,231),s=worldToScreen(p.x,p.y);
    return {loop,skinned,finite,physical,visualRatio:visual[10]/visual[0],inverseError:Math.hypot(s.x-123,s.y-231),glError:characterRenderer.gl.getError()};})()`);
  if(structural.loop>1e-5||!structural.skinned||!structural.finite||structural.glError||structural.inverseError>1e-7)throw Error(JSON.stringify(structural));
  // 실측은 rAF 프레임 간격과 JS draw 시간을 구분하며 매 조건 캐시를 비운다.
  const benchmarks=[];
  for(const spec of [{label:'기존 15/24',legacy:true,fps:15,dirs:24},{label:'V2 15/24',legacy:false,fps:15,dirs:24},{label:'V2 30/48',legacy:false,fps:30,dirs:48}]){
    console.log('측정 중',spec.label);
    benchmarks.push(await run(`(async()=>{artLab.legacy=${spec.legacy};artLab.motion='Walk';buildArtLab({count:40,role:'warrior',grades:'mixed',enemies:90,stage:0,zoom:1});characterRenderer.configure({poseFPS:${spec.fps},directions:${spec.dirs},maxEntries:256});
      const frames=[],drawTimes=[];let last=await new Promise(__nativeRAF);let started=performance.now();
      for(let i=0;i<600;i++){const now=await new Promise(__nativeRAF);const dt=(now-last)/1000;last=now;updateArtLab(Math.min(.1,dt));const before=performance.now();draw();const cost=performance.now()-before;if(i>=30){frames.push(dt*1000);drawTimes.push(cost);}}
      const q=(a,p)=>[...a].sort((x,y)=>x-y)[Math.floor((a.length-1)*p)];
      return {label:'${spec.label}',frames:frames.length,elapsedMs:performance.now()-started,fps:1000/(frames.reduce((s,v)=>s+v,0)/frames.length),frameMedianMs:q(frames,.5),frameP95Ms:q(frames,.95),drawMedianMs:q(drawTimes,.5),drawP95Ms:q(drawTimes,.95),cache:characterRenderer.stats(),jsHeapBytes:performance.memory?.usedJSHeapSize||null};})()`));
  }
  for(const mode of ['Idle','Attack','MixedTurn']){
    console.log('추가 측정',mode);
    benchmarks.push(await run(`(async()=>{artLab.legacy=false;artLab.motion='${mode}'==='MixedTurn'?'Walk':'${mode}';buildArtLab({count:40,role:'${mode}'==='MixedTurn'?'mixed':'warrior',grades:'mixed',enemies:90,stage:5,zoom:1});characterRenderer.configure({poseFPS:30,directions:48,maxEntries:256});
      const frames=[],costs=[];let last=await new Promise(__nativeRAF);
      for(let i=0;i<600;i++){const now=await new Promise(__nativeRAF),dt=(now-last)/1000;last=now;updateArtLab(Math.min(.1,dt));if('${mode}'==='MixedTurn')units.forEach((u,j)=>u.face=artLab.time*1.1+j*.08);
        const before=performance.now();draw();if(i>=30){frames.push(dt*1000);costs.push(performance.now()-before);}}
      const q=(a,p)=>[...a].sort((x,y)=>x-y)[Math.floor((a.length-1)*p)];return {label:'V2 30/48 ${mode} 최종 지점',frames:frames.length,fps:1000/(frames.reduce((a,b)=>a+b)/frames.length),frameMedianMs:q(frames,.5),frameP95Ms:q(frames,.95),drawMedianMs:q(costs,.5),drawP95Ms:q(costs,.95),cache:characterRenderer.stats(),jsHeapBytes:performance.memory?.usedJSHeapSize||null};})()`));
  }
  const scenarios=await run(`(()=>{const results=[];
    for(const count of [1,10,20,40])for(const stage of [0,5])for(const zoom of [1,2.4]){
      buildArtLab({count,stage,zoom,role:'mixed',enemies:90});artLab.motion='Walk';updateArtLab(.02);draw();
      results.push({count,stage,zoom,actual:units.length,enemies:enemies.length,fit:camera.fitScale,radius:arenaUnitRadius({grade:1}),glError:characterRenderer.gl.getError()});}
    return results;})()`);
  if(scenarios.some(s=>s.count!==s.actual||s.enemies!==91||s.glError))throw Error('시험 장면 생성 실패');
  // 동일 커밋 8536e3f의 게임을 같은 시드/조작/고정 시간 간격으로 비교한다.
  const baseline=execFileSync('git',['show','8536e3f:index.html'],{cwd:root,encoding:'utf8'});
  const old=(path)=>execFileSync('git',['show','8536e3f:'+path],{cwd:root,encoding:'utf8'});
  let html=baseline.replace('<head>','<head><base href="'+file('')+'/">');
  html=html.replace('<script src="assets/characters/gltf.js"></script>','<script>'+old('assets/characters/gltf.js')+'</script>');
  html=html.replace('<script src="assets/characters/renderer.js"></script>','<script>'+old('assets/characters/renderer.js')+'</script>');
  html=html.replace('<script src="assets/characters/models.js"></script>','<script>'+old('assets/characters/models.js')+'</script>');
  const basePath=join(profile,'baseline.html');await writeFile(basePath,html);
  const scenario=`(()=>{startRun('V2-동일조건',0);auto.on=false;for(let i=0;i<15;i++)buyCitizen();setMode('attack');
    for(let i=0;i<1800;i++){if(i===900)setMode('hold');step(1/60);}
    return JSON.stringify({units,enemies,base,buildings,mineral,kills,stage,playTime});})()`;
  await open(pathToFileURL(basePath).href);const before=await run(scenario);
  benchmarks.unshift(await run(`(async()=>{
    stage=0;beginBattleView();units=[];enemies=[];flashes=[];nextId=1;
    const area=camera.area,center=fromBattle(area,(area.minAlong+area.maxAlong)*.5,0);
    for(let i=0;i<40;i++){const along=(Math.floor(i/8)-2)*32,across=(i%8-3.5)*32;
      const u=makeUnit(i%11+1,center.x+area.fx*along-area.fy*across,center.y+area.fy*along+area.fx*across);u.group='warrior';u.hp=u.maxHp*.8;u.face=Math.atan2(area.fy,area.fx);u.labStart={x:u.x,y:u.y};units.push(u);}
    for(let i=0;i<90;i++){const p=fromBattle(area,Math.min(area.maxAlong-20,(area.minAlong+area.maxAlong)*.5+115+Math.floor(i/15)*14),(i%15-7)*15);spawnEnemy([p.x,p.y]);}spawnBoss(stage);renderList();
    const r=characterRenderer,native=r.sprite.bind(r),metrics={hits:0,misses:0,generatedMs:0,maxMissMs:0};r.cache.clear();
    r.sprite=(role,angle=0,clip='Idle',time=0)=>{const steps=24,index=((Math.round(angle/(Math.PI*2)*steps)%steps)+steps)%steps;
      const a=r.models[role].scene.animations.find(a=>a.name===clip),frames=a?Math.max(1,Math.ceil(a.duration*15)):1;
      const frame=a?Math.min(frames-1,Math.floor(Math.max(0,time)/a.duration*frames)):0,key=role+':'+index+':'+clip+':'+frame,hit=r.cache.has(key),start=performance.now();
      const result=native(role,angle,clip,time);if(hit)metrics.hits++;else{metrics.misses++;const elapsed=performance.now()-start;metrics.generatedMs+=elapsed;metrics.maxMissMs=Math.max(metrics.maxMissMs,elapsed);}return result;};
    const frames=[],costs=[];let last=await new Promise(__nativeRAF),clock=0;
    for(let i=0;i<600;i++){const now=await new Promise(__nativeRAF),dt=(now-last)/1000;last=now;clock+=dt;playTime+=dt;
      units.forEach(u=>{motionOf(u).moving=true;const shift=Math.sin(clock*.65)*35;u.x=u.labStart.x+area.fx*shift;u.y=u.labStart.y+area.fy*shift;u.face=Math.atan2(area.fy,area.fx)+(Math.cos(clock*.65)<0?Math.PI:0);});
      const start=performance.now();draw();if(i>=30){frames.push(dt*1000);costs.push(performance.now()-start);}}
    const q=(a,p)=>[...a].sort((x,y)=>x-y)[Math.floor((a.length-1)*p)];
    return {label:'8536e3f 원본 렌더러 15/24',frames:frames.length,fps:1000/(frames.reduce((a,b)=>a+b)/frames.length),frameMedianMs:q(frames,.5),frameP95Ms:q(frames,.95),drawMedianMs:q(costs,.5),drawP95Ms:q(costs,.95),cache:{...metrics,hitRate:metrics.hits/(metrics.hits+metrics.misses),entries:r.cache.size,pixelBytes:r.cache.size*192*256*4},jsHeapBytes:performance.memory?.usedJSHeapSize||null};})()`));
  await run('draw();renderHud()');await shot('original-renderer-crowd.png');
  await open(file('index.html'));const after=await run(scenario);
  const gameplayEqual=before===after;
  // CDP 네이티브 입력으로 휠·드래그·놓기·좌표 역변환·선택을 확인한다.
  await run("units=[makeUnit(1,BX,BY)];renderList();beginBattleView();draw();");
  const rect=await run('field.getBoundingClientRect().toJSON()');const x=rect.left+rect.width/2,y=rect.top+rect.height/2;
  const mouse=(type,px,py,extra={})=>send('Input.dispatchMouseEvent',{type,x:px,y:py,...extra});
  const origin=await run('({x:camera.x,y:camera.y})');
  await mouse('mousePressed',x,y,{button:'left',buttons:1,clickCount:1});await mouse('mouseMoved',x+80,y+30,{buttons:1});await mouse('mouseReleased',x+80,y+30,{button:'left',buttons:0,clickCount:1});
  const fixedAtDefault=await run(`camera.x===${origin.x}&&camera.y===${origin.y}`);
  await mouse('mouseWheel',x,y,{deltaY:-600,deltaX:0});await run('for(let i=0;i<80;i++)updateCamera(1/60)');
  const zoomed=await run('camera.zoom');
  await mouse('mousePressed',x,y,{button:'left',buttons:1,clickCount:1});await mouse('mouseMoved',x+80,y+30,{buttons:1});await mouse('mouseReleased',x+80,y+30,{button:'left',buttons:0,clickCount:1});
  const panned=await run('camera.panX<0&&camera.panY<0&&drag===null');
  const selection=await run(`(()=>{const u=units[0],p=worldToScreen(u.x,u.y);inspectArenaUnit({x:p.x,y:p.y-arenaUnitRadius(u)*1.8});return !!document.querySelector('#rosterList .inspected');})()`);
  await run('camera.targetZoom=1;for(let i=0;i<100;i++)updateCamera(1/60)');
  const restored=await run(`camera.panX===0&&camera.panY===0&&camera.x===${origin.x}&&camera.y===${origin.y}`);
  const animationState=await run(`(()=>{const u=units[0],m=motionOf(u);playTime=10;m.attackAt=10;m.moving=false;const start=characterPose(u).clip;playTime=10.46;const end=characterPose(u).clip;
    const before=m.distance;moveTo(u,u.x+40,u.y, .05);const walked=m.distance>before;const a=characterPose(u);playTime+=.02;const b=characterPose(u);
    return {attackStart:start,attackEnd:end,distanceWalk:walked,blend:!!a.blend&&!!b.blend,phase:m.phase};})()`);
  const cameraChecks={fixedAtDefault,zoomed,panned,selection,restored};
  if(!fixedAtDefault||zoomed<=1||!panned||!selection||!restored||animationState.attackStart!=='Attack'||animationState.attackEnd!=='Idle'||!animationState.distanceWalk)throw Error(JSON.stringify({cameraChecks,animationState}));
  const environment=await run(`(()=>{const gl=characterRenderer.gl,e=gl.getExtension('WEBGL_debug_renderer_info');return {userAgent:navigator.userAgent,dpr:devicePixelRatio,gpu:e?gl.getParameter(e.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER),maxVertexUniforms:gl.getParameter(gl.MAX_VERTEX_UNIFORM_VECTORS)};})()`);
  await open(file('assets/characters/preview.html'));await run('draw()');
  const previewChecks=await run('renderers.map(({role,renderer})=>({role,glError:renderer.gl.getError()}))');
  if(previewChecks.length!==4||previewChecks.some(s=>s.glError))throw Error('모델 검토 화면 오류');
  await open(file('index.html')+'?artTest=1');
  await run('requestAnimationFrame=__nativeRAF;requestAnimationFrame(frame)');await sleep(800);
  const liveLoop=await run('({text:document.querySelector("#artLabControls output").textContent,samples:artLab.samples?.length})');
  const models=JSON.parse(await readFile(join(root,'assets/characters/manifest.json'),'utf8'));
  const report={baselineCommit:'8536e3f',models,structural,gameplayEqual,cameraChecks,animationState,previewChecks,liveLoop,scenarios,environment,benchmarks,errors};
  await writeFile(join(out,'verification.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify(report,null,2));
  if(!gameplayEqual||errors.length)process.exitCode=1;
}finally{ws?.close();proc.kill();}
