import hashlib, json, math, random, re
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Food Rescue", page_icon="🍲", layout="wide",
    menu_items={"Get help": None, "Report a bug": None,
                "About": "**Food Rescue** · surplus food from donors, moved by the municipal corporation, to people who need it."},
)

# ---------- animated food / recipe background (pure SVG + CSS, no assets) ----------
from urllib.parse import quote

_ICONS = {
    "tomato": '<circle r="22" fill="#e5533d"/><ellipse cx="-7" cy="-7" rx="5" ry="3" fill="#fff" opacity=".35"/><path d="M-12 -18 L0 -10 L12 -18 L6 -24 L0 -20 L-6 -24Z" fill="#4f9a4a"/>',
    "carrot": '<path d="M-8 -20 Q0 -26 8 -20 L2 28 Q0 32 -2 28Z" fill="#f08a24"/><path d="M-4 -8 h6 M-3 2 h5 M-2 12 h4" stroke="#c96a12" stroke-width="2" stroke-linecap="round"/><path d="M0 -22 Q-10 -36 -14 -34 M0 -22 L0 -40 M0 -22 Q10 -36 14 -34" stroke="#4f9a4a" stroke-width="5" fill="none" stroke-linecap="round"/>',
    "chili": '<path d="M-20 -14 Q10 -22 22 6 Q24 20 16 26 Q14 8 -4 -2 Q-14 -6 -20 -14Z" fill="#d93a2b"/><path d="M-20 -14 q-6 -6 -10 -2" stroke="#4f9a4a" stroke-width="5" fill="none" stroke-linecap="round"/>',
    "onion": '<path d="M0 -26 Q6 -16 20 -6 Q26 14 8 24 Q0 28 -8 24 Q-26 14 -20 -6 Q-6 -16 0 -26Z" fill="#c9829f"/><path d="M0 -26 Q-6 4 0 26 M-10 -14 Q-16 6 -6 24 M10 -14 Q16 6 6 24" stroke="#f6e1ec" stroke-width="2" fill="none"/>',
    "leaf": '<path d="M0 24 Q-26 0 0 -26 Q26 0 0 24Z" fill="#5aa75a"/><path d="M0 24 L0 -18" stroke="#2f7a3e" stroke-width="2"/>',
    "bowl": '<path d="M-28 0 H28 Q26 26 0 28 Q-26 26 -28 0Z" fill="#3f6fa8"/><path d="M-22 0 Q0 -22 22 0Z" fill="#fff4d6"/><rect x="-14" y="30" width="28" height="4" rx="2" fill="#3f6fa8"/><path class="st" d="M-8 -12 q-6 -8 0 -14 M6 -12 q-6 -8 0 -14" stroke="#9aa5a0" stroke-width="3" fill="none" stroke-linecap="round"/>',
    "pot": '<rect x="-26" y="-6" width="52" height="34" rx="8" fill="#4a4e55"/><rect x="-30" y="-14" width="60" height="9" rx="4" fill="#5d626b"/><rect x="-8" y="-21" width="16" height="7" rx="3" fill="#8a5a2b"/><path d="M-26 6 h-10 M26 6 h10" stroke="#4a4e55" stroke-width="5" stroke-linecap="round"/><path class="st" d="M-10 -26 q-6 -8 0 -14 M8 -26 q-6 -8 0 -14" stroke="#9aa5a0" stroke-width="3" fill="none" stroke-linecap="round"/>',
    "spoon": '<ellipse cx="0" cy="-14" rx="9" ry="13" fill="#b8bcc2"/><rect x="-3" y="-2" width="6" height="40" rx="3" fill="#8a5a2b"/>',
    "roti": '<circle r="24" fill="#e8c48a"/><circle cx="-8" cy="-6" r="3.5" fill="#b98a4a"/><circle cx="8" cy="4" r="3" fill="#b98a4a"/><circle cx="-2" cy="12" r="2.5" fill="#b98a4a"/>',
    "rice": '<path d="M-26 4 H26 Q24 28 0 30 Q-24 28 -26 4Z" fill="#e8a53a"/><path d="M-20 4 Q0 -24 20 4Z" fill="#fffdf4" stroke="#e6dcc0"/>',
}


def _g(name, x, y, s=1.0, r=0, d=0):
    return (f'<g transform="translate({x},{y}) rotate({r}) scale({s})"><g class="b" style="animation-delay:-{d}s">'
            f'{_ICONS[name]}</g></g>')


def _chip(text, x, y, w=108, r=0, d=0):
    return (f'<g transform="translate({x},{y}) rotate({r})"><g class="b" style="animation-delay:-{d}s">'
            f'<rect x="{-w//2}" y="-15" width="{w}" height="30" rx="15" fill="#fff" stroke="#f0b24a" stroke-width="1.5"/>'
            f'<text y="5" text-anchor="middle" font-family="Segoe UI,Roboto,Arial,sans-serif" font-size="14" font-weight="600" fill="#8a5a1f">{text}</text></g></g>')


_STYLE = ('<style>.b{animation:bob 7s ease-in-out infinite alternate}'
          '@keyframes bob{from{transform:translateY(-5px) rotate(-3deg)}to{transform:translateY(5px) rotate(3deg)}}'
          '.st{animation:st 3s ease-in-out infinite}@keyframes st{0%,100%{opacity:.2}50%{opacity:.9}}'
          '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>')


