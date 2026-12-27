"""python3 -m unittest discover tests"""
import json, re, sys, tempfile, unittest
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


class Thumb(unittest.TestCase):
    def test_same_photo_is_kept_once(self):
        import tempfile; from pathlib import Path; from PIL import Image; from thumb import unique
        with tempfile.TemporaryDirectory() as d:
            P = [Path(d) / f"{n}.png" for n in "abc"]; g = Image.linear_gradient("L"); g.save(P[0]); g.resize((300, 300)).save(P[1]); g.rotate(180).save(P[2])
            self.assertEqual(unique(P), [P[0], P[2]])

    def test_verdict_says_when_nothing_fits_or_it_is_a_tie(self):
        from thumb import verdict; x = lambda w, h="맞음", t="덧붙임": dict(win=w, has=h, tie=t)
        self.assertIn("새로 구한다", verdict([x(70, "다른 것"), x(60, "맞음", "딴것")])); self.assertIn("위 2장", verdict([x(70), x(62), x(30)])); self.assertEqual(verdict([x(90), x(50)]), "뚜렷한 1위")


class Body(unittest.TestCase):
    MD = "# 화분 물 주기, 며칠마다?\n\n[사진1]\n\n이 포스팅은 쿠팡 파트너스 활동의 일환으로 수수료를 제공받습니다.\n\n안녕하세요, 초록집이에요 🌱\n\n물은 7일마다 주고 있어요.\n잎이 한 장 떨어진 뒤로 바꿨어요.\n\n> 흙부터 봐요\n· 겉흙 : 손가락 한 마디\n흙이 이틀이 지나도 젖어 있었고 그래서 저는 물을 줄였는데 그 뒤로는 괜찮아졌어요.\n**물보다 흙이 먼저예요.**\n"

    def fake(self, to="흙이 이틀이 지나도 젖어 있었어요. 물을 줄이니 괜찮아졌어요.", better=("B", "A"), changed="[]"):
        n = {"i": 0}
        def ask(p, img=None):
            if "한 번에 안 들어오는" in p: return json.dumps([dict(n=int(re.search(r"\[(\d+)\] 흙이", p)[1]), to=to, why="길다")], ensure_ascii=False)
            if "두 가지로 썼다" in p: return '["B"]' if re.search(r"B: " + re.escape(to), p) else '["A"]' if better == ("B", "A") else '["B"]'
            if "앞 글과 고친 글" in p: return changed
            raise AssertionError(p[:60])
        return ask

    def test_changes_only_the_picked_line(self):
        from body import polish
        r = polish(self.MD, ask=self.fake()); a, b = self.MD.split("\n"), r["text"].split("\n"); self.assertEqual(len(a), len(b))
        self.assertEqual([k for k, (x, y) in enumerate(zip(a, b)) if x != y], [next(k for k, x in enumerate(a) if x.startswith("흙이 이틀"))])

    def test_reverts_new_numbers_tone_worse_and_changed_meaning(self):
        from body import polish
        for kw in (dict(to="흙이 3일이 지나도 젖어 있었어요."), dict(to='흙이 이틀이 지나도 "축축"했어요.'), dict(to="흙이 이틀이 지나도 젖어 있었다."), dict(better=("B", "B")), dict(changed="[1]")):
            r = polish(self.MD, ask=self.fake(**kw)); self.assertEqual((r["text"], r["changes"], len(r["dropped"])), (self.MD, [], 1), kw)

    def test_never_offers_locked_lines(self):
        from body import parse
        L, _, prose = parse("# 제목\n\n프롬프트: 파일 세 개를 만들어 줘. 표로 정리해 줘.\n**명령어:** npm install something\n> 소제목이 여기 있어요\n오늘은 파일 세 개를 만들어 봤어요.\n이 글은 제휴 활동으로 수수료를 받습니다.")
        self.assertEqual([L[i] for i in prose], ["오늘은 파일 세 개를 만들어 봤어요."])

    def test_review_stops_when_title_is_not_answered(self):
        import body; old = body.ask
        try:
            body.ask = lambda p, i=None: '{"want":"며칠마다","ans":0,"stall":0,"why":"","odd":[],"made":[]}'; self.assertTrue(body.review(self.MD)["stop"])
            body.ask = lambda p, i=None: '{"want":"며칠마다","ans":2,"stall":0,"why":"","odd":[],"made":[]}'; self.assertFalse(body.review(self.MD)["stop"])
        finally: body.ask = old


