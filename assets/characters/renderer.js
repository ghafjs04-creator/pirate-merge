/* GLB 메시를 WebGL로 렌더링한다. 전장은 방향별 렌더 캐시를 공유한다. */
(() => {
  'use strict';
  const vertexSource = `
    attribute vec3 position;
    attribute vec3 normal;
    attribute vec3 color;
    attribute vec4 joints;
    attribute vec4 weights;
    attribute vec2 surface;
    uniform mat4 jointMatrices[24];
    uniform float skinned;
    uniform mat4 nodeMatrix;
    uniform mat3 normalMatrix;
    uniform float linearColors;
    uniform vec2 rotation;
    uniform float elevation;
    uniform float scale;
    uniform float aspect;
    varying vec3 shaded;
    void main() {
      float c = rotation.x, s = rotation.y;
      mat4 skin = mat4(1.0);
      if(skinned>0.5) skin=weights.x*jointMatrices[int(joints.x)]+weights.y*jointMatrices[int(joints.y)]+weights.z*jointMatrices[int(joints.z)]+weights.w*jointMatrices[int(joints.w)];
      vec3 world = (nodeMatrix*skin*vec4(position,1.0)).xyz;
      vec3 sourceNormal = normalMatrix*mat3(skin)*normal;
      vec3 p = vec3(c*world.x+s*world.z, world.y, -s*world.x+c*world.z);
      vec3 n = vec3(c*sourceNormal.x+s*sourceNormal.z, sourceNormal.y, -s*sourceNormal.x+c*sourceNormal.z);
      float y = cos(elevation)*(p.y-1.32)-sin(elevation)*p.z;
      float depth = sin(elevation)*(p.y-1.32)+cos(elevation)*p.z;
      gl_Position = vec4(p.x*scale/aspect, y*scale, -depth/8.0, 1.0);
      float diffuse = max(0.0, dot(normalize(n), normalize(vec3(-0.5,0.85,0.7))));
      shaded = color * (0.56 + diffuse*0.48);
      float highlight=pow(max(0.0,dot(normalize(n),normalize(vec3(-0.4,0.75,1.1)))),mix(6.0,36.0,1.0-surface.y));
      shaded += mix(vec3(0.04),color,surface.x)*highlight*(1.0-surface.y)*0.45;
      if(linearColors > 0.5) shaded = pow(shaded,vec3(1.0/2.2));
    }`;
  const fragmentSource = `precision mediump float; varying vec3 shaded;
    void main() { gl_FragColor = vec4(shaded,1.0); }`;


  const attributeSizes=[3,3,3,4,4,2], attributeOffsets=[0,3,6,9,13,17];

  class CharacterRenderer {
    static elevation=.51;
    static groundDepth=Math.sin(CharacterRenderer.elevation);
    constructor(canvas = document.createElement('canvas'), roles = ['warrior','sniper','mage','warriorV1']) {
      this.canvas = canvas;
      const gl = canvas.getContext('webgl', {alpha:true, antialias:true, premultipliedAlpha:true, preserveDrawingBuffer:true});
      if (!gl) throw new Error('3D 캐릭터를 표시하려면 WebGL을 지원하는 브라우저가 필요해요.');
      this.gl = gl;
      const compile = (type, source) => {
        const shader = gl.createShader(type);
        gl.shaderSource(shader,source); gl.compileShader(shader);
        if (!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
        return shader;
      };
      this.program = gl.createProgram();
      gl.attachShader(this.program,compile(gl.VERTEX_SHADER,vertexSource));
      gl.attachShader(this.program,compile(gl.FRAGMENT_SHADER,fragmentSource));
      gl.linkProgram(this.program);
      if (!gl.getProgramParameter(this.program,gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(this.program));
      this.uniforms = Object.fromEntries(['rotation','elevation','scale','aspect','nodeMatrix','normalMatrix','linearColors','skinned','jointMatrices[0]'].map(key=>[key,gl.getUniformLocation(this.program,key)]));
      this.attributes = ['position','normal','color','joints','weights','surface'].map(key=>gl.getAttribLocation(this.program,key));
      for(const attribute of this.attributes)gl.enableVertexAttribArray(attribute);
      this.models = {};
      for (const role of roles) {
        if(!window.CharacterGLB[role])continue;
        const scene=new GLTFModel(window.CharacterGLB[role],true);
        // 한 모델의 정점은 그리는 순서대로 같은 버퍼에 올린다.
        const buffer=gl.createBuffer(), meshes=[];
        gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
        gl.bufferData(gl.ARRAY_BUFFER,scene.meshes.reduce((n,m)=>n+m.byteLength,0),gl.STATIC_DRAW);
        const elements=scene.indices && gl.createBuffer();
        if(elements){
          gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,elements);
          gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,scene.indices.reduce((n,m)=>n+m.byteLength,0),gl.STATIC_DRAW);
        }
        let offset=0,first=0;
        for(const node of scene.sample('Idle',0)){
          if(meshes[node.mesh])continue;
          const data=scene.meshes[node.mesh];
          gl.bufferSubData(gl.ARRAY_BUFFER,offset,data);
          let count=data.length/19;
          if(elements){
            const indices=scene.indices[node.mesh].map(i=>i+offset/76);
            gl.bufferSubData(gl.ELEMENT_ARRAY_BUFFER,first*2,indices);
            count=indices.length;
          }
          meshes[node.mesh]={first,count};
          first+=count;
          offset+=data.byteLength;
        }
        this.models[role]={scene,meshes,buffer,elements};
      }
      this.cache = new Map();
      this.settings={poseFPS:30,directions:48,maxEntries:256,width:192,height:256};
      this.pixelBytes=0;
      this.resetMetrics();
      gl.enable(gl.DEPTH_TEST);
      canvas.addEventListener('webglcontextlost', event => { event.preventDefault(); this.lost=true; });
      canvas.addEventListener('webglcontextrestored', () => location.reload());
    }
    render(role, yaw=0, elevation=0.51, zoom=1, clip='Idle', time=0, blend=null, widthFactor=1, tile=null) {
      if (this.lost) return;
      const gl=this.gl, model=this.models[role];
      const {width,height}=tile||this.canvas;
      if(tile){
        const y=this.canvas.height-tile.y-height;
        gl.viewport(tile.x,y,width,height);
        gl.scissor(tile.x,y,width,height);
      }else{
        gl.viewport(0,0,width,height);
        gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      }
      gl.useProgram(this.program);
      gl.uniform2f(this.uniforms.rotation,Math.cos(yaw),Math.sin(yaw));
      gl.uniform1f(this.uniforms.elevation,elevation);
      gl.uniform1f(this.uniforms.scale,0.59*zoom*(model.scene.doc.extras?.renderScale??1));
      gl.uniform1f(this.uniforms.aspect,width/height*widthFactor);
      gl.uniform1f(this.uniforms.linearColors,model.scene.linearColors?1:0);
      gl.bindBuffer(gl.ARRAY_BUFFER,model.buffer);
      if(model.elements)gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,model.elements);
      for(let i=0;i<this.attributes.length;i++)
        gl.vertexAttribPointer(this.attributes[i],attributeSizes[i],gl.FLOAT,false,76,attributeOffsets[i]*4);
      const nodes=model.scene.sample(clip,time,blend);
      for(let i=0;i<nodes.length;i++) {
        const node=nodes[i], mesh=model.meshes[node.mesh];
        let count=mesh.count;
        // gltf.js에서 같은 스킨의 메시에는 동일한 관절 행렬과 단위 변환을 준다.
        while(node.joints && nodes[i+1]?.joints===node.joints){
          const next=model.meshes[nodes[i+1].mesh];
          if(next.first!==mesh.first+count)break;
          count+=next.count;
          i++;
        }
        gl.uniform1f(this.uniforms.skinned,node.joints?1:0);
        if(node.joints)gl.uniformMatrix4fv(this.uniforms['jointMatrices[0]'],false,node.joints);
        gl.uniformMatrix4fv(this.uniforms.nodeMatrix,false,node.matrix);
        gl.uniformMatrix3fv(this.uniforms.normalMatrix,false,node.normal);
        if(model.elements)gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_SHORT,mesh.first*2);
        else gl.drawArrays(gl.TRIANGLES,mesh.first,count);
      }
    }
    configure(options={}) {
      Object.assign(this.settings,options);this.clearSprites();this.resetMetrics();
    }
    clearSprites(){this.cache.clear();this.pixelBytes=0;}
    resetMetrics(){this.metrics={hits:0,misses:0,generatedMs:0,maxMissMs:0,batches:0,maxBatchMs:0};}
    stats(){const m=this.metrics;return {...m,hitRate:m.hits/(m.hits+m.misses||1),entries:this.cache.size,
      pixelBytes:this.pixelBytes};}
    // 방향 전환 시 한꺼번에 필요한 자세를 같은 해상도끼리 모은다.
    // 같은 캔버스를 WebGL로 그리고 2D로 읽는 전환을 줄인다.
    flushSprites(jobs){
      if(!jobs.length || this.lost)return;
      const gl=this.gl;
      // 기본 해상도 4×4 또는 확대 해상도 2×2. 캐시에는 원래 크기로 따로 저장한다.
      const w=this.settings.width*2,h=this.settings.height*2;
      if(this.canvas.width!==w)this.canvas.width=w;
      if(this.canvas.height!==h)this.canvas.height=h;
      gl.clearColor(0,0,0,0);
      jobs.sort((a,b)=>a.width-b.width);
      for(let i=0;i<jobs.length;){
        const start=performance.now();
        const {width,height}=jobs[i],cols=Math.floor(w/width),limit=i+cols*Math.floor(h/height);
        gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.SCISSOR_TEST);
        let j=i;
        try{
          for(;j<jobs.length && j<limit && jobs[j].width===width;j++){
            const tile=jobs[j];
            tile.x=(j-i)%cols*width;
            tile.y=Math.floor((j-i)/cols)*height;
            this.render(...tile.args,tile);
          }
        }finally{
          gl.disable(gl.SCISSOR_TEST);
        }
        for(;i<j;i++){
          const {image,x,y}=jobs[i],paint=image.getContext('2d');
          paint.globalCompositeOperation='copy';
          paint.drawImage(this.canvas,x,y,width,height,0,0,width,height);
        }
        const elapsed=performance.now()-start;
        this.metrics.batches++;
        this.metrics.generatedMs+=elapsed;
        this.metrics.maxBatchMs=Math.max(this.metrics.maxBatchMs,elapsed);
      }
    }
    sprite(role, angle=0, clip='Idle', time=0, blend=null, displayHeight=Infinity, jobs=null) {
      const {directions:steps,poseFPS,maxEntries}=this.settings;
      const divisor=displayHeight<=this.settings.height/2?2:1;
      const width=Math.ceil(this.settings.width/divisor),height=Math.ceil(this.settings.height/divisor);
      const index=((Math.round(angle/(Math.PI*2)*steps)%steps)+steps)%steps;
      const animation=this.models[role].scene.animations.find(a=>a.name===clip);
      const frames=animation?Math.max(1,Math.ceil(animation.duration*poseFPS)):1;
      const frame=animation?Math.min(frames-1,Math.floor(Math.max(0,time)/animation.duration*frames)):0;
      // 같은 캐시 구간이라도 판정 전의 준비 자세와 판정 직후의 발사 자세를 구분한다.
      const sampleTime=animation?frame/frames*animation.duration:0;
      const impact=clip==='Attack'?this.models[role].scene.doc.extras?.impactTime:0;
      const atImpact=impact>sampleTime && time>=impact-1e-7;
      if(blend)blend={clip:blend.clip,time:Math.round(blend.time*poseFPS)/poseFPS,amount:Math.round(blend.amount*6)/6};
      if(blend?.amount>=1)blend=null;
      const key=role+':'+divisor+':'+index+':'+clip+':'+(atImpact?'hit':frame)+(blend?':'+blend.clip+':'+blend.time+':'+blend.amount:'');
      if (!this.cache.has(key)) {
        const started=performance.now();this.metrics.misses++;
        const extras=this.models[role].scene.doc.extras;
        const heightFactor=extras?.spriteHeightFactor??1;
        const aspectFactor=(extras?.spriteWidthFactor??1)/heightFactor;
        const args=[role,index/steps*Math.PI*2,CharacterRenderer.elevation,1/heightFactor,clip,atImpact?impact:sampleTime,blend,aspectFactor];
        const budget=maxEntries*this.settings.width*this.settings.height*4,bytes=width*height*4;
        let image;
        while(this.cache.size && this.pixelBytes+bytes>budget){
          const oldest=this.cache.keys().next().value, evicted=this.cache.get(oldest);this.cache.delete(oldest);
          this.pixelBytes-=evicted.width*evicted.height*4;
          if(!image && evicted.width===width && evicted.height===height)image=evicted;
          else evicted.width=evicted.height=0;
        }
        if(!image){image=document.createElement('canvas');image.width=width;image.height=height;}
        if(jobs)jobs.push({image,width,height,args});
        else{
          if(this.canvas.width!==width)this.canvas.width=width;
          if(this.canvas.height!==height)this.canvas.height=height;
          this.render(...args);
          const paint=image.getContext('2d');
          paint.globalCompositeOperation='copy';
          paint.drawImage(this.canvas,0,0);
        }
        this.cache.set(key,image);this.pixelBytes+=bytes;
        const elapsed=performance.now()-started;
        this.metrics.generatedMs+=elapsed;
        if(!jobs)this.metrics.maxMissMs=Math.max(this.metrics.maxMissMs,elapsed);
      }else this.metrics.hits++;
      const result=this.cache.get(key);
      this.cache.delete(key);this.cache.set(key,result);
      return result;
    }
  }
  window.CharacterRenderer=CharacterRenderer;
})();