def _tile(size, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">{_STYLE}{body}</svg>'


def far_tile():   # small, soft ingredients
    b = "".join([
        _g("tomato", 70, 80, .6, 10, 0), _g("leaf", 220, 60, .6, -25, 2), _g("chili", 360, 110, .55, 20, 4),
        _g("onion", 90, 230, .6, -10, 1), _g("carrot", 250, 250, .55, 35, 3), _g("roti", 400, 280, .6, 0, 5),
        _g("leaf", 170, 390, .55, 40, 2), _g("tomato", 330, 410, .5, -15, 6), _g("spoon", 60, 400, .6, 30, 1),
    ])
    return _tile(480, b)


def near_tile():  # bigger icons + recipe chips
    b = "".join([
        _g("pot", 90, 100, 1.0, -6, 0), _chip("Dal Tadka", 250, 70, 112, -4, 1),
        _g("bowl", 440, 120, 1.0, 5, 2), _g("tomato", 560, 60, .9, 15, 3),
        _g("carrot", 60, 290, .95, 25, 1), _g("rice", 200, 300, 1.0, 0, 4), _chip("Veg Pulao", 350, 340, 104, 5, 2),
        _g("chili", 520, 300, .95, -20, 0), _g("onion", 110, 480, 1.0, 12, 5),
        _chip("Khichdi", 260, 470, 92, -3, 3), _g("leaf", 400, 500, .95, -30, 1), _g("pot", 540, 520, .8, 8, 6),
        _g("spoon", 40, 580, .9, -35, 2), _g("roti", 220, 590, .9, 0, 4), _chip("Poha", 430, 595, 80, 4, 0),
    ])
    return _tile(640, b)


def food_bg_css():
    far = "data:image/svg+xml;utf8," + quote(far_tile())
    near = "data:image/svg+xml;utf8," + quote(near_tile())
    return (
        "<style>"
        "@keyframes flow{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}"
        "@keyframes driftFar{to{transform:translate(480px,480px)}}"
        "@keyframes driftNear{to{transform:translate(-640px,640px)}}"
        ".stApp{isolation:isolate;background:linear-gradient(120deg,#e8f5e9,#fff8e1,#ffe9d6,#e3f4ea,#fff3cd);"
        "background-size:400% 400%;animation:flow 24s ease infinite;}"
        ".stApp::before{content:'';position:fixed;z-index:-2;pointer-events:none;top:-480px;left:-480px;"
        "width:calc(100vw + 960px);height:calc(100vh + 960px);"
        f"background:url(\"{far}\") 0 0/480px 480px repeat;opacity:.42;"
        "animation:driftFar 110s linear infinite;will-change:transform;}"
        ".stApp::after{content:'';position:fixed;z-index:-1;pointer-events:none;top:-640px;left:-640px;"
        "width:calc(100vw + 1280px);height:calc(100vh + 1280px);"
        f"background:url(\"{near}\") 0 0/640px 640px repeat;opacity:.38;"
        "animation:driftNear 80s linear infinite;will-change:transform;}"
        '[data-testid="stSidebar"]{background:rgba(255,255,255,.65);backdrop-filter:blur(6px);}'
        '[data-testid="stHeader"]{background:transparent;}'
        "@media (prefers-reduced-motion:reduce){.stApp,.stApp::before,.stApp::after{animation:none;}}"
        "</style>"
    )


# ---------- animated background ----------
st.markdown(food_bg_css(), unsafe_allow_html=True)
ss = st.session_state


def t(en, hi):
    return hi if ss.get("lang") == "hi" else en


# ---------- page polish + cooking hero animation ----------
st.markdown(
    """
    <style>
    @keyframes fadeUp { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
    .block-container { animation: fadeUp 0.7s ease both; }
    [data-testid="stMetric"] { background: rgba(255,255,255,0.6); border-radius: 14px; padding: 10px 16px; transition: transform 0.2s ease; }
    [data-testid="stMetric"]:hover { transform: translateY(-3px) scale(1.02); }
    @media (prefers-reduced-motion: reduce) { .block-container { animation: none; } }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- brand: fonts, logo, sidebar + button styling ----------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600&display=swap');
    .stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp button, .stApp input, .stApp textarea {
        font-family: 'Poppins', 'Noto Sans Devanagari', system-ui, sans-serif;
    }
    .stApp h2, .stApp h3 { font-weight: 600; color: #7a3e0a; }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, rgba(255,255,255,.80), rgba(255,243,222,.80));
        backdrop-filter: blur(8px); border-right: 1px solid rgba(232,89,12,.15); }
    .fr-side-h { font: 600 11px/1 'Poppins', sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #a86a1d; margin: 18px 0 8px; }
    .fr-side-note { font: 400 12px/1.5 'Poppins', sans-serif; color: #7a5a22; background: rgba(255,255,255,.6);
        border: 1px dashed rgba(232,89,12,.35); border-radius: 12px; padding: 10px 12px; margin-top: 22px; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: 8px; }
    [data-testid="stSidebar"] [role="radiogroup"] label { flex: 1; background: rgba(255,255,255,.78); border: 1px solid rgba(232,89,12,.18);
        border-radius: 12px; padding: 10px 14px; margin: 0; cursor: pointer; transition: all .18s ease; }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { transform: translateX(3px); border-color: #e8590c; box-shadow: 0 4px 14px rgba(232,89,12,.15); }
    [data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display: none; }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: linear-gradient(90deg, #e8590c, #f08c00);
        border-color: transparent; box-shadow: 0 6px 16px rgba(232,89,12,.30); }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #fff !important; font-weight: 600; }
    .stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] { background: linear-gradient(90deg, #e8590c, #f08c00);
        border: 0; color: #fff; border-radius: 12px; font-weight: 600; box-shadow: 0 6px 16px rgba(232,89,12,.30); }
    [data-testid="stSlider"] [role="slider"] { background: #e8590c; }
    </style>
    """,
    unsafe_allow_html=True,
)

LOGO = (
    '<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#ffb347"/><stop offset="1" stop-color="#e8590c"/></linearGradient></defs>'
    '<circle cx="32" cy="32" r="30" fill="url(#g)"/><circle cx="32" cy="32" r="29" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="2"/>'
    '<path d="M11 37h42c-1 11-9 17-21 17S12 48 11 37z" fill="#fff"/><path d="M11 37h42" stroke="#2f9e44" stroke-width="3" stroke-linecap="round"/>'
    '<path class="heart" d="M32 34C20 26 22 15 29 17c2 .6 3 2.4 3 2.4s1-1.8 3-2.4c7-2 9 9-3 17z" fill="#2f9e44" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>'
)

_FONTS = "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,800&family=Rozha+One&family=Poppins:wght@400;500&display=swap"
_COMMON = (
    "html,body{margin:0;background:transparent}"
    ".heart{transform-box:fill-box;transform-origin:center;animation:beat 1.4s ease-in-out infinite}"
    "@keyframes beat{0%,100%{transform:scale(1)}50%{transform:scale(1.16)}}"
    "@keyframes shine{to{background-position:300% 0}}"
    "@keyframes float{50%{transform:translateY(-4px)}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)

HEAD_HTML = (
    f'<link href="{_FONTS}" rel="stylesheet"><style>{_COMMON}'
    ".h{display:flex;align-items:center;gap:16px;padding:4px 2px}"
    ".h svg{width:74px;height:74px;flex:none;filter:drop-shadow(0 8px 12px rgba(232,89,12,.35));animation:float 4s ease-in-out infinite}"
    ".t{font-family:'Fraunces','Rozha One',serif;font-weight:800;font-size:clamp(34px,7vw,58px);line-height:1.08;"
    "background:linear-gradient(90deg,#e8590c,#f08c00,#2f9e44,#e8590c);background-size:300% 100%;"
    "-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;animation:shine 9s linear infinite}"
    ".hi .t{font-family:'Rozha One','Fraunces',serif;font-weight:400}"
    ".s{font-family:'Poppins',system-ui,sans-serif;color:#6b4e16;font-size:14.5px;margin-top:4px}"
    f'</style><div class="h __CLS__">{LOGO}<div><div class="t">__TITLE__</div><div class="s">__SUB__</div></div></div>'
)

BRAND_HTML = (
    f'<link href="{_FONTS}" rel="stylesheet"><style>{_COMMON}'
    ".b{display:flex;align-items:center;gap:12px;padding:4px 2px 0}"
    ".b svg{width:52px;height:52px;flex:none;filter:drop-shadow(0 4px 8px rgba(232,89,12,.35))}"
    ".n{font-family:'Fraunces','Rozha One',serif;font-weight:800;font-size:24px;line-height:1.05;"
    "background:linear-gradient(90deg,#e8590c,#f08c00);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}"
    ".t{font-family:'Poppins',sans-serif;font-size:11.5px;color:#7a5a22;margin-top:3px}"
    f'</style><div class="b">{LOGO}<div><div class="n">__TITLE__</div><div class="t">__TAG__</div></div></div>'
)

HERO = """
<style>
html, body { margin: 0; background: transparent; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
.wrap { display: flex; flex-direction: column; align-items: center; }
.scene { position: relative; width: 420px; height: 230px; transform-origin: top center; }
svg { position: absolute; left: 0; top: 0; width: 420px; height: 230px; }
.pan { transform-origin: 350px 125px; animation: tilt 2.4s ease-in-out infinite; }
@keyframes tilt { 0%, 100% { transform: rotate(0); } 18% { transform: rotate(5deg); } 36% { transform: rotate(-1deg); } 55% { transform: rotate(0); } }
.ladle { transform-origin: 245px 12px; animation: stir 1.6s ease-in-out infinite alternate; }
@keyframes stir { from { transform: rotate(-15deg); } to { transform: rotate(15deg); } }
.flame { transform-box: fill-box; transform-origin: 50% 100%; animation: flick 0.35s ease-in-out infinite alternate; }
@keyframes flick { from { transform: scaleY(0.8) scaleX(1.05); } to { transform: scaleY(1.15) scaleX(0.92); } }
.steam { fill: none; stroke: #9aa5a0; stroke-width: 4; stroke-linecap: round; opacity: 0; animation: steam 3s ease-out infinite; }
@keyframes steam { 0% { opacity: 0; transform: translateY(0); } 30% { opacity: 0.7; } 100% { opacity: 0; transform: translateY(-38px); } }
.it { position: absolute; left: var(--x); top: 96px; font-size: 24px; line-height: 1; opacity: 0; animation: toss 2.4s infinite; animation-delay: var(--d); }
.dot { width: 9px; height: 9px; border-radius: 50%; background: #f2b632; font-size: 0; }
.grain { width: 10px; height: 5px; border-radius: 50%; background: #fffdf4; border: 1px solid #e6dcc0; font-size: 0; }
@keyframes toss {
  0%   { opacity: 0; transform: translate(0, 8px) rotate(0); animation-timing-function: ease-out; }
  10%  { opacity: 1; }
  45%  { opacity: 1; transform: translate(var(--dx), -88px) rotate(var(--r)); animation-timing-function: ease-in; }
  90%  { opacity: 1; }
  100% { opacity: 0; transform: translate(calc(var(--dx) * 2), 8px) rotate(calc(var(--r) * 2)); }
}
.tag { margin-top: -4px; color: #5a4a1f; font-weight: 600; font-size: 15px; letter-spacing: 0.3px; text-align: center; }
@media (prefers-reduced-motion: reduce) { .pan, .ladle, .flame, .steam, .it { animation: none; } .it { opacity: 0; } }
</style>
<div class="wrap">
  <div class="scene" id="scene">
    <svg viewBox="0 0 420 230">
      <g transform="translate(0,0)"><path class="flame" d="M150 216 Q140 200 153 188 Q155 202 167 208 Q165 216 150 216Z" fill="#ff8a1f"/></g>
      <g transform="translate(40,0)"><path class="flame" d="M150 216 Q140 200 153 188 Q155 202 167 208 Q165 216 150 216Z" fill="#ff6a1a" style="animation-delay:-0.1s"/></g>
      <g transform="translate(80,0)"><path class="flame" d="M150 216 Q140 200 153 188 Q155 202 167 208 Q165 216 150 216Z" fill="#ff8a1f" style="animation-delay:-0.2s"/></g>
      <g transform="translate(120,0)"><path class="flame" d="M150 216 Q140 200 153 188 Q155 202 167 208 Q165 216 150 216Z" fill="#ff6a1a" style="animation-delay:-0.05s"/></g>
      <g class="pan">
        <rect x="348" y="117" width="62" height="9" rx="4" fill="#8a5a2b"/>
        <rect x="52" y="116" width="24" height="8" rx="4" fill="#35383d"/>
        <path d="M70 122 C86 205 334 205 350 122 Z" fill="#35383d"/>
        <path d="M100 150 C124 188 296 188 320 150" stroke="#4a4e55" stroke-width="3" fill="none"/>
        <ellipse cx="210" cy="122" rx="140" ry="13" fill="#4a4e55"/>
        <ellipse cx="210" cy="123" rx="128" ry="10" fill="#e8b23a"/>
        <ellipse cx="160" cy="124" rx="6" ry="2.5" fill="#fffdf4"/><ellipse cx="190" cy="127" rx="6" ry="2.5" fill="#fffdf4"/>
        <ellipse cx="236" cy="125" rx="6" ry="2.5" fill="#fffdf4"/><ellipse cx="266" cy="123" rx="6" ry="2.5" fill="#fffdf4"/>
        <ellipse cx="215" cy="119" rx="6" ry="2.5" fill="#fffdf4"/>
      </g>
      <g transform="translate(0,0)"><path class="steam" d="M130 104 q-8 -12 0 -22 q8 -10 0 -20" style="animation-delay:0s"/></g>
      <g transform="translate(40,0)"><path class="steam" d="M130 104 q-8 -12 0 -22 q8 -10 0 -20" style="animation-delay:-1s"/></g>
      <g transform="translate(130,0)"><path class="steam" d="M130 104 q-8 -12 0 -22 q8 -10 0 -20" style="animation-delay:-2s"/></g>
      <g transform="translate(170,0)"><path class="steam" d="M130 104 q-8 -12 0 -22 q8 -10 0 -20" style="animation-delay:-1.5s"/></g>
      <g class="ladle">
        <line x1="245" y1="12" x2="206" y2="118" stroke="#8a5a2b" stroke-width="7" stroke-linecap="round"/>
        <circle cx="245" cy="12" r="6" fill="#8a5a2b"/>
        <ellipse cx="204" cy="121" rx="15" ry="9" fill="#b8bcc2"/>
      </g>
    </svg>
    <div class="it" style="--x:150px;--d:0s;--dx:-24px;--r:-200deg">🍚</div>
    <div class="it" style="--x:185px;--d:0.35s;--dx:18px;--r:160deg">🥕</div>
    <div class="it" style="--x:215px;--d:0.7s;--dx:-14px;--r:-240deg">🌶️</div>
    <div class="it" style="--x:245px;--d:1.05s;--dx:26px;--r:200deg">🍅</div>
    <div class="it" style="--x:170px;--d:1.4s;--dx:20px;--r:-180deg">🧅</div>
    <div class="it dot" style="--x:200px;--d:0.15s;--dx:-18px;--r:0deg">.</div>
    <div class="it dot" style="--x:230px;--d:0.5s;--dx:16px;--r:0deg">.</div>
    <div class="it dot" style="--x:175px;--d:0.9s;--dx:-10px;--r:0deg">.</div>
    <div class="it dot" style="--x:255px;--d:1.25s;--dx:-22px;--r:0deg">.</div>
    <div class="it grain" style="--x:160px;--d:0.25s;--dx:22px;--r:300deg">.</div>
    <div class="it grain" style="--x:195px;--d:0.6s;--dx:-20px;--r:-280deg">.</div>
    <div class="it grain" style="--x:225px;--d:0.95s;--dx:14px;--r:320deg">.</div>
    <div class="it grain" style="--x:260px;--d:1.3s;--dx:-16px;--r:-300deg">.</div>
    <div class="it grain" style="--x:180px;--d:1.7s;--dx:18px;--r:260deg">.</div>
  </div>
  <div class="tag">__TAG__</div>
</div>
<script>
  const sc = document.getElementById("scene");
  const k = Math.min(1, (window.innerWidth - 10) / 420);
  sc.style.transform = "scale(" + k + ")";
  sc.style.marginBottom = (230 * (k - 1)) + "px";
</script>
"""

# ---------- demo data (fictional city; replace with your own) ----------
AREAS = {  # name: (hindi, lat, lon)
    "Old Market": ("पुराना बाज़ार", 28.6562, 77.2310),
    "Railway Station": ("रेलवे स्टेशन", 28.6420, 77.2190),
    "Civil Lines": ("सिविल लाइन्स", 28.6800, 77.2250),
    "North Colony": ("उत्तर कॉलोनी", 28.7000, 77.2000),
    "Riverside": ("रिवरसाइड", 28.6300, 77.2500),
}
DEPOT = (28.6600, 77.2300)
FOODS = {  # safe hours, hindi
    "Cooked meals": (4, "पका हुआ खाना"),
    "Bakery items": (12, "बेकरी का सामान"),
    "Fruits & veg": (24, "फल और सब्ज़ियाँ"),
    "Packaged food": (72, "पैक्ड खाना"),
}
STORAGE = {  # multiplier on the base safe window, hindi
    "Room temperature": (1.0, "कमरे के तापमान पर"),
    "Kept hot (above 60°C)": (1.5, "गरम रखा है (60°C से ऊपर)"),
    "Refrigerated": (6.0, "फ्रिज में"),
}
STATUS = {"Available": "उपलब्ध", "Assigned": "असाइन", "Delivered": "पहुँचा दिया"}

ss.setdefault("lang", "en")
ss.setdefault("route", None)
ss.setdefault("recipients", [
    {"name": "Asha Night Shelter", "area": "Railway Station", "people": 60},
    {"name": "Riverside Community Kitchen", "area": "Riverside", "people": 40},
    {"name": "Anand Basti", "area": "North Colony", "people": 80},
])
ss.setdefault("donations", [
    {"id": 1, "donor": "Hotel Saffron", "food": "Cooked meals", "qty": 40, "area": "Civil Lines", "hours": 1.0, "status": "Available", "to": ""},
    {"id": 2, "donor": "Sharma Wedding Hall", "food": "Cooked meals", "qty": 120, "area": "Old Market", "hours": 2.0, "status": "Available", "to": ""},
    {"id": 3, "donor": "City Bakery", "food": "Bakery items", "qty": 30, "area": "Railway Station", "hours": 5.0, "status": "Delivered", "to": "Asha Night Shelter"},
])


def label(area):
    return AREAS[area][0] if ss.lang == "hi" else area


def coord(area):
    return AREAS[area][1], AREAS[area][2]


def km(a, b):
    p = math.pi / 180
    h = 0.5 - math.cos((b[0] - a[0]) * p) / 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * (1 - math.cos((b[1] - a[1]) * p)) / 2
    return 12742 * math.asin(math.sqrt(h))


# ---------- AI feature 1: food safety check (Gemini, with offline fallback) ----------
def gemini_check(data, mime, food):
    """Ask Gemini to rate visual freshness. Returns dict or None (no key / error)."""
    try:
        key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=key)
        prompt = (
            f"You help a food-donation app. The donor says this is: {food}. Look at the photo. "
            'Reply ONLY with JSON: {"is_food": true or false, "category": one of '
            '"Cooked meals", "Bakery items" (cakes, bread, sweets, pastries), "Fruits & veg", "Packaged food", '
            '"freshness": integer 0-100 (visual freshness: mould, discolouration, dryness, spoilage signs), '
            '"note": "one short sentence"}. This is only a visual estimate.'
        )
        part = types.Part.from_bytes(data=data, mime_type=mime)
        try:
            first = st.secrets["GEMINI_MODEL"]
        except Exception:
            first = "gemini-3.5-flash"
        for model in [first, "gemini-2.5-flash"]:
            try:
                r = client.models.generate_content(model=model, contents=[part, prompt])
                txt = re.sub(r"```(?:json)?", "", r.text or "")
                out = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
                fresh = max(0, min(100, int(out["freshness"])))
                if not out.get("is_food", True):
                    fresh = 0
                cat = out.get("category")
                return {"fresh": fresh, "note": str(out.get("note", ""))[:200], "cat": cat if cat in FOODS else food}
            except Exception:
                continue
    except Exception:
        pass
    return None


def safety(food, hours, photo, storage="Room temperature"):
    fresh, note, src, cat = 100, "", "demo", food
    if photo:
        cache = ss.setdefault("ai_cache", {})
        k = hashlib.md5(photo.getvalue()).hexdigest() + food
        if k not in cache:
            with st.spinner(t("Checking photo with AI...", "AI फोटो जाँच रहा है...")):
                res = gemini_check(photo.getvalue(), photo.type or "image/jpeg", food)
            if res:
                cache[k] = res
        if k in cache:
            fresh, note, src, cat = cache[k]["fresh"], cache[k]["note"], "gemini", cache[k].get("cat", food)
        else:  # no key or error: deterministic demo score
            fresh = 70 + int(hashlib.md5(photo.getvalue()).hexdigest(), 16) % 31
    base = min(72, FOODS[cat][0] * STORAGE[storage][0])
    left = base - hours
    frac = max(0.0, min(1.0, left / base))
    score = fresh * (0.3 + 0.7 * frac) if left > 0 else 0
    verdict = "unsafe" if left <= 0 or fresh == 0 else "urgent" if score < 40 else "safe"
    return left, score, verdict, note, src, cat, base


# ---------- AI feature 2: nearest recipient + shortest route ----------
def plan():
    pend = [d for d in ss.donations if d["status"] == "Available"]
    pos, stops, total = DEPOT, [], 0.0
    while pend:
        d = min(pend, key=lambda x: km(pos, coord(x["area"])))
        pend.remove(d)
        pool = [r for r in ss.recipients if r["people"] >= d["qty"]] or ss.recipients
        r = min(pool, key=lambda x: km(coord(d["area"]), coord(x["area"])))
        dist = km(pos, coord(d["area"])) + km(coord(d["area"]), coord(r["area"]))
        total += dist
        pos = coord(r["area"])
        d["status"], d["to"] = "Assigned", r["name"]
        stops.append({"donor": d["donor"], "d_area": d["area"], "to": r["name"], "r_area": r["area"], "km": round(dist, 1)})
    return stops, round(total, 1)


# ---------- AI feature 3: next-day demand forecast ----------
def forecast():
    rnd = random.Random(7)
    days = pd.date_range(end=pd.Timestamp.today().normalize(), periods=14)
    meals = [70 + (25 if d.weekday() >= 5 else 0) + rnd.randint(-8, 8) for d in days]
    df = pd.DataFrame({"meals": meals}, index=days)
    tomorrow = days[-1] + pd.Timedelta(days=1)
    same_day = df[df.index.weekday == tomorrow.weekday()].meals.mean()
    pred = round(0.6 * same_day + 0.4 * df.meals[-7:].mean())
    return df, tomorrow, pred


def gemini_text(prompt):
    try:
        key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=key)
        try:
            first = st.secrets["GEMINI_MODEL"]
        except Exception:
            first = "gemini-3.5-flash"
        for model in [first, "gemini-2.5-flash"]:
            try:
                r = client.models.generate_content(model=model, contents=prompt)
                if r.text:
                    return r.text.strip()
            except Exception:
                continue
    except Exception:
        pass
    return None


