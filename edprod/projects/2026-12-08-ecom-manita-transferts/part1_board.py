#!/usr/bin/env python3
"""Builds out/part1-board.html — a self-contained click-through board of part 1 «الإيكوم = 3 مراحل»
(same look as part1.mp4) that the owner can present live while recording.

Keys: → / Space / PageDown / click = next · ← / PageUp = back · F = fullscreen · R = replay the step.
run from the repo root:  python3 edprod/projects/2026-12-08-ecom-manita-transferts/part1_board.py
"""
import base64
import io
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
KIT = os.path.join(ROOT, "edprod", "assets", "course-kit")
OUT = os.path.join(HERE, "out")

# same silhouettes as part1.py (100 x 130 box)
from part1 import SILS, SIL_DETAIL, SIL_ORDER, QUEUE, KEEP_SLOTS, FEED, ARRIVE  # noqa: E402


def b64(path):
    with open(path, "rb") as fh:
        return base64.b64encode(fh.read()).decode()


def bg_jpeg():
    buf = io.BytesIO()
    Image.open(os.path.join(KIT, "background", "master-eclairs-1920x1080.png")).convert("RGB").save(buf, "JPEG", quality=93)
    return base64.b64encode(buf.getvalue()).decode()


def card_svg(i):
    kind = SIL_ORDER[i % 8]
    pts = " ".join(f"{22 + x * 0.76:.1f},{14 + y * 0.76:.1f}" for x, y in SILS[kind])
    det = "".join(f'<polyline points="{" ".join(f"{22 + x * 0.76:.1f},{14 + y * 0.76:.1f}" for x, y in seg)}" '
                  f'fill="none" stroke="#070d15" stroke-width="2" stroke-opacity=".8"/>' for seg in SIL_DETAIL.get(kind, []))
    dot = '<circle cx="103" cy="17" r="5" fill="#FF7814"/>' if i % 3 == 0 else ""
    return (f'<svg viewBox="0 0 120 156" width="120" height="156"><polygon points="{pts}" fill="#F6F2EA"/>{det}'
            f'<rect x="16" y="124" width="70" height="6" rx="3" fill="#B0B6BE" fill-opacity=".6"/>'
            f'<rect x="16" y="137" width="42" height="5" rx="3" fill="#B0B6BE" fill-opacity=".35"/>{dot}</svg>')


ARROW = ('<svg class="arr" viewBox="0 0 46 30" width="34" height="22"><polygon points="0,15 18,1 18,10 46,10 46,20 18,20 18,29" '
         'fill="#28D7FF"/></svg>')
CHECK = ('<svg class="chk" viewBox="0 0 36 36" width="36" height="36"><circle cx="18" cy="18" r="17" fill="#2BD96B"/>'
         '<polyline points="10.5,19 16,24 26,13" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" '
         'stroke-linejoin="round"/></svg>')
GLOBE = ('<svg viewBox="-170 -170 340 340" width="{s}" height="{s}"><circle r="165" fill="#081622" fill-opacity=".6" '
         'stroke="#28D7FF" stroke-width="2"/>'
         + "".join(f'<path d="M{-165 * c:.1f},{165 * sn:.1f} A{165 * c:.1f},{26 * c:.1f} 0 0 0 {165 * c:.1f},{165 * sn:.1f}" '
                   f'fill="none" stroke="#28D7FF" stroke-opacity=".45"/>'
                   for c, sn in [(0.5, -0.866), (0.866, -0.5), (1, 0), (0.866, 0.5), (0.5, 0.866)])
         + '<line x1="0" y1="-165" x2="0" y2="165" stroke="#28D7FF" stroke-opacity=".45"/>'
           '<ellipse rx="82" ry="165" fill="none" stroke="#28D7FF" stroke-opacity=".45"/>'
           '<ellipse rx="143" ry="165" fill="none" stroke="#28D7FF" stroke-opacity=".45"/>'
         + "".join(f'<circle class="mk" style="animation-delay:{k * 0.6:.1f}s" cx="{x * 165:.0f}" cy="{y * 165:.0f}" r="5" '
                   f'fill="#FF7814"/>' for k, (x, y) in enumerate([(-0.45, -0.38), (0.18, -0.52), (0.52, -0.08),
                                                                     (-0.12, 0.10), (0.30, 0.42), (-0.55, 0.30)]))
         + '</svg>')
