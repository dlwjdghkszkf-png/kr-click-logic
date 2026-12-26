"""사진과 본문을 기계로 잰다. 짝 안에서만 비교하고, 짝마다 부호를 뒤집어 우연 확률을 구한다.

python3 scripts/depth.py news|blog   → work/depth_news.json / work/depth_blog.json
사진: 얼굴 수·가장 큰 얼굴, 글자 넓이·가장 큰 글자, 밝기·채도·복잡함.  본문: 길이, 첫 문장, 제목의 답이 나오는 자리, 따옴표·숫자.
맥이 아니면 얼굴·글자는 비워 두고 나머지만 잰다.
"""
import collections, json, re, statistics as st, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from PIL import Image
from collect import WORK

VIS = WORK / "vision"
STOP = set("있다 없다 했다 한다 된다 이번 오늘 지난 위해 대한 통해 이유 결국 무슨 어떤 정말 진짜 하는 있는 없는 그리고 하지만".split())
ORG = re.compile(r"(?:정부|부|청|처|시|도|구|군|위원회|협회|공단|공사|은행|대학교?|병원|연구원|센터|그룹|기업|재단|국회|당)(?:은|는|이|가|에서|에 따르면)\s")


def vision(d, names):
    f = WORK / f"vision_{d}.json"; V = json.loads(f.read_text()) if f.exists() else {}; todo = [n for n in names if n not in V]
    if VIS.exists() and todo:
        ch = [todo[i:i + 30] for i in range(0, len(todo), 30)]
        with ThreadPoolExecutor(4) as ex:
            for o in ex.map(lambda c: subprocess.run([str(VIS), *[str(WORK / d / n) for n in c]], capture_output=True, text=True).stdout, ch):
                for l in o.splitlines(): v = json.loads(l); V[v["path"].rsplit("/", 1)[-1]] = v
        f.write_text(json.dumps(V, ensure_ascii=False))
    return V


def pix(p):
    try: im = Image.open(p).convert("RGB"); w, h = im.size; a = np.asarray(im.resize((160, 160)), float)
    except Exception: return {}
    g = a.mean(2); mx, mn = a.max(2), a.min(2); e = np.abs(np.diff(g, axis=0))[:, 1:] + np.abs(np.diff(g, axis=1))[1:]
    return dict(밝기=g.mean() / 255 * 100, 대비=g.std() / 255 * 100, 채도=(100 * (mx - mn) / np.maximum(mx, 1)).mean(), 복잡함=100 * (e > 24).mean(), 세로비=h / w)


def photo(v, p):
    x = dict(p)
    if v and not v.get("error"):
        F = [f["box"] for f in v["faces"] if f["conf"] > .5]; T = [t for t in v["text"] if t["conf"] > .3 and len(re.sub(r"\W", "", t["s"])) >= 2]; big = max((f[2] * f[3] for f in F), default=0)
        x.update(얼굴있음=100 * bool(F), 얼굴한명=100 * (len(F) == 1), 얼굴셋이상=100 * (len(F) >= 3), 큰얼굴=100 * (big >= .06), 얼굴넓이=100 * big, 글자있음=100 * (sum(t["box"][2] * t["box"][3] for t in T) >= .02), 글자넓이=100 * sum(t["box"][2] * t["box"][3] for t in T), 가장큰글자=100 * max((t["box"][3] for t in T), default=0), 글자수=sum(len(re.sub(r"\W", "", t["s"])) for t in T))
    return x


def sents(t): return [s.strip() for s in re.split(r"(?<=[.!?。])\s+|\n+", t) if len(s.strip()) > 5]


def words(t): return {w[:3] if len(w) > 3 else w for w in re.findall(r"[가-힣A-Za-z]{2,}|\d[\d,.]*", t) if w not in STOP}


