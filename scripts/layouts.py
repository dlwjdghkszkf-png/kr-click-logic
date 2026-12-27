"""썸네일 배치 10가지. 같은 글자·사진이라도 글의 내용에 맞는 배치로 앉히고, 최근에 쓴 배치는 피한다.

배치가 조회를 올린다는 근거는 없다(README). 여러 개를 두는 까닭은 둘이다: 내용마다 맞는 자리가 다르고, 한 가지만 쓰면 찍어낸 것처럼 보인다.
python3 scripts/layouts.py --photo a.jpg [--photo b.jpg] --big "…" --small "…" [--shape quote] [--lay side] [--used foot,side] --out cover.jpg
"""
import argparse, base64, html, io, re, subprocess
from pathlib import Path

F = "'Pretendard','Apple SD Gothic Neo','Noto Sans KR','Malgun Gothic',sans-serif"
G = "'Gmarket Sans TTF','GmarketSansTTFBold','Gmarket Sans',"+F; H = "'Black Han Sans',"+F; P_ = "'Nanum Pen','NanumPen','Nanum Pen Script',"+F
LAYS = {  # 이름: (설명, 필요한 것)
    "foot": ("사진 아래 두 줄", {"photo"}), "head": ("사진 위 두 줄", {"photo"}), "side": ("한쪽에 쌓고 반대쪽에 주인공", {"photo"}),
    "band": ("단색 칸에 글자, 나머지는 사진", {"photo"}), "say": ("주인공 옆 말풍선", {"photo", "quote"}), "num": ("숫자 하나를 가장 크게", {"photo", "num"}),
    "duo": ("사진 두 장을 나란히", {"two"}), "strip": ("사진 여러 칸 가운데 띠", {"many"}), "note": ("쪽지 한 장을 붙임", {"photo"}), "clean": ("글자 없이 사진만", {"photo"})}
FIT = {  # 제목 꼴 → 어울리는 배치(앞이 먼저)
    "scene": "foot side head", "flip": "band head note", "habit": "head foot note", "ruin": "num side band", "now": "duo foot side", "price": "num band foot", "line": "num band head",
    "versus": "duo band side", "why": "head side foot", "quote": "say foot note", "insider": "note side band", "unfair": "side foot head", "ask": "say band head", "tried": "note num foot",
    "odd": "side head foot", "limit": "band num head", "list": "strip band foot"}
NUM = re.compile(r"(?:약\s*)?\d[\d,.]*(?:\s*[~∼-]\s*\d[\d,.]*)?(?:\s*(?:천만|백만|만|억|천|백|조)(?:\s*\d[\d,.]*(?=\s*(?:천만|백만|만|억|천|백|원)))?)*\s*(?:원|%|명|번|회|일|년|개월|주|시간|분|초|배|편|곳|개|살|세|kg|g|cm|도|건|가지)?")
w_ = lambda t: sum(1.0 if ord(c) > 0x2E80 else .32 if c in " .,'’!·" else .8 if "A" <= c <= "Z" else .62 for c in t); e = html.escape


FRONT = set("한두세네첫온새헌옛이그저몇단큰긴매각전총약안못더덜잘꼭축쭉푹막확툭뚝딱싹다또늘왜딴맨갓참")      # 뒤 낱말에 붙여 읽는 한 글자


def joint(a, b):
    """두 어절 사이를 끊어도 읽히나. '한 / 번에', '축 / 늘어졌다', '안아 / 든' 은 안 된다."""
    return not (len(a) == 1 and a in FRONT) and not (len(b.rstrip(".,!?…")) == 1 and b[0] not in FRONT and not b[0].isdigit())


def cuts(t):
    """어절 사이에서만 끊는다."""
    ws = t.split(); return [[t]] + [[" ".join(ws[:i]), " ".join(ws[i:])] for i in range(1, len(ws)) if joint(ws[i - 1], ws[i])]


def lay_text(big, small, width, cap=130, most=3, tall=9999, lead=1.16):
    best = None
    for a in cuts(big):
        for b in (cuts(small) if small else [[]]):
            if len(a) + len(b) > most: continue
            ls = [(x, 0) for x in a] + [(x, 1) for x in b]; fs = min([cap, int(tall / len(ls) / lead)] + [int(width / w_(x)) for x, _ in ls]); k = fs - max(0, len(ls) - 2) * 34
            if best is None or k > best[0]: best = (k, ls, fs)
    return best[1], best[2]