class ThumbPick(unittest.TestCase):
    def test_choose_ranks_and_sinks_unrelated(self):
        import tempfile, thumb
        from PIL import Image
        old, om = thumb.ask, thumb.machine
        with tempfile.TemporaryDirectory() as d:
            P = [f"{d}/{n}.png" for n in "abc"]; [Image.new("RGB", (300, 200), c).save(p) for p, c in zip(P, ("red", "green", "blue"))]
            try:
                thumb.machine = lambda *a: []
                thumb.ask = lambda p, i=None: '[{"no":1,"see":"빨강","tie":"딴것","fix":""},{"no":2,"see":"초록","tie":"덧붙임","fix":""},{"no":3,"see":"파랑","tie":"제목 그대로","fix":""}]' if "본 대로만" in p else json.dumps(["A"] * int(re.search(r"(\d+)개 출력", p)[1]))
                r = thumb.choose(P, "초록 화분"); self.assertEqual(r[-1]["see"], "빨강"); self.assertEqual({x["win"] for x in r}, {50})
            finally: thumb.ask, thumb.machine = old, om

    def test_every_category_states_photo_and_body_evidence(self):
        from brief import load_cats, section
        for c, v in load_cats().items():
            for h in ("사진", "본문"): self.assertRegex(section(v["body"], h), r"근거:.*믿음 정도: (높음|중간|낮음)", (c, h))



