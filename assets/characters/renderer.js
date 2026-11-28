/* GLB 메시를 WebGL로 렌더링한다. 전장은 방향별 렌더 캐시를 공유한다. */
(() => {
  'use strict';
  const vertexSource = `
    attribute vec3 position;
    attribute vec3 normal;
    attribute vec3 color;
    uniform vec2 rotation;
    uniform float elevation;
    uniform float scale;
    uniform float aspect;
    varying vec3 shaded;
    void main() {
      float c = rotation.x, s = rotation.y;
      vec3 p = vec3(c*position.x+s*position.z, position.y, -s*position.x+c*position.z);
      vec3 n = vec3(c*normal.x+s*normal.z, normal.y, -s*normal.x+c*normal.z);
      float y = cos(elevation)*(p.y-1.32)-sin(elevation)*p.z;
      float depth = sin(elevation)*(p.y-1.32)+cos(elevation)*p.z;
      gl_Position = vec4(p.x*scale/aspect, y*scale, -depth/8.0, 1.0);
      float diffuse = max(0.0, dot(normalize(n), normalize(vec3(-0.5,0.85,0.7))));
      shaded = color * (0.56 + diffuse*0.48);
    }`;
  const fragmentSource = `precision mediump float; varying vec3 shaded;
    void main() { gl_FragColor = vec4(shaded,1.0); }`;

  function decodeModel(encoded) {
    const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
    const header = new DataView(bytes.buffer), jsonLength = header.getUint32(12, true);
    const doc = JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20+jsonLength)));
    const binaryOffset = 28+jsonLength;
    const data = [];
    for (const mesh of doc.meshes) for (const part of mesh.primitives) {
      const read = name => {
        const accessor = doc.accessors[part.attributes[name]], view = doc.bufferViews[accessor.bufferView];
        return new Float32Array(bytes.buffer, binaryOffset+view.byteOffset, accessor.count*3);
      };
      const positions = read('POSITION'), normals = read('NORMAL');
      const color = doc.materials[part.material].pbrMetallicRoughness.baseColorFactor;
      for (let i=0; i<positions.length; i+=3) data.push(...positions.subarray(i,i+3), ...normals.subarray(i,i+3), ...color.slice(0,3));
    }
    return new Float32Array(data);
  }

  class CharacterRenderer {
    constructor(canvas = document.createElement('canvas'), roles = Object.keys(window.CharacterGLB)) {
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
      this.uniforms = Object.fromEntries(['rotation','elevation','scale','aspect'].map(key=>[key,gl.getUniformLocation(this.program,key)]));
      this.attributes = ['position','normal','color'].map(key=>gl.getAttribLocation(this.program,key));
      this.models = {};
      for (const role of roles) {
        const data=decodeModel(window.CharacterGLB[role]), buffer=gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER,buffer); gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);
        this.models[role]={buffer,count:data.length/9};
      }
      this.cache = new Map();
      gl.enable(gl.DEPTH_TEST);
      canvas.addEventListener('webglcontextlost', event => { event.preventDefault(); this.lost=true; });
      canvas.addEventListener('webglcontextrestored', () => location.reload());
    }
    render(role, yaw=0, elevation=0.51, zoom=1) {
      if (this.lost) return;
      const gl=this.gl, model=this.models[role];
      gl.viewport(0,0,this.canvas.width,this.canvas.height);
      gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.useProgram(this.program); gl.bindBuffer(gl.ARRAY_BUFFER,model.buffer);
      this.attributes.forEach((attribute,i)=>{
        gl.enableVertexAttribArray(attribute); gl.vertexAttribPointer(attribute,3,gl.FLOAT,false,36,i*12);
      });
      gl.uniform2f(this.uniforms.rotation,Math.cos(yaw),Math.sin(yaw));
      gl.uniform1f(this.uniforms.elevation,elevation);
      gl.uniform1f(this.uniforms.scale,0.59*zoom);
      gl.uniform1f(this.uniforms.aspect,this.canvas.width/this.canvas.height);
      gl.drawArrays(gl.TRIANGLES,0,model.count);
    }
    sprite(role, angle=0) {
      const steps=24, index=((Math.round(angle/(Math.PI*2)*steps)%steps)+steps)%steps;
      const key=role+':'+index;
      if (!this.cache.has(key)) {
        this.canvas.width=192; this.canvas.height=256;
        this.render(role,index/steps*Math.PI*2);
        const image=document.createElement('canvas'); image.width=192; image.height=256;
        image.getContext('2d').drawImage(this.canvas,0,0);
        this.cache.set(key,image);
      }
      return this.cache.get(key);
    }
  }
  window.CharacterRenderer=CharacterRenderer;
})();
