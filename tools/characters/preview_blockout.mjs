// 게임 파일을 변경하지 않고 메모리에서만 블록아웃을 로드해 실제 축소 시야를 촬영한다.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import {setTimeout as sleep} from 'node:timers/promises';
const variant=process.argv.includes('--armed')?'armed':process.argv.includes('--neutral')?'neutral':null;
const motionTest=process.argv.includes('--motion');
const play=process.argv.includes('--play')||motionTest;
const bodyReview=Boolean(variant)||process.argv.includes('--body');
const root=resolve(import.meta.dirname,'../..');
const out=join(root,'docs/character-previews',...(variant?['warrior-refinement',variant]:[bodyReview?'warrior-body':'warrior-blockout']));
const modelFile=variant?`warrior-${variant}.glb`:bodyReview?'warrior-body-review.glb':'warrior_blockout.glb';
const profile=await mkdtemp(join(tmpdir(),'warrior-blockout-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore',windowsHide:true});
let ws;
try{
  let port;for(let i=0;i<100&&!port;i++){try{port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split(/\r?\n/)[0];}catch{await sleep(100);}}
  if(!port)throw Error('Chrome 실행 실패');
  const targets=await(await fetch('http://127.0.0.1:'+port+'/json/list')).json();
  ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let id=0;const pending=new Map(),errors=[];
  ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const [r,j]=pending.get(m.id);pending.delete(m.id);m.error?j(Error(m.error.message)):r(m.result);}
    if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);
    if(m.method==='Runtime.consoleAPICalled'&&['error','assert'].includes(m.params.type))errors.push(m.params.args.map(a=>a.value||a.description).join(' '));};
  const send=(method,params={})=>new Promise((r,j)=>{pending.set(++id,[r,j]);ws.send(JSON.stringify({id,method,params}));});
  const run=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description);return r.result.value;};
  await send('Page.enable');await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await send('Page.addScriptToEvaluateOnNewDocument',{source:'window.__testRAF=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=()=>0;'});
  const page=play ? (process.env.WARRIOR_TEST_URL||pathToFileURL(join(root,'index.html')).href) : pathToFileURL(join(root,'index.html')).href+'?artTest=1';
  const open=async url=>{
    await send('Page.navigate',{url});
    for(let i=0;i<100;i++){if(await run('document.readyState==="complete" && location.href==='+JSON.stringify(url)))return;await sleep(50);}
    throw Error('검증 화면을 불러오지 못했습니다. '+url);
  };
  await open(page);
  if(motionTest){
    const {verifyMotion}=await import('./verify_warrior_motion.mjs');
    await verifyMotion({root,run,errors,open,page});
  }else if(play){
    const {verifyPlayableWarrior}=await import('./verify_playable_warrior.mjs');
    await verifyPlayableWarrior({root,run,errors,open,page,send});
  }else{
  const encoded=(await readFile(join(out,modelFile))).toString('base64');
  await run('CharacterGLB.warrior='+JSON.stringify(encoded)+';characterRenderer=new CharacterRenderer();');
  const result={status:variant==='armed'?'승인 전 정적 무장 자세':bodyReview?'승인 전 정적 본체':'승인 전 정적 블록아웃',productionFilesChanged:false,cases:[],errors};
  if(variant && await run('characterRenderer.models.warrior.scene.doc.extras.variant')!==variant)throw Error('검토 모델 불일치');
  const cases=bodyReview?[[0,1,1],[0,40,1],[5,40,1],[0,40,2.4]]:[[0,1,1],[0,10,1],[0,40,1],[5,40,1],[0,40,2.4]];
  for(const [stage,count,zoom] of cases){
    await run(`buildArtLab({count:${count},role:'warrior',grades:'1',enemies:90,stage:${stage},zoom:${zoom}});draw();renderHud();`);
    const name=`game-stage-${stage+1}-count-${count}-zoom-${zoom}`;
    if(!bodyReview){
      const whole=await send('Page.captureScreenshot',{format:'png'});
      await writeFile(join(out,name+'.png'),Buffer.from(whole.data,'base64'));
    }
    const data=await run('field.toDataURL()');await writeFile(join(out,name+'-field.png'),Buffer.from(data.split(',')[1],'base64'));
    const info=await run('({units:units.length,enemies:enemies.length,zoom:camera.zoom,radius:arenaUnitRadius(units[0]),glError:characterRenderer.gl.getError()})');
    if(info.units!==count||info.glError)throw Error('장면 검증 실패');result.cases.push({stage:stage+1,count,zoom,...info});
  }
  // 원본 게임의 실제 표시 크기와 확대 비교. 재생용 스프라이트도 그대로 보존한다.
  await run('buildArtLab({count:1,role:"warrior",grades:"1",enemies:0,stage:0,zoom:1});draw();');
  const sprite=await run('characterRenderer.sprite("warrior",-.55,"Idle",0).toDataURL()');
  await writeFile(join(out,'game-sprite.png'),Buffer.from(sprite.split(',')[1],'base64'));
  await writeFile(join(out,'game-check.json'),JSON.stringify(result,null,2)+'\n');
  if(errors.length)throw Error(errors.join('\n'));
  if(bodyReview){
    const {composeBodyReview}=await import('./warrior_body_sheets.mjs');
    await composeBodyReview({root,out,run,variant});
    console.log(JSON.stringify(result));
  }else{
  // 시트는 위에서 생성한 Blender 렌더를 배치한다. 그림의 형태나 재질은 바꾸지 않는다.
  const sheets=[
    {name:'approval-sheet.png',title:'전사 블록아웃 01 · 비율과 실루엣 승인',items:[['레퍼런스','../../../references/characters/warrior_blockout_reference.png'],['정면','front.png'],['측면','side.png'],['후면 (추정)','back.png'],['사선','quarter.png']],width:1800,height:690,crop:true},
    {name:'a-pose-sheet.png',title:'공통 A포즈 · 같은 관절 길이와 머리 비율',items:[['정면','a-front.png'],['측면','a-side.png'],['후면','a-back.png']],width:1920,height:920,guides:true},
    {name:'wire-sheet.png',title:'실제 면 경계 · 분리형 블록아웃 (최종 변형용 면 흐름 미완)',items:[['정면 와이어','wire-front.png'],['사선 와이어','wire-quarter.png']],width:1280,height:900},
    {name:'equipment-sheet.png',title:'장비 분리 · 검 길이 1.85 / 방패 높이 1.08 모델 단위',items:[['대검 (개별 맞춤 시야)','sword.png'],['방패 (개별 맞춤 시야)','shield.png']],width:1280,height:900},
    {name:'game-readability.png',title:'실제 게임 렌더러 · 9급 40명 + 적 90명과 보스 · 기본 배율',items:[['첫 지점 · 원본 840×540','game-stage-1-count-40-zoom-1-field.png'],['최종 지점 · 원본 840×540','game-stage-6-count-40-zoom-1-field.png']],width:1720,height:670,native:true}
  ];
  for(const sheet of sheets){
    const urls=await Promise.all(sheet.items.map(async([label,name])=>({label,name,url:'data:image/png;base64,'+(await readFile(resolve(out,name))).toString('base64')})));
    const data=await run(`(async()=>{
      const spec=${JSON.stringify({...sheet,items:undefined})},urls=${JSON.stringify(urls)};
      const c=document.createElement('canvas');c.width=spec.width;c.height=spec.height;const p=c.getContext('2d');
      p.fillStyle='#17232c';p.fillRect(0,0,c.width,c.height);p.fillStyle='#f4e6cc';p.font='bold 25px system-ui';p.fillText(spec.title,24,42);
      const col=c.width/urls.length;
      for(let i=0;i<urls.length;i++){
        const entry=urls[i],im=new Image();im.src=entry.url;await im.decode();
        let crop=[0,0,im.width,im.height];
        if(spec.crop){
          if(i===0)crop=[0,30,im.width,575];
          else{const scan=document.createElement('canvas');scan.width=im.width;scan.height=im.height;const q=scan.getContext('2d');q.drawImage(im,0,0);const pixels=q.getImageData(0,0,im.width,im.height).data;
            let x0=im.width,y0=im.height,x1=0,y1=0;for(let y=0;y<im.height;y++)for(let x=0;x<im.width;x++){const n=(y*im.width+x)*4;
              if(Math.abs(pixels[n]-pixels[0])+Math.abs(pixels[n+1]-pixels[1])+Math.abs(pixels[n+2]-pixels[2])>28){x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);}}
            crop=[Math.max(0,x0-12),Math.max(0,y0-12),Math.min(im.width,x1-x0+24),Math.min(im.height,y1-y0+24)];}
        }
        const factor=spec.native ? 1 : spec.crop ? .70 : Math.min((col-24)/crop[2],(c.height-160)/crop[3]),w=crop[2]*factor,h=crop[3]*factor;
        const x=i*col+(col-w)/2,y=spec.crop?c.height-100-h:88+(c.height-160-h)/2;p.drawImage(im,...crop,x,y,w,h);
        p.fillStyle='#e1d8c5';p.font='20px system-ui';p.fillText(entry.label,i*col+18,c.height-38);
        if(spec.guides){p.font='12px system-ui';p.strokeStyle='#e1c68e77';p.fillStyle='#ffe1a1';
          for(const [z,label] of [[2.15,'머리 기준 높이'],[1.70,'머리 아래'],[1.54,'어깨 축'],[.98,'허리'],[.90,'다리 시작'],[.015,'발바닥']]){
            const gy=y+(380-(z-1.15)*760/2.9)*factor;p.setLineDash([5,5]);p.beginPath();p.moveTo(x,gy);p.lineTo(x+w,gy);p.stroke();p.fillText(label,x+4,gy-4);}
          p.setLineDash([]);}
      }
      return c.toDataURL();})()`);
    await writeFile(join(out,sheet.name),Buffer.from(data.split(',')[1],'base64'));
  }
  console.log(JSON.stringify(result));
  }
  }
}finally{ws?.close();chrome.kill();}
