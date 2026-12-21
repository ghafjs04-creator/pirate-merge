// 같은 게임 진입점으로 세계 방향, 전투 상태와 군집 프레임 시간을 검증한다.
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdir,writeFile,mkdtemp} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {tmpdir} from 'node:os';

function setupTrial(){
  startRun('방향재현',0);auto.on=false;
  enemies=[];spawned=curStage().count;
  const center=camera.origin;
  const u=makeUnit(5,center.x,center.y);u.group='warrior';units=[u];
  window.trialUnit=u;
  window.trialCenter={x:u.x,y:u.y};
}
function directionChecks(){
  const u=window.trialUnit,center=window.trialCenter;
  const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
  const degrees=r=>Math.abs(wrap(r))*180/Math.PI;
  const eight=[];
  for(const role of ['warrior','sniper','mage']){
    for(let i=0;i<8;i++){
      u.x=center.x;u.y=center.y;
      const a=Math.PI*i/4;
      u.order={x:u.x+100*Math.cos(a),y:u.y+100*Math.sin(a)};
      for(let k=0;k<50;k++)step(1/60);
      const from=worldToScreen(u.x,u.y);step(1/60);const to=worldToScreen(u.x,u.y);
      const expected=Math.atan2(to.y-from.y,to.x-from.x);
      const yaw=modelYaw(motionOf(u).heading,role);
      const cached=Math.round(yaw/(Math.PI/24))*Math.PI/24;
      const screen=r=>Math.atan2(Math.sin(.51)*Math.cos(r),Math.sin(r));
      eight.push({role,worldDegrees:i*45,worldError:degrees(motionOf(u).heading-a),
        projectedError:degrees(expected-screen(yaw)),cachedError:degrees(expected-screen(cached))});
    }
  }
  const actor={face:0};
  const turnAt=fps=>{
    const m=motionOf(actor);m.heading=0;actor.face=Math.PI;
    for(let i=0;i<fps/5;i++)turnUnit(actor,1/fps);
    return m.heading;
  };
  const reverse=[30,60,120].map(turnAt);
  const heading=motionOf(u).heading;
  const oldYaw=modelYaw(heading,'warrior');
  camera.targetZoom=2.4;for(let i=0;i<90;i++)updateCamera(1/60);
  camera.panX=60;camera.panY=-30;constrainBattlePan();refreshCameraView();
  const cameraError=degrees(oldYaw-modelYaw(heading,'warrior'));
  u.x=center.x;u.y=center.y;u.face=.8;motionOf(u).heading=.8;
  moveTo(u,u.x+.0001,u.y-.0001,1/60);finishUnitMotion(u,1/60);
  const jitter=degrees(motionOf(u).heading-.8);
  const target={x:u.x,y:u.y+8,hp:1e6};
  u.cd=.7;u.aps=1.7;
  for(let i=0;i<40;i++){fight(u,target,1/60,'white');finishUnitMotion(u,1/60);}
  const trackingError=degrees(motionOf(u).heading-Math.PI/2);
  for(let i=1;i<=30;i++){
    const angle=Math.PI/2+i*Math.PI/60;
    target.x=u.x+8*Math.cos(angle);target.y=u.y+8*Math.sin(angle);
    fight(u,target,1/60,'white');finishUnitMotion(u,1/60);
  }
  for(let i=0;i<30;i++){fight(u,target,1/60,'white');finishUnitMotion(u,1/60);}
  const movedTargetError=degrees(motionOf(u).heading-Math.PI);
  const cooldownUnchanged=target.hp===1e6;
  const attackLength=Math.min(.96,CONFIG.characterArt.attackCycleShare/u.aps);
  u.cd=.13;fight(u,target,1/60,'white');
  const before=characterPose(u);
  u.cd=0;fight(u,target,1/60,'white');const at=characterPose(u);
  if(before.clip!=='Attack'||at.clip!=='Attack'||before.time>=at.time||target.hp===1e6)throw Error('접촉 위상 실패');
  playTime+=attackLength+.2;motionOf(u).nextHitIn=Infinity;motionOf(u).moving=false;
  const idle=characterPose(u),held=u.face;
  for(let i=0;i<60;i++)finishUnitMotion(u,1/60);
  const stopError=degrees(motionOf(u).heading-held);
  // 원형 장애물 둘레의 지정 경유점을 따라 기존 이동 명령을 실행한다.
  const radius=42;let curveError=0,closest=Infinity;
  u.x=center.x+radius;u.y=center.y;u.face=Math.PI/2;motionOf(u).heading=u.face;
  for(let k=0;k<240;k++){
    const t=k/240*Math.PI*1.6;
    const x=u.x,y=u.y;
    moveTo(u,center.x+radius*Math.cos(t+.16),center.y+radius*Math.sin(t+.16),1/60);
    finishUnitMotion(u,1/60);
    if(k>30&&Math.hypot(u.x-x,u.y-y)>.01)curveError=Math.max(curveError,degrees(motionOf(u).heading-Math.atan2(u.y-y,u.x-x)));
    closest=Math.min(closest,Math.hypot(u.x-center.x,u.y-center.y));
  }
  // 수정 전에는 충돌로 옆으로 밀려도 이동 명령의 원래 방위가 기록됐다.
  const blocker=makeUnit(5,center.x+10,center.y+5);
  u.x=center.x;u.y=center.y;u.order={x:u.x+100,y:u.y};blocker.order={x:blocker.x,y:blocker.y};
  units=[u,blocker];step(1/60);
  const collisionError=degrees(u.face-Math.atan2(u.y-center.y,u.x-center.x));
  units=[u];u.x=center.x;u.y=center.y;u.face=0;motionOf(u).heading=0;
  u.order={x:center.x-120,y:center.y};
  step(1/60);const firstTurn=degrees(motionOf(u).heading);
  for(let k=0;k<25;k++)step(1/60);
  const reversed=degrees(motionOf(u).heading-Math.PI);
  delete u.order;setMode('hold');[u.x,u.y]=homePosition(0);
  for(let k=0;k<18;k++)step(1/60);
  const stopped=characterPose(u).clip;
  const near={x:u.x+8,y:u.y,hp:1e6};
  u.cd=0;fight(u,near,1/60,'white');
  const instant=characterPose(u);
  const instantContact=instant.clip==='Attack' && !instant.blend && Math.abs(instant.time-.54)<.0001;
  // 시야 끝의 유닛도 전투·회전은 진행하고 스프라이트 요청만 생략돼야 한다.
  const corner=fromBattle(camera.area,camera.area.minAlong,-camera.area.halfWidth);
  u.x=corner.x;u.y=corner.y;u.order={...center};
  let sprites=0;const original=characterRenderer.sprite;
  characterRenderer.sprite=function(...args){sprites++;return original.apply(this,args);};
  const startX=u.x,startY=u.y;
  try{step(1/60);drawArena();}finally{characterRenderer.sprite=original;}
  const offscreen={sprites,distance:Math.hypot(u.x-startX,u.y-startY)};
  return {eight,reverse,cameraError,jitter,trackingError,movedTargetError,cooldownUnchanged,beforeTime:before.time,
    contactTime:at.time,instantContact,idle:idle.clip,stopError,curveError,closest,collisionError,firstTurn,reversed,stopped,offscreen};
}

