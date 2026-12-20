/* صور حقيقية + نقاط قابلة للمس — قسم الأستاذ سعيد (بلا إنترنت) */
(function(){
"use strict";
var P=window.PH={};
var css=document.createElement("style");
css.textContent=".ph{position:relative;overflow:hidden;border-radius:16px;background:#f1f5f9;touch-action:manipulation;width:100%}"+
".ph .pi{position:absolute;left:0;top:0;width:100%;height:100%;transform-origin:0 0;}.ph .pi.tr{transition:transform .45s}"+
".ph img{display:block;width:100%;height:100%;object-fit:cover;pointer-events:none;user-select:none}"+
".ph .sp{position:absolute;border-radius:50%;border:3px solid #fff;background:rgba(255,255,255,.18);transform:translate(-50%,-50%);padding:0;cursor:pointer;box-shadow:0 0 0 2px rgba(0,0,0,.35);transition:opacity .2s,background .2s}"+
".ph .sp.dim{opacity:.25}.ph .sp.on{background:rgba(255,255,255,.45);animation:phpulse 1s infinite}"+
"@keyframes phpulse{50%{transform:translate(-50%,-50%) scale(1.25)}}"+
".ph .tag{position:absolute;transform:translate(-50%,0);background:#fff;border:2px solid #334155;border-radius:10px;padding:2px 8px;font-weight:700;font-size:14px;white-space:nowrap;pointer-events:none;z-index:3}";
document.head.appendChild(css);
function el(t,c,h){var e=document.createElement(t);if(c)e.className=c;if(h!=null)e.innerHTML=h;return e;}
/* cfg={src,ratio(h/w),spots:[{x,y,k,n,t,r}],kinds:{k:{n,t,css}},zoom:{x,y,s},hint,size}
   spot: x,y بالنسبة المئوية (0..1)، k نوع، n اسم، t شرح، r نصف القطر النسبي */
P.photo=function(parent,cfg){
  var kinds=cfg.kinds||{},sel=null,cur=null,zoomed=!!cfg.zoom;
  var box=el("div","ph");box.style.aspectRatio=(1/cfg.ratio).toFixed(4);parent.appendChild(box);
  var inner=el("div","pi");box.appendChild(inner);
  var im=new Image();im.src=cfg.src;im.alt=cfg.alt||"";inner.appendChild(im);
  var spots=[];
  var tag=el("div","tag");tag.style.display="none";inner.appendChild(tag);
  (cfg.spots||[]).forEach(function(s){
    var b=el("button","sp");b.setAttribute("aria-label",s.n||"");
    var k=kinds[s.k]||{css:"#fff"};b.style.borderColor=s.c||k.css||"#f59e0b";
    b.onclick=function(e){e.stopPropagation();cur=s;sel=s.k||null;refresh();};
    inner.appendChild(b);spots.push({s:s,b:b});
  });
  var info=el("div","learn");parent.appendChild(info);
  function size(){var s=zoomed&&cfg.zoom?cfg.zoom.s:1;spots.forEach(function(o){var r=(o.s.r||.035)*(zoomed?1.1/s:1);o.b.style.width=o.b.style.height=(r*200)+"%";o.b.style.width=(r*2*100)+"%";o.b.style.height="";o.b.style.aspectRatio="1";o.b.style.left=(o.s.x*100)+"%";o.b.style.top=(o.s.y*100)+"%";});}
  function place(){
    var cw=box.clientWidth,ch=box.clientHeight;
    if(zoomed&&cfg.zoom){var s=cfg.zoom.s;inner.style.transform="translate("+(cw/2-s*cfg.zoom.x*cw)+"px,"+(ch/2-s*cfg.zoom.y*ch)+"px) scale("+s+")";}
    else inner.style.transform="none";
    size();
  }
  function refresh(){
    spots.forEach(function(o){o.b.className="sp"+(sel&&o.s.k!==sel?" dim":"")+(cur===o.s||(sel&&o.s.k===sel&&!cur)?" on":"");});
    if(cur){tag.style.display="block";tag.textContent=cur.n||"";tag.style.left=(cur.x*100)+"%";tag.style.top=(Math.min(cur.y+.06,.94)*100)+"%";tag.style.transform="translate(-50%,0) scale("+(zoomed&&cfg.zoom?1/cfg.zoom.s*1.4:1)+")";tag.style.transformOrigin="50% 0";}
    else tag.style.display="none";
    var k=kinds[sel||(cur&&cur.k)];
    var h="";
    if(cur){h='<b style="color:'+(cur.c||(kinds[cur.k]||{}).css||"#0f172a")+'">'+(cur.n||"")+':</b> '+(cur.t||(kinds[cur.k]||{}).t||"");}
    else if(sel&&kinds[sel]){h='<b style="color:'+kinds[sel].css+'">'+kinds[sel].n+':</b> '+kinds[sel].t;}
    else h='<span style="color:#64748b">'+(cfg.hint||"أَلْمِسُ دَائِرَةً عَلَى الصُّورَةِ لِأَعْرِفَ اسْمَهَا.")+'</span>';
    info.innerHTML=h;
  }
  /* أزرار: الأنواع + التكبير */
  var row=el("div","row");parent.insertBefore(row,info);
  Object.keys(kinds).forEach(function(k){var b=el("button","b",'<span style="color:'+kinds[k].css+'">■</span> '+kinds[k].n);b.onclick=function(){sel=sel===k?null:k;cur=null;refresh();};row.appendChild(b);});
  if(cfg.zoom){var z=el("button","b","🔍 أُصَغِّرُ");z.onclick=function(){zoomed=!zoomed;z.innerHTML=zoomed?"🔍 أُصَغِّرُ":"🔍 أُكَبِّرُ";place();refresh();};row.appendChild(z);}
  box.onclick=function(){cur=null;sel=null;refresh();};
  im.onload=function(){place();};
  window.addEventListener("resize",place);if(window.ResizeObserver){new ResizeObserver(function(){place();}).observe(box);}
  setTimeout(function(){place();setTimeout(function(){inner.classList.add("tr");},60);},0);refresh();
  return {box:box,reset:function(){cur=null;sel=null;refresh();}};
};

/* معرض: items=[{id,name,emoji,src,desc,spots,kinds,zoom,ratio}] */
P.gallery=function(parent,items,start){
  var cur=start||items[0].id,r=el("div","row"),holder=el("div"),bs={};parent.appendChild(r);parent.appendChild(holder);
  function show(){holder.innerHTML="";var a=items.filter(function(x){return x.id===cur;})[0];
    var d=el("div","","<b>"+(a.emoji||"")+" "+a.name+"</b>"+(a.sub?" — "+a.sub:""));d.style.cssText="text-align:center;margin:4px 0";holder.appendChild(d);
    P.photo(holder,{src:a.src,ratio:a.ratio||.75,spots:a.spots||[],kinds:a.kinds||{},zoom:a.zoom,alt:a.name,hint:a.hint});
    if(a.desc)holder.appendChild(el("div","learn",a.desc));}
  items.forEach(function(a){var b=el("button","b"+(a.id===cur?" pri":""),(a.emoji||"")+" "+a.name);b.onclick=function(){cur=a.id;Object.keys(bs).forEach(function(x){bs[x].className="b"+(x===cur?" pri":"");});show();};bs[a.id]=b;r.appendChild(b);});
  show();
};
/* تخمين: items=[{src,ans,why}], opts=[{id,label}] */
P.guess=function(parent,items,opts){
  var i=0,ok=0,box=el("div");parent.appendChild(box);
  function show(){box.innerHTML="";
    if(i>=items.length){box.appendChild(el("div","learn","<h2>أَحْسَنْتَ! 🎉</h2>أَجَبْتَ إِجَابَةً صَحِيحَةً عَنْ "+ok+" مِنْ "+items.length+"."));var again=el("button","b pri","🔁 أُعِيدُ");again.onclick=function(){i=0;ok=0;show();};box.appendChild(again);return;}
    var it=items[i];var f=el("div","ph");f.style.aspectRatio="4/3";f.innerHTML='<img src="'+it.src+'" alt="">';box.appendChild(f);
    var q=el("div","","مَنْ صَاحِبُ هَذَا؟");q.style.cssText="font-weight:700;text-align:center;margin:8px 0";box.appendChild(q);
    var row=el("div","row"),fb=el("div","learn");fb.style.display="none";
    opts.forEach(function(o){var b=el("button","b",o.label);b.onclick=function(){if(row.done)return;row.done=true;var good=o.id===it.ans;if(good)ok++;b.style.background=good?"#16a34a":"#dc2626";b.style.color="#fff";fb.style.display="block";fb.innerHTML=(good?"<b>صَحِيحٌ!</b> ":"<b>لَيْسَ هَذَا.</b> ")+it.why;var nx=el("button","b pri","التَّالِي ◀");nx.style.marginTop="8px";nx.onclick=function(){i++;show();};fb.appendChild(el("br"));fb.appendChild(nx);};row.appendChild(b);});
    box.appendChild(row);box.appendChild(fb);}
  show();
};
})();
