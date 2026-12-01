// 중립 자세 원화와 Blender의 실제 알파 실루엣을 공통 바닥선·높이에 맞춰 비교한다.
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';

const directions=[['front','정면'],['left','좌측면'],['back','후면'],['right','우측면'],
  ['front-left','정면 좌측 45°'],['front-right','정면 우측 45°'],['back-left','후면 좌측 45°'],['back-right','후면 우측 45°']];
const referenceViews=[
  {key:'front',center:224,start:14,stop:431,top:171},
  {key:'left',center:586,start:464,stop:716,top:171},
  {key:'back',center:943,start:738,stop:1149,top:163},
  {key:'right',center:1282,start:1158,stop:1401,top:171},
];
// 정면 원화에서 판독한 점과 모델의 조형 기준점. 가려진 관절은 추정값이다.
const landmarks=[
  ['턱 아래',[225,349],[224,350]],['어깨 중심',[113,398],[103,401]],
  ['팔꿈치',[75,478],[74,478]],['손목',[48,583],[45,589]],
  ['손끝',[57,673],[60,671]],['버클 중심',[229,520],[230,519]],
  ['허벅지 시작',[168,610],[170,606]],['무릎',[161,721],[161,718]],
  ['발목',[138,842],[133,841]],['발바닥',[127,895],[123,895]],
];