function movieFrame(i){
  const u=window.trialUnit;
  if(i===0){
    units=[u];enemies=[];spawned=curStage().count;
    u.x=camera.origin.x;u.y=camera.origin.y;
    camera.panX=camera.panY=0;camera.targetZoom=2.25;
    for(let k=0;k<100;k++)updateCamera(1/60);
    window.movieCanvas=document.createElement('canvas');movieCanvas.width=960;movieCanvas.height=440;
  }
  const dir=Math.floor(i/12),a=(-90+dir*45)*Math.PI/180;
  if(i%12===0){
    const p=worldToScreen(u.x,u.y);
    u.order=screenToWorld(p.x+140*Math.cos(a),p.y+140*Math.sin(a));
  }
  for(let k=0;k<5;k++)step(1/60);
  draw();
  const p=worldToScreen(u.x,u.y),pose=characterPose(u),heading=motionOf(u).heading;
  const yaw=modelYaw(heading,'warrior');
  const ctx=movieCanvas.getContext('2d');
  ctx.fillStyle='#192630';ctx.fillRect(0,0,960,440);ctx.drawImage(field,0,0,640,412);
  const sprite=characterRenderer.sprite('warrior',yaw,pose.clip,pose.time,pose.blend);
  const framing=characterRenderer.models.warrior.scene.doc.extras;
  const width=245*.75*framing.spriteWidthFactor,height=245*framing.spriteHeightFactor;
  ctx.drawImage(sprite,800-width/2,205-height/2,width,height);
  ctx.font='bold 21px system-ui';ctx.fillStyle='#f4e6cc';ctx.fillText(['위','오른쪽 위','오른쪽','오른쪽 아래','아래','왼쪽 아래','왼쪽','왼쪽 위'][dir]+' 이동',656,53);
  ctx.font='15px system-ui';ctx.fillText('전장과 같은 프레임의 전사',656,352);
  const start=[p.x*640/840,p.y*412/540];
  function arrow(x,y,length,theta,color){
    ctx.strokeStyle=color;ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(x,y);
    const ex=x+length*Math.cos(theta),ey=y+length*Math.sin(theta);
    ctx.lineTo(ex,ey);ctx.lineTo(ex-8*Math.cos(theta-.45),ey-8*Math.sin(theta-.45));
    ctx.moveTo(ex,ey);ctx.lineTo(ex-8*Math.cos(theta+.45),ey-8*Math.sin(theta+.45));ctx.stroke();
  }
  arrow(...start,39,a,'#79e3e1');arrow(...start,29,Math.atan2(Math.sin(.51)*Math.cos(yaw),Math.sin(yaw)),'#f6bb59');
  ctx.fillStyle='#79e3e1';ctx.fillText('이동 방향',20,433);ctx.fillStyle='#f6bb59';ctx.fillText('모델 정면',112,433);
  return movieCanvas.toDataURL('image/jpeg',.86).split(',')[1];
}

