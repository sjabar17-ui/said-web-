/* رحلة قطرة الماء: مشهد متحرك من المصدر إلى حنفية المنزل (الكتاب ص 60-61) */
(function(){
"use strict";
var W0=533,H0=400,WW=2300,GY=320;
var P=[[200,300],[420,312],[600,312],[780,312],[940,312],[1180,312],[1180,135],[1260,135],[1260,312],[1500,312],[1700,312],[2040,312],[2080,312],[2080,256],[2135,256],[2150,318]];
var MK=[
 ["مَصْدَرُ الْمَاءِ",0,"أَنَا قَطْرَةٌ فِي مَاءِ السَّدِّ. هَذَا هُوَ مَصْدَرُ الْمَاءِ، وَمَائِي عَكِرٌ فَلَا يَصْلُحُ لِلشُّرْبِ بَعْدُ."],
 ["مَحَطَّةُ التَّطْهِيرِ",2,"فِي مَحَطَّةِ التَّطْهِيرِ يَصِيرُ مَائِي صَافِيًا وَصَالِحًا لِلشُّرْبِ. انْظُرْ كَيْفَ تَغَيَّرَ لَوْنِي!"],
 ["الْمَضَخَّةُ",4,"الْمَضَخَّةُ تَدْفَعُنِي بِقُوَّةٍ نَحْوَ الْأَعْلَى، إِلَى الْخَزَّانِ."],
 ["خَزَّانُ الْمَاءِ",6,"أَنَا الْآنَ فِي الْخَزَّانِ. هُنَا يُخَزَّنُ الْمَاءُ لِيُوَزَّعَ عَلَى الْبُيُوتِ."],
 ["الصِّمَامُ وَالْعَدَّادُ",9,"الصِّمَامُ يُنَظِّمُ تَوْزِيعَ الْمَاءِ، وَالْعَدَّادُ يَقِيسُ كَمِّيَّةَ الْمَاءِ الْمُسْتَهْلَكِ."],
 ["حَنَفِيَّةُ الْمَنْزِلِ",13,"وَصَلْتُ! خَرَجْتُ مِنْ حَنَفِيَّةِ الْمَنْزِلِ. فَلْنُحَافِظْ عَلَى الْمَاءِ وَلَا نُهْدِرْهُ."]
];
var SIGN=[[260,210],[610,205],[940,235],[1220,60],[1600,250],[2090,118]];
var CUM=[0],TOT=0;
for(var i=1;i<P.length;i++){TOT+=Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]);CUM.push(TOT);}
function pos(u){var j=1;while(j<P.length-1&&CUM[j]<u)j++;var a=P[j-1],b=P[j],d=CUM[j]-CUM[j-1]||1,f=Math.max(0,Math.min(1,(u-CUM[j-1])/d));return[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f];}
function stationAt(u){var k=0;for(var i=0;i<MK.length;i++)if(CUM[MK[i][1]]<=u+0.5)k=i;return k;}
function mix(a,b,t){return[Math.round(a[0]+(b[0]-a[0])*t),Math.round(a[1]+(b[1]-a[1])*t),Math.round(a[2]+(b[2]-a[2])*t)];}
function rgb(c){return"rgb("+c[0]+","+c[1]+","+c[2]+")";}
var MUD=[150,118,70],CLEAR=[52,160,255];
function waterAt(x,y){var t=Math.max(0,Math.min(1,(x-600)/170));if(x>1000)t=1;return rgb(mix(MUD,CLEAR,t));}

