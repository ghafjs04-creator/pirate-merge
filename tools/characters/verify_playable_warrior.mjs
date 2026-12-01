// 기본 시작 화면에서 번들에 들어 있는 전사를 그대로 검증한다.
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';

async function testLiveCamera({open,page,run,send}){
  await open(page);
  const point=await run(`(()=>{
    $('go').click();
    window.requestAnimationFrame=window.__testRAF;
    requestAnimationFrame(frame);
    window.pointerEvents=[];
    for(const type of ['pointerdown','pointermove','pointerup','lostpointercapture'])
      field.addEventListener(type,e=>pointerEvents.push([e.type,e.clientX,e.clientY,e.isPrimary,e.buttons,drag?.moved,camera.panX,camera.panY]));
    const rect=field.getBoundingClientRect();
    return {x:rect.left+rect.width*.45,y:rect.top+rect.height*.40};
  })()`);
  const input=(type,opts={})=>send('Input.dispatchMouseEvent',{type,...point,...opts});
  const waitFor=condition=>run(`new Promise(resolve=>{
    const until=performance.now()+5000;
    function check(){
      if(${condition})resolve(true);
      else if(performance.now()>until)resolve(false);
      else requestAnimationFrame(check);
    }
    check();
  })`);
  const yaw=await run("modelYaw(.8,'warrior')");
  await input('mouseMoved');
  await input('mouseWheel',{deltaX:0,deltaY:-450});
  const zoomIn=await waitFor('camera.zoom>1.98');
  await input('mousePressed',{button:'left',buttons:1,clickCount:1});
  await input('mouseMoved',{x:point.x+18,y:point.y+9,button:'left',buttons:1});
  await input('mouseMoved',{x:point.x+54,y:point.y+27,button:'left',buttons:1});
  await input('mouseReleased',{x:point.x+54,y:point.y+27,button:'left',clickCount:1});
  const dragPan=await run('Math.abs(camera.panX)>2 && Math.abs(camera.panY)>2 && drag===null');
  const sameYaw=Math.abs(await run("modelYaw(.8,'warrior')")-yaw)<1e-8;
  await input('mouseWheel',{deltaX:0,deltaY:450});
  const restored=await waitFor('Math.abs(camera.zoom-1)<.001 && Math.hypot(camera.panX,camera.panY)<.001');
  const running=await run("state==='play' && playTime>.25 && characterRenderer.gl.getError()===0");
  const checks={running,zoomIn,dragPan,sameYaw,restored};
  if(!Object.values(checks).every(Boolean))throw Error('실제 프레임 및 카메라 입력 '+JSON.stringify({
    checks,field:await run("({events:pointerEvents,shopHidden:$('shop').hidden,state,locked:camera.locked})")}));
  return checks;
}