def helper_prompt(q, mine, avail):
    lines = "\n".join(
        f"- {d['donor']}: {d['food']}, {d['qty']} portions, area {d['area']}, "
        f"{km(coord(d['area']), coord(mine['area'])):.1f} km away, cooked {d['hours']}h ago" for d in avail[:5]
    ) or "none right now"
    return (
        'You are "Food Helper", an assistant inside the Food Rescue app, talking to a person who needs food. '
        "Reply in the same language as the question (Hindi, English or Hinglish), in at most 5 short lines, warm and practical.\n"
        f"User: {mine['name']}, feeding {mine['people']} people, area {mine['area']}.\n"
        f"Food currently available (nearest first):\n{lines}\n"
        "Rules: recommend only from this list; never invent food, places or phone numbers; give simple food-safety tips "
        "(reheat until steaming hot, avoid it if smell or look is off, when unsure do not eat it); you are not a doctor, "
        "for health or allergy worries suggest seeing a doctor.\n"
        f"Question: {q}"
    )


def helper_fallback(mine, avail):
    if not avail:
        return t("No food is available right now. Please check again soon. (Demo reply, AI key not connected.)",
                 "अभी कोई खाना उपलब्ध नहीं है। थोड़ी देर बाद फिर देखिए। (डेमो जवाब, AI key जुड़ी नहीं।)")
    d = avail[0]
    dist = km(coord(d["area"]), coord(mine["area"]))
    return t(
        f"Nearest food: {d['donor']} ({d['area']}), {d['qty']} portions, {dist:.1f} km away. Use 'Claim this food' above. "
        "Eat only if it looks and smells fine, and reheat until steaming hot. (Demo reply, AI key not connected.)",
        f"सबसे पास का खाना: {d['donor']} ({label(d['area'])}), {d['qty']} लोगों का, {dist:.1f} km दूर। ऊपर 'यह खाना लें' दबाइए। "
        "खाना तभी खाइए जब देखने और सूँघने में ठीक लगे, और खूब गरम करके खाइए। (डेमो जवाब, AI key जुड़ी नहीं।)",
    )


