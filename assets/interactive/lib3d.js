/* lib3d.js — مكتبة ثلاثية الأبعاد صغيرة (WebGL خام، بلا إنترنت) لدروس الأستاذ سعيد */
(function(){
var M={};
M.id=function(){return [1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];};
M.mul=function(a,b){var o=new Array(16);for(var c=0;c<4;c++)for(var r=0;r<4;r++){var s=0;for(var k=0;k<4;k++)s+=a[k*4+r]*b[c*4+k];o[c*4+r]=s;}return o;};
M.persp=function(f,asp,n,fa){var t=1/Math.tan(f/2);return [t/asp,0,0,0,0,t,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0];};
function sub(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]];}
function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}
function norm(a){var l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l];}
function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
M.look=function(e,t,u){var z=norm(sub(e,t)),x=norm(cross(u,z)),y=cross(z,x);return [x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,e),-dot(y,e),-dot(z,e),1];};
function T(p){return [1,0,0,0,0,1,0,0,0,0,1,0,p[0],p[1],p[2],1];}
function S(s){return [s[0],0,0,0,0,s[1],0,0,0,0,s[2],0,0,0,0,1];}
function RX(a){var c=Math.cos(a),s=Math.sin(a);return [1,0,0,0,0,c,s,0,0,-s,c,0,0,0,0,1];}
function RY(a){var c=Math.cos(a),s=Math.sin(a);return [c,0,-s,0,0,1,0,0,s,0,c,0,0,0,0,1];}
function RZ(a){var c=Math.cos(a),s=Math.sin(a);return [c,s,0,0,-s,c,0,0,0,0,1,0,0,0,0,1];}
M.trs=function(p,r,s){return M.mul(T(p),M.mul(RZ(r[2]),M.mul(RY(r[1]),M.mul(RX(r[0]),S(s)))));};

/* ===== هندسة ===== */
var G={};
G.box=function(w,h,d){var x=w/2,y=h/2,z=d/2,P=[],N=[],I=[];
  [[[0,0,1],[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]],[[0,0,-1],[x,-y,-z],[-x,-y,-z],[-x,y,-z],[x,y,-z]],[[1,0,0],[x,-y,z],[x,-y,-z],[x,y,-z],[x,y,z]],[[-1,0,0],[-x,-y,-z],[-x,-y,z],[-x,y,z],[-x,y,-z]],[[0,1,0],[-x,y,z],[x,y,z],[x,y,-z],[-x,y,-z]],[[0,-1,0],[-x,-y,-z],[x,-y,-z],[x,-y,z],[-x,-y,z]]].forEach(function(f){var b=P.length/3;for(var i=1;i<5;i++){P.push(f[i][0],f[i][1],f[i][2]);N.push(f[0][0],f[0][1],f[0][2]);}I.push(b,b+1,b+2,b,b+2,b+3);});
  return {p:P,n:N,i:I};};
G.cyl=function(rt,rb,h,seg,caps){seg=seg||24;var P=[],N=[],I=[],sl=(rb-rt)/h;
  for(var i=0;i<=seg;i++){var a=i/seg*Math.PI*2,c=Math.cos(a),s=Math.sin(a),n=norm([c,sl,s]);P.push(c*rt,h/2,s*rt,c*rb,-h/2,s*rb);N.push(n[0],n[1],n[2],n[0],n[1],n[2]);}
  for(var j=0;j<seg;j++){var k=j*2;I.push(k,k+1,k+2,k+1,k+3,k+2);}
  if(caps!==false){[[rt,h/2,1],[rb,-h/2,-1]].forEach(function(cp){if(cp[0]<=0)return;var b=P.length/3;P.push(0,cp[1],0);N.push(0,cp[2],0);for(var i=0;i<=seg;i++){var a=i/seg*Math.PI*2;P.push(Math.cos(a)*cp[0],cp[1],Math.sin(a)*cp[0]);N.push(0,cp[2],0);}for(var j=0;j<seg;j++){if(cp[2]>0)I.push(b,b+j+2,b+j+1);else I.push(b,b+j+1,b+j+2);}});}
  return {p:P,n:N,i:I};};
