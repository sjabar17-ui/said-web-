/* تبويبات ثلاثية الأبعاد للدروس (window.T3) — تعتمد على lib.js و lib3d.js */
(function(){
var PI=Math.PI,G=function(){return G3.G;};
function mk(p,o){var w=L.el("div","");w.style.cssText="position:relative;overflow:hidden;border-radius:16px";var cv=L.el("canvas","cv");w.appendChild(cv);p.appendChild(w);
  var S=G3.scene(cv,o);if(S.nogl){p.appendChild(L.el("div","learn","جِهَازُكَ لَا يَدْعَمُ الْعَرْضَ ثُلَاثِيَّ الْأَبْعَادِ."));return null;}
  S.cv=cv;S.wrap=w;var list=[];
  S.labels=function(arr){list.forEach(function(l){l.remove();});list=[];arr.forEach(function(a){var q=S.project(a[1]),l=L.el("div","",a[0]);l.style.cssText="position:absolute;pointer-events:none;font-weight:700;font-size:"+(a[2]||12)+"px;color:#0f172a;background:rgba(255,255,255,.88);border-radius:8px;padding:0 6px;line-height:1.7;white-space:nowrap;transform:translate(-50%,-50%);left:"+q[0]+"px;top:"+q[1]+"px";w.appendChild(l);list.push(l);});};
  return S;}
function loop(S,fn){(function f(t){if(!document.body.contains(S.cv))return;fn(t||0);S.dirty();requestAnimationFrame(f);})();}
function info(p,h){var d=L.el("div","learn");d.innerHTML=h||"";p.appendChild(d);return d;}
function btn(p,t,cls,fn){var b=L.el("button","b "+(cls||""),t);b.onclick=fn;p.appendChild(b);return b;}
function row(p){var r=L.el("div","row");p.appendChild(r);return r;}
var T3=window.T3={};

/* ---- القلب والنبض ---- */
T3.heart=function(p){
  p.appendChild(L.el("h2","","قَلْبِي يَنْبِضُ"));
  var S=mk(p,{ratio:.8,yaw:.3,pitch:.2,dist:11,bg:[.98,.93,.93],target:[0,.4,0],minD:6,maxD:14});if(!S)return;
  var H=S.group({pos:[0,0,0]});
  S.add(G().sphere(1,28,18),{pos:[-.55,.35,0],scale:[1,1.05,.95],color:[.8,.1,.15],parent:H});
  S.add(G().sphere(1,28,18),{pos:[.55,.35,0],scale:[1,1.05,.95],color:[.85,.12,.18],parent:H});
  S.add(G().cyl(1.45,0,1.9,28,false),{pos:[0,-.75,0],color:[.78,.08,.14],parent:H});
  S.add(G().cyl(.28,.28,1.2,12),{pos:[-.35,1.7,0],color:[.9,.3,.3],parent:H});
  S.add(G().cyl(.24,.24,1.2,12),{pos:[.45,1.7,0],color:[.3,.4,.8],parent:H});
  var bpm=70,t0=0,cnt=0,last=-1,mode="sit",out=info(p,"");
  var r=row(p);var M={sit:["🪑 جُلُوسٌ",70],walk:["🚶 مَشْيٌ",100],run:["🏃 جَرْيٌ",150]},bs={};
  Object.keys(M).forEach(function(k){bs[k]=btn(r,M[k][0],k==="sit"?"pri":"",function(){mode=k;bpm=M[k][1];Object.keys(bs).forEach(function(x){bs[x].className="b "+(x===k?"pri":"");});txt();});});
  function txt(){out.innerHTML="الْحَالَةُ: <b>"+M[mode][0]+"</b><br>نَبْضُ الْقَلْبِ ≈ <b dir=\"ltr\">"+bpm+"</b> دَقَّةً فِي الدَّقِيقَةِ.<br>"+(mode==="sit"?"فِي الرَّاحَةِ يَنْبِضُ الْقَلْبُ بِبُطْءٍ.":mode==="walk"?"يَزْدَادُ الْجُهْدُ الْعَضَلِيُّ فَتَزْدَادُ الدَّقَّاتُ.":"كُلَّمَا زَادَ الْجُهْدُ تَسَارَعَ النَّبْضُ.");}
  txt();
  loop(S,function(t){var ph=((t/1000)*bpm/60)%1,s=1+.16*Math.exp(-7*ph);H.scale=[s,s,s];});
};

/* ---- رحلة ماء الحنفية ---- */
T3.water=function(p){
  p.appendChild(L.el("h2","","أَلْمِسُ كُلَّ مَحَطَّةٍ فِي رِحْلَةِ الْمَاءِ"));
  var S=mk(p,{ratio:.7,yaw:0,pitch:.2,dist:16.5,bg:[.9,.96,1],target:[.5,1.6,0],minD:9,maxD:22});if(!S)return;
  var g=G(),st=[];
  function stn(geo,op,name,txt){op.pick=true;op.tag={n:name,t:txt};var n=S.add(geo,op);st.push([name,[op.pos[0],op.pos[1]+(op.up||1),op.pos[2]]]);return n;}
  S.add(g.box(16,.1,3),{pos:[.5,-.05,0],color:[.62,.84,.5]});
  stn(g.cyl(1,1,.5,24),{pos:[-6,.25,0],color:[.2,.55,.9]},"مَصْدَرُ الْمَاءِ","الْمَاءُ يَأْتِي مِنْ مَصْدَرٍ: نَهْرٍ أَوْ جَبَلٍ أَوْ بِئْرٍ أَوْ بَحْرٍ أَوْ سَدٍّ.");
  stn(g.box(1.8,.9,1.2),{pos:[-3.6,.45,0],color:[.3,.8,.7]},"مَحَطَّةُ التَّطْهِيرِ","تُطَهِّرُ الْمَاءَ لِيَصِيرَ صَالِحًا لِلشُّرْبِ.");
  stn(g.sphere(.55,16,12),{pos:[-1.6,.55,0],color:[.7,.2,.7]},"الْمَضَخَّةُ","تَدْفَعُ الْمَاءَ نَحْوَ الْخَزَّانِ.");
  S.add(g.cyl(.12,.12,2.4,10),{pos:[.8,1.2,.5],color:[.5,.5,.55]});S.add(g.cyl(.12,.12,2.4,10),{pos:[.8,1.2,-.5],color:[.5,.5,.55]});
  var tk=stn(g.cyl(1.1,.7,1.3,24),{pos:[.8,3.05,0],color:[.25,.6,.95],up:1.1},"خَزَّانُ الْمَاءِ","يُخَزِّنُ الْمَاءَ لِيُوَزَّعَ عَلَى الْبُيُوتِ.");
  stn(g.sphere(.32,14,10),{pos:[3.1,.5,0],color:[.9,.1,.4]},"صِمَامُ التَّحَكُّمِ","يُنَظِّمُ تَوْزِيعَ الْمَاءِ.");
  stn(g.box(.9,.6,.7),{pos:[4.7,.45,0],color:[.95,.85,.15]},"عَدَّادُ الْمَاءِ","يَقِيسُ كَمِّيَّةَ الْمَاءِ الْمُسْتَهْلَكِ.");
  S.add(g.box(2.2,1.6,1.8),{pos:[7.4,.8,0],color:[.95,.9,.8]});S.add(g.prism([[-1.3,0],[1.3,0],[0,1]],1.9),{pos:[7.4,1.6,0],color:[.7,.25,.2]});
  stn(g.cyl(.1,.1,.5,10),{pos:[6.2,1,0],color:[.7,.7,.75],up:.7},"حَنَفِيَّةُ الْمَنْزِلِ","يَصِلُ الْمَاءُ إِلَى الْحَنَفِيَّةِ فِي الْبَيْتِ.");
  var P=[[-6,.3,0],[-3.6,.3,0],[-1.6,.3,0],[-.4,.3,0],[-.4,3,0],[.8,3,0],[.8,2.4,0],[1.8,2.4,0],[1.8,.3,0],[3.1,.3,0],[4.7,.3,0],[6.2,.3,0],[6.2,.9,0]];
  S.add(g.tube(P,.07,8),{color:[.45,.5,.6]});
  var seg=[],tot=0;for(var i=0;i<P.length-1;i++){var d=Math.hypot(P[i+1][0]-P[i][0],P[i+1][1]-P[i][1],P[i+1][2]-P[i][2]);seg.push(d);tot+=d;}
  var dr=[];for(var k=0;k<16;k++)dr.push(S.add(g.sphere(.13,8,6),{color:[.3,.7,1],emis:.7}));
  var out=info(p,"أَلْمِسُ جُزْءًا لِأَعْرِفَ دَوْرَهُ.");
  S.ontap=function(n){if(n&&n.tag){out.innerHTML="<b>"+n.tag.n+":</b> "+n.tag.t;}};
  S.onframe2=0;
  loop(S,function(t){for(var k=0;k<dr.length;k++){var u=((t/9000)+k/dr.length)%1*tot,j=0;while(j<seg.length-1&&u>seg[j]){u-=seg[j];j++;}var f=u/seg[j],a=P[j],b=P[j+1];dr[k].pos=[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f,a[2]+(b[2]-a[2])*f];}});
  var oldf=S.onframe;S.onframe=function(){S.labels(st.map(function(x,i){return [x[0],[x[1][0],x[1][1]+(i%2?1.1:0),x[1][2]],9];}));};
};

/* ---- التناظر: فراشة تنطوي ---- */
T3.fold=function(p){
  p.appendChild(L.el("h2","","أَطْوِي الْفَرَاشَةَ عَلَى خَطِّ التَّنَاظُرِ"));
  var S=mk(p,{ratio:.9,yaw:.15,pitch:.15,dist:11,bg:[.96,.98,1],target:[0,-.3,0],minD:6,maxD:14});if(!S)return;
  var g=G();
  function wing(sgn,par){var up=[[0,.2],[1.3,1.5],[2.5,1.2],[2.3,-.1],[1.2,-.4]],lo=[[0,-.1],[1.2,-.5],[2.0,-1.5],[1.0,-2],[.2,-1]];
    function m(a){var r=a.map(function(q){return [sgn*q[0],q[1]];});return sgn<0?r.reverse():r;}
    S.add(g.prism(m(up),.08),{color:[.95,.5,.1],parent:par});S.add(g.prism(m(lo),.08),{color:[.9,.35,.1],parent:par,pos:[0,0,.01]});
    S.add(g.sphere(.28,12,8),{pos:[sgn*1.7,.6,.07],scale:[1,1,.3],color:[.15,.1,.3],parent:par});S.add(g.sphere(.2,12,8),{pos:[sgn*1.2,-1.1,.07],scale:[1,1,.3],color:[.15,.1,.3],parent:par});}
  var R=S.group({}),Lw=S.group({});wing(1,R);wing(-1,Lw);
  S.add(g.cyl(.12,.12,2.8,10),{pos:[0,-.3,0],color:[.25,.15,.1]});S.add(g.sphere(.2,10,8),{pos:[0,1.2,0],color:[.25,.15,.1]});
  S.add(g.cyl(.025,.025,3.6,6),{pos:[0,-.2,.12],color:[.9,.1,.1],emis:.8});
  var sl=L.el("input");sl.type="range";sl.min=0;sl.max=180;sl.value=0;sl.style.width="100%";p.appendChild(sl);
  var out=info(p,"");
  function upd(){var a=+sl.value*PI/180;Lw.rot=[0,a,0];out.innerHTML=(+sl.value>=178)?"<b>انْطَبَقَ الْجَنَاحَانِ تَمَامًا</b> عَلَى الْخَطِّ الْأَحْمَرِ، فَالْفَرَاشَةُ <b>مُتَنَاظِرَةٌ</b> وَالْخَطُّ هُوَ <b>مِحْوَرُ التَّنَاظُرِ</b>.":"أُحَرِّكُ الشَّرِيطَ لِأَطْوِيَ الْجَنَاحَ الْأَيْسَرَ عَلَى الْأَيْمَنِ.";S.dirty();}
  sl.oninput=upd;upd();
};

/* ---- فرز النفايات ---- */
T3.bins=function(p){
  p.appendChild(L.el("h2","","أَلْمِسُ نُفَايَةً ثُمَّ الْحَاوِيَةَ الْمُنَاسِبَةَ"));
  var S=mk(p,{ratio:.75,yaw:0,pitch:.5,dist:12,bg:[.93,.97,.93],target:[0,.8,1],minD:8,maxD:15});if(!S)return;
  var g=G();S.add(g.box(12,.1,8),{pos:[0,-.05,1.5],color:[.8,.85,.8]});
  var B=[["o","بَقَايَا الْأَكْلِ",[.2,.65,.25]],["pl","بَلَاسْتِيكٌ",[.2,.45,.9]],["pa","وَرَقٌ",[.9,.75,.2]],["gl","زُجَاجٌ",[.2,.75,.75]],["me","مَعْدِنٌ",[.55,.58,.65]]],bins={},lab=[];
  B.forEach(function(b,i){var x=(i-2)*2.2;bins[b[0]]=S.add(g.cyl(.85,.7,1.6,20),{pos:[x,.8,-.5],color:b[2],pick:true,tag:{bin:b[0],n:b[1]}});lab.push([b[1],[x,2.1,-.5],11]);});
  var IT=[["o","🍌",g.sphere(.32,12,8),[.95,.85,.2]],["pl","🧴",g.cyl(.2,.2,.8,12),[.4,.7,1]],["pa","📰",g.box(.8,.1,.6),[.95,.95,.9]],["gl","🍾",g.cyl(.2,.25,.8,12),[.3,.8,.5]],["me","🥫",g.cyl(.3,.3,.5,14),[.7,.7,.75]],["o","🍎",g.sphere(.3,12,8),[.9,.2,.2]]],its=[],sel=null,ok=0,out=info(p,"أَخْتَارُ نُفَايَةً مِنَ الصَّفِّ الْأَمَامِيِّ.");
  IT.forEach(function(it,i){var x=(i-2.5)*1.6,n=S.add(it[2],{pos:[x,.4,3.2],color:it[3],pick:true,tag:{item:i}});n.home=[x,.4,3.2];n.k=it[0];n.done=false;its.push(n);});
  var fly=null;
  S.ontap=function(n){if(!n||!n.tag)return;if(n.tag.item!=null){if(n.done||fly)return;sel=n;its.forEach(function(x){x.emis=x===n?.6:0;});out.innerHTML="اخْتَرْتُ نُفَايَةً. فِي أَيِّ حَاوِيَةٍ أَضَعُهَا؟";}
    else if(n.tag.bin&&sel&&!fly){if(sel.k===n.tag.bin){fly={n:sel,to:n.pos.slice(),t:0};sel.emis=0;ok++;out.innerHTML="✅ أَحْسَنْتَ! ("+ok+" / "+IT.length+")"+(ok===IT.length?" <b>أَفْرَزْتَ كُلَّ النُّفَايَاتِ.</b>":"");sel=null;}else{out.innerHTML="❌ لَيْسَتْ هَذِهِ الْحَاوِيَةَ الْمُنَاسِبَةَ، أُحَاوِلُ مَرَّةً أُخْرَى.";}}};
  loop(S,function(){if(fly){fly.t+=.04;var f=Math.min(1,fly.t),a=fly.n.home,b=[fly.to[0],2.2,fly.to[2]];fly.n.pos=[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f+Math.sin(f*PI)*2,a[2]+(b[2]-a[2])*f];if(f>=1){fly.n.visible=false;fly.n.done=true;fly=null;}}});
  S.onframe=function(){S.labels(lab);};
};

/* ---- المجموعات الغذائية الست ---- */
T3.plate=function(p){
  p.appendChild(L.el("h2","","أَبْنِي وَجْبَةً مُتَنَوِّعَةً: أَلْمِسُ كُلَّ مَجْمُوعَةٍ"));
  var S=mk(p,{ratio:.85,yaw:0,pitch:.9,dist:9,bg:[1,.97,.9],minD:6,maxD:12});if(!S)return;
  var g=G();S.add(g.cyl(3.6,3.6,.12,40),{pos:[0,-.06,0],color:[.95,.95,.95]});
  var F=[["اللُّحُومُ","🥩",[.8,.25,.25]],["الدُّهُونُ","🧈",[.95,.8,.2]],["الْفَوَاكِهُ وَالْخُضَرُ","🥗",[.25,.7,.3]],["الْحُبُوبُ","🍞",[.85,.6,.25]],["الْحَلِيبُ وَمُشْتَقَّاتُهُ","🥛",[.4,.6,.95]],["الْمَاءُ وَالْمَشْرُوبَاتُ","💧",[.3,.8,.9]]],nd=[],on=[],lab=[];
  F.forEach(function(f,i){var a=i/6*PI*2,x=Math.cos(a)*2.2,z=Math.sin(a)*2.2;var n=S.add(g.cyl(.95,.95,.35,28),{pos:[x,.2,z],color:f[2],pick:true,tag:{i:i}});nd.push(n);on.push(false);lab.push([f[1]+" "+f[0],[x,.9,z],12]);});
  var out=info(p,"الْوَجْبَةُ الصِّحِّيَّةُ فِيهَا غِذَاءٌ مِنْ كُلِّ مَجْمُوعَةٍ. الْمَجْمُوعَاتُ فِي وَجْبَتِي: <b>0 / 6</b>");
  S.ontap=function(n){if(!n||!n.tag||n.tag.i==null)return;var i=n.tag.i;on[i]=!on[i];n.pos[1]=on[i]?.7:.2;n.emis=on[i]?.5:0;var c=on.filter(Boolean).length;out.innerHTML="الْمَجْمُوعَاتُ فِي وَجْبَتِي: <b>"+c+" / 6</b>"+(c===6?"<br>🎉 <b>وَجْبَةٌ مُتَنَوِّعَةٌ وَصِحِّيَّةٌ:</b> فِيهَا غِذَاءٌ وَاحِدٌ عَلَى الْأَقَلِّ مِنْ كُلِّ مَجْمُوعَةٍ.":"");S.dirty();};
  S.onframe=function(){S.labels(lab);};S.dirty();
};

/* ---- المسطرة وقياس الطول ---- */
T3.ruler=function(p){
  p.appendChild(L.el("h2","","أَقِيسُ الْقَلَمَ بِالْمِسْطَرَةِ"));
  var S=mk(p,{ratio:.5,yaw:0,pitch:.95,dist:14,bg:[.95,.96,.98],target:[8.5,0,0],minD:9,maxD:24});if(!S)return;
  var g=G(),s=.9;S.add(g.box(21*s+.6,.15,2),{pos:[(20*s)/2-.0,0,0],color:[.95,.9,.6]});
  var lab=[];for(var i=0;i<=20;i++){S.add(g.box(.04,.05,.6),{pos:[i*s-0+(-0),.1,.45],color:[.8,.1,.1]});if(i%2===0)lab.push([""+i,[i*s,.2,.1],11]);for(var m=1;m<10&&i<20;m++)S.add(g.box(.02,.05,m===5?.4:.25),{pos:[i*s+m*s/10,.1,.58],color:[.1,.1,.1]});}
  var pen=S.group({pos:[0,.6,-.55]}),bd=S.add(g.cyl(.25,.25,1,12),{rot:[0,0,PI/2],color:[.15,.4,.9],parent:pen}),tip=S.add(g.cyl(0,.25,.5,12),{rot:[0,0,-PI/2],color:[.9,.7,.5],parent:pen});
  var sl=L.el("input");sl.type="range";sl.min=2;sl.max=40;sl.step=1;sl.value=24;sl.style.width="100%";p.appendChild(sl);var out=info(p,"");
  function upd(){var cm=+sl.value/2,L_=cm*s;bd.scale=[1,L_,1];bd.pos=[L_/2,0,0];tip.pos=[L_+.2,0,0];out.innerHTML="الْقَلَمُ يَبْدَأُ مِنَ الصِّفْرِ وَيَنْتَهِي عِنْدَ <b dir=\"ltr\">"+cm+" cm</b><br>أَيْ <b dir=\"ltr\">"+(cm*10)+" mm</b> لِأَنَّ <span dir=\"ltr\">1 cm = 10 mm</span>";S.dirty();}
  sl.oninput=upd;upd();S.onframe=function(){S.labels(lab);};S.dirty();
};

/* ---- الرئتان والتنفس ---- */
T3.lungs=function(p){
  p.appendChild(L.el("h2","","الرِّئَتَانِ تَنْتَفِخَانِ وَتَنْكَمِشَانِ"));
  var S=mk(p,{ratio:.8,yaw:.2,pitch:.15,dist:8,bg:[.96,.94,.98],minD:5,maxD:11});if(!S)return;
  var g=G();S.add(g.cyl(.22,.22,2.2,12),{pos:[0,1.2,0],color:[.85,.8,.85]});S.add(g.cyl(.13,.13,1.3,10),{pos:[-.5,.4,0],rot:[0,0,.6],color:[.85,.8,.85]});S.add(g.cyl(.13,.13,1.3,10),{pos:[.5,.4,0],rot:[0,0,-.6],color:[.85,.8,.85]});
  var A=S.group({pos:[-1.3,-.4,0]}),B=S.group({pos:[1.3,-.4,0]});S.add(g.sphere(1,24,16),{scale:[.9,1.4,.8],color:[.95,.55,.6],parent:A});S.add(g.sphere(1,24,16),{scale:[.9,1.4,.8],color:[.95,.5,.58],parent:B});
  var ar=S.add(g.cyl(.04,.04,1.2,8),{pos:[0,2.6,0],color:[.2,.5,.9],emis:.7});var out=info(p,""),pl=true,ph=0;
  var b=btn(p,"⏸ أَوْقِفْ","pri",function(){pl=!pl;b.textContent=pl?"⏸ أَوْقِفْ":"▶ شَغِّلْ";});
  loop(S,function(t){if(pl)ph=(t/1000)*.25*2*PI;var s=1+.2*Math.sin(ph),ins=Math.cos(ph)>0;A.scale=[s,s,s];B.scale=[s,s,s];ar.rot=[0,0,0];ar.pos=[0,2.6+(ins?-.2:.2)*Math.abs(Math.sin(ph)),0];ar.color=ins?[.2,.5,.9]:[.9,.4,.2];out.innerHTML=Math.sin(ph)>0?(ins?"<b>شَهِيقٌ</b>: يَدْخُلُ الْهَوَاءُ فَتَنْتَفِخُ الرِّئَتَانِ.":"<b>شَهِيقٌ</b>: الرِّئَتَانِ مُمْتَلِئَتَانِ."):(ins?"<b>زَفِيرٌ</b>: الرِّئَتَانِ تَنْكَمِشَانِ.":"<b>زَفِيرٌ</b>: يَخْرُجُ الْهَوَاءُ.");});
};

/* ---- حيوانات تتنقل ---- */
T3.movers=function(p){
  p.appendChild(L.el("h2","","كَيْفَ يَتَنَقَّلُ؟ أَخْتَارُ حَيَوَانًا"));
  var S=mk(p,{ratio:.7,yaw:.4,pitch:.25,dist:9,bg:[.92,.96,1],minD:5,maxD:12});if(!S)return;
  var g=G(),cur="f",F=S.group({}),Bd=S.group({}),Rb=S.group({});
  S.add(g.sphere(1,20,14),{scale:[1.6,.8,.6],color:[.95,.55,.15],parent:F});var tail=S.group({pos:[-1.5,0,0],parent:F});S.add(g.prism([[0,0],[-1,.7],[-1,-.7]],.08),{color:[.9,.4,.1],parent:tail});S.add(g.sphere(.1,8,6),{pos:[1.1,.15,.35],color:[0,0,0],parent:F});
  S.add(g.prism([[0,0],[.6,-.7],[-.2,-.7]],.06),{pos:[0,-.55,.4],color:[.9,.4,.1],parent:F});
  S.add(g.sphere(1,20,14),{scale:[1,.6,.5],color:[.3,.5,.9],parent:Bd});S.add(g.sphere(.35,12,8),{pos:[1,.2,0],color:[.3,.5,.9],parent:Bd});
  var wl=S.group({pos:[0,.2,.3],parent:Bd}),wr=S.group({pos:[0,.2,-.3],parent:Bd});S.add(g.prism([[0,0],[-.5,1.6],[.7,1.4],[.9,0]],.05),{rot:[PI/2,0,0],color:[.2,.4,.85],parent:wl});S.add(g.prism([[0,0],[-.5,1.6],[.7,1.4],[.9,0]],.05),{rot:[-PI/2,0,0],color:[.2,.4,.85],parent:wr});
  S.add(g.sphere(1,20,14),{scale:[1.1,.8,.7],color:[.85,.85,.8],parent:Rb});S.add(g.sphere(.55,16,10),{pos:[1.1,.55,0],color:[.9,.9,.85],parent:Rb});S.add(g.cyl(.12,.12,.9,8),{pos:[1.2,1.3,.15],color:[.9,.85,.8],parent:Rb});S.add(g.cyl(.12,.12,.9,8),{pos:[1.2,1.3,-.15],color:[.9,.85,.8],parent:Rb});
  var legs=[];[[.8,.4],[.8,-.4],[-.8,.4],[-.8,-.4]].forEach(function(q){legs.push(S.add(g.cyl(.14,.14,.9,8),{pos:[q[0],-.8,q[1]],color:[.85,.85,.8],parent:Rb}));});
  S.add(g.sphere(.3,10,8),{pos:[-1.2,.2,0],color:[1,1,1],parent:Rb});
  var out=info(p,""),lab=[],bs={},r=row(p);
  var D={f:["🐟 سَمَكَةٌ","تَسْبَحُ بِالزَّعَانِفِ وَالذَّيْلِ.",F],b:["🐦 طَائِرٌ","يَطِيرُ بِالْأَجْنِحَةِ.",Bd],r:["🐇 أَرْنَبٌ","يَقْفِزُ بِالْأَرْجُلِ.",Rb]};
  function show(k){cur=k;F.visible=k==="f";Bd.visible=k==="b";Rb.visible=k==="r";out.innerHTML="<b>"+D[k][0]+":</b> "+D[k][1];Object.keys(bs).forEach(function(x){bs[x].className="b "+(x===k?"pri":"");});}
  Object.keys(D).forEach(function(k){bs[k]=btn(r,D[k][0],"",function(){show(k);});});show("f");
  loop(S,function(t){var s=t/1000;tail.rot=[0,Math.sin(s*6)*.6,0];F.pos=[0,Math.sin(s*2)*.15,0];Bd.pos=[0,1+Math.sin(s*3)*.2,0];wl.rot=[Math.sin(s*7)*.6,0,0];wr.rot=[-Math.sin(s*7)*.6,0,0];Rb.pos=[0,Math.abs(Math.sin(s*3))*.9,0];legs.forEach(function(l,i){l.rot=[0,0,(i<2?1:-1)*Math.sin(s*3)*.5];});});
};

/* ---- أشهر السنة ---- */
T3.months=function(p){
  p.appendChild(L.el("h2","","أَشْهُرُ السَّنَةِ: أَلْمِسُ شَهْرًا"));
  var S=mk(p,{ratio:.85,yaw:0,pitch:.8,dist:15,bg:[.94,.96,1],minD:9,maxD:19});if(!S)return;
  var g=G(),N=["جَانْفِي","فِيفْرِي","مَارْس","أَفْرِيل","مَاي","جُوَان","جُوِيلِيَة","أُوت","سِبْتَمْبَر","أُكْتُوبَر","نُوفَمْبَر","دِيسَمْبَر"],D=[31,28,31,30,31,30,31,31,30,31,30,31],nd=[],lab=[];
  S.add(g.cyl(4.6,4.6,.1,48),{pos:[0,-.05,0],color:[.9,.92,.96]});
  N.forEach(function(nm,i){var a=-PI/2+i/12*PI*2,x=Math.cos(a)*3.2,z=Math.sin(a)*3.2,h=D[i]/10;var c=D[i]===31?[.25,.55,.9]:D[i]===30?[.3,.75,.55]:[.95,.55,.25];var n=S.add(g.box(1.1,h,.8),{pos:[x,h/2,z],rot:[0,-a-PI/2,0],color:c,pick:true,tag:{i:i}});nd.push(n);lab.push([(i+1)+"",[x,h+.35,z],12]);});
  var out=info(p,"ارْتِفَاعُ كُلِّ عَمُودٍ يُمَثِّلُ عَدَدَ أَيَّامِ الشَّهْرِ.");
  S.ontap=function(n){if(!n||!n.tag)return;var i=n.tag.i;nd.forEach(function(x){x.emis=0;});n.emis=.5;out.innerHTML="الشَّهْرُ "+(i+1)+": <b>"+N[i]+"</b> — عَدَدُ أَيَّامِهِ <b dir=\"ltr\">"+(i===1?"28 أَوْ 29":D[i])+"</b>.";S.dirty();};
  S.onframe=function(){S.labels(lab);};S.dirty();
};

/* ---- الزاوية القائمة ---- */
T3.angle=function(p){
  p.appendChild(L.el("h2","","أَفْتَحُ الزَّاوِيَةَ حَتَّى تَصِيرَ قَائِمَةً"));
  var S=mk(p,{ratio:.7,yaw:0,pitch:1.05,dist:10,bg:[.96,.97,1],target:[1.5,0,1.2],minD:6,maxD:14});if(!S)return;
  var g=G();S.add(g.box(10,.05,8),{pos:[2,-.03,0],color:[.9,.93,.98]});
  S.add(g.box(4.4,.12,.12),{pos:[2.2,.06,0],color:[.2,.35,.8]});S.add(g.sphere(.14,10,8),{pos:[0,.08,0],color:[.9,.2,.2]});
  var A=S.group({pos:[0,0,0]}),rb=S.add(g.box(4.4,.12,.12),{pos:[2.2,.06,0],color:[.9,.4,.1],parent:A});
  var sq=S.group({pos:[0,0,0]}),tri=S.add(g.prism([[0,0],[3,0],[0,3]],.1),{rot:[-PI/2,0,0],pos:[0,.05,0],color:[.4,.3,.7],alpha:.55,parent:sq});sq.visible=false;
  var mk1=S.add(g.box(.5,.04,.04),{pos:[.25,.12,-.25],color:[.1,.7,.2],emis:.5}),mk2=S.add(g.box(.04,.04,.5),{pos:[.5,.12,-.25+0],color:[.1,.7,.2],emis:.5});
  mk1.visible=mk2.visible=false;
  var sl=L.el("input");sl.type="range";sl.min=10;sl.max=170;sl.value=45;sl.style.width="100%";p.appendChild(sl);
  var r=row(p),bs=btn(r,"📐 أُظْهِرُ الْكُوسَ","",function(){sq.visible=!sq.visible;S.dirty();});var out=info(p,"");
  function upd(){var d=+sl.value,a=d*PI/180;A.rot=[0,a,0];var rt=Math.abs(d-90)<=2;rb.color=rt?[.1,.7,.2]:[.9,.4,.1];mk1.visible=mk2.visible=false;
    if(rt){mk1.visible=true;mk1.pos=[.25,.12,-.5];mk2.visible=true;mk2.pos=[.5,.12,-.25];mk1.pos=[.25,.12,-.5];A.rot=[0,PI/2,0];}
    out.innerHTML=rt?"✅ <b>هَذِهِ زَاوِيَةٌ قَائِمَةٌ</b>: تَنْطَبِقُ عَلَى زَاوِيَةِ الْكُوسِ. نَرْسُمُ الرَّمْزَ ⌐ لِلدَّلَالَةِ عَلَيْهَا.":(d<90?"الزَّاوِيَةُ أَضْيَقُ مِنَ الْقَائِمَةِ. أَفْتَحُهَا أَكْثَرَ.":"الزَّاوِيَةُ أَوْسَعُ مِنَ الْقَائِمَةِ. أُغْلِقُهَا قَلِيلًا.");S.dirty();}
  sl.oninput=upd;upd();
};

/* ---- الدائرة والمدور ---- */
T3.compass=function(p){
  p.appendChild(L.el("h2","","أَرْسُمُ دَائِرَةً بِالْمِدْوَرِ"));
  var S=mk(p,{ratio:.85,yaw:.5,pitch:.8,dist:14,bg:[.97,.97,.99],target:[0,1.2,0],minD:9,maxD:18});if(!S)return;
  var g=G();S.add(g.box(10,.05,10),{pos:[0,-.03,0],color:[1,1,1]});
  var C=S.group({}),Lg=4.2,r=2.5,a=0,drawing=false,dots=[];
  var needle=S.add(g.cyl(.07,.07,Lg,8),{color:[.6,.62,.68],parent:C}),pen=S.add(g.cyl(.09,.09,Lg,8),{color:[.25,.25,.3],parent:C}),hin=S.add(g.sphere(.2,10,8),{color:[.8,.2,.2],parent:C});
  var rad=S.add(g.box(1,.03,.05),{pos:[0,.03,0],color:[.9,.1,.1],parent:C});
  for(var i=0;i<140;i++){var d=S.add(g.sphere(.045,6,4),{color:[.1,.1,.6]});d.visible=false;dots.push(d);}
  S.add(g.sphere(.12,10,8),{pos:[0,.05,0],color:[.9,.1,.1]});
  function setR(){var H=Math.sqrt(Lg*Lg-r*r/4),t=Math.atan2(r/2,H);
    needle.pos=[r/4,H/2,0];needle.rot=[0,0,-t];pen.pos=[3*r/4,H/2,0];pen.rot=[0,0,t];hin.pos=[r/2,H,0];rad.scale=[r,1,1];rad.pos=[r/2,.03,0];
    dots.forEach(function(d){d.visible=false;});a=0;C.rot=[0,0,0];drawing=false;S.dirty();}
  var sl=L.el("input");sl.type="range";sl.min=1;sl.max=3.5;sl.step=.5;sl.value=2.5;sl.style.width="100%";p.appendChild(sl);
  var rw=row(p),go=btn(rw,"▶ أَرْسُمُ","pri",function(){if(a>=2*PI-.01)setR();drawing=true;});
  var out=info(p,"");
  sl.oninput=function(){r=+sl.value;setR();upd();};
  function upd(){out.innerHTML="الْإِبْرَةُ عَلَى <b>الْمَرْكَزِ A</b> وَرَأْسُ الْقَلَمِ عَلَى <b>النُّقْطَةِ B</b>.<br><b>نِصْفُ الْقُطْرِ</b> AB = <b dir=\"ltr\">"+r+" cm</b> (فَتْحَةُ الْمِدْوَرِ).";}
  setR();upd();
  loop(S,function(){if(drawing){a=Math.min(2*PI,a+.045);C.rot=[0,a,0];var k=Math.floor(a/(2*PI)*140);for(var i=0;i<=k&&i<140;i++){var q=i/140*2*PI;dots[i].pos=[r*Math.cos(q),.03,-r*Math.sin(q)];dots[i].visible=true;}if(a>=2*PI){drawing=false;out.innerHTML="✅ <b>رَسَمْتُ الدَّائِرَةَ.</b> كُلُّ نِقَاطِهَا عَلَى الْبُعْدِ نَفْسِهِ <b dir=\"ltr\">"+r+" cm</b> مِنَ الْمَرْكَزِ A.";}}});
  S.onframe=function(){S.labels([["A مَرْكَزُ الدَّائِرَةِ",[0,.4,0],11],["B",[r*Math.cos(a),.3,-r*Math.sin(a)],12]]);};
};

/* ---- تمثيل بياني بالأعمدة ---- */
T3.bars=function(p){
  p.appendChild(L.el("h2","","عَدَدُ التَّلَامِيذِ الَّذِينَ زَارُوا الْمَكْتَبَةَ"));
  var S=mk(p,{ratio:.75,yaw:.25,pitch:.45,dist:13,bg:[.97,.97,1],target:[0,1.6,0],minD:8,maxD:18});if(!S)return;
  var g=G(),M=["جَانْفِي","فِيفْرِي","مَارْس","أَفْرِيل","مَاي","جُوَان"],V=[50,100,150,200,250,200],bars=[],lab=[];
  S.add(g.box(8,.1,2.4),{pos:[0,-.05,0],color:[.9,.92,.96]});
  for(var y=50;y<=250;y+=50)S.add(g.box(7.4,.02,.02),{pos:[0,y/50*.9,-1.1],color:[.75,.78,.85]});
  M.forEach(function(m,i){var h=V[i]/50*.9,x=(i-2.5)*1.25;var b=S.add(g.box(.8,h,.8),{pos:[x,h/2,0],color:[.25,.5,.9],pick:true,tag:{i:i}});bars.push(b);lab.push([m,[x,-.4,.9],11]);});
  [50,100,150,200,250].forEach(function(v){lab.push([""+v,[-4.3,v/50*.9,-1.1],10]);});
  var out=info(p,"أَلْمِسُ عَمُودًا لِأَقْرَأَ قِيمَتَهُ.");
  S.ontap=function(n){if(!n||!n.tag)return;var i=n.tag.i;bars.forEach(function(x,j){x.emis=j===i?.5:0;});out.innerHTML="فِي شَهْرِ <b>"+M[i]+"</b>: <b dir=\"ltr\">"+V[i]+"</b> تِلْمِيذًا زَارُوا الْمَكْتَبَةَ.";S.dirty();};
  S.onframe=function(){S.labels(lab);};S.dirty();
};

/* ---- جداول الضرب ---- */
T3.tbl=function(p){
  p.appendChild(L.el("h2","","أُضِيفُ الْعَدَدَ نَفْسَهُ فِي كُلِّ مَرَّةٍ"));
  var S=mk(p,{ratio:.8,yaw:.3,pitch:.45,dist:12.5,bg:[.97,.98,1],target:[0,3,0],minD:10,maxD:22});if(!S)return;
  var g=G(),n=3,d=4,bars=[],lab=[],sc=.0267;
  S.add(g.box(12,.1,2),{pos:[0,-.05,0],color:[.9,.92,.96]});
  for(var i=0;i<10;i++){var b=S.add(g.box(.9,1,.9),{color:[.3,.6,.9]});bars.push(b);}
  var out=info(p,""),r1=row(p),r2=row(p),nb={};
  var sl=L.el("input");sl.type="range";sl.min=1;sl.max=10;sl.value=4;sl.style.width="100%";p.insertBefore(sl,out);
  for(var k=2;k<=9;k++)(function(k){nb[k]=btn(r1,"× "+k,k===n?"pri":"",function(){n=k;upd();});})(k);
  function upd(){Object.keys(nb).forEach(function(k){nb[k].className="b "+(+k===n?"pri":"");});
    for(var i=0;i<10;i++){var h=Math.max(.05,n*(i+1)*sc*3),b=bars[i];b.scale=[1,h,1];b.pos=[(i-4.5)*1.15,h/2,0];b.color=i<d?[.25,.6,.9]:[.8,.85,.9];b.emis=i===d-1?.4:0;}
    lab=[];for(var i=0;i<10;i++)lab.push([""+(i+1),[(i-4.5)*1.15,-.45,.9],10]);lab.push([""+(n*d),[(d-1-4.5)*1.15,n*d*sc*3+.5,0],13]);
    out.innerHTML="جَدْوَلُ الضَّرْبِ فِي <b>"+n+"</b>: بَعْدَ <b>"+d+"</b> أَيَّامٍ: <b dir=\"ltr\">"+n+" × "+d+" = "+(n*d)+"</b>"+(d>1?"<br>لِأَنَّنِي أُضِيفُ <b>"+n+"</b> فِي كُلِّ مَرَّةٍ: <span dir=\"ltr\">"+(n*(d-1))+" + "+n+" = "+(n*d)+"</span>":"");S.dirty();}
  sl.oninput=function(){d=+sl.value;upd();};
  upd();S.onframe=function(){S.labels(lab);};
};

/* ---- فرز ثلاثي الأبعاد عام: T3.sort3d(p,{title,bins:[[id,name,[r,g,b]]],items:[[bin,word]]}) ---- */
T3.sort3d=function(p,cfg){
  p.appendChild(L.el("h2","",cfg.title));
  var S=mk(p,{ratio:.8,yaw:0,pitch:.55,dist:13,bg:[.95,.97,1],target:[0,.8,1],minD:9,maxD:16});if(!S)return;
  var g=G();S.add(g.box(14,.1,9),{pos:[0,-.05,1.5],color:[.85,.88,.95]});
  var nb=cfg.bins.length,lab=[],bins={};
  cfg.bins.forEach(function(b,i){var x=(i-(nb-1)/2)*(7.2/Math.max(2,nb-1)+.9);bins[b[0]]=S.add(g.cyl(1.2,1,1.8,24),{pos:[x,.9,-.8],color:b[2],pick:true,tag:{bin:b[0]}});lab.push([b[1],[x,2.2,-.8],13]);});
  var its=[],sel=null,ok=0,fly=null,n=cfg.items.length,out=info(p,"أَلْمِسُ كَلِمَةً ثُمَّ الْحَاوِيَةَ الْمُنَاسِبَةَ.");
  var cols=[[.95,.6,.2],[.6,.4,.9],[.2,.7,.6],[.9,.4,.5],[.4,.6,.95],[.8,.75,.2]];
  cfg.items.forEach(function(it,i){var per=4,row_=Math.floor(i/per),col=i%per,m=Math.min(per,n-row_*per),x=(col-(m-1)/2)*2.6,z=3+row_*1.6;
    var nd=S.add(g.sphere(.45,14,10),{pos:[x,.5,z],color:cols[i%cols.length],pick:true,tag:{item:i}});nd.home=[x,.5,z];nd.k=it[0];nd.done=false;nd.w=it[1];its.push(nd);});
  S.ontap=function(nd){if(!nd||!nd.tag)return;if(nd.tag.item!=null){if(nd.done||fly)return;sel=nd;its.forEach(function(x){x.emis=x===nd?.6:0;});out.innerHTML="اخْتَرْتُ: <b>"+nd.w+"</b>. فِي أَيِّ حَاوِيَةٍ أَضَعُهَا؟";}
    else if(nd.tag.bin&&sel&&!fly){if(sel.k===nd.tag.bin){fly={n:sel,to:nd.pos.slice(),t:0};sel.emis=0;ok++;out.innerHTML="✅ أَحْسَنْتَ! ("+ok+" / "+n+")"+(ok===n?" <b>أَتْمَمْتَ الْفَرْزَ.</b>":"");sel=null;}else{out.innerHTML="❌ لَيْسَتْ هَذِهِ الْحَاوِيَةَ، أُحَاوِلُ مَرَّةً أُخْرَى.";}}};
  loop(S,function(){if(fly){fly.t+=.04;var f=Math.min(1,fly.t),a=fly.n.home,b=[fly.to[0],2.2,fly.to[2]];fly.n.pos=[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f+Math.sin(f*PI)*2,a[2]+(b[2]-a[2])*f];if(f>=1){fly.n.visible=false;fly.n.done=true;fly=null;}}});
  S.onframe=function(){var l=lab.slice();its.forEach(function(x){if(!x.done&&x.visible)l.push([x.w,[x.pos[0],x.pos[1]+.8,x.pos[2]],14]);});S.labels(l);};
};
})();