def time_left(d):
    return min(72, FOODS[d["food"]][0] * STORAGE[d.get("storage", "Room temperature")][0]) - d["hours"]


def ai_brief():
    live = sorted([d for d in ss.donations if d["status"] in ("Available", "Assigned")], key=time_left)
    if not live:
        return t("No active donations right now.", "अभी कोई सक्रिय दान नहीं है।")
    lines = "\n".join(
        f"- {d['donor']}: {d['food']}, {d['qty']} portions, {d['area']}, status {d['status']}, "
        f"about {time_left(d):.1f} h of safe time left" for d in live)
    prompt = ("You assist a municipal food-rescue dispatcher. Using ONLY the donations below, reply in "
              + ("Hindi" if ss.lang == "hi" else "English")
              + ", max 5 short lines: which pickup to do first and why, any food at risk of running out of safe time, "
              "and one practical tip. Do not invent data.\n" + lines)
    out = gemini_text(prompt)
    if out:
        return "🤖 " + out
    f = live[0]
    return t(f"Pick up first: {f['donor']} ({f['area']}), about {time_left(f):.1f} h of safe time left. (Demo summary, AI key not connected.)",
             f"सबसे पहले उठाइए: {f['donor']} ({label(f['area'])}), सुरक्षित समय लगभग {time_left(f):.1f} घंटे बचा है। (डेमो सारांश, AI key जुड़ी नहीं।)")