SEWING = ('<svg viewBox="0 0 166 112" width="166" height="112" fill="none" stroke-width="5" stroke-linecap="round">'
          '<rect x="8" y="92" width="144" height="14" rx="5" stroke="#F6F2EA"/><line x1="118" y1="92" x2="118" y2="30" stroke="#F6F2EA"/>'
          '<line x1="140" y1="92" x2="140" y2="30" stroke="#F6F2EA"/><rect x="26" y="18" width="120" height="24" rx="10" stroke="#F6F2EA"/>'
          '<polyline points="32,42 32,60 52,60 52,42" stroke="#F6F2EA"/><circle cx="148" cy="58" r="12" stroke="#28D7FF"/>'
          '<rect x="76" y="2" width="16" height="16" rx="3" stroke="#FF7814" stroke-width="4"/>'
          '<line class="needle" x1="42" y1="60" x2="42" y2="80" stroke="#28D7FF" stroke-width="3"/></svg>')
SWAP = ('<svg viewBox="0 0 120 90" width="120" height="90"><g class="swl"><line x1="20" y1="25" x2="115" y2="25" stroke="#FF7814" '
        'stroke-width="6"/><polygon points="0,25 21,9 21,41" fill="#FF7814"/></g><g class="swr"><line x1="5" y1="65" x2="100" y2="65" '
        'stroke="#28D7FF" stroke-width="6"/><polygon points="120,65 99,49 99,81" fill="#28D7FF"/></g></svg>')
PARCEL = ('<svg viewBox="0 0 56 50" width="56" height="50"><polygon points="2,12 14,2 54,2 42,12" fill="#3c220e" stroke="#FF7814"/>'
          '<rect x="2" y="12" width="40" height="36" fill="#26180c" stroke="#FF7814" stroke-width="3"/>'
          '<polygon points="42,12 54,2 54,36 42,48" fill="#1a1008" stroke="#FF7814"/>'
          '<line x1="20" y1="12" x2="20" y2="48" stroke="#F6F2EA" stroke-opacity=".8" stroke-width="3"/></svg>')
FLAG = ('<svg viewBox="0 0 44 64" width="44" height="64"><line x1="4" y1="2" x2="4" y2="62" stroke="#F6F2EA" stroke-width="4"/>'
        '<polygon points="6,4 40,14 6,26" fill="#28D7FF"/></svg>')


def words(s, cls="", d0=0.0, step=0.12):
    out = []
    for k, w in enumerate(s.split()):
        out.append(f'<span class="w {cls}" style="--d:{d0 + k * step:.2f}s">{w}</span>')
    return " ".join(out)


def sub3(d0, cls="sub"):
    return (f'<span class="w {cls}" style="--d:{d0:.2f}s">فاليدي</span>'
            f'<span class="w" style="--d:{d0 + .12:.2f}s">{ARROW}</span>'
            f'<span class="w {cls}" style="--d:{d0 + .24:.2f}s">الورشة</span>'
            f'<span class="w" style="--d:{d0 + .36:.2f}s">{ARROW}</span>'
            f'<span class="w {cls}" style="--d:{d0 + .48:.2f}s">نبيعو</span>')


def head(n, title, sub_html):
    return (f'<div class="head"><div class="badge w" style="--d:0s">{n}</div>'
            f'<div class="htxt"><div class="htitle">{words(title, d0=.12)}</div><div class="hsub">{sub_html}</div></div></div>')


def slide_title():
    return ('<section class="slide" data-k="0"><div class="bigtitle">'
            '<span class="w" style="--d:.2s">الإيكوم</span> <span class="w num c" style="--d:.36s">=</span> '
            '<span class="w num o" style="--d:.52s">3</span> <span class="w" style="--d:.68s">مراحل</span>'
            '</div><div class="uline"></div></section>')


