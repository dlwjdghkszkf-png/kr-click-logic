"""looks.py 가 적은 것을 실제 순위와 맞춰 본다. python3 scripts/looks_an.py news|blog → work/looks_<자료>.json"""
import collections, json, statistics as st, sys
from collect import WORK
from depth import test


def rows(kind, k): return [z for f in sorted((WORK / "looks").glob(f"{kind}_{k}_*.json")) for z in json.loads(f.read_text())]


def main(k):
    R = json.loads((WORK / {"news": "deep.json", "blog": "blogs.json"}[k]).read_text()); sec = {r["pid"]: r["sec"] for r in R}; out = {}
    D = collections.defaultdict(lambda: collections.defaultdict(list))
    for f in (WORK / "looks").glob(f"duel_{k}_*.json"):
        mode = f.stem.split("_")[-2]
        for z in json.loads(f.read_text()): D[sec[z["pid"]]][mode].append(z["ok"]); D["전체"][mode].append(z["ok"])
    print("맞힌 비율(찍으면 50)"); [print(f"  {s:<8}", {m: f"{100*st.mean(v):.0f}% ({len(v)})" for m, v in sorted(x.items())}) for s, x in D.items()]
    out["duel"] = {s: {m: [round(100 * st.mean(v)), len(v)] for m, v in x.items()} for s, x in D.items()}
    for kind, fields in (("photo", ("show", "face", "one", "tie", "word", "ai")), ("body", ("open", "ans", "hold", "end", "worth"))):
        Z = {(z["pid"], z["grp"]): z for z in rows(kind, k)}; ids = sorted(p for p, g in Z if g == "top" and (p, "rest") in Z); out[kind] = {}
        for s in ["전체", *dict.fromkeys(sec[p] for p in ids)]:
            I = [p for p in ids if s in ("전체", sec[p])]; L = []
            for f in fields:
                for v in collections.Counter(str(Z[(p, g)].get(f)) for p in I for g in ("top", "rest")):
                    a, b = [100 * (str(Z[(p, "top")].get(f)) == v) for p in I], [100 * (str(Z[(p, "rest")].get(f)) == v) for p in I]
                    if max(st.mean(a), st.mean(b)) >= 5: L.append(dict(k=f"{f}={v}", top=round(st.mean(a)), rest=round(st.mean(b)), p=round(test([x - y for x, y in zip(a, b)]), 3)))
            L.sort(key=lambda x: x["p"]); out[kind][s] = dict(n=len(I), rows=L); print(f"[{kind}] {s} {len(I)}짝 | " + ", ".join(f"{x['k']} {x['top']}:{x['rest']}{'**' if x['p'] < .01 else '*' if x['p'] < .05 else ''}" for x in L[:14 if s == '전체' else 6]))
    (WORK / f"looks_{k}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