async function crowdBenchmark(mode){
  const turning=mode==='Turning';
  artLab.motion=turning?'Walk':mode;buildArtLab({role:'warrior',count:40,grades:'mixed',enemies:90,stage:0,zoom:1});
  characterRenderer.configure({poseFPS:30,directions:48,maxEntries:256});
  const frames=[],draws=[];let last=await new Promise(__testRAF);
  for(let i=0;i<150;i++){
    const now=await new Promise(__testRAF),dt=(now-last)/1000;last=now;
    const strideDt=1/60;
    if(turning){
      artLab.time+=strideDt;
      for(let j=0;j<units.length;j++){
        const u=units[j],start=j*.84,angle=start+1.20*artLab.time,radius=u.speed/1.20;
        u.x=u.labStart.x+radius*(Math.sin(angle)-Math.sin(start));
        u.y=u.labStart.y+radius*(Math.cos(start)-Math.cos(angle));
        u.face=angle;motionOf(u).distance+=u.speed*strideDt;
        if(typeof turnUnit==='function')turnUnit(u,strideDt);
      }
    }else updateArtLab(strideDt);
    const t=performance.now();draw();
    if(i>=30){frames.push(dt*1000);draws.push(performance.now()-t);}
  }
  const q=(v,k)=>v.slice().sort((a,b)=>a-b)[Math.floor((v.length-1)*k)];
  const gl=characterRenderer.gl,ext=gl.getExtension('WEBGL_debug_renderer_info');
  return {mode,frames:frames.length,fps:1000*frames.length/frames.reduce((a,b)=>a+b),median:q(frames,.5),p95:q(frames,.95),
    drawMedian:q(draws,.5),drawP95:q(draws,.95),cache:characterRenderer.stats(),gpu:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):null};
}