G.sphere=function(r,ws,hs){ws=ws||24;hs=hs||16;var P=[],N=[],I=[];
  for(var y=0;y<=hs;y++){var v=y/hs*Math.PI;for(var x=0;x<=ws;x++){var u=x/ws*Math.PI*2,nx=Math.sin(v)*Math.cos(u),ny=Math.cos(v),nz=Math.sin(v)*Math.sin(u);P.push(nx*r,ny*r,nz*r);N.push(nx,ny,nz);}}
  for(var y2=0;y2<hs;y2++)for(var x2=0;x2<ws;x2++){var a=y2*(ws+1)+x2,b=a+ws+1;I.push(a,a+1,b,a+1,b+1,b);}
  return {p:P,n:N,i:I};};
/* أنبوب يمرّ بنقاط pts (قائمة [x,y,z]) بنصف قطر r */
G.tube=function(pts,r,seg){seg=seg||10;var P=[],N=[],I=[],m=pts.length;
  for(var i=0;i<m;i++){var a=pts[Math.max(0,i-1)],b=pts[Math.min(m-1,i+1)],t=norm(sub(b,a)),up=Math.abs(t[1])>.95?[1,0,0]:[0,1,0],x=norm(cross(up,t)),y=cross(t,x);
    for(var k=0;k<=seg;k++){var q=k/seg*Math.PI*2,c=Math.cos(q),s=Math.sin(q),nx=x[0]*c+y[0]*s,ny=x[1]*c+y[1]*s,nz=x[2]*c+y[2]*s;P.push(pts[i][0]+nx*r,pts[i][1]+ny*r,pts[i][2]+nz*r);N.push(nx,ny,nz);}}
  for(var i2=0;i2<m-1;i2++)for(var k2=0;k2<seg;k2++){var a2=i2*(seg+1)+k2,b2=a2+seg+1;I.push(a2,b2,a2+1,a2+1,b2,b2+1);}
  return {p:P,n:N,i:I};};
/* مضلّع محدّب مسطّح مُسمَّك: pts في المستوى XY، سُمك d على Z */
G.prism=function(pts,d){var P=[],N=[],I=[],n=pts.length,z=d/2;
  var b=0;pts.forEach(function(p){P.push(p[0],p[1],z);N.push(0,0,1);});for(var i=1;i<n-1;i++)I.push(0,i,i+1);
  b=P.length/3;pts.forEach(function(p){P.push(p[0],p[1],-z);N.push(0,0,-1);});for(var j=1;j<n-1;j++)I.push(b,b+j+1,b+j);
  for(var k=0;k<n;k++){var p1=pts[k],p2=pts[(k+1)%n],e=norm([p2[1]-p1[1],-(p2[0]-p1[0]),0]),bb=P.length/3;
    P.push(p1[0],p1[1],z,p2[0],p2[1],z,p2[0],p2[1],-z,p1[0],p1[1],-z);for(var q=0;q<4;q++)N.push(e[0],e[1],0);I.push(bb,bb+1,bb+2,bb,bb+2,bb+3);}
  return {p:P,n:N,i:I};};

/* ===== المشهد ===== */
var VS="attribute vec3 aP;attribute vec3 aN;uniform mat4 uMVP;uniform mat4 uM;varying vec3 vN;varying vec3 vW;void main(){vN=mat3(uM[0].xyz,uM[1].xyz,uM[2].xyz)*aN;vW=(uM*vec4(aP,1.)).xyz;gl_Position=uMVP*vec4(aP,1.);}";
var FS="precision mediump float;varying vec3 vN;varying vec3 vW;uniform vec3 uC;uniform vec3 uCam;uniform float uA;uniform float uE;uniform float uPick;uniform vec3 uPC;uniform vec3 uL;uniform float uAmb;void main(){if(uPick>.5){gl_FragColor=vec4(uPC,1.);return;}vec3 n=normalize(vN);vec3 l1=normalize(uL),l2=normalize(vec3(-.6,.25,-.5)),v=normalize(uCam-vW);if(dot(n,v)<0.)n=-n;float d=max(dot(n,l1),0.)*.62+max(dot(n,l2),0.)*.2;vec3 h=normalize(l1+v);float sp=pow(max(dot(n,h),0.),40.)*.25;vec3 c=uC*(uAmb+d)+sp+uC*uE;gl_FragColor=vec4(c,uA);}";

