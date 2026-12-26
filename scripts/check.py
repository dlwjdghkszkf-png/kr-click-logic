"""초안이 어색하거나 근거를 벗어났는지 본다. 좋고 나쁨을 점수로 매기지 않고 고칠 곳만 짚는다.

python3 scripts/check.py --title "..." --facts facts.txt [--lead "본문 첫머리"] [--recent titles.txt] [--cat 건강]
  stop 은 고치기 전에 내보내지 말 것, look 은 사람이 보고 정할 것. stop 이 있으면 종료 코드 1.
"""
import argparse, json, re, sys
from pathlib import Path

LOUD = r"충격|경악|발칵|소름|난리|초비상|대박|미쳤|역대급|레전드|결국|눈물바다|아수라장"
HIDE = r"이것|이 ?(음식|음료|업종|직업|나라|곳|습관|제품|사람)[’'\"”]?|뭐길래|무슨 일|이유는\?|정체는"
CURE = r"완치|낫는다|치료된다|특효|무조건 빠|100% 예방|부작용 없"
nums = lambda t: {re.sub(r",", "", n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}
stem = lambda t: {re.sub(r"(으로|에서|에게|까지|부터|이라|라는|은|는|이|가|을|를|에|의|도|로|와|과|만)$", "", w) for w in re.findall(r"[가-힣]{2,}|[A-Za-z]{2,}", t)}


def shape(t):
    t = t.strip(); q = "“\"‘'"; return ("말" if t[:1] in q else "숫자" if t[:1].isdigit() else "글") + ("…" if re.search(r"…|\.\.", t) else "-") + ("?" if t.endswith("?") else "감춤" if re.search(HIDE, t) else "끝")


def check(title, facts, lead="", recent=(), cat=""):
    F = "\n".join(facts); stop, look = [], []
    if extra := nums(title) - nums(F): stop.append(f"재료에 없는 숫자: {', '.join(sorted(extra))}")
    for q in re.findall(r"[“\"]([^”\"]{3,})[”\"]", title):
        if re.sub(r"\W", "", q) not in re.sub(r"\W", "", F): stop.append(f"재료에 없는 말을 따옴표로 썼음: {q}")
    if m := re.search(CURE, title + " " + lead): stop.append(f"효과를 단정한 말: {m[0]}")
    if (m := re.search(LOUD, title)) and m[0] not in F: look.append(f"꾸밈말 '{m[0]}'을 빼도 뜻이 남는지 볼 것. 빼서 심심하면 소재가 약한 것")
    if (m := re.search(HIDE, title)) and lead:
        new = stem(lead[:200]) - stem(title)
        if len(new) < 4: look.append("제목이 감춘 답이 첫머리에 안 보임")
    elif m: look.append("답을 감췄음. 첫 두 문장에서 답하는지 확인할 것")
    if not stem(title) & stem(F): stop.append("재료의 낱말이 하나도 없음. 아무 소재에나 붙는 제목")
    if recent:
        s = shape(title); same = sum(shape(r) == s for r in recent[-10:])
        if same >= 3: look.append(f"최근 {len(recent[-10:])}개 중 {same}개와 같은 꼴")
        if any(len(stem(title) & stem(r)) / max(1, len(stem(title))) >= .7 for r in recent[-10:]): look.append("최근 제목과 낱말이 거의 같음")
    if len(title) > 60: look.append(f"{len(title)}자. 휴대폰에서 뒤가 잘림")
    return dict(stop=stop, look=look)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--title", required=True); ap.add_argument("--facts", required=True); ap.add_argument("--lead", default=""); ap.add_argument("--recent", default=""); ap.add_argument("--cat", default=""); a = ap.parse_args()
    L = lambda p: [re.sub(r"^\s*(-\s*)?(\[[a-z,\s]+\]\s*)?", "", l).strip() for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()] if p else []
    r = check(a.title, L(a.facts), a.lead, L(a.recent), a.cat); print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(bool(r["stop"]))
