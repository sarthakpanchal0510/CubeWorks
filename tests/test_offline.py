"""Offline workflow regressions. Run with python -m unittest discover -s tests."""
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright

ASSET = Path(__file__).resolve().parents[1] / "app/src/main/assets/index.html"
ORIGIN = "https://appassets.androidplatform.net"

class OfflineStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or None
        )

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.context = self.browser.new_context(reduced_motion="reduce")
        self.page = self.context.new_page()
        self.errors = []
        self.requests = []
        self.page.on("pageerror", lambda err: self.errors.append(str(err)))
        def offline(route):
            if route.request.url == ORIGIN + "/index.html":
                route.fulfill(path=ASSET, content_type="text/html")
            else:
                self.requests.append(route.request.url)
                route.abort()
        self.context.route("**/*", offline)
        self.page.set_default_timeout(6000)

    def tearDown(self):
        self.context.close()
        self.assertEqual(self.errors, [])
        self.assertEqual(self.requests, [])

    def open(self, name):
        self.page.goto(ORIGIN + "/index.html#" + name)
        expect(self.page.locator(".nav-link.active")).to_have_attribute("href", "#" + name)

    def test_navigation_and_layout(self):
        p = self.page
        for width in (320, 390, 760, 791, 1280):
            p.set_viewport_size({"width":width,"height":800})
            for route in ("overview","patterns","practice","algorithms","learn","solver"):
                self.open(route)
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"),width,(width,route))
        p.set_viewport_size({"width":390,"height":844})
        self.open("learn")
        p.locator(".skip").focus()
        p.keyboard.press("Enter")
        expect(p.locator("#main")).to_be_focused()
        self.assertTrue(p.url.endswith("#learn"))
        p.locator(".menu-toggle").click()
        expect(p.locator(".nav-link.active")).to_be_focused()
        p.locator("#sidebar [data-guide]").click()
        expect(p.locator("#dialog")).to_be_visible()
        self.assertTrue(p.evaluate("cubeWorksBack()"))
        expect(p.locator("#dialog")).to_be_hidden()
        self.assertTrue(p.evaluate("cubeWorksBack()"))
        expect(p.locator(".menu-toggle")).to_be_focused()
        self.assertTrue(p.locator("#sidebar").evaluate("el=>el.inert"))
        self.assertFalse(p.evaluate("cubeWorksBack()"))
        expect(p.locator("a[href='/downloads/CubeWorks-Offline.html']")).to_have_count(1)

    def test_solver_and_playback(self):
        p = self.page
        self.open("solver")
        for size in (2,3):
            p.locator(f'[data-size="{size}"]').click()
            p.locator("[data-solve]").click()
            expect(p.locator(".sv-status")).to_contain_text("already solved",timeout=30000)
            p.locator('[data-color="U"]').click()
            p.locator('[data-sticker="0"]').click()
            p.locator("[data-solve]").click()
            expect(p.locator(".sv-status")).to_contain_text("color counts")
            p.locator("[data-undo]").click()
            p.locator("[data-example]").click()
            p.reload()
            expect(p.locator(f'[data-size="{size}"]')).to_have_attribute("aria-pressed","true")
            p.locator("[data-solve]").click()
            expect(p.locator(".sv-status")).to_contain_text("verified solution",timeout=60000)
            p.locator(".sv-results [data-play]").first.click()
            p.locator(".move-chips button").last.click()
            expect(p.locator(".play-instruction")).to_have_text("Sequence complete.")
            state = p.locator("#dialog cube-art").get_attribute("state")
            area = size*size
            faces = [state[i:i+area] for i in range(0,len(state),area)]
            self.assertEqual(len(faces),6)
            self.assertTrue(all(len(set(face))==1 for face in faces))
            self.assertEqual(len(set(faces)),6)
            p.locator(".dialog-close").click()

    def test_timer_inspection_and_history(self):
        p = self.page
        self.open("practice")
        p.clock.install()
        p.locator(".pr-inspect input").check()
        pad = p.locator(".pr-pad")
        scramble = p.locator(".pr-scramble").inner_text()
        pad.click()
        p.locator(".pr-cancel").click()
        expect(p.locator(".pr-scramble")).to_have_text(scramble)
        expect(p.locator(".pr-record")).to_have_count(0)
        for elapsed, penalty in [(14000,"OK"),(16000,"+2"),(18000,"DNF")]:
            pad.focus()
            p.keyboard.press("Space")
            p.clock.fast_forward(elapsed)
            p.keyboard.press("Space")
            p.clock.fast_forward(1200)
            p.keyboard.press("Space")
            expect(p.locator(".pr-state")).to_have_text("Solve recorded")
            self.assertEqual(p.evaluate('JSON.parse(localStorage.getItem("cubeworks.practice.v1")).at(-1).penalty'),penalty)
        p.reload()
        expect(p.locator(".pr-record")).to_have_count(3)
        p.locator(".pr-record summary").first.click()
        p.locator(".pr-record select").first.select_option("OK")
        p.locator(".pr-record summary").first.click()
        p.locator(".pr-delete").first.click()
        expect(p.locator(".pr-record")).to_have_count(2)
        p.locator(".pr-undo").click()
        expect(p.locator(".pr-record")).to_have_count(3)

    def test_existing_history_and_averages(self):
        p = self.page
        self.open("practice")
        p.evaluate("""() => {
            const records = Array.from({length:12}, (_,i) => ({
                id:String(i), ms:(i+1)*1000, date:i*1000, size:3, penalty:"OK", scramble:"R U"
            }));
            records.push({...records[0], id:"other-puzzle", size:2});
            localStorage.setItem("cubeworks.practice.v1", JSON.stringify(records));
        }""")
        p.reload()
        stats = p.locator(".pr-stats strong")
        self.assertEqual(stats.all_text_contents(), ["1.00","10.00","6.50","12"])
        for index in (0,1):
            row = p.locator(".pr-record").nth(index)
            row.locator("summary").click()
            row.locator("select").select_option("DNF")
        self.assertEqual(stats.all_text_contents(), ["1.00","DNF","DNF","12"])
        p.locator(".pr-puzzle select").select_option("2")
        self.assertEqual(stats.all_text_contents(), ["1.00","—","—","1"])

    def test_unavailable_storage_and_uuid(self):
        p = self.page
        p.add_init_script("""Storage.prototype.setItem = () => {throw new Error("Storage unavailable")};
                             Object.defineProperty(crypto,"randomUUID",{value:undefined});""")
        self.open("practice")
        p.locator(".pr-pad").click()
        p.locator(".pr-pad").click()
        expect(p.locator(".pr-notice")).to_contain_text("kept for this visit")
        self.open("learn")
        self.open("practice")
        expect(p.locator(".pr-record")).to_have_count(1)

    def test_lessons_cases_and_patterns(self):
        p = self.page
        self.open("learn")
        p.locator("[data-done]").click()
        p.reload()
        expect(p.locator(".ed-count")).to_contain_text("1 of 8")
        expect(p.locator("[aria-current='step']")).to_have_attribute("data-lesson","1")
        self.open("algorithms")
        p.locator("[data-group='PLL']").click()
        p.locator('input[type="search"]').fill("T Perm")
        case = p.locator("[data-case]").first
        case.locator("[data-save]").click()
        p.reload()
        p.locator("[data-group='Saved']").click()
        expect(p.locator("[data-case]")).to_have_count(1)
        p.locator("[data-watch]").click()
        expect(p.locator("#dialog")).to_be_visible()
        p.keyboard.press("Escape")
        self.open("patterns")
        p.locator("[data-pattern='0']").click()
        p.locator("[data-action='challenge']").click()
        p.locator('[data-suffix="2"]').click()
        for face in "UDRLFB":
            p.locator(f'.pat-modal[open] [data-face="{face}"]').click()
        expect(p.locator("[data-feedback]")).to_contain_text("New personal best")

    def test_added_pattern_build_undo_and_memory(self):
        p = self.page
        self.open("patterns")
        expected = {
            "Anaconda": "FUFUUFFFFUUUURRURURRRFFRRFRBDBBDDBBBDLDDLLDDDLBLBBLLLL",
            "Zig Zag": "UUBFUBFUURUURRRFFRLLFFFFFDDDRRDDDLLDLUULLLBBLRRBBBBBDD",
            "Gift Box": "DUDUUUDUDBRFBRFBRFRFLRFLRFLUDUDDDUDUFLBFLBFLBLBRLBRLBR",
        }
        solved = "".join(face * 9 for face in "URFDLB")
        for name, target in expected.items():
            with self.subTest(pattern=name):
                card = p.locator("[data-pattern]").filter(has=p.get_by_role("heading",name=name,exact=True))
                expect(card.locator("cube-art")).to_have_attribute("state",target)
                card.click()
                moves = p.locator(".pat-recipe code").inner_text().split()
                for action, final_state in [("guide",target),("undo",solved)]:
                    p.locator(f'[data-action="{action}"]').click()
                    p.locator(".move-chips button").last.click()
                    expect(p.locator("#dialog cube-art")).to_have_attribute("state",final_state)
                    p.locator(".dialog-close").click()
                    card.click()
                p.locator("[data-action='challenge']").click()
                challenge = p.locator(".pat-modal[open]")
                for move in moves:
                    challenge.locator(f'[data-suffix="{move[1:]}"]').click()
                    challenge.locator(f'[data-face="{move[0]}"]').click()
                expect(challenge.locator("[data-feedback]")).to_contain_text("Pattern complete")
                challenge.locator(".pat-close").click()

    def test_advanced_method_walkthroughs(self):
        p = self.page
        self.open("learn")
        p.locator("[data-done]").click()
        p.get_by_role("link",name="Speedcubing methods").click()
        expect(p.locator("[data-profile]")).to_have_count(5)
        solved = "".join(c * 9 for c in "DLFURB")  # yellow up, green front
        edges = ((5,10),(7,19),(3,37),(1,46),(32,16),(28,25),
                 (30,43),(34,52),(23,12),(21,41),(50,39),(48,14))
        def oriented(state):
            for i,j in edges:
                pair = state[i]+state[j]
                reference = "UD" if set(pair)&set("UD") else "FB"
                if state[i] not in reference:
                    return False
            return True
        def aligned(state,indices):
            return all(state[i]==solved[i] for i in indices)
        cross = [28,30,32,34,16,25,43,52]
        left = [39,40,41,42,43,44,21,24,50,53,27,30,33]
        right = [12,13,14,15,16,17,23,26,48,51,29,32,35]
        f2l = [i for i in range(9,54) if i//9==3 or i%9>=3]
        corners = [0,2,6,8,9,11,18,20,36,38,45,47]
        for key, count in [("cfop",4),("roux",4),("zz",4),("zb",3),("petrus",5)]:
            p.locator(f'[data-profile="{key}"]').click()
            p.locator(f'a[href="#learn/{key}"]').click()
            boundary = None
            for stage in range(count):
                cubes=p.locator(".method-states cube-art")
                start,end=[cubes.nth(i).get_attribute("state") for i in (0,1)]
                if boundary is not None:self.assertEqual(start,boundary)
                self.assertNotEqual(start,end)
                p.locator("[data-run-stage]").click()
                art=p.locator("#dialog cube-art")
                expect(art).to_have_attribute("state",start)
                p.locator(".move-chips button").last.click()
                expect(art).to_have_attribute("state",end)
                p.locator(".dialog-close").click()
                if (key,stage)==("cfop",0):self.assertTrue(aligned(end,cross))
                if (key,stage) in [("cfop",1),("zz",2),("zb",1)]:self.assertTrue(aligned(end,f2l))
                if (key,stage)==("cfop",2):self.assertEqual(end[:9],solved[:9])
                if key=="roux":
                    self.assertTrue(aligned(end,left))
                    if stage>=1:self.assertTrue(aligned(end,right))
                    if stage>=2:self.assertTrue(aligned(end,corners))
                if key=="zz":
                    self.assertTrue(oriented(end))
                    self.assertTrue(aligned(end,[28,25,34,52]))
                    if stage==0:self.assertFalse(oriented(start))
                    if stage==1:self.assertTrue(aligned(end,left))
                if (key,stage)==("zb",0):
                    # All F2L pieces except the FR pair are solved.
                    self.assertTrue(aligned(end,set(f2l)-{23,12,29,26,15}))
                    self.assertFalse(aligned(end,f2l))
                if (key,stage)==("zb",1):
                    self.assertFalse(oriented(start))
                    self.assertTrue(oriented(end))
                if key=="petrus":
                    small=[33,53,42,30,43,34,52,50,39]
                    big=small+[27,44,24,21,41,28,25]
                    self.assertTrue(aligned(end,small))
                    if stage>=1:self.assertTrue(aligned(end,big))
                    if stage>=2:self.assertTrue(oriented(end))
                    if stage>=3:self.assertTrue(aligned(end,f2l))
                boundary=end
                p.locator("[data-method-done]").click()
            self.assertEqual(boundary,solved)
            p.reload()
            expect(p.locator(".method-progress span")).to_have_text(f"{count} of {count} complete")
            p.get_by_role("link",name="‹ Speedcubing methods").click()
        p.get_by_role("link",name="‹ Learning paths").click()
        expect(p.locator(".ed-count")).to_have_text("1 of 8 complete")