function scene(cv,o){o=o||{};
  var gl=cv.getContext("webgl",{antialias:true,alpha:false,preserveDrawingBuffer:true})||cv.getContext("experimental-webgl");
  var S={light:[.45,.85,.55],amb:.34,cam:{yaw:o.yaw==null?.5:o.yaw,pitch:o.pitch==null?.35:o.pitch,dist:o.dist||6,target:o.target||[0,0,0],fov:o.fov||.7},bg:o.bg||[.93,.96,1],nodes:[],orbit:o.orbit!==false,ratio:o.ratio||.9,minD:o.minD||2,maxD:o.maxD||14,minPitch:o.minPitch==null?-1.2:o.minPitch,maxPitch:o.maxPitch==null?1.45:o.maxPitch};
  if(!gl){S.nogl=true;return S;}
  function sh(t,s){var x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);return x;}
  var pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,VS));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(pr);gl.useProgram(pr);
  var loc={};["uMVP","uM","uC","uCam","uA","uE","uPick","uPC","uL","uAmb"].forEach(function(n){loc[n]=gl.getUniformLocation(pr,n);});
  var aP=gl.getAttribLocation(pr,"aP"),aN=gl.getAttribLocation(pr,"aN");gl.enableVertexAttribArray(aP);gl.enableVertexAttribArray(aN);
  gl.enable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
  var nid=1,byId={};
  S.add=function(g,op){op=op||{};var n={g:g,color:op.color||[.8,.8,.8],pos:op.pos||[0,0,0],rot:op.rot||[0,0,0],scale:op.scale||[1,1,1],alpha:op.alpha==null?1:op.alpha,emis:op.emis||0,pick:!!op.pick,occ:!!op.occ,visible:true,parent:op.parent||null,tag:op.tag,id:nid++};
    n.vb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,n.vb);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(g.p),gl.STATIC_DRAW);
    n.nb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,n.nb);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(g.n),gl.STATIC_DRAW);
    n.ib=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,n.ib);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(g.i),gl.STATIC_DRAW);n.cnt=g.i.length;
    S.nodes.push(n);byId[n.id]=n;return n;};
  /* عقدة فارغة للتجميع */
  S.group=function(op){return S.add({p:[0,0,0],n:[0,1,0],i:[]},op);};
  S.remove=function(n){var i=S.nodes.indexOf(n);if(i>=0){S.nodes.splice(i,1);delete byId[n.id];gl.deleteBuffer(n.vb);gl.deleteBuffer(n.nb);gl.deleteBuffer(n.ib);}S.nodes.forEach(function(x){if(x.parent===n)S.remove(x);});};
  S.clear=function(){S.nodes.slice().forEach(function(n){S.remove(n);});};
  function model(n){var m=M.trs(n.pos,n.rot,n.scale);return n.parent?M.mul(model(n.parent),m):m;}
  function visible(n){return n.visible&&(!n.parent||visible(n.parent));}
  var VP=null,eye=[0,0,0],W=1,H=1;
  S.resize=function(){var w=cv.clientWidth||300,d=Math.min(window.devicePixelRatio||1,2),h=Math.round(w*S.ratio);if(S.fixedH)h=S.fixedH;
    if(cv.width!==Math.round(w*d)||cv.height!==Math.round(h*d)){cv.width=Math.round(w*d);cv.height=Math.round(h*d);}cv.style.height=h+"px";W=cv.width;H=cv.height;};
  function cams(){var c=S.cam,cp=Math.cos(c.pitch);eye=[c.target[0]+c.dist*cp*Math.sin(c.yaw),c.target[1]+c.dist*Math.sin(c.pitch),c.target[2]+c.dist*cp*Math.cos(c.yaw)];
    VP=M.mul(M.persp(c.fov,W/H,.1,100),M.look(eye,c.target,[0,1,0]));}
  function pass(pick){gl.viewport(0,0,W,H);if(pick)gl.clearColor(0,0,0,1);else gl.clearColor(S.bg[0],S.bg[1],S.bg[2],1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    var opq=[],tr=[];S.nodes.forEach(function(n){if(!n.cnt||!visible(n))return;if(pick&&!n.pick&&!n.occ)return;(n.alpha<1&&!pick?tr:opq).push(n);});
    function dr(n){var m=model(n);gl.uniformMatrix4fv(loc.uMVP,false,new Float32Array(M.mul(VP,m)));gl.uniformMatrix4fv(loc.uM,false,new Float32Array(m));
      gl.uniform3fv(loc.uC,n.color);gl.uniform3fv(loc.uCam,eye);gl.uniform3fv(loc.uL,S.light);gl.uniform1f(loc.uAmb,S.amb);gl.uniform1f(loc.uA,n.alpha);gl.uniform1f(loc.uE,n.emis);gl.uniform1f(loc.uPick,pick?1:0);gl.uniform3f(loc.uPC,n.pick?(n.id&255)/255:0,n.pick?((n.id>>8)&255)/255:0,0);
      gl.bindBuffer(gl.ARRAY_BUFFER,n.vb);gl.vertexAttribPointer(aP,3,gl.FLOAT,false,0,0);gl.bindBuffer(gl.ARRAY_BUFFER,n.nb);gl.vertexAttribPointer(aN,3,gl.FLOAT,false,0,0);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,n.ib);gl.drawElements(gl.TRIANGLES,n.cnt,gl.UNSIGNED_SHORT,0);}
    opq.forEach(dr);gl.depthMask(false);tr.forEach(dr);gl.depthMask(true);}
  S.render=function(){S.resize();cams();pass(false);if(S.onframe)S.onframe();};
  var pend=false;S.dirty=function(){if(pend)return;pend=true;requestAnimationFrame(function(){pend=false;S.render();});};
  S.pick=function(x,y){S.resize();cams();pass(true);var d=cv.width/cv.clientWidth,px=new Uint8Array(4);gl.readPixels(Math.round(x*d),Math.round(H-y*d),1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);var id=px[0]+px[1]*256;pass(false);return id?byId[id]||null:null;};
  S.project=function(p){cams();var v=VP,x=p[0],y=p[1],z=p[2],w=v[3]*x+v[7]*y+v[11]*z+v[15],cx=(v[0]*x+v[4]*y+v[8]*z+v[12])/w,cy=(v[1]*x+v[5]*y+v[9]*z+v[13])/w;return [(cx*.5+.5)*cv.clientWidth,(1-(cy*.5+.5))*cv.clientHeight];};
  /* تفاعل: سحب = دوران، نقرة = اختيار، قرص/عجلة = تقريب */
  var ps={},drag=false,sx=0,sy=0,pd=0;
  cv.style.touchAction="none";
  cv.addEventListener("pointerdown",function(e){cv.setPointerCapture&&cv.setPointerCapture(e.pointerId);ps[e.pointerId]=[e.clientX,e.clientY];drag=false;sx=e.clientX;sy=e.clientY;var k=Object.keys(ps);if(k.length===2)pd=Math.hypot(ps[k[0]][0]-ps[k[1]][0],ps[k[0]][1]-ps[k[1]][1]);});
  cv.addEventListener("pointermove",function(e){if(!ps[e.pointerId])return;var k=Object.keys(ps),o=ps[e.pointerId];
    if(k.length===2){ps[e.pointerId]=[e.clientX,e.clientY];var nd=Math.hypot(ps[k[0]][0]-ps[k[1]][0],ps[k[0]][1]-ps[k[1]][1]);if(pd){S.cam.dist=Math.max(S.minD,Math.min(S.maxD,S.cam.dist*pd/nd));S.dirty();}pd=nd;drag=true;return;}
    if(Math.hypot(e.clientX-sx,e.clientY-sy)>6)drag=true;
    if(drag&&S.orbit){S.cam.yaw-=(e.clientX-o[0])*.01;S.cam.pitch=Math.max(S.minPitch,Math.min(S.maxPitch,S.cam.pitch+(e.clientY-o[1])*.01));S.dirty();if(S.onorbit)S.onorbit();}
    ps[e.pointerId]=[e.clientX,e.clientY];});
  function up(e){var was=ps[e.pointerId];delete ps[e.pointerId];if(was&&!drag&&e.type==="pointerup"&&Object.keys(ps).length===0){var r=cv.getBoundingClientRect(),n=S.pick(e.clientX-r.left,e.clientY-r.top);if(S.ontap)S.ontap(n,e.clientX-r.left,e.clientY-r.top);}}
  cv.addEventListener("pointerup",up);cv.addEventListener("pointercancel",up);
  cv.addEventListener("wheel",function(e){e.preventDefault();S.cam.dist=Math.max(S.minD,Math.min(S.maxD,S.cam.dist*(1+e.deltaY*.001)));S.dirty();},{passive:false});
  window.addEventListener("resize",S.dirty);
  return S;}
window.G3={M:M,G:G,scene:scene,norm:norm,cross:cross};
})();