def slide1():
    cards = []
    for i in range(12):
        x, y = FEED[i]
        k = ARRIVE.index(i)
        side = 1 if i < 6 else -1
        cards.append(f'<div class="mc feed" style="left:{x}px;top:{y}px;--sx:{side * 120}px;--d:{0.55 + k * 0.12:.2f}s">'
                     f'{card_svg(i)}</div>')
    return ('<section class="slide" data-k="1">' + head("1", "ما قبل البيع", words("منتج يحلّ مشكل ولا ترند", "sub", .6))
            + f'<div class="globe w" style="--d:.2s">{GLOBE.format(s=340)}<div class="sweep"></div></div>'
            + "".join(cards)
            + f'<div class="caption">{words("المصمّمين في العالم يلقاو الجديد", "", 2.2)}</div></section>')


def slide2():
    cards = []
    for i in range(12):
        q = QUEUE[i]
        qx = 1110 + q * 48
        d = 0.95 + q * 0.17
        gate_dx = (1010 - 60) - qx
        if q in KEEP_SLOTS:
            kx = [230, 400, 570][KEEP_SLOTS.index(q)]
            cards.append(f'<div class="mc keep" style="left:{qx}px;top:418px;z-index:{20 - q};--g:{gate_dx}px;--k:{kx - qx}px;'
                         f'--d:{d:.2f}s">{card_svg(i)}{CHECK}</div>')
        else:
            cards.append(f'<div class="mc rej" style="left:{qx}px;top:418px;z-index:{20 - q};--g:{gate_dx}px;--d:{d:.2f}s">'
                         f'{card_svg(i)}</div>')
    return ('<section class="slide" data-k="2">' + head("2", "الهدف والخطة", words("شكون يوافق الخطة؟", "sub", .6))
            + '<div class="gatelbl w" style="--d:.5s">الخطة</div><div class="gate"></div>' + "".join(cards)
            + f'<div class="target w" style="--d:3.3s">Target</div><div class="flag w" style="--d:3.65s">{FLAG}</div>'
              '<div class="track"><div class="fill"></div></div></section>')


def slide3():
    xs = [1560, 1160, 760, 360]
    labels = ["فاليدي", "الورشة", "نتفاوضو", "البيع"]
    stack = "".join(f'<div class="mini" style="left:{58 + (1 - j) * 46 - 35}px;top:{abs(1 - j) * 6}px">{card_svg(i)}</div>'
                    for j, i in enumerate([QUEUE.index(q) for q in KEEP_SLOTS]))
    icons = [f'<div class="stack">{stack}{CHECK}</div>', SEWING, SWAP,
             '<div class="conv">' + "".join(f'<div class="pc" style="animation-delay:{-j * 0.8:.1f}s">{PARCEL}</div>'
                                            for j in range(3)) + '</div>']
    nodes = "".join(f'<div class="node w" style="left:{x - 116}px;--d:{t:.2f}s"><div class="nicon">{ic}</div>'
                    f'<div class="nlbl">{lb}</div></div>'
                    for x, lb, ic, t in zip(xs, labels, icons, [.35, .85, 1.35, 1.85]))
    beams = "".join(f'<div class="beam" style="left:{xs[k + 1] + 128}px;width:{400 - 256}px;--d:{t:.2f}s">'
                    f'<div class="bh">{ARROW}</div></div>' for k, t in enumerate([.65, 1.15, 1.65]))
    return ('<section class="slide" data-k="3">' + head("3", "البيع", sub3(.6)) + beams + nodes + '</section>')


def slide_final():
    xs = [1440, 960, 480]
    titles = ["ما قبل البيع", "الهدف والخطة", "البيع"]
    subs = [words("منتج يحلّ مشكل ولا ترند", "fsub", 0, 0), words("شكون يوافق الخطة؟", "fsub", 0, 0), sub3(0, "fsub")]
    icons = [GLOBE.format(s=136),
             f'<div class="mbar"><span class="mt">Target</span><div class="mtr"><div class="mf"></div></div>'
             f'<div class="mfl">{FLAG}</div></div>',
             f'<div class="mix">{SEWING}{PARCEL}</div>']
    cards = "".join(f'<div class="fcard w" style="left:{x - 190}px;--d:{t:.2f}s"><div class="fbadge">{k + 1}</div>'
                    f'<div class="ficon">{ic}</div><div class="ftitle">{tt}</div><div class="fs">{sb}</div></div>'
                    for k, (x, tt, sb, ic, t) in enumerate(zip(xs, titles, subs, icons, [.4, 1.0, 1.6])))
    beams = "".join(f'<div class="beam fb" style="left:{xs[k + 1] + 198}px;width:{480 - 396}px;--d:{t:.2f}s">'
                    f'<div class="bh">{ARROW}</div></div>' for k, t in enumerate([.75, 1.35]))
    return ('<section class="slide" data-k="4"><div class="fhead">'
            '<span class="w" style="--d:.05s">الإيكوم</span> <span class="w num c" style="--d:.19s">=</span> '
            '<span class="w num o" style="--d:.33s">3</span> <span class="w" style="--d:.47s">مراحل</span></div>'
            + beams + cards + '</section>')


