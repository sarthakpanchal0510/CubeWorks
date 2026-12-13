"""Scoped learning masks, real sticker movement, animation, and saved preferences."""
import os
from pathlib import Path
import unittest
from playwright.sync_api import sync_playwright, expect

ASSET=Path(__file__).resolve().parents[1]/"app/src/main/assets/index.html"
URL="https://study.test/"
class LearningViews(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw=sync_playwright().start()
        cls.browser=cls.pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        cls.html=ASSET.read_text().replace("Rn();})();","Rn();window.viewQA={le,ke,studyMask,studyPos,methodCourses,stageKeys,caseRows,prepareCase,Xn};})();")
    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
    def setUp(self):
        self.ctx=self.browser.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
        self.p=self.ctx.new_page()
        self.errors=[]
        self.p.on("pageerror",lambda e:self.errors.append(str(e)))
        self.ctx.route("**/*",lambda r:r.fulfill(body=self.html,content_type="text/html") if r.request.url==URL else r.abort())
    def tearDown(self):
        self.ctx.close()
        self.assertEqual(self.errors,[])

    def test_f2l_views_follow_the_pair_and_hold_the_frame(self):
        p=self.p
        p.goto(URL+"#learn/cfop/f2l")
        p.locator(".visual-case").first.click()
        detail=p.locator(".case-inspector")
        expect(detail.get_by_role("button",name="First two layers")).to_have_attribute("aria-pressed","true")
        detail.locator(".case-answer summary").click()
        detail.locator("[data-play-case]").click()
        dlg=p.locator("#dialog")
        cube=dlg.locator("cube-art")
        start=cube.get_attribute("study-mask")
        self.assertEqual(sum(int(c)&1 for c in start),5)
        self.assertEqual(sum(bool(int(c)&2) for c in start),34)
        cube.focus()
        p.keyboard.press("ArrowLeft")
        dlg.locator(".move-chips button").nth(1).click()
        moves=dlg.locator(".move-chips button").all_text_contents()
        model=cube.get_attribute("state")
        def pose():return cube.evaluate("c=>[c.yaw,c.pitch]")
        initial_pose=pose()
        expected=p.evaluate("([mask,turns])=>viewQA.le(mask,turns)",[start,moves[:2]])
        self.assertEqual(cube.get_attribute("study-mask"),expected)
        def grays():
            return cube.evaluate("c=>c.cube.cubies.flatMap(p=>p.colors).filter(col=>String(col)==='80,88,98').length")
        for name,gray in [("Pair only",49),("First two layers",20),("Full cube",0)]:
            dlg.get_by_role("button",name=name,exact=True).click()
            self.assertEqual(grays(),gray)
            self.assertEqual(cube.get_attribute("state"),model)
            self.assertEqual(pose(),initial_pose)
            expect(dlg.locator(".play-count")).to_contain_text("Move 2 of")
        dlg.get_by_role("button",name="Previous move").click()
        expect(dlg.locator(".play-count")).to_contain_text("Move 1 of")
        self.assertEqual(cube.get_attribute("study-mask"),p.evaluate("([m,t])=>viewQA.le(m,t)",[start,moves[0]]))
        dlg.locator(".dialog-close").click()
        expect(detail.get_by_role("button",name="Full cube")).to_have_attribute("aria-pressed","true")
        p.reload()
        expect(p.locator(".stage-cases .study-toggle").get_by_role("button",name="Full cube").first).to_have_attribute("aria-pressed","true")

    def test_scope_and_recognition_cards(self):
        p=self.p
        p.goto(URL+"#algorithms")
        p.locator('[data-group="OLL"]').click()
        scope=p.locator(".ed-case-vis").first
        expect(scope.locator(".case-rim")).to_be_visible()
        p.get_by_role("button",name="Full cube",exact=True).click()
        expect(scope.locator("cube-art")).to_be_visible()
        expect(scope.locator(".case-rim")).to_be_hidden()
        p.locator("[data-watch]").first.click()
        expect(p.locator("#dialog .study-toggle")).to_be_visible()
        p.locator(".dialog-close").click()
        p.goto(URL+"#learn")
        expect(p.locator(".lesson-cube-study cube-art")).to_be_visible()
        p.locator('[data-demo="main"]').click()
        expect(p.locator("#dialog .study-toggle")).to_be_visible()
        p.locator(".dialog-close").click()
        for route in ["overview","solver","patterns","practice"]:
            p.goto(URL+"#"+route)
            self.assertEqual(p.locator(".study-toggle, cube-art[study-mask]").count(),0,route)

    def test_all_practice_positions_have_meaningful_masks(self):
        self.p.goto(URL+"#learn/methods")
        failures=self.p.evaluate("""()=>{
            const {methodCourses,stageKeys,caseRows,prepareCase,studyPos,le}=viewQA, failures=[];
            for(const c of methodCourses)for(const [i,type] of stageKeys[c.key].entries()){
              for(const row of caseRows(type))for(const [v,moves] of row.formulas.entries()){
                const pos=prepareCase(c,i,row,v), mask=studyPos(pos,row);
                const focus=Array.from(mask,x=>Number(x)&1).filter(Boolean).length,
                      stage=Array.from(mask,x=>Number(x)&2).filter(Boolean).length;
                if(!focus||!stage||stage>=54||focus>stage||mask.length!==54||type==='F2L'&&(stage!==34||focus!==5))
                  failures.push([c.key,type,row.name,v,focus,stage]);
              }
            }
            return failures.slice(0,8);
        }""")
        self.assertEqual([],failures)

    def test_switch_during_an_animated_turn(self):
        p=self.p
        p.emulate_media(reduced_motion="no-preference")
        p.goto(URL+"#algorithms")
        p.locator('[data-group="F2L"]').click()
        p.locator("[data-watch]").first.click()
        result=p.evaluate("""async()=>{
          const dlg=document.querySelector('#dialog'),c=dlg.querySelector('cube-art'),start=c.getAttribute('study-mask');
          dlg.querySelector('[data-next]').click();
          const live=!!c.animation;
          dlg.querySelector('[data-study-mode="piece"]').click();
          const running=!!c.animation;
          await new Promise(resolve=>{
            const observer=new MutationObserver(()=>{if(dlg.querySelector('.play-count').textContent.startsWith('Move 1 ')){observer.disconnect();resolve();}});
            observer.observe(dlg.querySelector('.play-count'),{childList:true,subtree:true});
          });
          const expected=viewQA.le(start,dlg.querySelector('.move-chips button').textContent);
          return [live,running,c.getAttribute('study-mask')===expected];
        }""")
        self.assertEqual(result,[True,True,True])
