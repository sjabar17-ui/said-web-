/* مكتبة مشتركة للدروس التفاعلية — قسم الأستاذ سعيد (بلا إنترنت ولا مكتبات خارجية) */
(function(){
"use strict";
var L=window.L={};
function el(tag,cls,html){var e=document.createElement(tag);if(cls)e.className=cls;if(html!=null)e.innerHTML=html;return e;}
L.el=el;
L.$=function(id){return document.getElementById(id);};
/* الرأس + العنوان: opt={title,sub,book} */
L.init=function(o){
  document.title=o.title;
  var top=el("div","top",'<div><b>قِسْمُ السَّنَةِ الثَّالِثَةِ (ب)</b><small>'+(o.book||'')+'</small></div><div><b>الْأُسْتَاذُ سَعِيدٌ</b></div>');
  document.body.appendChild(top);
  var w=el("div","wrap");document.body.appendChild(w);
  w.appendChild(el("h1","",o.title));
  if(o.sub)w.appendChild(el("p","sub",o.sub));
  L.root=w;return w;
};
L.foot=function(t){L.root.appendChild(el("p","foot",(t||"")+"<br>إِعْدَادُ الْأُسْتَاذِ سَعِيدٍ — قِسْمُ السَّنَةِ الثَّالِثَةِ (ب)"));};
L.learn=function(title,html){var d=el("div","learn","<h2>"+title+"</h2><div>"+html+"</div>");L.root.appendChild(d);return d;};
/* تبويبات: tabs=[{id,label,build(panelEl)}] */
L.tabs=function(tabs){
  var bar=el("div","tabs"),holder=el("div");L.root.appendChild(bar);L.root.appendChild(holder);
  var btns=[];
  function show(i){holder.innerHTML="";btns.forEach(function(b,j){b.className="tab"+(i===j?" on":"");});var p=el("div","panel");holder.appendChild(p);tabs[i].build(p);}
  tabs.forEach(function(t,i){var b=el("button","tab",t.label);b.onclick=function(){show(i);};bar.appendChild(b);btns.push(b);});
  var m=/tab=(\d+)/.exec(location.hash||'');show(m&&tabs[+m[1]]?+m[1]:0);return show;
};
/* اختبار: qs=[{q,o:[..],c:index,why?}] */
L.quiz=function(p,qs,title){
  var h=el("h2","",(title||"⭐ أَخْتَبِرُ نَفْسِي")+' <span class="score" id="qsc">0 / '+qs.length+'</span>');p.appendChild(h);
  var body=el("div");p.appendChild(body);var qi=0,sc=0,ans=false;
  function show(){
    if(qi>=qs.length){var m=sc===qs.length?"🏆 مُمْتَازٌ! أَنْتَ بَطَلٌ!":sc>=qs.length-1?"🌟 أَحْسَنْتَ!":"💪 حَاوِلْ مَرَّةً أُخْرَى بَعْدَ أَنْ تَلْعَبَ بِالدَّرْسِ.";
      body.innerHTML='<div class="q" style="text-align:center">'+m+'<br>نَتِيجَتُكَ: '+sc+' مِنْ '+qs.length+'</div>';
      var r=el("div","row");var b=el("button","b pri","🔄 أُعِيدُ الِاخْتِبَارَ");b.onclick=function(){qi=0;sc=0;h.querySelector(".score").textContent="0 / "+qs.length;show();};r.appendChild(b);body.appendChild(r);return;}
    ans=false;var it=qs[qi];body.innerHTML="";
    body.appendChild(el("div","q",(qi+1)+") "+it.q));
    it.o.forEach(function(t,i){var b=el("button","opt",t);b.onclick=function(){
      if(ans)return;ans=true;var all=body.querySelectorAll(".opt"),fb=body.querySelector(".fb");
      if(i===it.c){sc++;b.className="opt good";fb.textContent="🎉 إِجَابَةٌ صَحِيحَةٌ! "+(it.why||"");h.querySelector(".score").textContent=sc+" / "+qs.length;}
      else{b.className="opt bad";all[it.c].className="opt good";fb.textContent="😊 لَا بَأْسَ، الصَّحِيحُ هُوَ الْأَخْضَرُ. "+(it.why||"");}
      var n=el("button","b pri",qi<qs.length-1?"السُّؤَالُ التَّالِي ⬅":"عَرْضُ النَّتِيجَةِ 🏆");n.onclick=function(){qi++;show();};var r=el("div","row");r.appendChild(n);body.appendChild(r);};body.appendChild(b);});
    body.appendChild(el("div","fb",""));
  }
  show();
};
/* تصنيف بالسحب أو بالضغط: cfg={bins:[{id,label,color}],items:[{id,html,bin,why?}],onDone} */
L.sorter=function(p,cfg){
  var pool=el("div","pool"),bins=el("div","bins"),fb=el("div","fb"),sel=null,ok=0,total=cfg.items.length,binEls={};
  p.appendChild(pool);p.appendChild(bins);p.appendChild(fb);
  cfg.bins.forEach(function(b){var d=el("div","bin",'<h3 style="background:'+b.color+'">'+b.label+'</h3><div class="in"></div>');bins.appendChild(d);binEls[b.id]=d;d.onclick=function(){if(sel)place(sel,b.id);};});
  var itemEls=[];
  function mk(it){var d=el("div","it",it.html);d.dataset.id=it.id;it.el=d;itemEls.push(d);return d;}
  cfg.items.slice().sort(function(){return Math.random()-.5;}).forEach(function(it){pool.appendChild(mk(it));attach(it);});
  function find(id){return cfg.items.filter(function(x){return x.id===id;})[0];}
  function place(it,binId){
    if(it.done)return;
    if(it.bin===binId){it.done=true;it.el.className="it ok";binEls[binId].querySelector(".in").appendChild(it.el);ok++;sel=null;fb.textContent="🎉 أَحْسَنْتَ! "+(it.why||"");
      if(ok===total){fb.textContent="🏆 أَنْجَزْتَ التَّصْنِيفَ كُلَّهُ!";if(cfg.onDone)cfg.onDone();}}
    else{it.el.classList.remove("sel");it.el.classList.add("no");fb.textContent="🤔 لَيْسَ هَذَا مَكَانَهُ، حَاوِلْ مَرَّةً أُخْرَى.";var e=it.el;setTimeout(function(){e.classList.remove("no");},450);sel=null;}
    itemEls.forEach(function(x){if(!x.classList.contains("ok"))x.classList.remove("sel");});
  }
  function attach(it){
    var d=it.el,sx,sy,drag=false,g=null,down=false;
    d.addEventListener("pointerdown",function(e){if(it.done)return;down=true;drag=false;sx=e.clientX;sy=e.clientY;try{d.setPointerCapture(e.pointerId);}catch(_){}});
    d.addEventListener("pointermove",function(e){if(!down)return;
      if(!drag&&Math.hypot(e.clientX-sx,e.clientY-sy)>8){drag=true;g=d.cloneNode(true);g.className="it ghost";document.body.appendChild(g);}
      if(drag){g.style.left=e.clientX+"px";g.style.top=e.clientY+"px";var t=document.elementFromPoint(e.clientX,e.clientY),b=t&&t.closest&&t.closest(".bin");Object.keys(binEls).forEach(function(k){binEls[k].classList.toggle("hot",binEls[k]===b);});}});
    function end(e){if(!down)return;down=false;
      if(drag){if(g){g.remove();g=null;}var t=document.elementFromPoint(e.clientX,e.clientY),b=t&&t.closest&&t.closest(".bin");Object.keys(binEls).forEach(function(k){binEls[k].classList.remove("hot");});
        if(b){var id=Object.keys(binEls).filter(function(k){return binEls[k]===b;})[0];place(it,id);}}
      else{itemEls.forEach(function(x){if(x!==d&&!x.classList.contains("ok"))x.classList.remove("sel");});if(sel===it){sel=null;d.classList.remove("sel");}else{sel=it;d.classList.add("sel");fb.textContent="اخْتَرِ الْخَانَةَ الْمُنَاسِبَةَ بِالضَّغْطِ عَلَيْهَا، أَوِ اسْحَبِ الْبِطَاقَةَ إِلَيْهَا.";}}}
    d.addEventListener("pointerup",end);d.addEventListener("pointercancel",function(){down=false;if(g){g.remove();g=null;}});
  }
};
/* أدوات رسم ثلاثي الأبعاد بسيط (Canvas 2D، ترتيب الرسّام) */
L.fit=function(cv,ratio){var w=cv.clientWidth,d=Math.min(window.devicePixelRatio||1,2),h=Math.round(w*(ratio||1));if(cv.width!==Math.round(w*d)||cv.height!==Math.round(h*d)){cv.width=Math.round(w*d);cv.height=Math.round(h*d);cv.style.height=h+"px";}return {w:cv.width,h:cv.height,d:d};};
L.rot=function(v,yaw,pit){var c=Math.cos(yaw),s=Math.sin(yaw),x=v[0]*c+v[2]*s,z=-v[0]*s+v[2]*c,y=v[1];c=Math.cos(pit);s=Math.sin(pit);var y2=y*c-z*s,z2=y*s+z*c;return [x,y2,z2];};
L.drag=function(cv,st,onchg){var down=false,lx=0,ly=0;
  cv.addEventListener("pointerdown",function(e){down=true;lx=e.clientX;ly=e.clientY;st.moved=0;try{cv.setPointerCapture(e.pointerId);}catch(_){}});
  cv.addEventListener("pointermove",function(e){if(!down)return;var dx=e.clientX-lx,dy=e.clientY-ly;lx=e.clientX;ly=e.clientY;st.moved+=Math.abs(dx)+Math.abs(dy);st.yaw+=dx*0.012;st.pit=Math.max(-1.4,Math.min(1.4,st.pit+dy*0.01));st.auto=false;onchg&&onchg();});
  function up(e){if(down&&st.moved<6&&st.tap)st.tap(e);down=false;}cv.addEventListener("pointerup",up);cv.addEventListener("pointercancel",function(){down=false;});};
})();