def face(p):
    """얼굴 상자 [x,y,w,h](0~1). 맥에서만 되고, 못 찾으면 None."""
    exe = Path.home() / ".cache" / "click_logic_head"
    try:
        if not exe.exists(): exe.parent.mkdir(exist_ok=True); subprocess.run(["swiftc", "-O", str(Path(__file__).with_name("head.swift")), "-o", str(exe)], check=True, capture_output=True, timeout=180)
        v = subprocess.run([str(exe), str(p)], capture_output=True, text=True, timeout=40).stdout.strip().split("\t")[-1]; return [float(x) for x in v.split(",")] if "," in v else None
    except Exception: return None


def crop(p, W, H, want=(.5, .5), f=None, tight=1.0):
    """W×H 로 자르면서 얼굴 가운데를 want 자리에 둔다. 돌려주는 값 = (사진, 얼굴 상자(px) 또는 None)"""
    from PIL import Image
    im = Image.open(p).convert("RGB"); w, h = im.size; k = max(W / w, H / h) * tight; im = im.resize((max(W, round(w * k)), max(H, round(h * k)))); w, h = im.size
    cx, cy = ((f[0] + f[2] / 2) * w, (f[1] + f[3] / 2) * h) if f else (w / 2, h * .46); x, y = (int(max(0, min(w - W, cx - want[0] * W))), int(max(0, min(h - H, cy - want[1] * H))))
    return im.crop((x, y, x + W, y + H)), ([f[0] * w - x, f[1] * h - y, f[2] * w, f[3] * h] if f else None)


def uri(im): o = io.BytesIO(); im.save(o, "JPEG", quality=93); return "data:image/jpeg;base64," + base64.b64encode(o.getvalue()).decode()
def pic(im, x, y, W, H, more=""): return f'<img src="{uri(im)}" style="position:absolute;left:{x}px;top:{y}px;width:{W}px;height:{H}px;{more}">'
def text(ls, fs, css, colors=("#fff", "#ffe14d"), stroke=True, lead=1.16, font=F):
    s = f"-webkit-text-stroke:{max(8, fs // 8)}px #111;paint-order:stroke fill;" if stroke else ""
    return f'<div class="t" style="position:absolute;{css};font-family:{font};font-size:{fs}px;font-weight:900;line-height:{lead};letter-spacing:-.035em;white-space:nowrap">' + "".join(f'<div style="color:{colors[i]};{s}">{e(t)}</div>' for t, i in ls) + "</div>"


def clash(name, p, big, small, W=800, H=800):
    """글자나 어두운 칸이 얼굴을 얼마나 덮나(0~1)."""
    f = face(p) if name in ("foot", "head", "say", "note", "side") else None
    if not f: return 0.0
    if name == "side":                           # 옆 칸은 폭의 절반 남짓이 어둡다. 얼굴이 크거나 가운데면 반쪽이 가려진다(12-27 볼캡·안경 쓴 의사)
        left = f[0] + f[2] / 2 > .42; _, b = crop(p, W, H, (.74 if left else .26, .45), f, 1.12); x0, x1 = (0, W * .52) if left else (W * .48, W)
        return max(0, min(b[0] + b[2], x1) - max(b[0], x0)) / max(1, b[2])
    pad = round(W * .05); cap, wide = {"say": (84, W * .8), "note": (98, W * .8)}.get(name, (118, W - pad * 2)); ls, fs = lay_text(big, small, wide, cap); th = len(ls) * fs * 1.2 + pad * 1.6; tw = max(w_(t) for t, _ in ls) * fs + pad; need = th / H
    _, b = crop(p, W, H, {"foot": (.5, (1 - need) / 2), "head": (.5, need + (1 - need) / 2), "say": (.5, .68), "note": (.56, .3)}[name], f, 1.05); y0, y1 = (0, th) if name in ("head", "say") else (H - th, H); x0, x1 = (W / 2 - tw / 2, W / 2 + tw / 2) if name == "say" else (0, tw)
    return max(0, min(b[0] + b[2], x1) - max(b[0], x0)) * max(0, min(b[1] + b[3], y1) - max(b[1], y0)) / max(1, b[2] * b[3])


