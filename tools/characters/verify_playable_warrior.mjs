// 기본 시작 화면에서 번들에 들어 있는 전사를 그대로 검증한다.
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';

export async function verifyPlayableWarrior({root,run,errors,open,page}){
  const out=join(root,'docs/character-previews/warrior-refinement');
  const manifest=JSON.parse(await readFile(join(root,'assets/characters/manifest.json'),'utf8'));
  const info=await run(`(()=>{
    if(!characterRenderer||artLab.enabled||$('go').disabled)throw Error('일반 시작 화면 초기화 실패');
    const scene=characterRenderer.models.warrior.scene;
    return {hash:CharacterModelStats.warrior.sha256,triangles:CharacterModelStats.warrior.triangles,
      clips:Object.fromEntries(scene.animations.map(a=>[a.name,a.duration])),joints:scene.skins[0].joints.length,meshes:scene.meshes.length};
  })()`);
  if(info.hash!==manifest.warrior.sha256||info.joints!==20||info.meshes!==3||info.triangles!==8412||
    Object.entries({Idle:2.8,Walk:.60,Attack:.45}).some(([k,t])=>Math.abs((info.clips[k]??0)-t)>.001))throw Error(JSON.stringify(info));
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
    const samples=[['Idle',0,'대기'],['Walk',.15,'이동'],['Attack',.015,'공격']];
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
    for(const [clip,t] of [['Idle',0],['Walk',.15],['Walk',.45],['Attack',0],['Attack',.12]]){
      for(let i=0;i<48;i++){
        const sprite=r.sprite('warrior',i*Math.PI/24,clip,t);
        probe.clearRect(0,0,192,256);probe.drawImage(sprite,0,0);
        const data=probe.getImageData(0,0,192,256).data;
        if(Array.from({length:256},(_,y)=>Math.max(data[4*192*y+3],data[4*(192*y+191)+3])).some(a=>a>127))
          clipped.push([clip,t,i]);
      }
    }
    return {image:sheet.toDataURL(),changes,clipped};
  })()`);
  await save('playable-poses.png',poses.image);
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
  if(errors.length||result.glError||poses.clipped.length)throw Error(JSON.stringify({errors,result,clipped:poses.clipped}));
  await writeFile(join(out,'playable-check.json'),JSON.stringify({model:info,game:result,jointMatrixChanges:poses.changes,sideClipping:poses.clipped,crowd,previewOk,errors},null,2)+'\n');
  console.log(JSON.stringify({model:info,game:result,errors}));
}
