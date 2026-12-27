/* GLB 2.0 메시·TRS·스킨·LINEAR/STEP/CUBICSPLINE 관절 애니메이션. */
(() => {
  'use strict';
  const identity = () => new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
  function multiply(a,b,out=new Float32Array(16),offset=0) {
    // 결과 버퍼의 새 구간에 직접 누적해 기존 Float32 반올림 순서를 유지한다.
    for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)out[offset+c*4+r]+=a[k*4+r]*b[c*4+k];
    return out;
  }
  function compose(t,q,s) {
    const [x,y,z,w]=q, xx=x*x, yy=y*y, zz=z*z;
    return new Float32Array([
      (1-2*(yy+zz))*s[0],2*(x*y+z*w)*s[0],2*(x*z-y*w)*s[0],0,
      2*(x*y-z*w)*s[1],(1-2*(xx+zz))*s[1],2*(y*z+x*w)*s[1],0,
      2*(x*z+y*w)*s[2],2*(y*z-x*w)*s[2],(1-2*(xx+yy))*s[2],0,
      ...t,1]);
  }
  function normalMatrix(m) {
    const a=m[0],b=m[4],c=m[8],d=m[1],e=m[5],f=m[9],g=m[2],h=m[6],i=m[10];
    const det=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g);
    return new Float32Array([(e*i-f*h)/det,(c*h-b*i)/det,(b*f-c*e)/det,
      (f*g-d*i)/det,(a*i-c*g)/det,(c*d-a*f)/det,(d*h-e*g)/det,(b*g-a*h)/det,(a*e-b*d)/det]);
  }
  function slerp(a,b,t) {
    let dot=a.reduce((sum,x,i)=>sum+x*b[i],0);
    if(dot<0){b=b.map(x=>-x);dot=-dot;}
    if(dot>.9995){const q=a.map((x,i)=>x+(b[i]-x)*t),len=Math.hypot(...q);return q.map(x=>x/len);}
    const angle=Math.acos(Math.min(1,dot)),sin=Math.sin(angle);
    return a.map((x,i)=>(x*Math.sin((1-t)*angle)+b[i]*Math.sin(t*angle))/sin);
  }
  class GLTFModel {
    constructor(encoded, indexed=false) {
      const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0)),view=new DataView(bytes.buffer);
      if(view.getUint32(0,true)!==0x46546c67||view.getUint32(4,true)!==2||view.getUint32(8,true)!==bytes.length)throw Error('GLB 2.0 파일 구조를 확인해 주세요.');
      const size=view.getUint32(12,true);
      this.doc=JSON.parse(new TextDecoder().decode(bytes.subarray(20,20+size)));
      const binary=28+size,doc=this.doc;
      if(doc.extensionsRequired?.length||doc.images?.length)throw Error('이미지 텍스처 또는 필수 확장을 사용하는 GLB는 아직 지원하지 않아요.');
      const cache=new Map();
      const read=index=>{
        if(cache.has(index))return cache.get(index);
        const a=doc.accessors[index],v=doc.bufferViews[a.bufferView];
        const types={5121:[1,'getUint8'],5123:[2,'getUint16'],5125:[4,'getUint32'],5126:[4,'getFloat32']};
        const components={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16}[a.type];
        if(!types[a.componentType]||!components||a.sparse)throw Error('지원하지 않는 GLB 접근자 형식이에요.');
        const [width,method]=types[a.componentType],stride=v.byteStride||components*width;
        const start=binary+(v.byteOffset||0)+(a.byteOffset||0),data=[];
        for(let j=0;j<a.count;j++)for(let k=0;k<components;k++){
          const value=view[method](start+j*stride+k*width,true);
          data.push(a.normalized?value/(a.componentType===5121?255:65535):value);
        }
        cache.set(index,data);return data;
      };
      // WebGL 1의 16비트 인덱스 범위를 넘는 모델은 기존 삼각형 배열을 사용한다.
      const vertexCount=doc.meshes.reduce((sum,m)=>sum+m.primitives.reduce((n,p)=>
        n+doc.accessors[p.attributes.POSITION].count,0),0);
      this.indices=indexed && vertexCount<=65535 ? [] : null;
      this.meshes=doc.meshes.map(mesh=>{
        const data=[];
        const elements=[];
        for(const primitive of mesh.primitives){
          if((primitive.mode??4)!==4||primitive.targets)throw Error('지원하지 않는 캐릭터 메시 형식이에요.');
          const positions=read(primitive.attributes.POSITION),normals=read(primitive.attributes.NORMAL);
          const indices=primitive.indices==null?Array.from({length:positions.length/3},(_,i)=>i):read(primitive.indices);
          const material=doc.materials[primitive.material]?.pbrMetallicRoughness||{};
          const color=material.baseColorFactor||[1,1,1,1];
          const joints=primitive.attributes.JOINTS_0==null?null:read(primitive.attributes.JOINTS_0);
          const weights=primitive.attributes.WEIGHTS_0==null?null:read(primitive.attributes.WEIGHTS_0);
          if(this.indices){
            const base=data.length/19;
            for(const index of indices)elements.push(base+index);
          }
          const count=this.indices?positions.length/3:indices.length;
          for(let k=0;k<count;k++){
            const index=this.indices?k:indices[k],i=index*3,j=index*4;
            data.push(...positions.slice(i,i+3),...normals.slice(i,i+3),...color.slice(0,3),
              ...(joints?joints.slice(j,j+4):[0,0,0,0]),...(weights?weights.slice(j,j+4):[1,0,0,0]),
              material.metallicFactor??0,material.roughnessFactor??1);
          }
        }
        if(this.indices)this.indices.push(new Uint16Array(elements));
        return new Float32Array(data);
      });
      this.animations=(doc.animations||[]).map(animation=>{
        const channels=animation.channels.map(channel=>{
          const sampler=animation.samplers[channel.sampler],path=channel.target.path;
          if(!['LINEAR','STEP','CUBICSPLINE'].includes(sampler.interpolation||'LINEAR')||!['rotation','translation','scale'].includes(path))throw Error('지원하지 않는 캐릭터 애니메이션 형식이에요.');
          return {node:channel.target.node,path,times:read(sampler.input),values:read(sampler.output),interpolation:sampler.interpolation||'LINEAR',width:path==='rotation'?4:3};
        });
        return {name:animation.name,channels,duration:Math.max(...channels.map(c=>c.times.at(-1)))};
      });
      this.linearColors=!doc.extras?.reference;
      this.skins=(doc.skins||[]).map(skin=>{
        if(skin.joints.length>24)throw Error('캐릭터 스킨은 최대 24개 관절을 지원해요.');
        const matrices=skin.inverseBindMatrices==null?null:read(skin.inverseBindMatrices);
        return {joints:skin.joints,inverse:skin.joints.map((_,i)=>matrices?matrices.slice(i*16,i*16+16):identity())};
      });
      this.sampleCache=new Map();
    }
    pose(clip,time=0) {
      const poses=this.doc.nodes.map(n=>({t:n.translation||[0,0,0],q:n.rotation||[0,0,0,1],s:n.scale||[1,1,1]}));
      const animation=this.animations.find(a=>a.name===clip);
      // 같은 시간 배열을 참조하는 관절은 키 구간을 공유한다.
      let times, index;
      if(animation)for(const c of animation.channels){
        const t=Math.max(c.times[0],Math.min(time,c.times.at(-1)));
        if(times!==c.times){
          times=c.times;
          index=0;
          let end=times.length-1;
          while(end-index>1){
            const mid=(index+end)>>1;
            if(times[mid]<t)index=mid;else end=mid;
          }
        }
        const next=Math.min(index+1,c.times.length-1),cubic=c.interpolation==='CUBICSPLINE';
        const valueAt=(i,slot=1)=>c.values.slice((i*(cubic?3:1)+(cubic?slot:0))*c.width,(i*(cubic?3:1)+(cubic?slot:0)+1)*c.width);
        const a=valueAt(index),b=valueAt(next),span=c.times[next]-c.times[index];
        const amount=c.interpolation==='STEP'||!span?0:(t-c.times[index])/span;
        let value;
        if(cubic){
          const u=amount,u2=u*u,u3=u2*u,out=valueAt(index,2),incoming=valueAt(next,0);
          value=a.map((x,i)=>(2*u3-3*u2+1)*x+(u3-2*u2+u)*span*out[i]+(-2*u3+3*u2)*b[i]+(u3-u2)*span*incoming[i]);
          if(c.path==='rotation'){const length=Math.hypot(...value);value=value.map(x=>x/length);}
        }else value=c.path==='rotation'?slerp(a,b,amount):a.map((x,i)=>x+(b[i]-x)*amount);
        poses[c.node][{rotation:'q',translation:'t',scale:'s'}[c.path]]=value;
      }
      return poses;
    }
    sample(clip,time=0,blend=null) {
      const key=clip+':'+time+(blend?':'+blend.clip+':'+blend.time+':'+blend.amount:'');
      if(this.sampleCache.has(key))return this.sampleCache.get(key);
      let poses=this.pose(clip,time);
      if(blend&&blend.amount<1){
        const from=this.pose(blend.clip,blend.time),amount=blend.amount;
        poses=poses.map((p,i)=>({t:from[i].t.map((v,k)=>v+(p.t[k]-v)*amount),
          s:from[i].s.map((v,k)=>v+(p.s[k]-v)*amount),q:slerp(from[i].q,p.q,amount)}));
      }
      const result=[],world=[];
      const visit=(index,parent)=>{
        const node=this.doc.nodes[index],pose=poses[index];
        const matrix=multiply(parent,node.matrix||compose(pose.t,pose.q,pose.s));
        world[index]=matrix;
        if(node.mesh!=null)result.push({mesh:node.mesh,index,matrix,normal:node.skin==null?normalMatrix(matrix):null,skin:node.skin});
        for(const child of node.children||[])visit(child,matrix);
      };
      for(const root of this.doc.scenes[this.doc.scene||0].nodes)visit(root,identity());
      const palettes=[];
      for(const item of result)if(item.skin!=null){
        const skin=this.skins[item.skin];
        // 스킨 정점은 jointWorld * inverseBind로 변환한다. 메시 TRS는 중복 적용하지 않는다.
        if(!palettes[item.skin]){
          const palette=new Float32Array(skin.joints.length*16);
          skin.joints.forEach((joint,i)=>multiply(world[joint],skin.inverse[i],palette,i*16));
          palettes[item.skin]=palette;
        }
        item.joints=palettes[item.skin];
        item.matrix=identity();item.normal=normalMatrix(item.matrix);
      }
      if(this.sampleCache.size>=128)this.sampleCache.delete(this.sampleCache.keys().next().value);
      this.sampleCache.set(key,result);return result;
    }
  }
  window.GLTFModel=GLTFModel;
})();
