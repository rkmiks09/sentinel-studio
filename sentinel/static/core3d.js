'use strict';
// Native WebGL rasterization of a rotating, lit metallic polyhedron. No external assets.
(()=>{
const c=document.createElement('canvas');c.width=c.height=512;
const gl=c.getContext('webgl',{alpha:true,antialias:true,premultipliedAlpha:false,preserveDrawingBuffer:true});
if(!gl)return;
try{
 const shader=(type,src)=>{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error('shader unavailable');return s};
 const prog=gl.createProgram();
 gl.attachShader(prog,shader(gl.VERTEX_SHADER,`attribute vec3 pos;attribute vec3 normal;uniform float angle;uniform float tilt;varying vec3 n;varying vec3 p;void main(){float c=cos(angle),s=sin(angle),d=cos(tilt),e=sin(tilt);mat3 r=mat3(c,0.,-s,0.,1.,0.,s,0.,c);mat3 t=mat3(1.,0.,0.,0.,d,e,0.,-e,d);p=t*r*pos;n=t*r*normal;gl_Position=vec4(p.xy*.80,p.z*.5,1.);}`));
 gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,`precision mediump float;varying vec3 n;varying vec3 p;void main(){vec3 N=normalize(n);vec3 L=normalize(vec3(-.6,.8,-1.));float dif=max(0.,dot(N,L));float sp=pow(max(0.,dot(reflect(-L,N),vec3(0.,0.,-1.))),20.);float edge=pow(1.-abs(N.z),2.);float fill=max(0.,dot(N,normalize(vec3(.8,-.2,-.4))));float rim=pow(max(0.,1.-abs(N.z)),3.);float bands=pow(max(0.,cos(p.y*37.)),18.);float seam=pow(max(0.,cos(atan(p.z,p.x)*12.)),30.);vec3 col=vec3(.035,.045,.065)+dif*vec3(.32,.39,.47)+fill*vec3(.15,.20,.25)+sp*vec3(.70,.82,.95)+rim*vec3(.09,.23,.30)+bands*vec3(.025,.08,.12)+seam*vec3(.025,.06,.085);gl_FragColor=vec4(col,1.);}`));
 gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error('link');gl.useProgram(prog);
 const phi=(1+Math.sqrt(5))/2,vs=[[-1,phi,0],[1,phi,0],[-1,-phi,0],[1,-phi,0],[0,-1,phi],[0,1,phi],[0,-1,-phi],[0,1,-phi],[phi,0,-1],[phi,0,1],[-phi,0,-1],[-phi,0,1]];
 const faces=[[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]];
 const norm=v=>{const l=Math.hypot(...v);return v.map(x=>x/l)}, mid=(a,b)=>norm(a.map((x,i)=>x+b[i]));const data=[];
 function tri(a,b,d){const u=b.map((x,i)=>x-a[i]),v=d.map((x,i)=>x-a[i]),n=norm([u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]);for(const p of [a,b,d])data.push(...p,...n);}
 for(const f of faces){const [a,b,d]=f.map(i=>norm(vs[i])),ab=mid(a,b),bd=mid(b,d),da=mid(d,a);for(const [x,y,z] of [[a,ab,da],[ab,b,bd],[da,bd,d],[ab,bd,da]]){const xy=mid(x,y),yz=mid(y,z),zx=mid(z,x);tri(x,xy,zx);tri(xy,y,yz);tri(zx,yz,z);tri(xy,yz,zx);}}
 const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
 for(const [name,offset] of [['pos',0],['normal',12]]){const loc=gl.getAttribLocation(prog,name);gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,3,gl.FLOAT,false,24,offset)}
 const a=gl.getUniformLocation(prog,'angle'),t=gl.getUniformLocation(prog,'tilt');gl.enable(gl.DEPTH_TEST);gl.clearColor(0,0,0,0);
 globalThis.sentinelCore3D=(ctx,x,y,r,angle,tilt)=>{if(gl.isContextLost())return false;gl.viewport(0,0,512,512);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.uniform1f(a,angle);gl.uniform1f(t,tilt);gl.drawArrays(gl.TRIANGLES,0,data.length/6);ctx.drawImage(c,x-r*1.25,y-r*1.25,r*2.5,r*2.5);return true};
}catch{ /* existing 2D projection remains usable */ }
})();