export async function composeBodyReview({root,out,run,variant=null}){
  async function image(path){return 'data:image/png;base64,'+(await readFile(path)).toString('base64');}
  async function save(name,data){await writeFile(join(out,name),Buffer.from(data.split(',')[1],'base64'));}
  const names=[...directions.map(([key])=>key),'head','fur','hand','costume','boots','clay-front','clay-quarter',
    'wire-front','wire-quarter','first-pass-front','first-pass-left'];
  const previous=join(root,'docs/character-previews/warrior-body');
  const art=Object.fromEntries(await Promise.all(names.map(async key=>{
    const path=variant&&key.startsWith('first-pass-')?join(previous,key.slice(11)+'.png'):join(out,key+'.png');
    return [key,await image(path)];
  })));
  const armed=variant==='armed';
  const views=armed?[
    {key:'front',center:235,start:7,stop:437,top:197},
    {key:'left',center:588,start:390,stop:710,top:197},
    {key:'back',center:925,start:729,stop:1143,top:197},
    {key:'right',center:1273,start:1149,stop:1445,top:197},
  ]:referenceViews;
  const geometry=JSON.parse(await readFile(join(out,'model-check.json'),'utf8'));
  const reference=await image(join(root,geometry.input));
  const floor=armed?823:895;
  const points=armed?[]:landmarks.map(([name,ref,model])=>[name,ref,
    variant&&name==='어깨 중심'?[102,392]:variant&&name==='팔꿈치'?[72,478]:model]);
  const report=await run(`(async()=>{
    const source=${JSON.stringify(reference)},art=${JSON.stringify(art)},views=${JSON.stringify(views)},geom=${JSON.stringify(geometry)};
    const armed=${armed},floor=${floor};
    const load=async src=>{const im=new Image();im.src=src;await im.decode();return im;};
    const ref=await load(source);
    const images=Object.fromEntries(await Promise.all(Object.entries(art).map(async ([k,v])=>[k,await load(v)])));
    function canvas(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
    function sheet(w,h,title){const c=canvas(w,h),p=c.getContext('2d');p.fillStyle='#18232d';p.fillRect(0,0,w,h);p.fillStyle='#f1e6d6';p.font='bold 26px system-ui';p.fillText(title,20,39);return c;}
    function label(p,t,x,y){p.fillStyle='#f1e6d6';p.font='19px system-ui';p.fillText(t,x,y);}
    const w=560,h=700,ground=geom.orthographic.ground_from_top_px;
    const scaleHeight=2.48*h/geom.orthographic.world_height;
    const frames={},metrics={};
    const landmarks=${JSON.stringify(points)};
    // 원화 마스크는 따뜻한 흰 배경과 명도·색 차이를 이용한 근사치다.
    function sourceMask(pixels){
      const possible=new Uint8Array(w*h),mask=new Uint8Array(w*h);
      for(let i=0;i<possible.length;i++){
        const k=i*4, r=pixels[k], g=pixels[k+1], b=pixels[k+2];
        if(pixels[k+3]>200 && (armed ? (r<232 || g-b>19 || r-g>37) : (r<238 || (g-b>35 && r-b>54))))possible[i]=1;
      }
      if(armed){
        // 밝은 털·금발이 어두운 의상에서 끊기는 시트다. 작은 고립 잡음만 걸러 내고
        // 남은 모든 큰 성분을 사용하며 배경에서 닿지 않는 밝은 내부 픽셀을 복원한다.
        const seen=new Uint8Array(w*h);
        function flood(start,allowed,visited){
          const queue=[start];visited[start]=1;
          for(let k=0;k<queue.length;k++){
            const i=queue[k],x=i%w;
            for(const j of [x?i-1:-1,x<w-1?i+1:-1,i-w,i+w]){
              if(j>=0&&j<w*h&&!visited[j]&&allowed(j)){visited[j]=1;queue.push(j);}
            }
          }
          return queue;
        }
        for(let i=0;i<w*h;i++){
          if(!possible[i]||seen[i])continue;
          const component=flood(i,j=>possible[j],seen);
          if(component.length>=90)for(const j of component)mask[j]=1;
        }
        const outside=new Uint8Array(w*h);
        flood(0,j=>!mask[j],outside);
        for(let i=0;i<w*h;i++)if(!outside[i])mask[i]=1;
        return mask;
      }
      const queue=[];
      for(let y=250;y<=475;y+=25){const i=y*w+280;if(possible[i]&&!mask[i]){mask[i]=1;queue.push(i);}}
      for(let k=0;k<queue.length;k++){
        const i=queue[k],x=i%w;
        for(const j of [x>0?i-1:-1,x<w-1?i+1:-1,i-w,i+w]) if(j>=0&&j<mask.length&&possible[j]&&!mask[j]){mask[j]=1;queue.push(j);}
      }
      return mask;
    }
    function runs(mask,ratio){
      const row=Math.round(ground-scaleHeight*(1-ratio));
      const spans=[];let start=-1;
      for(let x=0;x<=w;x++){
        if(x<w&&mask[row*w+x]){if(start<0)start=x;}
        else if(start>=0){if(x-start>2)spans.push([start,x]);start=-1;}
      }
      return spans;
    }
    const dimensions=[['머리 폭',.16],['어깨·털',.30],['가슴·상완',.37],['팔꿈치 근처',.44],['허리·전완',.49],
      ['손바닥·골반',.62],['손끝·허벅지',.68],['무릎',.76],['종아리',.87],['부츠 앞코',.97]];
    function widths(spans){
      if(!spans.length)return {outer:0,center:0,regions:[]};
      const middle=spans.find(([a,b])=>a<=280&&b>=280);
      return {outer:spans.at(-1)[1]-spans[0][0],center:middle?middle[1]-middle[0]:null,regions:spans.map(([a,b])=>b-a)};
    }
    for(const v of views){
      const refPanel=canvas(w,h),rp=refPanel.getContext('2d');
      const scale=scaleHeight/(floor-v.top);
      function strip(left,right,top,bottom){
        rp.drawImage(ref,left,top,right-left,bottom-top,280+(left-v.center)*scale,ground+(top-floor)*scale,(right-left)*scale,(bottom-top)*scale);
      }
      if(armed && (v.key==='front'||v.key==='left')){
        strip(v.key==='front'?v.start:390,v.key==='front'?392:v.stop,v.top,405);
        strip(v.key==='front'?v.start:440,v.key==='front'?437:v.stop,405,floor);
      } else strip(v.start,v.stop,v.top,floor);
      const p=rp.getImageData(0,0,w,h).data,a=sourceMask(p);
      const modelPanel=canvas(w,h),mp=modelPanel.getContext('2d');mp.drawImage(images[v.key],0,0);
      const q=mp.getImageData(0,0,w,h).data,b=new Uint8Array(w*h);
      let intersect=0,union=0;
      const silhouette=canvas(w,h),sp=silhouette.getContext('2d'),mask=sp.createImageData(w,h);
      const overlay=canvas(w,h),op=overlay.getContext('2d');op.drawImage(refPanel,0,0);op.globalAlpha=.48;op.drawImage(modelPanel,0,0);op.globalAlpha=1;
      for(let i=0;i<b.length;i++){
        b[i]=q[i*4+3]>128?1:0;
        if(!a[i]&&!b[i])continue;
        union++;
        if(a[i]&&b[i])intersect++;
        const color=a[i]&&b[i]?[220,200,161]:a[i]?[246,147,89]:[92,206,220];
        mask.data.set([...color,255],i*4);
      }
      sp.putImageData(mask,0,0);
      if(v.key==='front'){
        for(const [_,source,model] of landmarks){
          for(const [[x,y],color] of [[source,'#ff9b65'],[model,'#53d7e9']]){
            op.fillStyle=color;op.beginPath();op.arc(280+(x-224)*scale,ground+(y-895)*scale,3.3,0,Math.PI*2);op.fill();
          }
        }
      }
      frames[v.key]=[refPanel,modelPanel,silhouette,overlay];
      metrics[v.key]={silhouetteIoU:intersect/union,sourceHeight:floor-v.top,sourceCenterX:v.center,
        rows:dimensions.map(([name,ratio])=>({name,ratio,reference:widths(runs(a,ratio)),model:widths(runs(b,ratio))}))};
    }
    const compare=sheet(1640,2120,'정사영 비교 · 같은 높이와 바닥선');
    const cp=compare.getContext('2d');
    const labels=['원화','Blender 렌더','실루엣 · 주황 원화 / 청록 모델','반투명 겹침'];
    labels.forEach((x,i)=>label(cp,x,20+i*410,78));
    views.forEach((v,row)=>frames[v.key].forEach((im,i)=>{
      const x=20+i*410,y=100+row*505;
      cp.fillStyle='#283642';cp.fillRect(x,y,382,478);cp.drawImage(im,x,y,382,478);
      cp.strokeStyle='#c8cec88c';cp.setLineDash([5,5]);cp.beginPath();cp.moveTo(x,y+ground*478/h);cp.lineTo(x+382,y+ground*478/h);cp.stroke();cp.setLineDash([]);
      if(i===0)label(cp,${JSON.stringify(Object.fromEntries(directions))}[v.key],x+10,y+27);
    }));
    const turn=sheet(1600,1080,armed?'블렌더 8방향 검수 · 검과 방패를 든 자세':'블렌더 8방향 검수 · 중립 자세');
    const tp=turn.getContext('2d');
    ${JSON.stringify(directions)}.forEach(([key,name],i)=>{
      const x=(i%4)*400,y=64+Math.floor(i/4)*500;
      tp.fillStyle='#34404b';tp.fillRect(x+8,y,384,466);tp.drawImage(images[key],x+16,y,368,460);
      label(tp,name,x+20,y+453);
    });
    const detail=sheet(1500,660,'확대 검수 · 머리 · 털가죽 · 손 · 의상 · 부츠');
    const dp=detail.getContext('2d');
    ['head','fur','hand','costume','boots'].forEach((key,i)=>{
      const x=300*i;dp.fillStyle='#35424b';dp.fillRect(x+8,95,284,440);dp.drawImage(images[key],x+10,160,280,280);
      label(dp,['얼굴과 금발','연속 털가죽','손과 손목','스트랩과 옷단','하체와 부츠'][i],x+20,570);
    });
    const topology=sheet(1440,620,'형상과 토폴로지 · 클레이와 실제 면 경계');
    const wp=topology.getContext('2d');
    ['clay-front','clay-quarter','wire-front','wire-quarter'].forEach((key,i)=>{
      wp.fillStyle='#46525c';wp.fillRect(i*360+6,64,348,510);wp.drawImage(images[key],i*360+2,80,356,445);
      label(wp,['클레이 정면','클레이 사선','와이어 정면','와이어 사선'][i],i*360+16,561);
    });
    const iteration=sheet(1440,610,${variant?JSON.stringify('이전 본체와 수정안 · 정면과 측면'):JSON.stringify('첫 형상과 수정안 · 목 앞 열림과 손끝 형태')});
    const ip=iteration.getContext('2d');
    ['first-pass-front','front','first-pass-left','left'].forEach((key,i)=>{
      ip.fillStyle='#34404b';ip.fillRect(i*360+6,64,348,500);ip.drawImage(images[key],i*360,60,360,450);
      label(ip,['첫 정면','수정 정면','첫 좌측면','수정 좌측면'][i],i*360+16,548);
    });
    const contact=sheet(1560,1110,armed?'검과 방패를 든 전사 · 원화와 Blender 모델':'전사 본체 · 원화와 Blender 모델');
    const ctx=contact.getContext('2d');
    views.forEach((v,i)=>{
      const x=10+i*390;
      for(const [row,im] of frames[v.key].slice(0,2).entries()){
        const y=60+row*521;
        ctx.fillStyle=row?'#34404b':'#fae9dd';ctx.fillRect(x,y,370,474);
        ctx.drawImage(im,x+1,y+6,368,460);
        label(ctx,(row?'모델 · ':'원화 · ')+${JSON.stringify(Object.fromEntries(directions))}[v.key],x+8,y+502);
      }
    });
    return {metrics,images:{'reference-comparison.png':compare.toDataURL(),'turnaround-eight.png':turn.toDataURL(),
      'details.png':detail.toDataURL(),'clay-wire.png':topology.toDataURL(),...(!armed&&{'iteration.png':iteration.toDataURL()}),
      ...(${Boolean(variant)}&&{'turnaround-review.png':contact.toDataURL()})}};
  })()`);
  await Promise.all(Object.entries(report.images).map(([name,data])=>save(name,data)));
  await writeFile(join(out,'silhouette-metrics.json'),JSON.stringify({unit:'비교 렌더 환산 픽셀',height:2.48*700/2.88,
    referenceMask:'색 분할과 연결 성분을 이용한 근사치. 연한 털·접지 그림자 오차 포함',views:report.metrics,
    landmarks:points.map(([name,reference,model])=>({name,reference,model,deltaHeightPercent:(reference[1]-model[1])*100/724})),
    segments:(armed?[]:[['상완',1,2],['전완',2,3],['손',3,4],['허벅지',6,7],['종아리',7,8]]).map(([name,a,b])=>{
      const length=index=>Math.hypot(...points[a][index].map((p,j)=>p-points[b][index][j]));
      return {name,referencePercent:length(1)*100/724,modelPercent:length(2)*100/724};
    })},null,2)+'\n');
}