function combatTrace(){
  startRun('워리어-동일조건',0);auto.on=false;
  for(let i=0;i<16;i++)buyCitizen();
  setMode('attack');
  const checkpoints=[];
  for(let i=0;i<1800;i++){
    if(i===930)setMode('hold');
    step(1/60);
    if(i%60===59)checkpoints.push({units:units.map(u=>[u.id,u.group,u.x,u.y,u.hp,u.cd]),enemies:enemies.map(e=>[e.x,e.y,e.hp,e.cd]),base:base.hp,stage,mineral,kills});
  }
  return JSON.stringify(checkpoints);
}

export async function verifyMotion({root,run,open,page,errors}){
  const out=join(root,'docs/character-previews/warrior-motion');
  const temp=await mkdtemp(join(tmpdir(),'warrior-motion-'));
  await run('('+setupTrial.toString()+')()');
  const facing=await run('('+directionChecks.toString()+')()');
  if(facing.eight.some(v=>v.worldError>.1||v.projectedError>.1||v.cachedError>8.5)||
     Math.max(...facing.reverse)-Math.min(...facing.reverse)>1e-6||facing.cameraError>.001||facing.jitter>.001||
     !facing.cooldownUnchanged||facing.trackingError>.1||facing.movedTargetError>.1||facing.stopError>.01||facing.idle!=='Idle'||
     Math.abs(facing.contactTime-.54)>1e-4||!facing.instantContact||facing.collisionError>.001||facing.curveError>12||facing.closest<25||
     facing.firstTurn>=90||facing.reversed>.3||facing.stopped!=='Idle'||facing.offscreen.sprites!==0||facing.offscreen.distance<=0)throw Error(JSON.stringify(facing));
  for(let i=0;i<96;i++){
    const encoded=await run('('+movieFrame.toString()+')('+i+')');
    await writeFile(join(temp,'frame-'+String(i).padStart(3,'0')+'.jpg'),Buffer.from(encoded,'base64'));
  }
  execFileSync('ffmpeg',['-v','error','-y','-framerate','12','-i',join(temp,'frame-%03d.jpg'),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',join(out,'eight-directions.mp4')]);
  const history=join(temp,'previous');
  await mkdir(join(history,'assets/characters'),{recursive:true});
  for(const f of ['index.html','assets/characters/models.js','assets/characters/renderer.js','assets/characters/gltf.js']){
    const data=execFileSync('git',['show','c149809:'+f],{cwd:root,maxBuffer:8_000_000});
    await writeFile(join(history,f),data);
  }
  const report={facing,benchmarks:{},combatHashes:{}};
  for(const [key,url] of [['previous',pathToFileURL(join(history,'index.html')).href],['current',page]]){
    await open(url);
    const trace=await run('('+combatTrace.toString()+')()');
    report.combatHashes[key]=createHash('sha256').update(trace).digest('hex');
    const lab=new URL(url);lab.searchParams.set('artTest','1');await open(lab.href);
    report.benchmarks[key]=[];
    for(const clip of ['Walk','Attack','Turning'])report.benchmarks[key].push(await run('('+crowdBenchmark.toString()+')('+JSON.stringify(clip)+')'));
  }
  if(report.combatHashes.previous!==report.combatHashes.current||errors.length)throw Error(JSON.stringify({errors,hashes:report.combatHashes}));
  report.errors=errors;
  await writeFile(join(out,'motion-check.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({hashes:report.combatHashes,benchmarks:report.benchmarks}));
}
