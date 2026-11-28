/* 현재 에셋에 쓰인 GLB 2.0 인덱스 메시·TRS 노드·LINEAR/STEP 애니메이션. */
(() => {
  'use strict';
  const identity = () => new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
  function multiply(a,b) {
    const out=new Float32Array(16);
    for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)out[c*4+r]+=a[k*4+r]*b[c*4+k];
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
    constructor(encoded) {
      const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0)),view=new DataView(bytes.buffer);
      if(view.getUint32(0,true)!==0x46546c67||view.getUint32(4,true)!==2||view.getUint32(8,true)!==bytes.length)throw Error('GLB 2.0 파일 구조를 확인해 주세요.');
      const size=view.getUint32(12,true);
      this.doc=JSON.parse(new TextDecoder().decode(bytes.subarray(20,20+size)));
      const binary=28+size,doc=this.doc;
      if(doc.skins?.length||doc.extensionsRequired?.length||doc.images?.length)throw Error('현재 캐릭터 로더가 지원하지 않는 GLB 기능이 포함돼 있어요.');
      const cache=new Map();
      const read=index=>{
        if(cache.has(index))return cache.get(index);
        const a=doc.accessors[index],v=doc.bufferViews[a.bufferView];
        const types={5121:[1,'getUint8'],5123:[2,'getUint16'],5125:[4,'getUint32'],5126:[4,'getFloat32']};
        const components={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16}[a.type];
        if(!types[a.componentType]||!components||a.sparse||a.normalized)throw Error('지원하지 않는 GLB 접근자 형식이에요.');
        const [width,method]=types[a.componentType],stride=v.byteStride||components*width;
        const start=binary+(v.byteOffset||0)+(a.byteOffset||0),data=[];
        for(let j=0;j<a.count;j++)for(let k=0;k<components;k++)data.push(view[method](start+j*stride+k*width,true));
        cache.set(index,data);return data;
      };
      this.meshes=doc.meshes.map(mesh=>{
        const data=[];
        for(const primitive of mesh.primitives){
          if((primitive.mode??4)!==4||primitive.targets)throw Error('지원하지 않는 캐릭터 메시 형식이에요.');
          const positions=read(primitive.attributes.POSITION),normals=read(primitive.attributes.NORMAL);
          const indices=primitive.indices==null?Array.from({length:positions.length/3},(_,i)=>i):read(primitive.indices);
          const color=doc.materials[primitive.material]?.pbrMetallicRoughness?.baseColorFactor||[1,1,1,1];
          for(const index of indices){const i=index*3;data.push(...positions.slice(i,i+3),...normals.slice(i,i+3),...color.slice(0,3));}
        }
        return new Float32Array(data);
      });
      this.animations=(doc.animations||[]).map(animation=>{
        const channels=animation.channels.map(channel=>{
          const sampler=animation.samplers[channel.sampler],path=channel.target.path;
          if(!['LINEAR','STEP'].includes(sampler.interpolation||'LINEAR')||!['rotation','translation','scale'].includes(path))throw Error('지원하지 않는 캐릭터 애니메이션 형식이에요.');
          return {node:channel.target.node,path,times:read(sampler.input),values:read(sampler.output),step:sampler.interpolation==='STEP',width:path==='rotation'?4:3};
        });
        return {name:animation.name,channels,duration:Math.max(...channels.map(c=>c.times.at(-1)))};
      });
      this.linearColors=!doc.extras?.reference;
      this.sampleCache=new Map();
    }
    sample(clip,time=0) {
      const key=clip+':'+time;
      if(this.sampleCache.has(key))return this.sampleCache.get(key);
      const poses=this.doc.nodes.map(n=>({t:n.translation||[0,0,0],q:n.rotation||[0,0,0,1],s:n.scale||[1,1,1]}));
      const animation=this.animations.find(a=>a.name===clip);
      if(animation)for(const c of animation.channels){
        const t=Math.max(c.times[0],Math.min(time,c.times.at(-1)));
        let index=0;while(index<c.times.length-2&&c.times[index+1]<t)index++;
        const next=Math.min(index+1,c.times.length-1),a=c.values.slice(index*c.width,(index+1)*c.width),b=c.values.slice(next*c.width,(next+1)*c.width);
        const amount=c.step||next===index?0:(t-c.times[index])/(c.times[next]-c.times[index]);
        const value=c.path==='rotation'?slerp(a,b,amount):a.map((x,i)=>x+(b[i]-x)*amount);
        poses[c.node][{rotation:'q',translation:'t',scale:'s'}[c.path]]=value;
      }
      const result=[];
      const visit=(index,parent)=>{
        const node=this.doc.nodes[index],pose=poses[index];
        const matrix=multiply(parent,node.matrix||compose(pose.t,pose.q,pose.s));
        if(node.mesh!=null)result.push({mesh:node.mesh,matrix,normal:normalMatrix(matrix)});
        for(const child of node.children||[])visit(child,matrix);
      };
      for(const root of this.doc.scenes[this.doc.scene||0].nodes)visit(root,identity());
      if(this.sampleCache.size>=128)this.sampleCache.delete(this.sampleCache.keys().next().value);
      this.sampleCache.set(key,result);return result;
    }
  }
  window.GLTFModel=GLTFModel;
})();