window.JOURNEY=function(p,L){
  p.appendChild(L.el("h2","","أَنَا قَطْرَةُ مَاءٍ: أَتَّبِعُ رِحْلَتِي"));
  var cv=document.createElement("canvas");cv.style.cssText="display:block;width:100%;aspect-ratio:4/3;border-radius:16px;background:#bfe6ff";
  p.appendChild(cv);var ctx=cv.getContext("2d");
  var info=L.el("div","msg","");p.appendChild(info);
  var row=L.el("div","","");row.style.cssText="display:flex;gap:8px;align-items:center;margin:6px 0";
  var btn=L.el("button","b","⏸ أَوْقِفْ");var sl=document.createElement("input");sl.type="range";sl.min=0;sl.max=1000;sl.value=0;sl.style.cssText="flex:1;direction:rtl;height:34px;accent-color:#2563eb";sl.setAttribute("aria-label","رِحْلَةُ الْقَطْرَةِ");
  row.appendChild(btn);row.appendChild(sl);p.appendChild(row);
  var chips=L.el("div","","");chips.style.cssText="display:flex;flex-wrap:wrap;gap:6px;justify-content:center";p.appendChild(chips);
  var t=0,playing=true,drag=false,cam=0,last=performance.now(),cur=-1,chipEls=[];
  function setInfo(k){if(k===cur)return;cur=k;info.innerHTML="<b>"+(k+1)+". "+MK[k][0]+":</b> "+MK[k][2];chipEls.forEach(function(c,i){c.style.background=i===k?"#2563eb":"#dbeafe";c.style.color=i===k?"#fff":"#1e3a8a";});}
  MK.forEach(function(m,i){var c=L.el("button","b",(i+1)+". "+m[0]);c.style.fontSize="13px";c.style.padding="4px 9px";c.onclick=function(){t=CUM[m[1]]/TOT;playing=false;btn.textContent="▶ تَابِعْ";};chips.appendChild(c);chipEls.push(c);});
  btn.onclick=function(){if(t>=1)t=0;playing=!playing;btn.textContent=playing?"⏸ أَوْقِفْ":"▶ تَابِعْ";};
  sl.addEventListener("input",function(){drag=true;t=sl.value/1000;playing=false;btn.textContent="▶ تَابِعْ";});
  function endDrag(){drag=false;}sl.addEventListener("change",endDrag);sl.addEventListener("pointerup",endDrag);sl.addEventListener("touchend",endDrag);

  var X=ctx;
  function txt(s,x,y,size,col,align){X.save();X.translate(x,y);X.scale(-1,1);X.font="bold "+size+"px CairoS,Cairo,Tahoma,sans-serif";X.textAlign=align||"center";X.fillStyle=col;X.fillText(s,0,0);X.restore();}
  function rr(x,y,w,h,r,fill,stroke){X.beginPath();X.moveTo(x+r,y);X.arcTo(x+w,y,x+w,y+h,r);X.arcTo(x+w,y+h,x,y+h,r);X.arcTo(x,y+h,x,y,r);X.arcTo(x,y,x+w,y,r);X.closePath();if(fill){X.fillStyle=fill;X.fill();}if(stroke){X.strokeStyle=stroke;X.lineWidth=3;X.stroke();}}
  function poly(pts,fill){X.beginPath();pts.forEach(function(q,i){if(i)X.lineTo(q[0],q[1]);else X.moveTo(q[0],q[1]);});X.closePath();X.fillStyle=fill;X.fill();}

  function scene(time,u,tt,dp){
    /* سماء وتلال متباعدة (بلا انعكاس) */
    X.setTransform(1,0,0,1,0,0);var s=cv.width/W0;X.scale(s,s);
    var g=X.createLinearGradient(0,0,0,GY);g.addColorStop(0,"#8fd0ff");g.addColorStop(1,"#e6f6ff");X.fillStyle=g;X.fillRect(0,0,W0,H0);
    X.fillStyle="#fde68a";X.beginPath();X.arc(150,70,32,0,7);X.fill();
    /* مشهد مقلوب أفقيًا لتجري الرحلة من اليمين إلى اليسار */
    X.setTransform(1,0,0,1,0,0);X.scale(s,s);X.translate(W0,0);X.scale(-1,1);X.translate(-cam,0);
    /* تلال بعيدة */
    for(var h=0;h<9;h++){var hx=h*300-60+cam*0.55;poly([[hx,GY],[hx+130,GY-95-(h%3)*22],[hx+300,GY]],h%2?"#b7e0a6":"#a5d6a0");}
    /* أرض */
    X.fillStyle="#6cc067";X.fillRect(0,GY,WW,24);X.fillStyle="#8d6e63";X.fillRect(0,GY+24,WW,H0-GY-24);
    X.fillStyle="#7a5c50";for(var d=0;d<WW;d+=70)X.fillRect(d,GY+38+(d/70%3)*10,26,5);
    /* جبل وبحيرة السد */
    poly([[0,GY],[130,95],[270,GY]],"#9e8f82");poly([[130,95],[100,140],[130,128],[158,145]],"#fff");
    poly([[170,GY],[300,150],[420,GY]],"#8d7f73");
    X.fillStyle="#9b7b4b";rr(50,242,290,98,10,"#9b7b4b");
    X.strokeStyle="rgba(255,255,255,.35)";X.lineWidth=2;for(var r=0;r<3;r++){X.beginPath();for(var q=0;q<=40;q++){var rx=70+q*6.5,ry=252+r*14+Math.sin(time*2+q*.5+r)*2;if(q)X.lineTo(rx,ry);else X.moveTo(rx,ry);}X.stroke();}
    rr(332,198,56,142,4,"#aab4bf");X.strokeStyle="#8794a1";X.lineWidth=2;for(var v=0;v<5;v++){X.beginPath();X.moveTo(340+v*10,205);X.lineTo(340+v*10,335);X.stroke();}
    /* محطة التطهير */
    rr(520,228,185,92,6,"#4fb3a5");poly([[505,230],[612,182],[720,230]],"#2f8f83");rr(660,170,26,60,3,"#2f8f83");
    rr(545,255,52,40,4,"#e0f7fa");rr(628,255,52,40,4,"#e0f7fa");
    var pa=Math.max(0,Math.min(1,(u-CUM[1])/(CUM[3]-CUM[1])));
    if(pa>0&&pa<1){X.fillStyle="rgba(255,255,255,.85)";for(var b=0;b<7;b++){var by=290-((time*40+b*29)%60),bx=552+b*18+Math.sin(time*3+b)*3;X.beginPath();X.arc(bx,by,3+(b%3),0,7);X.fill();}}
    /* المضخة */
    rr(905,262,86,58,6,"#8e44ad");var bob=Math.sin(time*9)*(Math.abs(u-CUM[4])<260?7:2);rr(940,232+bob,16,32,3,"#d1d5db");rr(930,222+bob,36,14,3,"#6b7280");
    X.fillStyle="#fff";X.beginPath();X.arc(948,291,10,0,7);X.fill();X.strokeStyle="#6d28d9";X.lineWidth=3;X.beginPath();X.arc(948,291,10,time*6,time*6+4);X.stroke();
    /* الخزان وبرجه */
    X.strokeStyle="#6b7280";X.lineWidth=7;X.beginPath();X.moveTo(1158,170);X.lineTo(1140,GY);X.moveTo(1282,170);X.lineTo(1300,GY);X.moveTo(1150,250);X.lineTo(1290,250);X.stroke();
    rr(1135,74,170,100,22,"#cfd8dc");
    var lvl=Math.max(0,Math.min(1,(u-CUM[5])/(CUM[7]-CUM[5])*.6+ (u>CUM[8]?.4:0)));
    X.save();X.beginPath();X.rect(1139,78,162,92);X.clip();X.fillStyle="rgb(52,160,255)";X.fillRect(1135,170-92*(0.25+0.65*lvl),170,100);X.restore();
    rr(1135,74,170,100,22,null,"#78909c");
    /* الصمام والعداد */
    X.strokeStyle="#94a3b8";X.lineWidth=7;X.beginPath();X.moveTo(1500,312);X.lineTo(1500,282);X.stroke();
    X.save();X.translate(1500,276);X.rotate(time*1.4*(Math.abs(u-CUM[9])<200?1:.25));X.strokeStyle="#dc2626";X.lineWidth=5;X.beginPath();X.moveTo(-18,0);X.lineTo(18,0);X.moveTo(0,-18);X.lineTo(0,18);X.stroke();X.beginPath();X.arc(0,0,18,0,7);X.stroke();X.restore();
    rr(1668,268,64,52,8,"#facc15","#a16207");rr(1678,276,44,18,3,"#1f2937");
    var odo=Math.round(tt*480);txt(("0000"+odo).slice(-4),1700,291,15,"#a7f3d0");txt("m³",1700,312,11,"#713f12");
    /* البيت */
    rr(1985,228,215,92,4,"#fde9c9","#c9a36b");poly([[1965,232],[2092,160],[2220,232]],"#c2410c");rr(2012,262,34,58,3,"#8d5a2b");rr(2150,246,36,34,3,"#bae6fd","#64748b");
    rr(2096,288,110,32,4,"#e5e7eb","#9ca3af");
    /* كأس الماء يمتلئ عند النهاية */
    var fl=Math.max(0,Math.min(1,(u-CUM[14])/(TOT-CUM[14])));
    rr(2142,296,28,24,4,"rgba(255,255,255,.55)","#64748b");X.fillStyle="rgb(52,160,255)";X.fillRect(2145,320-22*fl,22,22*fl);
    /* الأنابيب */
    X.lineCap="round";X.lineJoin="round";
    for(var i=1;i<P.length;i++){var a=P[i-1],b2=P[i];X.strokeStyle="#7b8794";X.lineWidth=15;X.beginPath();X.moveTo(a[0],a[1]);X.lineTo(b2[0],b2[1]);X.stroke();}
    for(i=1;i<P.length;i++){a=P[i-1];b2=P[i];X.strokeStyle=waterAt((a[0]+b2[0])/2,0);X.lineWidth=9;X.beginPath();X.moveTo(a[0],a[1]);X.lineTo(b2[0],b2[1]);X.stroke();}
    X.setLineDash([8,26]);X.lineDashOffset=-time*70;X.strokeStyle="rgba(255,255,255,.6)";X.lineWidth=3;X.beginPath();P.forEach(function(q,i){if(i)X.lineTo(q[0],q[1]);else X.moveTo(q[0],q[1]);});X.stroke();X.setLineDash([]);
    /* حنفية */
    X.strokeStyle="#9ca3af";X.lineWidth=7;X.beginPath();X.moveTo(2132,256);X.lineTo(2146,256);X.lineTo(2146,268);X.stroke();
    /* لافتات المحطات */
    MK.forEach(function(m,i){var sp=SIGN[i],act=i===cur;var w=Math.max(120,m[0].length*12.5);rr(sp[0]-w/2,sp[1]-22,w,40,12,act?"#fde047":"rgba(255,255,255,.94)",act?"#a16207":"#64748b");txt(m[0],sp[0],sp[1]+7,23,"#0f172a");});
    /* القطرة */
    var dx=dp[0],dy=dp[1]-14,col=waterAt(dx,dy),pulse=1+Math.sin(time*6)*.04;
    X.save();X.translate(dx,dy);X.scale(pulse,pulse);X.beginPath();X.moveTo(0,-24);X.bezierCurveTo(16,-4,17,13,0,17);X.bezierCurveTo(-17,13,-16,-4,0,-24);X.closePath();X.fillStyle=col;X.fill();X.lineWidth=3;X.strokeStyle="#fff";X.stroke();
    X.fillStyle="rgba(255,255,255,.55)";X.beginPath();X.ellipse(-6,-2,3.5,7,.4,0,7);X.fill();
    X.fillStyle="#0f172a";X.beginPath();X.arc(-5,5,2.3,0,7);X.arc(5,5,2.3,0,7);X.fill();X.strokeStyle="#0f172a";X.lineWidth=2;X.beginPath();X.arc(0,8,4,.15,Math.PI-.15);X.stroke();X.restore();
    /* قطرات تسقط من الحنفية في النهاية */
    if(u>CUM[14]-4){var fy=268+((time*140)%48);X.fillStyle="rgb(52,160,255)";X.beginPath();X.arc(2146,Math.min(fy,316),4,0,7);X.fill();}
  }
  function frame(now){
    if(!document.body.contains(cv))return;
    var dt=Math.min(.05,(now-last)/1000);last=now;
    if(cv.offsetParent){
      var dpr=Math.min(window.devicePixelRatio||1,2),w=Math.round(cv.clientWidth*dpr);if(w&&cv.width!==w){cv.width=w;cv.height=Math.round(w*3/4);}
      if(playing&&!drag){t=Math.min(1,t+dt/32);if(t>=1){playing=false;btn.textContent="↺ أُعِيدُ الرِّحْلَةَ";}}
      var u=t*TOT,dp=pos(u),k=stationAt(u);setInfo(k);sl.value=Math.round(t*1000);
      var target=Math.max(0,Math.min(WW-W0,dp[0]-W0/2));cam+=(target-cam)*Math.min(1,dt*5);
      if(cv.width)scene(now/1000,u,t,dp);
    }
    requestAnimationFrame(frame);
  }
  window.JOURNEY.api={set:function(v){t=v;playing=false;cam=Math.max(0,Math.min(WW-W0,pos(t*TOT)[0]-W0/2));}};
  requestAnimationFrame(frame);
};
})();