def have(photos, big, small, quote): return {"photo"} | ({"two"} if len(photos) > 1 else set()) | ({"many"} if len(photos) > 3 else set()) | ({"num"} if any(not re.match(r"[가-힣]", f"{big} {small}"[m.end():]) for m in [max(NUM.finditer(f"{big} {small}"), key=lambda m: len(m[0].strip()), default=None)] if m) else set()) | ({"quote"} if quote else set())


def choose(shape, photos, big="", small="", used=(), quote=False):
    """꼴에 맞고 재료가 있는 배치 가운데 최근에 안 쓴 것. used = 최근 것부터."""
    if not big: return "clean"
    got = have(photos, big, small, quote); ok = [n for n in LAYS if n != "clean" and LAYS[n][1] <= got]; first = [n for n in FIT.get(shape, "").split() if n in ok]; rest = [n for n in ("foot", "side", "band", "head", "note") if n in ok and n not in first]
    bad = {n for n in first + rest if clash(n, photos[0], big, small) > .12}; first, rest = [n for n in first if n not in bad], [n for n in rest if n not in bad] or ["band"]
    recent = list(used)[:4]
    return next((n for n in first if n not in recent), None) or next((n for n in rest if n not in recent), None) or min(first or rest, key=lambda n: -recent.index(n) if n in recent else -99)