def body(title, lines):
    P = [p.lstrip("#") for p in lines.split("\n")]; S = sents(lines.replace("#", ""))
    if len(S) < 4: return {}
    W = {w[:2] for w in words(title)}; seen, at = set(), len(S)
    for i, s in enumerate(S):
        seen |= {w for w in W if w in s}
        if W and len(seen) >= .6 * len(W): at = i + 1; break
    n = sum(map(len, S)); head = " ".join(S[:3]); q = re.findall(r"[\"“”'‘’]([^\"“”'‘’]{8,})[\"“”'‘’]", lines)
    return dict(글자수=n, 문장길이=st.mean(map(len, S)), 첫문장길이=len(S[0]), 문단길이=st.mean(map(len, P)), 제목답자리=at, 첫문장에답=100 * (at == 1), 셋안에답=100 * (at <= 3), 첫머리따옴표=100 * bool(re.search(r"[\"“]", head)), 첫머리숫자=100 * bool(re.search(r"\d", S[0])), 기관으로시작=100 * bool(ORG.search(S[0][:40])), 말인용비율=100 * sum(map(len, q)) / n, 숫자밀도=1000 * len(re.findall(r"\d[\d,.]*", lines)) / n, 물음=1000 * lines.count("?") / n, 소제목=sum(p.startswith("#") for p in lines.split("\n")))


def test(d):
    d = np.array(d, float); m = d.mean()
    if len(d) < 8 or not d.any(): return 1.0
    s = np.random.default_rng(3).choice((-1, 1), (4000, len(d))); return float((np.abs((s * d).mean(1)) >= abs(m) - 1e-12).mean())


def main(k):
    R = json.loads((WORK / {"news": "deep.json", "blog": "blogs.json"}[k]).read_text()); d = {"news": "img", "blog": "bimg"}[k]; names = sorted({r["im"] for r in R if r.get("im")})
    dup = {n for n, c in collections.Counter(r["im"] for r in R if r.get("im")).items() if c >= 3}  # 언론사 기본 그림
    V = vision(d, names)
    with ProcessPoolExecutor(6) as ex: X = dict(zip(names, ex.map(pix, [WORK / d / n for n in names], chunksize=40)))
    Z = {}
    for r in R:
        z = {"p": photo(V.get(r["im"]), X[r["im"]]) if r.get("im") and r["im"] not in dup else {}, "b": body(r["title"], r.get("lines") or "")}
        if k == "blog" and z["b"]: s = r["seq_"]; z["b"].update(사진수=s.count("I"), 첫사진전글자=len("".join(r["lines"].split("\n")[:s.find("I")])) if 0 <= s.find("I") < 4 else 999, 영상=100 * ("V" in s), 인용구=s.count("Q"))
        Z[(r["pid"], r["grp"])] = z
    out = {}
    for s in dict.fromkeys(r["sec"] for r in R):
        ids = sorted({r["pid"] for r in R if r["sec"] == s}); out[s] = {}
        for part in "pb":
            ok = [i for i in ids if (a := Z.get((i, "top"))) and (b := Z.get((i, "rest"))) and a[part] and b[part]]
            for key in dict.fromkeys(x for i in ok for x in Z[(i, "top")][part]):
                y = [(Z[(i, "top")][part][key], Z[(i, "rest")][part][key]) for i in ok if key in Z[(i, "top")][part] and key in Z[(i, "rest")][part]]
                if len(y) >= 15: out[s][("사진 " if part == "p" else "본문 ") + key] = dict(top=round(st.mean(a for a, _ in y), 1), rest=round(st.mean(b for _, b in y), 1), n=len(y), p=round(test([a - b for a, b in y]), 3))
    (WORK / f"depth_{k}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    keys = list(dict.fromkeys(x for v in out.values() for x in v)); print("지표".ljust(12), *[s[:6].rjust(11) for s in out])
    for q in keys: print(q.ljust(12), *[(f"{v[q]['top']:g}/{v[q]['rest']:g}" + ("**" if v[q]["p"] < .01 else "*" if v[q]["p"] < .05 else "")).rjust(13) if q in v else "-".rjust(13) for v in out.values()])


if __name__ == "__main__":
    main(sys.argv[1])