class Cover(unittest.TestCase):
    MD = "# 렉돌 키우기 쉬울까요\n\n렉돌은 안아 주면 몸에 힘을 쭉 빼고 늘어져요. 그래서 봉제인형이라는 이름이 붙었어요. 하루 20분은 놀아 줘야 해요."

    def c(self, **k): return {**dict(title="렉돌 키우기 전에 알아 두면 좋은 한 가지 버릇", big="안으면 힘을 쭉 뺀다", small="그래서 렉돌", feel="신기함", fact="힘을 뺀다", next="왜?"), "from": "안아 주면 몸에 힘을 쭉 빼고 늘어져요", **k}

    def test_stops_labels_invented_numbers_and_missing_keyword(self):
        import cover
        self.assertEqual(cover.stops(self.c(), self.MD, "렉돌"), [])
        for k in (dict(small="진짜 이유는?"), dict(small="15년 산다"), dict(title="고양이를 키우기 전에 알아 두면 좋은 버릇 하나"), {"from": "글에 없는 문장을 근거로 적었다"}, dict(big="힘을 쭉 빼고 늘어지는 아주 긴 글자")):
            self.assertTrue(cover.stops(self.c(**k), self.MD, "렉돌"), k)

    def test_fixed_title_is_kept_and_unrelated_text_is_dropped(self):
        import cover
        def ask(p, i=None):
            if '"off"' in p: return json.dumps([dict(n=1, feel="신기함", false=False, off=False, odd=False), dict(n=2, feel="겁", false=False, off=True, odd=False)])
            if "손가락이 멈추는" in p: return "[1]"
            if "친구가 폰을" in p: return json.dumps([dict(n=i, say="왜?", kind="멈춤") for i in range(1, 9)])
            return json.dumps([self.c(title="딴 제목"), self.c(title="딴 제목", big="밥을 안 먹으면", small="병원에 간다")], ensure_ascii=False) if not self.seen else "[]"
        self.seen = False
        r = cover.make(self.MD, lambda p, i=None: ask(p, i), "렉돌", title="렉돌 키우기 쉬울까요")
        self.assertEqual({x["title"] for x in r["cands"]}, {"렉돌 키우기 쉬울까요"}); self.assertEqual(r["best"]["small"], "그래서 렉돌")
        self.assertIn("주인공 이야기가 아님", [w for x in r["dropped"] for w in x["why"]])

    def test_blind_reaction_drops_nonsense_and_asks_again(self):
        import cover
        calls = []
        def ask(p, i=None):
            if "친구가 폰을" in p: calls.append("react"); return json.dumps([dict(n=int(n), say="뭔 소리야" if "바이올린" in x else "왜 빼?", kind="뭔 소리" if "바이올린" in x else "멈춤") for n, x in re.findall(r"^(\d+)\. (.+)$", p, re.M)])
            if '"off"' in p: return json.dumps([dict(n=1, feel="신기함", false=False, off=False, odd=False)])
            if "[먼저 쓴 안과" in p: calls.append("again"); return json.dumps([self.c()], ensure_ascii=False)
            if '"next"' in p: return json.dumps([self.c(big="바이올린 세 개", small="월요일이 왔다")], ensure_ascii=False)
            return "[]"
        r = cover.make(self.MD, ask, "렉돌", title="렉돌 키우기 쉬울까요")
        self.assertIn("again", calls); self.assertEqual(r["best"]["big"], "안으면 힘을 쭉 뺀다"); self.assertEqual(r["best"]["stop"], 1.0)
        self.assertIn("글을 안 본 사람은 못 알아들음", [w for x in r["dropped"] for w in x["why"]])

    def test_unknown_abbreviations_are_stopped(self):
        import cover
        md = self.MD + " HCM 검사를 받아요."
        self.assertIn("보통 사람이 모르는 줄임말 HCM", cover.stops(self.c(big="다섯 중 하나", small="심장이 HCM"), md, "렉돌")); self.assertEqual(cover.stops(self.c(small="TV 앞의 렉돌"), md, "렉돌"), [])
        self.assertEqual(cover.stops(self.c(small="HCM 있는 렉돌"), md, "렉돌", known="렉돌 HCM 검사"), [])

    def test_lucky_pass_is_shown_to_new_people(self):
        import cover
        n = []
        def ask(p, i=None):
            if "친구가 폰을" in p: n.append(1); ok = len(n) <= 3 or "새로 쓴" in p; return json.dumps([dict(n=int(k), say="왜?" if ok and ("새로" in x or len(n) <= 3) else "그래서?", kind="멈춤" if ok and ("새로" in x or len(n) <= 3) else "그래서?") for k, x in re.findall(r"^(\d+)\. (.+)$", p, re.M)])
            if '"off"' in p: return json.dumps([dict(n=k, feel="신기함", false=False, off=False, odd=False) for k in range(1, 9)])
            if '"next"' in p: return json.dumps([self.c(big="새로 쓴 렉돌")] if "[먼저 쓴 안과" in p else [self.c()], ensure_ascii=False)
            return "[1]"
        r = cover.make(self.MD, ask, "렉돌", title="렉돌 키우기 쉬울까요")
        self.assertEqual(r["best"]["big"], "새로 쓴 렉돌"); self.assertFalse(r["best"]["weak"])

    def test_foreign_units_are_stopped(self):
        import cover
        md = self.MD + " 19파운드가 넘기도 해요."
        self.assertIn("한국에서 안 쓰는 단위", cover.stops(self.c(big="19파운드 넘는데"), md, "렉돌"))

    def test_invented_scene_is_dropped(self):
        import cover
        def ask(p, i=None): return json.dumps([dict(n=1, feel="신기함", base="렉돌은 안아 주면 몸에 힘을 쭉 빼고 늘어져요. 하루 20분은 놀아 줘야 해요.", made=False), dict(n=2, feel="겁", base="렉돌이 어제 갑자기 쓰러졌어요", made=False), dict(n=3, feel="겁", base="하루 20분은 놀아 줘야 해요", made=True)], ensure_ascii=False)
        good, bad = cover.keep([self.c(), self.c(big="어제 쓰러졌다"), self.c(big="20분 놀다 다쳤다")], self.MD, ask)
        self.assertEqual([c["big"] for c in good], ["안으면 힘을 쭉 뺀다"]); self.assertEqual({c["why"][0] for c in bad}, {"글에 없는 장면을 지어냄"})

    def test_recent_shape_gives_way_only_when_close(self):
        import cover
        a, b = dict(shape="scene", place=0.5), dict(shape="hide", place=1.2)
        self.assertEqual(cover.fresh([a, b], ["scene"])["shape"], "hide"); self.assertEqual(cover.fresh([a, dict(b, place=4)], ["scene"])["shape"], "scene"); self.assertEqual(cover.fresh([a, b], [])["shape"], "scene")
        x, y = dict(shape="habit", feel="겁", place=0.5), dict(shape="why", feel="신기함", place=3)
        self.assertEqual(cover.fresh([x, y], [], ["겁"])["feel"], "신기함"); self.assertEqual(cover.fresh([x, y], [], ["신기함"])["feel"], "겁")

    def test_empty_hiding_and_losing_shapes_are_stopped(self):
        import cover
        self.assertTrue(cover.stops(self.c(big="먼저 볼 것", small="따로 있다"), self.MD, "렉돌")); self.assertTrue(cover.stops(self.c(shape="opinion"), self.MD, "렉돌")); self.assertEqual(cover.stops(self.c(shape="scene"), self.MD, "렉돌"), [])