def doc(name, photos, big, small="", W=800, H=800, tone="#ffd83d", cap="", tag=""):
    """tone = 단색 칸·쪽지의 색. tag = 작은 이름표(종목 이름 등). cap = 출처"""
    p = photos[0]; f = face(p) if name not in ("strip", "clean") else None; pad = round(W * .05); dark = "#141414"; out = ""
    if name == "clean": out = pic(crop(p, W, H)[0], 0, 0, W, H)
    elif name in ("foot", "head"):
        ls, fs = lay_text(big, small, W - pad * 2, 118); need = (len(ls) * fs * 1.16 + pad) / H; im, _ = crop(p, W, H, (.5, (1 - need) / 2 if name == "foot" else need + (1 - need) / 2), f, 1.04)
        g = "0deg" if name == "foot" else "180deg"; out = pic(im, 0, 0, W, H) + f'<div style="position:absolute;inset:0;background:linear-gradient({g},rgba(0,0,0,.5),rgba(0,0,0,0) {int(need * 130)}%)"></div>' + text(ls, fs, f"left:{pad}px;{'bottom' if name == 'foot' else 'top'}:{pad * .9:.0f}px")
    elif name == "side":
        ws = [x for t, i in ((big, 0), (small, 1)) if t for x in [(t, i)]]; ls = [(q, i) for t, i in ws for q in (min((c for c in split3(t) if len(c) <= 2), key=lambda c: max(map(w_, c))))]; fs = min(112, *(int(W * .54 / w_(t)) for t, _ in ls), int(H * .8 / len(ls) / 1.2))
        left = not f or f[0] + f[2] / 2 > .42; im, _ = crop(p, W, H, (.74 if left else .26, .45), f, 1.12); d = "90deg" if left else "270deg"
        out = pic(im, 0, 0, W, H) + f'<div style="position:absolute;inset:0;background:linear-gradient({d},rgba(8,8,10,.9) 22%,rgba(8,8,10,.62) 46%,rgba(8,8,10,0) 70%)"></div>' + text(ls, fs, f"{'left' if left else 'right'}:{pad}px;top:50%;transform:translateY(-50%);text-align:{'left' if left else 'right'}", ("#fff", tone), False, 1.22, G)
    elif name == "band":
        ls, fs = lay_text(big, small, W - pad * 2, 112, 3, H * .4, 1.2); bh = int(len(ls) * fs * 1.2 + pad * 1.7); im, _ = crop(p, W, H - bh, (.5, .5), f)
        out = f'<div style="position:absolute;inset:0;background:{tone}"></div>' + pic(im, 0, bh, W, H - bh) + text(ls, fs, f"left:{pad}px;top:{pad * .8:.0f}px", (dark, "#c4161c" if tone != "#c4161c" else "#fff"), False, 1.2, G)
    elif name == "say":
        ls, fs = lay_text(big, small, W * .8, 84, 3, H * .32, 1.22); bw = int(max(w_(t) for t, _ in ls) * fs * .98 + pad * 1.8); bh = int(len(ls) * fs * 1.22 + pad * 1.2); im, b = crop(p, W, H, (.5, .68), f, 1.05); x = max(pad, min(W - pad - bw, int((b[0] + b[2] / 2 if b else W / 2) - bw / 2))); y = pad
        tx = int(max(x + 60, min(x + bw - 60, (b[0] + b[2] / 2) if b else W / 2))); out = pic(im, 0, 0, W, H) + f'<svg width="{W}" height="{H}" style="position:absolute;left:0;top:0"><path d="M{tx - 26} {y + bh - 6} L{tx + 26} {y + bh - 6} L{tx + 6} {y + bh + 44} Z" fill="#fff"/></svg><div style="position:absolute;left:{x}px;top:{y}px;width:{bw}px;height:{bh}px;background:#fff;border-radius:34px"></div>' + text(ls, fs, f"left:{x}px;width:{bw}px;top:{y + pad * .6:.0f}px;text-align:center", (dark, "#d6231f"), False, 1.22, G)
    elif name == "num":
        full = f"{big} / {small}" if small else big; m = max(NUM.finditer(full), key=lambda m: len(m[0].strip())); n = m[0].strip(); a, b2 = [re.sub(r"\s*/\s*", " ", t).strip() for t in (full[:m.start()], full[m.end():])]
        fs = min(230, int((W - pad * 2) / w_(n))); s = min(70, *(int((W - pad * 2) / w_(t)) for t in (a, b2) if t)) if a or b2 else 0; bh = int(fs * 1.08 + s * 1.35 * bool(a) + s * 1.35 * bool(b2) + pad * 1.5); im, _ = crop(p, W, H, (.5, (1 - bh / H) / 2), f, 1.04)
        line = lambda t: f'<div style="font-size:{s}px;color:#fff;line-height:1.35;-webkit-text-stroke:{max(6, s // 9)}px #111;paint-order:stroke fill">{e(t)}</div>' if t else ""
        out = pic(im, 0, 0, W, H) + f'<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(0,0,0,.72),rgba(0,0,0,0) {int(bh / H * 125)}%)"></div><div class="t" style="position:absolute;left:{pad}px;bottom:{pad * .7:.0f}px;font-family:{F};font-weight:900;letter-spacing:-.035em;white-space:nowrap">{line(a)}<div style="font-family:{H_};font-weight:400;font-size:{fs}px;line-height:1.08;color:{tone};-webkit-text-stroke:{fs // 14}px #111;paint-order:stroke fill">{e(n)}</div>{line(b2)}</div>'
    elif name == "duo":
        ls, fs = lay_text(big, small, W - pad * 2, 104, 2); bh = int(len(ls) * fs * 1.2 + pad * 1.4); h = H - bh; w = (W - 8) // 2; q = photos[1]
        out = f'<div style="position:absolute;inset:0;background:{dark}"></div>' + pic(crop(p, w, h, (.5, .48), f)[0], 0, 0, w, h) + pic(crop(q, w, h, (.5, .48), face(q))[0], w + 8, 0, w, h) + text(ls, fs, f"left:0;right:0;bottom:{pad * .6:.0f}px;text-align:center", ("#fff", tone), False, 1.2, G)
    elif name == "strip":
        ls, fs = lay_text(big, small, W - pad * 2, 92, 2, H * .26, 1.2); bh = int(len(ls) * fs * 1.2 + pad); h = (H - bh) // 2; w = (W - 6) // 2; out = f'<div style="position:absolute;inset:0;background:#fff"></div>' + "".join(pic(crop(q, w, h - 3, (.5, .5), face(q))[0], (n % 2) * (w + 6), (n // 2) * (h + bh + 3), w, h - 3) for n, q in enumerate(photos[:4]))
        out += text(ls, fs, f"left:0;right:0;top:{h + pad * .5:.0f}px;text-align:center", (dark, "#d6231f"), False, 1.2, G)
    elif name == "note":
        ls, fs = lay_text(big, small, W * .8, 98, 3, H * .36, 1.24); bw = int(max(w_(t) for t, _ in ls) * fs + pad * 1.9); bh = int(len(ls) * fs * 1.24 + pad * 1.5); im, b = crop(p, W, H, (.56, .3), f, 1.05)
        out = pic(im, 0, 0, W, H) + f'<div style="position:absolute;left:{pad}px;bottom:{pad * 1.3:.0f}px;width:{bw}px;height:{bh}px;background:#fffdf2;transform:rotate(-2.2deg);box-shadow:0 10px 26px rgba(0,0,0,.35)"><div style="position:absolute;left:38%;top:-20px;width:130px;height:38px;background:{tone};opacity:.82;transform:rotate(1.5deg)"></div>' + "<div class='t' style=\"position:absolute;left:%dpx;top:%dpx;font-family:%s;font-size:%dpx;font-weight:900;line-height:1.24;letter-spacing:-.035em;white-space:nowrap;color:#1a1a1a\">%s</div></div>" % (pad * .95, pad * .75, G, fs, "".join(f'<div><span style="{f"background:linear-gradient(transparent 60%,{tone} 60%)" if i else ""}">{e(t)}</span></div>' for t, i in ls))
    if tag: out += f'<div style="position:absolute;right:{pad // 2}px;top:{pad // 2}px;background:{dark};color:#fff;font:800 34px {F};padding:7px 16px;border-radius:8px">{e(tag)}</div>'
    if cap: out += f'<div style="position:absolute;right:14px;bottom:8px;font:500 18px {F};color:#fff;text-shadow:0 1px 4px #000">{e(cap)}</div>'
    return f'<div id="c" style="width:{W}px;height:{H}px;position:relative;overflow:hidden">{out}</div>'