CSS = r"""
@font-face{font-family:TajX;src:url(data:font/ttf;base64,%(tx)s)}
@font-face{font-family:TajB;src:url(data:font/ttf;base64,%(tb)s)}
@font-face{font-family:TajM;src:url(data:font/ttf;base64,%(tm)s)}
@font-face{font-family:Arch;src:url(data:font/ttf;base64,%(ar)s);font-weight:100 900}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100%%;height:100%%;background:#000;overflow:hidden;cursor:pointer}
#stage{position:absolute;left:50%%;top:50%%;width:1920px;height:1080px;transform-origin:0 0;
  background:url(data:image/jpeg;base64,%(bg)s) center/cover;direction:rtl;color:#F6F2EA}
.slide{position:absolute;inset:0;opacity:0;transition:opacity .3s ease-out;pointer-events:none}
.slide.on{opacity:1}
.w{display:inline-block;opacity:0;transform:translateY(12px)}
.on .w{animation:rise .3s cubic-bezier(.2,.7,.3,1) var(--d,0s) forwards}
@keyframes rise{to{opacity:1;transform:none}}
.num{font-family:Arch;font-weight:800}.c{color:#28D7FF}.o{color:#FF7814}
.bigtitle{position:absolute;top:455px;width:100%%;text-align:center;font:120px TajX;direction:rtl}
.uline{position:absolute;left:700px;top:637px;width:520px;height:5px;border-radius:3px;background:#7fe7ff;
  box-shadow:0 0 18px 4px rgba(40,215,255,.55);transform:scaleX(0);transform-origin:right}
.on .uline{animation:grow .6s ease-in-out 1.1s forwards}
@keyframes grow{to{transform:none}}
.head{position:absolute;right:140px;top:204px;display:flex;gap:30px;align-items:flex-start}
.badge{width:84px;height:84px;border:2px solid #28D7FF;border-radius:18px;background:rgba(7,13,21,.88);
  box-shadow:0 0 22px rgba(40,215,255,.35);font:700 46px Arch;color:#28D7FF;display:flex;align-items:center;justify-content:center}
.htitle{font:72px TajX;line-height:86px}
.hsub{font:40px TajM;color:#B0B6BE;margin-top:2px;display:flex;align-items:center;gap:12px}
.hsub .w{margin-left:0}
.arr{display:block}
.mc{position:absolute;width:120px;height:156px;border:2px solid #28D7FF;border-radius:14px;background:rgba(7,13,21,.92);
  box-shadow:0 0 16px rgba(40,215,255,.25)}
.mc svg{position:absolute;inset:-2px}
.feed{opacity:0;transform:translateX(var(--sx))}
.on .feed{animation:feedin .55s cubic-bezier(.2,.7,.3,1) var(--d) forwards}
@keyframes feedin{to{opacity:1;transform:none}}
.globe{position:absolute;left:790px;top:435px;width:340px;height:340px;filter:drop-shadow(0 0 14px rgba(40,215,255,.35))}
.globe svg{position:absolute;inset:0}
.sweep{position:absolute;inset:5px;border-radius:50%%;background:conic-gradient(from 0deg,rgba(40,215,255,.38),rgba(40,215,255,0) 90deg,transparent 360deg);
  animation:spin 3.9s linear infinite;transform:scaleX(-1)}
@keyframes spin{from{transform:rotate(0)}to{transform:rotate(-360deg)}}
.mk{animation:blink 3.6s ease-in-out infinite}@keyframes blink{0%%,100%%{opacity:.4}15%%{opacity:1}}
.caption{position:absolute;top:812px;width:100%%;text-align:center;font:34px TajM;color:#B0B6BE}
.gate{position:absolute;left:925px;top:380px;width:170px;height:232px;border:2px solid #28D7FF;border-radius:22px;z-index:40;
  box-shadow:0 0 26px rgba(40,215,255,.5),inset 0 0 16px rgba(40,215,255,.2);opacity:0}
.on .gate{animation:rise .4s ease-out .45s forwards}
.gatelbl{position:absolute;left:925px;width:170px;top:338px;text-align:center;font:34px TajB;color:#28D7FF}
.on .rej{animation:toGate .34s ease-in-out var(--d) forwards,drop .28s ease-out calc(var(--d) + .34s) forwards}
.on .keep{animation:toGate .34s ease-in-out var(--d) forwards,toKeep .5s cubic-bezier(.2,.7,.3,1) calc(var(--d) + .46s) forwards,
  orange .2s ease-out calc(var(--d) + .34s) forwards}
@keyframes toGate{to{transform:translateX(var(--g))}}
@keyframes drop{from{transform:translateX(var(--g))}to{transform:translate(var(--g),60px);opacity:0}}
@keyframes toKeep{from{transform:translateX(var(--g))}to{transform:translateX(var(--k))}}
@keyframes orange{to{border-color:#FF7814;box-shadow:0 0 22px rgba(255,120,20,.5)}}
.chk{position:absolute;left:-14px;top:-14px;opacity:0}
.on .keep .chk{animation:rise .3s ease-out calc(var(--d) + .64s) forwards}
.target{position:absolute;right:260px;top:712px;font:700 46px Arch;color:#FF7814;direction:ltr}
.flag{position:absolute;left:254px;top:716px}
.track{position:absolute;left:260px;top:774px;width:1400px;height:16px;border-radius:8px;background:rgba(255,255,255,.13);
  transform:scaleX(0);transform-origin:right}
.on .track{animation:grow .45s ease-in-out 3.4s forwards}
.fill{position:absolute;right:0;top:0;height:100%%;width:0;border-radius:8px;background:#FF7814;box-shadow:0 0 18px rgba(255,120,20,.55)}
.on .fill{animation:fill 0.9s ease-in-out 3.8s forwards}
@keyframes fill{to{width:62%%}}
.node{position:absolute;top:493px;width:232px;height:214px;border:2px solid #28D7FF;border-radius:18px;background:rgba(7,13,21,.88);
  box-shadow:0 0 22px rgba(40,215,255,.3)}
.nicon{position:absolute;left:0;right:0;top:20px;height:120px;display:flex;align-items:center;justify-content:center}
.nlbl{position:absolute;bottom:18px;width:100%%;text-align:center;font:36px TajB}
.stack{position:relative;width:186px;height:110px}
.mini{position:absolute;width:70px;height:91px;border:1px solid #28D7FF;border-radius:9px;background:#070d15;overflow:hidden}
.mini svg{width:70px;height:91px}
.stack .chk{left:auto;right:6px;top:-18px;opacity:1}
.needle{animation:bob .35s ease-in-out infinite alternate}@keyframes bob{to{transform:translateY(4px)}}
.swl{animation:sl 2.8s ease-in-out infinite alternate}.swr{animation:sr 2.8s ease-in-out infinite alternate}
@keyframes sl{from{transform:translateX(6px)}to{transform:translateX(-6px)}}@keyframes sr{from{transform:translateX(-6px)}to{transform:translateX(6px)}}
.conv{position:relative;width:200px;height:60px}
.pc{position:absolute;top:5px;left:134px;animation:conv 2.4s linear infinite}
@keyframes conv{0%%{transform:translateX(0);opacity:0}20%%{opacity:1}75%%{opacity:1}100%%{transform:translateX(-130px);opacity:0}}
.beam{position:absolute;top:597px;height:6px}
.beam::before{content:"";position:absolute;inset:0;border-radius:3px;background:#8de9ff;box-shadow:0 0 14px 3px rgba(40,215,255,.55);
  transform:scaleX(0);transform-origin:right}
.on .beam::before{animation:grow .35s ease-in-out var(--d) forwards}
.bh{position:absolute;left:50%%;top:-8px;margin-left:-17px;opacity:0;filter:drop-shadow(0 0 6px rgba(40,215,255,.8))}
.on .bh{animation:rise .25s ease-out calc(var(--d) + .25s) forwards}
.fhead{position:absolute;top:222px;width:100%%;text-align:center;font:72px TajX}
.fcard{position:absolute;top:425px;width:380px;height:330px;border:2px solid #28D7FF;border-radius:18px;background:rgba(7,13,21,.92);
  box-shadow:0 0 26px rgba(40,215,255,.35)}
.fbadge{position:absolute;right:20px;top:20px;width:60px;height:60px;border:2px solid #28D7FF;border-radius:14px;
  font:700 34px Arch;color:#28D7FF;display:flex;align-items:center;justify-content:center;box-shadow:0 0 14px rgba(40,215,255,.3)}
.ficon{position:absolute;left:0;right:0;top:42px;height:136px;display:flex;align-items:center;justify-content:center}
.ftitle{position:absolute;top:186px;width:100%%;text-align:center;font:48px TajX}
.fs{position:absolute;top:258px;width:100%%;display:flex;justify-content:center;align-items:center;gap:8px;font:27px TajM;color:#B0B6BE}
.fs .w{opacity:1;transform:none;animation:none!important}.fs .arr{width:26px;height:17px}
.mbar{position:relative;width:250px;height:80px;direction:ltr}
.mt{position:absolute;right:0;top:8px;font:700 26px Arch;color:#FF7814}
.mtr{position:absolute;left:5px;right:0;top:50px;height:12px;border-radius:6px;background:rgba(255,255,255,.14)}
.mf{position:absolute;right:0;top:0;height:100%%;width:62%%;border-radius:6px;background:#FF7814}
.mfl{position:absolute;left:0;top:4px;transform:scale(.6);transform-origin:0 0}
.mix{display:flex;align-items:center;gap:6px;direction:ltr}.mix svg:first-child{width:92px;height:62px}
.fb{top:587px}
#hint{position:fixed;left:12px;bottom:8px;font:13px sans-serif;color:#555;direction:ltr}
"""

