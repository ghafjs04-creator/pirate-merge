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
        const scene=new GLTFModel(window.CharacterGLB[role]);
        const meshes=scene.meshes.map(data=>{
          const buffer=gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER,buffer); gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);
          return {buffer,count:data.length/19};
        });
        this.models[role]={scene,meshes};
      }
      this.cache = new Map();
      this.settings={poseFPS:30,directions:48,maxEntries:256,width:192,height:256};
      this.pixelBytes=0;
      this.metrics={hits:0,misses:0,generatedMs:0,maxMissMs:0};
      gl.enable(gl.DEPTH_TEST);
      canvas.addEventListener('webglcontextlost', event => { event.preventDefault(); this.lost=true; });
      canvas.addEventListener('webglcontextrestored', () => location.reload());
    }
    render(role, yaw=0, elevation=0.51, zoom=1, clip='Idle', time=0, blend=null, widthFactor=1) {
      if (this.lost) return;
      const gl=this.gl, model=this.models[role];
      gl.viewport(0,0,this.canvas.width,this.canvas.height);
      gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.useProgram(this.program);
      gl.uniform2f(this.uniforms.rotation,Math.cos(yaw),Math.sin(yaw));
      gl.uniform1f(this.uniforms.elevation,elevation);
      gl.uniform1f(this.uniforms.scale,0.59*zoom*(model.scene.doc.extras?.renderScale??1));
      gl.uniform1f(this.uniforms.aspect,this.canvas.width/this.canvas.height*widthFactor);
      gl.uniform1f(this.uniforms.linearColors,model.scene.linearColors?1:0);
      let lastPalette=null;
      for(const node of model.scene.sample(clip,time,blend)) {
        const mesh=model.meshes[node.mesh];
        gl.bindBuffer(gl.ARRAY_BUFFER,mesh.buffer);
        for(let i=0;i<this.attributes.length;i++)
          gl.vertexAttribPointer(this.attributes[i],attributeSizes[i],gl.FLOAT,false,76,attributeOffsets[i]*4);
        gl.uniform1f(this.uniforms.skinned,node.joints?1:0);
        if(node.joints && node.joints!==lastPalette){
          gl.uniformMatrix4fv(this.uniforms['jointMatrices[0]'],false,node.joints);
          lastPalette=node.joints;
        }
        gl.uniformMatrix4fv(this.uniforms.nodeMatrix,false,node.matrix);
        gl.uniformMatrix3fv(this.uniforms.normalMatrix,false,node.normal);
        gl.drawArrays(gl.TRIANGLES,0,mesh.count);
      }
    }
    configure(options={}) {
      Object.assign(this.settings,options);this.clearSprites();this.resetMetrics();
    }
    clearSprites(){this.cache.clear();this.pixelBytes=0;}
    resetMetrics(){this.metrics={hits:0,misses:0,generatedMs:0,maxMissMs:0};}
    stats(){const m=this.metrics;return {...m,hitRate:m.hits/(m.hits+m.misses||1),entries:this.cache.size,
      pixelBytes:this.pixelBytes};}
    sprite(role, angle=0, clip='Idle', time=0, blend=null, displayHeight=Infinity) {
      const {directions:steps,poseFPS,maxEntries}=this.settings;
      const divisor=displayHeight<=this.settings.height/2?2:1;
      const width=Math.ceil(this.settings.width/divisor),height=Math.ceil(this.settings.height/divisor);
      const index=((Math.round(angle/(Math.PI*2)*steps)%steps)+steps)%steps;
      const animation=this.models[role].scene.animations.find(a=>a.name===clip);
      const frames=animation?Math.max(1,Math.ceil(animation.duration*poseFPS)):1;
      const frame=animation?Math.min(frames-1,Math.floor(Math.max(0,time)/animation.duration*frames)):0;
      if(blend)blend={clip:blend.clip,time:Math.round(blend.time*poseFPS)/poseFPS,amount:Math.round(blend.amount*6)/6};
      if(blend?.amount>=1)blend=null;
      const key=role+':'+divisor+':'+index+':'+clip+':'+frame+(blend?':'+blend.clip+':'+blend.time+':'+blend.amount:'');
      if (!this.cache.has(key)) {
        const started=performance.now();this.metrics.misses++;
        if(this.canvas.width!==width)this.canvas.width=width;
        if(this.canvas.height!==height)this.canvas.height=height;
        const extras=this.models[role].scene.doc.extras;
        const heightFactor=extras?.spriteHeightFactor??1;
        const aspectFactor=(extras?.spriteWidthFactor??1)/heightFactor;
        this.render(role,index/steps*Math.PI*2,CharacterRenderer.elevation,1/heightFactor,clip,animation?frame/frames*animation.duration:0,blend,aspectFactor);
        const budget=maxEntries*this.settings.width*this.settings.height*4,bytes=width*height*4;
        let image;
        while(this.cache.size && this.pixelBytes+bytes>budget){
          const oldest=this.cache.keys().next().value, evicted=this.cache.get(oldest);this.cache.delete(oldest);
          this.pixelBytes-=evicted.width*evicted.height*4;
          if(!image && evicted.width===width && evicted.height===height)image=evicted;
          else evicted.width=evicted.height=0;
        }
        if(!image){image=document.createElement('canvas');image.width=width;image.height=height;}
        const paint=image.getContext('2d');
        paint.globalCompositeOperation='copy';
        paint.drawImage(this.canvas,0,0);
        this.cache.set(key,image);this.pixelBytes+=bytes;
        const elapsed=performance.now()-started;this.metrics.generatedMs+=elapsed;this.metrics.maxMissMs=Math.max(this.metrics.maxMissMs,elapsed);
      }else this.metrics.hits++;
      const result=this.cache.get(key);
      this.cache.delete(key);this.cache.set(key,result);
      return result;
    }
  }
  window.CharacterRenderer=CharacterRenderer;
})();