H_ = H
def split3(t):
    """옆에 쌓을 때: 어절을 2~3줄로 나누는 모든 방법."""
    ws = t.split(); n = len(ws); ok = [i for i in range(1, n) if joint(ws[i - 1], ws[i])]
    r = [[t]] + [[" ".join(ws[:i]), " ".join(ws[i:])] for i in ok] + [[" ".join(ws[:i]), " ".join(ws[i:j]), " ".join(ws[j:])] for i in ok for j in ok if j > i]
    return [c for c in r if not any(len(x) == 1 for x in c)] or [[t]]


def render(jobs, W=800, H=800):
    """jobs = [(html, 저장 경로)]. 글자가 그림 밖으로 나가면 그 경로를 False 로 돌려준다."""
    from playwright.sync_api import sync_playwright
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": W, "height": H})
        for h, o in jobs:
            g.set_content(f'<meta charset="utf-8"><body style="margin:0">{h}</body>'); g.evaluate("document.fonts.ready"); g.wait_for_timeout(120)
            bad = g.evaluate("([W,H])=>{const r=document.createRange();return [...document.querySelectorAll('.t')].some(d=>{r.selectNodeContents(d);const q=r.getBoundingClientRect();return q.right>W+1||q.left<-1||q.bottom>H+1||q.top<-1})}", [W, H])
            g.locator("#c").screenshot(path=str(o), type="jpeg", quality=93); res[str(o)] = not bad
        b.close()
    return res


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--photo", action="append", required=True); a.add_argument("--big", default=""); a.add_argument("--small", default=""); a.add_argument("--shape", default=""); a.add_argument("--lay", default="")
    a.add_argument("--used", default=""); a.add_argument("--quote", action="store_true"); a.add_argument("--tone", default="#ffd83d"); a.add_argument("--tag", default=""); a.add_argument("--cap", default=""); a.add_argument("--size", default="800x800"); a.add_argument("--out", required=True); x = a.parse_args()
    W, HH = map(int, x.size.split("x")); n = x.lay or choose(x.shape, x.photo, x.big, x.small, [u for u in x.used.split(",") if u], x.quote); r = render([(doc(n, x.photo, x.big, x.small, W, HH, x.tone, x.cap, x.tag), x.out)], W, HH); print(n, LAYS[n][0], "ok" if all(r.values()) else "글자가 밖으로 나감")