JS = r"""
const S=[...document.querySelectorAll('.slide')];let i=0;
function show(n,replay){i=Math.max(0,Math.min(S.length-1,n));S.forEach((s,k)=>{s.classList.remove('on');
  if(k===i){void s.offsetWidth;s.classList.add('on')}});document.getElementById('hint').textContent=(i+1)+' / '+S.length+'  ·  → / click next · ← back · F fullscreen · R replay'}
function fit(){const st=document.getElementById('stage');const k=Math.min(innerWidth/1920,innerHeight/1080);
  st.style.transformOrigin='center';st.style.transform=`translate(-50%,-50%) scale(${k})`}
addEventListener('resize',fit);fit();
addEventListener('keydown',e=>{if(['ArrowRight','ArrowDown',' ','PageDown','Enter'].includes(e.key)){e.preventDefault();show(i+1)}
  else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(e.key)){e.preventDefault();show(i-1)}
  else if(e.key==='f'||e.key==='F'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()}
  else if(e.key==='r'||e.key==='R'){show(i)}});
addEventListener('click',()=>show(i+1));addEventListener('contextmenu',e=>{e.preventDefault();show(i-1)});
show(parseInt(location.hash.slice(1))||0);
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    css = CSS % dict(tx=b64(os.path.join(KIT, "fonts", "Tajawal-ExtraBold.ttf")),
                     tb=b64(os.path.join(KIT, "fonts", "Tajawal-Bold.ttf")),
                     tm=b64(os.path.join(KIT, "fonts", "Tajawal-Medium.ttf")),
                     ar=b64(os.path.join(KIT, "fonts", "Archivo-VF.ttf")), bg=bg_jpeg())
    html = ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>الإيكوم = 3 مراحل · الجزء 1</title>'
            f'<style>{css}</style></head><body><div id="stage">'
            + slide_title() + slide1() + slide2() + slide3() + slide_final()
            + f'</div><div id="hint"></div><script>{JS}</script></body></html>')
    path = os.path.join(OUT, "part1-board.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(path, f"{os.path.getsize(path) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
