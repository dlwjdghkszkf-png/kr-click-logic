"""본문의 몫: 누른 뒤에 무엇이 남았나. 많이 본 기사끼리만 놓고 조회 1,000회당 댓글·반응이 많은 쪽과 적은 쪽을 가른다.

조회는 본문을 읽기 전에 생기므로 본문이 좋아서 조회가 늘었다고 말할 수 없다. 그래서 조회가 아니라 조회당 반응을 본다.
python3 scripts/kept.py → work/kept.json
"""
import json, statistics as st
import numpy as np
from collect import WORK
from depth import body

R = [r for r in json.loads((WORK / "deep.json").read_text()) if r["grp"] == "top" and r.get("views") and len(r.get("lines") or "") > 200]; rng = np.random.default_rng(5); out = {}
L = {(z["pid"], z["grp"]): z for f in (WORK / "looks").glob("body_news_*.json") for z in json.loads(f.read_text())}
for s in ["전체", *dict.fromkeys(r["sec"] for r in R)]:
    x = [r for r in R if s in ("전체", r["sec"])]
    if len(x) < 25: print(s, len(x), "모자람"); continue
    F = [body(r["title"], r["lines"]) for r in x]; res = []
    for name, y in (("댓글", [(r["ncom"] or 0) for r in x]), ("반응", [sum((r.get("react") or {}).values()) for r in x])):
        y = np.log1p([1000 * a / r["views"] for a, r in zip(y, x)]); y = y - np.array([np.mean([b for b, q in zip(y, x) if q["sec"] == r["sec"]]) for r in x])
        if y.std() < 1e-9: continue  # 댓글을 닫아 둔 분야
        for k in F[0]:
            v = np.array([f.get(k, np.nan) for f in F], float); ok = ~np.isnan(v)
            if ok.sum() < 25 or np.nanstd(v) == 0: continue
            v = v[ok]; w = y[ok]; q = v.argsort().argsort().astype(float); c = np.corrcoef(q, w)[0, 1]; p = float(np.mean([abs(np.corrcoef(q, rng.permutation(w))[0, 1]) >= abs(c) for _ in range(500)])); res.append(dict(y=name, k=k, r=round(float(c), 2), p=round(p, 3), n=int(ok.sum())))
        for fld in ("open", "ans", "hold", "end", "worth"):
            for val in {str(L[(r["pid"], "top")].get(fld)) for r in x if (r["pid"], "top") in L}:
                m = np.array([str(L[(r["pid"], "top")].get(fld)) == val if (r["pid"], "top") in L else np.nan for r in x], float); ok = ~np.isnan(m)
                if ok.sum() < 25 or not 6 <= np.nansum(m) <= ok.sum() - 6: continue
                a, b = y[ok][m[ok] == 1], y[ok][m[ok] == 0]; d = a.mean() - b.mean(); al = y[ok]; n = len(a); p = float(np.mean([abs((lambda t: t[:n].mean() - t[n:].mean())(rng.permutation(al))) >= abs(d) for _ in range(500)])); res.append(dict(y=name, k=f"{fld}={val}", r=round(float(d), 2), p=round(p, 3), n=int(ok.sum())))
    res.sort(key=lambda z: z["p"]); out[s] = res; print(s, len(x), "|", ", ".join(f"{z['y']}:{z['k']} {z['r']:+}{'**' if z['p'] < .01 else '*'}" for z in res if z["p"] < .05))
(WORK / "kept.json").write_text(json.dumps(out, ensure_ascii=False))
