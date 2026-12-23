/* قاعدة Firebase مزيفة في الذاكرة، للاختبارات فقط. لا اتصال بأي خادم ولا بيانات حقيقية.
   window.__WHO : 't' أستاذ · 's7' تلميذ وهمي · 'p7' ولي وهمي · 'out' بلا دخول
   window.__SEED: بيانات وهمية تُملأ بها القاعدة */
(function(){
var DB=JSON.parse(JSON.stringify(window.__SEED||{})),L=[],N=0;
function parts(p){return String(p||'').split('/').filter(Boolean);}
function get(p){var o=DB,a=parts(p);for(var i=0;i<a.length;i++){if(o==null||typeof o!=='object')return null;o=o[a[i]];}return o===undefined?null:o;}
function put(p,v){var a=parts(p),o=DB;if(!a.length){DB=v||{};return;}
 for(var i=0;i<a.length-1;i++){if(o[a[i]]==null||typeof o[a[i]]!=='object')o[a[i]]={};o=o[a[i]];}
 if(v==null)delete o[a[a.length-1]];else o[a[a.length-1]]=JSON.parse(JSON.stringify(v));}
function snap(p,v){return {key:parts(p).pop()||null,ref:ref(p),
 val:function(){return v==null?null:JSON.parse(JSON.stringify(v));},exists:function(){return v!=null;},
 forEach:function(cb){if(v&&typeof v==='object')Object.keys(v).some(function(k){return cb(snap(p+'/'+k,v[k]))===true;});return false;},
 child:function(c){return snap(p+'/'+c,get(p+'/'+c));},hasChild:function(c){return get(p+'/'+c)!=null;},
 numChildren:function(){return v&&typeof v==='object'?Object.keys(v).length:0;}};}
function later(cb,p){setTimeout(function(){cb(snap(p,get(p)));},0);}
function fire(){L.forEach(function(l){later(l.cb,l.p);});}
function ref(p){p=p||'';var r={key:parts(p).pop()||null,
 child:function(c){return ref(p+'/'+c);},
 once:function(t,cb){if(cb)later(cb,p);return Promise.resolve(snap(p,get(p)));},
 on:function(t,cb){L.push({p:p,cb:cb});later(cb,p);return cb;},
 off:function(){L=L.filter(function(l){return l.p!==p;});},
 set:function(v){put(p,v);fire();return Promise.resolve();},
 update:function(v){Object.keys(v||{}).forEach(function(k){put(p+'/'+k,v[k]);});fire();return Promise.resolve();},
 remove:function(){put(p,null);fire();return Promise.resolve();},
 push:function(v){var c=ref(p+'/k'+Date.now()+(N++)),P;if(v!==undefined)c.set(v);P=Promise.resolve({key:c.key});c.then=P.then.bind(P);c.catch=P.catch.bind(P);return c;},
 transaction:function(f){var v=f(get(p));if(v!==undefined)put(p,v);fire();return Promise.resolve({committed:true,snapshot:snap(p,get(p))});},
 onDisconnect:function(){var ok=function(){return Promise.resolve();};return {set:ok,remove:ok,update:ok,cancel:ok};},
 toString:function(){return 'mock:/'+p;}};
 ['orderByChild','orderByKey','orderByValue','limitToLast','limitToFirst','equalTo','startAt','endAt'].forEach(function(m){r[m]=function(){return r;};});
 return r;}
var who=window.__WHO||'out',user=who==='out'?null:{uid:'U_'+who,email:who+'@said-school.app',getIdToken:function(){return Promise.resolve('fake');}};
var A={currentUser:user,onAuthStateChanged:function(cb){setTimeout(function(){cb(user);},30);return function(){};},
 signInWithEmailAndPassword:function(){return Promise.reject({code:'auth/invalid-credential',message:'mock'});},
 createUserWithEmailAndPassword:function(){return Promise.reject({code:'auth/operation-not-allowed',message:'mock'});},
 signOut:function(){return Promise.resolve();},setPersistence:function(){return Promise.resolve();}};
var D={ref:ref},app={auth:function(){return A;},database:function(){return D;},delete:function(){return Promise.resolve();}};
window.firebase={apps:[app],initializeApp:function(){return app;},app:function(){return app;},
 auth:Object.assign(function(){return A;},{Auth:{Persistence:{SESSION:'session',LOCAL:'local',NONE:'none'}}}),
 database:Object.assign(function(){return D;},{ServerValue:{TIMESTAMP:Date.now(),increment:function(n){return n;}}})};
})();
