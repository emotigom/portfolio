"""Regression tests for the small static checker; Python standard library only."""
import importlib.util
from pathlib import Path
import re
import shutil
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('check_site',ROOT/'scripts/check_site.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class SiteChecks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'site';shutil.copytree(ROOT,self.root,ignore=shutil.ignore_patterns('.git','__pycache__'))
    def tearDown(self): self.tmp.cleanup()
    def mutate(self,old,new,page='index.html'):
        p=self.root/page;s=p.read_text(encoding='utf-8');self.assertIn(old,s);p.write_text(s.replace(old,new,1),encoding='utf-8')
    def errors(self): return '\n'.join(module.audit(self.root)[0])
    def test_valid_site(self): self.assertEqual(module.audit(self.root)[0],[])
    def test_broken_anchor(self):
        self.mutate('href="#jury"','href="#not-a-section"');self.assertIn('Broken internal anchor',self.errors())
    def test_duplicate_id(self):
        self.mutate('id="stack"','id="sk7"');self.assertIn('Duplicate id',self.errors())
    def test_missing_pdf(self):
        (self.root/module.PDF).unlink();self.assertIn('Missing local asset',self.errors())
    def test_invalid_pdf(self):
        (self.root/module.PDF).write_text('not pdf');self.assertIn('not a PDF',self.errors())
    def test_mutable_source_ref(self):
        p=self.root/'assets/evidence-map.json';p.write_text(p.read_text(encoding='utf-8').replace('ccc66c165eefbdaec77e5bb0cad57b989f38e92c','main'),encoding='utf-8');self.assertIn('Unpinned evidence',self.errors())
    def test_evidence_link_mismatch(self):
        self.mutate('data-evidence="sk7-auth"','data-evidence="sk7-store"');self.assertIn('Evidence URL mismatch',self.errors())
    def test_new_tab_relation(self):
        self.mutate('rel="noopener noreferrer"','rel="nofollow"');self.assertIn('Unsafe new-tab relation',self.errors())
    def test_empty_language(self):
        self.mutate('lang="ko"','lang=""');self.assertIn('language',self.errors())
    def test_missing_image_alt(self):
        self.mutate('</main>','<img src="./favicon.svg"></main>');self.assertIn('Image without alt',self.errors())
    def test_tag_mismatch(self):
        self.mutate('</h1>','</h2>');self.assertIn('Mismatched closing tag',self.errors())
    def test_escape_path(self):
        self.mutate('href="./styles.css"','href="../outside.css"');self.assertIn('Path escapes site',self.errors())
    # What the owner must never find on the page.
    def test_mobile_number(self):
        for written in ('-'.join(('010','1234','5678')),''.join(('010','12345678')),'+82 '+'-'.join(('10','1234','5678'))):
            with self.subTest(written):
                p=self.root/'README.md';p.write_text(p.read_text(encoding='utf-8')+written,encoding='utf-8');self.assertIn('telephone number',self.errors())
                p.write_text((ROOT/'README.md').read_text(encoding='utf-8'),encoding='utf-8')
    def test_mobile_number_in_resume(self):
        self.mutate('</main>','<p>'+'.'.join(('010','1234','5678'))+'</p></main>','resume.html');self.assertIn('telephone number',self.errors())
    def test_name_of_somebody_else(self):
        self.mutate('</main>','<p>'+'홍'+'길동 선생님, '+'홍'+'길동 강사</p></main>');self.assertEqual(self.errors().count('Name of a person'),2)
    def test_own_name_and_plain_titles_pass(self):
        self.mutate('</main>','<p>안상균 님, 초등학교 선생님, 학교장, 학부모님</p></main>');self.assertNotIn('Name of a person',self.errors())
    def test_mail_of_somebody_else(self):
        self.mutate('</main>','<p>teacher'+'@'+'example.com</p></main>');self.assertIn('Mail address of somebody else',self.errors())
    def test_second_pdf(self):
        (self.root/'assets/old-resume.pdf').write_bytes(b'%PDF-1.4');self.assertIn('Unexpected PDF',self.errors())
    # Numbers.
    def test_number_without_source(self):
        self.mutate('<dd>68장</dd>','<dd>69장</dd>');self.assertIn('Number without a source in index.html: 69',self.errors())
    def test_number_only_in_ledger(self):
        self.mutate('269곳','여러 곳');self.assertIn('on no page: 269',self.errors())
    def test_score_in_resume(self):
        self.mutate('MAE 0.12669','MAE 0.1271','resume.html');self.assertIn('Number without a source in resume.html: 0.1271',self.errors())
    def test_number_with_its_unit(self):
        for old,new,found in (('1% 이하','2% 이하','2'),('<td>3개</td>','<td>6개</td>','6'),('네 번 위촉','40번 위촉','40')):
            with self.subTest(new):
                self.mutate(old,new);self.assertIn('Number without a source in index.html: '+found,self.errors());self.mutate(new,old)
    def test_teaching_list_counts(self):
        p=self.root/'index.html';s=p.read_text(encoding='utf-8');p.write_text(re.sub(r'(<ul class="field-list">)\s*<li>.*?</li>',r'\1',s,count=1),encoding='utf-8')
        self.assertIn('List says 28, holds 27',self.errors())
    # Claims with both halves.
    def test_school_outside_the_list(self):
        name=re.search(r'<li><strong>([^<]*중학교)</strong>',(self.root/'index.html').read_text(encoding='utf-8'))[1]
        self.mutate('<dd>중학교 자유학기',f'<dd>{name} 자유학기','resume.html');self.assertIn('Name of a school outside the list in resume.html',self.errors())
    def test_school_of_the_list_with_a_class_of_now(self):
        self.mutate('SW교육 (2023.12)','SW교육 (2026.5–7)');self.assertIn('told by kind of school',self.errors())
    def test_message_is_no_signpost(self):
        self.assertEqual(module.message('feat: the page opens with gomdory\n\n- one page résumé'),[])
        self.assertTrue(module.message('feat: the page\n\n- new address'))
    def test_what_was_mended(self):
        self.mutate('내보내기 전에 다시 읽고 고친 것','내보내기 전에 원문과 대보고 고친 곳');self.assertIn('원문과 대보고 고친',self.errors())
    def test_on_how_many_pictures(self):
        self.mutate('38장 가운데 35장에서','여러 장에서');self.assertIn('Half of a claim in index.html: 318',self.errors())
    def test_team_result_in_resume(self):
        for old,new in ((' 문제 (팀)',' 문제'),('팀 최고 AUC','최고 AUC'),('(3인 팀)','')): self.mutate(old,new,'resume.html')
        self.assertIn('Half of a claim in resume.html: 0.74232 without 팀',self.errors())
    def test_team_result_in_readme(self):
        self.mutate('팀 기록. 제출 최고','제출 최고','README.md');self.assertIn('Half of a claim in README.md: 0.74232 without 팀',self.errors())
    def test_other_commits(self):
        self.mutate('과정에서 받은 시작 틀이고','다른 계정이고');self.assertIn('627 without 시작 틀',self.errors())
    def test_event_app_only_at_a_state_that_was_read(self):
        pin=next(iter(module.EVENT_PINS))
        self.mutate(f'gomdori-event-support/blob/{pin}/README.md','gomdori-event-support','README.md');self.assertIn('Event app linked',self.errors())
    def test_unbroken_run(self):
        self.mutate('</main>','<p>2020년부터 가르쳐 왔습니다</p></main>');e=self.errors();self.assertIn('Word in index.html: 2020년부터',e);self.assertIn('Word in index.html: 가르쳐 왔',e)
    def test_offer_is_new(self):
        self.mutate('새로 여는 강의입니다. ','');self.assertIn('열 수 있는 강의 without 새로 여는',self.errors())
    # Look, words, résumé.
    def test_resume_changed_after_print(self):
        self.mutate('강사</p>','강사 </p>','resume.html');self.assertIn('Print the resume again',self.errors())
    def test_words(self):
        self.mutate('</main>','<p>누리집이에요</p></main>');e=self.errors();self.assertIn('누리집',e);self.assertIn('에요',e)
    def test_outside_script(self):
        self.mutate('src="./script.js"','src="https://example.com/a.js"');self.assertIn('Loaded from outside',self.errors())
    def test_heavy_picture(self):
        (self.root/'assets/night-map.webp').write_bytes(b'0'*200_001);self.assertIn('under 200 KB',self.errors())
if __name__=='__main__':unittest.main()
