"""주제와 재료를 받아 '무엇으로 멈추게 할지' 지시서를 만든다. 모델을 부르지 않으므로 어떤 도구 앞에도 끼울 수 있다.

python3 scripts/brief.py --topic "..." --facts facts.txt --format 블로그 [--cat 건강:0.6,연예:0.4] [--voice voice.md] [--recent titles.txt] [--json]
  facts   한 줄에 사실 하나. 줄 앞에 [person] [scene]처럼 힘 이름을 달면 그 판단을 우선한다.
"""
import argparse, json, re, sys
from pathlib import Path
from pulls import PULLS

ROOT = Path(__file__).resolve().parents[1]
HINT = {"wave": r"$^", "person": r"\d+\s?(세|살)\b|[가-힣]{2,4}(씨|은|는|이|가) .*(했|됐|말)", "scene": r"[“\"][^”\"]{4,}[”\"]|들고|앉|뛰|쏟|잘랐|꿇|울|외쳤|문을", "twist": r"지만|오히려|인데|는데|달리|반대로|했더니|줄 알았", "size": r"\d[\d,.]*\s*(억|만|조|배|%|kg|㎏|명)", "use": r"방법|기준|신청|기한|하면 된|까지|보관|확인하", "anger": r"거절|환불|폭행|속였|갑질|차별|부당|떼였|거짓", "side": r"반발|비판|찬성|반대|주장|맞섰|규탄", "fear": r"사망|위험|감염|부작용|사고|주의|경고|화재",
        "warm": r"기부|도왔|살렸|응원|감사|선물", "sad": r"숨[졌진]|잃|투병|별세|떠난", "news": r"오늘|어제|확정|발표|바뀐|바뀌|부터|시행", "stake": r"월급|세금|보험|전세|집값|통장|연금|건강|아이|부모|가격|요금|혈당", "envy": r"연봉|자산|건물|저택|수익|명품", "odd": r"처음|희귀|정체|이례|세계 ?첫|기록", "taboo": r"고백|성형|이혼|배변|빚", "fame": r"$^", "gap": r"$^", "talk": r"$^"}


def load_cats():
    out = {}
    for f in sorted((ROOT / "categories").glob("*.md")):
        t = f.read_text(encoding="utf-8"); m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S); h = dict(l.split(":", 1) for l in m[1].splitlines() if ":" in l)
        out[h["name"].strip()] = dict(file=f.name, keys=h["keys"].strip(), pulls=[x.strip() for x in h["pulls"].split(",")], body=m[2].strip())
    return out


def section(body, title):
    m = re.search(rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)", body, re.S | re.M); return m[1].strip() if m else ""


def detect(text, cats):
    n = {c: len(re.findall(v["keys"], text)) for c, v in cats.items()}; tot = sum(n.values())
    if not tot: return {}
    top = sorted(((c, k / tot) for c, k in n.items() if k), key=lambda x: -x[1])[:3]; top = [(c, w) for c, w in top if w >= .2] or top[:1]; s = sum(w for _, w in top); return {c: round(w / s, 2) for c, w in top}


def usable(facts):
    got = {}
    for f in facts:
        tag = re.match(r"\s*\[([a-z,\s]+)\]\s*(.*)", f); names = [x.strip() for x in tag[1].split(",")] if tag else [k for k, p in HINT.items() if re.search(p, f)]
        for k in names:
            if k in PULLS: got.setdefault(k, []).append((tag[2] if tag else f).strip())
    return got


