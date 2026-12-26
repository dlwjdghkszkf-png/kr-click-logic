"""python3 -m unittest discover tests"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from brief import build, load_cats, render, section
from check import check
from pick import rank
from draft import write, choose, calm
from pulls import PULLS
HEAD = ("왜 멈추나", "갈래별 쓰는 법", "제목", "사진", "본문", "하지 말 것", "근거")


class T(unittest.TestCase):
    def test_categories_complete(self):
        c = load_cats(); self.assertEqual(len(c), 9)
        for n, v in c.items():
            self.assertTrue(set(v["pulls"]) <= set(PULLS), n)
            for h in HEAD: self.assertTrue(section(v["body"], h), f"{n}: {h}")

    def test_detects_mixed_topic(self):
        m = build("배우의 혈당 관리", ["배우 A씨는 공복 혈당이 높아 식단을 바꿨다", "드라마 촬영 중 체중을 6kg 감량했다"])["mix"]; self.assertEqual(max(m, key=m.get), "건강"); self.assertIn("연예", m)

    def test_only_uses_pulls_with_material(self):
        b = build("새 청소기", ["[use] 필터는 3개월마다 바꾼다"], cat="생활문화"); self.assertEqual([p["id"] for p in b["pulls"]], ["use"])

    def test_no_material_says_so(self): self.assertIn("없음", render(build("무언가", ["평범한 문장"], cat="경제")))

    def test_unknown_format_and_category(self):
        self.assertIn("다섯 가지", build("주제", ["사실"], fmt="전광판", cat="세계")["format_rule"])
        with self.assertRaises(SystemExit): build("주제", ["사실"], cat="없는분야")

    def test_same_material_differs_by_category(self):
        f = ["[size] 5000만원이 27억이 됐다", "[news] 어제 계약이 확정됐다"]; self.assertNotEqual(build("t", f, cat="경제")["pulls"][0]["id"], build("t", f, cat="스포츠")["pulls"][0]["id"])

    def test_check_blocks_invented(self):
        f = ["김씨는 커피를 하루 3잔 마셨다"]
        self.assertTrue(check("커피 5잔 마신 김씨", f)["stop"]); self.assertTrue(check('김씨 "죽을 뻔했다" 커피', f)["stop"]); self.assertTrue(check("커피로 당뇨 완치", f)["stop"]); self.assertFalse(check("커피 하루 3잔 마신 김씨", f)["stop"])

    def test_check_generic_and_repeat(self):
        self.assertTrue(check("모두가 놀란 바로 그 순간", ["커피를 마셨다"])["stop"]); r = ["“가” 나…다", "“라” 마…바", "“사” 아…자"]; self.assertTrue(any("같은 꼴" in x for x in check("“커피” 마셨다…끝", ["“커피” 마셨다"], recent=r)["look"]))

    def test_pick_orders_and_cancels_position_bias(self):
        import re as R
        longer = lambda q: str(["A" if len(a) > len(b) else "B" for a, b in R.findall(r"A: (.*)\n   B: (.*)", q)]).replace("'", '"')
        self.assertEqual([x["text"] for x in rank(["가", "가나다", "가나"], longer)], ["가나다", "가나", "가"])
        always_a = lambda q: str(["A"] * len(R.findall(r"A: ", q))).replace("'", '"'); self.assertEqual({x["win"] for x in rank(["가", "나", "다"], always_a)}, {50})

    def test_draft_mixes_free_and_angles_and_drops_bad(self):
        F = ["배우가 8개월 동안 11kg을 줄였다", "밤 9시 이후 라면부터 끊었다"]
        def fake(p):
            if "angle" in p: return '[{"angle":"달라진 몸","text":"라면부터 끊었다는 배우"},{"angle":"달라진 몸","text":"배우가 30kg을 줄였다"}]'
            if "소리 내어" in p: return '[{"n":1,"why":"어색"}]'
            if "A: " in p: return str(["A"] * p.count(" A: ") or ["A"]).replace("'", '"')
            return '["배우가 줄인 11kg","밤 9시 라면을 끊은 배우"]'
        _, c = write("배우 감량", F, "쇼츠", "건강:1", "", fake); self.assertEqual({x["angle"] for x in c}, {"기준 없이", "달라진 몸"})
        best = choose(c, F, fake); texts = [x["text"] for x in best]
        self.assertNotIn("배우가 30kg을 줄였다", texts); self.assertEqual(texts[-1], "배우가 줄인 11kg")

    def test_naver_style_names_and_every_category_has_examples(self):
        self.assertEqual(list(build("정수기", ["높이를 3단계로 바꾼다"], "", "생활/문화:1")["mix"]), ["생활문화"])
        from brief import load_cats, section
        for c, v in load_cats().items(): self.assertGreaterEqual(section(v["body"], "바꿔 쓰기").count(" → "), 4, c)
        self.assertIn("가장 구체적인 것", build("x", ["y"])["steps"])

    def test_calm_only_reorders_close_and_unflagged(self):
        b = [dict(text="가", win=90), dict(text="나", win=80), dict(text="다", win=80, odd="어색"), dict(text="라", win=20)]
        self.assertEqual([x["text"] for x in calm(b, lambda p: "[2]")], ["나", "가", "다", "라"]); self.assertEqual(calm(b, lambda p: "[9]"), b); self.assertEqual(calm([], None), [])


if __name__ == "__main__": unittest.main()