class Layout(unittest.TestCase):
    def test_lines_never_split_a_phrase(self):
        import layouts
        for t, bad in (("안아 든 렉돌", "안아"), ("몸이 축 늘어졌다", "몸이 축"), ("날짜도 한 번에", "날짜도 한"), ("먹은 것 때문에", "먹은"), ("모자 따라 딴 분위기", "모자 따라 딴")):
            for f in (layouts.cuts, layouts.split3): self.assertFalse([c for c in f(t) if len(c) > 1 and c[0] == bad], (t, f(t)))
        self.assertIn(["안아 든", "렉돌"], layouts.cuts("안아 든 렉돌"))

    def test_compound_amounts_stay_whole(self):
        import layouts
        for x, y in (("2만 8천 원이던 집이", "2만 8천 원"), ("1억 2천만 원 벌고", "1억 2천만 원"), ("566원 받았다", "566원"), ("3시간 2분", "3시간"), ("10만 원 5만 원", "10만 원"), ("23명이 팔았다", "23명")): self.assertEqual(layouts.NUM.search(x)[0].strip(), y, x)
        self.assertNotIn("num", layouts.have(["a"], "2만 8천 원이던 집이", "다시 보니 5만 원대", False)); self.assertIn("num", layouts.have(["a"], "퇴직금 0원", "하루 먼저 나가서", False)); self.assertNotIn("num", layouts.have(["a"], "숫자 없음", "", False))      # 크게 뽑은 숫자 뒤에 토씨가 떨어지면 못 읽는다

    def test_side_panel_never_covers_half_a_face(self):
        import layouts, tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.jpg"; Image.new("RGB", (900, 900)).save(p); old = layouts.face
            try:
                layouts.face = lambda _: [.23, .24, .42, .42]; self.assertGreater(layouts.clash("side", p, "옷은 그대로인데", "모자 따라 딴 분위기"), .12); self.assertNotEqual(layouts.choose("flip", [p], "옷은 그대로인데", "모자 따라 딴 분위기"), "side")
                layouts.face = lambda _: [.75, .3, .15, .2]; self.assertEqual(layouts.clash("side", p, "가", "나"), 0)
            finally: layouts.face = old

    def test_choice_needs_material_and_avoids_recent(self):
        import layouts
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            ps = []
            for i in range(4): p = Path(d) / f"{i}.jpg"; Image.new("RGB", (600, 600), (90 + i * 20, 120, 130)).save(p); ps.append(p)
            self.assertEqual(layouts.choose("scene", ps[:1]), "clean")
            self.assertNotIn(layouts.choose("now", ps[:1], "숲에서 태어난", "지금은 공식묘"), ("duo", "strip", "num"))
            self.assertEqual(layouts.choose("now", ps, "숲에서 태어난", "지금은 공식묘"), "duo")
            seen = []
            for _ in range(4): seen.insert(0, layouts.choose("scene", ps, "안아 든 순간", "몸이 늘어졌다", seen))
            self.assertEqual(len(set(seen)), 4)


if __name__ == "__main__": unittest.main()