def ai_insight(pred, tomorrow, split):
    parts = ", ".join(f"{n}: {int(v)}" for n, v in split["meals"].items())
    prompt = (f"A food-rescue forecast model expects about {pred} meals needed on {tomorrow:%A}. Suggested split by recipient: {parts}. "
              "In " + ("Hindi" if ss.lang == "hi" else "English") +
              ", max 4 short lines: what this means for pickups and one action to prepare. Do not invent data.")
    out = gemini_text(prompt)
    if out:
        return "🤖 " + out
    return t(f"Expect about {pred} meals on {tomorrow:%A}. Plan pickups to match the split above. (Demo summary, AI key not connected.)",
             f"{tomorrow:%A} को लगभग {pred} लोगों के खाने की ज़रूरत होगी। ऊपर के बँटवारे के हिसाब से पिकअप तय कीजिए। (डेमो सारांश, AI key जुड़ी नहीं।)")


def ai_tips(food, hours, storage, qty):
    prompt = (f"A donor will hand over {qty} portions of {food}, made {hours} hours ago, stored: {storage}. Reply in "
              + ("Hindi" if ss.lang == "hi" else "English") + ", max 4 short lines: how to pack and carry it safely and what to tell the municipal pickup. "
              "General food-safety advice only, no invented facts.")
    out = gemini_text(prompt)
    if out:
        return "🤖 " + out
    return t("Pack in clean, covered containers, keep hot food hot or chilled food cold, and hand over within the safe time. (Demo tip, AI key not connected.)",
             "साफ़ ढके हुए डिब्बों में पैक कीजिए, गरम खाना गरम और ठंडा खाना ठंडा रखिए, और सुरक्षित समय के अंदर सौंप दीजिए। (डेमो सुझाव, AI key जुड़ी नहीं।)")