def build(topic, facts, fmt="", cat="", voice="", recent=()):
    cats = load_cats(); mix = {re.sub(r"[/·\s]", "", k): float(v or 1) for k, _, v in (x.partition(":") for x in cat.split(","))} if cat else detect(topic + "\n" + "\n".join(facts), cats)
    bad = [c for c in mix if c not in cats]
    if bad: raise SystemExit(f"모르는 분야: {bad}. 쓸 수 있는 분야: {list(cats)}")
    got = usable(facts); score = {}
    for c, w in mix.items():
        for i, p in enumerate(cats[c]["pulls"]): score[p] = score.get(p, 0) + w * (1 - i * .1)
    order = sorted(got, key=lambda p: -score.get(p, .05)); fsec = section((ROOT / "formats.md").read_text(encoding="utf-8"), fmt) if fmt else ""
    return dict(topic=topic, mix=mix, pulls=[dict(id=p, what=PULLS[p][0], facts=got[p][:3], fit=round(score.get(p, 0), 2)) for p in order[:4]], missing=[dict(id=p, what=PULLS[p][0], need=PULLS[p][1]) for p in sorted(score, key=lambda p: -score[p]) if p not in got][:3],
                steps=section((ROOT / "common.md").read_text(encoding="utf-8"), "쓰는 순서"), categories={c: {k: section(cats[c]["body"], k) for k in ("왜 멈추나", "갈래별 쓰는 법", "바꿔 쓰기", "제목", "사진", "본문", "하지 말 것")} for c in mix}, format=fmt, format_rule=fsec or section((ROOT / "formats.md").read_text(encoding="utf-8"), "처음 보는 그릇"), voice=voice, recent=list(recent)[-10:])


def render(b, full=False):
    """기본은 짧게. 길게 읽힐수록 글이 설명문처럼 굳는다(README 시험 결과). full 은 사람이 읽을 때만."""
    L = [f"# 지시서: {b['topic']}", "", "분야: " + (", ".join(f"{c} {round(w*100)}%" for c, w in b["mix"].items()) or "못 정함. 재료를 더 넣거나 --cat 으로 정할 것"), "", "## 앞세울 수 있는 것 (재료가 있는 것만)"]
    L += [f"- {p['what']}: {p['facts'][0]}" for p in b["pulls"]] or ["- 없음. 이 재료로는 멈출 까닭이 약하다. 각도를 바꾸거나 재료를 더 찾을 것"]
    L += ["", "## 쓰는 순서", b["steps"], "", "이 지시서의 말투를 글에 옮기지 않는다."]
    if b["missing"]: L += ["", "## 있으면 더 세지는 재료 (없으면 지어내지 말 것)"] + [f"- {p['need']}" for p in b["missing"]]
    keep = ("왜 멈추나", "갈래별 쓰는 법", "바꿔 쓰기", "제목", "사진", "본문", "하지 말 것") if full else ("왜 멈추나", "갈래별 쓰는 법", "바꿔 쓰기", "하지 말 것")
    for c, s in b["categories"].items(): L += ["", f"## {c}"] + [f"### {k}\n{s[k]}" for k in keep if s.get(k)]
    if b["format"] or full: L += ["", f"## 그릇: {b['format'] or '정하지 않음'}", b["format_rule"]]
    if b["voice"]: L += ["", "## 말투 (이 규칙이 위 내용보다 먼저다)", b["voice"]]
    if b["recent"]: L += ["", "## 최근 제목 (같은 꼴을 되풀이하지 말 것)"] + [f"- {t}" for t in b["recent"]]
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--topic", required=True); ap.add_argument("--facts", default=""); ap.add_argument("--format", default=""); ap.add_argument("--cat", default=""); ap.add_argument("--voice", default=""); ap.add_argument("--recent", default=""); ap.add_argument("--json", action="store_true"); ap.add_argument("--full", action="store_true"); a = ap.parse_args()
    rd = lambda p: Path(p).read_text(encoding="utf-8") if p else ""; lines = lambda p: [l.strip("- ").strip() for l in rd(p).splitlines() if l.strip("- ").strip()]
    b = build(a.topic, lines(a.facts) if a.facts else [l.strip() for l in ("" if sys.stdin.isatty() else sys.stdin.read()).splitlines() if l.strip()], a.format, a.cat, rd(a.voice), lines(a.recent)); print(json.dumps(b, ensure_ascii=False, indent=1) if a.json else render(b, a.full))
