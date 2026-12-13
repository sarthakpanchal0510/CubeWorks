"""Case-library checks against the same facelet engine used by the offline player."""
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright

ASSET = Path(__file__).resolve().parents[1] / "app/src/main/assets/index.html"

class StageCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        # Expose internals only inside the test document.
        cls.html = ASSET.read_text().replace("Rn();})();", """Rn();
          window.caseQA={methodCourses,caseRows,stageKeys,prepareCase,Xn,le,ke,openSlots,
            faceCenters,pieceSolved,edgePos,cornerPos,upperEdges,badEdges,describeCase,pairCheckpoint};
        })();""")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.ctx = self.browser.new_context(viewport={"width":320,"height":780},reduced_motion="reduce")
        self.page = self.ctx.new_page()
        self.events=[]
        self.page.on("pageerror",lambda e:self.events.append(str(e)))
        def route(r):
            if r.request.url == "https://study.test/":
                r.fulfill(body=self.html,content_type="text/html")
            else:
                self.events.append(r.request.url)
                r.abort()
        self.ctx.route("**/*",route)
        self.page.goto("https://study.test/#learn/cfop/f2l")

    def tearDown(self):
        self.ctx.close()
        self.assertEqual([],self.events)

    def test_every_setup_solution_and_stage(self):
        result=self.page.evaluate("""() => {
          const {methodCourses,caseRows,stageKeys,prepareCase,Xn,le,openSlots,faceCenters,pieceSolved,edgePos,cornerPos,upperEdges,badEdges,describeCase,pairCheckpoint}=caseQA;
          const failures=[],counts={};
          for(const c of methodCourses)for(let i=0;i<c.stages.length;i++){
            const type=stageKeys[c.key][i],rows=caseRows(type);
            counts[c.key+'/'+i]=rows.length;
            for(const row of rows)for(let n=0;n<row.formulas.length;n++){
              const p=prepareCase(c,i,row,n),s=p.start,e=p.end;
              const fail=why=>{if(failures.length<30)failures.push([c.key,type,row.name,n,why])};
              if(le(Xn,p.setup)!==s||le(s,p.moves)!==e)fail('playback');
              if(!faceCenters.every(j=>s[j]===Xn[j]))fail('starting grip');
              if(describeCase(row,p).text.match(/undefined/)||pairCheckpoint(p).includes('undefined'))fail('recognition');
              const pc=(state,k)=>pieceSolved(state,edgePos[k]||cornerPos[k]);
              const cross=state=>['DF','DR','DB','DL'].every(k=>pc(state,k));
              const block=(state,side)=>['D'+side,'F'+side,'B'+side,'DF'+side,'DB'+side].every(k=>pc(state,k));
              const solved=state=>Array.from(state).every((v,j)=>v===state[faceCenters[Math.floor(j/9)]]);
              if(type==='cross'&&(!cross(e)||cross(s)))fail('cross');
              if(type==='F2L'&&(!cross(s)||!cross(e)||openSlots(s).length!==(c.key==='zb'?2:1)||openSlots(e).length!==(c.key==='zb'?1:0)))fail('target pair or spare slot');
              if(type==='OLL'&&(!cross(s)||openSlots(s).length||!cross(e)||openSlots(e).length||e.slice(0,9)!==e[4].repeat(9)))fail('OLL');
              if(['PLL','ZBLL'].includes(type)&&(!cross(s)||openSlots(s).length||upperEdges(s).length!==4||!solved(e)))fail('LL');
              if(type==='CMLL'&&(!block(s,'L')||!block(s,'R')||!Object.values(cornerPos).every(ids=>pieceSolved(e,ids))))fail('CMLL');
              if(type==='LSE'&&(!block(s,'L')||!block(s,'R')||!Object.values(cornerPos).every(ids=>pieceSolved(s,ids))||badEdges(e).length))fail('LSE');
              if(type==='LSE'&&row.family==='Place UL and UR'&&(!pc(e,'UL')||!pc(e,'UR')||badEdges(s).length))fail('UL/UR');
              if(type==='LSE'&&row.family==='Finish the last four'&&(!pc(s,'UL')||!pc(s,'UR')||!solved(e)))fail('4c');
              if(type==='ZBLS'&&(!cross(s)||openSlots(s).length>1||!cross(e)||openSlots(e).length||upperEdges(e).length!==4))fail('ZBLS');
              if(type==='ZBLS'&&row.family==='Pair already inserted'&&upperEdges(s).length!==(row.name.startsWith('No')?0:2))fail('edge shape');
              if(type==='eoline'&&(badEdges(e).length||!pc(e,'DF')||!pc(e,'DB')))fail('line');
              if(c.key==='petrus'){
                const small=['DBL','DL','DB','BL'], big=[...small,'DFL','FL','DF'];
                if(!small.every(k=>pc(e,k))||i>0&&!small.every(k=>pc(s,k)))fail('small block');
                if(i>=1&&!big.every(k=>pc(e,k))||i>1&&!big.every(k=>pc(s,k)))fail('extension');
                if(i>=2&&badEdges(e).length||i>2&&badEdges(s).length)fail('edge orientation');
                if(i>=3&&(!cross(e)||openSlots(e).length))fail('first two layers');
              }
              if(type.endsWith('Left')&&!block(e,'L')||type.endsWith('Right')&&(!block(s,'L')||!block(e,'R')||!block(e,'L')))fail('block');
              if(type.startsWith('zz')&&(badEdges(s).length||badEdges(e).length||!pc(s,'DF')||!pc(s,'DB')))fail('ZZ prerequisite');
            }
          }
          return {counts,failures};
        }""")
        self.assertEqual(result["failures"],[])
        self.assertEqual(list(result["counts"].values()),[32,41,57,21,14,14,42,71,28,14,14,493,41,305,493,10,7,10,9,493])

    def test_practice_controls(self):
        p=self.page
        expect(p.locator(".case-heading")).to_contain_text("41 cases")
        p.locator("[data-case-search]").fill("F2L 41")
        expect(p.locator(".visual-case")).to_have_count(1)
        p.locator(".visual-case").click()
        expect(p.locator(".case-inspector")).to_contain_text("Its white sticker faces")
        expect(p.locator(".case-answer")).not_to_have_attribute("open","")
        p.get_by_text("Set up on a physical cube",exact=True).click()
        expect(p.locator(".case-study code")).to_be_visible()
        p.get_by_text("Reveal solution",exact=True).click()
        expect(p.locator(".case-checkpoint")).to_be_visible()
        p.locator("[data-variant]").select_option("1")
        p.locator("[data-play-case]").click()
        expect(p.locator("#dialog")).to_be_visible()
        p.locator(".dialog-close").click()
        p.locator("[data-back]").click()
        p.locator("[data-case-search]").fill("")
        p.locator("[data-white]").select_option("U")
        p.locator("[data-edge]").select_option("top")
        p.locator("[data-drill]").click()
        expect(p.locator(".case-inspector")).to_contain_text("white sticker faces top")
        p.locator("[data-back]").click()
        p.locator("[data-case-search]").fill("no such case")
        expect(p.locator("[data-drill]")).to_be_disabled()
        for route in ["cfop/oll","roux/lse","zz/eoline","zb/zbll"]:
            p.goto("https://study.test/#learn/"+route)
            p.locator("[data-next]").click()
            expect(p.locator("[data-range]")).to_contain_text("9–16")
            p.locator("[data-prev]").click()
            p.locator(".visual-case").first.click()
            self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"),320,route)

    def test_category_cards_open_matching_stage(self):
        p=self.page
        p.goto("https://study.test/#algorithms")
        expect(p.locator(".stage-card")).to_have_count(4)
        for group,count in (("F2L",41),("OLL",57),("PLL",21),("Basics",32)):
            guide=p.locator(".stage-guide")
            if not guide.evaluate("e=>e.open"):
                guide.locator("summary").click()
            p.locator(f'[data-stage="{group}"]').click()
            expect(p.locator(f'[data-group="{group}"]')).to_have_attribute("aria-pressed","true")
            p.locator(".category-study").click()
            expect(p.locator(".case-heading")).to_contain_text(str(count))
            p.go_back()
            expect(p.locator(".stage-guide")).to_be_visible()


    def test_method_directory(self):
        p=self.page
        p.goto("https://study.test/#overview")
        p.get_by_role("link",name="Speedcubing methods",exact=False).click()
        expect(p.get_by_role("heading",name="Speedcubing methods")).to_be_visible()
        for key in ("cfop","roux","zz","zb","petrus"):
            option=p.locator(f'[data-profile="{key}"]')
            option.click()
            expect(option).to_have_attribute("aria-pressed","true")
            profile=p.locator(".method-profile")
            expect(profile).to_contain_text("Learning curve")
            diagram=profile.locator("cube-art")
            self.assertGreater(diagram.bounding_box()["width"],90)
            self.assertGreater(diagram.bounding_box()["height"],90)
            goal=diagram.get_attribute("state")
            profile.get_by_role("button",name="Before").click()
            self.assertNotEqual(diagram.get_attribute("state"),goal)
            profile.get_by_role("button",name="After").click()
            self.assertEqual(diagram.get_attribute("state"),goal)
            self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"),320)
            profile.locator(".profile-actions a").last.click()
            expect(p.locator(".case-heading")).to_be_visible()
            p.go_back()
            expect(option).to_have_attribute("aria-pressed","true")