def ai_driver(stops, total):
    lines = "\n".join(f"{i}. pick up from {x['donor']} ({x['d_area']}), deliver to {x['to']} ({x['r_area']}), {x['km']} km"
                      for i, x in enumerate(stops, 1))
    prompt = ("Write a short, clear WhatsApp-style message in " + ("Hindi" if ss.lang == "hi" else "English") + " for a delivery driver, max 6 lines, "
              f"with this order of stops (total {total} km). Use only this data, no invented names or numbers.\n" + lines)
    out = gemini_text(prompt)
    if out:
        return out
    return "\n".join(f"{i}. {x['donor']} ({label(x['d_area'])}) → {x['to']} ({label(x['r_area'])}), {x['km']} km"
                     for i, x in enumerate(stops, 1)) + f"\n{t('Total', 'कुल')}: {total} km"


# ---------- views ----------
def donor_view():
    st.subheader(t("Donate surplus food", "बचा हुआ खाना दान करें"))
    c1, c2 = st.columns(2)
    with c1:
        donor = st.text_input(t("Your name / organisation", "आपका नाम / संस्था"), "Hotel Saffron")
        food = st.selectbox(t("Food type", "खाने का प्रकार"), list(FOODS), format_func=lambda k: FOODS[k][1] if ss.lang == "hi" else k)
        qty = st.number_input(t("Portions", "कितने लोगों का खाना"), 1, 500, 30)
        hours = st.slider(t("Hours since cooked", "बने हुए कितने घंटे हुए"), 0.0, 24.0, 1.0, 0.5)
        storage = st.selectbox(t("How is it stored?", "खाना कैसे रखा है?"), list(STORAGE), format_func=lambda k: STORAGE[k][1] if ss.lang == "hi" else k)
        area = st.selectbox(t("Pickup area", "उठाने की जगह"), list(AREAS), format_func=label)
    with c2:
        photo = st.file_uploader(t("Food photo (AI safety check)", "खाने की फोटो (AI सुरक्षा जाँच)"), type=["jpg", "jpeg", "png"])
        if photo:
            st.image(photo, width=220)
        left, score, verdict, note, src, cat, base = safety(food, hours, photo, storage)
        if cat != food:
            st.info(t(f"AI sees this as: {cat}. Using its safe window.", f"AI के हिसाब से यह है: {FOODS[cat][1]}। उसी की सुरक्षित अवधि लगाई गई है।"))
            food = cat
        if photo:
            st.caption(("🤖 Gemini: " + note) if src == "gemini" else t("Demo score (AI key not connected)", "डेमो स्कोर (AI key जुड़ी नहीं)"))
        st.progress(int(score), text=t(f"Freshness score: {int(score)}/100", f"ताज़गी स्कोर: {int(score)}/100"))
        if verdict == "unsafe":
            st.error(t(f"Past the safe window ({base:g} h for this food and storage). Please do not donate it unless it was kept hot or chilled.", f"सुरक्षित अवधि ({base:g} घंटे) निकल चुकी है। जब तक खाना गरम या ठंडा नहीं रखा गया, कृपया दान न करें।"))
        elif verdict == "urgent":
            st.warning(t(f"Deliver urgently, about {left:.1f} h left.", f"जल्दी पहुँचाएँ, लगभग {left:.1f} घंटे बचे हैं।"))
        else:
            st.success(t(f"Safe for about {left:.1f} more hours.", f"लगभग {left:.1f} घंटे और सुरक्षित है।"))
    if st.button(t("🤖 AI handling tips", "🤖 AI पैकिंग और हैंडलिंग सुझाव")):
        with st.spinner(t("Thinking...", "सोच रहा है...")):
            ss.tips = ai_tips(food, hours, storage, qty)
    if ss.get("tips"):
        st.info(ss.tips)
    if st.button(t("Submit donation", "दान जमा करें"), type="primary", disabled=verdict == "unsafe"):
        ss.donations.append({"id": len(ss.donations) + 1, "donor": donor or "Anonymous", "food": food, "qty": int(qty), "area": area, "hours": hours, "storage": storage, "status": "Available", "to": ""})
        st.toast(t("Donation submitted", "दान जमा हो गया"))


