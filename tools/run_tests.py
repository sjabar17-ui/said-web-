#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تطبيق «الأستاذ سعيد». التشغيل من أي مكان:  python3 tools/run_tests.py
   مجموعة واحدة أو أكثر:  python3 tools/run_tests.py 2 5
   فحص نسخة أخرى:         python3 tools/run_tests.py --root /path/to/copy
   لا اتصال بالإنترنت، ولا بيانات حقيقية، ولا كتابة داخل المستودع."""
import sys; sys.dont_write_bytecode = True
import os, re, json, time, datetime, shutil, tempfile, threading, functools, subprocess, traceback, http.server, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))

# ===== المرجع: عدّل هنا فقط حين يتغيّر التطبيق عمدًا =====
VERSION, CACHE = '151.322', 'said-v140'    # يُرفعان هنا مع كل إصدار
MIN_MODELS, MIN_STEPS = 31, 230            # نماذج «كيف أقدّم الدرس» وخطواتها: لا تنقص
MIN_SCREENS = 70                           # شاشات index.html: لا تنقص
REDIRECTS = {('teacher', 'attendance'), ('student', 'weekly')}   # شاشتان يفتح التطبيق مكانهما نافذة عمدًا
SITE = 'https://sjabar17-ui.github.io/said-web-/q.html?s='
QR_EXPECTED = ['br', 't-ls']               # كل رموز QR المدمجة في index.html
QR_SHEETS = {'s_w_rev3': 'br', 'x_a_hw102': None, 'm_w_tq': None}   # ورقة ← مفتاحها (None = بلا رمز)
QR_BOARDS = {0: 't-ls', 7: 't-ls', 12: 't-ls'}                      # سبورات «حول مائدة الطعام»
Q_PAGES = {'br': 'lesson', 't-ls': 'teacher', 'ls': 'audio'}
STRICT_FUNCS = ['loadChat', 'loadMyRecordings', 'loadStudentRecordings', 'loadTeacherNotesList', 'loadVoiceNotes',
                'loadAlbum', 'gradeLoad', 'loadReadingTexts', 'loadSub', 'pjView', 'nbInline']
MAX_RAW_SRC = 4                            # مواضع src الخام المعروفة: روابط ثابتة لمشاهد الدرس وصور الكتاب (howScSrc وhowBkSrc)

# ===== بيانات وهمية بالكامل =====
PNG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
WAV = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA='
def inj(prefix, n): return prefix + '" onerror="window.__PWN=%d" onloadstart="window.__PWN=%d" x="' % (n, n)
SEED = {
    'roster': {'7': {'name': 'تلميذ وهمي', 'short': 'وهمي'}, '8': {'name': 'تلميذ وهمي ثان', 'short': 'وهمي 2'}},
    'chats': {'7': {'p': {'a': {'from': 'parent', 'who': 'parent', 'type': 'audio', 'audio': inj(WAV, 1), 'time': 1},
                          'b': {'from': 'parent', 'who': 'parent', 'type': 'audio', 'audio': WAV, 'time': 2},
                          'c': {'from': 'parent', 'who': 'parent', 'type': 'audio', 'audio': 'javascript:window.__PWN=2', 'time': 3},
                          'd': {'from': 'parent', 'who': 'parent', 'type': 'text', 'text': 'قال "مرحبا" <b>x</b> & شكرا', 'time': 4}},
                    's': {'a': {'from': 'student', 'who': 'student', 'type': 'text', 'text': 'سؤال وهمي', 'time': 1}}}},
    'album': {'k1': {'url': inj(PNG, 3), 'title': 'صورة خبيثة', 'time': 1}, 'k2': {'url': PNG, 'title': 'صورة عادية', 'time': 2}},
    'recordings': {'7': {'r1': {'audio': inj(WAV, 4), 'time': 1, 'type': 'oral', 'title': 'خبيث'},
                         'r2': {'audio': WAV, 'time': 2, 'type': 'oral', 'title': 'عادي'}}},
    'voice_notes': {'7': {'v1': {'audio': WAV, 'title': 'ملاحظة وهمية', 'time': 1}}},
    'events': {'e1': {'title': 'حدث وهمي', 'date': '2026-12-20', 'type': 'other', 'time': 1}},
}

class Env:
    """خادم محلي + متصفح. نسخة index.html المقدَّمة للمتصفح يُضاف إليها سطر كشف في الذاكرة فقط (الملف لا يُمس)."""
    HOOK = 'window.howModel='
    def __init__(self, root):
        self.root = root
        self.index = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
        qp = os.path.join(root, 'q.html')
        self.q = open(qp, encoding='utf-8').read() if os.path.exists(qp) else ''
        self.mock = open(os.path.join(HERE, 'mock_firebase.js'), encoding='utf-8').read()
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        class S(http.server.ThreadingHTTPServer):
            daemon_threads = True
            def handle_error(self, *a): pass
        self.srv = S(('127.0.0.1', 0), functools.partial(H, directory=root))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = 'http://127.0.0.1:%d/' % self.srv.server_address[1]
        self._pw = self._b = None
    def browser(self):
        if not self._b:
            from playwright.sync_api import sync_playwright
            self._pw = sync_playwright().start()
            exe = next((p for p in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser')) if p), None)
            self._b = self._pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        return self._b
    def close(self):
        if self._b: self._b.close(); self._pw.stop()
        self.srv.shutdown()
    def page(self, who='t', theme='light', hook=False, sw=False, scale=1, width=390, seed=None, now=None, ctx=None):
        old = ctx; ctx = ctx or self.browser().new_context(viewport={'width': width, 'height': 844}, device_scale_factor=scale, color_scheme=theme,
                                         accept_downloads=True, service_workers='allow' if sw else 'block')
        if now: ctx.clock.set_fixed_time(now)                      # تاريخ ثابت: لا تتغير النتيجة بيوم التشغيل
        ctx.add_init_script("try{if(!localStorage.getItem('theme'))localStorage.setItem('theme','%s')}catch(e){}" % theme)
        ext = []
        def route(r):
            u = r.request.url
            if u.startswith(self.base):
                if hook and urllib.parse.urlparse(u).path in ('/', '/index.html'):
                    body = self.index.replace(self.HOOK, 'window.__T={how:function(){return HOW},my:function(){return HMY},st:function(){return ST},imgs:function(){return HOWIMG},print:function(){return RENDER.how(true)}};' + self.HOOK, 1)
                    return r.fulfill(status=200, content_type='text/html; charset=utf-8', body=body)
                return r.continue_()
            ext.append(u)
            if 'gstatic.com/firebasejs' in u:
                if getattr(pg, 'nofb', 0): return r.abort()
                js = 'window.__WHO=%s;window.__SEED=%s;%s' % (json.dumps(who), json.dumps(dict(SEED, **(seed or {}))), self.mock) if 'app-compat' in u else ''
                return r.fulfill(status=200, content_type='application/javascript', body=js)
            return r.fulfill(status=200, body='')
        if old: ctx.unroute('**/*')                                # صفحة ثانية في الهاتف نفسه (إغلاق التطبيق ثم فتحه)
        ctx.route('**/*', route)
        pg = ctx.new_page(); pg.errs = []; pg.ext = ext; pg.at = 'التحميل'
        pg.on('pageerror', lambda e: pg.errs.append('%s: %s' % (pg.at, str(e)[:160])))
        pg.on('dialog', lambda d: d.dismiss())
        return pg
    def app(self, **k):
        pg = self.page(**k); pg.goto(self.base + 'index.html')
        pg.wait_for_function("typeof CURRENT_USER_TYPE==='string'&&CURRENT_USER_TYPE!=='anon'", timeout=30000)
        pg.wait_for_timeout(1800); pg.evaluate('window.print=function(){}')
        return pg

class Report:
    def __init__(self): self.rows = []
    def check(self, name, ok, detail=''):
        self.rows.append(('ok' if ok else 'fail', name, detail))
        print('   %s %s%s' % ('✅' if ok else '❌', name, '' if ok or not detail else '\n        ← ' + str(detail)[:600]), flush=True)
    def warn(self, name, detail=''):
        self.rows.append(('warn', name, detail)); print('   ⚠️  %s%s' % (name, '\n        ← ' + detail if detail else ''), flush=True)

def scripts(html):
    return [b for a, b in re.findall(r'<script([^>]*)>(.*?)</script>', html, re.S) if 'src=' not in a and 'json' not in a and b.strip()]

# ---------- 1 ----------
def t_syntax(E, R):
    # vm.Script يقرأ الشيفرة كما يقرؤها المتصفح (سكربت عادي)، دون تشغيلها
    js = "let d='';process.stdin.on('data',c=>d+=c).on('end',()=>{const o=[];JSON.parse(d).forEach((s,i)=>{try{new (require('vm').Script)(s)}catch(e){o.push('#'+(i+1)+' '+e.message)}});console.log(JSON.stringify(o))})"
    def run(L): return json.loads(subprocess.run(['node', '-e', js], input=json.dumps(L), capture_output=True, text=True, check=True).stdout)
    R.check('الفاحص نفسه يكشف سكربتًا مكسورًا', len(run(['var a=1;', 'function(){'])) == 1)
    for n, html in (('index.html', E.index), ('q.html', E.q)):
        L = scripts(html); bad = run(L)
        R.check('%s: %d سكربت بلا خطأ صياغة' % (n, len(L)), L and not bad, bad)
    bad = run([open(os.path.join(E.root, 'sw.js'), encoding='utf-8').read()]); R.check('sw.js بلا خطأ صياغة', not bad, bad)
    v = re.findall(r'الإصدار (151\.\d+)', E.index); c = re.findall(r"const CACHE='([^']+)'", open(os.path.join(E.root, 'sw.js'), encoding='utf-8').read())
    R.check('رقم الإصدار %s في موضعيه، والكاش %s' % (VERSION, CACHE), v == [VERSION] * 2 and c == [CACHE], [v, c])

# ---------- 2 ----------
def func_bodies(s, name):
    """نصوص كل تعريفات الدالة، بمطابقة الأقواس مع تخطي النصوص والتعليقات والتعابير النمطية."""
    out = []
    for m in re.finditer(r'(?:function\s+%s\s*\(|\b%s\s*=\s*function\s*\w*\()' % (name, name), s):
        i = s.index('{', m.end()); d = 0; k = i; prev = ''
        while k < len(s):
            c = s[k]
            if c in '"\'`':
                q = c; k += 1
                while s[k] != q: k += 2 if s[k] == '\\' else 1
            elif s.startswith('//', k): k = s.index('\n', k)
            elif s.startswith('/*', k): k = s.index('*/', k) + 1
            elif c == '/' and (prev in '(,=:[!&|?{};+' or prev == ''):
                k += 1; cls = False
                while cls or s[k] != '/':
                    if s[k] == '\\': k += 1
                    elif s[k] == '[': cls = True
                    elif s[k] == ']': cls = False
                    k += 1
            elif c == '{': d += 1
            elif c == '}':
                d -= 1
                if not d: break
            if not c.isspace(): prev = s[min(k, len(s) - 1)]
            k += 1
        out.append(s[m.start():k + 1])
    return out
SRC = re.compile(r"""src=(?:\\?["'])["']\s*\+\s*([^+]{1,60})""")
def raw_src(code): return [e for e in SRC.findall(code) if not re.match(r'(escU|safeU|esc|E|hmEs)\(', e)]
def t_security(E, R):
    s = E.index
    for f in ('esc', 'escU', 'safeU', 'safeH'): R.check('الدالة %s موجودة' % f, re.search(r'function %s\(' % f, s))
    for f in STRICT_FUNCS:
        B = func_bodies(s, f); raw = [x for b in B for x in raw_src(b)]
        R.check('%s: لا src خام، وتستعمل safeU' % f, B and not raw and any('safeU(' in b for b in B), 'تعريفات: %d، خام: %s' % (len(B), raw))
    raw = raw_src(s); R.check('لا موضع src خام جديد في التطبيق (المعروف %d)' % MAX_RAW_SRC, len(raw) <= MAX_RAW_SRC, raw)
    pg = E.app()
    r = pg.evaluate("""()=>({q:esc('"\\'<>&'),js:safeU('javascript:1','aud'),jsi:safeU('javascript:1','img').indexOf('javascript'),
      inj:safeU('data:image/png;base64,A" onerror="x','img'),ok:safeU('https://a.b/c?x=1','aud'),h:safeH(' JavaScript:1'),h2:safeH('https://a.b/')})""")
    R.check('esc تحوّل " و\' و< و> و&', r['q'] == '&quot;&#39;&lt;&gt;&amp;', r['q'])
    R.check('safeU ترفض javascript: وتعطّل علامة التنصيص وتقبل https:', r['js'] == '' and r['jsi'] < 0 and '"' not in r['inj'] and r['ok'].startswith('https://'), r)
    R.check('safeH ترفض javascript: وتقبل https:', r['h'] == '#' and r['h2'] == 'https://a.b/', r)
    pg.evaluate("CURRENT_CHAT='7';CURRENT_CH='p';goTo('chat');loadChat()"); pg.wait_for_timeout(500)
    c = pg.evaluate("({a:[].map.call(document.querySelectorAll('#chatMessages audio'),x=>x.getAttribute('src')),t:document.getElementById('chatMessages').innerText})")
    pg.evaluate("goTo('album');loadAlbum()"); pg.wait_for_timeout(500); al = pg.evaluate("document.querySelectorAll('#albumGrid img').length")
    pg.evaluate("goTo('listenRecordings');loadStudentRecordings('7')"); pg.wait_for_timeout(700); rc = pg.evaluate("document.querySelectorAll('#listenList audio').length")
    im = pg.evaluate("[...document.querySelectorAll('#albumGrid img')].filter(i=>i.src.startsWith('data:image/svg+xml')&&i.naturalWidth>0).length")
    R.check('صورة ألبوم معطوبة: تظهر صورة بديلة من داخل التطبيق، بلا موقع خارجي', im == 1 and 'via.placeholder' not in s and not [u for u in pg.ext if 'placeholder' in u], im)
    cdn = re.findall(r'cdn\.jsdelivr\.net/(?:gh|npm)/[^"\'\s)]+', s); free = [u for u in cdn if not re.search(r'@(?:[0-9a-f]{40}|\d+\.\d+\.\d+)/', u)]
    R.check('كل روابط jsDelivr مثبّتة على إصدار (%d)' % len(cdn), len(cdn) > 25 and not free, free[:3])
    R.check('المحادثة والألبوم والتسجيلات: عُرضت، ولم تُنفَّذ أي شيفرة محقونة', len(c['a']) == 3 and al == 2 and rc == 2 and not pg.evaluate('window.__PWN||0'), {'chat': c['a'], 'album': al, 'rec': rc, 'pwn': pg.evaluate('window.__PWN||0')})
    R.check('الصوت السليم باقٍ، والنص يظهر بلا &quot; حرفية', WAV in c['a'] and 'قال "مرحبا" <b>x</b> & شكرا' in c['t'], c)
    pg.context.close()
    for v, n in (('" autofocus onfocus="window.__PWN=5" x="', 'رابط دعوة خبيث لا يكسر الحقل'), ('K7Q2M9', 'رابط دعوة عادي يملأ الحقل')):
        pg = E.page(who='out'); pg.goto(E.base + 'index.html?invite=' + urllib.parse.quote(v)); pg.wait_for_timeout(2500)
        g = pg.evaluate("(e=>({v:e&&e.value,f:e&&e.hasAttribute('onfocus'),p:window.__PWN||0}))(document.getElementById('rg_inv'))")
        R.check(n, g['v'] == v and not g['f'] and not g['p'], g); pg.context.close()

# ---------- 3 ----------
def t_how(E, R):
    if E.index.count(E.HOOK) != 1: return R.check('نقطة الكشف window.howModel= موجودة مرة واحدة', False)
    pg = E.app(hook=True); pg.evaluate('howOpen()'); pg.wait_for_timeout(500); pg.evaluate("hmChoose('std')"); pg.wait_for_timeout(200)
    M = pg.evaluate('__T.how().map(m=>({id:m.id,n:m.steps.length}))'); done = 0; bad = []
    for i, m in enumerate(M):
        pg.at = 'النموذج ' + m['id']
        r = pg.evaluate("""async([i,n])=>{const bad=[];let ok=0;const w=()=>new Promise(r=>setTimeout(r,0));howModel(i);await w();
          for(let k=0;k<n;k++){try{howGo(k);await w();const b=document.getElementById('tfBody'),t=document.createElement('div');t.innerHTML=(k+1)+'. '+__T.how()[i].steps[k].t;
            const x=b?b.textContent:'';if(x.includes(t.textContent)&&!/undefined|\\[object Object\\]|NaN/.test(x))ok++;else bad.push('خطوة '+(k+1));}catch(e){bad.push('خطوة '+(k+1)+' '+e.message);}}
          return [ok,bad];}""", [i, m['n']])
        done += r[0]; bad += ['%s %s' % (m['id'], x) for x in r[1]]
    tot = sum(m['n'] for m in M)
    R.check('عدد النماذج %d (المرجع %d على الأقل)' % (len(M), MIN_MODELS), len(M) >= MIN_MODELS)
    R.check('عدد الخطوات %d (المرجع %d على الأقل)' % (tot, MIN_STEPS), tot >= MIN_STEPS)
    R.check('رُسمت %d من %d خطوة وعنوانها ظاهر' % (done, tot), done == tot, bad[:10])
    ids = [m['id'] for m in M]; R.check('معرّفات النماذج غير مكررة', len(set(ids)) == len(ids), ids)
    pg.wait_for_timeout(300); R.check('لا أخطاء أثناء الرسم', not pg.errs, pg.errs[:5]); pg.context.close()

# ---------- 4 ----------
def t_screens(E, R):
    for who, role, ar in (('t', 'teacher', 'الأستاذ'), ('s7', 'student', 'التلميذ'), ('p7', 'parent', 'الولي')):
        for th, tar in (('light', 'فاتح'), ('dark', 'داكن')):
            pg = E.app(who=who, theme=th)
            got = pg.evaluate("[CURRENT_USER_TYPE,document.documentElement.getAttribute('data-theme')]")
            ids = pg.evaluate("[...document.querySelectorAll('.screen')].map(s=>s.id.slice(7))"); shut = []
            for i in ids:
                pg.at = 'شاشة ' + i
                try:
                    pg.evaluate('i=>goTo(i)', i); pg.wait_for_timeout(120)
                    if (role, i) in REDIRECTS: ok = pg.evaluate("()=>{const o=document.getElementById('mfOv'),r=!!o&&o.innerText.trim().length>20;if(o)o.remove();return r}")
                    else: ok = pg.evaluate("i=>document.getElementById('screen-'+i).classList.contains('active')", i)
                    if not ok: shut.append(i)
                except Exception as e: pg.errs.append('%s: %s' % (pg.at, str(e)[:160]))
            n = 0
            try:
                n = pg.evaluate("r=>{goTo(r+'-home');openMore(r);return document.querySelectorAll('#moreSheet .menu-btn').length}", role)
                for k in range(n):
                    pg.at = 'المزيد، الزر %d' % (k + 1)
                    pg.evaluate("([r,k])=>{if(!document.getElementById('moreSheet'))openMore(r);document.querySelectorAll('#moreSheet .menu-btn')[k].click()}", [role, k]); pg.wait_for_timeout(200)
                    pg.evaluate("r=>{const m=document.getElementById('moreSheet');if(m)m.remove();const o=document.getElementById('mfOv');if(o)o.remove();goTo(r+'-home')}", role)
            except Exception as e: pg.errs.append('%s: %s' % (pg.at, str(e)[:160]))
            pg.wait_for_timeout(500)
            R.check('%s، %s: بلا أخطاء (الشاشات %d، أزرار «المزيد» %d)' % (ar, tar, len(ids), n),
                    got == [role, th] and len(ids) >= MIN_SCREENS and n and not pg.errs and not shut, {'دور/وضع': got, 'لم تُفتح': shut, 'أخطاء': pg.errs[:5]})
            pg.context.close()

# ---------- 5 ----------
def decode(img):
    import cv2
    return cv2.QRCodeDetector().detectAndDecode(img)[0]
def qr_svgs(html):
    """كل رموز QR المدمجة: يُعاد رسمها نقطة نقطة من مسار SVG ثم تُقرأ."""
    import cv2, numpy as np
    out = []
    for w, d in re.findall(r'<svg [^>]*viewBox="0 0 (\d+) \d+"[^>]*shape-rendering="crispEdges"[^>]*>.*?<path d="([^"]+)"', html):
        a = np.full((int(w), int(w)), 255, np.uint8)
        for x, y in re.findall(r'M(\d+) (\d+)h1v1h-1z', d): a[int(y), int(x)] = 0
        out.append(decode(cv2.resize(a, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST)))
    return out
def t_qr(E, R):
    import cv2, numpy as np
    got = qr_svgs(E.index); want = [SITE + k for k in QR_EXPECTED]
    R.check('رموز QR المدمجة (%d) تُقرأ وتطابق المتوقع' % len(got), sorted(got) == sorted(want), got)
    for th in ('light', 'dark'):
        pg = E.app(theme=th, scale=4, width=820); bad = []
        def shot(js, key, name):
            pg.evaluate(js); pg.wait_for_timeout(500); pg.emulate_media(media='print')
            q = pg.query_selector('#dnPrintRoot .qrbox')
            v = decode(cv2.imdecode(np.frombuffer(q.screenshot(), np.uint8), 1)) if q else None
            if not pg.query_selector('#dnPrintRoot') or v != (SITE + key if key else None): bad.append('%s ← %r' % (name, v))
            pg.emulate_media(media='screen'); pg.evaluate("document.getElementById('dnPrintRoot')?.remove();document.body.classList.remove('dnp')")
        for i, k in QR_SHEETS.items(): shot("admPrint('%s')" % i, k, i)
        pg.evaluate('howOpen()'); pg.wait_for_timeout(400)
        for i, k in QR_BOARDS.items(): shot('howBdPrint(%d)' % i, k, 'سبورة %d' % (i + 1))
        R.check('الأوراق (%d) والسبورات (%d) المرسومة، %s: الرمز صحيح حيث يجب، وغائب حيث يجب' % (len(QR_SHEETS), len(QR_BOARDS), th), not bad and not pg.errs, bad + pg.errs); pg.context.close()
    for key in list(Q_PAGES) + ['zzz', 'constructor']:
        bad = []; known = key in Q_PAGES
        for th in ('light', 'dark'):
            pg = E.page(who='out', theme=th); miss = []
            pg.on('response', lambda r: r.status >= 400 and miss.append(r.url)); pg.goto(E.base + 'q.html?s=' + key); pg.wait_for_timeout(1500)
            r = pg.evaluate("""async()=>{const A=[...document.querySelectorAll('audio')];return {th:document.documentElement.getAttribute('data-theme'),unk:document.body.innerText.replace(/[\\u064B-\\u0652]/g,'').includes('هذا الرمز غير معروف'),
              fr:document.querySelectorAll('iframe').length,au:A.length,login:!!document.querySelector('a.login[href="./index.html"]'),fb:typeof firebase,x:document.documentElement.scrollWidth>innerWidth,
              st:(await Promise.all(A.map(a=>fetch(a.src,{method:'HEAD'}).then(r=>r.status)))).filter(s=>s!==200).length,keys:Object.keys(localStorage).filter(k=>k!=='theme')}}""")
            shape = {'lesson': r['fr'] == 1, 'teacher': r['au'] > 0, 'audio': r['au'] > 0}.get(Q_PAGES.get(key), r['fr'] == 0 and r['au'] == 0)
            if pg.errs or pg.ext or miss or r['unk'] == known or not shape or not r['login'] or r['fb'] != 'undefined' or r['st'] or r['keys'] or r['x'] or r['th'] != th:
                bad.append({'وضع': th, 'أخطاء': pg.errs, 'خارجي': pg.ext[:3], '404': miss[:3], 'نتيجة': r})
            pg.context.close()
        R.check('q.html?s=%s: %s (الوضعان)' % (key, 'تعمل بلا أخطاء ولا اتصال خارجي' if known else 'تعرض «هذا الرمز غير معروف»'), not bad, bad)

# ---------- 6 ----------
def t_sw(E, R):
    pg = E.page(who='out', sw=True); pg.goto(E.base + 'ping.txt')
    pg.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready)"); pg.wait_for_timeout(1500)
    for u in ('index.html', 'q.html?s=ls', 'q.html?s=br', 'assets/interactive/breathing.html'): pg.goto(E.base + u); pg.wait_for_timeout(1500)
    R.check('عامل الخدمة يتحكم في الصفحة', pg.evaluate('!!navigator.serviceWorker.controller'))
    pg.context.set_offline(True)
    def is_app(u):
        try: pg.goto(E.base + u); pg.wait_for_timeout(1200); return pg.evaluate("!!document.getElementById('gate')&&!!document.getElementById('app')")
        except Exception as e: return str(e)[:120]
    for u, n in (('', 'العنوان الرئيسي'), ('index.html', 'index.html')):
        a = is_app(u); R.check('بلا إنترنت، بعد زيارة درس وصفحة عامة: %s يفتح التطبيق' % n, a is True, [a, pg.title()])
    a = is_app('q.html?s=ls'); R.check('بلا إنترنت: الصفحة العامة تفتح صفحتها هي', a is False and 'مائدة' in re.sub('[\u064b-\u0652]', '', pg.title()), [a, pg.title()])
    # نمو الكاش (151.289)
    pg.context.set_offline(False); pg.goto(E.base + 'q.html?s=ls'); pg.wait_for_timeout(800)
    get = "async L=>{for(const u of L){await fetch(u).then(r=>r.arrayBuffer())}await new Promise(r=>setTimeout(r,1500))}"
    keys = "async()=>{const o=[];for(const n of await caches.keys())for(const q of await (await caches.open(n)).keys())o.push(q.url);return o}"
    pg.evaluate(get, ['assets/packs/index.json?v=%d' % i for i in range(1, 7)] + ['ping.txt?v=1', 'ping.txt?v=2', 'ping.txt?v=3']); k = pg.evaluate(keys)
    a, b = [u for u in k if 'packs/index.json' in u], [u for u in k if 'ping.txt?v' in u]
    R.check('الكاش: قائمة الحزم تُخزَّن مرة واحدة، والنسخة القديمة من الملف تُحذف', len(a) == 1 and len(b) == 1 and b[0].endswith('v=3'), [a, b])
    pg.context.set_offline(True)
    R.check('بلا إنترنت: قائمة الحزم تأتي من الكاش', pg.evaluate("fetch('assets/packs/index.json?v=99').then(r=>r.json()).then(a=>a.length>0).catch(e=>String(e))") is True)
    pg.context.set_offline(False)
    pg.evaluate(get, ['ping.txt?i=%d' % i for i in range(270)]); k = pg.evaluate(keys)
    R.check('الكاش: لا يتجاوز حدّه بعد 270 ملفًا، وغلاف التطبيق باقٍ', len(k) <= 262 and any(u.endswith('/index.html') for u in k), len(k))
    pg.context.set_offline(True)
    a = is_app('index.html'); R.check('بلا إنترنت بعد تنظيف الكاش: التطبيق يفتح', a is True, a)
    pg.context.close()
    # أول فتح بلا إنترنت: مكتبات Firebase غير متاحة
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        pg = E.page(who='out', theme=th); pg.nofb = 1; pg.goto(E.base + 'index.html'); pg.wait_for_timeout(1500)
        g = pg.evaluate("()=>{const o=document.getElementById('noNet');if(!o)return null;const b=document.getElementById('noNetB').getBoundingClientRect(),e=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return {t:o.innerText,top:e&&e.id,sp:!!document.getElementById('splash')}}")
        R.check('[%s] أول فتح بلا إنترنت: رسالة واضحة فوق كل شيء، وزر يُضغط' % ar, g and 'الْإِنْتَرْنِتِ' in g['t'] and g['top'] == 'noNetB' and not g['sp'], g)
        if g:
            pg.nofb = 0; pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(3000)
            R.check('[%s] عند عودة الاتصال يفتح التطبيق وحده' % ar, pg.evaluate("!document.getElementById('noNet')&&!!document.getElementById('gate')&&typeof fdb!=='undefined'"))
        pg.context.close()
    pg = E.app(); R.check('مع الإنترنت: لا تظهر الرسالة', not pg.query_selector('#noNet') and not pg.errs, pg.errs[:2]); pg.context.close()

# ---------- 7 ----------
def t_memo(E, R0):
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        class R(Report):
            def __init__(self): self.rows = R0.rows
            def check(self, n, ok, d='', _ar=ar): super().check('[%s] %s' % (_ar, n), ok, d)
        memo_theme(E, R(), th)

def memo_theme(E, R, theme):
    tmp = tempfile.mkdtemp(prefix='said-test-')
    try:
        import base64
        png = os.path.join(tmp, 'a.png'); open(png, 'wb').write(base64.b64decode(PNG.split(',')[1]))
        def start():
            pg = E.app(hook=True, theme=theme); pg.evaluate('howOpen()'); pg.wait_for_timeout(500); return pg
        def load(pg, data, name='x.json'):
            f = os.path.join(tmp, name); open(f, 'w', encoding='utf-8').write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False))
            pg.evaluate('__T.st().hMyMsg="";howHome()'); pg.wait_for_timeout(200); pg.set_input_files('input[onchange="hmImport(this)"]', f)
            pg.wait_for_function('__T.st().hMyMsg', timeout=8000); pg.wait_for_timeout(300); return pg.evaluate('__T.st().hMyMsg')
        state = "({p:__T.my().plans,i:__T.imgs()})"
        # مذكرة تُبنى من الواجهة نفسها، ثم صورة تُضاف إلى خطوتها الثانية
        pg = start(); pg.evaluate('hmNew(-1)'); pg.wait_for_timeout(300)
        pid = pg.evaluate('__T.my().plans[0].id'); pg.evaluate("p=>{hmOpen(p);howGo(1)}", pid); pg.wait_for_timeout(300)
        pg.set_input_files('input[onchange="hmQuickImg(this)"]', png); pg.wait_for_function('Object.keys(__T.imgs()).length>0', timeout=8000); pg.wait_for_timeout(300)
        pg.evaluate('howHome()'); pg.wait_for_timeout(300)
        with pg.expect_download() as d: pg.evaluate('navigator.canShare=undefined;hmExport()')
        f = os.path.join(tmp, 'backup.json'); d.value.save_as(f); data = json.load(open(f, encoding='utf-8')); before = pg.evaluate(state)
        R.check('التصدير: ملف JSON فيه المذكرة وصورتها', data.get('app') == 'said-how-my' and len(data['plans']) == 1 and len(data['imgs']) == 1, {k: str(v)[:80] for k, v in data.items()})
        msg = load(pg, open(f, encoding='utf-8').read()); R.check('استيراد الملف نفسه مرتين لا يكرر المذكرة', pg.evaluate('__T.my().plans.length') == 1, msg)
        R.check('لا أخطاء (الهاتف الأول)', not pg.errs, pg.errs); pg.context.close()
        # «هاتف جديد»: تخزين فارغ
        pg = start(); empty = pg.evaluate('__T.my().plans.length') == 0; load(pg, open(f, encoding='utf-8').read()); after = pg.evaluate(state)
        R.check('الاستيراد في هاتف جديد يعيد المذكرة نفسها', empty and after['p'] == before['p'], [before['p'], after['p']])
        R.check('والصورة نفسها', after['i'] == data['imgs'] and data['imgs'], list(after['i']))
        pg.reload(); pg.wait_for_function("CURRENT_USER_TYPE==='teacher'", timeout=30000); pg.wait_for_timeout(1500); pg.evaluate('howOpen()'); pg.wait_for_timeout(300)
        pg.evaluate("p=>{hmOpen(p);howGo(1)}", pid); pg.wait_for_timeout(800)
        src = next(iter(data['imgs'].values()))
        R.check('وتبقى المذكرة والصورة معروضة بعد إعادة فتح التطبيق', pg.evaluate("s=>[...document.querySelectorAll('#how_card img')].some(i=>i.getAttribute('src')===s)", src)); pg.context.close()
        # استيراد ملفات خبيثة أو غير صالحة
        def plan(i, **k): return dict({'id': i, 'name': 'خطة وهمية', 'dur': 45, 'steps': [{'ph': 'الانطلاق', 't': 'خطوة', 'm': '5 د', 'do': [], 'uid': 'u1', 'nimg': 1}]}, **k)
        pg = start(); bad = {'evil1_u1_0': 'javascript:window.__PWN=1', 'evil1_u1_1': 'data:image/svg+xml,<svg onload="window.__PWN=1"/>', 'evil1_u1_2': 'data:text/html,x', 'evil1_u1_3': ' data:image/svg+xml;base64,AA', 'evil1_u1_4': PNG, 'evil1_u1': 'x'}
        load(pg, {'app': 'said-how-my', 'v': 1, 'plans': [plan('evil1')], 'imgs': bad}); g = pg.evaluate('Object.keys(__T.imgs())')
        R.check('الاستيراد يرفض javascript: وSVG وtext/html ويقبل PNG', g == ['evil1_u1_4'], g)
        msg = load(pg, {'app': 'other', 'plans': [plan('evil2')]}); m2 = load(pg, 'ليس JSON')
        load(pg, {'app': 'said-how-my', 'plans': [plan("a');alert(1)//"), {'id': 'evil3'}]}); R.check('يرفض ملفًا غريبًا أو تالفًا أو معرّفًا مشبوهًا', pg.evaluate('__T.my().plans.length') == 1, [msg, m2])
        R.check('لا أخطاء عند الاستيراد', not pg.errs, pg.errs); pg.context.close()
        # 151.287: ملفات خبيثة — تُستورد ثم تُفتح في كل شاشة، ولا يُنفَّذ شيء
        def tour(pg, pid, n):
            try: return tour_(pg, pid, n)
            except Exception as e:
                pw = pg.evaluate('window.__PWN||0'); pg.errs.append('تعطّلت الصفحة: ' + str(e)[:140]); return pw
        def tour_(pg, pid, n):
            pg.evaluate('howHome()'); pg.wait_for_timeout(250); pg.evaluate("p=>hmOpen(p)", pid); pg.wait_for_timeout(300)
            for i in range(n):
                pg.evaluate("i=>{howGo(i);document.querySelectorAll('#tfBody details').forEach(d=>d.open=true)}", i); pg.wait_for_timeout(250)
                pg.evaluate("i=>hmEditStep(i)", i); pg.wait_for_timeout(250); pg.evaluate('hmEdDone()'); pg.wait_for_timeout(150)
            pg.evaluate('hmEditPlan()'); pg.wait_for_timeout(250); pg.evaluate('hmEdDone()'); pg.wait_for_timeout(150)
            pg.evaluate("async()=>{const d=document.createElement('div');d.id='t_pr';document.body.appendChild(d);d.innerHTML=await __T.print()}"); pg.wait_for_timeout(300)
            pg.evaluate('howDeckOpen()'); pg.wait_for_timeout(200)
            for _ in range(4): pg.evaluate('howPresGo(1)'); pg.wait_for_timeout(120)
            pg.evaluate("howPresClose();document.getElementById('t_pr').remove()"); return pg.evaluate('window.__PWN||0')
        for nm, pl, im in (('وسم HTML في عنوان خطوة: لا يُنفَّذ شيء', plan('evil5', steps=[{'ph': 'الانطلاق', 't': '<img src=x onerror="window.__PWN=9">', 'm': '5 د', 'do': [], 'uid': 'u1'}]), {}),
                           ('علامة اقتباس في قيمة صورة: لا يُنفَّذ شيء', plan('evil4'), {'evil4_u1': inj('data:image/png;base64,A', 9)})):
            pg = start(); load(pg, {'app': 'said-how-my', 'plans': [pl], 'imgs': im}); pw = tour(pg, pl['id'], 1)
            R.check(nm, pg.evaluate('__T.my().plans.length') == 1 and not pw and not pg.errs, {'نُفّذت الشيفرة': pw, 'أخطاء': pg.errs[:2]}); pg.context.close()
        X = lambda n: 'نص<img src=x onerror="window.__PWN=%d"><svg onload=window.__PWN=%d>"\' onfocus=1' % (n, n)
        full = plan('evilA', name=X(1), subject=X(2), unit=X(3), cmp=X(4), goal=X(5), junk={'a': 1}, dur='45"><img src=x onerror=window.__PWN=6>', steps=[
            {'uid': 'u1', 'ph': X(7), 't': X(8), 'm': X(9), 'do': [X(10), 5, {'x': 1}], 'say': [X(11)], 'ask': [{'q': X(12), 'a': X(13), 'h': X(14), 'z': 1}, 'x', None], 'tip': X(15), 'ev': X(16), 'bd': X(17), 'next': X(18), 'audn': X(19), 'aud': 1, 'nimg': 500, 'junk': 'x', 'src': X(20)},
            {'uid': 'u2', 'ph': 'constructor', 't': {'x': 1}, 'm': 5, 'do': 'x', 'ask': 'x', 'say': None, 'nimg': '3', 'opt': 'x'}])
        pg = start(); load(pg, {'app': 'said-how-my', 'plans': [full], 'imgs': {'evilA_u1': PNG}}); pw = tour(pg, 'evilA', 2)
        R.check('وسم HTML في كل حقول المذكرة: لا يُنفَّذ شيء في أي شاشة', not pw and not pg.errs, {'pwn': pw, 'أخطاء': pg.errs[:3]})
        g = pg.evaluate('__T.my().plans[0]')
        ok = g and set(g) <= {'id', 'name', 'dur', 'created', 'upd', 'steps', 'subject', 'unit', 'cmp', 'goal'} and g['dur'] == 45 and all(set(z) <= {'uid', 'src', 'ph', 't', 'm', 'do', 'say', 'ask', 'tip', 'ev', 'bd', 'next', 'audn', 'opt', 'ns', 'bdd', 'aud', 'nimg'} for z in g['steps'])
        R.check('المحفوظ: الحقول المعروفة وحدها، بأنواعها، ولا وسم صالح في النص', ok and not re.search(r'<[a-zA-Z/!?]', json.dumps(g, ensure_ascii=False)) and g['steps'][0].get('nimg', 0) <= 6 and len(g['steps'][0]['do']) == 1 and len(g['steps'][0]['ask']) == 1 and isinstance(g['steps'][1]['t'], str), g); pg.context.close()
        vals = {'evilB_u1': inj('data:image/png;base64,A', 30), 'evilB_u1_1': "data:image/png;base64,A' onerror='window.__PWN=31", 'evilB_u1_2': 'data:image/png,<b>', 'evilB_u1_a': inj('data:audio/wav;base64,A', 32), 'evilB_u1_3': PNG, 'evilB_zz': PNG}
        q = plan('evilB'); q['steps'][0].update(nimg=4, aud=1)
        pg = start(); load(pg, {'app': 'said-how-my', 'plans': [q], 'imgs': vals}); pw = tour(pg, 'evilB', 1); g = pg.evaluate('Object.keys(__T.imgs())')
        R.check('صورة أو صوت قيمته تحوي " أو \' أو < : يُرفض ولا يُنفَّذ، والسليم يبقى', g == ['evilB_u1_3'] and not pw and not pg.errs, [g, pw, pg.errs[:2]]); pg.context.close()
        pg = start(); load(pg, {'app': 'said-how-my', 'plans': [dict(plan('evilC'), steps=[])] + [plan(x) for x in ('constructor', '__proto__')] + [dict(plan('evilD'), steps=[None])]}); pg.evaluate('howHome()'); pg.wait_for_timeout(200)
        R.check('مذكرة بلا خطوات أو بمعرّف محجوز تُتخطى ولا تعطّل الصفحة', pg.evaluate('__T.my().plans.length') == 0 and not pg.errs, pg.errs[:2])
        # ملف خبيث استُورد قبل الإصلاح وبقي محفوظًا: العرض وحده يجب أن يحميه
        old = plan('evilE', name=X(40), unit=X(41), cmp=X(42), goal=X(43)); old['steps'][0].update(ph=X(44), t=X(45), m=X(46), do=[X(47)], say=[X(48)], ask=[{'q': X(49), 'a': X(50), 'h': X(51)}], tip=X(52), ev=X(53), next=X(54), bd=X(55), aud=1)
        pg.evaluate("([p,i])=>{__T.my().plans.push(p);Object.assign(__T.imgs(),i)}", [old, {'evilE_u1': inj('data:image/png;base64,A', 60), 'evilE_u1_a': inj('data:audio/wav;base64,A', 61)}]); pw = tour(pg, 'evilE', 1)
        R.check('مذكرة خبيثة محفوظة من قبل: العرض يهربها ولا يُنفَّذ شيء', not pw and not pg.errs, [pw, pg.errs[:2]]); pg.context.close()
        # مذكرة سليمة كاملة الحقول، فيها رموز رياضية وعلامات: تعود حرفًا بحرف وتظهر كما كُتبت
        good = plan('good1', name='درس "المقارنة" & الترتيب', subject='رياضيات', unit='المقطع 1', cmp='ك', goal='ه', created=1700000000000, upd=1700000000001)
        good['steps'] = [{'uid': 'u1', 'src': 'u', 'ph': 'الانطلاق', 't': '5 < 7 و 9 > 3 "نعم"', 'm': '5 د', 'do': ['قارن 5 < 7', 'سطر ثان'], 'say': ["قل 'مرحبا'"], 'ask': [{'q': 'أيهما أكبر؟', 'a': '9 > 3'}, {'q': 'لماذا؟', 'a': '', 'h': 'ارسم'}], 'tip': 'أ & ب', 'ev': 'يقارن', 'next': 'ثم', 'bd': 'سطر 1\nسطر 2', 'bdd': 1, 'opt': 0, 'ns': 0, 'nimg': 2, 'aud': 1, 'audn': 'تسجيل'}, {'uid': 'u2', 'src': 'u', 'ph': 'التقويم', 't': 'ب', 'm': '8 د', 'do': [], 'opt': 1, 'ns': 1}]
        im = {'good1_u1': PNG, 'good1_u1_1': PNG + '=', 'good1_u1_a': WAV}
        pg = start(); load(pg, {'app': 'said-how-my', 'v': 1, 'plans': [good], 'imgs': im}); pg.evaluate("hmOpen('good1')"); pg.wait_for_timeout(400)
        t = pg.evaluate("document.getElementById('tfBody').innerText"); n = pg.evaluate("[document.querySelectorAll('#how_card img').length,document.querySelectorAll('#how_card audio').length]")
        with pg.expect_download() as d: pg.evaluate('navigator.canShare=undefined;hmExport()')
        f2 = os.path.join(tmp, 'b2.json'); d.value.save_as(f2); back = json.load(open(f2, encoding='utf-8'))
        R.check('مذكرة سليمة كاملة الحقول: استيراد ثم تصدير يعيدها حرفًا بحرف، بصورها وصوتها', back['plans'] == [good] and back['imgs'] == im, [back['plans'], good, list(back['imgs'])])
        R.check('وتظهر كما كُتبت: 5 < 7 و"نعم" و& بلا رموز غريبة، وصورتان وصوت', '5 < 7 و 9 > 3 "نعم"' in t and 'درس "المقارنة" & الترتيب' in t and not re.search(r'&(lt|gt|quot|amp|#39);', t) and n == [2, 1] and not pg.errs, [t[:300], n]); pg.context.close()
        # 151.289: تسجيل نوعه video/mp4 أو octet-stream (كما يسمّيه بعض الهواتف) يعود عند الاستيراد؛ وفي خانة الصورة يُرفض
        vid = [('video1', 'data:video/mp4;base64,AAAA'), ('video2', 'data:application/octet-stream;base64,AAAA')]
        pl = [plan(i, steps=[{'uid': 'u1', 'ph': 'الانطلاق', 't': 'خ', 'm': '5 د', 'do': [], 'aud': 1, 'audn': 'تسجيل', 'nimg': 1}]) for i, _ in vid]
        im = {i + '_u1_a': v for i, v in vid}
        pg = start(); msg = load(pg, {'app': 'said-how-my', 'plans': pl, 'imgs': dict(im, video1_u1=vid[0][1], video2_u1=vid[1][1])}); g = pg.evaluate('__T.imgs()')
        R.check('تسجيل mp4 وoctet-stream يعودان عند الاستيراد، ويُرفضان في خانة الصورة', g == im, [list(g), msg])
        pg.evaluate("hmOpen('video1')"); pg.wait_for_timeout(300)
        R.check('ومشغّل التسجيل يظهر في المذكرة', pg.evaluate("[...document.querySelectorAll('#how_card audio')].map(a=>a.getAttribute('src'))") == [vid[0][1]] and not pg.errs, pg.errs[:2]); pg.context.close()
        pg = start(); load(pg, {'app': 'said-how-my', 'plans': [pl[0]], 'imgs': {'video1_u1_a': inj('data:video/mp4;base64,A', 70)}})
        R.check('وتسجيل mp4 يحمل شيفرة: يُرفض', pg.evaluate('[Object.keys(__T.imgs()).length,__T.my().plans.length]') == [0, 1] and not pg.evaluate('window.__PWN||0')); pg.context.close()
        # مذكرة منسوخة من كل نموذج جاهز ثم مستوردة
        pg = start(); N = pg.evaluate('__T.how().length')
        for k in range(N): pg.evaluate('k=>hmNew(k)', k)
        pg.wait_for_timeout(300)
        with pg.expect_download() as d: pg.evaluate('navigator.canShare=undefined;hmExport()')
        f3 = os.path.join(tmp, 'b3.json'); d.value.save_as(f3); pg.context.close(); src3 = json.load(open(f3, encoding='utf-8'))
        pg = start(); msg = load(pg, open(f3, encoding='utf-8').read()); R.check('نسخ من كل النماذج الجاهزة (%d): تصدير ثم استيراد بلا أي نقص' % N, pg.evaluate('__T.my().plans') == src3['plans'] and len(src3['plans']) == N and 'قصصت' not in msg, msg); pg.context.close()
    finally: shutil.rmtree(tmp, ignore_errors=True)

# ---------- 8 ----------
NEG = r'معالج|متعث|ضعيف|ضعف|غير مكتسب|في طور|الدعم|صعوب|نقص'     # لا تصل إلى التلميذ أو وليه
def t_remedy(E, R):
    for theme, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        pg = E.app(theme=theme); fb = lambda: pg.evaluate("fdb.ref('feedback').once('value').then(s=>s.val())")
        pg.evaluate("tfOpen();tfTab('les')"); pg.wait_for_timeout(800)
        key = lambda l: pg.evaluate("l=>{const b=[...document.querySelectorAll('#tfBody tr')].filter(r=>r.innerText.includes('رياضيات')&&r.innerText.includes(l)).map(r=>[...r.querySelectorAll('button')].find(b=>/tfLesSt/.test(b.getAttribute('onclick')||'')))[0];return b.getAttribute('onclick').split(\"'\")[1]}", l)
        def les(l, st):
            k = key(l); pg.evaluate('k=>tfLesSt(k)', k); pg.wait_for_timeout(300)
            for n, v in st.items(): pg.evaluate('([k,n,v])=>tfLesSet(k,n,v)', [k, n, v]); pg.wait_for_timeout(150)
        les('الجمع بالاحتفاظ', {'8': 'مكتسب'})
        c('تلميذ «مكتسب»: لا اقتراح', not pg.query_selector('.rm-box'))
        les('الجمع بالاحتفاظ', {'7': 'غير مكتسب'})
        if not pg.query_selector('.rm-box'): c('تلميذ «غير مكتسب» في الجمع بالاحتفاظ: يظهر الاقتراح', False); pg.context.close(); continue
        pg.click('.rm-box button'); pg.wait_for_timeout(400); t = pg.inner_text('.rm-box')
        c('تلميذ «غير مكتسب» في الجمع بالاحتفاظ: تُقترح ورقة الأسبوع 6 له وحده', 'الأسبوع 6' in t and 'تلميذ وهمي ثان' not in t and len(pg.query_selector_all('.rm-r')) == 1, t)
        pg.click('.rm-see'); pg.wait_for_timeout(400)
        c('المعاينة تعرض الورقة نفسها، ولم يُرسل شيء قبل الموافقة', 'الجمع' in pg.inner_text('#rmOv .ad-wrap') and len(pg.query_selector_all('#rmOv .ad-act')) == 3 and not fb(), fb())
        allv = "fdb.ref('').once('value').then(s=>s.val())"; b0 = pg.evaluate(allv)
        pg.evaluate("()=>{const b=document.getElementById('rmYes');b.click();b.click();tfRmSend('r7_x_m_hw106')}"); pg.wait_for_timeout(600); d = fb() or {}
        v = list((d.get('7') or {}).values())
        c('بعد الموافقة: رسالة واحدة، للتلميذ 7 وحده، ولو ضُغط الزر مرات', list(d) == ['7'] and len(v) == 1, d)
        c('بالحقول الموجودة أصلًا، وبلا أي وصف سلبي', v and set(v[0]) == {'time', 'subject', 'strong', 'work', 'goal'} and not re.search(NEG, json.dumps(v, ensure_ascii=False)), v)
        b1 = pg.evaluate(allv); ch = sorted(k for k in set(b0) | set(b1) if b0.get(k) != b1.get(k))
        c('الإرسال يغيّر feedback وإشعار التلميذ وحدهما، ولا شيء غيرهما في القاعدة', set(ch) <= {'feedback', 'notif'} and 'feedback' in ch and set(b1.get('notif') or {}) <= {'7'}, ch)
        pg.evaluate("document.getElementById('rmOv').remove()"); pg.wait_for_timeout(200)
        c('الورقة تُعلَّم «أُرسل» عند الأستاذ', bool(pg.query_selector('.rm-sent')))
        les('التقويم التشخيصي', {'7': 'في طور الاكتساب'}); pg.wait_for_timeout(200)
        c('درس بلا ورقة: يقولها صراحة ولا يخترع نشاطًا', 'لا توجد في التطبيق ورقة' in pg.inner_text('.rm-box') and not pg.query_selector('.rm-see'), pg.inner_text('.rm-box'))
        # الشبكة
        pg.evaluate("tfTab('grid')"); pg.wait_for_timeout(400); pg.evaluate("tfSub('رياضيات')"); pg.wait_for_timeout(300); pg.evaluate("tfWk('9')"); pg.wait_for_timeout(400)
        for _ in range(3): pg.evaluate("tfCell('8',2)"); pg.wait_for_timeout(250)
        t = pg.inner_text('.rm-box') if pg.query_selector('.rm-box') else ''
        c('الشبكة: ✗ في الهندسة، الأسبوع 9: ورقة عن «منتصف قطعة مستقيم»', 'منتصف قطعة مستقيم' in t and 'الأسبوع 9' in t and pg.query_selector('.rm-see'), t)
        pg.evaluate("tfRmSee('r8_m_rev_w3')"); pg.wait_for_timeout(300); g = pg.inner_text('#rmTxt')
        c('ورقة عنوانها «أسبوع الدعم»: يصل اسمها بلا هذه العبارة', 'مراجعة: القياس والعلاقات' in g and not re.search(NEG, g), g); pg.evaluate("document.getElementById('rmOv').remove()")
        pg.evaluate("tfCell('8',2)"); pg.wait_for_timeout(300); pg.evaluate("tfSub('لغة عربية')"); pg.wait_for_timeout(300); pg.evaluate("tfCell('8',0)"); pg.wait_for_timeout(200); pg.evaluate("tfCell('8',0)"); pg.wait_for_timeout(300)
        c('مادة غير الرياضيات: لا اقتراح', not pg.query_selector('.rm-box'))
        L = pg.evaluate("()=>[...new Set((ADM_PLAN_LOG||[]).concat(ADM_PLAN||[]).filter(x=>x[1]==='رياضيات').map(x=>x[2]))].length")
        c('لا أخطاء عند الأستاذ (دروس الرياضيات في الخطة: %d)' % L, not pg.errs and L > 25, pg.errs[:3]); pg.context.close()
        # ما يراه التلميذ ووليه، ومن لم يُرسَل إليه
        seen = {}
        for who, js in (('s7', "goTo('feedback')"), ('p7', 'pvFb()'), ('s8', "goTo('feedback')"), ('p8', 'pvFb()')):
            pg = E.app(who=who, theme=theme, seed={'feedback': d}); home = pg.inner_text('body'); pg.evaluate(js); pg.wait_for_timeout(700)
            seen[who] = [pg.inner_text('body'), len(pg.query_selector_all('.rm-go')), home, pg.errs]
            if who == 's7':
                if seen[who][1]: pg.click('.rm-go'); pg.wait_for_timeout(600)
                c('التلميذ 7: زر يفتح الورقة نفسها', 'واجب — الرياضيات (الأسبوع 6)' in (pg.inner_text('#mfOv') if pg.query_selector('#mfOv') else '') and len(pg.query_selector_all('#mfOv .ad-act')) == 3 and not pg.errs, pg.errs)
            pg.context.close()
        W = 'الأسبوع 6'
        c('التلميذ 7 ووليه يريان الرسالة، والتلميذ 8 ووليه لا يريانها', W in seen['s7'][0] and W in seen['p7'][0] and W not in seen['s8'][0] and W not in seen['p8'][0], {k: x[0][:200] for k, x in seen.items()})
        msg = [x for k in ('s7', 'p7') for x in seen[k][0].split('\n') if W in x]
        c('ولا كلمة سلبية فيما يصلهما، ولا أخطاء', msg and not re.search(NEG, ' '.join(msg)) and not any(x[3] for x in seen.values()), [msg, [x[3] for x in seen.values()]])

# ---------- 9 ----------
# 151.290: قيم ومفاتيح يكتبها حساب تلميذ أو ولي أو زائر. كل حقل له علامة: إن نُفّذت شيفرته صار window.__H_<العلامة> = 1
KEY_SPOTS = {'loadStudentRecordings': 1, 'recStars': 1, 'loadMyRecordings': 1, 'gradeLoad': 1, 'nbUpRow': 1, 'loadSub': 1, 'pwDecorate': 1, 'vxFbHtml': 1, 'vxFbOpen': 1}
def t_inject(E, R):
    V = lambda n: 'x"><img src=x onerror=__H_%s=1>' % n                                 # قيمة
    K1, K2 = (lambda n: 'k"><img src=x onerror=__H_%s=1>' % n), (lambda n: "k');__H_%s=1;('" % n)   # مفتاحان: الأول يكسر HTML، والثاني يكسر onclick عند الضغط
    now = int(time.time() * 1000); s = E.index
    gd = re.findall(r'getDocument\(\{(.{0,24})', s)
    R.check('كل مواضع فتح PDF الستة بلا eval (isEvalSupported:false)', len(gd) == 6 and s.count('getDocument(') == 6 and all(x.startswith('isEvalSupported:false,') for x in gd), gd)
    bad = [(f, m) for f in KEY_SPOTS for b in func_bodies(s, f) for m in re.findall(r"""on\w+="[^"]{0,60}\\''\+(?:item\.key|x\.k|k|n|u|num)\+'""", b)]
    R.check('لا مفتاح داخل onclick نصًّا في الدوال التسع', all(func_bodies(s, f) for f in KEY_SPOTS) and not bad, bad)
    rec = lambda **k: dict({'type': 'oral', 'title': 'تسجيل', 'time': now, 'duration': 3, 'audio': WAV}, **k)
    sub = lambda **k: dict({'type': 'image/png', 'data': PNG, 'subj': 'math', 'time': now}, **k)
    up = lambda **k: dict({'fname': 'ملف.jpg', 'ftype': 'image/jpeg', 'size': 9, 'time': now}, **k)
    SD = {'student_info': {'7': {'birth': V('birth'), 'phone': V('phone') + '0555 12-34', 'blood': V('blood'), 'father': 'أب وهمي'}, '8': {'birth': '2018-03-04', 'phone': '+213 555 12 34', 'blood': 'O+'}},
          'adm': {'7': {'m_rev_w1': {'lv': V('lv'), 'ten': V('ten')}}, '8': {'m_rev_w1': {'lv': 'أ', 'ten': 9.5, 'mas': 1}}},
          'recordings': {'7': {K1('rec1'): rec(), K2('rec2'): rec(), 'r1': rec(title='سليم'), 'r2': rec(stars=V('stars'))}},
          'submissions': {'7': {K1('sub1'): sub(), K2('sub2'): sub(), K2('sub3'): sub(type='application/pdf'), 'math_ok': sub(), 'math_pdf': sub(type='application/pdf', data='data:text/html,<script>opener.__H_blob=1</script>'),
                                'math_g': sub(grade=V('grade'), gradedAt=now), 'pj': sub(dis=1, proj='p1', self={'y': V('py'), 't': V('pt')}, pg={'m': V('pg')}), 'q_math_z1': {'type': 'mcq', 'autoScore': V('auto'), 'subj': 'math', 'time': now}}},
          'nb_up': {'7': {K1('nb1'): up(), K2('nb2'): up(), 'u1': up(text='جواب سليم'), 'u2': up(fb={'g': V('fbg'), 'text': 'x', 'time': V('fbt') + "');__H_fbt2=1;('"}, ref='z', title='مقيَّم'),
                          'u3': up(proj='p1', self={'y': V('sy'), 't': V('st'), 'c': [1]}, pg={'m': V('pm'), 'y': [1]})}},
          'resets': {K1('rs1'): {'n': 'خبيث', 't': now}, K2('rs2'): {'n': 'خبيث', 't': now}, 'ولي وهمي': {'n': 'ولي وهمي', 't': now}},
          'login': {'p_ولي وهمي': {'n': '7'}, 'p_' + K2('rs2'): {'n': '7'}},
          'lesson_done': {'7': {'L1_q': {'0': {'s': V('qs'), 'n': V('qn'), 'l': 1, 't': now}}}}, 'tlib': {'L1': {'title': 'درس', 'cat': 'todayact', 'qzr': {'stat': 'pub'}}},
          'quizzes': {'math': {'z1': {'title': 'تدريب', 'mcq': [{'q': '؟', 'o': ['أ', 'ب'], 'c': 0}], 'time': now}}}, 'settings': {'proj': {'on': {'p1': {'m': 'solo', 't': 1}}}},
          'clip_log': {'7': {K1('cl1'): {'ok': 1, 'n': 1}, 'c1': {'ok': V('cok'), 'n': V('cn')}}}, 'rv_log': {'7': {'g': V('rg'), 'c': V('rc'), 'm': {}, 'p': {'a': {'s': 'math', 'gm': 1, 'sc': 1}}}},
          'dstreak': {'7': {'c': 2, 'l': '2026-1-' + V('dl')}}, 'requests': {'7': {'status': 'pending'}, K2('rq'): {'status': 'pending'}}, 'chats': {K1('ch'): {'p': {'a': {'from': 'parent', 'type': 'text', 'text': 'x', 'time': 9}}}, '7': {'p': {'a': {'from': 'parent', 'type': 'text', 'text': 'x', 'time': 9}}}},
          'absence_notices': {K2('ab'): {time.strftime('%Y-%m-%d'): 1}}, 'notif': {'7': {'sub': now, 'nbu': now}}}
    HIT = "Object.keys(window).filter(k=>k.indexOf('__H_')===0).map(k=>{delete window[k];return k.slice(4)}).sort()"   # تُمحى بعد القراءة: كل شاشة تُحاسَب وحدها
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        pg = E.app(theme=th, seed=SD); db = lambda p: pg.evaluate("p=>fdb.ref(p).once('value').then(s=>s.val())", p)
        pops = []; pg.context.on('page', lambda x: pops.append(x))
        def go(js, w=700): pg.at = js[:40]; pg.evaluate(js); pg.wait_for_timeout(w)
        def press(sel):   # يضغط كل زر يحمل شيفرة: المفتاح الذي يكسر onclick لا يعمل إلا بالضغط
            pg.evaluate("s=>[...document.querySelectorAll(s+' [onclick]')].filter(b=>b.outerHTML.includes('__H_')).forEach(b=>{try{b.click()}catch(e){}})", sel); pg.wait_for_timeout(500)
        new = lambda: pg.evaluate(HIT)
        shut = "(()=>{const o=document.getElementById('mfOv');if(o)o.remove()})()"
        # 1) معلومات التلميذ
        go("goTo('viewPersonalInfo');viewStudentInfo('7')"); h = pg.evaluate("(a=>a&&a.getAttribute('href'))(document.querySelector('#infoDisplay a'))"); x = new()
        go("viewStudentInfo('8')"); t = pg.inner_text('#infoDisplay'); h8 = pg.evaluate("(a=>a&&a.getAttribute('href'))(document.querySelector('#infoDisplay a'))")
        c('معلومات التلميذ: الميلاد والهاتف والدم لا تُنفَّذ، ورابط الهاتف أرقام و+ فقط', not x and re.fullmatch(r'tel:[0-9+]*', h or '') and h8 == 'tel:+2135551234' and '2018-03-04' in t and 'O+' in t, [x, h, h8])
        # 2) نتائج «أدمج مكتسباتي»
        go('admOpen();admRes()'); x = new(); c('نتائج «أدمج مكتسباتي»: لا يُنفَّذ شيء، والنتيجة السليمة ظاهرة', not x and 'أ · 9.5' in pg.inner_text('#mfOv'), x); pg.evaluate(shut)
        # 3) التسجيلات
        go("goTo('listenRecordings');loadStudentRecordings('7')"); press('#listenList'); x = new(); n = len(pg.query_selector_all('#listenList audio'))
        go("loadStudentRecordings('7')"); pg.evaluate("document.querySelectorAll('#listenList .recording-item')[0].querySelectorAll('[onclick*=recRate]')[2].click()"); pg.wait_for_timeout(400)
        c('التسجيلات: لا يُنفَّذ شيء، والسليمان ظاهران، والنجوم تُحفظ', not x and n == 2 and 3 in [(v or {}).get('stars') for v in (db('recordings/7') or {}).values()], [x, n])
        # 4) شاشة التقييم
        go("goTo('grading');gradeLoad()", 900); press('#gradeList'); a = pg.evaluate("[...document.querySelectorAll('#gradeList [onclick*=vxFbOpen]')].length"); m = pg.evaluate("document.querySelectorAll('#gradeList [onclick*=gradeSave]').length"); x = new()
        pg.evaluate("()=>{const b=[...document.querySelectorAll('#gradeList .ai-b')].find(e=>e.querySelector('img'));b.querySelector('[id^=g_]').value='8';b.querySelector('[onclick*=gradeSave]').click()}"); pg.wait_for_timeout(500); g = db('submissions/7/math_ok/grade')
        c('شاشة التقييم (الحلول والملفات): لا يُنفَّذ شيء، والسليم ظاهر، والعلامة تُحفظ', not x and a == 2 and m == 2 and g == 8, [x, a, m, g])
        pg.evaluate("()=>{const o=document.getElementById('mfOv');if(o)o.remove();[...document.querySelectorAll('#gradeList .mf-row')].find(r=>r.innerText.includes('جواب سليم')).querySelector('[onclick*=vxFbOpen]').click()}"); pg.wait_for_timeout(400)
        ok = 'جواب سليم' in pg.inner_text('#mfOv'); pg.fill('#vx_t', 'أحسنت'); pg.evaluate("document.querySelector('#mfOv [onclick*=vxFbSend]').click()"); pg.wait_for_timeout(500); x = new()
        c('تقييم ملف التلميذ: يفتح ويُحفظ، ولا يُنفَّذ شيء', ok and not x and (db('nb_fb/7/u1') or {}).get('text') == 'أحسنت', [ok, x]); pg.evaluate(shut)
        go("vxFbOpen('7','u2')", 300); x = new(); c('علامة محفوظة في ملف التلميذ لا تُنفَّذ', not x, x); pg.evaluate(shut)
        # 5) ملف يدّعي أنه PDF وهو صفحة HTML
        go("goTo('grading');gradeLoad()", 900); pg.evaluate("[...document.querySelectorAll('#gradeList [onclick*=openPdf]')].find(b=>!b.outerHTML.includes('__H_')).click()"); pg.wait_for_timeout(1500); x = new()
        c('ملف «PDF» محتواه صفحة HTML: لا تعمل شيفرته', pops and not x, [x, len(pops)]); [q.close() for q in pops]
        # 6) الوارد
        go('inboxOpen()', 500); n = 0
        for ch in ('sub', 'nbu'):
            pg.evaluate("ch=>document.querySelector('#mfOv [data-ib=toggle][data-ch='+ch+']').click()", ch); pg.wait_for_timeout(500); press('#ibpanel'); n += len(pg.query_selector_all('#ibpanel [data-ib=gsave], #ibpanel [data-ib=ndis]'))
        x = new(); c('الوارد (الحلول والملفات): لا يُنفَّذ شيء، والسليم ظاهر', not x and n >= 2, [x, n]); pg.evaluate(shut)
        # 7) طلبات كلمة السر
        pg.evaluate("window.__TMP=[];window.pwTemp=function(n,k){__TMP.push([n,k])};0"); go("goTo('invites')", 1800); t = pg.inner_text('#pwReq') if pg.query_selector('#pwReq') else ''
        pg.evaluate("[...document.querySelectorAll('#pwReq [onclick*=pwTemp]')].forEach(b=>b.click())"); pg.wait_for_timeout(200); tm = pg.evaluate('__TMP'); press('#pwReq'); pg.evaluate("(b=>b&&b.click())(document.querySelector('#pwReq [onclick*=pwDrop]'))"); pg.wait_for_timeout(500); x = new(); left = db('resets') or {}
        c('طلبات «نسيت كلمة السر»: لا يُنفَّذ شيء، والاسم العربي ظاهر ويُقبل ويُتجاهل', not x and '(1)' in t and tm == [['7', 'ولي وهمي']] and 'ولي وهمي' not in left, [x, t[:120], tm, list(left)])
        # 8) مواضع أخرى من النوع نفسه
        for n, js in (('نتائج التدريب', "pubQuizzes();setTimeout(()=>pubQuizRes('math','z1'),300)"), ('نتائج الكويز', "qzRes('L1')"), ('تسليمات المشاريع', "pjOpen();setTimeout(()=>document.querySelector('[data-pjt=subs]').click(),300)"), ('تقييم المشروع', "document.querySelector('[data-pjev]').click()"),
                      ('جدول التلاميذ', "goTo('students')"), ('تشخيص الاستعداد', 'rvDiag()'), ('سلسلة التلاميذ', 'stkOpen()'), ('طلبات الدخول القديمة', "goTo('students');loadStudentsList()"),
                      ('قائمة المحادثات', "goTo('studentsList')"), ('إخطارات الغياب', 'ntAbsToday()')):
            try: go(js, 1000)
            except Exception as e: c(n + ': تُفتح', False, str(e)[:200]); continue
            sel = '#mfOv' if pg.query_selector('#mfOv') else '.screen.active'
            press(sel)
            x = new(); c(n + ': لا يُنفَّذ شيء', not x, x)
            if n != 'تسليمات المشاريع': pg.evaluate(shut)
        go("goTo('vclip')", 500); pg.evaluate("()=>{if(!document.getElementById('vc_body')){const d=document.createElement('div');d.id='vc_body';document.body.appendChild(d)}clResults()}"); pg.wait_for_timeout(500); x = new(); c('نتائج «جرّب»: لا يُنفَّذ شيء', not x, x)
        go("tfOpen();tfTab('prj')", 900); go("tfPjV('prj');tfPj('p1')", 700); x = new(); c('ملف الأستاذ، المشاريع: لا يُنفَّذ شيء، والتسليم ظاهر', not x and '✓ 1 صور' in pg.inner_text('#tfBody'), x)
        c('لا أخطاء عند الأستاذ', not pg.errs, pg.errs[:4]); pg.context.close()
        # الولي والتلميذ
        pg = E.app(who='p7', theme=th, seed=SD); go("goTo('parent-home')", 900); go('pvDone()', 700); pg.evaluate("[...document.querySelectorAll('#mfOv .vbody [onclick*=aiSpeakRaw]')].forEach(b=>{try{b.click()}catch(e){}})"); pg.wait_for_timeout(200); d = 'ما سلّمه' in pg.inner_text('body') or bool(pg.query_selector('#mfOv')); go('rvPar()', 600)
        x = new(); c('الولي: علامات ابنه وتقييماته وتدريبه لا تُنفَّذ', d and not x and not pg.errs, [x, pg.errs[:3]]); pg.context.close()
        pg = E.app(who='s7', theme=th, seed=SD); go("goTo('recorder');loadMyRecordings()", 700); press('#recordingsList'); n = len(pg.query_selector_all('#recordingsList audio'))
        x = new(); c('التلميذ: تسجيلاته لا تُنفَّذ، والسليمان ظاهران', not x and n == 2 and not pg.errs, [x, n, pg.errs[:3]]); pg.context.close()

# ---------- 10 ----------
STRIP = lambda t: re.sub('[\u064b-\u0652\u0640]', '', t)
def unvowelled(t):   # كلمة عربية من ثلاثة أحرف فأكثر وليس فيها إلا حركة أو لا شيء = غير مشكولة
    return [w for w in re.findall('[\u0621-\u0652]+', t) if len(STRIP(w)) >= 3 and len(re.findall('[\u064b-\u0652]', w)) < 2]

def t_family(E, R):
    s = E.index; m = re.search(r'var TIP=\{(.*?)\};', s); tip = dict(re.findall(r"(\w+):'([^']+)'", m.group(1))) if m else {}
    blk = (re.search(r'<script id="v291js">(.*?)</script>', s, re.S) or [None, ''])[1].replace('(window.__ERRS=window.__ERRS||[]).push', '')   # سجل الأخطاء المحلي ليس كتابة
    R.check('الشيفرة للعرض فقط: لا قاعدة بيانات ولا شبكة ولا حفظ في الهاتف', blk and not re.search(r'fdb|\.ref\(|\.(set|update|push|remove|transaction)\(|firebase|fetch\(|localStorage|sendBeacon|XMLHttp', blk))
    R.check('«أين يقف ابني»: العنوان «نشاط يفيد ابنك»، ولا أثر للقديم', '💡 نشاط يفيد ابنك (' in s and 'نشاط هذا الأسبوع في البيت' not in s)
    NOW = '2026-12-02T09:00:00Z'                                             # أربعاء عادي
    hol = lambda *D: {'events': {'h%d' % i: {'title': 'عطلة وهمية', 'date': d, 'type': 'holiday', 'time': 1} for i, d in enumerate(D)}}
    SHOW = "()=>{const b=document.getElementById('famTaskBox');return b&&b.getClientRects().length?b.innerText:''}"
    SNAP = "()=>fdb.ref().once('value').then(s=>JSON.stringify(s.val()))"
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        pg = E.app(who='p7', theme=th, now=NOW); t = pg.evaluate(SHOW)
        c('البطاقة ظاهرة في صفحة الولي فور الدخول، وفيها المهمة و«خمس دقائق»', 'المهمة الأسرية' in STRIP(t) and 'خمس دقائق تكفي' in STRIP(t), t)
        if not t: pg.context.close(); continue
        c('كل كلماتها مشكولة، ولا «قسمي»', not unvowelled(t) and 'قسمي' not in STRIP(t), unvowelled(t))
        c('بلا حقل ولا زر ولا رابط', pg.evaluate("!document.querySelector('#famTaskBox :is(input,textarea,select,button,a,[onclick],[contenteditable])')"))
        L = pg.evaluate("[...Array(11).keys()].map(i=>famTaskOf(new Date(2026,8,20+7*i,0,5)))"); keys = [x[0] for x in L]
        c('خمس مواد تتناوب أسبوعيًا ثم تتكرر', len(set(keys[:5])) == 5 and keys[5:10] == keys[:5] and keys[10] == keys[0], keys)
        c('النصوص هي نصوص التطبيق نفسها حرفًا بحرف (بعد نزع التشكيل)، وكلها مشكولة', len(tip) == 5 and all(STRIP(x[4]).lstrip('ا') == STRIP(tip.get(x[0], '')).lstrip('ا') and not unvowelled(x[2] + ' ' + x[4]) for x in L[:5]), [(x[0], STRIP(x[4]), tip.get(x[0])) for x in L[:5]])
        W = pg.evaluate("[[2026,9,3,23,55],[2026,9,4,0,5],[2026,9,10,23,55],[2026,8,19,12,0]].map(a=>(famTaskOf(new Date(...a))||[null])[0])")
        c('تتبدّل ليلة الأحد لا قبلها، ولا تظهر قبل 20-09-2026', W[0] != W[1] and W[1] == W[2] and W[3] is None, W)
        d0 = pg.evaluate(SNAP); pg.evaluate("goTo('chat')"); pg.wait_for_timeout(300); pg.evaluate("goTo('parent-home')"); pg.wait_for_timeout(600); pg.evaluate("document.querySelector('#famTaskBox .ft').click()"); pg.wait_for_timeout(300)
        c('بعد الرجوع إلى الصفحة: بطاقة واحدة، ولا كتابة في القاعدة', len(pg.query_selector_all('#famTaskBox .ft')) == 1 and pg.evaluate(SHOW) == t and pg.evaluate(SNAP) == d0 and d0)
        o = pg.evaluate("()=>{const r=document.querySelector('#famTaskBox .ft').getBoundingClientRect();return [r.left,r.right,innerWidth,document.documentElement.scrollWidth]}")
        c('داخل عرض الشاشة، ولا أخطاء', o[0] >= 0 and o[1] <= o[2] and o[3] <= o[2] and not pg.errs, [o, pg.errs[:3]]); pg.context.close()
        # 151.295 (قرار الأستاذ): البطاقة ظاهرة في العطل. لا تُخفى إلا قبل الأسبوع الأول وبعد نهاية السنة. نهاية السنة: من نهاية الفصل الثالث في التطبيق. كل التواريخ هنا وهمية
        H = ('2026-12-02', '2026-12-03', '2026-12-06'); end = (re.search(r"'الفصل الثالث','(\d{4}-\d\d-\d\d)'", s) or [0, ''])[1]; nxt = time.strftime('%Y-%m-%d', time.gmtime(time.mktime(time.strptime(end, '%Y-%m-%d')) + 36 * 3600))
        for n, day, seed, want in (('يوم عطلة مسجّل: البطاقة ظاهرة', '2026-12-02', hol(*H), 1), ('الجمعة بين يومي عطلة: البطاقة ظاهرة', '2026-12-04', hol(*H), 1), ('السبت بين يومي عطلة: البطاقة ظاهرة', '2026-12-05', hol(*H), 1),
                                   ('أول يوم بعد العطلة: البطاقة ظاهرة', '2026-12-07', hol(*H), 1), ('جمعة بعد خميس عطلة والأحد دراسة: البطاقة ظاهرة', '2026-12-04', hol('2026-12-03'), 1),
                                   ('امتحان في التقويم ليس عطلة: البطاقة ظاهرة', '2026-12-02', {'events': {'e': {'title': 'امتحان وهمي', 'date': '2026-12-02', 'type': 'exam', 'time': 1}}}, 1),
                                   ('آخر يوم في الفصل الثالث، وهو عطلة مسجّلة: البطاقة ظاهرة', end, hol(end), 1), ('بعد نهاية الفصل الثالث: لا بطاقة', nxt, {}, 0),
                                   ('قبل الأسبوع الأول (19-09-2026): لا بطاقة', '2026-09-19', {}, 0), ('أول يوم في الأسبوع الأول: البطاقة ظاهرة', '2026-09-20', {}, 1)):
            pg = E.app(who='p7', theme=th, now=day + 'T09:00:00Z', seed=seed); x = pg.evaluate(SHOW); home = pg.evaluate("()=>!!document.querySelector('#screen-parent-home.active #pvTiles>*')")
            c(n, home and bool(x) == bool(want) and not pg.errs, [day, x, pg.errs[:3]]); pg.context.close()
        # معاينة الأستاذ
        for n, seed, day, want in (('معاينة الأستاذ «كما يراه الولي»: البطاقة نفسها، ولا كتابة في القاعدة', {}, NOW, ''), ('معاينة الأستاذ في العطلة: البطاقة نفسها', hol(*H), NOW, ''),
                                   ('معاينة الأستاذ بعد نهاية السنة: السبب «انتهت السنة الدراسية»', {}, nxt + 'T09:00:00Z', 'انتهت السنة الدراسية'), ('معاينة الأستاذ قبل الأسبوع الأول: السبب «لم تبدأ السنة الدراسية بعد»', {}, '2026-09-19T09:00:00Z', 'لم تبدأ السنة الدراسية بعد')):
            pg = E.app(theme=th, now=day, seed=seed); d0 = pg.evaluate(SNAP); x = ''
            pg.evaluate('parPreview()'); pg.wait_for_timeout(300); b = pg.query_selector('#mfOv [onclick*=pvFam]')
            if b: b.click(); pg.wait_for_timeout(500); x = pg.evaluate("()=>(document.querySelector('#mfOv .ft')||{}).innerText||''"); why = pg.inner_text('#mfOv .vbody')
            c(n, bool(b) and ((not x and want in why and 'عطلة' not in why) if want else x.split() == t.split()) and pg.evaluate(SNAP) == d0 and pg.evaluate('CURRENT_USER_TYPE+(window.__PV_AS||"")') == 'teacher' and not pg.errs, ['الزر موجود' if b else 'لا زر', x, pg.errs[:3]]); pg.context.close()
        for who, n in (('s7', 'التلميذ'), ('t', 'الأستاذ')):
            pg = E.app(who=who, theme=th, now=NOW); x = pg.evaluate("()=>[(document.getElementById('famTaskBox')||{}).innerHTML,document.querySelector('.screen.active').innerText]")
            c('لا تظهر عند ' + n, x[0] == '' and 'المهمة الأسرية' not in STRIP(x[1]) and not pg.errs, [x[0], pg.errs[:3]]); pg.context.close()

# ---------- 11 ----------
def t_usage(E, R):
    s = E.index; blk = (re.search(r'<script id="v292js">(.*?)</script>', s, re.S) or [None, ''])[1]
    R.check('شيفرة العدّاد بلا قاعدة بيانات ولا وسيط ولا شبكة', blk and not re.search(r'fdb|firebase|\.ref\(|fetch|XMLHttp|sendBeacon|WebSocket|pushCall|https?:', blk))
    R.check('مفتاح التخزين «use_cnt» لا يذكره أي موضع آخر في التطبيق', blk and s.count('use_cnt') == blk.count('use_cnt') == 1, s.count('use_cnt'))
    HIDE = "()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden}"
    GET = "()=>localStorage.getItem('use_cnt')"; SNAP = "()=>fdb.ref().once('value').then(s=>JSON.stringify(s.val()))"
    SPY = "window.__W=0;const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k){if(k==='use_cnt')window.__W++;return o.apply(this,arguments)}"
    CNT = "k=>((JSON.parse(localStorage.getItem('use_cnt')||'{}').c||{})[k]||[0])[0]"
    SHUT = "()=>{const o=document.getElementById('mfOv');if(o)o.remove();const m=document.getElementById('moreSheet');if(m)m.remove();window.__OVS=[]}"
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        pg = E.app(theme=th); pg.wait_for_timeout(1500); w = pg.wait_for_timeout; ev = pg.evaluate
        def more(sel):   # يفتح «المزيد» ويضغط زرًا كما يفعل الأستاذ
            ev(SHUT); ev("openMore('teacher')"); b = pg.query_selector('#moreSheet ' + sel); b and ev('b=>b.click()', b); w(150); return bool(b)
        has = more('[onclick="usOpen()"]'); t = pg.inner_text('#mfOv') if pg.query_selector('#mfOv') else ''
        c('«عدّاد الاستعمال» في «المزيد» ويفتح شاشته', has and 'عدّاد الاستعمال' in t and 'لا يُرسل إلى أي مكان' in t and 'قسمي' not in t, t[:80])
        if not has: pg.context.close(); continue
        ev(SHUT); ev("()=>{%s}" % SPY)
        # كل أزرار «المزيد» الظاهرة: كل ضغطة تُحسب مرة واحدة باسمها
        n = ev("()=>{openMore('teacher');const r=document.querySelectorAll('#moreSheet .menu-btn:not([data-old])').length;document.getElementById('moreSheet').remove();return r}"); bad = []
        for k in range(n):
            ev(SHUT); ev(HIDE); a = ev(GET); ev("()=>{window.CUR_SCREEN='teacher-home';openMore('teacher')}")
            lab = ev("k=>{const b=document.querySelectorAll('#moreSheet .menu-btn:not([data-old])')[k],l=b.textContent.trim();b.click();return [l,b.getAttribute('onclick')]}", k); w(60); ev(HIDE); z = ev(GET)
            f = lambda j: sum(v[0] for v in json.loads(j or '{"c":{}}')['c'].values())
            if f(z) - f(a) != (0 if 'usOpen' in lab[1] else 1): bad.append([lab, f(z) - f(a)])
        c('كل زر في «المزيد» (%d) يُحسب مرة واحدة' % n, n > 50 and not bad, bad[:4])
        # عدد صحيح، وبلا كتابة عند كل ضغطة
        ev(SHUT); ev("goTo('teacher-home')"); ev(HIDE); x0 = [ev(CNT, 'dnOpen'), ev(CNT, 'goTo:events')]; ev('window.__W=0')
        for _ in range(3): more('[onclick="dnOpen()"]')
        for _ in range(2): ev(SHUT); ev("goTo('events')"); ev("goTo('events')"); ev("goTo('teacher-home')")
        w0 = ev('__W'); ev(HIDE); w1 = ev('__W'); x1 = [ev(CNT, 'dnOpen'), ev(CNT, 'goTo:events')]
        c('ثلاث فتحات للكراس واثنتان للمناسبات: العدد صحيح، وإعادة رسم الشاشة لا تُحسب', [x1[0] - x0[0], x1[1] - x0[1]] == [3, 2], [x0, x1])
        c('لا كتابة عند الضغط: 0 أثناء خمس فتحات، ثم كتابة واحدة عند إخفاء التطبيق', w0 == 0 and w1 == 1, [w0, w1])
        # لا أسماء ولا أرقام ولا محتوى
        ev(SHUT); ev("()=>{const d=document.createElement('div');d.innerHTML='<button onclick=\"viewStudentInfo(\\'7\\')\">تلميذ وهمي</button>';document.body.appendChild(d);d.firstChild.click();d.remove()}"); ev(HIDE); v = json.loads(ev(GET))
        ok = set(v) == {'since', 'c'} and all(re.fullmatch(r'[A-Za-z]\w*(:[A-Za-z][\w-]*)?', k) and len(q) == 2 and isinstance(q[0], int) and re.fullmatch(r'\d{4}-\d\d-\d\d', q[1]) for k, q in v['c'].items())
        c('المحفوظ: اسم الشاشة والعدد والتاريخ فقط، ولا اسم تلميذ ولا رقمه', ok and 'وهمي' not in json.dumps(v, ensure_ascii=False) and not any('Student' in k and ':' in k and k[0] == 'v' for k in v['c']), list(v['c'])[:6])
        # لا شيء على الشبكة ولا في القاعدة
        ev(SHUT); reqs = []; pg.on('request', lambda r: reqs.append(r.url)); d0 = ev(SNAP); q = ev(CNT, 'dnOpen')
        ev("()=>{const b=document.createElement('button');b.setAttribute('onclick','0&&dnOpen()');document.body.appendChild(b);b.click();b.remove()}")   # فتح واحد ينتظر الحفظ
        ev("usOpen()"); w(500); ev(HIDE); rq0 = ev(CNT, 'dnOpen') == q + 1; d1 = ev(SNAP); rq = list(reqs)
        c('فتح الشاشة والحفظ: لا طلب شبكة، ولا كتابة في القاعدة', rq0 and not rq and d0 == d1 and 'use_cnt' not in d1, [rq0, rq[:3]])
        L = ev("()=>[...document.querySelectorAll('.us-r span')].map(e=>parseInt(e.textContent))")
        c('القائمة مرتبة من الأكثر إلى الأقل، وفيها ما لم يُفتح بعد', len(L) > 40 and L == sorted(L, reverse=True) and ev("document.querySelectorAll('.us-n span').length") > 0, L[:6])
        o = ev("()=>[...document.querySelectorAll('.us-w *')].every(e=>{const r=e.getBoundingClientRect();return !r.width||(r.left>=-1&&r.right<=innerWidth+1)})"); c('لا شيء يخرج من عرض الشاشة', o)
        pg.emulate_media(media='print'); pr = ev("getComputedStyle(document.querySelector('.us-w')).display"); pg.emulate_media(media='screen'); c('لا تُطبع: الشاشة مخفية عند الطباعة', pr == 'none', pr)
        # التصدير
        ev(SHUT); ev("howOpen()"); w(500); ev("hmNew(-1)"); w(300)
        with pg.expect_download() as d: ev('navigator.canShare=undefined;hmExport()')
        a = open(d.value.path(), encoding='utf-8').read(); ev(SHUT)
        with pg.expect_download() as d: ev('backupAll();0')
        b = open(d.value.path(), encoding='utf-8').read()
        c('لا يدخل في نسخة «مذكرتي» ولا في النسخة الاحتياطية', len(a) > 50 and len(b) > 50 and not any(k in f for f in (a, b) for k in ('use_cnt', 'goTo:', 'tfTab:')), [len(a), len(b)])
        # يبقى بعد إعادة الفتح، ثم التصفير
        ev(HIDE); v0 = ev(GET); pg.reload(); pg.wait_for_function("typeof CURRENT_USER_TYPE==='string'&&CURRENT_USER_TYPE==='teacher'"); w(1800); c('يبقى بعد إغلاق التطبيق وفتحه', ev(GET) == v0)
        ev('usOpen()'); ev("document.querySelector('.us-w [onclick*=usReset]').click()"); c('«تصفير» يسأل أولًا، والإلغاء لا يمحو شيئًا', ev(GET) == v0)
        ev("window.confirm=()=>true;document.querySelector('.us-w [onclick*=usReset]').click()"); v = json.loads(ev(GET)); t = pg.inner_text('.us-w')
        c('التصفير بعد التأكيد يمحو كل الأرقام، والشاشة تتحدّث', v['c'] == {} and v['since'] == ev("todayStr()") and not pg.query_selector('.us-r') and 'لا شيء بعد' in t, t[:80])
        if th == 'light': more('[onclick="dnOpen()"]'); w(21000); c('يُحفظ وحده بعد 20 ثانية دون إخفاء التطبيق', ev(CNT, 'dnOpen') == 1)
        c('لا أخطاء', not pg.errs and not ev('(window.__ERRS||[]).length'), pg.errs[:3]); pg.context.close()
        for who, role, nm in (('s7', 'student', 'التلميذ'), ('p7', 'parent', 'الولي')):
            pg = E.app(who=who, theme=th); ev = pg.evaluate; OLD = '{"since":"2026-12-01","c":{"dnOpen":[4,"2026-12-02"]}}'; r = []
            for old in (None, OLD):   # هاتف جديد، ثم هاتف فيه عدّاد أستاذ
                if old: ev("o=>localStorage.setItem('use_cnt',o)", old)
                for i in ('events', 'schedule', 'honor', role + '-home'): ev('i=>goTo(i)', i); pg.wait_for_timeout(80)
                ev("()=>{const d=document.createElement('div');d.innerHTML='<button onclick=\"dnOpen&&0\"></button><button onclick=\"void(0)||(function(){})(dnOpen)\"></button><button onclick=\"if(0)dnOpen()\"></button>';document.body.appendChild(d);[...d.children].forEach(b=>b.click());d.remove()}")
                ev(HIDE); r.append(ev(GET) == old)
            m = ev("r=>{openMore(r);const x=document.getElementById('moreSheet'),y=x?x.innerText:'';if(x)x.remove();return y}", role); ev('usOpen()'); u = ev("!document.querySelector('.us-w')")
            c('%s: لا عدّ، ولا زر في «المزيد»، ولا تفتح الشاشة' % nm, all(r) and 'عدّاد' not in m and u and not pg.errs, [r, u, pg.errs[:2]]); pg.context.close()

# ---------- 12 ----------
def t_range(E, R):
    HOL = "()=>fdb.ref('events').once('value').then(s=>{const v=s.val()||{};return Object.keys(v).map(k=>[k,v[k]]).sort((a,b)=>a[1].date<b[1].date?-1:1)})"
    SNAP = "()=>fdb.ref().once('value').then(s=>{const v=s.val();delete v.events;return JSON.stringify(v)})"
    BASE = {'e1': {'title': 'حدث وهمي', 'date': '2026-12-20', 'type': 'other', 'time': 1}, 'x1': {'title': 'امتحان وهمي', 'date': '2026-12-29', 'type': 'exam', 'time': 1},
            'h1': {'title': 'عطلة قديمة', 'date': '2026-12-28', 'type': 'holiday', 'time': 1}}
    R.check('الخيار موجود في «تقويم المناسبات»', 'id="evRange"' in E.index and 'evRangeSave=' in E.index)
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        pg = E.app(theme=th, now='2026-12-23T10:00:00Z', seed={'events': BASE}); ev = pg.evaluate; w = pg.wait_for_timeout
        ev("goTo('events')"); w(500); d = pg.query_selector('#evRange'); vis = bool(d) and ev("document.getElementById('evRange').getClientRects().length")
        c('ظاهر للأستاذ في شاشة المناسبات، ونصه عام', vis and 'عطلة من تاريخ إلى تاريخ' in d.inner_text() and 'قسمي' not in d.inner_text())
        if not vis: pg.context.close(); continue
        pg.click('#evRange summary'); n0 = ev(HOL); s0 = ev(SNAP)
        def day(sel, iso):   # كما يفعل الأستاذ: يفتح منتقي التاريخ وينتقل بين الأشهر ويضغط اليوم
            pg.click(sel)
            for _ in range(30):
                if pg.query_selector('#dpOv [onclick="dpPick(\'%s\')"]' % iso): break
                cur = ev("(document.querySelector('#dpOv .dp-d').getAttribute('onclick').match(/\\d{4}-\\d\\d/)||[''])[0]"); ev('k=>dpNav(k)', 1 if iso[:7] > cur else -1)
            pg.click('#dpOv [onclick="dpPick(\'%s\')"]' % iso); w(80)
        def pre(t, a, b): pg.fill('#evr_title', t); day('#evr_from', a); day('#evr_to', b); pg.click('#evRange [onclick="evRangePreview()"]'); w(250); return pg.inner_text('#evr_out')
        same = lambda: ev(HOL) == n0
        # المرفوض
        pg.click('#evRange [onclick="evRangePreview()"]'); w(150); t = pg.inner_text('#evr_out'); c('بلا عنوان: يُرفض برسالة', 'اكتب عنوان العطلة' in t and same(), t)
        t = pre('عطلة وهمية', '2027-01-07', '2026-12-24'); c('مدى معكوس (النهاية قبل البداية): يُرفض، ولا زر حفظ', 'قبل تاريخ البداية' in t and not pg.query_selector('#evr_ok') and same(), t)
        t = pre('عطلة وهمية', '2026-12-01', '2027-01-01'); c('32 يومًا: يُرفض، والرسالة تذكر الحد 31', 'الحد الأعلى 31' in t and not pg.query_selector('#evr_ok') and same(), t)
        g = ev("['2026-12-01','2026-12-31','2027-01-01'].map((b,i)=>[evRangeDays('2026-12-01',b,{}).err||'',(evRangeDays('2026-12-01',b,{}).add||[]).length])"); c('31 يومًا بالضبط: يُقبل', g[1][0] == '' and g[1][1] == 23 and g[2][0], g)
        t = pre('عطلة وهمية', '2027-01-01', '2027-01-02'); c('جمعة وسبت وحدهما: لا شيء للحفظ', 'لا شيء للحفظ' in t and not pg.query_selector('#evr_ok') and same(), t)
        # المعاينة: عبر نهاية شهر وسنة، مع يوم مسجّل ويوم فيه امتحان
        t = pre('عطلة <b>وهمية</b>', '2026-12-24', '2027-01-07'); L = ev("[...document.querySelectorAll('#evr_out li')].map(e=>e.textContent)")
        want = ['2026-12-24', '2026-12-27', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-03', '2027-01-04', '2027-01-05', '2027-01-06', '2027-01-07']
        c('المعاينة عبر نهاية الشهر والسنة: 10 أيام بأسمائها وتواريخها، ولم يُحفظ شيء بعد', len(L) == 10 and 'الخميس 24-12-2026' in L[0] and 'الأحد 03-01-2027' in L[5] and 'سيُحفظ 10 أيام' in t and same(), [L, t[:90]])
        c('المعاينة تذكر الجمعة والسبت (4) واليوم المسجّل من قبل، والعنوان نص لا وسم', '(4 أيام)' in t and 'الاثنين 28-12-2026' in t and '<b>وهمية</b>' in t, t[-260:])
        day('#evr_to', '2027-01-06'); c('تغيير التاريخ بعد المعاينة يلغيها', not pg.query_selector('#evr_ok') and pg.inner_text('#evr_out').strip() == '')
        ev('evRangeSave()'); w(200); c('لا حفظ بلا معاينة', same())
        pre('عطلة وهمية', '2026-12-24', '2027-01-07'); pg.click('#evRange [onclick="evRangeReset()"].btn, #evr_out [onclick="evRangeReset()"]'); w(100); c('«إلغاء» لا يحفظ شيئًا', same() and not pg.query_selector('#evr_ok'))
        # الحفظ بضغطة، ولو ضُغط الزر مرتين
        pre('عطلة وهمية', '2026-12-24', '2027-01-07'); ev("()=>{const b=document.getElementById('evr_ok');b.click();b.click();evRangeSave()}"); w(500); al = ev(HOL); new = [v for k, v in al if k not in BASE]
        c('التأكيد يحفظ الأيام العشرة كلها مرة واحدة', [v['date'] for v in new] == want, [v['date'] for v in new])
        ev("()=>{document.getElementById('event_title').value='يوم واحد';document.getElementById('event_date').value='2027-02-10';document.getElementById('event_type').value='holiday';window.alert=()=>{};saveEvent()}"); w(400); one = [v for k, v in ev(HOL) if v['date'] == '2027-02-10']
        ty = lambda v: sorted((k, type(x).__name__) for k, x in v.items())
        c('الصيغة نفسها التي يحفظها زر المناسبة الواحدة: title وdate وtype وtime', len(one) == 1 and all(ty(v) == ty(one[0]) and v['type'] == 'holiday' and v['title'] == 'عطلة وهمية' for v in new), [new[:1], one])
        c('المناسبات السابقة لم تتغير، ولا شيء آخر في القاعدة', all(dict(al)[k] == BASE[k] for k in BASE) and ev(SNAP) == s0)
        c('لا جمعة ولا سبت بين المحفوظ، ولا يوم مكرر', all(time.strptime(v['date'], '%Y-%m-%d').tm_wday not in (4, 5) for v in new) and len({v['date'] for k, v in al if v['type'] == 'holiday'}) == 11)
        t = pg.inner_text('#eventsList'); c('القائمة تتحدّث، ورسالة النجاح تظهر، والخانات تُفرَّغ', t.count('عطلة وهمية') == 10 and 'حُفظ 10 أيام' in pg.inner_text('#evr_out') and pg.input_value('#evr_from') == pg.input_value('#evr_to') == pg.input_value('#evr_title') == '')
        t = pre('عطلة وهمية', '2026-12-24', '2027-01-07'); n1 = ev(HOL); c('إعادة المدى نفسه: لا شيء للحفظ ولا تكرار', 'لا شيء للحفظ' in t and not pg.query_selector('#evr_ok') and len(n1) == len(al) + 1, t[:80])
        # تعذّر الحفظ
        pre('عطلة وهمية', '2027-03-01', '2027-03-02'); ev("()=>{const o=fdb.ref;window.__o=o;fdb.ref=function(p){const r=o.apply(this,arguments);if(p==='events')r.update=()=>Promise.reject(new Error('x'));return r}}"); pg.click('#evr_ok'); w(300)
        c('تعذّر الحفظ: رسالة صريحة ولا يُحفظ شيء', 'لم يُحفظ شيء' in pg.inner_text('#evr_out') and ev(HOL) == n1); ev('()=>{fdb.ref=window.__o}')
        o = ev("()=>[...document.querySelectorAll('#evRange *')].every(e=>{const r=e.getBoundingClientRect();return !r.width||(r.left>=-1&&r.right<=innerWidth+1)})"); c('لا شيء يخرج من عرض الشاشة، ولا أخطاء', o and not pg.errs and not ev('(window.__ERRS||[]).length'), pg.errs[:3])
        # من يقرأ العطل: دفتر المناداة عند الأستاذ (بطاقة الولي لم تعد تقرؤها منذ 151.295)
        ev("goTo('attendance')"); w(1200); ev("tfMonSet('2027-01')") if ev("typeof tfMonSet==='function'") else None; w(500); reg = ev("[...document.querySelectorAll('#mfOv [onclick*=tfHol]')].map(e=>[e.getAttribute('onclick'),e.className,e.textContent.trim()])")
        st = {x[0][7:17]: 'hol' in x[1].split() for x in reg if x[0].startswith("tfHol('")}
        c('دفتر المناداة يقرأ الأيام المحفوظة عطلًا (3–7 جانفي)، و10 جانفي يوم دراسة', all(st.get('2027-01-0%d' % i) for i in range(3, 8)) and st.get('2027-01-10') is False, st)
        pg.context.close()
        seed = {'events': dict(al)}
        for n, dd, want2 in (('يوم من المدى', '2027-01-04', 1), ('الجمعة داخل المدى', '2027-01-01', 1), ('أول أحد بعده', '2027-01-10', 1)):   # 151.295: العطلة لا تخفي البطاقة
            pg = E.app(who='p7', theme=th, now=dd + 'T10:00:00Z', seed=seed); x = pg.evaluate("()=>!!document.querySelector('#famTaskBox .ft')"); c('بطاقة الولي، %s: %s' % (n, 'ظاهرة' if want2 else 'مخفية'), x == bool(want2)); pg.context.close()
        for who, nm in (('s7', 'التلميذ'), ('p7', 'الولي')):
            pg = E.app(who=who, theme=th, seed={'events': BASE}); pg.evaluate("goTo('events')"); pg.wait_for_timeout(400); a = pg.evaluate(HOL)
            pg.evaluate("()=>{evr_title.value='x';evr_from.value='2027-01-03';evr_to.value='2027-01-04';evRangePreview();evRangeSave()}"); pg.wait_for_timeout(300)
            c('لا يظهر ل%s ولا يعمل في حسابه' % nm.replace('ال', 'ل', 1), not pg.evaluate("document.getElementById('evRange').getClientRects().length") and pg.evaluate(HOL) == a and not pg.query_selector('#evr_ok') and not pg.errs, pg.errs[:2]); pg.context.close()

# ---------- 13 ----------
def t_evadd(E, R):
    SEED = {'events': {'e1': {'title': 'نشاط وهمي', 'date': '2026-12-20', 'type': 'activity', 'time': 1}, 'e2': {'title': 'عطلة وهمية', 'date': '2026-12-28', 'type': 'holiday', 'time': 1}}}
    VIS = "()=>['#event_title','#event_date','#event_type','#screen-events [onclick=\"saveEvent()\"]','#evRange'].map(q=>{const e=document.querySelector(q);return !!e&&e.getClientRects().length>0})"
    GET = "()=>fdb.ref('events').once('value').then(s=>Object.values(s.val()||{}))"
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        for who, nm in (('t', 'الأستاذ'), ('p7', 'الولي'), ('s7', 'التلميذ')):
            pg = E.app(who=who, theme=th, seed=SEED); ev = pg.evaluate; ev("goTo('events')"); pg.wait_for_timeout(600); v = ev(VIS); t = who == 't'
            if t: c('الأستاذ: حقول الإضافة الثلاثة وزر الحفظ و«عطلة من تاريخ إلى تاريخ» ظاهرة', all(v), v)
            else:
                k = ev("()=>[...document.querySelectorAll('#screen-events :is(input,select,textarea,button,summary)')].filter(e=>e.getClientRects().length).length")
                c('%s: لا حقل ولا زر إضافة في الشاشة' % nm, not any(v) and k == 0, [v, k])
            L = ev("()=>[...document.querySelectorAll('#eventsList .event-item')].filter(e=>e.getClientRects().length).map(e=>e.innerText)")
            c('%s: قائمة المناسبات ظاهرة كاملة%s' % (nm, '، ومعها زر الحذف' if t else '، بلا زر حذف'), len(L) == 2 and 'نشاط وهمي' in L[0] and 'عطلة وهمية' in L[1] and len(pg.query_selector_all('#eventsList button')) == (2 if t else 0), L)
            if t:
                ev("()=>{window.alert=()=>{};event_title.value='امتحان وهمي';event_date.value='2027-01-12';event_type.value='exam'}"); pg.click('#screen-events [onclick="saveEvent()"]'); pg.wait_for_timeout(400)
                n = [x for x in ev(GET) if x['title'] == 'امتحان وهمي']; c('الأستاذ: الإضافة من النموذج تعمل كما كانت', len(n) == 1 and n[0]['date'] == '2027-01-12' and n[0]['type'] == 'exam', n)
            c('%s: لا أخطاء' % nm, not pg.errs, pg.errs[:3]); pg.context.close()

# ---------- 14 ----------
def t_evlist(E, R):
    V = lambda n: 'x"><img src=x onerror=__H_%s=1>' % n
    OK = {'n1': {'title': 'عطلة وهمية', 'date': '2026-12-28', 'type': 'holiday', 'time': 1}, 'n2': {'title': 'امتحان وهمي', 'date': '2026-12-01', 'type': 'exam', 'time': 1},
          'n3': {'title': 'نشاط وهمي', 'date': '2027-01-12', 'type': 'activity', 'time': 1}, 'n4': {'title': 'أخرى وهمية', 'date': '2026-12-15', 'type': 'other', 'time': 1}}
    BAD = {'b1': {'title': 'نوع غريب', 'date': '2026-12-10', 'type': V('type')}, 'b2': {'title': 'نوع كاسم داخلي', 'date': '2026-12-11', 'type': 'constructor'}, 'b3': {'title': 'تاريخ بوسم', 'date': '2026-12-12' + V('date'), 'type': 'exam'},
           'b4': {'title': 'بلا تاريخ', 'type': 'holiday'}, 'b5': {'title': 'بلا نوع', 'date': '2026-12-13'}, 'b6': {'date': '2026-12-14', 'type': 'other'}, 'b7': {'title': 'تاريخ رقم', 'date': 20261216, 'type': 'activity'}}
    IT = "()=>[...document.querySelectorAll('#eventsList .event-item')].map(e=>[e.className,e.querySelector('.title').textContent,e.querySelector('.date').textContent])"
    HTML = lambda t, i, n, d, k, who: '<div class="event-item %s"><div><div class="title">%s %s</div><div class="date">📅 %s</div></div>%s</div>' % (t, i, n, d, '<button class="ub r" data-key="%s" onclick="deleteEvent(this.dataset.key)">🗑</button>' % k if who == 't' else '')
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        for who, nm in (('t', 'الأستاذ'), ('p7', 'الولي'), ('s7', 'التلميذ')):
            pg = E.app(who=who, theme=th, seed={'events': OK}); pg.evaluate("goTo('events')"); pg.wait_for_timeout(500); h = pg.evaluate("document.getElementById('eventsList').innerHTML")
            w = ''.join(HTML(*x, who) for x in (('exam', '📝', 'امتحان وهمي', '2026-12-01', 'n2'), ('other', '📌', 'أخرى وهمية', '2026-12-15', 'n4'), ('holiday', '🎉', 'عطلة وهمية', '2026-12-28', 'n1'), ('activity', '🎨', 'نشاط وهمي', '2027-01-12', 'n3')))
            c('%s: المناسبات السليمة كما كانت حرفًا بحرف' % nm, h == w and not pg.errs, h[:200]); pg.context.close()
            pg = E.app(who=who, theme=th, seed={'events': dict(OK, **BAD)}); pg.evaluate("goTo('events')"); pg.wait_for_timeout(700); L = pg.evaluate(IT); d = {x[1].split(' ', 1)[-1].strip(): x for x in L}
            c('%s: نوع أو تاريخ يحمل وسمًا لا يُنفَّذ ولا يُرسم' % nm, len(L) == 11 and not pg.evaluate("Object.keys(window).filter(k=>k.startsWith('__H_')).length") and not pg.query_selector('#eventsList img'), len(L))
            c('%s: النوع الغريب أو الناقص يُعامل «أخرى»، ولا يبقى إلا الأنواع الأربعة' % nm, L and {x[0] for x in L} <= {'event-item ' + t for t in ('holiday', 'exam', 'activity', 'other')} and all(d.get(k, ['', ''])[0] == 'event-item other' and '📌' in d[k][1] for k in ('نوع غريب', 'نوع كاسم داخلي', 'بلا نوع')), [x[0][:40] for x in L])
            c('%s: مناسبة بلا تاريخ لا تعطّل القائمة، وتأتي في آخرها' % nm, len(L) == 11 and [x[2] for x in L[-3:]] == ['📅 —'] * 3 and [x[2][3:] for x in L[:-3]] == sorted(x[2][3:] for x in L[:-3]) and (len(pg.query_selector_all('#eventsList button')) == (11 if who == 't' else 0)) and not pg.errs, [x[2] for x in L] + pg.errs[:2]); pg.context.close()

# ---------- 15 ----------
def t_projreg(E, R):
    up = lambda **k: dict({'fname': 'x.jpg', 'ftype': 'image/jpeg', 'size': 9, 'time': 5}, **k)
    SD = {'nb_up': {'7': {'u1': up(proj='p1', self={'y': 2, 't': 5}, time=1), 'u2': up(proj='p1', self={'y': 4, 't': 5}, pg={'m': 8}, time=2), 'u3': up(ref='z', title='ليس مشروعًا')}, '8': {'u4': up(ref='z')}},
          'homework': {'math': {'h1': {'date': '2026-12-02', 'title': 'واجب وهمي'}}}, 'submissions': {'8': {'math_h1': {'type': 'image/png', 'data': PNG, 'subj': 'math', 'time': 3}}},
          'roster': {'7': {'name': 'تلميذ وهمي'}, '8': {'name': 'تلميذة وهمية'}}}
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        pg = E.app(theme=th, seed=SD, now='2026-12-10T10:00:00Z'); ev = pg.evaluate; w = pg.wait_for_timeout; ev("window.__A=[];window.alert=t=>{__A.push(t)};0")
        ev("tfOpen();tfTab('prj')"); w(900); ev("tfPjV('prj')"); w(400); ev("tfPj('p1')"); w(700)
        ROW = "()=>{const o={};document.querySelectorAll('#tfBody table tr').forEach(r=>{const t=[...r.cells].map(x=>x.innerText);if(t[0]&&/^[78]$/.test(t[0].trim()))o[t[0].trim()]=t[2]});return o}"; r = ev(ROW)
        c('عمود «من التطبيق» يعرض مشروع التلميذ: عدد الصور وتقييمه لنفسه والعلامة', all(k in r.get('7', '') for k in ('✓ 2 صور', 'تقييمه: 4/5', 'العلامة: 8/10')), r)
        c('من لم يسلّم مشروعًا: «—»، ولو سلّم ملفًا أو واجبًا آخر', r.get('8', '').strip() == '—', r)
        ev("tfPj('p2')"); w(500); c('مشروع آخر لم يسلّمه أحد: العمود «—»', {x.strip() for x in ev(ROW).values()} == {'—'}, ev(ROW))
        ev("tfPj('p1')"); w(400); ev("tfPjAuto('p1')"); w(500); a = ev('__A.pop()'); s = ev("()=>[...document.querySelectorAll('#tfBody table tr')].filter(r=>r.cells[0]&&/^[78]$/.test(r.cells[0].innerText.trim())).map(r=>r.querySelector('select').value)")
        c('زر «خذ أنجز» يسجّل من سلّم المشروع وحده', 'لـ 1 تلميذ' in a and s == ['أنجز', ''], [a, s])
        ev('tfHwApp()'); w(1500); a = ev('__A.pop()||""'); c('زر الواجبات اليومية ما زال يقرأ تسليمات الواجبات (submissions)', 'سُجّل 1 يومًا' in a and 'و1 تأشيرة' in a, a)
        c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()

# ---------- 16 ----------
def t_evdel(E, R):
    # مفاتيح يسمح بها Firebase (يمنع . $ # [ ] / فقط). العنوان يدل على الصف
    BAD = {'علامة مفردة': "k');__H_a=1;('", 'علامة مزدوجة ووسم': 'k"><img src=x onerror=__H_b=1>', 'علامة مرمّزة': 'k&apos;);__H_c=1;(&apos;', 'خليط': 'k\'")<b>;__H_d=1;(', 'شرطة عكسية': 'k\\'}
    OK = {'عادي': '-OgAbC_x12', 'عادي ثان': 'e2'}; ALL = dict(OK, **BAD)
    SEED = {'events': {k: {'title': t, 'date': '2026-12-%02d' % (10 + i), 'type': 'other', 'time': 1} for i, (t, k) in enumerate(ALL.items())}}
    KEYS = "()=>fdb.ref('events').once('value').then(s=>Object.keys(s.val()||{}).sort())"
    HIT = "()=>Object.keys(window).filter(k=>k.startsWith('__H_')).map(k=>{delete window[k];return k})"
    PRESS = "t=>{const r=[...document.querySelectorAll('#eventsList .event-item')].filter(e=>e.querySelector('.title').textContent.trim()==='📌 '+t)[0],b=r&&r.querySelector('button');if(!b)return false;b.click();return true}"
    R.check('لا مفتاح داخل onclick نصًّا في زر حذف المناسبة', func_bodies(E.index, 'loadEvents') and 'onclick="deleteEvent(this.dataset.key)"' in E.index and "deleteEvent(\\'" not in E.index)
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        for who, nm in (('t', 'الأستاذ'), ('p7', 'الولي'), ('s7', 'التلميذ')):
            pg = E.app(who=who, theme=th, seed=SEED); ev = pg.evaluate; w = pg.wait_for_timeout; ev("goTo('events')"); w(600)
            x = ev(HIT); n = ev("()=>[document.querySelectorAll('#eventsList .event-item').length,document.querySelectorAll('#eventsList button').length,document.querySelectorAll('#eventsList img').length]")
            c('%s: فتح القائمة لا ينفّذ شيئًا، %s' % (nm, 'ولكل مناسبة زر حذف واحد' if who == 't' else 'ولا زر حذف'), not x and n == [7, 7 if who == 't' else 0, 0], [x, n])
            if who != 't':
                h = ev("document.getElementById('eventsList').innerHTML"); c('%s: لا أثر لزر الحذف ولا للمفاتيح في صفحته' % nm, 'deleteEvent' not in h and 'data-key' not in h and not pg.errs, pg.errs[:2]); pg.context.close(); continue
            ev("()=>{window.__A=[];const f=deleteEvent;window.deleteEvent=k=>{__A.push(k);return f(k)};window.confirm=()=>false}"); a = ev(KEYS)
            ok = ev(PRESS, 'عادي'); w(300); c('الأستاذ: إن رفض التأكيد لا يُحذف شيء', ok and a == sorted(ALL.values()) and ev(KEYS) == a, ok)
            ev("()=>{window.confirm=()=>true;__A=[]}")
            for t, k in ALL.items():
                b = ev(KEYS); ok = ev(PRESS, t); w(350); g = ev('__A.splice(0)'); x = ev(HIT)
                c('حذف مفتاح %s: لا شيفرة تعمل، ويُحذف هو وحده' % (t if t in OK else 'فيه ' + t), ok and not x and g == [k] and ev(KEYS) == [z for z in b if z != k], [ok, x, g])
            c('الأستاذ: بعد حذف الكل تظهر «لا مناسبات»، بلا أخطاء', 'لا مناسبات' in pg.inner_text('#eventsList') and not pg.errs, pg.errs[:3]); pg.context.close()

# ---------- 17 ----------
PUP_FN = """showSubject dlLesson openDataPdf speakLesson aiAskLesson goalStart tqOpen tqSubmit mcqSubmit pollAnswer speakText libDlPdf libOpenPdf tbRead pubView pubDl pubQs pubUp pubRecGo pubBox pubTxt
pubSay pubAud dlHw upPicked submitWork pubOpenUrl pubZoom pvRecvAns shToggle shPdf musicRec vidPlay wvPlay wvOpen brainPlay lsSay lsLv ldOpen ldFilter qzOpen fcOpen faRec faSend notebookOpen fbRead opPickS opSendS opMinePick""".split()
def t_pupview(E, R):
    # مفتاحان: الأول يكسر onclick عند الضغط، والثاني يكسر HTML عند الرسم. Firebase يمنع في المفتاح . $ # [ ] / فلا </script> إلا في النصوص
    Q = lambda n: "k');__H_%s=1;('" % n
    G = lambda n: "g');('\"><img src=x onerror=__H_%s=1>" % n
    V = lambda n: "x');__H_%s=1;('\"><img src=x onerror=__H_%s=1></script><script>__H_%s=1</script>" % (n, n, n)
    now = 1766570400000 + 365 * 86400000; day, old, soon = '2026-12-24', '2026-12-20', '2026-12-27'; MCQ = [{'q': 'سؤال سليم', 'o': ['أ', 'ب'], 'c': 0}]
    NOTE = '1- نشاط أول\n★ أساسي: س\n★★ متوسط: ص'
    def three(n, ok, text='title', **more):   # سليم + مفتاحان خبيثان + نص خبيث
        g = dict(ok, **{text: 'سليم ' + n}); return {'ok_' + n: g, Q(n): dict(g, **{text: 'مفتاح ' + n}), G(n): dict(g, **{text: 'مفتاح ' + n}), 'v_' + n: dict(g, **dict({text: V(n)}, **more))}
    kb = {}
    def pub(n, **x): kb.update(three(n, dict({'time': now}, **x), note=V(n)))
    les = dict(cat='todayact', lsn=1, sj='math', ctx='أكتشف\nنص الدرس\nأتعلم\nنص', note=NOTE, goal='هدف', lf='f1', af='f2', qp=['س1'], qz={'items': [{'q': '؟', 'o': ['أ', 'ب', 'ج', 'د'], 'c': [0], 't': 's'}]}, fc=[{'q': 'أ', 'a': 'ب'}], fa=[{'ti': 'ن', 'ins': 'x', 'rs': r} for r in ('photo', 'record', 'text')])
    pub('les', date=old, **les); kb['sj_v'] = dict(les, title='مادة غريبة', date=old, time=now, sj=V('sj')); pub('act', cat='todayact', date=day, now=1, nowD=day, lf='f1', af='f2')
    kb['lf_v'] = dict(cat='todayact', title='مرفق غريب', date=day, now=1, nowD=day, time=now, lf=V('lf'), af=V('af'))
    pub('hw', cat='weeklyhw', date=day, hasFile=1, ftype='image/png'); pub('nb', cat='classnb', hasFile=1, ftype='image/png'); pub('nbt', cat='classnb', ftype='text/x-nbpage', ctx='سطر')
    pub('mus', cat='music', hasFile=1, ftype='audio/mpeg', fname='a.mp3'); pub('musv', cat='music', hasFile=1, ftype='video/mp4', fname='a.mp4'); pub('brn', cat='brain', bt='other'); pub('bk', cat='textbook', sj='math', hasFile=1, ftype='application/pdf')
    pub('vup', cat='writevid', kind='letter', vsrc='up', ftype='video/mp4', hasFile=1); pub('vfl', cat='writevid', kind='letter', vsrc='file', vurl='a.mp4', hasFile=1); pub('vln', cat='writevid', kind='letter', vsrc='link', vurl='https://example.invalid/a')
    def kbw(c, n, k, **x): return {k: dict(dict(cat=c, time=now, title='%s %s' % ('سليم' if k.startswith('ok') else 'مفتاح', n), sh=1, url='https://example.invalid/a'), **x)}   # المطالعة والإنتاج: أحدث 3 فقط
    for c, n in (('readtask', 'rd'), ('wexp', 'wx')): kb.update(kbw(c, n, 'ok_' + n, note='نص')); kb.update(kbw(c, n, Q(n), note='نص')); kb.update(kbw(c, n, G(n), vm='rec', au=V('au')))
    HW = {'content': 'نص', 'type': 'daily', 'date': day, 'time': now}
    SD = {'kb_meta': kb, 'tlib_file': dict({k: PNG for k in kb}, f1=PNG, f2=PNG), 'tlib_text': {k: {'0': 'سطر'} for k in kb},
          'subjects': {'math': {'id': 'math', 'name': 'رياضيات', 'icon': '📐'}, 'q': {'id': Q('sub'), 'name': 'مفتاح sub', 'icon': 'x'}, 'g': {'id': G('sub'), 'name': 'مفتاح sub', 'icon': 'x'}, 'v': {'id': 'v', 'name': V('sub'), 'icon': V('ico')}},
          'lessons': {'math': three('lsn', {'content': 'نص', 'date': day, 'goal': 'هدف', 'pdfData': PNG, 'imgData': PNG, 'time': now}, content=V('lsn'), date=V('ldt'), hw=V('lhw'))},
          'homework': {'math': dict(three('hmw', dict(HW, fileData=PNG), content=V('hmw'), date=V('hdt')), **three('hmq', dict(HW, mcq=MCQ)))},
          'quizzes': {'math': dict(three('qz', {'mcq': MCQ, 'time': now}), qv={'title': 'تاريخ غريب', 'mcq': [{'q': V('qq'), 'o': [V('qo'), 'ب'], 'c': 0}], 'time': now, 'date': V('qd')})},
          'library': dict(three('txt', {'kind': 'text', 'text': 'نص', 'time': now}, text_=1), **dict(three('pdf', {'kind': 'file', 'type': 'application/pdf', 'time': now}), **three('img', {'kind': 'file', 'type': 'image/png', 'data': PNG, 'time': now}))),
          'polls': {'a1': {'q': 'قديم', 'time': 1}, 'zz' + Q('pol'): {'q': 'سؤال ' + V('pol'), 'time': now}}, 'reception': {'ok_rc': {'date': old, 'time': '14:00', 'note': V('rcn')}, Q('rc'): {'date': soon, 'time': V('rct'), 'note': V('rcn')}},
          'feedback': {'7': three('fb', {'time': now, 'subject': 'math', 'goal': 'ه', 'work': 'ع'}, text='strong', goal=V('fb'), subject=V('fbs'))}}
    KEYS = {k for v in (kb, SD['lessons']['math'], SD['homework']['math'], SD['library'], SD['polls'], SD['reception'], SD['feedback']['7']) for k in v} | {'math_' + k for k in SD['homework']['math']} | {'q_math_' + k for k in SD['quizzes']['math']} | {Q('sub'), G('sub'), V('sj'), V('lf'), V('af'), V('au')}
    HIT = "()=>Object.keys(window).filter(k=>k.startsWith('__H_')).map(k=>{delete window[k];return k.slice(4)}).sort()"
    ROOTS = "[...document.querySelectorAll('.screen.active,#mfOv')]"
    # الدوال تُستبدل مؤقتًا بمسجّل، فيُقاس الضغط نفسه: أي دالة نُوديت وبأي مفتاح
    PRESS = "F=>{const L=[],K={};F.forEach(f=>{K[f]=window[f];window[f]=function(){L.push([f].concat([].map.call(arguments,x=>x instanceof Element?'<el>':String(x))))}});" + ROOTS + ".forEach(r=>r.querySelectorAll('[onclick],[onchange]').forEach(e=>{const c=e.getAttribute('onclick')||e.getAttribute('onchange')||'';if(F.some(f=>c.includes(f+'(')))try{(e.getAttribute('onclick')?e.onclick:e.onchange).call(e,{})}catch(x){L.push(['ERR',String(x)])}}));F.forEach(f=>window[f]=K[f]);return L}"
    SHUT = "()=>document.querySelectorAll('#mfOv').forEach(o=>o.remove())"
    st = [(E.index.count('\n', 0, m.start()) + 1, f) for f in PUP_FN for m in re.finditer(r"\b%s\(\\'(?!'\+(?:q|bx)\+)'" % f, E.index)]
    st = [x for x in st if not (x[1] == 'brainPlay' and "',1)" in E.index.split('\n')[x[0] - 1])]   # معاينة الأستاذ وحده
    R.check('لا مفتاح داخل onclick نصًّا في دوال شاشتي التلميذ والولي (%d دالة)' % len(PUP_FN), not st, st[:12])
    A = lambda js: '()=>{%s}' % js; day_open = "goTo('today')"
    S7 = [('شبكة المواد (تُرسم عند الدخول)', "goTo('lessons')", ['رياضيات'], ['showSubject']), ('دروس المادة وواجباتها واختباراتها', "goTo('lessons');showSubject('math')", ['سليم lsn', 'سليم hmw', 'سليم hmq', 'سليم qz'], ['dlLesson', 'openDataPdf', 'speakLesson', 'aiAskLesson', 'goalStart', 'dlHw', 'submitWork', 'mcqSubmit']),
          ('الكويز: القائمة', "goTo('quizzes')", ['سليم qz'], ['tqOpen']), ('الكويز: ورقة الأسئلة', "tqOpen('q_math_'+%s)" % json.dumps(Q('qz')), ['سؤال سليم'], ['tqSubmit']), ('النصوص', "goTo('texts')", ['سليم txt'], ['speakText']), ('المكتبة', "goTo('library')", ['سليم pdf', 'سليم img'], ['libDlPdf', 'libOpenPdf']),
          ('الكتاب المدرسي', "goTo('textbook');setTimeout(()=>tbSubj('math'),350)", ['سليم bk'], ['tbRead']), ('العمل اليومي: القائمة', day_open, ['سليم act'], ['ldOpen']), ('كل الدروس حسب المادة', day_open + ";setTimeout(()=>ldAll('pubL_todayact'),350)", ['📚'], ['ldFilter']),
          ('كل الدروس حسب التاريخ', day_open + ";setTimeout(()=>{ldAll('pubL_todayact');ldFilter('pubL_todayact','cal')},350)", ['سليم les'], ['ldFilter', 'ldOpen'])]
    S7 += [('ورقة درس بمفتاح خبيث (%d)' % i, day_open + ";setTimeout(()=>ldOpen('pubL_todayact',%s,'all'),350)" % json.dumps(k), ['نشاط أول', 'كيف كان هذا الدرس'], ['lsSay', 'lsLv', 'qzOpen', 'fcOpen', 'faRec', 'faSend', 'pubUp', 'pubQs', 'pubRecGo'][:-1] + ['opPickS']) for i, k in enumerate((Q('les'), G('les')), 1)]
    S7 += [('درس مرفقه خبيث', day_open + ";setTimeout(()=>ldOpen('pubL_todayact','lf_v','home'),350)", ['مرفق غريب'], ['pubView', 'pubDl']),
          ('الواجبات الأسبوعية', "admWeek()", ['سليم hw'], ['pubView', 'pubDl', 'pubUp']), ('المطالعة', "goTo('reading')", ['سليم rd'], ['pubSay', 'pubAud', 'pubRecGo', 'pubBox', 'pubTxt', 'shToggle', 'shPdf', 'pubOpenUrl']), ('الإنتاج الكتابي', "goTo('wexp')", ['سليم wx'], ['shToggle', 'pubTxt', 'pubOpenUrl']),
          ('كراس القسم والفيديو', "goTo('studentNotebook')", ['سليم nb'], ['pubZoom', 'notebookOpen', 'vidPlay', 'wvPlay', 'wvOpen']), ('الكراس بالصفحات', "notebookOpen(%s)" % json.dumps(Q('nb')), ['مفتاح nb'], []), ('الأناشيد', "goTo('music')", ['سليم mus'], ['pubAud', 'musicRec', 'vidPlay']), ('ألعاب رياضياتية', "goTo('brain')", ['سليم brn'], ['brainPlay']),
          ('التغذية الراجعة', "goTo('feedback')", ['سليم fb'], ['fbRead']), ('رأيي في دروس الأسبوع', "goTo('opMine')", ['سليم les'], ['opMinePick'])]
    P7 = [('الاستطلاع في رئيسية الولي', "goTo('parent-home')", ['سؤال x'], ['pollAnswer']), ('درس اليوم وواجباته', "pvGo('pvToday')", ['سليم hw', 'سليم rd'], ['ldOpen', 'pubView', 'pubAud']), ('كل الدروس', "pvGo('pvToday');setTimeout(()=>{ldAll('pvL_todayact');ldFilter('pvL_todayact','cal')},900)", ['سليم les'], ['ldOpen', 'ldFilter']),
          ('درس بمفتاح خبيث', "pvGo('pvToday');setTimeout(()=>ldOpen('pvL_todayact',%s,'all'),900)" % json.dumps(Q('les')), ['نشاط أول'], ['lsSay', 'lsLv']), ('كراس القسم والفيديو', "pvGo('pvBook')", ['سليم nb', 'سليم vup'], ['pubView', 'vidPlay', 'wvPlay', 'wvOpen']),
          ('يوم الاستقبال', "pvGo('pvRecv')", ['سأحضر'], ['pvRecvAns']), ('التغذية الراجعة', "pvGo('pvFb')", ['سليم fb'], ['fbRead'])]
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d); seen = set()
        for who, nm, PL in (('s7', 'التلميذ', S7), ('p7', 'الولي', P7)):
            pg = E.app(who=who, theme=th, seed=SD, now=day + 'T17:00:00Z'); ev = pg.evaluate; ev("window.alert=()=>{};window.open=()=>null;window.confirm=()=>false;0"); w = pg.wait_for_timeout; w(700)
            for i, (n, js, good, fns) in enumerate(PL):
                x0 = ev(HIT) if i == 0 else []; ev(SHUT); ev(HIT) if i else 0
                try: ev(A(js))
                except Exception as e: x0.append(str(e)[:80])
                w(1900 if 'ldOpen' in js else 1500 if 'setTimeout' in js else 900)
                t = ev("()=>" + ROOTS + ".map(r=>r.innerText).join('\\n')"); img = ev("()=>" + ROOTS + ".reduce((a,r)=>a+r.querySelectorAll('img[src=x]').length,0)"); x1 = ev(HIT); L = ev(PRESS, PUP_FN); w(120); x2 = ev(HIT)
                bad = [z for z in L if z[0] == 'ERR' or any(('__H_' in v or v.startswith(("k'", "g'"))) and v not in KEYS and v[2 if v.startswith('zz') else 0:] not in KEYS and z[0] not in ('dlLesson', 'openDataPdf') for v in z[1:])]
                f = {z[0] for z in L}; hk = [z for z in L if any('__H_' in v for v in z[1:])]; seen |= {z[0] for z in hk}
                c('%s، %s: لا يُنفَّذ شيء بالفتح ولا بالضغط، والمفتاح يصل كما هو، والسليم ظاهر' % (nm, n), not (x0 or x1 or x2 or img or bad) and all(g in t for g in good) and set(fns) <= f and (hk or not fns), {'عند الفتح': x0 + x1, 'عند الضغط': x2, 'وسوم': img, 'مفتاح محرَّف': bad[:2], 'ناقص': [g for g in good if g not in t] + sorted(set(fns) - f), 'خبيث نُودي': len(hk)})
            er = [e for e in pg.errs if 'no supported source' not in e]; c('%s: لا أخطاء في الشاشات' % nm, not er, er[:3]); pg.context.close()
        c('كل دوال الأزرار ضُغطت بمفاتيح خبيثة', set(PUP_FN) - seen <= {'opSendS'}, sorted(set(PUP_FN) - seen))

# ---------- 18 ----------
def t_sched(E, R):
    V = lambda n: "x');__H_%s=1;('\"><img src=x onerror=__H_%s=1></script><script>__H_%s=1</script>" % (n, n, n)
    OK = {'time': '08:00 - 09:00', 'subject': 'رياضيات'}
    SD = {'schedule': {'sunday': {'a': OK, 'b': {'time': '09:' + V('tm'), 'subject': 'مادة سليمة'}, 'c': {'time': '10:00', 'subject': V('sj')}}, 'monday': {'d': {'time': '08:00', 'subject': 'علوم & تكنولوجيا'}}},
          'subjects': {'math': {'id': 'math', 'name': 'رياضيات', 'icon': '🔢'}, 'x': {'id': 'x', 'name': V('nm'), 'icon': V('ic')}}}
    EV = {'a': {'subject': 'math', 'score': 8.5, 'time': 3}, 'b': {'subject': 'x', 'score': V('sc'), 'time': 2}, 'c': {'subject': 'math', 'score': 0, 'time': 1}}
    HIT = "()=>Object.keys(window).filter(k=>k.startsWith('__H_')).map(k=>{delete window[k];return k.slice(4)}).sort()"
    BDG = "q=>[...document.querySelectorAll(q+' .eval-item .header')].map(e=>e.innerHTML)"
    GOOD = '<span class="subject">🔢 رياضيات</span><span class="score-badge">%s/10</span>'
    old = func_bodies(E.index, 'pvTrackHtml')[0]
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        for who, nm in (('s7', 'التلميذ'), ('p7', 'الولي'), ('t', 'الأستاذ')):
            pg = E.app(who=who, theme=th, seed=SD); ev = pg.evaluate; ev(HIT); ev("goTo('schedule')"); pg.wait_for_timeout(900); x = ev(HIT)
            L = ev("()=>[...document.querySelectorAll('#scheduleContent .schedule-item')].map(e=>[e.querySelector('.subject').textContent,e.querySelector('.time').textContent.trim(),e.querySelectorAll('img,script').length,e.querySelectorAll('button').length])")
            c('%s، الجدول: وقت الحصة ومادتها لا يُنفَّذان ولا يُرسمان وسمًا، ويظهران نصًّا' % nm, not x and len(L) == 4 and not any(z[2] for z in L) and '__H_tm' in ' '.join(z[1] for z in L) and '__H_sj' in ' '.join(z[0] for z in L), [x, L])
            if who == 'p7':
                h = ev("document.querySelector('#scheduleContent .schedule-item').outerHTML"); c('الولي، الجدول: الحصة السليمة كما كانت حرفًا بحرف', h == '<div class="schedule-item"><span class="subject">رياضيات</span><span class="time">08:00 - 09:00  </span></div>' or h.replace(' data-kx="1"', '') == '<div class="schedule-item"><span class="subject">%s</span><span class="time">08:00 - 09:00  </span></div>' % L[0][0], h)
            c('%s، الجدول: السليم ظاهر بترتيبه، وعلامة & كما هي%s' % (nm, '، وزرا التعديل والحذف' if who == 't' else ''), len(L) == 4 and L[0][0].endswith('رياضيات') and L[0][1].startswith('08:00 - 09:00') and L[3][0].endswith('علوم & تكنولوجيا') and all(z[3] == (2 if who == 't' else 0) for z in L), L)
            if who == 'p7':   # شاشتا العلامة عند الولي معطّلتان في التطبيق منذ 107: تُستدعى الدالتان مباشرة كي لا تعودا خامًا إن أُعيد تفعيلهما
                ev("d=>{const b=document.createElement('div');b.id='__t';document.body.appendChild(b);const p=document.getElementById('parentContent');if(p)renderParentPanel('7',d,{},{});b.innerHTML=(0,eval)('('+%s+')')('7',d,{},{})}" % json.dumps(old if old.lstrip().startswith('function') else 'function(num,evals,beh,att)' + old), EV); pg.wait_for_timeout(500); x = ev(HIT)
                A, B = ev(BDG, '#parentContent'), ev(BDG, '#__t')
                c('الولي، علامة التقييم: لا تُنفَّذ ولا تُرسم وسمًا في الدالتين', not x and len(A) == 3 and len(B) == 3 and not any('<img' in z or '<script' in z for z in A + B), [x, len(A), len(B)])
                c('الولي، علامة التقييم: السليمة كما كانت حرفًا بحرف (8.5 و0)', all(len(z) == 3 and z[0] == GOOD % '8.5' and z[2] == GOOD % '0' for z in (A, B)), [A, B])
            c('%s: لا أخطاء' % nm, not pg.errs, pg.errs[:3]); pg.context.close()

# ---------- 19 ----------
def t_roster(E, R):
    BASE = {'7': {'name': 'تلميذ وهمي', 'short': 'وهمي'}, '8': {'name': 'تلميذ وهمي ثان', 'short': 'وهمي 2'}, '9': {'name': 'اسم وهمي ثابت'}, '10': {'name': 'اسم وهمي باقٍ', 'short': 'باقٍ'}}
    row = lambda n, nm, **k: dict({'num': n, 'name': nm, 's': 'SEKRET-s%s' % n, 'p': 'SEKRET-p%s' % n}, **k)
    X = '<img src=x onerror=window.__H=1>'
    F = [row(7, 'تلميذ وهمي مصحَّح'), row('8', ''), row(9, ' اسم وهمي ثابت '), {'num': 10, 's': 'SEKRET-s10', 'p': 'SEKRET-p10'}, row(11, 'جديد وهمي ' + X), row('12', 'جديد وهمي ثان'),
         row('', 'بلا رقم وهمي'), row('abc', 'حروف وهمية'), row(-3, 'سالب وهمي'), row(0, 'صفر وهمي'), row(13, 'مكرر وهمي أ'), row('013', 'مكرر وهمي ب'), row(14, 'ناقص وهمي', p=''), None]
    WATCH = """mode=>{window.__ACC=[];window.__WR=[];const A=getSecAuth();A.createUserWithEmailAndPassword=(e,p)=>{__ACC.push(e.split('@')[0]);return mode==='deny'?Promise.reject({code:'auth/admin-restricted-operation',message:'x '+p}):mode==='old'?Promise.reject({code:'auth/email-already-in-use'}):Promise.resolve({})};
      if(!window.__ref){const o=window.__ref=fdb.ref;fdb.ref=function(p){const r=o.apply(this,arguments);['set','update','remove'].forEach(m=>{const f=r[m];r[m]=function(v){const t=(p||'')+' '+JSON.stringify(v||null);if(/roster/.test(t))__WR.push(t);return f.apply(this,arguments)}});if(p==='roster'&&window.__noread)r.once=()=>Promise.reject(new Error('x'));return r}}}"""
    DBJ = "()=>window.__ref.call(fdb).once('value').then(s=>s.val())"
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(who='t', mode='ok'):
            pg = E.app(who=who, theme=th, seed={'roster': BASE}); pg.evaluate("window.alert=()=>{};window.confirm=()=>true"); pg.evaluate(WATCH, mode)
            if who == 't': pg.evaluate("goTo('monitor')"); pg.wait_for_timeout(300)
            return pg
        def load(pg, L, raw=None): pg.set_input_files('#rosterFile', files=[{'name': 'q.json', 'mimeType': 'application/json', 'buffer': (raw if raw is not None else json.dumps({'students': L}, ensure_ascii=False)).encode()}]); pg.wait_for_timeout(500)
        txt = lambda pg: pg.evaluate("()=>['rosterStatus','rosterPreview'].map(i=>(document.getElementById(i)||{}).innerText||'').join('\\n')")
        li = lambda pg: pg.evaluate("()=>[...document.querySelectorAll('#rosterPreview li')].map(e=>e.innerText.replace(/\\s+/g,' '))")
        num = lambda pg: pg.evaluate("()=>['ri_add','ri_had','ri_ren'].map(i=>parseInt((document.getElementById(i)||{}).textContent,10))")
        quiet = lambda pg: pg.evaluate("()=>[__ACC,__WR]") == [[], []]
        press = lambda pg, i: pg.evaluate("i=>{const b=document.getElementById(i);if(b){b.click();b.click()}return !!b}", i)
        # المعاينة
        pg = start(); d0 = pg.evaluate(DBJ); load(pg, F); L = li(pg); t = txt(pg); same = lambda: pg.evaluate(DBJ) == d0
        c('اختيار الملف وحده: لا كتابة ولا حساب', quiet(pg) and same(), pg.evaluate("()=>[__ACC,__WR]"))
        c('المعاينة: جديدان، وأربعة موجودون، واسم واحد سيتغير', num(pg) == [2, 4, 1] and 'لم يُحفظ شيء بعد' in t, [num(pg), t[:200]])
        c('المعاينة: الاسم القديم ← الجديد، ولا يُعدّ الفراغ الزائد ولا الاسم الغائب تغييرًا', [x for x in L if '←' in x] == ['7 · تلميذ وهمي ← تلميذ وهمي مصحَّح'] and 'أسماؤهم الحالية تبقى' in t, L)
        want = [('الصف 7 ', 'بلا رقم'), ('الصف 8 ', 'رقم غير صالح'), ('الصف 9 ', 'رقم غير صالح'), ('الصف 10 ', 'رقم غير صالح'), ('الصف 13 ', 'رمز'), ('الصف 14 ', 'بلا رقم')]
        c('المعاينة: الصفوف بلا رقم أو برقم غير صالح أو رمز ناقص، بأرقام صفوفها', all(any(x.startswith(a) and b in x for x in L) for a, b in want), L)
        c('المعاينة: الرقم المكرر (13 و013) بصفّيه واسميه، ولا يُعدّ جديدًا', any('الرقم 13 مكرر' in x and 'الصف 11 (مكرر وهمي أ)' in x and 'الصف 12 (مكرر وهمي ب)' in x for x in L), L)
        c('كلمات السر لا تظهر في الصفحة ولا تُحفظ في الهاتف، وخانة الملف تُفرَّغ', '←' in t and not pg.evaluate("()=>document.documentElement.outerHTML.includes('SEKRET')||JSON.stringify(localStorage).includes('SEKRET')||JSON.stringify(sessionStorage).includes('SEKRET')||!!document.getElementById('rosterFile').value"))
        c('اسم فيه وسم يظهر نصًّا ولا يُنفَّذ', any(X in x for x in L) and not pg.evaluate("()=>window.__H||document.querySelectorAll('#rosterPreview img').length"), L)
        o = pg.evaluate("()=>{const E=[...document.querySelectorAll('#rosterPreview *')];return E.length>5&&E.every(e=>{const r=e.getBoundingClientRect();return !r.width||(r.left>=-1&&r.right<=innerWidth+1)})}"); c('المعاينة لا تخرج من عرض الشاشة', o)
        # إلغاء
        b = press(pg, 'ri_no'); pg.wait_for_timeout(200); pg.evaluate("()=>{if(window.rosterConfirm)rosterConfirm()}"); pg.wait_for_timeout(300)
        c('«إلغاء» لا يغيّر شيئًا، ولا يبقى زر تأكيد، ولا تأكيد بعده', b and quiet(pg) and same() and not pg.query_selector('#ri_ok') and 'لم يتغير شيء' in txt(pg), [pg.evaluate("()=>[__ACC,__WR]"), txt(pg)])
        # تأكيد، بضغطتين
        load(pg, F); b = press(pg, 'ri_ok'); pg.wait_for_timeout(900); d1 = pg.evaluate(DBJ); ro = d1.pop('roster'); d0r = dict(d0); d0r.pop('roster'); acc = pg.evaluate("__ACC")
        c('التأكيد: حسابات الجديدين وحدهما، مرة واحدة ولو ضُغط الزر مرتين', b and acc == ['s11', 'p11', 's12', 'p12'], acc)
        c('التأكيد: يُحفظ ما عُرض وحده، ولا يُمسح اسم بصف خالٍ ولا اسم شخصي', ro == dict(BASE, **{'7': {'name': 'تلميذ وهمي مصحَّح', 'short': 'وهمي'}, '11': {'name': 'جديد وهمي ' + X}, '12': {'name': 'جديد وهمي ثان'}}), ro)
        c('التأكيد: لا شيء آخر في القاعدة تغيّر، والرسالة تذكر العدد', d1 == d0r and '2 تلميذ جديد، 1 اسم تغيّر' in txt(pg), txt(pg))
        load(pg, [row(7, 'تلميذ وهمي مصحَّح'), row(12, '')]); c('الملف نفسه مرة ثانية: لا شيء للاستيراد ولا زر تأكيد', 'لا شيء للاستيراد' in txt(pg) and num(pg) == [0, 2, 0] and not pg.query_selector('#ri_ok') and len(pg.evaluate("__ACC")) == 4, txt(pg))
        # القائمة تغيّرت بين المعاينة والتأكيد
        load(pg, [row(9, 'تصحيح وهمي')]); pg.evaluate("window.__ref.call(fdb,'roster/9/name').set('غُيّر من جهاز آخر')"); pg.evaluate("window.__WR=[]"); press(pg, 'ri_ok'); pg.wait_for_timeout(400); L = li(pg)
        c('القائمة تغيّرت بعد المعاينة: لا يُحفظ شيء وتُعرض معاينة جديدة، ثم يُحفظ بعد تأكيدها', L == ['9 · غُيّر من جهاز آخر ← تصحيح وهمي'] and pg.evaluate("__WR") == [] and press(pg, 'ri_ok') and (pg.wait_for_timeout(400) or pg.evaluate(DBJ)['roster']['9']['name'] == 'تصحيح وهمي'), [L, txt(pg)])
        # ملفات غير صالحة
        n = pg.evaluate(DBJ); pg.evaluate("()=>{__ACC=[];__WR=[]}"); bad = []
        for raw, w in (('{"students":[', 'غير صالح'), ('null', 'لا توجد بيانات'), ('{"students":"SEKRET"}', 'لا توجد بيانات'), ('{"students":[]}', 'لا توجد بيانات'), ('{"students":[{"name":"وهمي"}]}', 'لا شيء للاستيراد')):
            load(pg, None, raw); u = txt(pg); bad += [] if w in u and not pg.query_selector('#ri_ok') else [[raw, u]]
        c('ملف تالف أو فارغ أو كل صفوفه خاطئة: رسالة صريحة بلا كتابة', not bad and quiet(pg) and pg.evaluate(DBJ) == n, bad)
        pg.evaluate("window.__noread=1"); load(pg, [row(9, 'س')]); c('تعذّرت قراءة القائمة الحالية: لا معاينة ولا تأكيد ولا كتابة', 'تعذّرت قراءة القائمة' in txt(pg) and not pg.query_selector('#ri_ok') and quiet(pg), txt(pg))
        c('لا أخطاء', not pg.errs and not pg.evaluate('(window.__ERRS||[]).length'), pg.errs[:3]); pg.context.close()
        # إنشاء الحسابات معطّل، ثم حساب موجود من قبل
        pg = start(mode='deny'); load(pg, [row(7, 'مصحَّح وهمي'), row(11, 'جديد وهمي')]); press(pg, 'ri_ok'); pg.wait_for_timeout(500); t = txt(pg); ro = pg.evaluate(DBJ)['roster']
        c('إنشاء الحسابات معطّل: يتوقف برسالة تذكر الرقم وما حُفظ، ولا يُسجَّل تلميذ بلا حساب', 'توقّف عند الرقم 11' in t and 'السماح بإنشاء الحسابات' in t and '1 اسم تغيّر' in t and '11' not in ro and ro['7'] == {'name': 'مصحَّح وهمي', 'short': 'وهمي'} and 'SEKRET' not in t, [t, ro]); pg.context.close()
        pg = start(mode='old'); load(pg, [row(11, 'جديد وهمي')]); press(pg, 'ri_ok'); pg.wait_for_timeout(500); t = txt(pg); c('رقم جديد له حساب سابق: يُسجَّل، والرسالة تقول إن رمزه القديم باقٍ', 'بقي رمزه القديم' in t and '1 تلميذ جديد' in t and pg.evaluate(DBJ)['roster'].get('11') == {'name': 'جديد وهمي'}, t); pg.context.close()
        for who, nm in (('s7', 'التلميذ'), ('p7', 'الولي')):
            pg = start(who); load(pg, F); pg.evaluate("()=>{if(window.rosterConfirm)rosterConfirm()}"); pg.wait_for_timeout(200); c('لا يعمل في حساب %s' % nm, quiet(pg) and not li(pg) and not pg.errs, pg.errs[:2]); pg.context.close()

# ---------- 20 ----------
def t_guard(E, R):
    # «أصل…» علامات في كل سجل لا يلمسها أي تعديل أدناه: إن غابت واحدة فقد مُسح ما كان محفوظًا
    A = 'أصل '; gr = 'grid/لغة_عربية_12'
    TF = {'hol': {'2026-11-01': 1}, 'absr': {'2026-10_8': A + 'absr'}, 'yrn': {'2026-10': A + 'yrn'}, 'gen': {'8': 'g'}, 'few': {'_s': 1, '8': {'flag': 1, 'dec': A + 'few'}},
          'grid': {'لغة_عربية_12': {'cells': {'8': {'0': '✓', '1': '~'}}, 'note': A + 'grid'}}, 'rem': {'r8': {'n': '8', 'nm': A + 'rem', 's': 'رياضيات', 'c': 'س', 'd': '2026-10-01', 'ty': 'معالجة'}},
          'lp': {'k8': {'x': A + 'lp'}}, 'repnote': {'2026-12': A + 'repnote'}, 'les': {'k8': {'d': '2026-10-01', 'n': A + 'les', 'st': {'8': 1}}}, 'diff': [['عربية', A + 'diff', 'ب', 'ج']],
          'chk': {'2026-12-13': {'5': 1}}, 'ci': {'7': {'fa': A + 'ci7'}, '8': {'fa': A + 'ci8'}}, 'evl': {'0': {'_s': 1, '_e': 1, '_v4': 1, '_note': A + 'evl', '8': {'lv': 'ب', 'st': 'مكتسب'}}},
          'hw': {'12': {'d': {'2026-12-13': {'l': 2, 'r': A + 'hw'}}, 'p': {'8': {'2026-12-13': '✓'}}}}, 'pf': {'7': {'an': A + 'pf7', 'ob': [{'d': '2026-10-01', 'k': 'x', 't': A + 'ob'}]}, '8': {'an': A + 'pf8'}},
          'reg': {'v': [{'d': '2026-10-01', 'ty': 'زيارة توجيهية', 'in': 'مفتشة وهمية', 'tp': A + 'زيارة', 'dr': [{'t': A + 'توجيه', 'x': 0}]}], 'a': {'0': 1, '1': 1}}}
    PJ = "(window.__PJ||[])[0].id"
    PRE = """()=>{window.__A=[];window.alert=m=>__A.push(String(m));window.confirm=()=>true;window.prompt=()=>'معيار أ، معيار ب';window.__MODE='';
      window.__R0=fdb.ref;fdb.ref=function(p){const r=__R0.apply(this,arguments),o=r.once;r.once=function(){const m=__MODE;if((p||'').startsWith('tfile')){if(m==='fail')return Promise.reject(new Error('net'));if(m==='hang')return new Promise(()=>{});}return o.apply(r,arguments)};return r};
      __R0.call(fdb,'tfile/prj/'+%s).set({_t:1,s:{},ev:{'8':{nt:'أصل prj'}}});window.w=t=>new Promise(r=>setTimeout(r,t));window.tab=async(t,f)=>{tfTab(t);await w(260);if(f)await f();await w(120)}}""" % PJ
    DBJ = "()=>__R0.call(fdb,'tfile').once('value').then(s=>s.val())"
    V = "(i,v)=>{const e=document.getElementById(i);if(e)e.value=v}"
    # كل زر أو خانة يكتب في ملف الأستاذ: تعديل واحد للتلميذ 7 أو لخانة جديدة
    ED = [('الغيابات: عطلة وسبب وملاحظة', 'att', "tfHol('2026-11-02');tfRs('7','2026-12','جديد');tfYN('2026-12','جديد')"), ('الجنس', 'att', "tfGen('7','b')"),
          ('كثيرو الغياب', 'few', "tfFew('7','dec','جديد')"), ('شبكة التقويم: خانة', 'grid', "tfWk('12');await w(300);tfCell('7',0)"), ('شبكة التقويم: المعايير', 'grid', "tfCrit()"),
          ('بطاقة تلميذ جديدة', 'rem', "V('rmN','7');V('rmC','__o');V('rmC2','جديد');V('rmK','__o');V('rmK2','جديد');tfRemAdd()"), ('بطاقة تلميذ: النتيجة', 'rem', "tfRemRes('r8','جديد')"),
          ('مذكرة حصة', 'lp', "tfLp('k7','x','جديد')"), ('خلاصة الشهر', 'rep', "tfRepNote((document.getElementById('repNote')||{}).value+' جديد')"), ('سجل الدروس: تلميذ', 'les', "tfLesSet('k9','7',1)"),
          ('سجل الدروس: خانة', 'les', "tfLes('k9','n','جديد')"), ('الصعوبات: صف جديد', 'diff', "tfDiffAdd()"), ('صعوبات درس', 'diff', "ST_dfs();tfDfAdd()"), ('قائمة التحقق', 'chk', "tfChk(2,true)"),
          ('بطاقة المعلومات', 'idc', "idcSet('7','rn','جديد')"), ('التقييم: مستوى', 'evl', "tfEv('7',0,'lv','ج')"), ('التقييم: ملاحظة عامة', 'evl', "tfEv('7',0,'tx','جديد',1)"),
          ('المشروع', 'prj', "tfPjV('prj');tfPj(%s);await w(300);tfPjE(%s,'7','nt','جديد')" % (PJ, PJ)), ('الواجبات اليومية', 'prj', "tfPjV('hw');await w(300);tfHwC(12,'7','2026-12-13','✓')"),
          ('ملف التلميذ: خانة وسلوك', 'pf', "tfPfSet('7','sm','جديد');tfPfBh('7','هادئ',true)"), ('ملف التلميذ: ملاحظة', 'pf', "ob()"),
          ('سجلات الأستاذ: وثيقة', 'reg', "rgAdm(3,true)"), ('سجلات الأستاذ: زيارة', 'reg', "V('rv_tp','جديد');rgAdd('v')")]
    ED = [(n, t, js.replace('ST_dfs()', "tfDfS('لغة عربية');tfDfL('درس وهمي');await w(250)").replace('ob()', "V('ob_t','جديد');tfObAdd(([...document.querySelectorAll('button')].map(b=>(b.getAttribute('onclick')||'').match(/tfObAdd\\('(\\d+)'\\)/)).find(Boolean)||[])[1]||'7')")) for n, t, js in ED]
    GO = lambda t, js: "async()=>{const V=%s;await tab('%s',async()=>{%s});await w(200)}" % (V, t, js)
    marks = lambda d: sorted(set(re.findall(A + r'[\w]+', json.dumps(d, ensure_ascii=False)))) if d else []
    now = '2026-12-15T09:00:00Z'
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(tf=TF, local=None):
            pg = E.app(theme=th, seed={'tfile': tf}, now=now)
            pg.evaluate("o=>{Object.keys(localStorage).filter(k=>k.startsWith('tf_')).forEach(k=>localStorage.removeItem(k));Object.keys(o||{}).forEach(k=>localStorage.setItem('tf_'+k,JSON.stringify(o[k])))}", local or {})
            pg.evaluate(PRE); return pg
        body = lambda pg: pg.evaluate("()=>(document.getElementById('tfBody')||{}).innerText||''")
        def kept(d0, d1):   # كل ما كان محفوظًا بقي كما هو (الخانات الجديدة مسموحة)
            out = []
            def f(a, b, p):
                if isinstance(a, list): a = {str(i): x for i, x in enumerate(a)}
                if isinstance(b, list): b = {str(i): x for i, x in enumerate(b)}
                if isinstance(a, dict):
                    for k in a: f(a[k], b.get(k) if isinstance(b, dict) else None, p + '/' + k)
                elif a != b: out.append('%s: %s ← %s' % (p, b, a))
            f(d0, d1, ''); return out
        # 1) شبكة سليمة وهاتف جديد: كل تعديل يُحفظ ولا يمحو شيئًا
        pg = start(); pg.evaluate("tfOpen()"); pg.wait_for_timeout(500); no, lost = [], []
        for n, t, js in ED:
            d0 = pg.evaluate(DBJ); pg.evaluate(GO(t, js)); d1 = pg.evaluate(DBJ)
            if d0 == d1: no.append(n)
            k = [x for x in kept(d0, d1) if not any(z in x for z in ('repnote', '/rem/r8/res', 'grid'))]
            if k or marks(d0) != marks(d1): lost.append([n, k[:3], sorted(set(marks(d0)) - set(marks(d1)))])
        c('هاتف جديد وشبكة سليمة: كل تعديل من %d يُحفظ في السحابة' % len(ED), not no, no); c('هاتف جديد وشبكة سليمة: لا تعديل منها يمحو ما كان محفوظًا', not lost, lost)
        c('شبكة سليمة: لا شريط أحمر ولا رسالة رفض', not pg.query_selector('.tfnr') and not [a for a in pg.evaluate('__A') if 'لم يُحفظ' in a], pg.evaluate('__A'))
        c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # 2) ما كان لا يُقرأ من السحابة أصلًا يظهر الآن على هاتف جديد
        pg = start(); pg.evaluate("tfOpen()"); see = {}
        for t, q in (('reg', A + 'زيارة'), ('idc', None), ('rep', None)):
            pg.evaluate("t=>tab(t)", t); pg.wait_for_timeout(300); see[t] = q in body(pg) if q else pg.evaluate("()=>[...document.querySelectorAll('#tfBody input,#tfBody textarea')].map(e=>e.value).join('|')")
        c('هاتف جديد: «سجلات الأستاذ» وبطاقات المعلومات وخلاصة الشهر تظهر من السحابة', see['reg'] and A + 'ci7' in see['idc'] and A + 'ci8' in see['idc'] and A + 'repnote' in see['rep'], see)
        pg.context.close()
        # 3) القراءة فشلت: لا كتابة، والشريط يظهر، ثم تنجح فيُحفظ
        for loc, nm in ((None, 'هاتف جديد'), ({'reg': {'a': {'0': 1}}, 'gen': {'8': 'g'}, 'les': {'k8': {'d': '2026-10-01'}}, 'pf/7': {'an': 'قديم'}}, 'هاتف فيه نسخة قديمة')):
            pg = start(local=loc); d0 = pg.evaluate(DBJ); pg.evaluate("__MODE='fail';tfOpen()"); pg.wait_for_timeout(400); bad, bar = [], []
            for n, t, js in ED:
                pg.evaluate(GO(t, js)); d1 = pg.evaluate(DBJ)
                if d1 != d0: bad.append([n, kept(d0, d1)[:2]]); pg.evaluate("v=>__R0.call(fdb,'tfile').set(v)", d0)
                if not pg.query_selector('#tfBody .tfnr'): bar.append(t)
            c('القراءة فشلت، %s: لا شيء من %d تعديلًا يُكتب فوق السحابة' % (nm, len(ED)), not bad, bad); c('القراءة فشلت، %s: الشريط الأحمر في كل تبويب، ورسالة صريحة' % nm, not bar and any('لم يُحفظ هذا التغيير' in a for a in pg.evaluate('__A')), [bar, pg.evaluate('__A')[:3]])
            pg.evaluate("async()=>{const V=%s;await tab('reg');V('rv_tp','نص كتبته');rgAdd('v');await w(200)}" % V); c('الحفظ مرفوض، %s: ما كتبته في الخانة يبقى فيها' % nm, pg.evaluate("()=>(document.getElementById('rv_tp')||{}).value") == 'نص كتبته' and pg.evaluate(DBJ) == d0)
            pg.evaluate("__MODE='';__A=[]"); b = pg.evaluate("async()=>{const b=document.querySelector('.tfnr button');if(b)b.click();await w(500);const z=!!document.querySelector('.tfnr');rgAdm(3,true);await w(200);return [!!b,z]}"); d1 = pg.evaluate(DBJ)
            c('«أعد المحاولة»، %s: يختفي الشريط، ثم يُحفظ التعديل ولا يضيع شيء' % nm, b == [True, False] and str((d1['reg']['a'] if isinstance(d1['reg']['a'], dict) else {str(i): x for i, x in enumerate(d1['reg']['a'])}).get('3')) == '1' and not kept(d0, d1), [b, d1['reg'], kept(d0, d1)[:3]])
            c('لا أخطاء (%s)' % nm, not pg.errs, pg.errs[:3]); pg.context.close()
        # 4) الهاتف الأصلي فيه ما ليس في السحابة: يُضمّ مرة واحدة، ولا يعود ما حُذف
        L = {'reg': {'v': [dict(TF['reg']['v'][0]), {'d': '2026-11-09', 'ty': 'زيارة تثبيت', 'in': '', 'tp': 'زيارة الهاتف', 'dr': []}], 'a': {'4': 1}}, 'ci/7': {'fa': 'قديم', 'rn': '55'}}
        pg = start(local=L); pg.evaluate("tfOpen()"); pg.evaluate("tab('reg')"); pg.wait_for_timeout(300); pg.evaluate("tab('idc')"); pg.wait_for_timeout(300); d = pg.evaluate(DBJ); a = d['reg']['a']; a = a if isinstance(a, dict) else {str(i): x for i, x in enumerate(a)}
        c('أول فتح بعد التحديث: ما في الهاتف وحده يُضمّ إلى السحابة، بلا تكرار، والمختلف يبقى كما في السحابة', [x['tp'] for x in d['reg']['v']] == [A + 'زيارة', 'زيارة الهاتف'] and {k for k in a if a[k]} == {'0', '1', '4'} and d['ci']['7'] == {'fa': A + 'ci7', 'rn': '55'}, [d['reg'], d['ci']])
        pg.evaluate("__R0.call(fdb,'tfile/reg/v').set([%s])" % json.dumps(TF['reg']['v'][0], ensure_ascii=False)); pg.evaluate("tab('reg')"); pg.wait_for_timeout(300)
        c('الضمّ مرة واحدة: ما حُذف من جهاز آخر لا يعود', len(pg.evaluate(DBJ)['reg']['v']) == 1 and 'زيارة الهاتف' not in body(pg)); pg.context.close()
        # 5) ذاكرة الهاتف ممتلئة
        pg = start(); pg.evaluate("()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(String(k).startsWith('tf_'))throw new DOMException('q','QuotaExceededError');return o.call(this,k,v)}}"); pg.evaluate("tfOpen()"); d0 = pg.evaluate(DBJ)
        for i in (3, 14, 19, 21): pg.evaluate(GO(*ED[i][1:]))
        d1 = pg.evaluate(DBJ); c('ذاكرة الهاتف ممتلئة: الشبكة والبطاقة والملف والسجلات تُحفظ ولا يضيع منها شيء', not kept(d0, d1) and d0 != d1, kept(d0, d1)[:4]); pg.context.close()
        # 6) السحابة لا تجيب
        pg = start(local={'reg': TF['reg']}); d0 = pg.evaluate(DBJ); pg.evaluate("__MODE='hang';tfOpen();tfTab('reg')"); pg.wait_for_timeout(8600); t = body(pg); pg.evaluate("rgAdm(3,true)"); pg.wait_for_timeout(200)
        c('السحابة لا تجيب: بعد 8 ثوان تظهر سجلات الهاتف مع الشريط، ولا يُكتب شيء', A + 'زيارة' in t and pg.query_selector('.tfnr') is not None and pg.evaluate(DBJ) == d0, t[:200])
        o = pg.evaluate("()=>{const e=document.querySelector('.tfnr');if(!e)return null;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return [r.left>=0&&r.right<=innerWidth,s.backgroundColor,getComputedStyle(e.querySelector('div')).color,s.borderTopColor]}"); c('الشريط داخل الشاشة، أحمر، ونصه مقروء', bool(o) and o[0] and lum_gap(o[1], o[2]) > 4.5 and o[3] == 'rgb(220, 38, 38)' and o[1] == ('rgb(254, 242, 242)' if th == 'light' else 'rgb(69, 10, 10)'), o); pg.context.close()
        # 7) مخطط القسم
        RM = {'room': {'seat': {'rows': {'1': '7', '2': '8'}}, 'gn': {'0': A + 'مجموعة'}, 'note': A + 'ملاحظة', 'w0': 12, 'tasks': [A + 'مهمة'], 'duty': {'12': {'0': '7'}}}}; RJ = lambda pg: pg.evaluate(DBJ)['room']
        for loc, nm in ((None, 'هاتف جديد'), ({'seat': {'rows': {'1': '8'}}, 'note': 'قديم'}, 'نسخة هاتف قديمة')):
            pg = start(RM); pg.evaluate("v=>v&&localStorage.setItem('rm_data',JSON.stringify(v))", loc); d0 = RJ(pg); pg.evaluate("__MODE='fail';rmOpen()"); pg.wait_for_timeout(400); bar = pg.query_selector('.rmnr') is not None; f0 = pg.evaluate("()=>document.querySelector('#mfOv .rmsvg').innerHTML")
            pg.evaluate("async()=>{const q=s=>document.querySelector('#mfOv '+s),k=s=>{const e=q(s);if(e)e.dispatchEvent(new MouseEvent('click',{bubbles:true}))};k('[data-ra=auto]');await w(600);window.__F1=q('.rmsvg').innerHTML;k('[data-ra=clr]');await w(600);__RM.S.tab='chk';k('.rmtabs button:nth-child(3)');await w(100);k('[data-rc]');await w(600);const n=q('#rm_note');if(n){n.value='x';n.dispatchEvent(new Event('change',{bubbles:true}))}await w(700)}")
            c('مخطط القسم، القراءة فشلت، %s: شريط أحمر، ولا كتابة، والرسم يرجع كما كان' % nm, bar and RJ(pg) == d0 and pg.evaluate('__F1') == f0 and any('مخطط القسم' in a for a in pg.evaluate('__A')), [bar, RJ(pg)])
            pg.evaluate("__MODE='';document.querySelector('.rmnr button')&&document.querySelector('.rmnr button').click()"); pg.wait_for_timeout(300)
            pg.evaluate("()=>{const n=document.querySelector('#rm_note');if(n){n.value='جديد';n.dispatchEvent(new Event('change',{bubbles:true}))}}"); pg.wait_for_timeout(700); d1 = RJ(pg)
            c('مخطط القسم، «أعد المحاولة»، %s: يُحفظ التعديل ويبقى الجلوس والأسماء' % nm, not pg.query_selector('.rmnr') and d1['note'] == 'جديد' and not [x for x in kept(d0, d1) if 'note' not in x], d1); c('مخطط القسم: لا أخطاء (%s)' % nm, not pg.errs, pg.errs[:3]); pg.context.close()

def lum_gap(a, b):
    def L(s):
        v = [int(x) / 255 for x in re.findall(r'\d+', s)[:3]]; v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]; return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((L(a), L(b))); return (y + .05) / (x + .05)

# إغلاق التطبيق وهو دون إنترنت. حين ينفصل المتصفح الآلي عن صفحة يغلقها، يعود إليها الإنترنت لحظة قبل أن تموت، فترسل ما في
# طابورها إلى سحابتها الوهمية (وهي لها وحدها)، فيبدو أن ما كُتب ضاع. هنا تُقطع الصفحة عن سحابتها أولًا، ثم يعود الإنترنت عمدًا، ثم تُغلق
QUIT = "()=>{window.__DEAD=1;const h=()=>new Promise(()=>{});fdb.ref=()=>({once:h,set:h,update:h,remove:h,on(){},off(){},push:h,transaction:h})}"
def quit_off(pg): ctx = pg.context; pg.evaluate(QUIT); ctx.set_offline(False); pg.wait_for_timeout(150); pg.close()

# ---------- 21 ----------
# نموذج Firebase في الاختبار: دون إنترنت تبقى الكتابة في ذاكرة الصفحة وحدها، وتُرسل عند عودته ما دامت الصفحة مفتوحة، ولا تجيب القراءة
MARKS_PRE = """()=>{window.__A=[];window.alert=m=>__A.push(String(m));window.confirm=()=>true;window.__MODE='';window.__W=[];const HOLD=[];window.__R0=fdb.ref;
      window.addEventListener('online',()=>{if(!window.__DEAD)HOLD.splice(0).forEach(f=>f())});
      fdb.ref=function(p){const r=__R0.apply(this,arguments),o=r.once,tr=(p||'').startsWith('tfile/tres');
        if(tr)r.once=function(){if(__MODE==='fail')return Promise.reject(new Error('net'));if(__MODE==='hang')return new Promise(()=>{});if(!navigator.onLine)return new Promise(s=>HOLD.push(()=>s(o.apply(r,arguments))));return o.apply(r,arguments)};
        ['set','update','remove'].forEach(m=>{const f=r[m];if(tr)r[m]=function(v){if(__MODE==='deny')return Promise.reject({code:'PERMISSION_DENIED'});__W.push([m,m==='update'?Object.keys(v).sort():p]);const c=v===undefined?v:JSON.parse(JSON.stringify(v));if(!navigator.onLine)return new Promise(s=>HOLD.push(()=>s(f.call(r,c))));return f.call(r,c)}});return r}}"""
def t_marks(E, R):
    CL = {'u': 100, 'max': 10, 'd': {'t1': {'7': {'num': 8, 'mah': 7, 'note': 'ملاحظة أصلية'}, '8': {'num': 6, 'ora': 5, 'rea': 9}}, 't2': {'8': {'geo': 4}}, '_adm': {'t2': {'act': 'أصل إجراء'}}, '_rpt': {'t2': {'dif': 'أصل'}}}}
    PRE = MARKS_PRE
    DBJ = "()=>__R0.call(fdb,'tfile/tres').once('value').then(s=>s.val())"
    now = '2026-12-15T09:00:00Z'
    def flat(o, p=''):
        if isinstance(o, list): o = {str(i): v for i, v in enumerate(o)}
        if not isinstance(o, dict): return {p: o} if o is not None else {}
        out = {}
        for k in o: out.update(flat(o[k], p + '/' + str(k) if p else str(k)))
        return out
    def diff(a, b): a, b = flat(a), flat(b); return {k: b.get(k) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k) and k != 'u'}
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(cloud=CL, local=None, op=True, mode='', pg=None):
            if pg is None: pg = E.app(theme=th, seed={'tfile': {'tres': cloud} if cloud else {}}, now=now)
            pg.evaluate("o=>Object.keys(o||{}).forEach(k=>localStorage.setItem(k,JSON.stringify(o[k])))", local); pg.evaluate(PRE); pg.evaluate("m=>{__MODE=m}", mode)
            if op: pg.evaluate("trOpen()"); pg.wait_for_timeout(400)
            return pg
        def ty(pg, n, k, v, scope='#mfOv'):   # كتابة قيمة في خانة كما يفعل الأستاذ
            r = pg.evaluate("([q,v])=>{const i=document.querySelector(q);if(!i)return 'لا خانة';i.focus();i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}));i.blur();return i.value}", ['%s input[data-n="%s"][data-k="%s"]' % (scope, n, k), v]); pg.wait_for_timeout(750); return r
        see = lambda pg, n, k: pg.evaluate("q=>(document.querySelector(q)||{}).value", '#mfOv input[data-n="%s"][data-k="%s"]' % (n, k))
        db = lambda pg: pg.evaluate(DBJ); st = lambda pg: pg.evaluate("()=>[...document.querySelectorAll('#mfOv .tr-st')].map(e=>e.innerText).join(' ')")
        other = lambda pg, p, v: pg.evaluate("([p,v])=>__R0.call(fdb,'tfile/tres').update({[p]:v,u:Date.now()+5000})", [p, v])   # جهاز آخر
        dis = lambda pg: pg.evaluate("()=>{const L=[...document.querySelectorAll('#mfOv .tr-t input,#tr_mx')];return [L.length,L.filter(i=>i.disabled).length]}")
        press = lambda pg, x: pg.evaluate("x=>{const b=document.querySelector('#mfOv .tr-st button[data-x='+x+']');if(b)b.click();return !!b}", x)
        # 1) لم تصل العلامات بعد
        for mode, nm in (('hang', 'السحابة بطيئة'), ('fail', 'القراءة فشلت')):
            for loc, ph in ((None, 'هاتف جديد'), ({'tr_d': {'t1': {'7': {'num': 3}}}, 'tr_u': 50}, 'نسخة هاتف قديمة')):
                if mode == 'fail' and loc: continue
                pg = start(local=loc, mode=mode); t0 = st(pg); D = dis(pg); ty(pg, '7', 'geo', '5'); w = pg.evaluate('__W')
                c('%s، %s: لا كتابة في السحابة، والخانات موقوفة' % (nm, ph), db(pg) == CL and not w and D[0] > 10 and D[0] == D[1], [diff(CL, db(pg)), w, D])
                if mode == 'hang': c('%s، %s: تظهر «جارٍ جلب العلامات»' % (nm, ph), 'جارٍ جلب العلامات' in t0, t0); pg.wait_for_timeout(7600)
                c('%s، %s: ثم رسالة صريحة وزر «أعد المحاولة»' % (nm, ph), 'لم تصل العلامات' in st(pg) and 'أعد المحاولة' in st(pg), st(pg))
                pg.evaluate("__MODE=''"); b = press(pg, 're'); pg.wait_for_timeout(400); D = dis(pg); ty(pg, '7', 'geo', '5')
                c('«أعد المحاولة»، %s، %s: تظهر العلامات وتُفتح الكتابة، ويُحفظ الجديد وحده' % (nm, ph), b and D[1] == 0 and see(pg, '8', 'num') == '6' and see(pg, '7', 'num') == '8' and diff(CL, db(pg)) == {'d/t1/7/geo': 5}, [b, D, see(pg, '7', 'num'), diff(CL, db(pg))])
                c('لا أخطاء (%s، %s)' % (nm, ph), not pg.errs, pg.errs[:3]); pg.context.close()
        # 2) شبكة سليمة: كل خانة تُكتب وحدها، وجهاز آخر يكتب في الوقت نفسه
        pg = start(); other(pg, 'd/t1/8/mes', 2); other(pg, 'd/t3/7/num', 9); ty(pg, '7', 'geo', '5,5')
        c('جهازان معًا: علامتي تُحفظ، وعلامات الجهاز الآخر تبقى', diff(CL, db(pg)) == {'d/t1/7/geo': 5.5, 'd/t1/8/mes': 2, 'd/t3/7/num': 9}, diff(CL, db(pg)))
        w = pg.evaluate('__W'); c('الكتابة لمسار الخانة وحده، لا للملف كله', w == [['update', ['d/t1/7/geo', 'u']]], w); c('الحالة: «محفوظة في السحابة»', 'محفوظة في السحابة' in st(pg), st(pg)); pg.context.close()
        pg = start(); bad = []
        def step(nm, want, f):
            a = db(pg); f(); pg.wait_for_timeout(750); g = diff(a, db(pg)); (g == want) or bad.append([nm, g, want])
        fld = lambda q, v: pg.evaluate("([q,v])=>{const i=document.querySelector(q);if(!i)throw new Error('لا خانة '+q);i.focus();i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}));i.blur()}", [q, v])
        step('علامة', {'d/t1/8/geo': 7}, lambda: ty(pg, '8', 'geo', '7')); step('مسح علامة', {'d/t1/7/num': None}, lambda: ty(pg, '7', 'num', '')); step('ملاحظة', {'d/t1/8/note': 'جديدة'}, lambda: fld('#mfOv input.ntx[data-n="8"]', 'جديدة'))
        step('مسح ملاحظة', {'d/t1/7/note': None}, lambda: fld('#mfOv input.ntx[data-n="7"]', '')); step('النقطة من 20', {'max': 20}, lambda: fld('#tr_mx', '20')); step('علامة من 20', {'d/t1/8/isl': 15}, lambda: ty(pg, '8', 'isl', '15')); step('رجوع إلى 10', {'max': 10}, lambda: fld('#tr_mx', '10'))
        pg.evaluate("document.getElementById('tr_ce').click()"); pg.wait_for_timeout(300); step('ورقة التقويم المستمر', {'d/t1/7/kht': 6}, lambda: ty(pg, '7', 'kht', '6')); step('ورقة التقويم: مسح', {'d/t1/8/rea': None}, lambda: ty(pg, '8', 'rea', '')); step('علامة منخفضة', {'d/t1/7/mah': 1}, lambda: ty(pg, '7', 'mah', '1'))
        pg.evaluate("ovBack()"); pg.wait_for_timeout(200); pg.evaluate("document.getElementById('tr_an').click()"); pg.wait_for_timeout(500)
        q = pg.evaluate("()=>(document.querySelector('input.an-in')||{getAttribute(){}}).getAttribute('data-n')")
        step('معدل سابق', {'d/t1/7/pav': 6.5}, lambda: fld('input[data-pav="7"]', '6,5')); step('السبب', {'d/t1/%s/why' % q: 'سبب'}, lambda: fld('input.an-in[data-f=why]', 'سبب')); step('الإجراء', {'d/t1/%s/act' % q: 'إجراء'}, lambda: fld('input.an-in[data-f=act]', 'إجراء'))
        step('نموذج الإدارة', {'d/_adm/t1/act': 'نص'}, lambda: fld('textarea.an-ta', 'نص')); f = pg.evaluate("()=>(document.querySelector('textarea.an-tb')||{getAttribute(){}}).getAttribute('data-f')"); step('تقرير الإنجاز', {'d/_rpt/t1/%s' % f: 'نص تقرير'}, lambda: fld('textarea.an-tb', 'نص تقرير'))
        c('كل أنواع الخانات (17 تعديلًا) تُحفظ كل واحدة وحدها، والمسح يمسح خانته فقط', not bad, bad); c('لا أخطاء في الشاشات الثلاث', not pg.errs, pg.errs[:3]); pg.context.close()
        # 3) الكتابة دون إنترنت ثم عودته والتطبيق مفتوح
        pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(200); ty(pg, '7', 'geo', '5'); ty(pg, '7', 'num', '9'); s = st(pg)
        c('دون إنترنت: العلامة تبقى ظاهرة، والرسالة تقول كم تعديلًا ينتظر', see(pg, '7', 'geo') == '5' and see(pg, '7', 'num') == '9' and 'لا إنترنت' in s and '2' in s and db(pg) == CL, [s, diff(CL, db(pg))])
        other(pg, 'd/t1/8/mes', 2); pg.context.set_offline(False); pg.wait_for_timeout(700)
        c('عاد الإنترنت: تُرسل وحدها، وعلامة الجهاز الآخر تبقى وتظهر', diff(CL, db(pg)) == {'d/t1/7/geo': 5, 'd/t1/7/num': 9, 'd/t1/8/mes': 2} and see(pg, '8', 'mes') == '2' and 'محفوظة في السحابة' in st(pg), [diff(CL, db(pg)), st(pg)]); pg.context.close()
        # 4) دون إنترنت ثم أُغلق التطبيق
        for cl, nm in ((CL, 'لا أحد غيّر شيئًا'), (dict(CL, u=99999999999999, d=dict(CL['d'], t3={'8': {'num': 1}})), 'جهاز آخر كتب بعدها')):
            pg = start(); ctx = pg.context; ctx.set_offline(True); pg.wait_for_timeout(200); ty(pg, '7', 'geo', '5'); quit_off(pg)
            p2 = E.app(theme=th, seed={'tfile': {'tres': cl}}, now=now, ctx=ctx); p2.evaluate(PRE); p2.wait_for_timeout(1800); d1 = diff(cl, db(p2)); p2.evaluate("trOpen()"); p2.wait_for_timeout(500)
            c('كُتبت دون إنترنت وأُغلق التطبيق، %s: تُرسل وحدها عند فتحه، قبل فتح الورقة' % nm, d1 == {'d/t1/7/geo': 5}, d1); c('... وتظهر في الورقة (%s)' % nm, see(p2, '7', 'geo') == '5', see(p2, '7', 'geo')); ctx.close()
        # 5) الخانة نفسها تغيّرت في جهاز آخر أثناء الانقطاع
        for go in ('my', 'ok'):
            pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(200); ty(pg, '7', 'num', '9'); other(pg, 'd/t1/7/num', 4); pg.context.set_offline(False); pg.wait_for_timeout(700); s = st(pg); a = db(pg)
            if go == 'my': c('الخانة نفسها من جهازين: لا تُمحى علامة الجهاز الآخر بصمت، وتظهر القيمتان', a['d']['t1']['7']['num'] == 4 and see(pg, '7', 'num') == '4' and 'قيمتان مختلفتان (1)' in s and 'ضع 9' in s and 'في السحابة 4' in s, [a['d']['t1']['7'], s])
            b = press(pg, go); pg.wait_for_timeout(500); v = db(pg)['d']['t1']['7']['num']; c('«%s» يعمل، وتختفي القائمة' % ('ضع 9' if go == 'my' else 'راجعتها'), b and v == (9 if go == 'my' else 4) and see(pg, '7', 'num') == str(v) and 'قيمتان' not in st(pg), [v, st(pg)]); pg.context.close()
        # 6) أول فتح بعد التحديث: علامات بقيت في الهاتف من نسخة سابقة ولم تصل
        old = {'t1': {'7': {'num': 8, 'mah': 7, 'geo': 3, 'note': 'ملاحظة أصلية'}, '8': {'num': 10, 'ora': 5, 'rea': 9}}}
        for u, nm in ((200, 'الهاتف أحدث'), (50, 'السحابة أحدث')):
            pg = start(local={'tr_d': old, 'tr_u': u, 'tr_max': 10}); pg.wait_for_timeout(300); g = diff(CL, db(pg)); s = st(pg)
            c('أول فتح بعد التحديث، %s: لا شيء يُمحى، وما في الهاتف وحده لا يُرمى' % nm, g == ({'d/t1/7/geo': 3} if u == 200 else {}) and 'ضع 10' in s and ('ضع 3' in s) == (u == 50), [g, s])
            press(pg, 'ok'); pg.evaluate("ovBack();trOpen()"); pg.wait_for_timeout(500); c('... مرة واحدة فقط (%s)' % nm, 'قيمتان' not in st(pg) and see(pg, '8', 'num') == '6', st(pg)); pg.context.close()
        pg = start(cloud=None, local={'tr_d': old, 'tr_u': 5}); pg.wait_for_timeout(300); c('السحابة فارغة وفي الهاتف علامات: تُرفع كلها', flat(old) == {k[2:]: v for k, v in flat(db(pg) or {}).items() if k.startswith('d/')}, db(pg)); pg.context.close()
        # 7) السحابة ترفض، وذاكرة الهاتف ممتلئة، وقائمة على شكل مصفوفة
        pg = start(); pg.evaluate("__MODE='deny'"); ty(pg, '7', 'geo', '5'); s = st(pg); pg.evaluate("__MODE=''"); b = press(pg, 're'); pg.wait_for_timeout(500)
        c('السحابة رفضت الحفظ: رسالة صريحة، والعلامة باقية، و«أعد المحاولة» يرسلها', 'لم تقبل السحابة' in s and see(pg, '7', 'geo') == '5' and b and diff(CL, db(pg)) == {'d/t1/7/geo': 5}, [s, diff(CL, db(pg))]); pg.context.close()
        pg = start(); pg.evaluate("()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(String(k).startsWith('tr_'))throw new DOMException('q','QuotaExceededError');return o.call(this,k,v)}}"); pg.context.set_offline(True); pg.wait_for_timeout(200); ty(pg, '7', 'geo', '5'); s = st(pg)
        c('ذاكرة الهاتف ممتلئة دون إنترنت: تحذير من إغلاق التطبيق', 'ذاكرة الهاتف ممتلئة' in s and 'لا تغلق' in s, s); pg.context.set_offline(False); pg.wait_for_timeout(600); pg.evaluate("document.getElementById('tr_ce').click()"); pg.wait_for_timeout(300); ty(pg, '8', 'kht', '6')
        c('... وتُرسل عند عودته، ولا يضيع شيء من بقية الورقة', diff(CL, db(pg)) == {'d/t1/7/geo': 5, 'd/t1/8/kht': 6} and see(pg, '7', 'mah') == '7', [diff(CL, db(pg)), see(pg, '7', 'mah')]); pg.context.close()
        AL = {'u': 100, 'max': 10, 'd': {'t1': [None] * 7 + [{'num': 8}, {'num': 6}]}}; pg = start(cloud=AL); ty(pg, '7', 'geo', '5'); c('أرقام التلاميذ على شكل مصفوفة من Firebase: تُقرأ وتُكتب خانة واحدة', diff(AL, db(pg)) == {'d/t1/7/geo': 5} and see(pg, '8', 'num') == '6', diff(AL, db(pg))); pg.context.close()
        # 8) الشكل
        pg = start(mode='fail'); o = pg.evaluate("()=>{const e=document.querySelector('#mfOv .tr-s1');if(!e)return null;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return [r.left>=0&&r.right<=innerWidth,s.backgroundColor,s.color]}"); c('الشريط داخل الشاشة ونصه مقروء', bool(o) and o[0] and lum_gap(o[1], o[2]) > 4.5, o); pg.context.close()
        # 9) علامة أُرسلت ولم يصل تأكيدها، ثم كُتب غيرها في الخانة نفسها
        SENT = "()=>{const o=fdb.ref;window.__L=[];window.__ACK=[];fdb.ref=function(p){const r=o.apply(this,arguments);if((p||'').startsWith('tfile/tres')){const u=r.update;r.update=function(v){if(__MODE!=='late')return u.apply(r,arguments);const c=JSON.parse(JSON.stringify(v));return new Promise(k=>{__L.push(()=>__R0.call(fdb,p).update(c));__ACK.push(k)})}}return r}}"; go = lambda pg: pg.evaluate("()=>{__MODE='';return Promise.all(__L.splice(0).map(f=>f())).then(()=>1)}")
        def put(pg, k, v): (pg.evaluate("v=>{const i=document.querySelector('#tr_mx');i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}));i.blur()}", v), pg.wait_for_timeout(750)) if k == 'max' else ty(pg, '7', k, v)
        def lost(pg, k, *vals):    # كل قيمة تُرسل ولا يصل تأكيدها، والأخيرة تُكتب بعد انقطاع الشبكة
            pg.evaluate(SENT); pg.evaluate("__MODE='late'")
            for v in vals[:-1]: put(pg, k, v)
            pg.context.set_offline(True); pg.wait_for_timeout(200); put(pg, k, vals[-1])
        for k, vals, nm in (('num', ('5', '9'), 'علامة واحدة'), ('num', ('5', '', '9'), 'علامة ثم مسحها'), ('num', ('5', '8'), 'ثم رجوع إلى العلامة الأصلية'), ('max', ('20', '40'), '«النقطة من»')):
            pg = start(); path = 'max' if k == 'max' else 'd/t1/7/num'
            if k == 'max' and not pg.evaluate("()=>[...document.querySelector('#tr_mx').options].some(o=>o.value==='40')"): vals = ('20', '10')
            lost(pg, k, *vals); n = pg.evaluate('__L.length'); q = pg.evaluate("p=>(JSON.parse(localStorage.getItem('tr_q')||'{}')[p]||{}).s", path); go(pg); pg.context.set_offline(False); pg.wait_for_timeout(1000); pg.evaluate("__ACK.splice(0).forEach(f=>f())"); pg.wait_for_timeout(500); g = diff(CL, db(pg)); w = int(vals[-1]); s = st(pg)
            c('أُرسلت ولم تُؤكَّد (%s)، ثم كُتب غيرها: يصل آخر ما كُتب، ولا تعارض' % nm, n >= len(vals) - 1 and q == [int(v) if v else None for v in vals[:-1]] and g == ({} if w == flat(CL)[path] else {path: w}) and 'مختلفتان' not in s and 'محفوظة في السحابة' in s, [n, q, g, s]); pg.context.close()
        def cloud(**k): o = json.loads(json.dumps(CL)); o['d']['t1']['7'].update(k); return o
        for cl, nm, want in ((cloud(num=5), 'وصلت الأولى', 1), (cloud(num=5, geo=3), 'وصلت الأولى وكتب جهاز آخر في خانة غيرها', 1), (CL, 'لم تصل الأولى', 1), (cloud(num=4), 'وكتب جهاز آخر في الخانة نفسها', 0)):
            pg = start(); lost(pg, 'num', '5', '9'); ctx = pg.context; quit_off(pg)
            p2 = E.app(theme=th, seed={'tfile': {'tres': cl}}, now=now, ctx=ctx); p2.evaluate(PRE); p2.wait_for_timeout(2000); g = diff(cl, db(p2)); p2.evaluate("trOpen()"); p2.wait_for_timeout(600); s = st(p2)
            if want: c('أُغلق التطبيق قبل وصول التأكيد، %s: يصل آخر ما كُتب، ولا تعارض' % nm, g == {'d/t1/7/num': 9} and see(p2, '7', 'num') == '9' and 'مختلفتان' not in s, [g, s])
            else: c('أُغلق التطبيق قبل وصول التأكيد، %s: يبقى التعارض الحقيقي ظاهرًا' % nm, g == {} and see(p2, '7', 'num') == '4' and 'مختلفتان (1)' in s and 'ضع 9' in s, [g, s])
            ctx.close()
        # القراءة قد تُظهر ما أرسله الهاتف قبل أن تؤكده السحابة: لا يُنسى حتى التأكيد
        pg = start(); pg.evaluate(SENT); pg.evaluate("__MODE='late'"); ty(pg, '7', 'num', '5'); other(pg, 'd/t1/7/num', 5); pg.evaluate("window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(500); pg.context.set_offline(True); pg.wait_for_timeout(200); ty(pg, '7', 'num', '9'); ctx = pg.context; quit_off(pg)
        p2 = E.app(theme=th, seed={'tfile': {'tres': CL}}, now=now, ctx=ctx); p2.evaluate(PRE); p2.wait_for_timeout(2000); g = diff(CL, db(p2)); p2.evaluate("trOpen()"); p2.wait_for_timeout(600); s = st(p2); c('ظهرت العلامة في القراءة قبل التأكيد ثم لم تصل، وأُغلق التطبيق: يصل آخر ما كُتب، ولا تعارض', g == {'d/t1/7/num': 9} and 'مختلفتان' not in s, [g, s]); ctx.close()

# ---------- 22 ----------
def t_marknum(E, R):
    CL = {'u': 100, 'max': 10, 'd': {'t1': {'7': {'num': 8, 'mah': 7, 'pav': 6, 'note': 'ملاحظة 95'}, '8': {'num': 6, 'mah': 1}}, 't2': {'8': {'geo': 4}}}}
    DBJ = "()=>__R0.call(fdb,'tfile/tres').once('value').then(s=>s.val())"; now = '2026-12-15T09:00:00Z'
    OUT = {'#tr_pr': 'طباعة النتائج', '#tr_ex': 'التصدير', '#ce_pr': 'طباعة التقويم المستمر', '#an_pr': 'طباعة التحليل', '#adm_pr': 'نموذج الإدارة', '#rpt_pr': 'تقرير الإنجاز', '#an_pfa': 'بطاقات الكل'}
    SPY = "()=>{window.__P=0;window.print=()=>{__P++};const c=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){if(this.download){__P++;return}return c.call(this)}}"
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(cloud=CL, mode='', local=None):
            pg = E.app(theme=th, seed={'tfile': {'tres': cloud}}, now=now); pg.evaluate("o=>Object.keys(o||{}).forEach(k=>localStorage.setItem(k,JSON.stringify(o[k])))", local); pg.evaluate(MARKS_PRE); pg.evaluate(SPY)
            pg.evaluate("m=>{__MODE=m;window.__C=[];window.__YES=true;window.confirm=t=>{__C.push(String(t));return __YES}}", mode); pg.evaluate("trOpen()"); pg.wait_for_timeout(400); return pg
        def ty(pg, q, v): r = pg.evaluate("([q,v])=>{__A=[];__W=[];const i=document.querySelector(q);if(!i)return 'لا خانة';i.focus();i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}));const s=i.value;i.blur();return s}", [q, v]); pg.wait_for_timeout(700); return r
        db = lambda pg: pg.evaluate(DBJ)['d']['t1']['7']; al = lambda pg: ' '.join(pg.evaluate('__A'))
        opn = lambda pg, b: (pg.evaluate("b=>document.querySelector(b).click()", b), pg.wait_for_timeout(500))
        # 1 و2) الأرقام العربية، والحروف، وما فوق الحد: في الشاشات الثلاث
        for scr, b, q, k, old in (('النتائج', None, '#mfOv input[data-n="7"][data-k="num"]', 'num', 8), ('التقويم المستمر', '#tr_ce', '#mfOv input[data-n="7"][data-k="mah"]', 'mah', 7), ('التحليل: المعدل السابق', '#tr_an', 'input[data-pav="7"]', 'pav', 6)):
            pg = start(); b and opn(pg, b); bad = []
            for v, w in (('٧', 7), ('٩٫٥', 9.5), ('۶', 6), ('5,5', 5.5), ('٨،٢٥', 8.25), (' 4 ', 4), ('10', 10), ('0', 0), ('\u200f٣', 3)):
                f = ty(pg, q, v); g = db(pg).get(k); (g == w and float(f) == w and not al(pg)) or bad.append([v, f, g, al(pg)])
            c('%s: ٧ مثل 7، والفاصلة العربية والفرنسية مثل النقطة' % scr, not bad, bad)
            ty(pg, q, str(old)); bad = []
            for v in ('abc', 'ثمانية', '8.5.5', '7/10', '-3', '95', '٩٥', '10.01', '11', '8ب', '1e1', '.', '+5'):
                f = ty(pg, q, v); (db(pg).get(k) == old and f == str(old) and not pg.evaluate('__W') and 'لم تُقبل' in al(pg) and 'من 0 إلى 10' in al(pg) and 'العلامة القديمة: %d' % old in al(pg)) or bad.append([v, f, db(pg).get(k), al(pg)])
            c('%s: الحروف وما فوق الحد تُرفض مع تنبيه، وتبقى العلامة القديمة بلا كتابة' % scr, not bad, bad)
            f = ty(pg, q, ''); c('%s: إفراغ الخانة ما زال يمسح العلامة، بلا تنبيه' % scr, k not in db(pg) and f == '' and not al(pg), [db(pg), f, al(pg)])
            f = ty(pg, q, '95'); c('%s: قيمة مرفوضة في خانة فارغة: تبقى فارغة' % scr, k not in db(pg) and f == '' and 'بقيت الخانة فارغة' in al(pg), [db(pg), f, al(pg)]); c('%s: لا أخطاء' % scr, not pg.errs, pg.errs[:3]); pg.context.close()
        # 3) «النقطة من»
        pg = start(); mx = lambda: pg.evaluate("()=>document.getElementById('tr_mx').value"); pg.evaluate("__YES=false"); ty(pg, '#tr_mx', '20'); t = ' '.join(pg.evaluate('__C'))
        c('«النقطة من»: يطلب تأكيدًا يقول إن العلامات لا تتحوّل وكم عددها', 'من 10 إلى 20' in t and 'لا تتحوّل' in t and 'الفصول الثلاثة' in t and 'المكتوبة: 5' in t, t)
        c('«النقطة من»، إلغاء: لا شيء يتغير، والقائمة ترجع إلى 10', mx() == '10' and pg.evaluate(DBJ) == CL and not pg.evaluate('__W'), [mx(), pg.evaluate(DBJ)])
        pg.evaluate("__YES=true"); ty(pg, '#tr_mx', '20'); d = pg.evaluate(DBJ); c('«النقطة من»، موافقة: تصير 20 والعلامات كما هي', mx() == '20' and d['max'] == 20 and d['d'] == CL['d'], d)
        f = ty(pg, '#mfOv input[data-n="7"][data-k="num"]', '١٥'); g = ty(pg, '#mfOv input[data-n="8"][data-k="num"]', '21'); c('من 20: تُقبل ١٥ وتُرفض 21', f == '15' and db(pg)['num'] == 15 and g == '6' and 'من 0 إلى 20' in al(pg), [f, g, al(pg)])
        pg.evaluate("__C=[]"); ty(pg, '#tr_mx', '10'); t = ' '.join(pg.evaluate('__C')); c('الرجوع إلى 10: يذكر عدد العلامات فوق 10، ولا يغيّرها', 'فوق 10: 1' in t and db(pg)['num'] == 15 and pg.evaluate(DBJ)['max'] == 10, [t, db(pg)]); c('«النقطة من»: لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # 4) الطباعة والتصدير قبل وصول العلامات
        LOC = {'tr_d': CL['d'], 'tr_u': 100, 'tr_max': 10}; pg = start(mode='fail', local=LOC)
        def tryall():
            o = {}
            for b, L in ((None, ['#tr_pr', '#tr_ex']), ('#tr_ce', ['#ce_pr']), ('#tr_an', ['#an_pr', '#adm_pr', '#an_pfa', '#rpt_pr'])):
                b and opn(pg, b)
                for q in L:
                    pg.evaluate("()=>{__P=0;__A=[]}"); e = pg.evaluate("q=>{const b=document.querySelector('#mfOv '+q);if(!b)return null;const d=b.disabled;b.click();b.onclick&&d&&b.onclick();return d}", q); pg.wait_for_timeout(10500 if q == '#rpt_pr' and e is False else 500); o[q] = [e, pg.evaluate('__P'), al(pg)]; pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
                b and (pg.evaluate("ovBack()"), pg.wait_for_timeout(200))
            return o
        o = tryall(); c('قبل وصول العلامات: 7 أزرار طباعة وتصدير متوقفة، ولا يخرج شيء ولو استُدعيت', all(o[q][0] is True and o[q][1] == 0 and 'لم تصل العلامات' in o[q][2] for q in OUT), {OUT[q]: o[q] for q in OUT if not (o[q][0] is True and o[q][1] == 0)})
        pg.evaluate("__MODE=''"); pg.evaluate("()=>{const b=document.querySelector('#mfOv .tr-st button[data-x=re]');b&&b.click()}"); pg.wait_for_timeout(500); o = tryall()
        c('بعد وصولها: الأزرار كلها تعمل', all(o[q][0] is False and o[q][1] >= 1 for q in OUT), {OUT[q]: o[q] for q in OUT if not (o[q][0] is False and o[q][1] >= 1)}); c('الطباعة: لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(200); pg.evaluate("()=>{__P=0;document.getElementById('tr_pr').click()}"); pg.wait_for_timeout(300); c('انقطع الإنترنت بعد وصول العلامات: الطباعة تبقى متاحة', pg.evaluate('__P') == 1); pg.context.close()

# ---------- 23 ----------
def t_rptback(E, R):
    SD = {'tfile': {'tres': {'u': 1, 'max': 10, 'd': {'t1': {'7': {'num': 8, 'ora': 7}, '8': {'num': 3, 'ora': 4}}}}}}
    TOP = "()=>{const o=document.getElementById('mfOv');return [o&&o.getAttribute('data-t'),!!o&&getComputedStyle(o).display!=='none',!!o&&!!o.__mk,(window.__OVS||[]).length]}"
    AN = ['تحليل نتائج الفصل', True, True, 1]
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(hang=False):
            pg = E.app(theme=th, seed=SD, now='2026-12-15T09:00:00Z')
            pg.evaluate("()=>{window.alert=()=>{};window.__P=[];window.print=()=>{const r=document.getElementById('dnPrintRoot');__P.push(r?r.innerText:'')}}")
            pg.evaluate("trOpen()"); pg.wait_for_timeout(500); pg.evaluate("document.querySelector('#tr_an').click()"); pg.wait_for_timeout(500)
            if hang: pg.evaluate("()=>{const o=fdb.ref;fdb.ref=function(p){const r=o.apply(this,arguments);if(p!=='certs'&&p!=='tfile/pjsub'&&!(p||'').startsWith('tfile/tres'))r.once=()=>new Promise(()=>{});return r}}")
            pg.evaluate("()=>{const o=document.getElementById('mfOv');o.__mk=1;const b=o.querySelector('.vbody');b.scrollTop=300;window.__S=b.scrollTop;window.__pv=window.__PV}"); return pg
        sc = lambda pg: pg.evaluate("()=>{const b=document.querySelector('#mfOv .vbody');return !!b&&window.__S>0&&b.scrollTop===window.__S}")
        pg = start(); pg.evaluate("document.querySelector('#rpt_pr').click()"); a0 = pg.evaluate(TOP); pg.wait_for_timeout(1500); a1 = pg.evaluate(TOP); s1 = sc(pg); P = pg.evaluate('__P'); pg.evaluate("window.dispatchEvent(new Event('afterprint'))"); pg.wait_for_timeout(300); a2 = pg.evaluate(TOP)
        c('«تقرير الإنجاز»: التحليل يبقى ظاهرًا أثناء جمع البيانات', a0 == AN, a0); c('... وأثناء الطباعة وبعدها: الشاشة نفسها، لا الرئيسية', a1 == AN and a2 == AN, [a1, a2]); c('... وفي الموضع نفسه من الصفحة، وبالتكبير نفسه', s1 and sc(pg) and pg.evaluate("window.__PV===window.__pv"))
        c('... والتقرير خرج مرة واحدة وفيه أقسامه', len(P) == 1 and 'طريقة العمل' in P[0] and 'الأستاذ سعيد' in P[0], [len(P), (P or [''])[0][:200]])
        c('الزر يرجع كما كان، ولا تبقى حاوية ولا ورقة مخفية', pg.evaluate("()=>{const b=document.querySelector('#rpt_pr');return !!b&&!b.disabled&&!/أجمع/.test(b.textContent)&&!document.getElementById('remHid')&&!document.getElementById('dnPrintRoot')&&!document.body.classList.contains('dnp')}"))
        pg.evaluate("()=>{const b=document.querySelector('#rpt_pr');b&&b.click()}"); pg.wait_for_timeout(1500); pg.evaluate("window.dispatchEvent(new Event('afterprint'))"); c('طباعة ثانية: تعمل وتبقى الشاشة', len(pg.evaluate('__P')) == 2 and pg.evaluate(TOP) == AN, pg.evaluate(TOP))
        pg.evaluate("ovBack()"); pg.wait_for_timeout(300); t = pg.evaluate(TOP); pg.evaluate("()=>{const i=document.querySelector('#mfOv input[data-n=\"7\"][data-k=\"geo\"]');if(i){i.value='5';i.dispatchEvent(new Event('change',{bubbles:true}))}}"); pg.wait_for_timeout(500)
        c('«رجوع» بعدها يفتح النتائج، والكتابة فيها تُحفظ', t[0] == 'نتائج اختبارات وتقويمات' and t[1] and pg.evaluate("()=>fdb.ref('tfile/tres/d/t1/7/geo').once('value').then(s=>s.val())") == 5, t); c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # السحابة لا تجيب عن سجل المعالجة: يخرج التقرير بعد 9 ثوان دونه
        pg = start(True); pg.evaluate("document.querySelector('#rpt_pr').click()"); pg.wait_for_timeout(1000); a0 = pg.evaluate(TOP); pg.wait_for_timeout(9000); c('سجل المعالجة لا يصل: التحليل يبقى، والتقرير يخرج بعد 9 ثوان', a0 == AN and pg.evaluate(TOP) == AN and len(pg.evaluate('__P')) == 1, [a0, pg.evaluate(TOP), len(pg.evaluate('__P'))]); pg.context.close()
        # شاشة «الدعم والمعالجة» العادية وتقريرها لم تتغير
        pg = E.app(theme=th, seed=SD, now='2026-12-15T09:00:00Z'); pg.evaluate("remOpen()"); pg.wait_for_timeout(600); a = pg.evaluate("()=>{const o=document.getElementById('mfOv');return [o&&o.getAttribute('data-t'),o?o.querySelector('.vbody').innerText.length>50:false]}"); pg.evaluate("remOpen('dom')"); pg.wait_for_timeout(600); b = pg.evaluate("()=>document.getElementById('mfOv').getAttribute('data-t')")
        h = pg.evaluate("()=>new Promise(r=>{remOpen('html',r);setTimeout(()=>r(''),8000)})"); c('شاشتا «الدعم والمعالجة» و«ميادين اللغة» كما كانتا، ونص ملف العمل يُجمع', a == ['🩺 الدعم والمعالجة', True] and b == '🎯 ميادين اللغة' and len(h) > 200 and '<h3' in h and not pg.errs, [a, b, len(h), pg.errs[:2]]); pg.context.close()

# ---------- 24: حفظ الكراس اليومي ----------
def t_notebook(E, R):
    D = '2026-12-15'; now = '2026-12-15T09:00:00Z'
    ROWS = [{'p': 'm', 'n': 'رياضيات', 'd': 45}, {'p': 'm', 'n': 'فهم المنطوق', 'd': 45}, {'p': 'a', 'n': 'تربية علمية', 'd': 45}]
    DAY = {'f': {'m0_t': 'درس 1', 'm1_t': 'درس 2', 'm1_o': 'هدف 2'}, 'n': 'ملاحظة أصلية', 'idx': 2, 'rows': ROWS}
    PRE = MARKS_PRE.replace("startsWith('tfile/tres')", "startsWith('daily_nb')"); W = "p=>__R0.call(fdb,p||'daily_nb/%s').once('value').then(s=>s.val())" % D
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(cloud=DAY, local=None, mode='', op=True, more=None):
            pg = E.app(theme=th, seed={'daily_nb': dict({D: cloud} if cloud else {}, **(more or {}))}, now=now)
            pg.evaluate("o=>Object.keys(o||{}).forEach(k=>localStorage.setItem(k,JSON.stringify(o[k])))", local); pg.evaluate(PRE); pg.evaluate("m=>{__MODE=m}", mode)
            if op: pg.evaluate("dnOpen(2)"); pg.wait_for_timeout(500)
            return pg
        def ty(pg, k, v, w=1500):    # كتابة كما يفعل الأستاذ، إن كانت الخانة مفتوحة
            r = pg.evaluate("([k,v])=>{const e=document.querySelector(k==='n'?'#dn_note':'#dnSheet .dnf[data-k='+k+']');if(!e)return 'لا خانة';if(e.disabled)return 'موقوفة';e.focus();e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));e.blur();return 'كُتبت'}", [k, v]); pg.wait_for_timeout(w); return r
        see = lambda pg, k: pg.evaluate("k=>(document.querySelector(k==='n'?'#dn_note':'#dnSheet .dnf[data-k='+k+']')||{}).value", k)
        db = lambda pg, d=D: pg.evaluate(W, 'daily_nb/' + d); bar = lambda pg: pg.evaluate("()=>(document.querySelector('.dn-bar')||{innerText:''}).innerText")
        other = lambda pg, p, v: pg.evaluate("([p,v])=>__R0.call(fdb,'daily_nb/%s').update({[p]:v})" % D, [p, v])
        press = lambda pg, x: pg.evaluate("x=>{const b=document.querySelector('.dn-bar button[data-x='+x+']');if(b)b.click();return !!b}", x)
        def with_(f=None, **k): o = json.loads(json.dumps(DAY)); o['f'].update(f or {}); o['f'] = {a: b for a, b in o['f'].items() if b is not None}; o.update(k); return o
        # 1) الكتابة قبل وصول اليوم من السحابة
        pg = start(mode='hang'); t = bar(pg); r = ty(pg, 'm0_t', 'حرف'); c('السحابة بطيئة: الكتابة موقوفة، والرسالة ظاهرة، واليوم لا يُمحى', db(pg) == DAY and r == 'موقوفة' and 'جارٍ جلب' in t, [r, t, db(pg)])
        pg.evaluate("dnDay(3)"); pg.wait_for_timeout(300); pg.evaluate("dnDay(2)"); pg.evaluate("dnPrint()"); pg.wait_for_timeout(300); c('... والتنقل بين الأيام والطباعة لا يكتبان شيئًا', db(pg) == DAY and not pg.evaluate('__W'), pg.evaluate('__W')); pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
        pg.wait_for_timeout(8300); t = bar(pg); r = ty(pg, 'm0_o', 'هدف جديد'); c('بعد 8 ثوان: رسالة وزر «أعد المحاولة»، وما يُكتب يبقى في الهاتف وحده', 'لم يصل' in t and 'أعد المحاولة' in t and r == 'كُتبت' and db(pg) == DAY and '1' in bar(pg), [t, r, db(pg)])
        pg.evaluate("__MODE=''"); b = press(pg, 're'); pg.wait_for_timeout(900); c('«أعد المحاولة»: يصل اليوم، ويُضاف إليه ما كُتب وحده', b and db(pg) == with_({'m0_o': 'هدف جديد'}) and see(pg, 'm1_o') == 'هدف 2' and see(pg, 'm0_o') == 'هدف جديد' and 'محفوظ في السحابة' in bar(pg), [db(pg), bar(pg)]); c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        pg = start(mode='fail'); pg.evaluate("()=>{const e=document.querySelector('#dnSheet .dnf[data-k=m0_o]');e.focus();e.value='حرف أخير';e.dispatchEvent(new Event('input',{bubbles:true}));__MODE='';window.dispatchEvent(new Event('online'))}"); pg.wait_for_timeout(1200); c('عاد الإنترنت أثناء الكتابة: لا يضيع آخر ما كُتب', db(pg) == with_({'m0_o': 'حرف أخير'}) and see(pg, 'm0_o') == 'حرف أخير', [db(pg), see(pg, 'm0_o')]); pg.context.close()
        # 2) اليوم سليم: كل خانة وحدها، وترتيب الحصص يبقى
        pg = start(); ty(pg, 'm0_t', 'درس 1 معدّل'); a = db(pg); w = pg.evaluate('__W'); c('الشبكة سليمة: تُكتب الخانة المعدَّلة وحدها', a == with_({'m0_t': 'درس 1 معدّل'}) and w == [['update', ['f/m0_t', 'idx']]], [a, w])
        other(pg, 'f/a0_t', 'من الحاسوب'); ty(pg, 'n', 'ملاحظة ثانية'); ty(pg, 'm1_o', ''); a = db(pg); c('خانة كتبها جهاز آخر في هذه الأثناء تبقى، ومسح خانة يمسحها وحدها', a == with_({'m0_t': 'درس 1 معدّل', 'a0_t': 'من الحاسوب', 'm1_o': None}, n='ملاحظة ثانية'), a)
        n = len(pg.evaluate('__W')); pg.evaluate("dnSaveNow()"); pg.wait_for_timeout(400); s = pg.evaluate("()=>document.getElementById('dn_st').innerText"); pg.evaluate("dnDay(1);dnDay(2);dnPrint()"); pg.wait_for_timeout(500); c('زر «حفظ» والتنقل والطباعة دون تعديل: لا كتابة، والرسالة صحيحة', len(pg.evaluate('__W')) == n and 'حُفظ في السحابة' in s, [pg.evaluate('__W')[n:], s]); pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
        ty(pg, 'm0_m', 'كتاب', 0); pg.evaluate("dnDay(1)"); pg.wait_for_timeout(600); c('كتابة ثم انتقال فوري إلى يوم آخر: تُحفظ في يومها', db(pg)['f'].get('m0_m') == 'كتاب' and not (db(pg, '2026-12-14') or {}).get('f'), [db(pg), db(pg, '2026-12-14')]); c('لا أخطاء في هذه الشاشة', not pg.errs, pg.errs[:3]); pg.context.close()
        # 3) نسخة قديمة في الهاتف
        old = {'f': {'m0_t': 'عنوان قديم', 'm1_t': 'درس 2', 'm0_m': 'في الهاتف وحده'}, 'n': 'ملاحظة أصلية', 'idx': 2}
        pg = start(local={'dn_' + D: old}); g = db(pg); t = bar(pg); ty(pg, 'm1_m', 'جديد'); a = db(pg)
        c('نسخة هاتف قديمة: الأحدث في السحابة لا يُمحى، وما في الهاتف وحده يُرفع', g == with_({'m0_m': 'في الهاتف وحده'}) and a == with_({'m0_m': 'في الهاتف وحده', 'm1_m': 'جديد'}), [g, a]); c('... ويُعرض النصان المختلفان للاختيار', 'نصان مختلفان (1)' in t and 'عنوان قديم' in t and 'درس 1' in t and see(pg, 'm0_t') == 'درس 1', t)
        b = press(pg, 'my'); pg.wait_for_timeout(500); c('«ضع نص هذا الهاتف» يعمل وتختفي القائمة', b and db(pg)['f']['m0_t'] == 'عنوان قديم' and see(pg, 'm0_t') == 'عنوان قديم' and 'مختلفان' not in bar(pg), [db(pg), bar(pg)]); pg.context.close()
        # 4) دون إنترنت
        pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(200); ty(pg, 'm0_o', 'بلا إنترنت'); t = bar(pg); g = db(pg); other(pg, 'f/m1_m', 'من الحاسوب'); pg.context.set_offline(False); pg.wait_for_timeout(900)
        c('كتابة دون إنترنت: تبقى في الهاتف، وتُرسل وحدها حين يعود، وما كتبه جهاز آخر يبقى', 'لا إنترنت' in t and '1' in t and g == DAY and db(pg) == with_({'m0_o': 'بلا إنترنت', 'm1_m': 'من الحاسوب'}) and see(pg, 'm1_m') == 'من الحاسوب', [t, db(pg)]); pg.context.close()
        pg = start(); ctx = pg.context; ctx.set_offline(True); pg.wait_for_timeout(200); ty(pg, 'm0_o', 'بلا إنترنت'); quit_off(pg); cl = with_({'a0_t': 'من الحاسوب'})
        p2 = E.app(theme=th, seed={'daily_nb': {D: cl}}, now=now, ctx=ctx); p2.evaluate(PRE); p2.wait_for_timeout(2500); a = db(p2); c('كتابة دون إنترنت ثم إغلاق التطبيق: تُرسل عند فتحه دون فتح الكراس', a == with_({'a0_t': 'من الحاسوب', 'm0_o': 'بلا إنترنت'}), a); ctx.close()
        pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(200); ty(pg, 'm0_t', 'نص الهاتف'); other(pg, 'f/m0_t', 'نص الحاسوب'); pg.context.set_offline(False); pg.wait_for_timeout(900); t = bar(pg)
        c('الخانة نفسها من جهازين: نص الجهاز الآخر لا يُمحى بصمت، ويظهر النصان', db(pg)['f']['m0_t'] == 'نص الحاسوب' and see(pg, 'm0_t') == 'نص الحاسوب' and 'نص الهاتف' in t, [db(pg), t]); pg.context.close()
        pg = start(); pg.evaluate("__MODE='deny'"); ty(pg, 'm0_t', 'نص'); t = bar(pg); pg.evaluate("dnSaveNow()"); pg.wait_for_timeout(400); s = pg.evaluate("()=>document.getElementById('dn_st').innerText"); pg.evaluate("__MODE=''"); press(pg, 're'); pg.wait_for_timeout(700)
        c('السحابة ترفض الحفظ: لا «✅»، ثم يُحفظ بعد «أعد المحاولة»', 'لم تقبل' in t and '✅' not in s and db(pg) == with_({'m0_t': 'نص'}), [t, s, db(pg)]); pg.context.close()
        # 5) استيراد ملف كراس
        J = {'format': 'said-notebook', 'days': {D: {'f': {'m0_t': 'من الملف', 'm0_o': 'هدف من الملف'}, 'n': 'ملاحظة الملف'}}}; IM = "j=>nbiApply(j,false)"
        pg = start(mode='hang', op=False); r = pg.evaluate(IM, J); c('استيراد والقراءة تتجاوز المهلة: اليوم المكتوب لا يُمحى، ويُذكر أنه لم يُدخل', db(pg) == DAY and r['bad'] == 1 and r['days'] == 0, [r, db(pg)]); pg.context.close()
        pg = start(op=False); r = pg.evaluate(IM, J); c('استيراد سليم: يملأ الفارغ وحده، ويبقى المكتوب والملاحظة وترتيب الحصص', db(pg) == with_({'m0_o': 'هدف من الملف'}) and r['days'] == 1 and r['bad'] == 0, [r, db(pg)]); r = pg.evaluate("j=>nbiApply(j,true)", J); c('استيراد مع الاستبدال: كما كان', db(pg)['f'] == J['days'][D]['f'] and db(pg)['n'] == 'ملاحظة الملف' and db(pg)['rows'] == ROWS, [r, db(pg)]); pg.context.close()
        # 6) خطة أوراق الكراس
        PL = "d=>{const e=document.createElement('div');e.id='nbu_ap2';document.body.appendChild(e);window.confirm=()=>false;NBU.plan={items:[{date:d,key:'m1',n:'رياضيات',s:'08:45',e:'09:30',t:'درس الورقة',o:'هدف الورقة',m:'',pages:[1],on:true},{date:d,key:'m0',n:'محفوظات',s:'08:00',e:'08:45',t:'نشيد',o:'',m:'',pages:[1],on:true}],extras:[]};nbuPlanApply()}"; AP = "()=>document.getElementById('nbu_ap2').innerText"
        for mode in ('fail', 'hang'):
            pg = start(mode=mode, op=False); pg.evaluate(PL, D); pg.wait_for_timeout(8600 if mode == 'hang' else 700); t = pg.evaluate(AP); c('خطة الأوراق والقراءة %s: لا يُمحى اليوم، ولا تظهر «✅»' % ('فشلت' if mode == 'fail' else 'لا تجيب'), db(pg) == DAY and '✅' not in t and D in t, [t, db(pg)]); pg.context.close()
        pg = start(op=False); pg.evaluate(PL, D); pg.wait_for_timeout(900); a = db(pg); t = pg.evaluate(AP)
        c('خطة الأوراق والشبكة سليمة: ترتيب حصص اليوم يبقى، والنشاط يدخل حصته بالاسم', a.get('rows') == ROWS and a['f'] == dict(DAY['f'], m0_o='هدف الورقة') and '✅' in t, [a, t]); c('... وما لا حصة له في هذا اليوم يُكتب في الملاحظات ولا يضيع', a['n'].startswith('ملاحظة أصلية') and 'نشيد' in a['n'], a['n']); pg.context.close()
        # 7) تبديل كلمة في الأسبوع، ومسح اليوم
        RP = "()=>{const q=['درس','حصة'];window.prompt=()=>q.shift();nbReplace()}"
        pg = start(local={'dn_' + D: dict(old, s=1)}); pg.evaluate("__MODE='fail'"); pg.evaluate(RP); pg.wait_for_timeout(700); c('تبديل كلمة والقراءة فشلت: لا يتغير شيء، وتنبيه', db(pg) == DAY and any('لم أبدّل' in x for x in pg.evaluate('__A')), [db(pg), pg.evaluate('__A')])
        pg.evaluate("__MODE=''"); pg.evaluate(RP); pg.wait_for_timeout(1300); c('تبديل كلمة والشبكة سليمة: في نص السحابة لا في نسخة الهاتف', db(pg) == with_({'m0_t': 'حصة 1', 'm1_t': 'حصة 2'}) and see(pg, 'm0_t') == 'حصة 1', [db(pg), see(pg, 'm0_t')]); pg.context.close()
        pg = start(); pg.context.set_offline(True); pg.evaluate("dnClear()"); pg.wait_for_timeout(300); pg.context.set_offline(False); pg.wait_for_timeout(600); a = db(pg); pg.evaluate("dnClear()"); pg.wait_for_timeout(700); c('«مسح هذا اليوم»: يتوقف دون إنترنت، ويعمل مع الشبكة', a == DAY and db(pg) is None and see(pg, 'm0_t') == '' and not pg.errs, [a, db(pg), pg.errs[:2]]); pg.context.close()
        # 9) تعديل أُرسل ولم يصل تأكيده، ثم كُتب غيره في الخانة نفسها
        SENT = "()=>{const o=fdb.ref;window.__L=[];window.__ACK=[];fdb.ref=function(p){const r=o.apply(this,arguments);if((p||'').startsWith('daily_nb')){const u=r.update;r.update=function(v){if(__MODE!=='late')return u.apply(r,arguments);const c=JSON.parse(JSON.stringify(v));return new Promise(k=>{__L.push(()=>__R0.call(fdb,p).update(c));__ACK.push(k)})}}return r}}"; go = lambda pg: pg.evaluate("()=>{__MODE='';return Promise.all(__L.splice(0).map(f=>f())).then(()=>1)}")
        def lost(pg, *vals):    # كل قيمة تُرسل ولا يصل تأكيدها، والأخيرة تُكتب بعد انقطاع الشبكة
            pg.evaluate(SENT); pg.evaluate("__MODE='late'")
            for v in vals[:-1]: ty(pg, 'm0_t', v)
            pg.context.set_offline(True); pg.wait_for_timeout(200); ty(pg, 'm0_t', vals[-1])
        for vals, nm in ((('قيمة 1', 'قيمة 2'), 'قيمة واحدة'), (('قيمة 1', '', 'قيمة 2'), 'قيمة ثم مسح'), (('قيمة 1', 'درس 1'), 'ثم رجوع إلى النص الأصلي')):
            pg = start(); lost(pg, *vals); n = pg.evaluate('__L.length'); q = pg.evaluate("()=>((JSON.parse(localStorage.getItem('dn_q')||'{}')['%s']||{})['f/m0_t']||{}).s" % D); go(pg); pg.context.set_offline(False); pg.wait_for_timeout(1000); pg.evaluate("__ACK.splice(0).forEach(f=>f())"); pg.wait_for_timeout(400); a = db(pg)
            c('أُرسلت ولم تُؤكَّد (%s)، ثم كُتب غيرها: يصل آخر ما كُتب، ولا تعارض' % nm, n >= len(vals) - 1 and q == [v or None for v in vals[:-1]] and a == with_({'m0_t': vals[-1]}) and see(pg, 'm0_t') == vals[-1] and 'مختلفان' not in bar(pg) and 'محفوظ في السحابة' in bar(pg), [n, q, a, see(pg, 'm0_t'), bar(pg)]); pg.context.close()
        for cl, nm, want in ((with_({'m0_t': 'قيمة 1'}), 'وصلت الأولى', 1), (with_({'m0_t': 'قيمة 1', 'm1_m': 'من الحاسوب'}), 'وصلت الأولى وكتب جهاز آخر في خانة غيرها', 1), (DAY, 'لم تصل الأولى', 1), (with_({'m0_t': 'نص الحاسوب'}), 'وكتب جهاز آخر في الخانة نفسها', 0)):
            pg = start(); lost(pg, 'قيمة 1', 'قيمة 2'); ctx = pg.context; quit_off(pg)
            p2 = E.app(theme=th, seed={'daily_nb': {D: cl}}, now=now, ctx=ctx); p2.evaluate(PRE); p2.wait_for_timeout(2500); a = db(p2); p2.evaluate("dnOpen(2)"); p2.wait_for_timeout(600); t = bar(p2)
            if want: c('أُغلق التطبيق قبل وصول التأكيد، %s: يصل آخر ما كُتب، ولا تعارض' % nm, a == dict(cl, f=dict(cl['f'], m0_t='قيمة 2')) and see(p2, 'm0_t') == 'قيمة 2' and 'مختلفان' not in t, [a, t])
            else: c('أُغلق التطبيق قبل وصول التأكيد، %s: يبقى التعارض الحقيقي ظاهرًا' % nm, a == cl and 'مختلفان (1)' in t and 'قيمة 2' in t and 'نص الحاسوب' in t, [a, t])
            ctx.close()
        # 8) وضوح الشريط
        pg = start(mode='fail'); g = pg.evaluate("()=>{const e=document.querySelector('.dnb');if(!e)return 0;const n=c=>{const a=c.match(/[\\d.]+/g).slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*a[0]+.7152*a[1]+.0722*a[2]},s=getComputedStyle(e),a=n(s.color),b=n(s.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}"); c('رسالة الشريط مقروءة (تباين 7 فأكثر)', g >= 7, g); pg.context.close()

# ---------- 25: طباعة الأسبوع وملف العمل التربوي من السحابة ----------
def t_printcloud(E, R):
    now = '2026-12-15T09:00:00Z'; DY = ['2026-12-%d' % d for d in range(13, 18)]; ROW = [{'p': 'm', 'n': 'رياضيات', 'd': 45}, {'p': 'm', 'n': 'قراءة', 'd': 45}]
    NB = {d: {'f': {'m0_t': 'سحابة ' + d[-2:]}, 'n': '', 'idx': i} for i, d in enumerate(DY)}; NB[DY[0]]['rows'] = ROW; NB3 = {d: v for d, v in NB.items() if d != DY[4]}
    OLD = {'dn_' + DY[1]: {'f': {'m0_t': 'نص قديم'}, 'n': 'ملاحظة قديمة', 'idx': 1, 's': 1}, 'dnov_' + DY[1]: [{'p': 'm', 'n': 'حصة قديمة', 'd': 45}]}
    PRE = """()=>{window.__P=[];window.print=()=>{const r=document.getElementById('dnPrintRoot');__P.push(r?[...r.querySelectorAll('.dns')].map(e=>e.innerText.replace(/\\s+/g,' ')):[]);setTimeout(()=>window.dispatchEvent(new Event('afterprint')),50)};window.__A=[];window.__Y=true;window.alert=m=>__A.push(String(m));window.confirm=m=>{__A.push('سؤال: '+m);return __Y};window.__M={};window.__W=[];window.__R0=fdb.ref;
      fdb.ref=function(p){const r=__R0.apply(this,arguments),n=r.once,q=p||'';r.once=function(){const k=Object.keys(__M).find(x=>q.startsWith(x)),m=k&&__M[k];return m==='fail'?Promise.reject(new Error('net')):m==='hang'?new Promise(()=>{}):n.apply(r,arguments)};['set','update','remove'].forEach(m=>{const f=r[m];r[m]=function(v){if(__M.deny&&q.startsWith('daily_nb'))return Promise.reject(new Error('deny'));if(q.startsWith('daily_nb'))__W.push(q);return f.apply(r,arguments)}});return r}}"""
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(kind, nb=NB, loc=None, M=None):
            pg = E.app(theme=th, seed={'daily_nb': nb, 'homework': {'math': {'h1': {'title': 'واجب وهمي', 'date': DY[2], 'type': 'daily'}}}}, now=now); pg.evaluate("o=>Object.keys(o||{}).forEach(k=>localStorage.setItem(k,JSON.stringify(o[k])))", loc); pg.evaluate(PRE)
            if kind == 'week': pg.evaluate("dnOpen(2)")
            else: pg.evaluate("tfOpen()"); pg.wait_for_timeout(400); pg.evaluate("tfTab('visit')")
            pg.wait_for_timeout(500); pg.evaluate("m=>{__M=m||{};__A.length=0;__W.length=0}", M); return pg
        def go(pg, js, wait=3500): pg.evaluate(js); pg.wait_for_timeout(wait); return pg.evaluate("()=>({p:__P.splice(0),a:__A.splice(0),w:__W.splice(0),st:(document.getElementById('dn_st')||document.getElementById('vs_st')||{innerText:''}).innerText,m:window.__PDF_MODE||0})")
        cloud = lambda L, days=DY: len(L) == 1 and len(L[0]) == len(days) and all('سحابة ' + d[-2:] in x for d, x in zip(days, L[0])) and 'قديم' not in ''.join(L[0])
        W = 'dnPrintWeek()'; V = 'visitWeek(13)'; PDF = "pdfGo(function(){%s},'x')"
        for kind, js, nm, slow in (('week', W, 'الأسبوع', 8800), ('visit', V, 'ملف العمل', 13000)):
            pg = start(kind, NB3, OLD); r = go(pg, js); D4 = DY if kind == 'week' else DY[:4]
            c('%s: نسخة هاتف قديمة: يُطبع ما في السحابة وترتيب حصصها' % nm, len(r['p']) == 1 and len(r['p'][0]) == len(D4) and all('سحابة ' + d[-2:] in x for d, x in zip(DY[:4], r['p'][0])) and 'قديم' not in ''.join(r['p'][0]) and 'رياضيات' in r['p'][0][0] and 'حصة قديمة' not in r['p'][0][1], r)
            c('%s: الطباعة لا تكتب في الكراس، واليوم الخالي في السحابة يُذكر' % nm, not r['w'] and not r['a'] and ('الخميس' in r['st'] if kind == 'week' else DY[4] in r['st']), [r['w'], r['a'], r['st']]); c('%s: لا أخطاء' % nm, not pg.errs, pg.errs[:3]); pg.context.close()
            pg = start(kind, NB, OLD, {'daily_nb/' + DY[3]: 'hang'}); r = go(pg, js, slow); c('%s: يوم واحد لا يصل: لا طباعة، وتنبيه باسمه وحده' % nm, not r['p'] and len(r['a']) == 1 and 'الأربعاء 16' in r['a'][0] and 'الاثنين' not in r['a'][0] and 'الأربعاء 16' in r['st'], r)
            pg.evaluate("__M={}"); r = go(pg, js); c('%s: ثم يصل: تُطبع الأيام كلها' % nm, cloud(r['p']), r); pg.context.close()
            pg = start(kind, NB, OLD, {'daily_nb': 'fail'}); r = go(pg, PDF % js); c('%s: القراءة فشلت: لا PDF ولا طباعة، وتنبيه بالأيام الخمسة' % nm, not r['p'] and len(r['a']) == 1 and all(x in r['a'][0] for x in ('الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس')) and r['m'] == 0, r); pg.context.close()
        # ما كُتب في الهاتف ولم يصل بعد
        pg = start('week'); pg.evaluate("__M={deny:1}"); pg.evaluate("()=>{const e=document.querySelector('#dnSheet .dnf[data-k=m0_o]');e.value='هدف لم يصل';dnInput(e);dnSave()}"); pg.wait_for_timeout(400); r = go(pg, W)
        c('كتابة لم تصل بعد: تُطبع مع نص السحابة، والرسالة تذكرها', cloud(r['p']) and 'هدف لم يصل' in r['p'][0][2] and 'لم تصل إلى السحابة بعد' in r['st'], r); pg.context.close()
        pg = start('week', NB, {'dn_' + DY[1]: {'f': {'m0_t': 'نص آخر', 'm1_t': 'في الهاتف وحده'}, 'n': ''}}); r = go(pg, W); c('نسخة قبل التحديث: نص السحابة يُطبع، والمختلف يُذكر، وما في الهاتف وحده لا يسقط، ولا كتابة', cloud(r['p']) and 'في الهاتف وحده' in r['p'][0][1] and 'نص آخر' not in r['p'][0][1] and 'نصان مختلفان في الاثنين 14' in r['st'] and not r['w'], r); pg.context.close()
        pg = start('week'); pg.context.set_offline(True); r = go(pg, W, 800); pg.context.set_offline(False); c('دون إنترنت: تنبيه فوري ولا طباعة', not r['p'] and len(r['a']) == 1, r); pg.context.close()
        # بقية أقسام الملف
        pg = start('visit', M={'homework': 'fail'}); r = go(pg, V); c('ملف العمل: الواجبات لم تصل: لا يُطبع «لا واجبات» خطأ', not r['p'] and len(r['a']) == 1 and 'الواجبات المسجّلة' in r['a'][0], r); pg.context.close()
        pg = start('visit', M={'feedback': 'fail'}); pg.evaluate("__Y=false"); r = go(pg, V); c('ملف العمل: قسم آخر لم يصل: سؤال باسمه، و«إلغاء» يوقف', not r['p'] and len(r['a']) == 1 and 'توجيهات الأستاذ' in r['a'][0] and 'لم يُطبع' in r['st'], r)
        pg.evaluate("__Y=true"); r = go(pg, V); c('... و«موافق» يطبع، والرسالة تذكر الناقص', cloud(r['p']) and 'توجيهات الأستاذ' in r['st'], r); pg.context.close()
        pg = start('visit', M={'daily_nb/': 'fail'}); r = go(pg, 'visitSummary()', 5000); c('ملف الملخصات بلا صفحات أيام: لا يوقفه الكراس', len(r['p']) == 1 and not any('لم أجهّز' in x for x in r['a']), [len(r['p']), r['a'], r['st']]); pg.context.close()
        pg = start('week', NB, OLD, {'daily_nb': 'fail'}); r = go(pg, W); g = pg.evaluate("()=>{const e=document.getElementById('dn_st');return [getComputedStyle(e).color,!!e.innerText]}"); c('رسالة التوقف ظاهرة في الشاشة', g[1] and '⚠️' in r['st'], g); pg.context.close()

# ---------- 26: النسخة الاحتياطية الكاملة ----------
BK_CAP = """()=>{window.__F=[];const o=URL.createObjectURL;URL.createObjectURL=b=>{__F.push(b);return o.call(URL,b)};window.__N=[];const k=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){if(this.download){__N.push(this.download);return}return k.call(this)};
  window.__A=[];window.alert=m=>__A.push(String(m));const st=window.setTimeout;window.setTimeout=(f,t,...a)=>st(f,t>=20000?250:t,...a);window.__M={};window.__W=[];window.__R0=fdb.ref;
  fdb.ref=function(p){const r=__R0.apply(this,arguments),n=r.once,q=p||'';r.once=function(){const m=__M[q]||__M['*'];return m==='fail'?Promise.reject(new Error('net')):m==='deny'?Promise.reject({code:'PERMISSION_DENIED'}):m==='hang'?new Promise(()=>{}):n.apply(r,arguments)};['set','update','remove','push'].forEach(m=>{const f=r[m];r[m]=function(){__W.push(m+' '+q);return f.apply(r,arguments)}});return r}}"""
def bk_nodes(s):    # كل عقدة يذكرها التطبيق في مساراته
    R = set(re.findall(r"""ref\(\s*['"`]([a-zA-Z_]+)""", s)); D = {'image', 'audio', 'ci', 'hw', 'log', 'prj'}
    return R | (set(re.findall(r"\[\s*'([a-z][a-zA-Z_]+)/", s)) - D)
def bk_seed(names):    # قيمة وهمية مختلفة لكل عقدة، وفيها أشكال صعبة
    S = {n: {'7': {'t': 'نص وهمي ' + n, 'n': i, 'z': 0, 'ok': False}, 'k_%d' % i: 'قيمة "بين علامتين" \\ وسطر\nثان'} for i, n in enumerate(sorted(names))}
    S['submissions'] = {'7': {'math_h1': {'data': 'data:image/png;base64,' + 'A' * 5000, 'grade': 8}}}; S['tfile'] = {'tres': {'max': 10, 'd': {'t1': {'7': {'num': 8}}}}, 'les': {'k1': {'d': '2026-12-01'}}, 'room': {'note': 'ملاحظة'}}
    S['daily_nb'] = {'2026-12-15': {'f': {'m0_t': 'درس'}, 'n': 'ملاحظة', 'idx': 2, 'rows': [{'p': 'm', 'n': 'رياضيات', 'd': 45}]}}; S['roster'] = {'7': 'تلميذ وهمي', '8': 'تلميذ وهمي ثان'}; S['settings'] = {'x': {'y': 1.5}}; S['tlib_file'] = {'a': ['جزء 1', 'جزء 2']}; S['announcement'] = 'إعلان وهمي'; S['events'] = {'e1': {'title': 'مناسبة وهمية', 'date': '2026-12-20', 'type': 'other'}}
    return S
def t_backup(E, R):
    need = bk_nodes(E.index); m = re.search(r"var BK_N=\{(.*?)\n?\};\nvar BK=", E.index, re.S); have = set(re.findall(r"(\w+):\[", m.group(1))) if m else set()
    R.check('كل عقدة يستعملها التطبيق (%d) موجودة في النسخة، ولا اسم زائد' % len(need), have == need and len(need) > 70, [sorted(need - have), sorted(have - need)])
    SD = bk_seed(need); now = '2026-12-15T09:00:00Z'; EMP = ('polls', 'certs', 'reopen')
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(M=None, who='t', seed=None):
            pg = E.app(who=who, theme=th, seed=seed or dict(SD, **{k: None for k in EMP}), now=now); pg.evaluate("goTo('reports')") if who == 't' else None; pg.wait_for_timeout(1200); pg.evaluate(BK_CAP); pg.evaluate("m=>{__M=m||{}}", M); return pg
        def run(pg, js='backupAll()', wait=2500): pg.evaluate("()=>{%s;0}" % js); pg.wait_for_timeout(wait); return box(pg)
        box = lambda pg: pg.evaluate("()=>(document.getElementById('bkBox')||{innerText:''}).innerText")
        press = lambda pg, t: pg.evaluate("t=>{const b=[...document.querySelectorAll('#bkBox button')].find(b=>b.textContent.includes(t));if(b)b.click();return !!b}", t)
        def got(pg):    # الملف الذي نزل، واسمه
            x = pg.evaluate("()=>__F.length?__F[__F.length-1].text():null"); n = pg.evaluate("__N"); pg.evaluate("()=>{__F.length=0;__N.length=0}")
            try: return json.loads((x or 'null').lstrip('\ufeff')), n
            except ValueError: return None, n
        live = lambda pg: pg.evaluate("async L=>{const o={};for(const r of L){const v=(await __R0.call(fdb,r).once('value')).val();if(v!=null)o[r]=v}return o}", sorted(need))
        # 1) كاملة
        pg = start(); t = run(pg); J, n = got(pg); L = live(pg); J = J or {}; D = J.get('data') or {}
        c('الملف فيه كل العقد كما هي في السحابة، ومعها الصور والملفات', D == L and len(L) == len(need) - len(EMP) and D['submissions']['7']['math_h1']['data'].endswith('AAAA'), [sorted(set(L) - set(D)), [k for k in L if D.get(k) != L[k]][:5]])
        N = J.get('nodes') or {}; lv = lambda v: 0 if v is None else 1 if not isinstance(v, (dict, list)) else sum(lv(x) for x in (v.values() if isinstance(v, dict) else v))
        c('العدّ في الملف صحيح لكل عقدة، والفارغة مذكورة فارغة', J.get('complete') is True and J.get('end') == 1 and J.get('count') == len(N) == len(need) and all(N[k]['l'] == lv(L[k]) and N[k]['st'] == 'ok' for k in L) and all(N[k]['st'] == 'empty' for k in EMP), {k: N.get(k) for k in EMP})
        c('التقرير: لا شيء فشل، والأعداد مطابقة، والاسم backup-2026-12-15.json', n == ['backup-2026-12-15.json'] and 'كاملة' in t and 'فشلت: 0' in t and 'فارغة: %d' % len(EMP) in t and 'القيم المحفوظة: %d' % sum(lv(v) for v in L.values()) in t, [n, t[:300]])
        c('النسخة لا تكتب شيئًا في القاعدة، ولا أخطاء', not pg.evaluate('__W') and not pg.errs, [pg.evaluate('__W')[:3], pg.errs[:2]]); pg.context.close()
        # 2) قراءة تفشل: لا نسخة كاذبة
        pg = start({'roster': 'fail', 'chats': 'deny'}); t = run(pg); J, n = got(pg); c('قسمان فشلا: لا ينزل ملف كأنه سليم، والتقرير يسمّيهما ويذكر السبب', not n and 'ناقصة' in t and 'قائمة القسم' in t and 'المحادثات' in t and 'رفضتها قواعد' in t, [n, t[:400]])
        b = press(pg, 'الناقصة'); pg.wait_for_timeout(300); J, n = got(pg); J = J or {}; c('«نزّل النسخة الناقصة»: الاسم والملف يقولان إنها ناقصة، والفاشل ليس «فارغًا»', b and n == ['backup-2026-12-15-ناقصة.json'] and J.get('complete') is False and J['nodes']['roster']['st'] == 'fail' and 'roster' not in J['data'], [n, (J.get('nodes') or {}).get('roster')])
        pg.evaluate("__M={}"); b = press(pg, 'أعد قراءة'); pg.wait_for_timeout(900); J, n = got(pg); J = J or {}; c('«أعد قراءة ما فشل»: تكتمل النسخة وتنزل وحدها', b and n == ['backup-2026-12-15.json'] and J.get('complete') is True and J.get('data') == live(pg) and 'كاملة' in box(pg), [n, box(pg)[:200]]); pg.context.close()
        # 3) شبكة لا تجيب، أو دون إنترنت
        pg = start({'*': 'hang'}); t = run(pg, wait=3000); J, n = got(pg); c('السحابة لا تجيب: يتوقف بعد 3 محاولات ويقول ذلك، ولا ينزل ملف', not n and 'فشلت: %d' % len(need) in t and 'توقفتُ' in t, [n, t[:200]]); pg.context.close()
        pg = start(); pg.context.set_offline(True); t = run(pg, wait=900); J, n = got(pg); pg.context.set_offline(False); c('دون إنترنت: لا ملف، والسبب مذكور', not n and 'لا إنترنت' in t, [n, t[:200]]); pg.context.close()
        # 4) تعديلات الهاتف، والتلميذ، والوضوح
        pg = start(); pg.evaluate("localStorage.setItem('dn_q',JSON.stringify({'2026-12-15':{'f/m0_t':{v:'x',b:null}}}))"); t = run(pg); g = pg.evaluate("()=>{const e=document.querySelector('.bk');if(!e)return null;const s=getComputedStyle(e),r=e.getBoundingClientRect();return [s.color,s.backgroundColor,r.left>=0&&r.right<=innerWidth]}")
        c('تعديل في الهاتف لم يصل: التقرير يقول إنه ليس في النسخة', '1 من التعديلات لم تصل' in t, t[:300]); c('التقرير مقروء وداخل الشاشة', bool(g) and lum_gap(g[0], g[1]) >= 7 and g[2], g); pg.context.close()
        pg = start(who='s7'); pg.evaluate("()=>{try{backupAll()}catch(e){}}"); pg.wait_for_timeout(900); J, n = got(pg); c('حساب التلميذ لا ينزّل نسخة', not n and any('للأستاذ فقط' in x for x in pg.evaluate('__A')), [n, pg.evaluate('__A')]); pg.context.close()

# ---------- 27: معلومات التلميذ ----------
def t_pinfo(E, R):
    B = {'birth': '2018-03-04', 'pob': 'مدينة وهمية', 'address': 'عنوان وهمي', 'father': 'أب وهمي', 'phone': '0000', 'blood': 'A+', 'medical': 'حساسية وهمية', 'notes': 'ملاحظة وهمية', 'updated': 5, 'other': 'حقل قديم'}
    PRE = """()=>{window.__A=[];window.__Y=true;window.alert=m=>__A.push(String(m));window.confirm=m=>{__A.push('سؤال: '+m);return __Y};window.__M='';window.__W=[];window.__R0=fdb.ref;window.__L=[];const st=window.setTimeout;window.setTimeout=(f,t,...a)=>st(f,t===10000?900:t,...a);
      fdb.ref=function(p){const r=__R0.apply(this,arguments),n=r.once;if((p||'').startsWith('student_info')){r.once=function(){return __M==='fail'?Promise.reject(new Error('net')):__M==='hang'?new Promise(()=>{}):n.apply(r,arguments)};['set','update'].forEach(m=>{const f=r[m];r[m]=function(v){__W.push([m,Object.keys(v).sort()]);if(__M==='deny')return Promise.reject(new Error('deny'));if(__M==='late')return new Promise(k=>__L.push(()=>f.call(r,v).then(k)));return f.call(r,v)}})}return r}}"""
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(who='p7', d=B, M=''):
            pg = E.app(who=who, theme=th, seed={'student_info': {'7': d} if d else {}}, now='2026-12-15T09:00:00Z'); pg.evaluate(PRE); pg.evaluate("m=>{__M=m;goTo('personalInfo')}", M); pg.wait_for_timeout(500); return pg
        ty = lambda pg, k, v: pg.evaluate("([k,v])=>{const e=document.getElementById('pi_'+k);if(e.disabled)return 'موقوفة';e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));return 'كُتبت'}", [k, v])
        def save(pg, w=700): pg.evaluate("()=>{const b=[...document.querySelectorAll('#screen-personalInfo button')].find(b=>b.textContent.includes('حفظ'));b.click()}"); pg.wait_for_timeout(w); return pg.evaluate("()=>({a:__A.splice(0),w:__W.splice(0),st:['pi_top','pi_st'].map(i=>(document.getElementById(i)||{innerText:''}).innerText).join(' ')})")
        def db(pg): o = pg.evaluate("()=>__R0.call(fdb,'student_info/7').once('value').then(s=>s.val())") or {}; o.pop('updated', None); return o
        see = lambda pg, k: pg.evaluate("k=>document.getElementById('pi_'+k).value", k); other = lambda pg, k, v: pg.evaluate("([k,v])=>__R0.call(fdb,'student_info/7').update({[k]:v})", [k, v])
        def w(**k): o = {x: v for x, v in B.items() if x != 'updated'}; o.update(k); return {x: v for x, v in o.items() if v is not None}
        # 1) قبل وصول البطاقة
        for M, nm in (('hang', 'السحابة بطيئة'), ('fail', 'القراءة فشلت')):
            pg = start(M=M); t = ty(pg, 'address', 'جديد'); r = save(pg); c('%s: الخانات والحفظ موقوفة، ولا تُمحى البطاقة' % nm, db(pg) == w() and t == 'موقوفة' and not r['w'], [t, r, db(pg)])
            pg.wait_for_timeout(700); s = save(pg)['st']; pg.evaluate("__M=''"); b = pg.evaluate("()=>{const b=document.querySelector('#pi_top button');if(b)b.click();return !!b}"); pg.wait_for_timeout(500); c('%s: رسالة و«أعد المحاولة»، ثم تصل وتُفتح الكتابة' % nm, 'لم تصل' in s and b and see(pg, 'address') == 'عنوان وهمي' and ty(pg, 'address', 'جديد') == 'كُتبت', [s, see(pg, 'address')]); pg.context.close()
        # 2) ما تغيّر وحده
        pg = start(); ty(pg, 'address', 'عنوان جديد'); other(pg, 'phone', '1111'); r = save(pg); c('تعديل خانة: تُكتب وحدها، وما كتبه الحساب الآخر في غيرها يبقى ويظهر', db(pg) == w(address='عنوان جديد', phone='1111') and r['w'] == [['update', ['address', 'updated']]] and any('تم الحفظ' in x for x in r['a']) and see(pg, 'phone') == '1111', [r, db(pg)])
        r = save(pg); c('حفظ ثانٍ بلا تغيير: لا كتابة', not r['w'], r); ty(pg, 'notes', ''); r = save(pg); c('مسح خانة يمسحها وحدها', db(pg) == w(address='عنوان جديد', phone='1111', notes=None), db(pg)); c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # 3) الخانة نفسها من حسابين
        for y in (True, False):
            pg = start('s7'); pg.evaluate("y=>{__Y=y}", y); ty(pg, 'phone', '2222'); ty(pg, 'pob', 'مكان جديد'); other(pg, 'phone', '3333'); r = save(pg)
            c('الهاتف نفسه من الولي والتلميذ: سؤال يعرض المكتوب، و«%s» يعمل' % ('موافق' if y else 'إلغاء'), any('3333' in x and 'هاتف الولي' in x for x in r['a']) and db(pg) == w(phone='2222' if y else '3333', pob='مكان جديد') and see(pg, 'phone') == ('2222' if y else '3333'), [r, db(pg)]); pg.context.close()
        # 4) الحفظ يفشل أو يتأخر
        pg = start(); ty(pg, 'address', 'عنوان جديد'); pg.evaluate("__M='deny'"); r = save(pg); c('السحابة ترفض: لا «✅»، والمكتوب باقٍ', not any('✅' in x for x in r['a']) and 'لم يُحفظ' in r['st'] and see(pg, 'address') == 'عنوان جديد', r); pg.evaluate("__M=''"); r = save(pg); c('... ثم يُحفظ عند إعادة المحاولة', db(pg) == w(address='عنوان جديد'), db(pg))
        ty(pg, 'pob', 'مكان جديد'); pg.context.set_offline(True); r = save(pg); pg.context.set_offline(False); c('دون إنترنت: لا «✅»، والمكتوب باقٍ', not any('✅' in x for x in r['a']) and 'لم يُحفظ' in r['st'] and see(pg, 'pob') == 'مكان جديد' and db(pg) == w(address='عنوان جديد'), r)
        pg.evaluate("__M='late'"); r = save(pg, 1500); s = r['st']; pg.evaluate("()=>{__M='';__L.splice(0).forEach(f=>f())}"); pg.wait_for_timeout(500); r2 = save(pg); c('التأكيد يتأخر: رسالة صريحة، ثم يصل ولا يُعدّ تعارضًا', 'لم يصل تأكيد' in s and db(pg) == w(address='عنوان جديد', pob='مكان جديد') and not any('سؤال' in x for x in r2['a']), [s, r2, db(pg)]); pg.context.close()
        # 5) بطاقة جديدة، وقيمة لا تعرضها الخانة، والوضوح
        pg = start(d=None); ty(pg, 'father', 'أب وهمي'); r = save(pg); c('بطاقة لم تُملأ من قبل: تُحفظ', db(pg) == {'father': 'أب وهمي'}, db(pg)); pg.context.close()
        pg = start(d=dict(B, blood='زمرة غير معروفة')); ty(pg, 'pob', 'مكان جديد'); save(pg); c('قيمة قديمة لا تعرضها الخانة (فصيلة الدم) لا تُمحى بصمت', db(pg) == w(blood='زمرة غير معروفة', pob='مكان جديد'), db(pg)); pg.context.close()
        pg = start(M='fail'); g = pg.evaluate("()=>{const e=document.querySelector('#pi_top');if(!e||!e.innerText)return null;const s=getComputedStyle(e);return [s.color,s.backgroundColor]}"); c('رسالة الشاشة مقروءة', bool(g) and lum_gap(g[0], g[1]) >= 7, g); pg.context.close()

# ---------- 28: إعادة حساب «تقييم التطبيق» ----------
def t_appeval(E, R):
    d = lambda c, st='draft', **k: dict({'level': 'جيد', 'completion': 50, 'minutes': 3, 'comment': c, 'status': st, 'updated': 5, 'goalsAch': 0, 'goalsTot': 0}, **k)
    SD = {'roster': {'7': {'name': 'تلميذ وهمي'}, '8': {'name': 'تلميذ وهمي ثان'}, '9': {'name': 'تلميذ وهمي ثالث'}, '10': {'name': 'تلميذ وهمي رابع'}}, 'homework': {'math': {'h1': {'title': 'واجب وهمي', 'date': '2026-12-10'}}}, 'submissions': {str(n): {'math_h1': {'grade': 9}} for n in (7, 8, 9, 10)},
          'app_eval_draft': {'7': d('آلي قديم'), '8': d('تعليق اعتمدته', 'approved'), '9': d('تعليق عدّلته', ed=1)}, 'app_eval': {'8': d('تعليق اعتمدته', 'approved')}}
    PRE = """()=>{window.__A=[];window.__Y=true;window.alert=m=>__A.push(String(m));window.confirm=m=>{__A.push('سؤال: '+m);return __Y};window.__M='';window.__R0=fdb.ref;const st=window.setTimeout;window.setTimeout=(f,t,...a)=>st(f,t===15000?900:t,...a);
      fdb.ref=function(p){const r=__R0.apply(this,arguments),n=r.once,u=r.update;r.once=function(){return __M&&(p||'').startsWith(__M.p)?(__M.k==='fail'?Promise.reject(new Error('net')):new Promise(()=>{})):n.apply(r,arguments)};r.update=function(v){return __M==='deny'?Promise.reject(new Error('deny')):u.call(r,v)};return r}}"""
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, x='': R.check('[%s] %s' % (ar, n), ok, x)
        def start(y=True): pg = E.app(theme=th, seed=SD, now='2026-12-15T09:00:00Z'); pg.evaluate(PRE); pg.evaluate("y=>{__Y=y;goTo('appEval')}", y); pg.wait_for_timeout(600); return pg
        db = lambda pg, p='app_eval_draft': pg.evaluate("p=>__R0.call(fdb,p).once('value').then(s=>s.val())", p) or {}
        def comp(pg, w=700): pg.evaluate("()=>{[...document.querySelectorAll('#screen-appEval button')].find(b=>b.textContent.includes('حدّث')).click()}"); pg.wait_for_timeout(w); return pg.evaluate("__A.splice(0)")
        def ty(pg, n, v, ch=True): pg.evaluate("([n,v,ch])=>{const e=document.getElementById('ae_'+n);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));if(ch)e.dispatchEvent(new Event('change',{bubbles:true}))}", [n, v, ch]); pg.wait_for_timeout(300)
        cm = lambda o, n: (o.get(n) or {}).get('comment'); see = lambda pg, n: pg.evaluate("n=>(document.getElementById('ae_'+n)||{}).value", n)
        # 1) موافق: الأرقام تتجدد والتعليقات تبقى
        pg = start(); a = comp(pg); o = db(pg)
        c('المسودة الآلية تتجدد، ومن لا مسودة له تُنشأ له', o['7']['completion'] == 100 and cm(o, '7') != 'آلي قديم' and '100%' in str(cm(o, '10')), [o.get('7'), o.get('10')])
        c('التعليق المعتمد والمعدَّل يبقيان كما كُتبا', cm(o, '8') == 'تعليق اعتمدته' and cm(o, '9') == 'تعليق عدّلته', [cm(o, '8'), cm(o, '9')])
        c('سؤال واحد يسمّيهم، و«موافق» يجدّد أرقامهم فقط', sum('سؤال' in x for x in a) == 1 and '8. تلميذ وهمي ثان' in a[0] and '9. ' in a[0] and '7. ' not in a[0] and o['8']['completion'] == 100 and o['9']['completion'] == 100, a)
        c('المنشور للأسرة لا يتغير', db(pg, 'app_eval') == SD['app_eval'], db(pg, 'app_eval')); comp(pg); o = db(pg); c('حساب ثانٍ: التعليقات ما زالت كما هي', cm(o, '8') == 'تعليق اعتمدته' and cm(o, '9') == 'تعليق عدّلته', o); c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # 2) إلغاء: لا يُمسّون
        pg = start(False); a = comp(pg); o = db(pg); c('«إلغاء»: المعتمد والمعدَّل كما كانا تمامًا، والآلي يتجدد', o['8'] == SD['app_eval_draft']['8'] and o['9'] == SD['app_eval_draft']['9'] and o['7']['completion'] == 100, o); pg.context.close()
        # 3) تعليق كُتب ولم يُعتمد
        pg = start(); ty(pg, '7', 'كتبته الآن'); o = db(pg); m = pg.evaluate("()=>(document.getElementById('aes_7')||{innerText:''}).innerText"); c('تعليق كُتب دون اعتماد: يُحفظ في المسودة وحدها، ولا يراه الولي', cm(o, '7') == 'كتبته الآن' and '7' not in db(pg, 'app_eval') and 'لا يراه الولي' in m, [o.get('7'), m])
        ty(pg, '10' if see(pg, '10') is not None else '9', 'لم أخرج من الخانة', False); comp(pg); o = db(pg); c('... ثم الحساب: يبقى هو وما لم يُحفظ بعد', cm(o, '7') == 'كتبته الآن' and cm(o, '9') == 'لم أخرج من الخانة' and see(pg, '7') == 'كتبته الآن', o)
        ty(pg, '9', 'أكتب هنا', False); pg.evaluate("appEvalApprove('7')"); pg.wait_for_timeout(500); c('اعتماد تلميذ لا يمسح ما يُكتب عند آخر', see(pg, '9') == 'أكتب هنا' and cm(db(pg, 'app_eval'), '7') == 'كتبته الآن' and 'ed' not in db(pg, 'app_eval')['7'], [see(pg, '9'), db(pg, 'app_eval').get('7')])
        ty(pg, '8', 'بعد الاعتماد'); pg.evaluate("appEvalLoad()"); pg.wait_for_timeout(400); t = pg.evaluate("()=>document.getElementById('appEvalList').innerText"); c('تعديل بعد الاعتماد: تقول الشاشة إنه لم يُعتمد بعد', 'تعليق لم تعتمده بعد' in t and cm(db(pg, 'app_eval'), '8') == 'تعليق اعتمدته', t[:300]); pg.context.close()
        # 4) القراءة تفشل أو لا تجيب
        for M, nm in (({'p': 'app_eval_draft', 'k': 'fail'}, 'المسودات لم تصل'), ({'p': 'homework', 'k': 'hang'}, 'السحابة لا تجيب')):
            pg = start(); pg.evaluate("m=>{__M=m}", M); a = comp(pg, 1500); c('%s: لا يتغير شيء، وتنبيه' % nm, db(pg) == SD['app_eval_draft'] and len(a) == 1 and '⚠️' in a[0], [a, db(pg)]); pg.context.close()
        pg = start(); pg.evaluate("__M='deny'"); ty(pg, '7', 'كتبته الآن'); m = pg.evaluate("()=>(document.getElementById('aes_7')||{innerText:''}).innerText"); c('حفظ التعليق يُرفض: رسالة صريحة والمكتوب باقٍ', 'لم يُحفظ' in m and see(pg, '7') == 'كتبته الآن', m); pg.context.close()

# ---------- 29: استعادة النسخة الاحتياطية ----------
def t_restore(E, R):
    need = bk_nodes(E.index); SD = bk_seed(need); EMP = ('polls', 'certs'); now = '2026-12-15T09:00:00Z'; tmp = tempfile.mkdtemp()
    HARD = {'arr': [None, {'q': 'س'}, {'q': 'ص', 'o': ['أ', 'ب']}], 'deep': {'a': {'b': {'c': {'d': 0}}}}, 'f': False, 'z': 0, 's': '', 'emo': '🎨 «»', 'num': 1.25, 'constructor': 'اسم خاص'}; SD['quizzes'] = {'math': {'q1': HARD}}
    NO = ('tseed', 'archive')    # لا تُستعاد أبدًا: قد يُنفَّذ محتواها
    def leaves(o, p=()):    # القيم وحدها: Firebase لا تحفظ فراغًا ولا null
        if o is None: return {}
        if not isinstance(o, (dict, list)): return {p: o}
        out = {}
        for k, v in (o.items() if isinstance(o, dict) else enumerate(o)): out.update(leaves(v, p + (str(k),)))
        return out
    fp = lambda n: os.path.join(tmp, n)
    def put(n, o): open(fp(n), 'w', encoding='utf-8').write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, separators=(',', ':'))); return fp(n)
    ALL = "async()=>{const o={};for(const r of %s){const v=(await __R0.call(fdb,r).once('value')).val();if(v!=null)o[r]=v}return o}" % json.dumps(sorted(need))
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(db=None, y=True, who='t'):
            pg = E.app(who=who, theme=th, now=now); pg.evaluate("goTo('reports')") if who == 't' else None; pg.wait_for_timeout(900); pg.evaluate(BK_CAP)
            pg.evaluate("([d,y])=>{window.__Y=y;window.__C=[];window.confirm=m=>{__C.push(String(m));return __Y};return __R0.call(fdb,'').set(d)}", [db or {}, y]); pg.evaluate("__W.length=0"); return pg
        box = lambda pg: pg.evaluate("()=>(document.getElementById('brBox')||{innerText:''}).innerText"); live = lambda pg: pg.evaluate(ALL); idle = "()=>typeof BR==='undefined'||!BR.busy()"
        def load(pg, path): pg.set_input_files('#br_f', path) if pg.query_selector('#br_f') else None; pg.wait_for_timeout(300); pg.wait_for_function(idle, timeout=30000); return box(pg)
        def press(pg, r): b = pg.evaluate("r=>{const b=document.querySelector('#brBox button[data-r='+r+']');if(b)b.click();return !!b}", r); pg.wait_for_timeout(150); pg.wait_for_function(idle, timeout=30000); return b
        btns = lambda pg: pg.evaluate("()=>[...document.querySelectorAll('#brBox button[data-r]')].map(b=>b.dataset.r)"); files = lambda pg: pg.evaluate("()=>Promise.all(__F.map(f=>f.text()))"); writes = lambda pg: [w for w in pg.evaluate('__W') if w.split(' ')[0] != 'push']
        # 1) تصدير ثم استعادة في قاعدة فارغة، ثم مقارنة كل العقد
        src = {k: v for k, v in SD.items() if k not in EMP}; pg = start(src); pg.evaluate("()=>{backupAll();0}"); pg.wait_for_timeout(2500); A = live(pg); T = (files(pg) or [''])[-1].lstrip('\ufeff'); pg.context.close(); put('ok.json', T)
        try: J = json.loads(T)
        except ValueError: J = {}
        pg = start({}); t = load(pg, fp('ok.json')); w0 = writes(pg); B0 = live(pg); L = btns(pg)
        c('المعاينة لا تكتب شيئًا، وتعرض كل الأقسام بأعدادها', not w0 and not B0 and set(L) == set(A) - set(NO) and len(L) == len(need) - len(EMP) - len(NO) and 'يُضاف %d' % len(leaves({k: v for k, v in A.items() if k not in NO})) in t and 'لا يحذف شيئًا' in t, [w0[:3], len(L), t[:300]])
        for r in L: press(pg, r)
        B = live(pg); la, lb = leaves({k: v for k, v in A.items() if k not in NO}), leaves(B); c('تصدير ثم استعادة في قاعدة فارغة: كل العقد (%d) مطابقة قيمةً قيمة، إلا %d لا تُستعاد أبدًا' % (len(A), len(NO)), len(A) == len(need) - len(EMP) and la == lb and len(la) > 300, [len(la), len(lb), [k for k in la if la[k] != lb.get(k)][:5], [k for k in lb if k not in la][:5]])
        C = pg.evaluate('__C'); c('تأكيد مستقل لكل قسم (%d)، والمعاينة بعدها: لا فرق' % len(L), len(C) == len(L) > 0 and not btns(pg) and box(pg).count('استُعيد وتحققتُ') == len(L), [len(C), btns(pg)[:3]]); c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # 2) قاعدة فيها بيانات أحدث: لا حذف، ونسخة من الحالي قبل الكتابة
        cur = json.loads(json.dumps(src)); cur['roster'] = {'7': 'اسم مصحَّح', '9': 'تلميذ جديد'}; cur['daily_nb'] = {'2026-12-16': {'n': 'يوم جديد'}}; cur['events']['e2'] = {'title': 'مناسبة جديدة'}; cur['announcement'] = {'t': 'شكل آخر'}; cur['polls'] = {'p1': 'ليس في الملف'}
        pg = start(cur); t = load(pg, fp('ok.json')); L = btns(pg); row = lambda k: pg.evaluate("k=>([...document.querySelectorAll('#brBox .br1')].find(e=>e.querySelector('b').textContent===k)||{innerText:''}).innerText", k)
        c('المعاينة تعدّ لكل قسم ما يُضاف وما يتغيّر وما يبقى', L == ['roster', 'daily_nb'] and 'يُضاف 1 · ✏️ يتغيّر 1 · يبقى 1' in row('قائمة القسم') and 'يُضاف 6 · ✏️ يتغيّر 0 · يبقى 1' in row('الكراس اليومي'), [L, row('قائمة القسم'), row('الكراس اليومي')])
        c('... وتُظهر القيمة الحالية وما سيحلّ محلّها', 'اسم مصحَّح' in pg.evaluate("()=>document.getElementById('brBox').textContent") and 'تلميذ وهمي ثان' in pg.evaluate("()=>document.getElementById('brBox').textContent"), row('قائمة القسم')); c('قيمة أمام قائمة: لا تُمسّ، ويُذكر ذلك', 'شكله مختلف' in row('الإعلانات') and 'announcement' not in L, row('الإعلانات'))
        pg.evaluate("__Y=false"); press(pg, 'roster'); f = files(pg); n = pg.evaluate('__N'); c('«إلغاء»: لا كتابة، والنسخة من الحالي نزلت قبل السؤال', live(pg) == cur and not writes(pg) and len(f) == 1 and n[0].startswith('قبل-الاستعادة-2026-12-15-') and n[0] in pg.evaluate('__C')[0], [writes(pg)[:3], n, pg.evaluate('__C')[:1]])
        K = json.loads(f[0]) if f else {'data': {}}; c('نسخة الحالي فيها ما كان في الأقسام التي ستتغير', K['data'] == {k: cur[k] for k in ('roster', 'daily_nb')}, list(K['data'])); put('cur.json', f[0] if f else '')
        pg.evaluate("__Y=true"); press(pg, 'roster'); o = live(pg); c('استعادة قسم: لا يمسّ غيره، ولا يحذف ما ليس في الملف', o == dict(cur, roster={'7': 'تلميذ وهمي', '8': 'تلميذ وهمي ثان', '9': 'تلميذ جديد'}), o.get('roster')); press(pg, 'daily_nb'); o = live(pg); c('قسم ثانٍ: يُضاف القديم ويبقى الجديد، بلا نسخة مكررة', set(o['daily_nb']) == {'2026-12-15', '2026-12-16'} and o['polls'] == cur['polls'] and o['events'] == cur['events'] and len(files(pg)) == 1, [list(o['daily_nb']), len(files(pg))])
        t = load(pg, fp('cur.json')); press(pg, 'roster'); o = live(pg); c('نسخة الحالي نفسها تُستعاد: يرجع الاسم المصحَّح', o['roster']['7'] == 'اسم مصحَّح' and 'ليست في الملف، ولن تُمسّ' in t, [o['roster'], t[:200]]); pg.context.close()
        # 3) تغيّر القسم بعد المعاينة، والكتابة تفشل
        pg = start({'roster': {'7': 'قديم'}}); load(pg, fp('ok.json')); pg.evaluate("()=>__R0.call(fdb,'roster').update({'8':'كُتب الآن'})"); press(pg, 'roster'); o = live(pg); c('تغيّر القسم في جهاز آخر بعد المعاينة: يتوقف ويعرض الأرقام الجديدة', o == {'roster': {'7': 'قديم', '8': 'كُتب الآن'}} and not pg.evaluate('__C') and 'يتغيّر 2' in row('قائمة القسم') and 'بعد المعاينة' in row('قائمة القسم'), [o, row('قائمة القسم')])
        press(pg, 'roster'); c('... ثم يُستعاد بعد مراجعته', live(pg)['roster'] == SD['roster'], live(pg).get('roster')); pg.evaluate("()=>{const o=fdb.ref;window.__o=o;fdb.ref=function(p){const r=o.apply(this,arguments);if(!p)r.update=()=>Promise.reject({code:'PERMISSION_DENIED'});return r}}"); press(pg, 'events'); t = row('المناسبات'); c('القاعدة ترفض الكتابة: لا «✅»، والسبب مذكور', 'رفضتها قواعد' in t and '✅' not in t and 'events' not in live(pg), t)
        pg.evaluate("()=>{fdb.ref=function(p){const r=__o.apply(this,arguments);if(!p)r.update=()=>new Promise(()=>{});return r}}"); press(pg, 'events'); t = row('المناسبات'); c('التأكيد لا يصل: لا «✅»', 'لم تؤكد السحابة' in t and '✅' not in t, t); pg.context.close()
        pg = start(cur); pg.evaluate("__M={roster:'fail'}"); load(pg, fp('ok.json')); c('قسم لم تُقرأ نسخته الحالية: لا زر استعادة له', 'roster' not in btns(pg) and 'daily_nb' in btns(pg) and 'لا يُستعاد الآن' in row('قائمة القسم'), row('قائمة القسم')); pg.evaluate("__M={}"); pg.evaluate("()=>[...document.querySelectorAll('#brBox button')].find(b=>b.textContent.includes('أعد قراءة')).click()"); pg.wait_for_timeout(500); c('... ثم يظهر بعد «أعد قراءة ما لم يصل»', 'roster' in btns(pg), btns(pg)); pg.context.close()
        # 4) ملفات تُرفض
        def mod(f): o = json.loads(T or '{"data":{},"nodes":{}}'); f(o); return o
        def fix(o, r, v):    # يغيّر قسمًا ويصحح عدّه وبصمته، كملف صُنع بخبث
            s = json.dumps(v, ensure_ascii=False, separators=(',', ':')); o['data'][r] = v; o['nodes'][r] = {'st': 'ok', 'n': len(v), 'l': len(leaves(v)), 'len': len(s), 'sum': pg.evaluate("s=>typeof BK==='undefined'?'':BK.sum(s)", s)}
        # 5) ما قد يُنفَّذ لا يُستعاد
        def sealed(pg, data):    # ملف سليم الشكل والبصمة، كما يصنعه من يعرف الصيغة
            N = pg.evaluate("d=>{const o={};for(const r in d){const s=JSON.stringify(d[r]);o[r]={st:'ok',n:BK.kids(d[r]),l:BK.leaves(d[r]),len:s.length,sum:BK.sum(s)}}return o}", data); return put('made.json', {'format': 'said-backup', 'v': 2, 'app': '', 'saved': now, 'complete': True, 'count': len(N), 'nodes': N, 'data': data, 'end': 1})
        EVC = {'evcode': 'window.__RAN=1', 'gq': {'a': 'x'}}; pg = start({'roster': {'7': 'قديم'}}); t = load(pg, sealed(pg, {'tseed': EVC, 'archive': {'a1': {'title': 'وثيقة', 'html': '<script>opener.__RAN=1</script>'}}, 'roster': {'7': 'من الملف'}, 'settings': {'aiUrl': 'https://example.invalid/x', 'aiEnabled': True}}))
        L = btns(pg); [press(pg, k) for k in L]; pg.evaluate("()=>{['tseed','archive'].forEach(r=>{try{BR.restore(r)}catch(e){}})}"); pg.wait_for_timeout(600); o = live(pg); p2 = E.app(theme=th, seed=dict(o), now=now); p2.wait_for_timeout(2500); ran = p2.evaluate("window.__RAN||0"); p2.context.close()
        c('البذور (tseed) لا تُستعاد إطلاقًا، ولا يعمل نصها عند دخول الأستاذ', 'tseed' not in o and 'tseed' not in L and not ran and 'لا تُستعاد أبدًا' in t and 'البذور' in t and o['roster'] == {'7': 'من الملف'}, [list(o), L, ran]); c('ولا صفحات الأرشيف، ولا عنوان خادم المساعد', 'archive' not in o and o.get('settings') == {'aiEnabled': True}, [list(o), o.get('settings')]); pg.context.close()
        X = ['<img src=x onerror=alert(1)>', 'x"><svg/onload=alert(1)>', "k');alert(1);('", "x'-alert(1)-'", '" onfocus=alert(1) autofocus "', 'javascript:alert(1)', 'java\tscript:alert(1)', 'data:text/html,<b>x', 'data:image/svg+xml;base64,PHN2Zz4=', '&#39;);alert(1);(&#39;', 'jav&#x61;script:alert(1)', '</textarea><script>1</script>']
        OK = ['قال: "نعم"، ثم سكت.', '5 < 7 و 9 > 3', "l'école, c'est (bien)", 'https://example.invalid/a?b=1&c=2', 'أ) ب) ج)', '«س» (ص)', 'data:image/png;base64,iVBORw0KGgo=', 'data:audio/webm;codecs=opus;base64,GkXf', 'سطر\nثان', '1 = 1', '★ أساسي: 3 + 4']
        pg = start({}); t = load(pg, sealed(pg, {'events': dict({'x%d' % i: {'title': v, 'type': 'other'} for i, v in enumerate(X)}, **{'k%d' % i: {'title': v} for i, v in enumerate(OK)}, **{"m');alert(1);('": {'title': 'اسم خبيث'}, 'n"><img src=x>': {'title': 'اسم خبيث'}})})); press(pg, 'events'); o = live(pg).get('events') or {}
        c('قيم وأسماء فيها شيفرة (%d) لا تُكتب، وتُعرض للأستاذ' % (len(X) + 2), all('title' not in (o.get('x%d' % i) or {}) for i in range(len(X))) and len(o) == len(X) + len(OK) and 'لا يُستعاد %d' % (len(X) + 2) in t and not pg.query_selector('#brBox img, #brBox svg'), [[X[i] for i in range(len(X)) if 'title' in (o.get('x%d' % i) or {})], len(o), t[-300:]]); c('والنصوص السليمة الشبيهة بها (%d) تُكتب كلها' % len(OK), [(o.get('k%d' % i) or {}).get('title') for i in range(len(OK))] == OK, [v for i, v in enumerate(OK) if (o.get('k%d' % i) or {}).get('title') != v]); pg.context.close()
        # 6) القوائم المرتبة
        Q = lambda *a: [{'q': 'سؤال ' + x, 'o': ['أ', 'ب'], 'c': 0} for x in a]; D1 = '2026-12-15'
        cl = {'quizzes': {'math': {'z1': {'title': 'عنوان جديد', 'mcq': Q('أول', 'ثانٍ معدّل', 'ثالث', 'رابع أضفته')}, 'z2': {'mcq': Q('أ')}}}, 'roster': {str(i): 'تلميذ %d' % i for i in range(1, 8)}}; cl['roster'] = [None] + [cl['roster'][str(i)] for i in range(1, 8)]
        fl = {'quizzes': {'math': {'z1': {'title': 'عنوان قديم', 'mcq': Q('أول', 'ثانٍ', 'ثالث')}, 'z2': {'mcq': Q('أ')}, 'z3': {'mcq': Q('جديد')}}}, 'roster': [None] + ['تلميذ %d' % i for i in range(1, 6)] + ['اسم آخر']}
        pg = start(cl); t = load(pg, sealed(pg, fl)); lb = lambda k: pg.evaluate("k=>{const b=[...document.querySelectorAll('#brBox button[data-lr]')].filter(b=>!k||b.dataset.l===k);if(k&&b[0])b[0].click();return b.length}", k); press(pg, 'quizzes'); o = live(pg)['quizzes']['math']
        c('قائمة مرتبة مختلفة: زر القسم لا يدمجها ولا يمسّها، ويستعيد ما حولها', o['z1']['mcq'] == cl['quizzes']['math']['z1']['mcq'] and o['z1']['title'] == 'عنوان قديم' and o['z3'] == fl['quizzes']['math']['z3'] and 'زر وتأكيد' in pg.evaluate('__C')[-1], o['z1'])
        c('المعاينة تعرض ما سيضيع لو استُبدلت، والقائمة المطابقة لا تُذكر', lb('') == 1 and 'في السحابة 4 · في الملف 3 · يضيع لو استُبدلت: 2' in t and 'رابع أضفته' in t and 'ثانٍ معدّل' in t, [lb(''), t[-500:]])
        pg.evaluate("__Y=false"); n = len(pg.evaluate('__C')); lb('math/z1/mcq'); pg.wait_for_timeout(200); pg.wait_for_function(idle); C = pg.evaluate('__C'); c('زرها يفتح تأكيدًا منفصلًا يسمّي ما سيضيع، و«إلغاء» لا يكتب', len(C) == n + 1 and 'سيضيع من السحابة 2' in C[-1] and 'رابع أضفته' in C[-1] and 'ثانٍ معدّل' in C[-1] and 'سؤال ثالث' not in C[-1] and live(pg)['quizzes']['math']['z1']['mcq'] == cl['quizzes']['math']['z1']['mcq'], C[-1:])
        pg.evaluate("__Y=true"); lb('math/z1/mcq'); pg.wait_for_timeout(200); pg.wait_for_function(idle); o = live(pg); c('«موافق»: تحلّ قائمة الملف كاملة محلها، ولا يُمسّ غيرها', o['quizzes']['math']['z1'] == fl['quizzes']['math']['z1'] and o['quizzes']['math']['z2'] == cl['quizzes']['math']['z2'] and leaves(o['roster']) == leaves(cl['roster']) and lb('') == 0, o['quizzes']['math']['z1'])
        K = [json.loads(x) for x in files(pg)]; c('نسخة الحالي قبل الاستبدال فيها القائمة التي ضاعت', any(((k['data'].get('quizzes') or {}).get('math') or {}).get('z1', {}).get('mcq') == cl['quizzes']['math']['z1']['mcq'] for k in K), len(K)); press(pg, 'roster'); o = live(pg)['roster']; c('المرقّم بأرقام التلاميذ ليس قائمة مرتبة: يُقارن رقمًا رقمًا، ولا يُحذف الزائد', leaves(o) == leaves([None] + ['تلميذ %d' % i for i in range(1, 6)] + ['اسم آخر', 'تلميذ 7']), o); c('لا أخطاء في هذه الشاشات', not pg.errs, pg.errs[:3]); pg.context.close()
        pg = start({'roster': {'7': 'x'}}); BAD = [('مقطوع', T[:len(T) // 2]), ('فارغ', ''), ('ليس JSON', 'مرحبا'), ('JSON من مكان آخر', {'a': 1}), ('ملف كراس', {'format': 'said-notebook', 'days': {}}), ('الصيغة القديمة', {'saved': '2026-12-01', 'roster': {'7': 'x'}, 'events': None}), ('قيمة غُيّرت', T.replace('تلميذ وهمي ثان', 'تلميذ وهمي ثالث')), ('تقول كاملة وفيها قسم فشل', mod(lambda o: (o['nodes'].update(roster={'st': 'fail'}), o['data'].pop('roster', 0)))),    # النسخة الناقصة الصادقة تُقبل منذ 151.314 (المجموعة 32)
           
            ('قسم حُذف من البيانات', mod(lambda o: o['data'].pop('events', 0))), ('قسم حُذف كله', mod(lambda o: (o['data'].pop('events', 0), o['nodes'].pop('events', 0)))), ('قسم زائد', mod(lambda o: (o['data'].update(zzz={'a': 1}), o['nodes'].update(zzz={'st': 'ok', 'n': 1, 'l': 1, 'len': 7, 'sum': 'x'}), o.update(count=o.get('count', 0) + 1)))), ('صيغة أحدث', mod(lambda o: o.update(v=3))), ('بلا نهاية', mod(lambda o: o.pop('end', 0))),
            ('اسم يخرج من مكانه', mod(lambda o: fix(o, 'roster', {'7/../../settings': 'x'}))), ('اسم لا تقبله Firebase', mod(lambda o: fix(o, 'roster', {'a.b': 'x'}))), ('قسم صار قائمة فارغة', mod(lambda o: fix(o, 'roster', {})) if 0 else mod(lambda o: o['nodes'].update(roster={'st': 'ok', 'n': 0, 'l': 0, 'len': 2, 'sum': ''})))]
        res = []
        for n, o in BAD:
            t = load(pg, put('bad.json', o)); ok = 'رُفض الملف' in t and not btns(pg); res.append((n, ok, t.replace('\n', ' ')[:110]))
        c('ملفات تالفة أو ناقصة أو غريبة (%d نوعًا): تُرفض كلها بسبب مكتوب، ولا كتابة' % len(BAD), all(x[1] for x in res) and len({x[2] for x in res}) >= 8 and live(pg) == {'roster': {'7': 'x'}}, [x for x in res if not x[1]] or [x[2] for x in res][:3])
        t = load(pg, fp('ok.json')); c('ثم ملف سليم: يُقبل', 'roster' in btns(pg) and 'رُفض' not in t, t[:200]); g = pg.evaluate("()=>{const e=document.querySelector('#brBox .bk');if(!e)return null;const s=getComputedStyle(e),r=e.getBoundingClientRect();return [s.color,s.backgroundColor,r.left>=0&&r.right<=innerWidth,e.scrollWidth<=e.clientWidth+1]}"); c('المعاينة مقروءة وداخل الشاشة', bool(g) and lum_gap(g[0], g[1]) >= 7 and g[2] and g[3], g); pg.context.close()
    shutil.rmtree(tmp, ignore_errors=True)

# ---------- 30: ملف العمل التربوي لفترة طويلة ----------
def t_visitlong(E, R):
    d0, now, NB = datetime.date(2026, 9, 21), '2026-12-24T17:00:00Z', {}
    for i in range(248):    # كل أيام الدراسة من 21-09-2026 إلى 26-05-2027، إلا يومًا خاليًا
        d = d0 + datetime.timedelta(i)
        if d.weekday() not in (4, 5) and d.isoformat() != '2026-12-01': NB[d.isoformat()] = {'f': {'m0_t': 'درس ' + d.isoformat()}, 'n': '', 'idx': (d.weekday() + 1) % 7}
    PRE = """()=>{window.__P=[];window.__A=[];window.__M='';window.__W=[];window.alert=m=>__A.push(String(m));window.confirm=m=>{__A.push('سؤال: '+m);return true};const st=window.setTimeout;window.setTimeout=(f,t,...a)=>st(f,t===20000?250:t===12000?1500:t,...a);
      window.print=()=>{const r=document.getElementById('dnPrintRoot');__P.push({d:r?[...r.querySelectorAll('.dns')].map(e=>(/درس (\\d{4}-\\d\\d-\\d\\d)/.exec(e.innerText)||[0,'?'])[1]):[],t:r?[...r.querySelectorAll('.tt')].map(e=>e.textContent):[],pdf:window.__PDF_MODE||0});setTimeout(()=>window.dispatchEvent(new Event('afterprint')),30)};
      const o=fdb.ref;fdb.ref=function(p){const r=o.apply(this,arguments),n=r.once;r.once=function(){if(__M&&p==='daily_nb/'+__M)return Promise.reject(new Error('net'));if(__M==='slow'&&p==='homework')return new Promise(k=>st(()=>k(n.apply(r,arguments)),900));return n.apply(r,arguments)};['set','update','remove'].forEach(m=>{const f=r[m];r[m]=function(){if((p||'').startsWith('daily_nb'))__W.push(p);return f.apply(r,arguments)}});return r}}"""
    days = lambda a, b: [k for k in sorted(NB) if a <= k <= b]
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(at=now): pg = E.app(theme=th, seed={'daily_nb': NB}, now=at); pg.evaluate(PRE); pg.evaluate("tfOpen()"); pg.wait_for_timeout(400); pg.evaluate("tfTab('visit')"); pg.wait_for_timeout(500); return pg
        def go(pg, js, a=None, b=None):    # يضبط الفترة كما يفعل الأستاذ، ثم يجهّز، وينتظر الطباعة أو التنبيه
            pg.evaluate("([a,b])=>{if(a)document.getElementById('vs_from').value=a;if(b)document.getElementById('vs_to').value=b;__P.length=__A.length=0}", [a, b]); pg.evaluate("()=>{%s;0}" % js); pg.wait_for_function("()=>__P.length||__A.length||/⚠️ (?!لم تُحمَّل)/.test(document.getElementById('vs_st').innerText)", timeout=90000); pg.wait_for_function("()=>!document.getElementById('dnPrintRoot')", timeout=60000); pg.wait_for_timeout(150)    # انتهاء الطباعة السابقة قبل التالية
            return pg.evaluate("()=>({p:__P.splice(0),a:__A.splice(0),st:document.getElementById('vs_st').innerText})")
        miss = lambda r, want: [len(r['p']), len(r['p'][0]['d']) if r['p'] else 0, len(want), [x for x in want if not r['p'] or x not in r['p'][0]['d']][:4], r['a'][:1]]
        # من بداية السنة إلى اليوم: كما يفتحها الأستاذ، دون تغيير الفترة
        pg = start(); r = go(pg, 'visitPrint()'); w = days('2026-09-21', '2026-12-24')
        c('من بداية السنة إلى 24 ديسمبر: كل الأيام المكتوبة (%d) تُطبع بالترتيب' % len(w), len(w) == 68 and r['p'] and r['p'][0]['d'] == w, miss(r, w)); c('اليوم الخالي يُذكر، والعدد في الرسالة صحيح', '(68 يوم' in r['st'] and '2026-12-01' in r['st'], r['st'][:200]); c('الطباعة لا تكتب في الكراس، ولا أخطاء', not pg.evaluate('__W') and not pg.errs, [pg.evaluate('__W')[:2], pg.errs[:2]])
        T = lambda r: ' '.join(r['p'][0]['t']) if r['p'] else ''; c('سجل المناداة لكل الأشهر، ومنها ديسمبر', all(('سجل المناداة — ' + m) in T(r) for m in ('سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر')), [x for x in (r['p'][0]['t'] if r['p'] else []) if 'المناداة' in x])
        r = go(pg, 'visitSummary()'); c('وكذلك في ملف الملخصات للسنة', 'سجل المناداة — ديسمبر' in T(r) and r['p'][0]['d'] == [], [x for x in (r['p'][0]['t'] if r['p'] else []) if 'المناداة' in x])
        r = go(pg, 'visitWeek(12)'); w = days('2026-12-06', '2026-12-10'); c('ملف أسبوع واحد كما كان: أيامه الخمسة وحدها', len(w) == 5 and r['p'] and r['p'][0]['d'] == w, miss(r, w)); pg.context.close()
        # فترات بحدود دقيقة
        pg = start()
        for a, b, nm in (('2026-10-04', '2026-12-04', '62 يومًا بالضبط'), ('2026-10-04', '2026-12-06', '64 يومًا'), ('2026-11-22', '2026-12-24', 'فترة قصيرة')): r = go(pg, 'visitPrint()', a, b); w = days(a, b); c('%s: %d يومًا مكتوبًا، لا ينقص واحد' % (nm, len(w)), r['p'] and r['p'][0]['d'] == w, miss(r, w))
        # يوم بعد الحد القديم لا يصل
        pg.evaluate("__M='2026-12-20'"); r = go(pg, 'visitPrint()', '2026-09-20', '2026-12-24'); c('يوم من ديسمبر لا يصل من السحابة: لا طباعة، وتنبيه باسمه', not r['p'] and len(r['a']) == 1 and 'الأحد 20 ديسمبر' in r['a'][0], r['a'] or miss(r, []))
        # تاريخ خاطئ
        pg.evaluate("__M=''"); r = go(pg, 'visitPrint()', '2026-09-20', '2036-12-24'); c('فترة أطول من سنة: رسالة، لا ملف مبتور', not r['p'] and len(r['a']) == 1 and 'أطول من سنة' in r['a'][0], r['a'] or [len(r['p']), r['st'][:80]])
        # ملف طويل يتجاوز مهلة PDF
        pg.evaluate("__M='slow'"); r = go(pg, "pdfGo(function(){visitPrint()},'x')", '2026-09-20', '2026-12-24'); c('التجهيز يتجاوز المهلة وقد اخترت PDF: يخرج PDF لا نافذة طباعة', r['p'] and r['p'][0]['pdf'] == 1, [x['pdf'] for x in r['p']]); pg.evaluate("window.__PDF_MODE=0"); r = go(pg, 'visitPrint()'); c('... وزر الطباعة يبقى طباعة', r['p'] and r['p'][0]['pdf'] == 0, [x['pdf'] for x in r['p']]); pg.context.close()
        if th == 'light': pg = start('2027-05-26T17:00:00Z'); r = go(pg, 'visitPrint()'); w = days('2026-09-21', '2027-05-26'); c('السنة الدراسية كلها (%d يومًا) في ملف واحد' % len(w), len(w) > 170 and r['p'] and r['p'][0]['d'] == w, miss(r, w)); pg.context.close()

# ---------- 31: تحميل كل الكراس (PDF) من السحابة ----------
def t_allpdf(E, R):
    now = '2026-10-06T09:00:00Z'; D = ['2026-09-21', '2026-09-22', '2026-09-23', '2026-09-24', '2026-09-27', '2026-09-28', '2026-10-04']
    NB = {d: {'f': {'m0_t': 'سحابة ' + d}, 'n': '', 'idx': 0} for d in D}; NB[D[2]]['rows'] = [{'p': 'm', 'n': 'حصة خاصة أ', 'd': 45}, {'p': 'm', 'n': 'حصة خاصة ب', 'd': 45}]
    OLD = {'dn_' + D[1]: {'f': {'m0_t': 'نص قديم'}, 'n': 'ملاحظة قديمة', 's': 1}, 'dnov_' + D[3]: [{'p': 'm', 'n': 'حصة قديمة', 'd': 45}]}
    PRE = """()=>{window.__S=[];window.__A=[];window.__F=[];window.__W=[];window.__M={};window.alert=m=>__A.push(String(m));window.confirm=()=>true;const st=window.setTimeout;window.setTimeout=(f,t,...a)=>st(f,t===20000?1500:t,...a);
      const s=XMLSerializer.prototype.serializeToString;XMLSerializer.prototype.serializeToString=function(n){const x=n.querySelector&&n.querySelector('.dns');if(x)__S.push(x.textContent.replace(/\\s+/g,' '));return s.apply(this,arguments)};
      const cu=URL.createObjectURL;URL.createObjectURL=function(b){if(b.type==='application/pdf')b.text().then(t=>__F.push((/\\/Count (\\d+)/.exec(t)||[0,0])[1]*1));return cu.apply(URL,arguments)};HTMLAnchorElement.prototype.click=function(){};
      const o=fdb.ref;fdb.ref=function(p){const r=o.apply(this,arguments),n=r.once,q=p||'';r.once=function(){const k=Object.keys(__M).find(x=>(q+'/').startsWith(x)||(__M.root&&q==='daily_nb')),m=k&&__M[k];return m==='fail'?Promise.reject(new Error('net')):m==='hang'?new Promise(()=>{}):n.apply(r,arguments)};['set','update','remove'].forEach(m=>{const f=r[m];r[m]=function(){if(!q.startsWith('daily_nb'))return f.apply(r,arguments);if(__M.deny)return Promise.reject(new Error('deny'));__W.push(q);return f.apply(r,arguments)}});return r}}"""
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(nb=NB, loc=None, M=None):
            pg = E.app(theme=th, seed={'daily_nb': nb}, now=now); pg.evaluate("o=>Object.keys(o||{}).forEach(k=>localStorage.setItem(k,JSON.stringify(o[k])))", loc); pg.evaluate(PRE); pg.evaluate("dnOpen(2)"); pg.wait_for_timeout(600); pg.evaluate("m=>{__M=m||{};__W.length=__A.length=0}", M); return pg
        def go(pg, wait=12000):    # يضغط الزر نفسه، وينتظر رسالة النهاية
            pg.evaluate("()=>{__S.length=__F.length=__A.length=0;document.getElementById('dn_st').textContent='';document.querySelector('.dnall-btn').click()}")
            try: pg.wait_for_function("()=>/✅|⚠️|لا أيام/.test(document.getElementById('dn_st').textContent)", timeout=wait)
            except Exception: pass
            pg.wait_for_timeout(300); return pg.evaluate("()=>({s:__S.slice(),a:__A.slice(),f:__F.slice(),w:__W.slice(),st:document.getElementById('dn_st').textContent})")
        full = lambda r, days=D: r['f'] == [len(days)] and len(r['s']) == len(days) and all('سحابة ' + d in x for d, x in zip(days, r['s']))
        brief = lambda r: [r['f'], len(r['s']), r['a'], r['st'][:200]]
        # نسخة هاتف قديمة
        pg = start(loc=OLD); r = go(pg); c('نسخة هاتف قديمة: الملف بنص السحابة، يومًا يومًا وبالترتيب', full(r) and 'قديم' not in ''.join(r['s']), brief(r) + [x[-150:] for x in r['s'] if 'قديم' in x])
        S = (r['s'] + [''] * 7)[:7]; c('ترتيب الحصص الخاص بيوم يخرج كما في السحابة', 'حصة خاصة أ' in S[2] and 'حصة خاصة ب' in S[2] and 'حصة خاصة' not in S[1] + S[3] and 'حصة قديمة' not in S[3], S[2][60:260])
        c('لا كتابة في الكراس، ولا تنبيه، ولا أخطاء', not r['w'] and not r['a'] and not pg.errs, [r['w'], r['a'], pg.errs[:2]]); c('الأيام الخالية تُذكر، والعدد صحيح', '7 يومًا' in r['st'] and 'الثلاثاء 29 سبتمبر' in r['st'] and 'الأحد 27' not in r['st'], r['st'])
        g = pg.evaluate("()=>({d:DN.date,v:document.querySelector('#dnSheet .dnf[data-k=m0_t]').value,o:Object.keys(DN_OV).filter(k=>DN_OV[k])})"); c('الشاشة تبقى على يومها، بلا أثر من أيام الملف', g['d'] == '2026-10-06' and g['v'] == '' and g['o'] == [], g); pg.context.close()
        # يوم مُسح من جهاز آخر
        nb = {k: v for k, v in NB.items() if k != D[1]}; pg = start(nb, OLD); r = go(pg); c('يوم مُسح في السحابة: لا يعود من الهاتف', full(r, [d for d in D if d != D[1]]) and 'قديم' not in ''.join(r['s']) and 'الثلاثاء 22 سبتمبر' in r['st'], brief(r)); pg.context.close()
        # يوم واحد لا يصل، ثم يصل
        pg = start(loc=OLD, M={'daily_nb/' + D[4]: 'hang', 'root': 'hang'}); r = go(pg); c('يوم واحد لا يصل: لا ملف، وتنبيه باسمه وحده', not r['f'] and not r['s'] and len(r['a']) == 1 and 'الأحد 27 سبتمبر' in r['a'][0] and 'الاثنين' not in r['a'][0] and 'الأحد 27 سبتمبر' in r['st'], brief(r))
        pg.evaluate("__M={}"); r = go(pg); c('... ثم يصل: الزر يعمل ويخرج الملف كاملًا', full(r), brief(r)); pg.context.close()
        # القراءة تفشل كلها
        pg = start(loc=OLD, M={'daily_nb/': 'fail'}); r = go(pg); c('القراءة فشلت: لا ملف ناقص مع «✅»', not r['f'] and len(r['a']) == 1 and 'لم يصل الكراس' in r['st'] and '✅' not in r['st'], brief(r)); pg.context.close()
        pg = start(M={'daily_nb/': 'fail'}); r = go(pg); c('القراءة فشلت في هاتف جديد: لا يقول «لا أيام مكتوبة»', not r['f'] and len(r['a']) == 1 and 'لا أيام' not in r['st'], brief(r)); pg.context.close()
        M = {'daily_nb/2026-%s' % x: 'fail' for x in ('09-21', '09-22', '09-23', '09-24', '09-27', '09-28', '09-29')}; M['root'] = 'fail'; pg = start(M=M); r = go(pg); c('أيام كثيرة لم تصل: خمسة أسماء ثم العدد', not r['f'] and len(r['a']) == 1 and 'الأحد 27 سبتمبر، و2 غيرها' in r['a'][0], brief(r)); pg.context.close()
        pg = start(loc=OLD); pg.context.set_offline(True); r = go(pg, 3000); pg.context.set_offline(False); c('دون إنترنت: تنبيه فوري ولا ملف', not r['f'] and len(r['a']) == 1, brief(r)); pg.context.close()
        # ما كُتب في الهاتف ولم يصل بعد
        nb = dict(NB, **{'2026-10-06': {'f': {'m0_t': 'سحابة 2026-10-06'}, 'n': '', 'idx': 2}}); pg = start(nb); pg.evaluate("()=>{__M={deny:1};const e=document.querySelector('#dnSheet .dnf[data-k=m0_o]');e.value='هدف لم يصل';dnInput(e);dnSave()}"); pg.wait_for_timeout(400); r = go(pg)
        c('كتابة لم تصل بعد: تدخل الملف مع نص السحابة، والرسالة تذكرها', full(r, D + ['2026-10-06']) and 'هدف لم يصل' in r['s'][-1] and 'لم تصل إلى السحابة بعد' in r['st'], brief(r)); pg.context.close()
        pg = start(loc={'dn_' + D[0]: {'f': {'m0_t': 'نص آخر', 'm1_t': 'في الهاتف وحده'}, 'n': ''}}); r = go(pg); c('نسخة قبل التحديث: نص السحابة، والمختلف يُذكر، وما في الهاتف وحده لا يسقط', full(r) and 'في الهاتف وحده' in r['s'][0] and 'نص آخر' not in r['s'][0] and 'نصان مختلفان في الاثنين 21' in r['st'] and not r['w'], brief(r)); pg.context.close()
        pg = start({}); r = go(pg); c('كراس خالٍ فعلًا: «لا أيام مكتوبة» ولا ملف', not r['f'] and not r['a'] and 'لا أيام مكتوبة' in r['st'], brief(r)); pg.context.close()

# ---------- 32: الاستعادة من نسخة ناقصة ----------
def t_partial(E, R):
    need = bk_nodes(E.index); SD = bk_seed(need); now = '2026-12-25T16:00:00Z'; tmp = tempfile.mkdtemp(); NO = ('tseed', 'archive'); idle = "()=>typeof BR==='undefined'||!BR.busy()"
    BAD = {'pwtemp': 'كلمات السر المؤقتة: الأولياء', 'pwtemps': 'كلمات السر المؤقتة: التلاميذ', 'weekboard': 'لوحة القيادة الأسبوعية', 'adm': 'أوراق أدمج مكتسباتي'}    # ما رفضته القواعد على هاتف الأستاذ
    def put(n, o): p = os.path.join(tmp, n); open(p, 'w', encoding='utf-8').write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, separators=(',', ':'))); return p
    ALL = "async()=>{const o={};for(const r of %s){const v=(await __R0.call(fdb,r).once('value')).val();if(v!=null)o[r]=v}return o}" % json.dumps(sorted(need))
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(db, M=None): pg = E.app(theme=th, now=now); pg.evaluate("goTo('reports')"); pg.wait_for_timeout(900); pg.evaluate(BK_CAP); pg.evaluate("([d,m])=>{window.__M=m;window.__C=[];window.confirm=m=>{__C.push(String(m));return true};return __R0.call(fdb,'').set(d)}", [db, M or {}]); pg.evaluate("__W.length=0"); return pg
        live = lambda pg: pg.evaluate(ALL); box = lambda pg: pg.evaluate("()=>document.getElementById('brBox').textContent"); btns = lambda pg: pg.evaluate("()=>[...document.querySelectorAll('#brBox button[data-r]')].map(b=>b.dataset.r)"); writes = lambda pg: [w for w in pg.evaluate('__W') if w.split(' ')[0] != 'push']
        def load(pg, p): pg.set_input_files('#br_f', p); pg.wait_for_timeout(300); pg.wait_for_function(idle, timeout=30000); return box(pg)
        # نسخة تُصنع بالزر نفسه، والقواعد ترفض الأقسام الأربعة
        pg = start(SD, {k: 'deny' for k in BAD}); pg.evaluate("()=>{backupAll();0}"); pg.wait_for_timeout(2500); t = pg.evaluate("()=>document.getElementById('bkBox').textContent"); pg.evaluate("()=>[...document.querySelectorAll('#bkBox button')].find(b=>b.textContent.includes('الناقصة')).click()"); pg.wait_for_timeout(300); T = pg.evaluate("()=>__F[__F.length-1].text()").lstrip('\ufeff'); J = json.loads(T)
        c('تقرير النسخ يقول إن النسخة الناقصة تصلح للاستعادة', J['complete'] is False and sorted(k for k, v in J['nodes'].items() if v['st'] == 'fail') == sorted(BAD) and 'تُستعاد منها الأقسام السليمة' in t, t[:300]); pg.context.close(); OKF = put('part.json', T)
        cur = {k: {'9': {'t': 'في السحابة ' + k}} for k in BAD}; cur['roster'] = {'7': 'اسم حالي', '9': 'تلميذ جديد'}; pg = start(cur); t = load(pg, OKF); L = btns(pg)
        c('النسخة الناقصة تُقبل، وتُعرض أقسامها السليمة كلها', 'رُفض' not in t and set(L) == need - set(BAD) - set(NO), [t[:200], len(L)]); c('الأقسام الناقصة تُسمّى كلها مع السبب، بلا زر لها', '4 من %d' % len(need) in t and all(n in t for n in BAD.values()) and t.count('رفضتها قواعد Firebase') == 4 and not set(L) & set(BAD), t[:500]); c('المعاينة لا تكتب شيئًا', not writes(pg) and live(pg) == cur, writes(pg)[:3])
        g = pg.evaluate("()=>{const e=document.querySelector('#brBox .brm');if(!e)return null;const s=getComputedStyle(e),b=getComputedStyle(e.closest('.bk')),r=e.getBoundingClientRect();return [s.color,b.backgroundColor,r.left>=0&&r.right<=innerWidth,e.scrollWidth<=e.clientWidth+1]}"); c('التنبيه مقروء وداخل الشاشة', bool(g) and lum_gap(g[0], g[1]) >= 7 and g[2] and g[3], g)
        for r in L: pg.evaluate("r=>document.querySelector('#brBox button[data-r='+r+']').click()", r); pg.wait_for_timeout(60); pg.wait_for_function(idle, timeout=30000)
        o = live(pg); want = {k: v for k, v in SD.items() if k not in BAD and k not in NO}; want['roster'] = dict(SD['roster'], **{'9': 'تلميذ جديد'}); c('الأقسام السليمة (%d) تُستعاد وتطابق الأصل، ولا يُحذف الجديد' % len(L), L and {k: o.get(k) for k in want} == want and box(pg).count('استُعيد وتحققتُ') == len(L), [k for k in want if o.get(k) != want[k]][:5])
        pg.evaluate("L=>L.forEach(r=>{try{BR.restore(r)}catch(e){}})", list(BAD)); pg.wait_for_timeout(300); o = live(pg); c('الأقسام الناقصة لا تُمسّ في السحابة، حتى بالنداء المباشر', all(o.get(k) == cur[k] for k in BAD) and not [w for w in writes(pg) if w.split(' ')[1].split('/')[0] in BAD], {k: o.get(k) for k in BAD}); c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # ملف ناقص يناقض نفسه أو تالف
        pg = start({'roster': {'7': 'x'}})
        def mod(f): o = json.loads(T); f(o); return o
        X = [('يقول كامل وفيه قسم فاشل', mod(lambda o: o.update(complete=True)), 'يقول إنه كامل'), ('يقول ناقص ولا قسم فاشل', mod(lambda o: ([o['nodes'].pop(k) for k in BAD], o.update(count=len(o['nodes'])))), 'لا يذكر ما نقص'), ('بلا ذكر للحالة', mod(lambda o: o.pop('complete')), 'لا يذكر ما نقص'), ('قسم فاشل وله بيانات', mod(lambda o: o['data'].update(adm={'7': 'x'})), 'لا توافقه'),
            ('قسم سليم غُيّرت قيمته', T.replace('تلميذ وهمي ثان', 'تلميذ وهمي ثالث'), 'لا يطابق بصمته'), ('قسم سليم حُذف', mod(lambda o: o['data'].pop('roster')), 'لا توافقه'), ('ملف مقطوع', T[:len(T) // 2], 'مقطوع'), ('لا قسم سليمًا', mod(lambda o: (o['data'].clear(), [v.clear() or v.update(st='fail', why='x') for v in o['nodes'].values()])), 'لا قسم سليمًا')]
        res = [(n, load(pg, put('bad.json', o)), w) for n, o, w in X]; c('ملف ناقص تالف أو يناقض نفسه (%d أنواع): يُرفض بسببه، ولا كتابة' % len(X), all('رُفض الملف' in t and w in t for n, t, w in res) and live(pg) == {'roster': {'7': 'x'}}, [(n, t[:120]) for n, t, w in res if 'رُفض الملف' not in t or w not in t])
        t = load(pg, put('x.json', mod(lambda o: o['nodes']['adm'].update(why='<img src=x onerror=alert(1)>')))); c('سبب فيه شيفرة يُعرض نصًا', 'onerror' in t and not pg.query_selector('#brBox img'), t[:200]); pg.context.close()
        # نسخة كاملة: لا تنبيه
        pg = start(SD); pg.evaluate("()=>{backupAll();0}"); pg.wait_for_timeout(2500); F = put('full.json', pg.evaluate("()=>__F[0].text()").lstrip('\ufeff')); t = load(pg, F); c('النسخة الكاملة كما كانت، بلا تنبيه نقص', 'رُفض' not in t and 'معاينة' in t and 'ناقصة' not in t, t[:200]); pg.context.close()
    shutil.rmtree(tmp, ignore_errors=True)

# ---------- 33: ورقة الكراس لا تُقطع ----------
def t_sheetfit(E, R):
    now = '2026-10-08T17:00:00Z'; S = 'أن يتعرف المتعلم على هدف وهمي ويوظفه في وضعية جديدة '; LEN = {'2026-09-27': 1, '2026-09-28': 3, '2026-09-29': 2, '2026-09-30': 9, '2026-10-01': 9}    # الأحد قصير، والاثنين متوسط، والأربعاء والخميس طويلان
    NB = {d: {'f': {'%s%d_%s' % (p, j, k): t for p in 'ma' for j in range(7) for k, t in (('t', 'درس وهمي'), ('o', S * n + 'ن-%s-%s%d' % (d, p, j)), ('m', 'الكتاب، السبورة، الألواح'))}, 'n': 'ملاحظة-' + d, 'idx': 0} for d, n in LEN.items()}; DY = sorted(NB)
    # يقيس كل ورقة خرجت: هل كل نص وملاحظة ومصادقة داخل إطارها وداخل الصفحة؟
    MEAS = """window.__MS=(doc,lim)=>[...doc.querySelectorAll('.dns')].map(e=>{const b=e.getBoundingClientRect(),X=[...e.querySelectorAll('.dns-txt,.dns-note,.dns-sign')],out=X.filter(x=>{const r=x.getBoundingClientRect();return r.bottom>b.bottom+.5||r.right>b.right+1||r.left<b.left-1||(lim&&r.bottom>lim+.5)}).length,t=e.textContent;
      return {out,over:lim?b.bottom>lim+4:false,h:Math.round(b.height),m:t.match(/ن-\\d{4}-\\d\\d-\\d\\d-[ma]\\d/g)||[],n:(t.match(/ملاحظة-\\d{4}-\\d\\d-\\d\\d/g)||[]),sg:t.includes('مصادقة المدير'),z:+(e.style.zoom||1),st:e.getAttribute('style')||'',ct:t.includes('(تابع)'),nx:t.includes('يتبع'),b:[...e.querySelectorAll('.band')].map(x=>x.textContent.includes('المسائ')?'م':'ص').join('')}})"""
    PRE = """()=>{%s;window.__S=[];window.__W=[];window.__A=[];window.alert=m=>__A.push(String(m));window.confirm=()=>true;const s=XMLSerializer.prototype.serializeToString;XMLSerializer.prototype.serializeToString=function(n){const t=s.apply(this,arguments);if(n.querySelector&&n.querySelector('.dns'))__S.push(t);return t};
      HTMLAnchorElement.prototype.click=function(){window.__F=this.download};const o=fdb.ref;fdb.ref=function(p){const r=o.apply(this,arguments);['set','update','remove'].forEach(m=>{const f=r[m];r[m]=function(){if((p||'').startsWith('daily_nb'))__W.push(p);return f.apply(r,arguments)}});return r}}""" % MEAS
    # يفتح صفحة PDF كما يرسمها التطبيق: SVG بالمقاس نفسه، ثم تُقاس من داخلها
    SVG = """async([w,h])=>{const out=[];for(const t of __S.splice(0)){const u=URL.createObjectURL(new Blob(['<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'"><foreignObject x="0" y="0" width="'+w+'" height="'+h+'">'+t+'</foreignObject></svg>'],{type:'image/svg+xml'})),f=document.createElement('iframe');f.style.cssText='position:fixed;left:-9999px;top:0;border:0;width:'+w+'px;height:'+h+'px';
      await new Promise(r=>{f.onload=r;f.src=u;document.body.appendChild(f)});out.push(...__MS(f.contentDocument,h));f.remove()}return out}"""
    slots = lambda i, pg: pg.evaluate("i=>{const L=prgSlots(i),m=L.filter(r=>prgMin(r.s)<720).length;return L.map((r,k)=>k<m?'m'+k:'a'+(k-m))}", i)
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(nb=NB, mk='dnOpen(2)'):    # window.print الأصلية تبقى: هي التي تصنع PDF
            pg = E.page(theme=th, seed={'daily_nb': nb}, now=now); pg.goto(E.base + 'index.html'); pg.wait_for_function("typeof CURRENT_USER_TYPE==='string'&&CURRENT_USER_TYPE!=='anon'", timeout=30000); pg.wait_for_timeout(1500); pg.evaluate(PRE); pg.evaluate("()=>{%s}" % mk); pg.wait_for_timeout(700); pg.evaluate("d=>{if(document.getElementById('dnSheet'))dnDateChange(d);__W.length=0}", DY[1]); pg.wait_for_timeout(700); return pg
        def pdf(pg, js, w, h): pg.evaluate("()=>{window.__F='';__S.length=0;%s;0}" % js); pg.wait_for_function("()=>window.__F", timeout=90000); return pg.evaluate(SVG, [w, h])
        def prn(pg, js, w=1077, h=748):    # الطباعة من المتصفح: تُقاس الورقة بأنماط الطباعة وبعرض ورق A4 عند فتح النافذة
            pg.evaluate("()=>{window.__P=0;window.__pr=window.print;window.print=()=>{window.__P=1};%s;0}" % js); pg.wait_for_function("()=>window.__P", timeout=60000); v = pg.viewport_size; pg.set_viewport_size({'width': w, 'height': h}); pg.emulate_media(media='print'); r = pg.evaluate("()=>__MS(document.getElementById('dnPrintRoot'),0)"); pg.emulate_media(media='screen'); pg.set_viewport_size(v); pg.evaluate("()=>{window.dispatchEvent(new Event('afterprint'));window.print=window.__pr}"); return r
        def whole(L, days, pg):    # كل حصة وكل ملاحظة وكل مصادقة مرة واحدة، وبالترتيب، ولا شيء خارج الورقة
            want = ['ن-%s-%s' % (d, k) for d in days for k in slots(DY.index(d), pg)]; return [m for x in L for m in x['m']] == want and [n for x in L for n in x['n']] == ['ملاحظة-' + d for d in days] and sum(x['sg'] for x in L) == len(days) and not any(x['out'] or x['over'] or x['h'] < 700 for x in L)
        brief = lambda L: [(x['m'][:1], len(x['m']), len(x['n']), x['sg'], 'خارج %d' % x['out'], x['over'], x['z'], x['h']) for x in L][:9]
        pg = start(); L = pdf(pg, 'dnAllPdf()', 1077, 748); st = pg.evaluate("document.getElementById('dn_st').textContent"); c('كل الكراس: لا يُقطع نص ولا ملاحظة ولا مصادقة، من يوم قصير إلى طويل', whole(L, DY, pg), brief(L)); by = {d: [x for x in L if x['m'] and d in x['m'][0]] for d in DY}
        c('يوم تسعه الصفحة لا يتغير: لا تصغير ولا ارتفاع جديد', all(len(by[d]) == 1 and by[d][0]['st'] == '' for d in (DY[0], DY[2])), [by[d][0]['st'] for d in (DY[0], DY[2]) if by[d]]); x = (by[DY[1]] or [{'z': 0}]); c('يوم زاد قليلًا: صفحة واحدة، بتصغير لا ينزل عن 76٪', len(x) == 1 and .76 <= x[0]['z'] < 1, brief(x))
        a = by[DY[3]]; c('يوم طويل فيه مساء: صفحتان، الصباح ثم المساء', len(a) == 2 and a[0]['b'] == 'ص' and a[1]['b'] == 'م' and a[0]['nx'] and a[1]['ct'] and not a[0]['sg'] and not a[0]['ct'], brief(a)); a = by[DY[4]]; c('يوم طويل بلا مساء: يُقسم بين حصتين، والمصادقة في آخره وحده', len(a) >= 2 and all(y['nx'] for y in a[:-1]) and [y['sg'] for y in a] == [False] * (len(a) - 1) + [True] and all(y['ct'] for y in a[1:]), brief(a))
        c('الرسالة تسمّي الأيام الطويلة، وعدد الأيام لا يتغير', '(5 يومًا' in st and 'الأربعاء 30 سبتمبر، الخميس 1 أكتوبر' in st, st); c('لا كتابة ولا أخطاء ولا إطار باقٍ', not pg.evaluate('__W') and not pg.errs and not pg.evaluate("document.querySelectorAll('body>iframe[aria-hidden]').length"), [pg.evaluate('__W')[:2], pg.errs[:2]])
        L = pdf(pg, "document.querySelector('.dnw-btn').click()", 1123, 794); st = pg.evaluate("document.getElementById('dn_st').textContent"); u = {x['m'][0]: x for x in L if x['m']}.values(); c('تحميل الأسبوع PDF: كذلك، والعدد في الرسالة عدد الصفحات', whole(L, DY, pg) and '✅ %d صفحات' % len(L) in st and len(u) == len(L), [brief(L), st[:80]])
        L = pdf(pg, "document.querySelector('.dn-acts [onclick*=\"pdfGo(dnPrint\"]').click()", 1123, 794); c('تحميل اليوم PDF: كذلك', len(L) == 1 and whole(L, [DY[1]], pg), brief(L)); L = prn(pg, 'dnPrint()'); c('طباعة اليوم: كذلك', len(L) == 1 and whole(L, [DY[1]], pg), brief(L))
        L = prn(pg, 'dnPrintWeek()'); c('طباعة الأسبوع: كذلك، وكل صفحة بارتفاع واحد', whole(L, DY, pg) and max(x['h'] for x in L) - min(x['h'] for x in L) <= 3, brief(L)); pg.evaluate("d=>dnDateChange(d)", DY[4]); pg.wait_for_timeout(600); L = prn(pg, 'dnPrint()'); c('طباعة يوم طويل وحده: صفحتان بلا قطع', len(L) >= 2 and whole(L, [DY[4]], pg), brief(L)); pg.context.close()
        # نص واحد أطول من صفحة، وملاحظة طويلة، ويوم ملاحظته وحدها
        X = {DY[0]: {'f': {'m0_o': S * 60 + 'ن-%s-m0' % DY[0]}, 'n': '', 'idx': 0}, DY[1]: {'f': {'m0_t': 'درس'}, 'n': 'سطر وهمي\n' * 30 + 'ملاحظة-' + DY[1], 'idx': 1}, DY[2]: {'f': {}, 'n': 'ملاحظة-' + DY[2], 'idx': 2}}
        pg = start(X); L = pdf(pg, 'dnAllPdf()', 1077, 748); c('حالات قصوى (نص بطول صفحات، وملاحظة من 30 سطرًا): لا يضيع شيء', not any(x['out'] or x['over'] or x['h'] < 700 for x in L) and [m for x in L for m in x['m']] == ['ن-%s-m0' % DY[0]] and [n for x in L for n in x['n']] == ['ملاحظة-' + DY[1], 'ملاحظة-' + DY[2]] and sum(x['sg'] for x in L) == 3, brief(L)); pg.context.close()
        # ملف العمل التربوي: صفحة عمودية
        V = "document.getElementById('vs_from').value='%s';document.getElementById('vs_to').value='%s';['vs_cov','vs_att','vs_plan','vs_wrk','vs_sh','vs_memo','vs_gm','vs_dw','vs_hw','vs_pj','vs_wh'].forEach(i=>{const e=document.getElementById(i);if(e)e.checked=false});document.querySelectorAll('[id^=vs_s_]').forEach(e=>e.checked=false);" % (DY[0], DY[4])
        pg = start(mk="tfOpen();setTimeout(()=>tfTab('visit'),400)"); pg.wait_for_timeout(600); L = pdf(pg, V + "pdfGo(function(){visitPrint()},'x')", 794, 1123); c('ملف العمل PDF: ورقة كل يوم كاملة داخل إطارها', whole(L, DY, pg), brief(L)); L = prn(pg, V + 'visitPrint()', 703, 1032); c('ملف العمل طباعة: كذلك، ولا ورقة أطول من الصفحة', whole(L, DY, pg) and max(x['h'] for x in L) <= 1032, brief(L)); c('لا أخطاء ولا كتابة في ملف العمل', not pg.errs and not pg.evaluate('__W'), pg.errs[:2]); pg.context.close()

# ---------- 34: لا تضيع علامة ----------
def t_marklive(E, R):
    now = '2026-12-15T09:00:00Z'; CL = {'u': 100, 'max': 10, 'd': {'t1': {'7': {'num': 8, 'mah': 7}, '8': {'num': 6}}}}; Qs = "()=>JSON.parse(localStorage.getItem('tr_q')||'{}')"
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(ctx=None, js='trOpen()', cl=CL):
            pg = E.app(theme=th, seed={'tfile': {'tres': cl}}, now=now, ctx=ctx); pg.evaluate(MARKS_PRE)
            if js: pg.evaluate("()=>{%s}" % js); pg.wait_for_timeout(600)
            return pg
        cell = lambda n, k: '#mfOv input[data-n="%s"][data-k="%s"]' % (n, k); q = lambda pg: {p: e['v'] for p, e in pg.evaluate(Qs).items()}
        val = lambda pg, p: pg.evaluate("p=>__R0.call(fdb,'tfile/tres/'+p).once('value').then(s=>s.val())", p); see = lambda pg, n, k: pg.evaluate("q=>(document.querySelector(q)||{}).value", cell(n, k))
        def key(pg, sel, *keys):    # كتابة حقيقية بلوحة المفاتيح، والمؤشر يبقى في الخانة
            pg.click(sel); pg.wait_for_timeout(60)
            for k in keys: pg.wait_for_timeout(int(k[1:])) if k[0] == '~' else pg.keyboard.press(k) if len(k) > 1 else pg.keyboard.type(k)
            pg.wait_for_timeout(60)
        def reopen(ctx, *P): p2 = start(ctx, ''); p2.wait_for_timeout(2300); o = [val(p2, p) for p in P]; p2.close(); return o
        # 1) كتابة ثم إغلاق والمؤشر في الخانة
        for off, nm in ((1, 'دون إنترنت'), (0, 'مع إنترنت')):
            pg = start(); ctx = pg.context
            if off: ctx.set_offline(True); pg.wait_for_timeout(150)
            key(pg, cell('7', 'geo'), '5'); a = q(pg); quit_off(pg); o = reopen(ctx, 'd/t1/7/geo'); c('علامة كُتبت وأُغلق التطبيق والمؤشر في الخانة، %s: محفوظة في الهاتف فورًا، وتصل عند فتحه' % nm, a == {'d/t1/7/geo': 5} and o == [5], [a, o]); ctx.close()
        # 2) الإرسال بعد توقف الكتابة، مرة واحدة
        pg = start(); key(pg, cell('7', 'geo'), '1', '0'); w0 = pg.evaluate('__W.length'); pg.wait_for_timeout(1300); W = pg.evaluate('__W'); v = val(pg, 'd/t1/7/geo'); f = pg.evaluate("q=>document.activeElement===document.querySelector(q)", cell('7', 'geo')); c('«10» حرفًا حرفًا: تُرسل مرة واحدة بعد توقف الكتابة، والمؤشر باقٍ في الخانة', w0 == 0 and len(W) == 1 and v == 10 and f and q(pg) == {}, [w0, W, v, f]); pg.keyboard.press('Tab'); pg.wait_for_timeout(200); c('... والخروج منها لا يعيد الإرسال', pg.evaluate('__W.length') == 1 and see(pg, '7', 'geo') == '10', pg.evaluate('__W'))
        key(pg, cell('8', 'geo'), '4'); pg.evaluate("()=>{Object.defineProperty(document,'hidden',{get:()=>true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden}"); pg.wait_for_timeout(100); c('إخفاء التطبيق أثناء الكتابة: تُرسل حالًا', val(pg, 'd/t1/8/geo') == 4, pg.evaluate('__W'))
        # 3) ما ليس علامة لا يمسّ القديمة
        key(pg, cell('7', 'num'), 'Backspace'); pg.wait_for_timeout(1100); a = [val(pg, 'd/t1/7/num'), q(pg)]; key(pg, cell('7', 'num'), '9', '~1100', 'Backspace'); pg.wait_for_timeout(1100); b = [val(pg, 'd/t1/7/num'), q(pg)]; c('خانة مُسحت ولم يُخرج منها: العلامة القديمة باقية', a == [8, {}] and b == [8, {}], [a, b]); pg.keyboard.press('Tab'); pg.wait_for_timeout(300); c('... والخروج منها فارغة يمسحها كما كان', val(pg, 'd/t1/7/num') is None and see(pg, '7', 'num') == '', val(pg, 'd/t1/7/num'))
        pg.evaluate("__A.length=0"); key(pg, cell('8', 'num'), '1', '~1100', '5', '~1100'); a = val(pg, 'd/t1/8/num'); pg.keyboard.press('Tab'); pg.wait_for_timeout(300); A = pg.evaluate('__A'); c('«15» والحد 10، وبينهما توقف: تُرفض مع تنبيه، وترجع 6 القديمة لا 1', a == 6 and val(pg, 'd/t1/8/num') == 6 and see(pg, '8', 'num') == '6' and len(A) == 1 and 'العلامة القديمة: 6' in A[0], [a, val(pg, 'd/t1/8/num'), A]); c('لا أخطاء في ورقة العلامات', not pg.errs, pg.errs[:2]); pg.context.close()
        # 4) بقية الخانات التي تكتب في العلامات
        pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(150); key(pg, '#mfOv input.ntx[data-n="7"]', 'أ', 'ب'); pg.evaluate("()=>[...document.querySelectorAll('#mfOv #tr_ce')][0].click()"); pg.wait_for_timeout(400); key(pg, cell('7', 'ort'), '9'); a = q(pg); c('الملاحظة وورقة التقويم المستمر: تُحفظان أثناء الكتابة', a.get('d/t1/7/note') == 'أب' and a.get('d/t1/7/ort') == 9, a); pg.context.close()
        pg = start(); pg.evaluate("()=>document.querySelector('#mfOv #tr_an').click()"); pg.wait_for_timeout(500); pg.context.set_offline(True); pg.wait_for_timeout(150)
        S = pg.evaluate("()=>{const L=[...document.querySelectorAll('#mfOv input[data-pav],#mfOv input.an-in,#mfOv textarea.an-tb,#mfOv textarea.an-ta')],K={};L.forEach((e,i)=>{const k=e.dataset.pav?'pav':e.className.match(/an-(in|tb|ta)/)[0]+(e.dataset.f||'');if(!K[k]&&!e.disabled){K[k]=1;e.dataset.zz=k}});return Object.keys(K)}")
        for z in S: pg.evaluate("z=>{document.querySelectorAll('#mfOv .an-sec.cl').forEach(e=>e.classList.remove('cl'));const e=document.querySelector('[data-zz=\"'+z+'\"]');e.focus();e.value=z==='pav'?'7.25':'نص '+z;e.dispatchEvent(new Event('input',{bubbles:true}))}", z)
        a = q(pg); c('خانات التحليل وتقرير الإنجاز ونموذج الإدارة (%d): تُحفظ أثناء الكتابة' % len(S), len(S) >= 4 and len(a) == len(S) and 7.25 in a.values() and not pg.errs, [S, a, pg.errs[:2]]); pg.context.close()
        # 5) نافذتان للتطبيق في الهاتف نفسه
        a = start(); ctx = a.context; b = start(ctx); ctx.set_offline(True); a.wait_for_timeout(150); key(a, cell('7', 'geo'), '5'); key(b, cell('8', 'geo'), '4', 'Tab'); b.wait_for_timeout(200); key(a, cell('7', 'mes'), '3', 'Tab'); a.wait_for_timeout(400); Q = q(b); [w.evaluate("()=>document.activeElement.blur()") for w in (a, b)]; a.wait_for_timeout(1300); s = [see(b, '7', 'geo'), see(a, '8', 'geo')]
        c('نافذتان دون إنترنت: علامات الاثنتين في الهاتف، لا تمحو إحداهما الأخرى', Q == {'d/t1/7/geo': 5, 'd/t1/8/geo': 4, 'd/t1/7/mes': 3}, Q); c('... وتظهر علامة كل نافذة في الأخرى', s == ['5', '4'], s); a.evaluate(QUIT); b.evaluate(QUIT); a.close(); quit_off(b); o = reopen(ctx, 'd/t1/7/geo', 'd/t1/8/geo', 'd/t1/7/mes'); c('... وبعد إغلاقهما تصل كلها', o == [5, 4, 3], o); ctx.close()
        a = start(); ctx = a.context; b = start(ctx, ''); ctx.set_offline(True); a.wait_for_timeout(150); key(a, cell('7', 'geo'), '5', 'Tab'); b.evaluate(QUIT.replace('window.__DEAD=1;', 'window.__rf=fdb.ref;')); a.evaluate(QUIT); a.close(); ctx.set_offline(False); b.evaluate("()=>{fdb.ref=window.__rf}"); b.wait_for_timeout(300); b.evaluate("trOpen()"); b.wait_for_timeout(900); v = val(b, 'd/t1/7/geo')
        c('كتبت الأولى وأُغلقت، ثم فُتحت الورقة في نافذة كانت مفتوحة من قبل: تصل', v == 5 and see(b, '7', 'geo') == '5' and q(b) == {}, [v, q(b)]); ctx.close()
        a = start(); ctx = a.context; b = start(ctx, ''); b.evaluate("()=>{const st=window.setTimeout;window.setTimeout=(f,t,...x)=>st(f,t===6000?700:t,...x)}"); a.evaluate(QUIT); key(a, cell('7', 'geo'), '5'); a.close(); b.wait_for_timeout(1500); v = val(b, 'd/t1/7/geo'); c('أُغلقت الأولى قبل أن ترسل، والثانية متصلة: الثانية ترسل عنها', v == 5 and q(b) == {}, [v, q(b)]); ctx.close()
        a = start(); ctx = a.context; b = start(ctx); ctx.set_offline(True); a.wait_for_timeout(150); key(a, cell('7', 'geo'), '5', 'Tab'); b.wait_for_timeout(300); key(b, cell('7', 'geo'), '9', 'Tab'); b.wait_for_timeout(200); a.evaluate(QUIT); a.close(); ctx.set_offline(False); b.wait_for_timeout(900); s = b.evaluate("()=>document.querySelector('#mfOv .tr-st').innerText"); c('الخانة نفسها من النافذتين: يصل آخر ما كُتب، ولا تعارض كاذب', val(b, 'd/t1/7/geo') == 9 and q(b) == {} and 'مختلفتان' not in s, [val(b, 'd/t1/7/geo'), q(b), s]); ctx.close()
        # 6) قائمة القيمتين المختلفتين
        a = start(); ctx = a.context; b = start(ctx); a.evaluate("()=>localStorage.setItem('tr_cf',JSON.stringify([{p:'d/t1/8/num',m:3,c:6}]))"); b.wait_for_timeout(300); s = b.evaluate("()=>document.querySelector('#mfOv .tr-st').innerText"); key(b, cell('7', 'geo'), '5', 'Tab'); b.wait_for_timeout(300); f = b.evaluate("()=>JSON.parse(localStorage.getItem('tr_cf'))"); b.evaluate("()=>document.querySelector('#mfOv .tr-st button[data-x=my]')?.click()"); b.wait_for_timeout(300)
        c('قائمة القيمتين المختلفتين: لا تمحوها النافذة الأخرى، وزرها يعمل منها', 'مختلفتان (1)' in s and len(f) == 1 and val(b, 'd/t1/8/num') == 3 and b.evaluate("localStorage.getItem('tr_cf')") == '[]', [s[-90:], f, val(b, 'd/t1/8/num')]); c('لا أخطاء في النافذتين', not a.errs and not b.errs, (a.errs + b.errs)[:2]); ctx.close()
        # 7) ذاكرة الهاتف ممتلئة: لا يُرمى ما في الذاكرة
        pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(150); pg.evaluate("()=>{const S=Storage.prototype.setItem;window.__S=S;Storage.prototype.setItem=function(k){if(/^tr_/.test(k))throw new Error('quota');return S.apply(this,arguments)}}"); key(pg, cell('7', 'geo'), '5', 'Tab'); key(pg, cell('8', 'geo'), '4', 'Tab'); s = pg.evaluate("()=>document.querySelector('#mfOv .tr-st').innerText"); pg.context.set_offline(False); pg.wait_for_timeout(700); o = [val(pg, 'd/t1/7/geo'), val(pg, 'd/t1/8/geo')]; c('ذاكرة الهاتف ممتلئة: تنبيه، والعلامتان تصلان حين يعود الإنترنت', 'ممتلئة' in s and o == [5, 4], [s[:80], o]); pg.context.close()

# ---------- 35: الكراس اليومي بنافذتين، ونص اللوحة الأسبوعية في الداكن ----------
def t_nbtwo(E, R):
    D, D2, now = '2026-12-15', '2026-12-16', '2026-12-15T09:00:00Z'; CL = {D: {'f': {'m0_t': 'درس 1', 'm1_t': 'درس 2'}, 'n': '', 'idx': 2}}
    PRE = MARKS_PRE.replace("startsWith('tfile/tres')", "startsWith('daily_nb')"); FAST = "()=>{const st=window.setTimeout;window.setTimeout=(f,t,...x)=>st(f,t===6000?700:t,...x)}"
    # سحابة وهمية واحدة للنافذتين (لكل صفحة في الاختبار سحابة خاصة بها، وفي الواقع السحابة واحدة)
    ONECL = """cl=>{const K='__cl',g=()=>JSON.parse(localStorage.getItem(K)||'null')||cl,o=fdb.ref;fdb.ref=function(p){const m=String(p||'').match(/^daily_nb\\/([\\d-]+)$/);if(!m)return o.apply(this,arguments);const d=m[1],w=f=>{const c=g();f(c);localStorage.setItem(K,JSON.stringify(c));return Promise.resolve()};
      return {once:()=>{const v=g()[d]||null;return Promise.resolve({val:()=>v,exists:()=>!!v})},update:u=>w(c=>{const x=c[d]=c[d]||{};Object.keys(u).forEach(k=>{const P=k.split('/'),L=P.pop(),t=P.reduce((a,b)=>a[b]=a[b]||{},x);if(u[k]==null)delete t[L];else t[L]=u[k]})}),set:v=>w(c=>{c[d]=v}),remove:()=>w(c=>{delete c[d]}),on(){},off(){}}}}"""
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def start(ctx=None, js='dnOpen(2)', cl=CL, one=0):
            pg = E.app(theme=th, seed={'daily_nb': cl}, now=now, ctx=ctx); one and pg.evaluate(ONECL, cl); pg.evaluate(PRE)
            if js: pg.evaluate("()=>{%s}" % js); pg.wait_for_timeout(600)
            return pg
        S = lambda k: '#dn_note' if k == 'n' else '#dnSheet .dnf[data-k=%s]' % k
        q = lambda pg: {d + '/' + p: e['v'] for d, o in pg.evaluate("()=>JSON.parse(localStorage.getItem('dn_q')||'{}')").items() for p, e in o.items()}
        db = lambda pg, d=D: pg.evaluate("p=>__R0.call(fdb,p).once('value').then(s=>s.val())", 'daily_nb/' + d) or {}; see = lambda pg, k: pg.evaluate("q=>(document.querySelector(q)||{}).value", S(k)); bar = lambda pg: pg.evaluate("()=>(document.querySelector('.dn-bar')||{innerText:''}).innerText")
        def key(pg, k, t, w=1100): pg.click(S(k)); pg.keyboard.press('Control+A'); pg.keyboard.type(t) if t else pg.keyboard.press('Delete'); pg.wait_for_timeout(w)    # كتابة حقيقية، والمؤشر يبقى في الخانة
        blur = lambda *P: [p.evaluate("()=>document.activeElement.blur()") for p in P]; press = lambda pg, x: pg.evaluate("x=>{const b=document.querySelector('.dn-bar button[data-x='+x+']');if(b)b.click();return !!b}", x)
        def shut(ctx, *P): [p.evaluate(QUIT) for p in P]; ctx.set_offline(False); P[0].wait_for_timeout(150); [p.close() for p in P]
        def two(js='dnOpen(2)', off=1, one=0):
            a = start(one=one); b = start(a.context, js, one=one)
            if off: a.context.set_offline(True); a.wait_for_timeout(150)
            return a, b, a.context
        # 1) نافذتان دون إنترنت: اليوم نفسه، ويوم آخر، والملاحظات، ومسح خانة
        a, b, ctx = two(); key(a, 'm0_o', 'هدف الأولى'); key(b, 'm1_o', 'هدف الثانية'); key(a, 'n', 'ملاحظة الأولى'); key(b, 'm1_t', ''); blur(a, b); a.wait_for_timeout(300); Q = q(b); W = {D + '/f/m0_o': 'هدف الأولى', D + '/f/m1_o': 'هدف الثانية', D + '/n': 'ملاحظة الأولى', D + '/f/m1_t': None}
        c('نافذتان دون إنترنت: ما كُتب في الاثنتين محفوظ في الهاتف', Q == W, Q); s = [see(b, 'm0_o'), see(b, 'n'), see(a, 'm1_o'), see(a, 'm1_t'), '4' in bar(a), '4' in bar(b)]; c('... ونص كل نافذة يظهر في الأخرى، والعدد واحد فيهما', s == ['هدف الأولى', 'ملاحظة الأولى', 'هدف الثانية', '', True, True], s)
        b.evaluate("dnDay(3)"); b.wait_for_timeout(300); key(b, 'm0_t', 'درس الأربعاء'); key(a, 'm0_m', 'كتاب'); blur(a, b); a.wait_for_timeout(200); shut(ctx, a, b); p = start(ctx, ''); p.wait_for_timeout(2500); o = db(p); o2 = db(p, D2)
        c('... وبعد إغلاقهما وعودة الإنترنت يصل كله، في يومه', o.get('f') == {'m0_t': 'درس 1', 'm0_o': 'هدف الأولى', 'm1_o': 'هدف الثانية', 'm0_m': 'كتاب'} and o.get('n') == 'ملاحظة الأولى' and (o2.get('f') or {}).get('m0_t') == 'درس الأربعاء' and q(p) == {}, [o, o2, q(p)]); ctx.close()
        # 2) يعود الإنترنت وهما مفتوحتان
        a, b, ctx = two(one=1); key(a, 'm0_o', 'هدف الأولى'); key(b, 'm1_o', 'هدف الثانية'); key(a, 'm1_t', 'قديم'); key(b, 'm1_t', 'آخر ما كُتب'); blur(a, b); ctx.set_offline(False); a.wait_for_timeout(1500); F = {'m0_t': 'درس 1', 'm1_t': 'آخر ما كُتب', 'm0_o': 'هدف الأولى', 'm1_o': 'هدف الثانية'}
        c('عاد الإنترنت وهما مفتوحتان: يصل كله، ولا خانة تعود إلى قديمها، ولا تعارض', db(a).get('f') == F and all(see(p, k) == v for p in (a, b) for k, v in F.items()) and q(a) == {} and 'مختلفان' not in bar(a) + bar(b), [db(a), {k: (see(a, k), see(b, k)) for k in F}, q(a), bar(b)])
        a.evaluate("d=>__R0.call(fdb,'daily_nb/'+d).update({'f/m0_m':'من الحاسوب'})", D); key(b, 'm1_m', 'لوحة'); blur(b); b.wait_for_timeout(300); c('... والكتابة بعدها من نافذة لا تمس ما كتبه جهاز آخر', db(b).get('f') == dict(F, m0_m='من الحاسوب', m1_m='لوحة'), db(b)); c('لا أخطاء في النافذتين', not a.errs and not b.errs, (a.errs + b.errs)[:2]); ctx.close()
        # 3) أُغلقت الأولى قبل أن ترسل، والثانية كانت مفتوحة
        a = start(); ctx = a.context; b = start(ctx, ''); b.evaluate(FAST); a.evaluate(QUIT); key(a, 'm0_o', 'هدف الأولى'); a.close(); b.wait_for_timeout(1500); c('أُغلقت الأولى قبل أن ترسل، والثانية متصلة: الثانية ترسل عنها', db(b).get('f', {}).get('m0_o') == 'هدف الأولى' and q(b) == {}, [db(b), q(b)]); ctx.close()
        # 4) الخانة نفسها
        a, b, ctx = two(); b.click(S('m0_o')); key(a, 'm0_o', 'نص الأولى'); a.wait_for_timeout(200); s = see(b, 'm0_o'); f = b.evaluate("q=>document.activeElement===document.querySelector(q)", S('m0_o')); b.keyboard.press('End'); b.keyboard.press('Control+End'); b.keyboard.type(' وزيادة'); b.wait_for_timeout(1100); blur(a, b); a.wait_for_timeout(300); s2 = [see(a, 'm0_o'), see(b, 'm0_o'), q(b)]
        c('الخانة نفسها، ومؤشر الثانية فيها: يظهر فيها نص الأولى، فتزيد عليه ولا تمحوه', s == 'نص الأولى' and f and s2 == ['نص الأولى وزيادة'] * 2 + [{D + '/f/m0_o': 'نص الأولى وزيادة'}], [s, f, s2]); shut(ctx, a, b); p = start(ctx); p.wait_for_timeout(1800); c('... ويصل بلا تعارض كاذب', db(p)['f'].get('m0_o') == 'نص الأولى وزيادة' and 'مختلفان' not in bar(p), [db(p), bar(p)]); ctx.close()
        a, b, ctx = two(); b.click(S('m0_o')); b.keyboard.type('كتابة الثانية'); key(a, 'n', 'ملاحظة'); a.wait_for_timeout(300); c('كتابة جارية في الثانية لا يمسّها ما يأتي من الأولى', see(b, 'm0_o') == 'كتابة الثانية' and q(b) == {D + '/f/m0_o': 'كتابة الثانية', D + '/n': 'ملاحظة'}, [see(b, 'm0_o'), q(b)]); ctx.close()
        # 5) قائمة النصين المختلفين مشتركة
        X = lambda p, m, cc: {'d': D, 'p': p, 'm': m, 'c': cc}; ONE = "x=>localStorage.setItem('dn_cf',JSON.stringify(x))"; cf = lambda pg: pg.evaluate("()=>JSON.parse(localStorage.getItem('dn_cf')||'[]')")
        a, b, ctx = two(off=0); a.evaluate(ONE, [X('f/m0_t', 'نص الهاتف', 'درس 1')]); b.wait_for_timeout(300); t = bar(b); key(b, 'm1_o', 'هدف'); blur(b); b.wait_for_timeout(300); n = cf(b); press(b, 'my'); b.wait_for_timeout(500); c('قائمة النصين المختلفين: تظهر في الثانية، ولا تمحوها كتابتها، وزرها يعمل منها', 'مختلفان (1)' in t and len(n) == 1 and db(b)['f']['m0_t'] == 'نص الهاتف' and cf(b) == [], [t, n, db(b), cf(b)])
        a.evaluate(ONE, [X('f/m1_t', 'أول', 'درس 2')]); b.wait_for_timeout(300); b.evaluate("x=>{const g=Storage.prototype.getItem;localStorage.setItem('dn_cf',JSON.stringify(x));}", [X('f/m1_t', 'أول', 'درس 2'), X('f/m1_m', 'ثان', 'سحابة')]); press(b, 'ok'); b.wait_for_timeout(200); n = cf(b); c('«✓ راجعتها» تخفي ما عُرض وحده، لا ما أضافته النافذة الأخرى بعده', n == [X('f/m1_m', 'ثان', 'سحابة')], n); ctx.close()
        # 6) الطباعة والاستيراد من الثانية وفي الهاتف نص الأولى
        a, b, ctx = two(js=''); key(a, 'm0_o', 'هدف الأولى'); blur(a); b.evaluate(QUIT.replace('window.__DEAD=1;', 'window.__rf=fdb.ref;')); a.evaluate(QUIT); a.close(); ctx.set_offline(False); b.wait_for_timeout(200); b.evaluate("()=>{fdb.ref=window.__rf}"); r = b.evaluate("d=>NBS.pages([{iso:d,i:2}]).then(r=>r.L[0])", D); c('الطباعة من الثانية: فيها ما كُتب في الأولى ولم يصل', r['d']['f'].get('m0_o') == 'هدف الأولى' and r['w'] == 1, r)
        b.evaluate("d=>NBS.read(d).then(c=>NBS.write(d,{f:Object.assign({},c.f,{m1_m:'من ملف'}),n:c.n}))", D); b.wait_for_timeout(500); c('... والاستيراد لا يرمي ما ينتظر', db(b)['f'] == {'m0_t': 'درس 1', 'm1_t': 'درس 2', 'm0_o': 'هدف الأولى', 'm1_m': 'من ملف'} and q(b) == {}, [db(b), q(b)]); ctx.close()
        # 7) ذاكرة الهاتف ممتلئة
        pg = start(); pg.context.set_offline(True); pg.wait_for_timeout(150); pg.evaluate("()=>{const S=Storage.prototype.setItem;Storage.prototype.setItem=function(k){if(/^dn_/.test(k))throw new Error('quota');return S.apply(this,arguments)}}"); key(pg, 'm0_o', 'أول'); key(pg, 'm1_o', 'ثان'); blur(pg); t = bar(pg); pg.context.set_offline(False); pg.wait_for_timeout(900); f = db(pg)['f']; c('ذاكرة الهاتف ممتلئة: تنبيه، والنصان يصلان حين يعود الإنترنت', 'ممتلئة' in t and f.get('m0_o') == 'أول' and f.get('m1_o') == 'ثان', [t, f]); pg.context.close()
        # 8) اللوحة الأسبوعية: البطاقة وحالة الحفظ
        pg = E.app(theme=th, now=now); pg.evaluate("wdOpen()"); pg.wait_for_timeout(500); pg.evaluate("()=>{const t=document.querySelector('#wd_box textarea');t.value='وهمي';t.dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(1200)
        L = pg.evaluate("""()=>{const P=s=>s.match(/[\\d.]+/g).map(Number);return ['#mfOv .vbody .card','#mfOv .vbody .card b','#wd_st'].map(k=>{const e=document.querySelector(k),S=[];for(let b=e;b;b=b.parentElement){const v=P(getComputedStyle(b).backgroundColor);if(v.length<4)v.push(1);if(v[3]>0)S.push(v);if(v[3]===1)break}let g=S.pop();if(!g||g[3]<1)g=[255,255,255];while(S.length){const v=S.pop();g=g.slice(0,3).map((x,i)=>x*(1-v[3])+v[i]*v[3])}return [getComputedStyle(e).color,'rgb('+g.slice(0,3).map(Math.round).join(',')+')',e.textContent.slice(0,30)]})}""")
        G = [round(lum_gap(x[0], x[1]), 1) for x in L]; c('اللوحة الأسبوعية: نص البطاقة و«✅ حُفظ» مقروءان (تباين 7 فأكثر)', min(G) >= 7 and 'حُفظ' in L[2][2], [G, L])
        if th == 'light': c('... والفاتح كما كان', [x[0] for x in L] == ['rgb(15, 23, 42)', 'rgb(15, 23, 42)', 'rgb(51, 65, 85)'], L)
        c('لا أخطاء في اللوحة', not pg.errs, pg.errs[:2]); pg.context.close()

# ---------- 36: صفحة التلميذ الجديدة ورمز التطبيق ----------
def t_pupil3d(E, R):
    from PIL import Image
    L = ['textbook', 'lessons', 'interactive', 'reading', 'music']; T = ['revise', 'weekly', 'wexp', 'brain']; M = ['learned', 'feedback', 'opMine', 'studentNotebook', 'companion']; ALL = ['today'] + L + T + M
    KEYS = "()=>[...document.querySelectorAll('#todayBox_student .hv2>*')].filter(e=>e.getClientRects().length).map(e=>e.classList.contains('p3h')?'#'+e.textContent:e.id.replace('hv_',''))"
    now = '2026-12-15T17:30:00Z'
    ICONS = """async A=>{const o={};for(const k of A){const m=getComputedStyle(document.querySelector('#hv_'+k+' .hvi')).backgroundImage.match(/url\\("(data:image[^"]+)"\\)/);if(!m){o[k]=[0,k,[0,0,0]];continue}const i=new Image();i.src=m[1];await i.decode().catch(()=>{});const c=document.createElement('canvas');c.width=c.height=180;const x=c.getContext('2d');x.drawImage(i,0,0);o[k]=[i.naturalWidth,m[1].length+m[1].slice(-60),[...x.getImageData(90,75,1,1).data]]}return o}"""
    BOX = "()=>{const o={};document.querySelectorAll('#todayBox_student .hvt').forEach(e=>{const r=e.getBoundingClientRect();if(r.width)o[e.id.replace('hv_','')]=[Math.round(r.x),Math.round(r.y+scrollY),Math.round(r.width),Math.round(r.height)]});return o}"
    # الرمز
    ic = {n: Image.open(os.path.join(E.root, n)).convert('RGBA') for n in ('icon-192.png', 'icon-512.png', 'icon-maskable-512.png')}; mk = ic['icon-maskable-512.png']
    R.check('الرمز: المقاسات 192 و512 وmaskable 512', [i.size[0] for i in ic.values()] == [192, 512, 512] and all(i.size[0] == i.size[1] for i in ic.values()))
    R.check('زوايا 192 و512 شفافة دائرية، والوسط مرسوم', all(i.getpixel((0, 0))[3] == 0 and i.getpixel((i.size[0] - 1, i.size[0] - 1))[3] == 0 and i.getpixel((i.size[0] // 2, i.size[0] // 2))[3] == 255 for i in list(ic.values())[:2]) and ic['icon-512.png'].getpixel((420, 400))[:3] != (255, 255, 255))
    far = [p for p in ((x, y) for x in range(0, 512, 3) for y in range(0, 512, 3)) if (p[0] - 256) ** 2 + (p[1] - 256) ** 2 > 205 ** 2]
    R.check('maskable: معتمة كلها، ولا شيء من الرسم خارج دائرة الأمان (80%)', mk.getextrema()[3] == (255, 255) and all(q[2] > 200 and q[0] < 110 and 70 < q[1] < 175 for q in map(mk.getpixel, far)) and mk.getpixel((256, 150))[1] > mk.getpixel((256, 150))[2])
    tx = open(os.path.join(E.root, 'THIRD_PARTY_NOTICES.md'), encoding='utf-8').read() if os.path.exists(os.path.join(E.root, 'THIRD_PARTY_NOTICES.md')) else ''
    R.check('ترخيص الرموز المجسمة مذكور في المستودع', all(k in tx for k in ('microsoft/fluentui-emoji', 'Copyright (c) Microsoft Corporation', 'Permission is hereby granted', 'WITHOUT WARRANTY OF ANY KIND')))
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        pg = E.app(who='s7', theme=th, now=now); pg.wait_for_timeout(1500); k = pg.evaluate(KEYS); W = ['today', 'stkBn', '#أَتَعَلَّمُ'] + L + ['#أَتَدَرَّبُ'] + T + ['#خَاصٌّ بِي'] + M + ['stTourTile']
        c('الترتيب: العمل اليومي، ثم أَتَعَلَّمُ، أَتَدَرَّبُ، خَاصٌّ بِي، ثم الجولة', k == W, k); B = pg.evaluate(BOX)
        c('زران في الصف، والمفرد بعرض الصف', all(B[a][1] == B[b][1] and B[a][0] > B[b][0] and B[a][2] == B[b][2] for G in (L, T, M) for a, b in zip(G[::2], G[1::2])) and all(B[x][2] > 1.9 * B['lessons'][2] for x in ('today', 'music', 'companion')), B)
        Y = pg.evaluate("()=>Object.fromEntries(['gsrchBox','pushCard','stTourBn','stkBn','bottomNav','aiFab','ntBox','tourBtn','homeBtn','logoutBtn','themeBtn'].map(i=>[i,(e=>e&&e.getBoundingClientRect().width?Math.round(e.getBoundingClientRect().y+scrollY):-1)(document.getElementById(i))]))")
        c('العمل اليومي أول ما بعد البحث، والبطاقات تحته', B['today'][1] < min(Y['pushCard'], Y['stTourBn'], Y['stkBn']) and B['today'][1] > Y['gsrchBox'], [B['today'], Y])
        n = pg.evaluate("()=>[document.querySelectorAll('#bottomNav>*').length,[...document.querySelectorAll('.topbar .actions button')].filter(e=>e.offsetParent).length,!!document.querySelector('.welcome').offsetParent]"); c('لم يُحذف شيء: البطاقة والبحث والتنبيهات والسلسلة والجولة والشريط السفلي والمساعد وأزرار الأعلى', min(Y.values()) >= 0 and n == [3, 5, True], [Y, n])
        # كل زر يفتح ما كان يفتحه: ضغط حقيقي
        pg.evaluate("()=>{window.__g=[];const g=goTo;goTo=window.goTo=function(s){window.__g.push(s);return g.apply(this,arguments)};const a=document.getElementById('stTourBn');if(a)a.remove();document.querySelectorAll('#ntAskBox,#pushAsk').forEach(e=>e.remove())}"); bad = []
        for x in ALL:
            pg.evaluate("()=>{window.__g=[];['mfOv','itOv'].forEach(i=>{const o=document.getElementById(i);if(o)o.remove()});goTo('student-home');window.__g=[]}"); pg.wait_for_timeout(120); pg.evaluate("i=>document.getElementById(i).click()", 'hv_' + x); pg.wait_for_timeout(150)
            g = pg.evaluate("()=>[window.__g[0],(document.querySelector('.screen.active')||{}).id,!!document.getElementById('mfOv')||!!document.getElementById('itOv')]")
            if g[0] != x or not (g[1] == 'screen-' + x or g[2]): bad.append([x, g])
        c('الأزرار الخمسة عشر: كل زر يفتح شاشته', not bad, bad); pg.evaluate("()=>{const o=document.getElementById('mfOv');if(o)o.remove();goTo('student-home')}"); pg.wait_for_timeout(300)
        # الرموز: داخل الملف وسليمة
        I = pg.evaluate("""async A=>{const o={};for(const k of A){const m=getComputedStyle(document.querySelector('#hv_'+k+' .hvi')).backgroundImage.match(/url\\("(data:image[^"]+)"\\)/);if(!m){o[k]=0;continue}const i=new Image();i.src=m[1];await i.decode().catch(()=>{});o[k]=i.naturalWidth}return o}""", ALL)
        c('الرموز المجسمة الخمسة عشر داخل الملف وسليمة، ولا تكرار', all(I[x] == 180 for x in ALL) and pg.evaluate("A=>new Set(A.map(k=>getComputedStyle(document.querySelector('#hv_'+k+' .hvi')).backgroundImage)).size", ALL) == 15, I)
        C = pg.evaluate("A=>A.map(k=>{const s=getComputedStyle(document.querySelector('#hv_'+k+' b'));return [s.color,s.backgroundColor,k]})", ALL); G = {x[2]: round(lum_gap(x[0], x[1]), 1) for x in C}; c('أسماء الأزرار مقروءة (تباين 7 فأكثر)', min(G.values()) >= 7, G)
        q = pg.evaluate("A=>A.map(k=>getComputedStyle(document.getElementById('hv_'+k)).backgroundImage.match(/rgb\\([^)]+\\)/g)||[])", ALL); c('المربعات قصيرة (الثلث تقريبًا) وفاتحة، وزر «ابدأ» بارز', all(B[x][3] <= 108 for x in ('textbook', 'lessons', 'music', 'revise', 'learned')) and 78 <= B['today'][3] <= 95 and all(len(x) >= 2 and all(lum_gap(y, 'rgb(0,0,0)') > 10 for y in x) for x in q), [{x: B[x][3] for x in B}, q[:2]])
        tt = pg.evaluate("()=>[document.getElementById('topTitle').textContent,(e=>e?[e.naturalWidth,e.getBoundingClientRect().width]:0)(document.getElementById('topLogo'))]"); c('الرمز في أعلى التطبيق مكان 🎓', tt[0] == 'الأستاذ سعيد' and tt[1] and tt[1][0] > 60 and tt[1][1] > 30, tt)
        # إعادة الرسم لا تعيد الشكل القديم، ولا تكرر العناوين
        pg.evaluate("()=>{studentHomeV2();studentHomeV2()}"); pg.wait_for_timeout(2300); k2 = pg.evaluate(KEYS); c('إعادة رسم الصفحة: الترتيب نفسه بلا تكرار', k2 == W, k2)
        # البحث
        def find(q): pg.fill('#gsrchIn', q); pg.wait_for_timeout(700); return pg.inner_text('#gsrchRes')
        strip = lambda s: re.sub('[\u064b-\u0652\u0670]', '', s); f = [strip(find(q)) for q in ('كتاب', 'العمل اليومي', 'أناشيد', 'تغذية', 'ألعاب')]; c('البحث يجد الأزرار بأسمائها دون تشكيل', all(a in b for a, b in zip(('الكتاب المدرسي', 'العمل اليومي', 'الأناشيد', 'التغذية الراجعة', 'رياضتية'), f)), f); find('')
        ov = []
        for w in (320, 360, 412): pg.set_viewport_size({'width': w, 'height': 800}); pg.wait_for_timeout(300); ov += [[w, x] for x in pg.evaluate("()=>[...document.querySelectorAll('#todayBox_student .hvt b,.topbar .actions button')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&(r.left<0||r.right>innerWidth+1||e.scrollWidth>e.clientWidth+2)}).map(e=>e.textContent)")]
        pg.evaluate("goTo('student-home')"); tl = []
        for w in (360, 390, 412): pg.set_viewport_size({'width': w, 'height': 800}); pg.wait_for_timeout(300); tl.append(pg.evaluate("()=>{const e=document.getElementById('topTitle');return [e.scrollWidth-e.clientWidth,Math.round(document.querySelector('.topbar').getBoundingClientRect().height)]}"))
        c('اسم «الأستاذ سعيد» كامل في الأعلى بعرض 360 و390 و412', all(x[0] <= 1 and x[1] <= 95 for x in tl), tl)
        c('لا نص مقصوص ولا خارج الشاشة بعرض 320 و360 و412', not ov, ov); c('لا أخطاء', not pg.errs, pg.errs[:3]); pg.context.close()
        # الأزرار والشارات التي تظهر حين ينشر الأستاذ
        SD = {'settings': {'clip': {'ok': True}, 'hw': {'on': {'posture': True}}, 'proj': {'on': {'p2': {'m': 'solo'}}}}, 'certs': {'7': {'arabic': {'t': 1, 'd': '2026-12-10'}}}, 'feedback': {'7': {'f1': {'text': 'أحسنت', 'time': 1, 'type': 'pos'}}}, 'nb_up': {'7': {'u1': {'proj': 'p2', 'time': 1}}}}   # أُرسل المشروع: لا شريط، فيظهر مربعه (151.319)
        pg = E.app(who='s7', theme=th, now=now, seed=SD); pg.wait_for_timeout(3500); k = pg.evaluate(KEYS); i = lambda x: k.index(x) if x in k else -1; h = [i('#أَتَعَلَّمُ'), i('#أَتَدَرَّبُ'), i('#خَاصٌّ بِي')]
        c('ما يظهر عند النشر لا يضيع: شاهد وتعلّم، مشروعي، رحلة الخط، شهاداتي، كلٌّ في مجموعته', 0 < h[0] < i('vclip') < h[1] < min(i('projects'), i('hwjourney')) and max(i('projects'), i('hwjourney')) < h[2] < i('ctfmine') and len(k) == len(set(k)), k)
        X = ['vclip', 'projects', 'hwjourney', 'ctfmine']; I = pg.evaluate(ICONS, ALL + X); c('ورموزها الأربعة مجسمة داخل الملف، والتسعة عشر مختلفة، والتلفاز لشاهد وتعلّم', all(I[x][0] == 180 for x in ALL + X) and len({v[1] for v in I.values()}) == 19 and I['vclip'][2][2] > 200 and I['vclip'][2][0] < 120 and I['ctfmine'][2][0] > 200 and I['ctfmine'][2][2] < 120, {x: [I[x][0], I[x][2]] for x in X})
        z = pg.evaluate("()=>[...document.querySelectorAll('#todayBox_student .hvb')].filter(e=>e.getBoundingClientRect().width).map(e=>[e.parentNode.id,e.textContent])"); c('الشارات على أزرارها، ومنها «جديد» على رحلة الخط', ['hv_feedback', '1'] in z and ['hv_hwjourney', 'جديد'] in z, z)   # لافتتا الخط والمشروع: المجموعة 37
        # الجولة: كل خطوة تشير إلى زرها
        pg.evaluate("stTour()"); st = []
        for i in range(12):
            pg.wait_for_timeout(1300); s = pg.evaluate("()=>{const h=document.querySelector('#stTour .hole');if(!h)return null;const a=h.getBoundingClientRect(),t=document.querySelector('#stTour h3').textContent,m=[...document.querySelectorAll('.hvt')].find(e=>{const r=e.getBoundingClientRect();return Math.abs(r.x-6-a.x)<4&&Math.abs(r.y-6-a.y)<4&&Math.abs(r.width+12-a.width)<4});return [t,m?m.id:'؟',a.top>=-8&&a.bottom<=innerHeight+8]}")
            if not s: break
            st.append(s); pg.evaluate("document.getElementById('stNx').click()")
        c('الجولة: كل خطوة تشير إلى زرها وهو ظاهر، وتنتهي', [x[1] for x in st] == ['hv_today', 'hv_weekly', 'hv_vclip', 'hv_revise', 'hv_opMine', 'hv_feedback', 'hv_learned', 'hv_stTourTile'] and all(x[2] for x in st) and pg.evaluate("localStorage.getItem('st_tour_7')") == '1', st)
        c('لا أخطاء عند النشر', not pg.errs, pg.errs[:3]); pg.context.close()
        if th == 'light':      # هاتف بطيء: التمرير يطول، ويجب أن يصل المؤشر إلى زره
            pg = E.app(who='s7', theme=th, now=now, seed=SD); pg.wait_for_timeout(2500); pg.context.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': 6}); pg.evaluate("stTour()"); st = []
            for i in range(4):
                pg.wait_for_timeout(3600); st.append(pg.evaluate("()=>{const a=document.querySelector('#stTour .hole').getBoundingClientRect();return Math.round(Math.min(...[...document.querySelectorAll('.hvt')].filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return Math.abs(r.x-6-a.x)+Math.abs(r.y-6-a.y)+Math.abs(r.height+12-a.height)})))}")); pg.evaluate("document.getElementById('stNx').click()")
            c('الجولة على هاتف بطيء (6 مرات): المؤشر على الزر', max(st) <= 4, st); pg.context.close()
        # الأستاذ والولي
        for who, ti in (('t', '👨\u200d🏫 لوحة الأستاذ'), ('p7', '👨\u200d👩\u200d👦 ولي أمر رقم 7')):
            pg = E.app(who=who, theme=th, now=now); s = pg.evaluate("()=>[document.getElementById('topTitle').textContent,(e=>e?e.getClientRects().length:0)(document.getElementById('topLogo')),document.querySelectorAll('.p3h,.p3w,.p3-l').length,[...document.querySelectorAll('.hvt b')].map(e=>e.textContent).join()]"); c('%s: العنوان كما كان، ولا شيء من الشكل الجديد' % ('الأستاذ' if who == 't' else 'الولي'), s[0] == ti and s[1] == 0 and s[2] == 0 and not re.search('[\u064b-\u0652]', s[3]), s); pg.context.close()

# ---------- 37: شريط المشروع، ومربع «رحلة الخط» وحده، وسطر «ابدأ هنا» ----------
def t_homefix(E, R):
    now = '2026-12-15T17:30:00Z'
    def SD(on, sent=None, hw=False):
        s = {'settings': {'proj': {'on': on}}, 'nb_up': {'7': {('u%d' % i): dict({'time': 5 + i}, **x) for i, x in enumerate(sent or [])}}}
        if hw: s['settings']['hw'] = {'on': {'posture': True, 'grip': True}}
        return s
    O = lambda t, **k: dict({'m': 'solo', 'd': ''}, **({'t': t} if t else {}), **k)
    ST = """()=>{const v=i=>{const e=document.getElementById(i);return !!e&&e.getClientRects().length>0},p=document.getElementById('pjbn'),r=p&&p.getBoundingClientRect();return {t:p?p.textContent.replace(/[\\u064b-\\u0652\\u0670]/g,''):'',h:r?Math.round(r.height):0,w:r?Math.round(r.width):0,tile:v('hv_projects'),wexp:v('hv_wexp'),n:document.querySelectorAll('#pjbn').length}}"""
    P1, P2, W5 = 'أكتب قصة · صفحة 23', 'إنجاز بطاقة دعوة · صفحة 40', 'حضرت حفلا · صفحة 23 من الدفتر'
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), ok, d)
        def st(on, sent=None, wait=2300):
            pg = E.app(who='s7', theme=th, now=now, seed=SD(on, sent)); pg.wait_for_timeout(wait); return pg, pg.evaluate(ST)
        ev = lambda t: {'y': [1] * 7, 'm': 9, 'note': '', 't': t}
        # أي مشروع يظهر؟
        for n, on, sent, want, tile in (
            ('المشروع 2 فُتح أخيرًا: يظهر هو لا الأول في القائمة', {'p1': O(1000), 'p2': O(2000)}, None, P2, False),
            ('أُعيد فتح المشروع 1 بعده: يظهر 1', {'p1': O(3000), 'p2': O(2000)}, None, P1, False),
            ('أرسل التلميذ الأخير: يظهر ما قبله', {'p1': O(1000), 'p2': O(2000)}, [{'proj': 'p2'}], P1, False),
            ('الأخير موجّه إلى تلميذ آخر: لا يظهر عنده', {'p1': O(1000), 'p2': O(2000, to={'8': 1})}, None, P1, False),
            ('مشروع بلا تاريخ (قديم) لا يسبق ما له تاريخ', {'p1': O(1000), 'p2': O(0)}, None, P1, False),
            ('أُرسل كل شيء: لا شريط، ويعود مربع «مشروعي»', {'p1': O(1000), 'p2': O(2000)}, [{'proj': 'p1'}, {'proj': 'p2'}], '', True),
            ('الأخير تدريب كتابي: يظهر، ويبقى مربع «مشروعي»', {'p2': O(1000), 'w5': O(2000)}, None, W5, True)):
            pg, s = st(on, sent); c(n, (want in s['t'] if want else s['t'] == '') and s['tile'] == tile and s['n'] <= 1 and not pg.errs, [s, pg.errs[:2]])
            if want == W5: pg.evaluate("document.getElementById('pjbn').click()"); pg.wait_for_timeout(400); c('... وشريط التدريب يفتح الإنتاج الكتابي وفيه التدريب', pg.evaluate("()=>[document.querySelector('.screen.active').id,document.querySelectorAll('#wtList .pjcard').length]") == ['screen-wexp', 1])
            pg.context.close()
        # الأولوية لتقييم الأستاذ، ثم يعود الشريط إلى المشروع المفتوح
        pg, s = st({'p1': O(1000), 'p2': O(2000)}, [{'proj': 'p1', 'pg': ev(50)}]); c('«قيّم أستاذك مشروعك» قبل كل شيء، بسطر واحد', 'قيم أستاذك مشروعك' in s['t'] and 'أكتب قصة' in s['t'] and s['h'] <= 48 and not s['tile'], s)
        pg.evaluate("document.getElementById('pjbn').click()"); pg.wait_for_timeout(500); a = pg.evaluate("()=>[document.querySelector('.screen.active').id,[...document.querySelectorAll('#pjList .pjcard')].map(e=>e.dataset.pj).sort().join()]"); c('الشريط يفتح ما كان يفتحه المربع: قائمة كل المشاريع', a == ['screen-projects', 'p1,p2'], a)
        pg.evaluate("document.querySelector('.pjcard[data-pj=p1]').click()"); pg.wait_for_timeout(400); pg.evaluate("()=>{const x=document.querySelector('#pjd [data-a=close]');if(x)x.click();goTo('student-home');studentHomeV2()}"); pg.wait_for_timeout(1500); s = pg.evaluate(ST); c('وبعد أن يرى تقييمه: المشروع المفتوح', P2 in s['t'] and not s['tile'], s)
        # الشكل
        o = []
        for w in (320, 360, 390, 412):
            pg.set_viewport_size({'width': w, 'height': 800}); pg.wait_for_timeout(1700)
            o.append(pg.evaluate("""()=>{const p=document.getElementById('pjbn'),r=p.getBoundingClientRect(),n=p.querySelector('.pjn'),k=p.querySelector('.pjk').getBoundingClientRect(),t=document.getElementById('hv_today').getBoundingClientRect(),b=document.querySelector('#hv_today b'),g=document.getElementById('gsrchBox').getBoundingClientRect(),q=document.createRange();q.selectNodeContents(b);return {w:innerWidth,h:Math.round(r.height),full:Math.abs(r.width-t.width)<2,cut:n.scrollWidth-n.clientWidth,one:Math.abs((k.top+k.bottom)/2-(r.top+r.bottom)/2)<4&&k.left>r.left&&k.right<r.right,gap:Math.round(t.top-g.bottom),th:Math.round(q.getBoundingClientRect().height),fs:parseFloat(getComputedStyle(b).fontSize),over:b.scrollWidth-b.clientWidth}}"""))
        c('الشريط رفيع (44) بسطر واحد وعرض الصفحة، ولا يُقطع اسم المشروع من 360 فأكثر', all(40 <= x['h'] <= 48 and x['full'] and x['one'] for x in o) and all(x['cut'] <= 1 for x in o if x['w'] >= 360), o)
        c('مسافة بين البحث وزر «ابدأ هنا» (10 فأكثر)', all(10 <= x['gap'] for x in o), [x['gap'] for x in o])
        c('عنوان «ابدأ هنا» في سطر واحد كاملًا بعرض 320 إلى 412', all(x['th'] <= x['fs'] * 1.8 and x['over'] <= 0 and x['fs'] >= 14 for x in o), o)
        pg.set_viewport_size({'width': 360, 'height': 800}); pg.add_style_tag(content='#hv_today b{word-spacing:14px!important}'); pg.wait_for_timeout(2200); x = pg.evaluate("()=>{const b=document.querySelector('#hv_today b');return [b.scrollWidth-b.clientWidth,getComputedStyle(b).whiteSpace,parseFloat(getComputedStyle(b).fontSize)]}"); c('... ولو كان خط الهاتف أعرض: يصغر قليلًا ولا يُقطع', x[0] <= 0 and x[1] == 'nowrap' and x[2] >= 14, x)
        g = pg.evaluate("()=>{const s=getComputedStyle(document.querySelector('#pjbn .pjn')),b=getComputedStyle(document.getElementById('pjbn')).backgroundImage.match(/rgb\\([^)]+\\)/g);return [s.color,b]}"); c('نص الشريط مقروء (تباين 7 فأكثر)', g[1] and min(lum_gap(g[0], y) for y in g[1]) >= 7, g); c('لا أخطاء', not pg.errs, pg.errs[:2]); pg.context.close()
        # رحلة الخط: لا بطاقة، والمربع يفتح الشاشة نفسها بمحتواها
        pg = E.app(who='s7', theme=th, now=now, seed=SD({}, None, True)); pg.wait_for_timeout(2500); Q = "()=>[!!document.getElementById('hwbn'),(e=>e?e.getClientRects().length:0)(document.getElementById('hv_hwjourney')),(e=>e?e.textContent:'')(document.querySelector('#hv_hwjourney .hvbn')),[...document.querySelectorAll('#todayBox_student .hv2>*')].filter(e=>e.classList.contains('p3h')||e.id==='hv_hwjourney').map(e=>e.dataset.g||e.id).join()]"
        a = pg.evaluate(Q); c('رحلة الخط: لا بطاقة كبيرة، والمربع في «أتدرّب» وعليه «جديد»', a == [False, 1, 'جديد', 'l,t,hv_hwjourney,m'], a)
        C = "()=>[document.querySelector('.screen.active').id,[...document.querySelectorAll('#hwpList h4,#hwpList button')].map(e=>e.textContent.trim()).join('|')]"
        pg.evaluate("goTo('hwjourney')"); pg.wait_for_timeout(700); d = pg.evaluate(C); pg.evaluate("goTo('student-home')"); pg.wait_for_timeout(1500); pg.evaluate("document.getElementById('hv_hwjourney').click()"); pg.wait_for_timeout(700); t = pg.evaluate(C)
        c('المربع يفتح ما كانت تفتحه البطاقة: الشاشة نفسها بجلساتها', d == t and t[0] == 'screen-hwjourney' and len(t[1]) > 20, [d, t]); pg.evaluate("()=>{goTo('student-home');studentHomeV2()}"); pg.wait_for_timeout(1500); a = pg.evaluate(Q); c('بعد فتحها: لا بطاقة أيضًا، وتزول «جديد»', a[:3] == [False, 1, ''], a); pg.context.close()
        # الأستاذ: طريقة الحفظ كما هي، والتاريخ محفوظ فيها
        pg = E.app(who='t', theme=th, now=now, seed=SD({'p1': O(1000)})); pg.evaluate("pjOpen()"); pg.wait_for_timeout(600); pg.evaluate("document.querySelector('[data-pjpub=p2]').click()"); pg.wait_for_timeout(400); v = pg.evaluate("fdb.ref('settings/proj/on').once('value').then(s=>s.val())")
        c('الأستاذ: النشر يحفظ m وd وt كما كان، وt وقت الفتح', sorted(v['p2']) == ['d', 'm', 't'] and v['p2']['t'] > 1.7e12 and v['p1'] == O(1000), v); a = pg.evaluate("()=>[getComputedStyle(document.getElementById('gsrchBox')).marginBottom,document.querySelectorAll('.pjs').length]"); c('الأستاذ: صفحته كما كانت', a == ['0px', 0], a); pg.context.close()
        pg = E.app(who='p7', theme=th, now=now, seed=SD({'p1': O(1000)}, None, True)); a = pg.evaluate("()=>[(e=>e?getComputedStyle(e).marginBottom:'-')(document.getElementById('gsrchBox')),document.querySelectorAll('.pjs,#pjbn').length]"); c('الولي: لا شيء من هذا في صفحته', a[1] == 0 and a[0] != '14px', a); pg.context.close()

# ---------- 38: دروس الحروف في رحلة الخط (151.320) ----------
def t_letters(E, R):
    import math
    ALL = {'posture': 1, 'lines': 1, 'trace': 1, 'speed': 1, 'lt_a': 1, 'lt_b': 1, 'lt_t': 1, 'lt_th': 1}
    OLD = {'meta': {'hw': {'7': {'1000': {'t': 1000, 'd': '2026-11-02', 'a': {'sit': 1, 'line': 2, 'shape': 2, 'space': 3, 'speed': 2}, 'wpm': 6, 'note': 'ملاحظة وهمية', 'ph': 1}, '2000': {'t': 2000, 'd': '2026-12-02', 'a': {'sit': 3, 'line': 3, 'shape': 2, 'space': 3, 'speed': 3}, 'wpm': 9, 'note': ''}}}, 'hwimg': {'7': {'1000': PNG}}, 'hwgrp': {'8': 'line'}},
           'lesson_done': {'7': {'hwtr_waves': {'1500': {'t': 1500, 'l': 3, 'acc': 95, 'cov': 98, 'ms': 9000, 'lv': 1}}, 'hwtr_arches': {'1600': {'t': 1600, 'l': 2, 'acc': 80, 'cov': 90, 'ms': 9000, 'lv': 1}}, 'hwsp': {'1700': {'t': 1700, 'l': 2, 'w': 8, 'lv': 1, 'q': 2}}, 'hwbd_king': {'1800': {'t': 1800, 'l': 1}}}}}
    SD = lambda on, **k: dict({'settings': {'hw': dict({'on': on}, **k)}})
    DBV = "()=>fdb.ref().once('value').then(s=>s.val())"
    HM = lambda b: {k: b['meta'].get(k) for k in ('hw', 'hwimg', 'hwgrp')}   # مواضع الخط وحدها (التطبيق يكتب في meta أشياء أخرى عند فتحه)
    AR = 'ء-ْٰ'; D = 'ً-ْٰ'
    def bare(T):                                                   # كلمات فيها حرف بلا حركة (غير حروف المد و«ال»)
        o = []
        for w in sorted({w for t in T for w in re.findall('[%s]+' % AR, t)}):
            L = [(a, ''.join(sorted(b, key=lambda x: x != 'ّ'))) for a, b in re.findall('([ء-ي])([%s]*)' % D, w)]
            for i, (l, d) in enumerate(L):
                p, n = (L[i - 1] if i else None), (L[i + 1] if i + 1 < len(L) else None)
                if d or l == 'آ' or (l in 'اى' and (l == 'ى' or i > 0 or (n and (n[0] == 'ل' or 'ْ' in n[1])))) or (l == 'و' and p and p[1].endswith('ُ')) or (l == 'ي' and p and p[1].endswith('ِ')) or (l == 'ل' and p and p[0] == 'ا' and n and 'ّ' in n[1]): continue
                o.append(w); break
        return o
    NEG = 'خَطَأ|خطأ|ضَعِيف|ضعيف|سَيِّئ|سيئ|فَاشِل|فشل|رَدِيء|كَسُول|❌|✗'
    COV = """()=>{const r=document.getElementById('hwl').shadowRoot,h=r.querySelector('#hand'),s=h.querySelectorAll('path')[2],m=s.getScreenCTM().inverse(),svg=s.ownerSVGElement,L=r.querySelector('#stage svg>g'),k=(x,y)=>{const p=svg.createSVGPoint();p.x=x;p.y=y;return p},hit=q=>s.isPointInFill(q.matrixTransform(m));const w=r.querySelector('#wr'),n=w.getAttribute('d')?w.getTotalLength():0,M=w.getScreenCTM();let c=0,t=0;for(let i=0;n>0&&i<=n;i+=5){t++;if(hit(w.getPointAtLength(i).matrixTransform(M)))c++}const b=[...r.querySelectorAll('[data-a] circle')].map(e=>hit(k(0,0).matrixTransform(e.getScreenCTM()))?1:0);const e=h.querySelectorAll('path')[0],E=e.getScreenCTM(),B=r.querySelector('#stage').getBoundingClientRect(),out=[[420,40],[420,146]].every(q=>{const p=k(q[0],q[1]).matrixTransform(E);return p.x<B.left||p.x>B.right||p.y<B.top||p.y>B.bottom});return [n>5?c/t:null,b.reduce((a,x)=>a+x,0),b.length,out]}"""
    SEEN = set()
    JS = "()=>{const o=[],q=r=>r.querySelectorAll('h1,h2,h3,h4,p,button,li,span,text,b,small,label,option').forEach(e=>{if(e.getClientRects().length)o.push(e.textContent)});['hwpList','hwtr','hwspd'].forEach(i=>{const e=document.getElementById(i);if(e)q(e)});document.querySelectorAll('.hwp').forEach(q);const h=document.getElementById('hwl');if(h)q(h.shadowRoot);const g=document.querySelector('#screen-hwjourney');if(g&&g.getClientRects().length)q(g);return o}"
    for th, ar in (('light', 'الفاتح'), ('dark', 'الداكن')):
        c = lambda n, ok, d='': R.check('%s: %s' % (ar, n), bool(ok), d)
        pg = None
        def grab(): SEEN.update(pg.evaluate(JS))
        def screen(on, seed=None, prog=None, who='s7', **k):
            p = E.app(who=who, theme=th, seed=dict(SD(on, **k), **(seed or {}))); p.add_style_tag(content='#ntAskBox,#pushAsk,#aiFab{display:none!important}')
            if prog is not None: p.evaluate("o=>localStorage.setItem('hwj_7',JSON.stringify(o))", prog)
            if who == 's7': p.evaluate("goTo('hwjourney')"); p.wait_for_timeout(900)
            return p
        key = lambda: pg.evaluate("()=>{const e=document.querySelector('#hwpList .hwjc');return e?e.getAttribute('data-k'):''}")
        def put(P):                                                # كتابة بإصبع محاكى على ورقة الحرف
            Q = pg.evaluate("P=>{const m=document.getElementById('hwl').shadowRoot.querySelector('#stage svg>g').getScreenCTM();return P.map(q=>[m.a*q[0]+m.c*q[1]+m.e,m.b*q[0]+m.d*q[1]+m.f])}", P)
            pg.mouse.move(*Q[0]); pg.mouse.down(); [pg.mouse.move(*q) for q in Q[1:]]; pg.mouse.up(); pg.wait_for_timeout(40)
        G = lambda l, x=660, y=360, q=None: pg.evaluate("([l,x,y,q])=>__hwGeo(l,x,y,q||{})", [l, x, y, q])
        def write(l, x=660, y=360, q=None):
            g = G(l, x, y, q); put([[p[0] + 2 * math.sin(i / 7), p[1] + 2 * math.cos(i / 6)] for i, p in enumerate(g['pts'])]); [put([d]) for d in g['dots']]
        # الأستاذ: يفتح الحرف في المسار الموجود نفسه، ولا يتغير غيره
        pg = screen({'posture': 1}, seed=OLD, who='t'); a = pg.evaluate(DBV); pg.evaluate("window.hwOpen?hwOpen():0"); pg.wait_for_timeout(700); pg.click('[data-hwt=pub]'); pg.wait_for_timeout(300)
        n = pg.evaluate("()=>[...document.querySelectorAll('[data-pub]')].map(e=>e.getAttribute('data-pub'))"); c('الأستاذ: «نشر للتلاميذ» فيه الحروف الأربعة مع القديم كله', n == ['posture', 'lines', 'trace', 'lt_a', 'lt_b', 'lt_t', 'lt_th', 'speed'], n)
        if 'lt_b' in n:
            pg.click('[data-pub=lt_b]'); pg.wait_for_timeout(400); b = pg.evaluate(DBV); a['settings']['hw']['on']['lt_b'] = 1; c('فتح حرف الباء يكتب settings/hw/on/lt_b وحده، ولا يتغير شيء آخر في القاعدة', a == b, [b.get('settings')])
            pg.select_option('select[data-to=lt_b]', 'line'); pg.wait_for_timeout(400); b = pg.evaluate(DBV); c('توجيه الحرف إلى فوج بالطريقة القديمة نفسها', b['settings']['hw'] == {'on': {'posture': 1, 'lt_b': 1}, 'to': {'lt_b': {'8': 1}}, 'tog': {'lt_b': 'line'}}, b['settings']['hw'])
            pg.click('[data-pub=lt_b]'); pg.wait_for_timeout(400); b = pg.evaluate(DBV); c('إغلاقه يعيد القاعدة كما كانت', {k: v for k, v in b['settings']['hw'].items() if v} == {'on': {'posture': 1}} and HM(b) == OLD['meta'] and b['lesson_done'] == OLD['lesson_done'], [b['settings'], sorted(b['meta'])])
            pg.click('[data-hwt=show]'); pg.wait_for_timeout(300); pg.click('[data-ltv=lt_th]'); pg.wait_for_timeout(300); k = pg.locator('#hwl #stage').count(); pg.click('#hwl #x'); pg.wait_for_timeout(200); c('«عرض القسم» يعرض الحرف كما يراه التلميذ، ويُغلق ولا يكتب شيئًا', k == 1 and pg.locator('#hwl').count() == 0 and pg.evaluate(DBV) == b)
        pg.click('[data-hwt=prof]'); pg.wait_for_timeout(300); pg.click('.hwrow[data-n="7"]'); pg.wait_for_timeout(700); t = pg.evaluate("()=>document.body.innerText"); im = pg.evaluate("u=>[...document.images].filter(e=>e.src===u&&e.getClientRects().length).length", PNG)
        c('ملف الخط القديم باقٍ: التقييمان وتقدّمهما ونتائج التتبّع والصورة', '2 تقييمات: من 67٪ إلى 93٪' in t and 'بالإصبع عبر 2 محاولة' in t and im >= 1 and HM(pg.evaluate(DBV)) == OLD['meta'], [im, t[-500:]])
        c('شاشة الأستاذ بلا أخطاء', not pg.errs, pg.errs[:2]); pg.context.close()
        # التلميذ: خطوة واحدة بالترتيب
        pg = screen(ALL); grab(); L = "()=>[document.querySelectorAll('#hwpList .hwjc').length,document.querySelectorAll('#hwpList [data-hj=go]').length,document.querySelectorAll('#hwpList [data-hj=next],#hwpList .hwjall').length]"
        a = pg.evaluate(L); c('التلميذ يرى خطوة واحدة، هي الجلسة، ولا زر «التالية» قبل إنهائها', key() == 'posture' and a == [1, 1, 0], [key(), a])
        pg.click('[data-hj=go]'); pg.wait_for_timeout(300); T = []
        for i in range(6): T.append(pg.evaluate("()=>[document.querySelector('.hwp').innerText,document.querySelectorAll('.hwp .hwgrip').length]")); grab(); pg.click('.hwp [data-hw=next]'); pg.wait_for_timeout(120)
        g = [x for x in T if x[1]]; c('بطاقة مسكة القلم المرقّمة داخل الجلسة مرة واحدة: 1 الوسطى، 2 الإبهام، 3 السبابة', len(g) == 1 and re.search('1\\s*الْوُسْطَى.*2\\s*الْإِبْهَامُ.*3\\s*السَّبَّابَةُ', g[0][0], re.S), g)
        c('لا تعليمة أخرى للمسكة في الجلسة (حُذفت القديمة)', sum('الْإِبْهَام' in x[0] or 'السَّبَّابَة' in x[0] for x in T) == 1)
        pg.wait_for_timeout(300); c('بعد إنهاء الجلسة تظهر الخطوة التالية وحدها', key() == 'lines' and pg.evaluate(L)[0] == 1, key())
        O = pg.evaluate("""()=>{const o=[],P=['posture','lines','tr_waves','tr_arches','tr_cups','tr_fence','tr_zigzag','tr_circles','lt_a','lt_b','lt_t','lt_th','speed'];return P}""")
        o = []
        for i in range(len(O)): pg.evaluate("([d,at])=>{localStorage.hwj_7=JSON.stringify({d:d,at:at});}", [{k: 1 for k in O[:i]}, None]); pg.evaluate("goTo('student-home')"); pg.wait_for_timeout(350); pg.evaluate("goTo('hwjourney')"); pg.wait_for_timeout(450); o.append(key()); grab()
        c('الترتيب: الجلسة، ألعاب الخط والأنماط الستة، ثم ا ب ت ث، ثم التحدّي', o == O, o)
        pg.evaluate("d=>localStorage.hwj_7=JSON.stringify({d:d})", {k: 1 for k in O}); pg.evaluate("goTo('student-home')"); pg.wait_for_timeout(400); pg.evaluate("goTo('hwjourney')"); pg.wait_for_timeout(500); grab(); n = pg.locator('#hwpList .hwjall button').count(); c('بعد إنهاء كل الخطوات فقط يختار ما يعيده', n == 13, n); c('... بلا أخطاء', not pg.errs, pg.errs[:2]); pg.context.close()
        # مربعات الأقسام أزرار (151.321)
        J = lambda d, at: (pg.evaluate("([d,at])=>{localStorage.hwj_7=JSON.stringify({d:d,at:at,s:{lt_b:3}})}", [{k: 1 for k in d}, at]), pg.evaluate("goTo('student-home')"), pg.wait_for_timeout(400), pg.evaluate("goTo('hwjourney')"), pg.wait_for_timeout(500))
        def tap(i): pg.locator('#hwpList .hwjg').nth(i).click(timeout=3000); pg.wait_for_timeout(120); return key()
        pg = screen(ALL); b0 = pg.evaluate(DBV); a = [tap(i) for i in (1, 2, 3, 0)]; c('لا شيء منجز: كل مربع ينقل إلى أول خطوة في قسمه', a == ['lines', 'lt_a', 'speed', 'posture'], a)
        z = pg.evaluate("()=>[...document.querySelectorAll('#hwpList .hwjg')].map(e=>[e.tagName,e.getAttribute('aria-current')||'',Math.round(e.getBoundingClientRect().height)>=44,document.querySelectorAll('#hwpList .hwjg.on').length])"); c('المربعات أزرار حقيقية بحجم الإصبع، والقسم الحالي معلَّم وحده', len(z) == 4 and all(x[0] == 'BUTTON' and x[2] and x[3] == 1 for x in z) and [x[1] for x in z] == ['step', '', '', ''], z)
        J(['posture', 'lines', 'tr_waves', 'tr_cups', 'lt_a'], 'speed'); a = [tap(i) for i in (1, 2, 3, 0)]; c('قسم منجز بعضه: أول خطوة غير منجزة (الأقواس، ثم الباء)، والقسم المنجز كله: أول خطوة فيه', a == ['tr_arches', 'lt_b', 'speed', 'posture'], a)
        m = pg.evaluate("JSON.parse(localStorage.hwj_7)"); c('الضغط لا يسجّل خطوة منجزة ولا يضيّع مرحلة الحرف، ولا يكتب في القاعدة', m['d'] == {k: 1 for k in ('posture', 'lines', 'tr_waves', 'tr_cups', 'lt_a')} and m.get('s') == {'lt_b': 3} and pg.evaluate(DBV) == b0, m)
        tap(2); pg.click('[data-hj=go]'); pg.wait_for_timeout(300); z = pg.evaluate("()=>{const h=document.getElementById('hwl');return h?h.shadowRoot.querySelector('[aria-current=step]').getAttribute('data-s'):''}"); c('ثم «أبدأ» يفتح تلك الخطوة نفسها، من مرحلتها المحفوظة', z == '3', z); pg.click('#hwl #x')
        o = []
        for w in (320, 360, 412): pg.set_viewport_size({'width': w, 'height': 780}); pg.wait_for_timeout(150); o.append(pg.evaluate("()=>[...document.querySelectorAll('#hwpList .hwjg')].filter(e=>e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().left<0||e.getBoundingClientRect().right>innerWidth).length"))
        c('المربعات كاملة بعرض 320 إلى 412', o == [0, 0, 0], o); c('... بلا أخطاء', not pg.errs, pg.errs[:2]); pg.context.close()
        pg = screen(ALL, seed=OLD, prog={'d': {'posture': 1, 'lines': 1}, 'at': 'posture'}); z = tap(1); c('نجوم التتبّع القديمة تُحسب: مربع الأنماط ينقل إلى الأكواب', z == 'tr_cups', z); pg.context.close()
        pg = screen({'posture': 1, 'lt_b': 1}); z = pg.locator('#hwpList .hwjg').count(); a = tap(1); c('قسم لم يفتحه الأستاذ لا مربع له، ومربع الحروف ينقل إلى الباء', z == 2 and a == 'lt_b', [z, a]); pg.context.close()
        # ما فتحه الأستاذ وحده يظهر
        pg = screen({'posture': 1, 'lt_t': 1, 'lt_b': 1}, to={'lt_b': {'8': 1}}); t = pg.evaluate("document.querySelector('#hwpList').innerText"); c('حرف موجّه إلى تلميذ آخر لا يظهر، والمجموع خطوتان', '1 مِنْ 2' in t, t[:120]); pg.context.close()
        # البيانات القديمة: النجوم تُحسب، ولا يُكتب فوقها
        pg = screen(ALL, seed=OLD, prog={'d': {'posture': 1, 'lines': 1}}); k = key(); t = pg.evaluate("document.querySelector('#screen-hwjourney').innerText"); c('نجوم التتبّع القديمة تُحسب: يبدأ من الأكواب لا من الأمواج', k == 'tr_cups', k); c('الشارات القديمة ظاهرة', '(0 ' not in t[t.find('شَارَاتِي'):][:30], t[-300:])
        pg.click('[data-hj=go]'); pg.wait_for_timeout(300); P = pg.evaluate("__hwTrPts()"); pg.mouse.move(*P[0]); pg.mouse.down(); [pg.mouse.move(*q) for q in P[::4]]; pg.mouse.move(*P[-1]); pg.mouse.up(); pg.wait_for_timeout(200); grab(); pg.click('[data-tr=done]') if pg.locator('[data-tr=done]').count() else 0; pg.wait_for_timeout(400); grab()
        d = pg.evaluate(DBV); m = {k: v for k, v in d['lesson_done']['7'].items() if k != 'hwtr_cups'}; r = list((d['lesson_done']['7'].get('hwtr_cups') or {}).values()); c('نتيجة النمط تُحفظ بالشكل القديم، وكل القديم باقٍ حرفًا بحرف', m == OLD['lesson_done']['7'] and len(r) == 1 and sorted(r[0]) == ['acc', 'cov', 'l', 'lv', 'ms', 't'] and HM(d) == OLD['meta'], [m, r]); c('... بلا أخطاء', not pg.errs, pg.errs[:2]); pg.context.close()
        pg = screen(ALL, prog={'d': {}}); pg.evaluate("()=>{const f=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(String(k).startsWith('hwj_'))throw new Error('full');return f.call(this,k,v)}}"); pg.click('[data-hj=go]'); pg.wait_for_timeout(200)
        for i in range(6): pg.click('.hwp [data-hw=next]'); pg.wait_for_timeout(60)
        pg.wait_for_timeout(300); c('تخزين الهاتف ممتلئ: لا يعلق التلميذ في الخطوة الأولى', key() == 'lines', key()); pg.context.close()
        # الحروف: المقاسات والمراحل
        pg = screen(ALL, prog={'d': {}, 'at': 'lt_b'}); before = pg.evaluate(DBV); c('خطوة حرف الباء', key() == 'lt_b', key()); pg.wait_for_timeout(1500); x0 = len(pg.ext); pg.click('[data-hj=go]'); pg.wait_for_timeout(300)
        g = G('ا'); b = G('ب'); ok = all(abs(q[0] - 660) < 1e-6 for q in g['pts']) and g['pts'][0][1] == 240 and g['pts'][-1][1] == 360
        X = [q[0] for q in b['pts']]; Y = [q[1] for q in b['pts']]; dt = {l: G(l)['dots'] for l in 'ابتث'}
        c('مقاسات وثيقة البحث: الألف مسافتان، والباء عرضها 150 وارتفاعها 60 من خط المربع', ok and max(X) == 660 and abs(min(X) - 510) < 1e-6 and min(Y) == 300 and max(Y) == 360 and b['pts'][0] == [660, 300], [g['pts'][0], max(X), min(X), min(Y), max(Y)])
        c('النقاط: ب 1 تحت، ت 2 وث 3 فوق، بفرق 30', dt['ا'] == [] and dt['ب'] == [[585, 390]] and [len(dt[l]) for l in 'تث'] == [2, 3] and all(q[1] == 270 for q in dt['ت'] + dt['ث'][:2]), dt)
        a = pg.evaluate("()=>{const r=document.getElementById('hwl').shadowRoot,h=r.querySelector('#hand');return [r.querySelector('#stage svg>g').getAttribute('transform'),h.getAttribute('opacity'),h.getAttribute('transform')]}"); c('ورقة الكراس مائلة 15 درجة، واليد نصف شفافة (58%) بدورانها', a[0].startswith('rotate(-15 ') and a[1] == '0.58' and 'rotate(72)' in a[2], a)
        z = pg.evaluate("()=>document.querySelector('#hwl').shadowRoot.querySelector('#hand').getAttribute('transform')"); pg.wait_for_timeout(1500); c('اليد تتحرك', pg.evaluate("()=>document.querySelector('#hwl').shadowRoot.querySelector('#hand').getAttribute('transform')") != z)
        z = pg.evaluate("""()=>{const r=document.getElementById('hwl').shadowRoot,q=x=>r.querySelector(x),h=q('#hand'),A=[...r.querySelectorAll('#stage [data-a]')],after=(a,b)=>!!(a.compareDocumentPosition(b)&4),m=q('#stage svg>g').getScreenCTM(),D=[[697,304],[610,334],[483,371],[621,391]];
        return {n:A.length,over:A.every(e=>after(h,e)),ink:after(q('#wr'),h),dot:[...r.querySelectorAll('#stage circle[fill="#D92B2B"]')].every(e=>after(e,h)),off:A.map((e,i)=>{const c=e.querySelector('circle').getScreenCTM(),x=m.a*D[i][0]+m.c*D[i][1]+m.e,y=m.b*D[i][0]+m.d*D[i][1]+m.f;return Math.hypot(c.e-x,c.f-y)}).reduce((a,b)=>Math.max(a,b),0),hit:getComputedStyle(h).opacity}}""")
        c('الأسهم والأرقام الأربعة فوق اليد وفي مكانها على الورقة، والحرف ونقطته تحت اليد', z['n'] == 4 and z['over'] and z['ink'] and z['dot'] and z['off'] < .6, z)
        pg.click('#hwl #again'); pg.wait_for_timeout(200); q = []
        for i in range(55): q.append(pg.evaluate(COV) + [float(re.search(r'scale\(([\d.]+)', pg.get_attribute('#hwl #hand', 'transform')).group(1))]); pg.wait_for_timeout(80)
        z = [min(x[4] for x in q), max(x[4] for x in q)]; c('اليد أصغر بالثلث (كانت 2.72، صارت 1.8)', 1.75 <= z[0] and z[1] <= 2.2, z)
        z = max(x[0] for x in q if x[0] is not None); c('اليد لا تغطي في أي لحظة أكثر من ثلاثة أرباع ما كُتب، والكمّ لا يظهر طرفه مقطوعًا', .1 < z <= .75 and all(x[3] for x in q), [z, [x[3] for x in q].count(False)])
        s = pg.evaluate("()=>[...document.querySelector('#hwl').shadowRoot.querySelectorAll('[data-s]')].map(e=>e.disabled)"); c('أرقام المراحل: المفتوح الأولى وحدها', s == [False, True, True, True, True], s); grab()
        pg.click('#hwl #next'); pg.wait_for_timeout(200); grab(); st = lambda: float(pg.get_attribute('#hwl #stage', 'data-p').split('/')[0]); put(b['pts'][::-1]); v = st(); put(b['pts'][:36]); h = st(); put(b['pts'][35:]); put(b['dots'][0:1]); e = pg.get_attribute('#hwl #stage', 'data-p'); grab(); c('أتتبّع: العكس لا يُحسب، ورفع الإصبع لا يضيّع، ثم يكتمل مع النقطة', v < .25 and .3 < h < .9 and e == '1.00/1', [v, h, e])
        pg.click('#hwl #next'); pg.wait_for_timeout(200); w0 = pg.locator('#hwl .ink').count(); write('ب', 420); n = pg.locator('#hwl .ink').count(); pg.click('#hwl #cmp'); grab(); c('أنسخ: يكتب على السطر ثم يقارن', w0 == 0 and n == 2 and pg.locator('#hwl .ghost').count() == 1, [w0, n])
        pg.click('#hwl #next'); pg.wait_for_timeout(200); grab(); m0 = pg.locator('#hwl .model').count(); pg.click('#hwl #hide'); pg.wait_for_timeout(150); m1 = pg.locator('#hwl .model,#hwl .ghost').count(); grab(); write('ب', 663, 363, {'lean': 8}); pg.click('#hwl #cmp'); pg.wait_for_timeout(150); grab(); c('من الذاكرة: النموذج يختفي قبل الكتابة، ثم يظهر للمقارنة', m0 == 1 and m1 == 0 and pg.locator('#hwl .ghost').count() == 1, [m0, m1])
        pg.click('#hwl #next'); pg.wait_for_timeout(200); grab(); n = pg.locator('#hwl [data-e]').count(); pg.locator('#hwl [data-e]').first.click(); pg.wait_for_timeout(300); grab(); c('أصحّح: كتابته أمامه وأربع بطاقات تصحيح', n == 4, n)
        c('كتابة التلميذ لا تُرسل: القاعدة كما كانت', pg.evaluate(DBV) == before); pg.click('#hwl #next'); pg.wait_for_timeout(400); grab(); c('«أنهيت هذا الحرف» ينقله إلى حرف التاء', key() == 'lt_t' and pg.locator('#hwl').count() == 0, key())
        # الإغلاق والرجوع
        pg.click('[data-hj=go]'); pg.wait_for_timeout(200); pg.click('#hwl #next'); pg.wait_for_timeout(200); pg.click('#hwl #x'); pg.wait_for_timeout(300); k = key(); pg.click('[data-hj=go]'); pg.wait_for_timeout(300); s = pg.evaluate("()=>document.querySelector('#hwl').shadowRoot.querySelector('[aria-current=step]').getAttribute('data-s')"); c('أغلقه في المرحلة 2 ثم عاد: يكمل من المرحلة 2', k == 'lt_t' and s == '2', [k, s])
        pg.evaluate("history.back()"); pg.wait_for_timeout(700); c('زر الرجوع يغلق الحرف ويبقى في رحلة الخط', pg.locator('#hwl').count() == 0 and pg.evaluate("document.querySelector('.screen.active').id") == 'screen-hwjourney', pg.evaluate("document.querySelector('.screen.active').id"))
        # العرض
        o = []
        for w, hh in ((320, 568), (360, 640), (412, 915)):
            pg.set_viewport_size({'width': w, 'height': hh}); pg.wait_for_timeout(200); o.append([w, 'path', pg.evaluate("()=>{const e=document.getElementById('hwpList');return [e.scrollWidth-e.clientWidth,[...e.querySelectorAll('button')].filter(b=>b.scrollWidth>b.clientWidth+1).length]}")])
            for i in range(1, 6): pg.evaluate("i=>hwLetter('lt_th',{stage:i})", i); pg.wait_for_timeout(150); o.append([w, i, pg.evaluate("()=>{const h=document.getElementById('hwl'),r=h.shadowRoot;return [h.scrollWidth-h.clientWidth,[...r.querySelectorAll('button')].filter(b=>b.scrollWidth>b.clientWidth+1).length]}")]); grab(); pg.click('#hwl #x')
        c('عرض 320 إلى 412: لا خروج عن الشاشة ولا زر مقطوع', all(x[2][0] <= 0 and x[2][1] == 0 for x in o), [x for x in o if x[2] != [0, 0]])
        for l in ('lt_a', 'lt_t', 'lt_th'):
            for i in range(1, 6): pg.evaluate("([l,i])=>hwLetter(l,{stage:i})", [l, i]); pg.wait_for_timeout(60); grab(); pg.click('#hwl #x')
        ex = [u for u in pg.ext[x0:] if 'fluentui-emoji' not in u]; c('لا أخطاء، ولا طلب خارجي من الحروف (عدا أيقونات الشاشات القديمة)', not pg.errs and not ex, [pg.errs[:2], ex[:3]])
        pg.evaluate("hwSpeed(false)"); pg.wait_for_timeout(300); grab(); pg.context.close()
        # الإملاء والولي
        pg = screen({'posture': 1}, who='p7'); c('الولي: لا يظهر له شيء جديد', pg.locator('#hwl,#hwpList .hwjc').count() == 0 and not pg.errs, pg.errs[:2]); pg.context.close()
    m = bare(SEEN); R.check('كل كلمة يراها التلميذ في الرحلة مشكولة (%d نصًّا)' % len(SEEN), len(SEEN) > 100 and not m, m[:30]); b = [t for t in SEEN if re.search(NEG, t)]; R.check('لا حكم سلبي في نصوص التلميذ', not b, b[:5])
    R.check('لا كتابة جديدة في القاعدة من وحدة الحروف، ولا اتصال', (lambda i: i > 0 and not re.search(r'fdb|firebase|fetch\(|XMLHttp|https?://(?!www\.w3\.org)', E.index[i:E.index.index('</script>', i)]))(E.index.find('<script id="v320js">')))

# ---------- 39: اللوحة الأسبوعية خانةً خانة (151.322) ----------
WBCLOUD = """()=>{let real;Object.defineProperty(window,'firebase',{configurable:true,get:()=>real,set(v){real=v;const D=v.database(),o=D.ref,HOLD=[];window.__MODE=window.__MODE||'';
  window.addEventListener('online',()=>HOLD.splice(0).forEach(f=>f()));const L=window.addEventListener;window.addEventListener=function(t,f,c){return L.call(this,t,t==='storage'?e=>{if(!window.__FZ)f(e)}:f,c)};
  const net=f=>window.__DEAD||__MODE==='hang'?new Promise(()=>{}):navigator.onLine?f():new Promise((a,b)=>HOLD.push(()=>net(f).then(a,b)));
  D.ref=function(p){const m=/^weekboard\\/([\\d-]+)$/.exec(p||'');if(!m)return o.apply(this,arguments);const d=m[1],S=x=>({val:()=>x==null?null:JSON.parse(JSON.stringify(x)),exists:()=>x!=null}),deny=()=>Promise.reject({code:'PERMISSION_DENIED'}),lost=r=>__MODE==='lost'?new Promise(()=>{}):r;
   return {on(){},off(){},once:()=>net(()=>__MODE==='fail'?deny():__cget(d).then(x=>S(x.v))),set:v=>net(()=>__MODE==='deny'?deny():__cset(d,-1,JSON.stringify(v)).then(lost)),
    transaction:(f)=>net(async()=>{if(__MODE==='deny')return deny();if(f(null)===undefined)return {committed:false,snapshot:S(null)};for(let k=0;k<25;k++){const x=await __cget(d),n=f(S(x.v).val());if(n===undefined)return {committed:false,snapshot:S(x.v)};if(window.__RACE){const g=window.__RACE;window.__RACE=0;await __cset(d,-1,JSON.stringify(Object.assign({},x.v,{c:Object.assign({},x.v&&x.v.c,g),u:Date.now()})))}if(await __cset(d,x.n,JSON.stringify(n)))return lost({committed:true,snapshot:S((await __cget(d)).v)})}return Promise.reject(new Error('maxretry'))})}}}})}"""
def t_weekboard(E, R):
    W, P, now = '2026-12-13', '2026-11-22', '2026-12-15T09:00:00Z'
    for th, ar in (('light', 'فاتح'), ('dark', 'داكن')):
        c = lambda n, ok, d='': R.check('[%s] %s' % (ar, n), bool(ok), d); PG = []
        class Cloud:                                               # سحابة واحدة لكل الأجهزة، تعيد الخانات قائمةً حين تتقارب أرقامها كما يفعل Firebase
            def __init__(s, **k): s.d = {}; s.n = 0; s.w = []; [s.put(d, v) for d, v in k.items()]
            def put(s, d, v): s.d[d.replace('_', '-').lstrip('w')] = v
            def get(s, d):
                v = s.d.get(d)
                if not v: return {'v': None, 'n': s.n}
                v = json.loads(json.dumps(v)); C = {k: x for k, x in (v.get('c') or {}).items()}; m = max([int(k) for k in C], default=-1); v.pop('c', None)
                if C: v['c'] = [C.get(str(i)) for i in range(m + 1)] if len(C) * 2 > m + 1 else C
                return {'v': v or None, 'n': s.n}
            def set(s, d, n, j):
                if n >= 0 and n != s.n: return False
                v = json.loads(j) or {}; C = v.get('c') or {}; C = {str(i): x for i, x in (enumerate(C) if isinstance(C, list) else C.items()) if x is not None}; s.n += 1; s.w.append(d); s.d[d] = {'c': C, 'u': v.get('u')}; return True
            def c(s, d=W): return {k: x for k, x in ((s.d.get(d) or {}).get('c') or {}).items() if x.strip()}
        def phone(cl):
            x = E.browser().new_context(viewport={'width': 390, 'height': 844}, color_scheme=th, service_workers='block'); x.clock.install(time=now); x.expose_function('__cget', cl.get); x.expose_function('__cset', cl.set); x.add_init_script('(%s)()' % WBCLOUD); return x
        def app(x, op=True, week=None, local=None, wait=700):
            if local: x.add_init_script("(o=>{if(!localStorage.__seeded){localStorage.__seeded=1;Object.keys(o).forEach(k=>localStorage.setItem(k,JSON.stringify(o[k])))}})(%s)" % json.dumps(local))
            pg = E.app(theme=th, ctx=x); PG.append(pg); pg.evaluate("()=>{window.confirm=()=>true;window.__AL=[];window.alert=m=>__AL.push(String(m))}")
            if op: pg.evaluate("wdOpen()"); [pg.evaluate("wdNav(1)") for _ in range(week or 0)]; pg.wait_for_timeout(wait)
            return pg
        A = lambda i: '#wd_box textarea[data-i="%s"]' % i
        def key(pg, i, t, w=1200): pg.click(A(i)); pg.keyboard.press('Control+A'); pg.keyboard.type(t) if t else pg.keyboard.press('Delete'); pg.wait_for_timeout(w)
        blur = lambda *L: [p.evaluate("()=>document.activeElement.blur()") for p in L]; see = lambda pg, i: pg.evaluate("q=>(document.querySelector(q)||{}).value", A(i)); st = lambda pg: pg.evaluate("()=>document.getElementById('wd_st').textContent"); bar = lambda pg: pg.evaluate("()=>(document.getElementById('wd_bar')||{innerText:''}).innerText")
        press = lambda pg, x: pg.evaluate("x=>{const b=document.querySelector('#wd_bar button[data-x='+x+']');if(b)b.click();return !!b}", x); q = lambda pg: pg.evaluate("()=>JSON.parse(localStorage.getItem('wd_q')||'{}')"); badge = lambda pg: pg.evaluate("()=>{const o=document.getElementById('moreSheet');if(o)o.remove();openMore('teacher');const e=document.querySelector('#moreSheet [onclick=\"wdOpen()\"]'),z=getComputedStyle(e,'::after'),v=e.getClientRects().length&&z.display==='block'&&z.content!=='none'?z.content:'';document.getElementById('moreSheet').remove();return v}")   # على الزر الظاهر في «المزيد»
        def close(x, *L): [p.evaluate("()=>{window.__DEAD=1}") for p in L]; [p.close() for p in L]; x.set_offline(False)
        TX = {'0': 'نص 0', '1': 'نص 1', '2': 'نص 2', '5': 'نص 5'}; base = lambda **k: {'c': dict(TX, **k), 'u': 1000}
        # 1) العيب الأول: كتابة دون إنترنت، ثم إغلاق، ثم فتح التطبيق وحده
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); pg = app(x); x.set_offline(True); pg.wait_for_timeout(200); key(pg, 0, 'كُتب دون إنترنت'); key(pg, 6, 'جديد'); t = bar(pg); b = badge(pg)
        c('دون إنترنت: علامة واضحة فيها عدد ما لم يُرسل، وفي زر اللوحة أيضًا', 'لم تُرسل: 2' in t and '13 ديسمبر' in t and '2' in b and cl.c() == TX, [t, b]); close(x, pg)
        pg = app(x, op=False); pg.wait_for_timeout(2500); c('فتح التطبيق والإنترنت موجود، دون فتح اللوحة ولا تعديل خانة: وصل كله', cl.c() == dict(TX, **{'0': 'كُتب دون إنترنت', '6': 'جديد'}), cl.c()); c('... واختفت العلامة بعد الوصول', badge(pg) == '' and q(pg) == {}, [badge(pg), q(pg)]); x.close()
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); pg = app(x); x.set_offline(True); pg.wait_for_timeout(200); key(pg, 0, 'يعود الإنترنت'); blur(pg); x.set_offline(False); pg.wait_for_timeout(1500); c('عاد الإنترنت واللوحة مفتوحة: وصل وحده، وظهر «حُفظ» واختفت العلامة', cl.c()['0'] == 'يعود الإنترنت' and 'حُفظ' in st(pg) and bar(pg) == '', [cl.c(), st(pg), bar(pg)])
        pg.evaluate("()=>{__MODE='lost'}"); key(pg, 1, 'وصل بلا تأكيد', 5500); t = bar(pg); c('السحابة لم تؤكد: العلامة باقية ولا يُقال «حُفظ»', '1' in t and 'لم تُرسل بعد' in t and 'حُفظ' not in st(pg), [t, st(pg)]); key(pg, 1, 'تعديل بعده'); blur(pg); close(x, pg); pg = app(x); pg.wait_for_timeout(1500); c('... ثم كُتب غيره وأُغلق: يصل الأخير بلا تعارض كاذب', cl.c()['1'] == 'تعديل بعده' and 'مختلفان' not in bar(pg) and q(pg) == {}, [cl.c(), bar(pg)]); x.close()
        # 2) المحفوظ الآن في الهاتف (صيغة 151.321)
        cl = Cloud(); x = phone(cl); pg = app(x, op=False, local={'wd_' + W: {'c': {'0': 'في الهاتف وحده', '3': 'ثان'}, 'u': 5000}, 'wd_2026-12-06': {'c': {'2': 'أسبوع سابق'}, 'u': 4000}}); pg.wait_for_timeout(2500); c('نص قديم في الهاتف وحده (العيب المسجّل): يصل بفتح التطبيق، والأسبوع السابق أيضًا', cl.c() == {'0': 'في الهاتف وحده', '3': 'ثان'} and cl.c('2026-12-06') == {'2': 'أسبوع سابق'}, cl.d); x.close()
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); pg = app(x, local={'wd_' + W: {'c': TX, 'u': 1000}}); pg.wait_for_timeout(800); c('نسخة الهاتف مطابقة للسحابة: لا كتابة ولا علامة ولا سؤال', cl.w == [] and bar(pg) == '' and q(pg) == {}, [cl.w, bar(pg)]); x.close()
        cl = Cloud(); cl.d[W] = base(**{'8': 'في السحابة وحدها'}); x = phone(cl); pg = app(x, local={'wd_' + W: {'c': {'0': 'نص الهاتف الأحدث', '1': 'نص 1', '9': 'في الهاتف وحده'}, 'u': 9000}}); pg.wait_for_timeout(1200); t = bar(pg); c('نسخة الهاتف أحدث: ما ينقص السحابة يُرسل، وما فيها وحدها يبقى', cl.c() == dict(TX, **{'8': 'في السحابة وحدها', '9': 'في الهاتف وحده'}), cl.c()); c('... والخانة المختلفة يظهر فيها النصان للاختيار', 'مختلفان (1)' in t and 'نص الهاتف الأحدث' in t and 'نص 0' in t, t); x.close()
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); pg = app(x, local={'wd_' + W: {'c': {'0': 'نص هاتف أقدم', '7': 'غائب عن السحابة'}, 'u': 500}}); pg.wait_for_timeout(1200); t = bar(pg); c('نسخة الهاتف أقدم من السحابة: لا تُمحى بصمت، بل تُعرض', cl.c() == TX and 'مختلفان (2)' in t and 'نص هاتف أقدم' in t and 'غائب عن السحابة' in t, [t, cl.c()]); x.close()
        # 3) العيب الثاني: جهازان
        cl = Cloud(); cl.d[W] = base(); x, y = phone(cl), phone(cl); a = app(x); b = app(y); key(a, 0, 'من الهاتف'); key(b, 5, 'من الحاسوب'); c('جهازان يفتحان الأسبوع نفسه، وكل واحد يكتب في خانة: تبقى الاثنتان', cl.c() == dict(TX, **{'0': 'من الهاتف', '5': 'من الحاسوب'}), cl.c()); c('... ويظهر في الثاني نص الأول', see(b, 0) == 'من الهاتف', see(b, 0))
        a.evaluate("()=>{window.__RACE={'8':'وصل في اللحظة نفسها','2':'نص الآخر في الخانة نفسها'}}"); key(a, 2, 'نصي', 900); blur(a); a.wait_for_timeout(700); t = bar(a); c('جهاز آخر حفظ بين القراءة والكتابة: خانته تبقى', cl.c().get('8') == 'وصل في اللحظة نفسها', cl.c()); c('... وإن كانت الخانة نفسها: لا يُمحى نص أي منهما', cl.c()['2'] == 'نص الآخر في الخانة نفسها' and 'مختلفان (1)' in t and 'نصي' in t and 'نص الآخر' in t, [cl.c(), t]); x.close(); y.close()
        # 4) الخانة نفسها، وأحدهما دون إنترنت
        cl = Cloud(); cl.d[W] = base(); x, y = phone(cl), phone(cl); a = app(x); b = app(y); x.set_offline(True); a.wait_for_timeout(200); key(a, 0, 'نص الهاتف'); key(a, 1, 'نص ثان للهاتف'); blur(a); key(b, 0, 'نص الحاسوب'); key(b, 1, 'ثان للحاسوب'); x.set_offline(False); a.wait_for_timeout(1500); t = bar(a)
        c('الخانة نفسها في جهازين: لا يُمحى شيء، ويظهر النصان واسم الخانة وأسبوعها', cl.c()['0'] == 'نص الحاسوب' and 'مختلفان (2)' in t and all(z in t for z in ('نص الهاتف', 'نص الحاسوب', 'النص المنطوق', 'أسبوع 13 ديسمبر')), [cl.c(), t]); c('... واللوحة تعرض نص السحابة إلى أن أختار', see(a, 0) == 'نص الحاسوب' and see(a, 1) == 'ثان للحاسوب', [see(a, 0), see(a, 1)])
        close(x, a); a = app(x); a.wait_for_timeout(500); c('... والنصان باقيان بعد إغلاق التطبيق وفتحه، وعلامة «اختر نصًّا» في «المزيد»', 'مختلفان (2)' in bar(a) and 'نص ثان للهاتف' in bar(a) and 'اختر' in badge(a) and '2' in badge(a), [bar(a), badge(a)]); press(a, 'other'); a.wait_for_timeout(900); t = bar(a); c('«ضع النص الآخر»: يصل نص الهاتف وتبقى الخانة الثانية تنتظر', cl.c()['0'] == 'نص الهاتف' and see(a, 0) == 'نص الهاتف' and 'مختلفان (1)' in t, [cl.c(), t]); press(a, 'keep'); a.wait_for_timeout(400); c('«أبقِ نص اللوحة»: يبقى نص السحابة وتختفي القائمة', cl.c()['1'] == 'ثان للحاسوب' and bar(a) == '', [cl.c(), bar(a)]); x.close(); y.close()
        cl = Cloud(); cl.d[W] = base(); x, y = phone(cl), phone(cl); a = app(x); b = app(y); key(b, 0, 'نص الحاسوب'); key(a, 0, 'أكتب الآن', 1500); s = [see(a, 0), cl.c()['0'], bar(a)]; blur(a); a.wait_for_timeout(900); c('والمؤشر في الخانة: لا يتبدل النص تحت يدي، ثم يظهر النصان حين أغادرها', s[0] == 'أكتب الآن' and s[1] == 'نص الحاسوب' and 'مختلفان (1)' in bar(a) and 'أكتب الآن' in bar(a), [s, bar(a)]); x.close(); y.close()
        # 5) نافذتان في الهاتف نفسه
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); a = app(x); b = app(x); x.set_offline(True); a.wait_for_timeout(200); key(a, 0, 'الأولى', 400); key(b, 5, 'الثانية', 400); blur(a, b); s = [see(b, 0), see(a, 5), 'لم تُرسل: 2' in bar(a), 'لم تُرسل: 2' in bar(b)]; c('نافذتان دون إنترنت: نص كل واحدة يظهر في الأخرى والعدد واحد', s == ['الأولى', 'الثانية', True, True], s); close(x, a, b); p = app(x, op=False); p.wait_for_timeout(2500); c('... ويصل نص الاثنتين بعد إغلاقهما', cl.c() == dict(TX, **{'0': 'الأولى', '5': 'الثانية'}), cl.c()); x.close()
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); a = app(x); b = app(x); b.evaluate("()=>{window.__FZ=1}"); key(a, 0, 'نص النافذة الأولى'); key(b, 0, 'نص الثانية'); blur(a, b); b.wait_for_timeout(700); t = bar(b); c('الخانة نفسها من نافذة لم ترَ نص الأخرى: النصان معروضان', cl.c()['0'] == 'نص الثانية' and 'مختلفان (1)' in t and 'نص النافذة الأولى' in t, [cl.c(), t]); x.close()
        # 6) أسبوع محتواه جاهز في التطبيق، ولم يُحفظ بعد
        cl = Cloud(); x, y = phone(cl), phone(cl); a = app(x, week=3); b = app(y, week=3); pre = see(a, 0); key(a, 1, 'تعديل الهاتف'); n = len(cl.c(P)); key(b, 2, 'تعديل الحاسوب'); k = cl.c(P); c('أسبوع فيه محتوى جاهز: أول تعديل يحفظ الجاهز كله معه، وتعديل جهاز آخر لا يمحو الأول', pre == 'أحب وطني' and n > 15 and k.get('0') == pre and k.get('1') == 'تعديل الهاتف' and k.get('2') == 'تعديل الحاسوب', [pre, n, k]); a.evaluate("()=>{wdNav(1);wdNav(-1)}"); a.wait_for_timeout(500); c('... والتنقل بين الأسابيع لا يكتب شيئًا', len(cl.w) == 2, cl.w); x.close(); y.close()
        # 7) الأزرار
        cl = Cloud(); cl.d[W] = base(); x, y = phone(cl), phone(cl); a = app(x); b = app(y); x.set_offline(True); a.wait_for_timeout(200); a.evaluate("wdClear()"); a.wait_for_timeout(300); s = [see(a, i) for i in (0, 1, 2, 5)]; key(b, 0, 'كُتب أثناء المسح'); key(b, 9, 'جديد من الحاسوب'); x.set_offline(False); a.wait_for_timeout(1500); c('«امسح المحتوى» دون إنترنت: يمسح ما رأيته، ولا يمحو ما كتبه جهاز آخر بعده', s == [''] * 4 and cl.c() == {'0': 'كُتب أثناء المسح', '9': 'جديد من الحاسوب'}, [s, cl.c()])
        a.evaluate("wdSample()"); a.wait_for_timeout(1200); c('«ضع محتوى لوحتي»: يصل كله', cl.c()['0'] == 'ملاكي' and see(a, 0) == 'ملاكي' and len(cl.c()) > 15, cl.c()); a.evaluate("wdNav(-1)"); a.wait_for_timeout(500); a.evaluate("wdCopyPrev()"); a.wait_for_timeout(1200); c('«انسخ محتوى الأسبوع السابق»: يصل إلى أسبوعه، والسابق كما هو', cl.c('2026-12-20') == cl.c() and len(cl.c()) > 15, cl.c('2026-12-20'))
        h = a.evaluate("()=>{window.print=()=>{};wdPrint();return document.getElementById('dnPrintRoot').innerText}"); v = a.evaluate("d=>new Promise(r=>wdAcademic(d,(h,l)=>r(h)))", W); c('الطباعة ولوحة ملف الأستاذ فيهما المحتوى', 'ملاكي' in h and 'ملاكي' in v, h[:200]); x.close(); y.close()
        # 8) رفض، وبطء، وذاكرة ممتلئة
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); a = app(x); a.evaluate("()=>{__MODE='deny'}"); key(a, 0, 'مرفوض'); blur(a); a.wait_for_timeout(600); t = bar(a); c('السحابة ترفض: رسالة وزر، والنص باقٍ', 'لم تقبل السحابة' in t and 'أعد المحاولة' in t and see(a, 0) == 'مرفوض' and 'في هاتفك فقط' in st(a), [t, st(a)]); a.evaluate("()=>{__MODE=''}"); press(a, 're'); a.wait_for_timeout(900); c('... «أعد المحاولة» يوصله', cl.c()['0'] == 'مرفوض' and bar(a) == '', [cl.c(), bar(a)]); x.close()
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); a = app(x, op=False); a.evaluate("()=>{__MODE='hang';wdOpen()}"); a.wait_for_timeout(500); s = [a.is_disabled(A(0)), bar(a)]; a.wait_for_timeout(8300); s += [a.is_disabled(A(0)), bar(a)]; key(a, 3, 'كُتب قبل الوصول'); a.evaluate("()=>{__MODE=''}"); press(a, 're'); a.wait_for_timeout(1200); blur(a); a.wait_for_timeout(500); c('السحابة بطيئة ولا نسخة في الهاتف: الكتابة موقوفة 8 ثوان ثم تُفتح مع رسالة', s[0] and 'جارٍ جلب' in s[1] and not s[2] and 'لم يصل هذا الأسبوع' in s[3], s); c('... ولا يُمحى ما في السحابة', cl.c() == dict(TX, **{'3': 'كُتب قبل الوصول'}) and see(a, 0) == 'نص 0', cl.c()); x.close()
        cl = Cloud(); cl.d[W] = base(); x = phone(cl); a = app(x); x.set_offline(True); a.wait_for_timeout(200); a.evaluate("()=>{const S=Storage.prototype.setItem;Storage.prototype.setItem=function(k){if(/^wd_/.test(k))throw new Error('quota');return S.apply(this,arguments)}}"); key(a, 0, 'أول', 300); key(a, 1, 'ثان', 300); blur(a); t = bar(a); x.set_offline(False); a.wait_for_timeout(1500); c('ذاكرة الهاتف ممتلئة: تنبيه، والنصان يصلان حين يعود الإنترنت', 'ممتلئة' in t and cl.c() == dict(TX, **{'0': 'أول', '1': 'ثان'}), [t, cl.c()]); x.close()
        # 9) الشكل
        cl = Cloud(); cl.d[W] = base(); x, y = phone(cl), phone(cl); a = app(x); b = app(y); x.set_offline(True); a.wait_for_timeout(200); key(a, 0, 'نص طويل ' * 12, 300); blur(a); key(b, 0, 'غيره'); x.set_offline(False); a.wait_for_timeout(1500); x.set_offline(True); key(a, 1, 'ينتظر', 300)
        z = a.evaluate("""()=>{const L=s=>{const v=s.match(/[\\d.]+/g).map(Number).slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:Math.pow((x+.055)/1.055,2.4)});return .2126*v[0]+.7152*v[1]+.0722*v[2]},R=(e,b)=>{const p=L(getComputedStyle(e).color),q=L(getComputedStyle(b).backgroundColor);return (Math.max(p,q)+.05)/(Math.min(p,q)+.05)};return [...document.querySelectorAll('#wd_bar .dnb')].map(e=>[+R(e,e).toFixed(1),+R(e.querySelector('b'),e).toFixed(1)])}"""); o = []
        for w in (320, 360, 412): a.set_viewport_size({'width': w, 'height': 780}); a.wait_for_timeout(100); o.append(a.evaluate("()=>[...document.querySelectorAll('#wd_bar .dnb,#wd_bar button')].filter(e=>e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().right>innerWidth||e.getBoundingClientRect().left<0).length"))
        c('العلامة والقائمة مقروءتان (تباين 7 فأكثر) وداخل الشاشة بعرض 320 إلى 412', len(z) == 2 and all(v >= 7 for r in z for v in r) and o == [0, 0, 0], [z, o]); x.close(); y.close()
        e = [m for p in PG for m in p.errs]; c('لا أخطاء في كل الصفحات', not e, e[:3])

TESTS = [('الصياغة', t_syntax), ('الأمان', t_security), ('كيف أقدّم الدرس', t_how), ('الشاشات', t_screens), ('رموز QR والصفحة العامة', t_qr), ('العمل بلا إنترنت (sw.js)', t_sw), ('نسخة «مذكرتي» الاحتياطية', t_memo), ('من التقييم إلى النشاط', t_remedy), ('ما يكتبه غير الأستاذ', t_inject), ('المهمة الأسرية (الوضعان)', t_family), ('عدّاد الاستعمال (الوضعان)', t_usage), ('عطلة من تاريخ إلى تاريخ (الوضعان)', t_range), ('نموذج إضافة المناسبة للأستاذ وحده (الوضعان)', t_evadd), ('قائمة المناسبات (الوضعان)', t_evlist), ('سجل المشاريع (الوضعان)', t_projreg), ('زر حذف المناسبة (الوضعان)', t_evdel), ('ما يراه التلميذ والولي (الوضعان)', t_pupview), ('الجدول وعلامة التقييم (الوضعان)', t_sched), ('معاينة استيراد قائمة الصف (الوضعان)', t_roster), ('لا حفظ قبل القراءة: ملف الأستاذ ومخطط القسم (الوضعان)', t_guard), ('علامات الاختبارات خانةً خانة، ودون إنترنت (الوضعان)', t_marks), ('كتابة العلامة، و«النقطة من»، والطباعة (الوضعان)', t_marknum), ('البقاء في التحليل بعد «تقرير الإنجاز» (الوضعان)', t_rptback), ('حفظ الكراس اليومي خانةً خانة (الوضعان)', t_notebook), ('طباعة الأسبوع وملف العمل من السحابة (الوضعان)', t_printcloud), ('النسخة الاحتياطية الكاملة (الوضعان)', t_backup), ('معلومات التلميذ (الوضعان)', t_pinfo), ('إعادة حساب «تقييم التطبيق» (الوضعان)', t_appeval), ('استعادة النسخة الاحتياطية (الوضعان)', t_restore), ('ملف العمل التربوي لفترة طويلة (الوضعان)', t_visitlong), ('تحميل كل الكراس من السحابة (الوضعان)', t_allpdf), ('الاستعادة من نسخة ناقصة (الوضعان)', t_partial), ('ورقة الكراس لا تُقطع (الوضعان)', t_sheetfit), ('لا تضيع علامة: أثناء الكتابة ونافذتان (الوضعان)', t_marklive), ('الكراس بنافذتين، ونص اللوحة الأسبوعية (الوضعان)', t_nbtwo), ('صفحة التلميذ الجديدة ورمز التطبيق (الوضعان)', t_pupil3d), ('شريط المشروع، ورحلة الخط، وسطر «ابدأ هنا» (الوضعان)', t_homefix), ('دروس الحروف في رحلة الخط', t_letters), ('اللوحة الأسبوعية خانةً خانة (الوضعان)', t_weekboard)]

def main():
    a = sys.argv[1:]; root = os.path.dirname(HERE)
    if '--root' in a: i = a.index('--root'); root = os.path.abspath(a[i + 1]); del a[i:i + 2]
    pick = {int(x) for x in a} or set(range(1, len(TESTS) + 1)); E = Env(root); t0 = time.time(); res = []
    v = re.search(r'الإصدار (151\.\d+|[\d.]+)', E.index); print('اختبارات التطبيق — الإصدار %s' % (v.group(1) if v else '؟'))
    for i, (n, f) in enumerate(TESTS, 1):
        if i not in pick: continue
        print('\n%d) %s' % (i, n), flush=True); R = Report()
        try: f(E, R)
        except Exception: R.check('توقف الاختبار قبل نهايته', False, traceback.format_exc()[-600:])
        res.append((i, n, R.rows))
    E.close(); c = lambda k, L=None: sum(1 for r in (L if L is not None else [x for _, _, q in res for x in q]) if r[0] == k)
    print('\n' + '=' * 46 + '\nالملخص (%d ثانية)' % (time.time() - t0))
    for i, n, q in res: print(' %s %d) %s: %d/%d%s' % ('❌' if c('fail', q) else '✅', i, n, c('ok', q), c('ok', q) + c('fail', q), '  ⚠️ %d' % c('warn', q) if c('warn', q) else ''))
    F = c('fail'); print('\n%s المجموعات: %d/%d · الفحوص: نجح %d، فشل %d، تحذيرات %d' % ('❌' if F else '✅', sum(1 for _, _, q in res if not c('fail', q)), len(res), c('ok'), F, c('warn')))
    return 1 if F else 0

if __name__ == '__main__': sys.exit(main())