export async function verifyPlayableWarrior({root,run,errors,open,page,send}){
  const out=join(root,'docs/character-previews/warrior-motion');
  const manifest=JSON.parse(await readFile(join(root,'assets/characters/manifest.json'),'utf8'));
  const info=await run(`(()=>{
    if(!characterRenderer||artLab.enabled||$('go').disabled)throw Error('일반 시작 화면 초기화 실패');
    const scene=characterRenderer.models.warrior.scene;
    return {hash:CharacterModelStats.warrior.sha256,triangles:CharacterModelStats.warrior.triangles,
      clips:Object.fromEntries(scene.animations.map(a=>[a.name,a.duration])),joints:scene.skins[0].joints.length,meshes:scene.meshes.length};
  })()`);
  if(info.hash!==manifest.warrior.sha256||info.joints!==23||info.meshes!==3||info.triangles!==8412||
    Object.entries({Idle:2.8,Walk:.64,Attack:.96}).some(([k,t])=>Math.abs((info.clips[k]??0)-t)>.001))throw Error(JSON.stringify(info));
  const result=await run(`(()=>{
    // 같은 최초 추첨을 재현한 다음 정상 난수 함수를 복원한다.
    const random=Math.random;
    try{Math.random=()=>.321123;$('go').click();}finally{Math.random=random;}
    if($('autoOn').checked)$('autoOn').click();
    for(let i=0;i<16;i++)$('buy').click();
    const warriors=units.filter(u=>u.group==='warrior');
    if(!warriors.length)throw Error('일반 추첨에서 전사가 나오지 않음');
    const seen=new Set(warriors.map(u=>characterPose(u).clip));
    $('attack').click();
    let impact=false,fieldImage;
    for(let i=0;i<5400&&state==='play';i++){
      step(1/60);
      for(const u of units.filter(u=>u.group==='warrior')){
        const pose=characterPose(u);
        seen.add(pose.clip);
        if(pose.clip==='Attack'&&!impact){impact=true;draw();renderHud();fieldImage=field.toDataURL();}
      }
      if(impact&&i>900)break;
    }
    $('hold').click();step(1/60);draw();renderHud();
    if(!impact||mode!=='hold'||!['Idle','Walk','Attack'].every(k=>seen.has(k)))throw Error('실제 전투 상태 확인 실패 '+[...seen]);
    return {seed:run.seed,recruited:16,warriors:warriors.length,states:[...seen],simulatedSeconds:playTime,
      retreat:mode==='hold',glError:characterRenderer.gl.getError(),fieldImage};
  })()`);
  const save=(name,data)=>writeFile(join(out,name),Buffer.from(data.split(',')[1],'base64'));
  await save('playable-battle.png',result.fieldImage);
  delete result.fieldImage;
  const poses=await run(`(()=>{
    const r=characterRenderer,scene=r.models.warrior.scene;
    const sheet=document.createElement('canvas');sheet.width=1080;sheet.height=384;
    const ctx=sheet.getContext('2d');ctx.fillStyle='#22313a';ctx.fillRect(0,0,1080,384);
    r.canvas.width=340;r.canvas.height=340;
    const samples=[['Idle',0,'대기'],['Walk',.15,'이동'],['Attack',.54,'공격']];
    const changes={};
    for(const [i,[clip,t,label]] of samples.entries()){
      const m=scene.sample(clip,t),later=scene.sample(clip,clip==='Idle'?.7:clip==='Walk'?.45:.42);
      const delta=m.reduce((max,n,j)=>Math.max(max,...n.joints.map((v,k)=>Math.abs(v-later[j].joints[k]))),0);
      if(!Number.isFinite(delta)||delta<.001)throw Error('움직이지 않는 클립 '+clip);
      changes[clip]=delta;
      r.render('warrior',-.55,.30,.90,clip,t);ctx.drawImage(r.canvas,360*i+10,0);
      ctx.fillStyle='#f5e7cf';ctx.font='20px system-ui';ctx.textAlign='center';ctx.fillText(label,360*i+180,366);
    }
    const canvas=document.createElement('canvas');canvas.width=192;canvas.height=256;
    const probe=canvas.getContext('2d',{willReadFrequently:true});
    const clipped=[];
    r.canvas.width=192;r.canvas.height=256;
    const attack=scene.animations.find(a=>a.name==='Attack');
    const frames=Math.ceil(attack.duration*r.settings.poseFPS);
    const samplesAtCacheRate=Array.from({length:frames},(_,i)=>['Attack',(i+.5)*attack.duration/frames]);
    for(const [clip,t] of [['Idle',0],['Walk',.15],['Walk',.45],...samplesAtCacheRate]){
      for(let i=0;i<48;i++){
        const sprite=r.sprite('warrior',i*Math.PI/24,clip,t);
        probe.clearRect(0,0,192,256);probe.drawImage(sprite,0,0);
        const data=probe.getImageData(0,0,192,256).data;
        const sides=Array.from({length:256},(_,y)=>Math.max(data[4*192*y+3],data[4*(192*y+191)+3]));
        const caps=Array.from({length:192},(_,x)=>Math.max(data[4*x+3],data[4*(192*255+x)+3]));
        if(sides.some(a=>a>127)||caps.some(a=>a>127))
          clipped.push([clip,t,i]);
      }
    }
    return {image:sheet.toDataURL(),changes,clipped};
  })()`);
  await save('playable-poses.png',poses.image);
  const enemyDirections=await run(`(()=>{
    const center=camera.origin, normalDraw=drawEnemy, bossDraw=drawBoss;
    enemies=[];spawnEnemy([center.x,center.y]);spawnBoss(stage);
    const seen={},errors=[];
    drawEnemy=e=>{seen.regular=e.face;normalDraw(e);};
    drawBoss=e=>{seen.boss=e.face;bossDraw(e);};
    try{
      for(let i=0;i<8;i++){
        const angle=i*Math.PI/4;
        for(const e of enemies){
          e.x=center.x;e.y=center.y;
          const x=e.x+100*Math.cos(angle),y=e.y+100*Math.sin(angle);
          for(let k=0;k<48;k++){moveTo(e,x,y,1/60);finishUnitMotion(e,1/60);}
        }
        drawArena();
        const start=worldToScreen(center.x,center.y);
        const end=worldToScreen(center.x+Math.cos(angle),center.y+Math.sin(angle));
        const expected=Math.atan2(end.y-start.y,end.x-start.x);
        for(const kind of ['regular','boss']){
          const diff=seen[kind]-expected;
          errors.push(Math.abs(Math.atan2(Math.sin(diff),Math.cos(diff))*180/Math.PI));
        }
      }
    }finally{drawEnemy=normalDraw;drawBoss=bossDraw;}
    return {cases:errors.length,maxDegrees:Math.max(...errors)};
  })()`);
  if(enemyDirections.cases!==16||!Number.isFinite(enemyDirections.maxDegrees)||enemyDirections.maxDegrees>.01)throw Error(JSON.stringify(enemyDirections));
  const crowdUrl=new URL(page);crowdUrl.searchParams.set('artTest','1');
  await open(crowdUrl.href);
  const crowd=await run(`(()=>{
    const result=[];
    for(const stage of [0,5]){
      buildArtLab({role:'warrior',count:40,grades:'mixed',enemies:90,stage,zoom:stage?2.4:1});
      for(const move of ['Idle','Walk','Attack']){
        artLab.motion=move;updateArtLab(.05);draw();
        result.push({clip:move,stage:stage+1,zoom:camera.zoom,warriors:units.filter(u=>u.group==='warrior').length,
          enemies:enemies.length,glError:characterRenderer.gl.getError()});
      }
    }
    return result;
  })()`);
  if(crowd.some(s=>s.warriors!==40||s.enemies!==91||s.glError))throw Error(JSON.stringify(crowd));
  await open(new URL('assets/characters/preview.html',page).href);
  const previewOk=await run(`(()=>{
    const r=renderers.find(v=>v.role==='warrior').renderer;
    for(const name of ['Idle','Walk','Attack']){animation.value=name;animation.onchange();draw();}
    return animation.value==='Attack'&&r.gl.getError()===0&&CharacterModelStats.warrior.sha256===${JSON.stringify(info.hash)};
  })()`);
  if(!previewOk)throw Error('회전·동작 미리보기에서 새 모델 확인 실패');
  const devUrl=new URL(page);devUrl.searchParams.set('dev','1');await open(devUrl.href);
  const devWalk=await run(`(()=>{
    startRun('개발보행',0);
    const u=makeUnit(1,300,300);u.group='warrior';
    moveTo(u,u.x+50,u.y,1/60);finishUnitMotion(u,1/60);
    const pose=characterPose(u);drawUnit(u);
    return {clip:pose.clip,time:pose.time,stride:characterStride(u),glError:characterRenderer.gl.getError()};
  })()`);
  if(devWalk.clip!=='Walk'||!Number.isFinite(devWalk.time)||!(devWalk.stride>0)||devWalk.glError)throw Error(JSON.stringify(devWalk));
  const liveCamera=await testLiveCamera({open,page,run,send});
  await open(new URL('docs/character-previews/warrior-motion/review.html',page).href);
  const review=await run(`Promise.race([(async()=>{
    document.querySelector('details').open=true;
    const images=[...document.images],video=document.querySelector('video');
    await Promise.all(images.map(image=>{image.loading='eager';return image.decode();}));
    if(video.readyState<1)await new Promise(resolve=>video.addEventListener('loadedmetadata',resolve,{once:true}));
    await new Promise(resolve=>{video.addEventListener('seeked',resolve,{once:true});video.currentTime=4;});
    return {images:images.length,videoSeconds:video.duration,width:video.videoWidth,height:video.videoHeight};
  })(),new Promise((_,reject)=>setTimeout(()=>reject(Error('검수 미디어 디코딩 시간 초과')),10000))])`);
  if(review.images!==17||review.videoSeconds!==8||review.width!==960||review.height!==440)throw Error(JSON.stringify(review));
  if(errors.length||result.glError||poses.clipped.length)throw Error(JSON.stringify({errors,result,clipped:poses.clipped}));
  await writeFile(join(out,'playable-check.json'),JSON.stringify({model:info,game:result,jointMatrixChanges:poses.changes,borderClipping:poses.clipped,enemyDirections,crowd,previewOk,devWalk,liveCamera,review,errors},null,2)+'\n');
  console.log(JSON.stringify({model:info,game:result,errors}));
}