def muni_view():
    tab1, tab2 = st.tabs([t("Dispatch", "डिस्पैच"), t("Demand forecast (AI)", "माँग का अनुमान (AI)")])
    with tab1:
        rows = [{t("ID", "क्रमांक"): d["id"], t("Donor", "दानकर्ता"): d["donor"], t("Portions", "मात्रा"): d["qty"],
                 t("Pickup", "उठाने की जगह"): label(d["area"]),
                 t("Status", "स्थिति"): STATUS[d["status"]] if ss.lang == "hi" else d["status"],
                 t("Deliver to", "किसे दिया"): d["to"]} for d in ss.donations]
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        if st.button(t("🤖 AI dispatch brief", "🤖 AI डिस्पैच सारांश")):
            with st.spinner(t("Thinking...", "सोच रहा है...")):
                ss.brief = ai_brief()
        if ss.get("brief"):
            st.info(ss.brief)
        if st.button(t("Assign nearest & plan shortest route (AI)", "सबसे पास में असाइन करें और छोटा रूट बनाएँ (AI)"), type="primary"):
            ss.route = plan()
            st.rerun()
        if ss.route:
            stops, total = ss.route
            st.metric(t("Total route distance", "कुल रूट दूरी"), f"{total} km")
            for i, s in enumerate(stops, 1):
                st.write(f"{i}. {s['donor']} ({label(s['d_area'])}) → {s['to']} ({label(s['r_area'])}) · {s['km']} km")
            pts = [{"lat": DEPOT[0], "lon": DEPOT[1]}]
            for s in stops:
                pts += [{"lat": coord(s["d_area"])[0], "lon": coord(s["d_area"])[1]}, {"lat": coord(s["r_area"])[0], "lon": coord(s["r_area"])[1]}]
            st.map(pd.DataFrame(pts))
            if st.button(t("🤖 Write driver instructions", "🤖 ड्राइवर के लिए निर्देश लिखें")):
                with st.spinner(t("Thinking...", "सोच रहा है...")):
                    ss.driver_msg = ai_driver(stops, total)
            if ss.get("driver_msg"):
                st.code(ss.driver_msg, language=None)
        assigned = [d for d in ss.donations if d["status"] == "Assigned"]
        if assigned:
            sel = st.selectbox(t("Mark as delivered", "पहुँचा दिया चिह्नित करें"), [d["id"] for d in assigned])
            if st.button(t("Confirm delivery", "डिलीवरी पक्की करें")):
                next(d for d in ss.donations if d["id"] == sel)["status"] = "Delivered"
                st.rerun()
    with tab2:
        df, tomorrow, pred = forecast()
        st.metric(t(f"Expected need on {tomorrow:%a %d %b}", f"{tomorrow:%d %b} को अनुमानित ज़रूरत"), t(f"{pred} meals", f"{pred} लोगों का खाना"))
        chart = df.copy()
        chart.loc[tomorrow] = pred
        st.line_chart(chart)
        tot = sum(r["people"] for r in ss.recipients)
        split = pd.DataFrame({"meals": [round(pred * r["people"] / tot) for r in ss.recipients]}, index=[r["name"] for r in ss.recipients])
        st.caption(t("Suggested split by recipient", "प्राप्तकर्ता के अनुसार सुझाया बँटवारा"))
        st.bar_chart(split)
        if st.button(t("🤖 AI insight", "🤖 AI सुझाव")):
            with st.spinner(t("Thinking...", "सोच रहा है...")):
                ss.insight = ai_insight(pred, tomorrow, split)
        if ss.get("insight"):
            st.success(ss.insight)
        st.caption(t("Demo model: blends same-weekday average with the last 7 days.", "डेमो मॉडल: पिछले हफ़्तों के उसी वार का औसत और पिछले 7 दिनों का औसत मिलाता है।"))


