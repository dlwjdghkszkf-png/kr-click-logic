"""분야별로 읽힌 까닭을 모은다: 가짜 독자의 판단이 실제 조회와 맞는지 검산 → 맞는 것만 근거로 남긴다."""
import collections, json, random, statistics as st
from collect import WORK
from readers import PULL


def tidy(z):
    """독자 네 명이 따로 적어 온 답을 하나로: 수는 평균, 힘은 두 명 이상 고른 것, 나머지는 가장 많이 나온 말."""
    if isinstance(z["pay"], list): z["pay"] = st.mean(z["pay"])
    if any(isinstance(x, list) for x in z["pull"]):
        c = collections.Counter(k for x in z["pull"] for k in (x if isinstance(x, list) else [x])); z["pull"] = [k for k, n in c.most_common(3) if n >= 2]
    for k in ("first", "photo", "focus", "kind", "block", "mind", "turn", "after"):
        if isinstance(z.get(k), list): c = collections.Counter(x for x in z[k] if x); z[k] = c.most_common(1)[0][0] if c else ""


def chance(d):
    """짝마다 부호를 뒤집어 본 우연 확률."""
    m = abs(sum(d)); return sum(abs(sum(random.choice((1, -1)) * x for x in d)) >= m for _ in range(1000)) / 1000


def main():
    A = {(r["pid"], r["grp"]): r for r in json.loads((WORK / "pairs.json").read_text())}; Z = {}
    for f in (WORK / "reads").glob("*.json"):
        for z in json.loads(f.read_text()):
            tidy(z)
            Z[(z["pid"], z["grp"])] = z
    S = collections.defaultdict(list)
    for (p, g) in Z:
        if g == "top" and (p, "rest") in Z: S[p.rsplit("-", 1)[0]].append(p)
    out = {}; tot = []; random.seed(4)
    for s, P in S.items():
        cl = lambda p, g: sum(map(int, Z[(p, g)]["click"])); d = [cl(p, "top") - cl(p, "rest") for p in P]; hit = st.mean(1 if x > 0 else .5 if x == 0 else 0 for x in d); tot += d
        share = lambda g, k: 100 * st.mean(k in Z[(p, g)]["pull"] for p in P); pull = {k: (round(share("top", k)), round(share("rest", k)), chance([(k in Z[(p, "top")]["pull"]) - (k in Z[(p, "rest")]["pull"]) for p in P])) for k in PULL}
        cnt = lambda g, k, n=6: collections.Counter(str(Z[(p, g)].get(k) or "") for p in P).most_common(n); num = lambda g, f: [v for p in P if (v := f(A[(p, g)])) is not None]
        com = {g: st.median(num(g, lambda r: r["ncom"]) or [0]) for g in ("top", "rest")}; who = [A[(p, "top")]["who"] for p in P if A[(p, "top")].get("who")]; old = collections.Counter(); [old.update(w["old"]) for w in who]; T = sum(old.values()) or 1
        rx = collections.Counter(); [rx.update(A[(p, "top")]["react"]) for p in P]; rt = sum(rx.values()) or 1
        out[s] = dict(pairs=len(P), reader_hit=round(100 * hit), hit_p=chance(d), click=(round(st.mean(cl(p, "top") for p in P), 2), round(st.mean(cl(p, "rest") for p in P), 2)), pull=pull, first=cnt("top", "first"), photo=dict(top=cnt("top", "photo"), rest=cnt("rest", "photo")), pay=(round(st.mean(Z[(p, "top")]["pay"] for p in P), 2), round(st.mean(Z[(p, "rest")]["pay"] for p in P), 2)),
                      pick=tuple(round(100 * st.mean(A[(p, g)]["pick"] for p in P)) for g in ("top", "rest")), comments=com, male=round(st.mean(w["male"] for w in who)) if who else None, old={k: round(100 * v / T) for k, v in sorted(old.items())}, react={k: round(100 * v / rt) for k, v in rx.most_common(4)}, nwho=len(who), body=tuple(round(st.median(len(A[(p, g)]["body"]) for p in P)) for g in ("top", "rest")))
        o = out[s]; print(f"\n### {s} 짝 {o['pairs']} | 가짜 독자가 맞힌 비율 {o['reader_hit']}% (우연 {o['hit_p']:.2f}) | 누름 {o['click']} | PICK {o['pick']} | 댓글 중앙 {com} | 남성 {o['male']}% 나이 {o['old']} (n{o['nwho']}) | 반응 {o['react']}")
        print("  힘(많이 본:나머지):", ", ".join(f"{k} {a}:{b}" + ("*" if c < .1 else "") for k, (a, b, c) in sorted(pull.items(), key=lambda i: -(i[1][0] - i[1][1])) if a - b >= 8)); print("  반대로:", ", ".join(f"{k} {a}:{b}" + ("*" if c < .1 else "") for k, (a, b, c) in pull.items() if b - a >= 8))
        print("  눈 먼저:", o["first"], "| 사진", o["photo"]["top"], "↔", o["photo"]["rest"], "| 기대 채움", o["pay"], "| 본문 길이", o["body"]); print("  갈래:", ", ".join(k for k, _ in cnt("top", "kind", 24))); print("  지나친 까닭:", ", ".join(k for k, _ in cnt("rest", "block", 12) if k))
    n = [1 if x > 0 else .5 if x == 0 else 0 for x in tot]; bs = sorted(st.mean(random.choices(n, k=len(n))) for _ in range(2000)); print(f"\n전체 {len(n)}짝 맞힘 {100*st.mean(n):.0f}% (95% 구간 {100*bs[50]:.0f}~{100*bs[1949]:.0f}%)"); out["_all"] = dict(pairs=len(n), hit=round(100 * st.mean(n)), ci=(round(100 * bs[50]), round(100 * bs[1949])))
    (WORK / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