def need_view():
    st.subheader(t("Find food near you", "अपने पास खाना खोजें"))
    with st.expander(t("New here? Register", "नए हैं? रजिस्टर करें")):
        n = st.text_input(t("Name / shelter", "नाम / शेल्टर"))
        p = st.number_input(t("People to feed", "कितने लोग"), 1, 500, 5)
        a = st.selectbox(t("Your area", "आपका इलाका"), list(AREAS), format_func=label, key="reg_area")
        if st.button(t("Register", "रजिस्टर करें")) and n:
            ss.recipients.append({"name": n, "area": a, "people": int(p)})
            st.rerun()
    me = st.selectbox(t("I am", "मैं हूँ"), [r["name"] for r in ss.recipients])
    mine = next(r for r in ss.recipients if r["name"] == me)
    avail = sorted([d for d in ss.donations if d["status"] == "Available"], key=lambda d: km(coord(d["area"]), coord(mine["area"])))
    if not avail:
        st.info(t("No food available right now. Check back soon.", "अभी कोई खाना उपलब्ध नहीं है। थोड़ी देर बाद देखें।"))
    for d in avail:
        with st.container(border=True):
            dist = km(coord(d["area"]), coord(mine["area"]))
            food = FOODS[d["food"]][1] if ss.lang == "hi" else d["food"]
            st.write(f"**{d['donor']}** · {food} · {d['qty']} {t('portions', 'लोगों का')} · {label(d['area'])} · {dist:.1f} km")
            if st.button(t("Claim this food", "यह खाना लें"), key=f"claim{d['id']}"):
                d["status"], d["to"] = "Assigned", me
                st.rerun()


    if st.button(t("🤖 Best food for my family", "🤖 मेरे परिवार के लिए सबसे अच्छा खाना")):
        with st.spinner(t("Thinking...", "सोच रहा है...")):
            ss.best = gemini_text(helper_prompt("Which food should I claim first, and why?", mine, avail)) or helper_fallback(mine, avail)
            ss.best_for = me
    if ss.get("best") and ss.get("best_for") == me:
        st.success(ss.best)
    st.divider()
    st.subheader(t("🤖 Food Helper (AI)", "🤖 फूड हेल्पर (AI)"))
    st.caption(t("Ask what food is nearby, how much you can get, or how to eat it safely.",
                 "पूछिए कि पास में क्या खाना है, कितना मिल सकता है, या खाना सुरक्षित कैसे खाएँ।"))
    hist = ss.setdefault("chat", {}).setdefault(me, [])
    q = st.chat_input(t("Ask Food Helper...", "फूड हेल्पर से पूछिए..."))
    if q:
        hist.append(("user", q))
        with st.spinner(t("Thinking...", "सोच रहा है...")):
            reply = gemini_text(helper_prompt(q, mine, avail)) or helper_fallback(mine, avail)
        hist.append(("assistant", reply))
    for who, msg in hist:
        st.chat_message(who).write(msg)


# ---------- layout ----------
ss.lang = "hi" if ss.get("lang_choice") == "हिन्दी" else "en"
ROLES = {"donor": t("🍽️ Donor", "🍽️ दानकर्ता"), "muni": t("🏛️ Municipal Corporation", "🏛️ नगर निगम"), "need": t("🤝 Person in need", "🤝 ज़रूरतमंद")}
TITLE = t("Food Rescue", "फूड रेस्क्यू")
with st.sidebar:
    components.html(BRAND_HTML.replace("__TITLE__", TITLE).replace("__TAG__", t("Surplus food, to hungry plates", "बचा खाना, भूखे की थाली तक")), height=84)
    st.markdown(f'<div class="fr-side-h">{t("Language", "भाषा")}</div>', unsafe_allow_html=True)
    st.radio("lang", ["English", "हिन्दी"], key="lang_choice", horizontal=True, label_visibility="collapsed")
    st.markdown(f'<div class="fr-side-h">{t("I am a", "मैं हूँ")}</div>', unsafe_allow_html=True)
    role = st.radio("role", list(ROLES), format_func=ROLES.get, label_visibility="collapsed")
    try:
        _ok = bool(st.secrets["GEMINI_API_KEY"])
    except Exception:
        _ok = False
    _status = ("🟢 " + t("Gemini key found", "Gemini key मिली")) if _ok else ("🟡 " + t("Demo mode (no key)", "डेमो मोड (key नहीं)"))
    st.markdown(f'<div class="fr-side-h">AI</div><div class="fr-side-note" style="margin-top:0">{_status}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="fr-side-note">{t("Demo prototype. AI: photo safety check, nearest recipient + route, demand forecast, food helper chat.", "डेमो प्रोटोटाइप। AI: फोटो से सुरक्षा जाँच, सबसे पास का रिसीवर + रूट, माँग का अनुमान, फूड हेल्पर चैट।")}</div>', unsafe_allow_html=True)

components.html(
    HEAD_HTML.replace("__CLS__", "hi" if ss.lang == "hi" else "en").replace("__TITLE__", TITLE).replace(
        "__SUB__", t("Surplus food from donors, moved by the municipal corporation, to people who need it.", "दानकर्ताओं का बचा खाना, नगर निगम के ज़रिए, ज़रूरतमंदों तक।")),
    height=118,
)
components.html(HERO.replace("__TAG__", t("Surplus food, to a hungry plate", "बचा खाना, ज़रूरतमंद की थाली तक")), height=275)
m1, m2, m3 = st.columns(3)
m1.metric(t("Donations", "कुल दान"), len(ss.donations))
m2.metric(t("Portions waiting", "इंतज़ार में खाना"), sum(d["qty"] for d in ss.donations if d["status"] == "Available"))
m3.metric(t("Portions delivered", "पहुँचा खाना"), sum(d["qty"] for d in ss.donations if d["status"] == "Delivered"))

{"donor": donor_view, "muni": muni_view, "need": need_view}[role]()
