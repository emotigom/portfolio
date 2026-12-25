#!/usr/bin/env python3
"""Offline, dependency-free checks for the static portfolio. No live-site claims."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}

# The parts of a page that are read as one: a claim and its other half stand in the same one.
BLOCKS = {'article','section'}

class DocumentParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: Counter[str] = Counter()
        self.ids: list[str] = []
        self.elements: list[tuple[str,dict[str,str | None]]] = []
        self.stack: list[str] = []
        self.errors: list[str] = []
        self.lang: str | None = None
        self.doctype = False
        self.words: list[str] = []
        self.lists: list[list[int]] = []
        self.blocks: list[str] = []
        self.depth = 0
        self.listed: list[str] = []
        self.entries: list[str] = []
        self.outside: list[str] = []
        self.entry = False
    def handle_data(self, data: str) -> None:
        if {'script','style','title'} & set(self.stack): return
        self.words.append(data)
        if self.depth: self.blocks[-1]+=data
        if self.entry:
            self.entries[-1]+=data
            if self.stack[-1]=='strong': self.listed.append(data)
        else: self.outside.append(data)
    def handle_decl(self, decl: str) -> None:
        self.doctype = decl.lower() == 'doctype html'
    def handle_starttag(self, tag: str, attrs: list[tuple[str,str | None]]) -> None:
        attr = dict(attrs)
        self.tags[tag] += 1
        self.elements.append((tag,attr))
        if len(attrs) != len(attr): self.errors.append(f'Duplicate attribute on <{tag}>')
        if tag == 'html': self.lang = attr.get('lang')
        if attr.get('id'): self.ids.append(str(attr['id']))
        if 'data-count' in attr: self.lists.append([int(attr['data-count'] or 0),0])
        if tag == 'li' and self.lists and 'details' in self.stack: self.lists[-1][1]+=1
        if tag not in VOID: self.stack.append(tag)
        if tag in BLOCKS:
            if not self.depth: self.blocks.append('')
            self.depth+=1
        if tag=='li' and 'details' in self.stack: self.entry=True;self.entries.append('')
    def handle_startendtag(self, tag: str, attrs: list[tuple[str,str | None]]) -> None:
        self.handle_starttag(tag,attrs)
        if tag not in VOID: self.handle_endtag(tag)
    def handle_endtag(self, tag: str) -> None:
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f'Mismatched closing tag </{tag}>')
            return
        self.stack.pop()
        if tag in BLOCKS: self.depth-=1
        if tag=='li': self.entry=False

PAGES = ('index.html','resume.html')
PDF = 'assets/Ahn_Sangkyoon_Resume_PythonBackend_Fullstack.pdf'  # the address of 2026-09, so that links already sent keep working
PRINTED = 'assets/resume-print.json'
OWN_MAIL = {'ahnsangkyoon@gmail.com'}
TEXTS = {'.html','.md','.json','.css','.js','.cjs','.py','.yml','.svg','.txt'}
# A telephone or a resident number, written with or without marks between the groups.
PRIVATE = {
    'telephone number': re.compile(r'(?<![\w.])(?:\+82[-. ]?|0)(?:1[016789]|2|[3-6]\d|70)[-. )]{0,2}\d{3,4}[-. ]?\d{4}(?!\w)'),
    'resident number': re.compile(r'(?<!\w)\d{6}-[1-4]\d{6}(?!\w)'),
}
SURNAMES = '김이박최정강조윤장임한오서신권황안송류유전홍고문양손배백허남심노하곽성차주우구민진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국'
PERSON = re.compile(rf'(?<![가-힣])([{SURNAMES}][가-힣]{{2}})\s?(?:선생님?|교사|강사님?|교수|주무관|장학사|장학관|교장|교감|대표|팀장|님|씨)(?![가-힣])')
NOT_PERSONS = {'안상균','이작분'}  # 이작분교장 is a school
# Said wider than it is true, or not our Korean.
WORDS = {
    '원문과 대보고 고친':'the mends are also words, layout and keys', '원문과 다시 대보는 절차':'the mends are also words, layout and keys',
    '2020년부터':'the first appointment and the named classes are told apart', '2020.7부터':'see 2020년부터', '가르쳐 왔':'tell the years as they are',
    '누리집':'write 홈페이지', '에요':'no ~에요/~이에요', '예요':'no ~에요/~이에요',
    '다른 AI':'the same model, started anew', '두 AI':'the same model, started anew', '교육청':'no education office is named',
    '최초':'no superlative', '유일':'no superlative', '혁신적':'no superlative',
}
# A claim that is only fair together with its other half: (sign, needed in the same block, why).
TOGETHER = (
    ('318', ('다시 읽', '35장'), 'say what was mended and on how many pictures'),
    ('0.74232', ('팀', '노트북'), 'a result of a team, with the own part'),
    ('0.12669', ('팀', '대안 모델 연구'), 'a result of a team, with the own part'),
    ('627', ('팀', '시작 틀'), 'who made the other commits'),
    ('열 수 있는 강의', ('새로 여는',), 'an offer, not something already held'),
)
# The event app is linked at a state that was read, never at a moving branch.
EVENT_REPO = 'emotigom/gomdori-event-support'
EVENT_PINS = {'19529fcda22707baf2842fbb23048b70a26a8b73'}
# A message of a commit or a pull request says what the page is now.
SIGNPOST = re.compile(r'private|secret|telephone|phone|mobile|address|birthday|\bgone\b|전화|주소|개인정보|비공개',re.I)
SCHOOL = re.compile(r'(?:초등학교|중학교|고등학교|학교)$')
DATES = re.compile(r'20\d\d(?:년(?: \d{1,2}월(?: \d{1,2}일)?)?|\.\d{1,2}(?:\.\d{1,2})?)?(?:\s?[–-]\s?(?:20\d\d\.)?\d{1,2})?|\d{1,2}월(?: \d{1,2}일(?:과 \d{1,2}일)?)?')
NUMBER = re.compile(r'\d[\d,]*(?:\.\d+)?')

def structure(root: Path, name: str, evidence: dict, errors: list[str], counts: Counter) -> DocumentParser | None:
    path=root/name
    if not path.is_file(): errors.append(f'{name} is missing');return None
    parser=DocumentParser()
    try: parser.feed(path.read_text(encoding='utf-8'))
    except (OSError,UnicodeError) as exc: errors.append(f'HTML read failed: {exc}');return None
    errors.extend(parser.errors)
    if parser.stack: errors.append('Unclosed HTML elements: '+', '.join(parser.stack))
    if not parser.doctype: errors.append('HTML5 doctype is required')
    if parser.lang != 'ko': errors.append('HTML language must be ko')
    for tag in ('html','head','body','title','main','h1'):
        if parser.tags[tag] != 1: errors.append(f'Expected one {tag}, found {parser.tags[tag]}')
    for tag in ('header','nav','footer') if name=='index.html' else ('header',):
        if not parser.tags[tag]: errors.append(f'Missing semantic {tag}')
    for id_,count in Counter(parser.ids).items():
        if count != 1: errors.append(f'Duplicate id: {id_}')
    ids=set(parser.ids); counts['unique_ids']+=len(ids)
    for tag,attr in parser.elements:
        if tag=='img' and 'alt' not in attr: errors.append('Image without alt')
        if tag=='img' and not (attr.get('width') and attr.get('height')): errors.append(f'Image without size: {attr.get("src")}')
        if tag=='button' and attr.get('type')!='button': errors.append('Button needs explicit type')
        for key in ('href','src'):
            if key not in attr: continue
            value=attr.get(key) or ''
            if not value: errors.append(f'Empty {key}');continue
            target=urlsplit(value)
            if target.scheme in ('javascript','data'): errors.append(f'Unsafe link scheme: {target.scheme}')
            if target.scheme or target.netloc:
                if tag in ('script','img') or (tag=='link' and attr.get('rel')!='canonical'): errors.append(f'Loaded from outside: {value}')
                continue
            if tag=='a': counts['links']+=1
            if not target.path:
                if target.fragment and unquote(target.fragment) not in ids:
                    errors.append(f'Broken internal anchor: {value}')
                continue
            counts['local_asset_references']+=1
            local=(root/unquote(target.path)).resolve()
            if not local.is_relative_to(root.resolve()): errors.append(f'Path escapes site: {value}')
            elif not local.is_file(): errors.append(f'Missing local asset: {value}')
            elif tag=='img' and (local.suffix!='.webp' or local.stat().st_size>200_000): errors.append(f'Picture must be webp under 200 KB: {value}')
        if tag=='a':
            counts['links']+=int(bool(urlsplit(attr.get('href') or '').scheme))
            if attr.get('target')=='_blank' and not {'noopener','noreferrer'} <= set((attr.get('rel') or '').split()):
                errors.append(f'Unsafe new-tab relation: {attr.get("href")}')
        if attr.get('data-evidence'):
            key=str(attr['data-evidence']); counts['evidence_link_instances']+=1
            if key not in evidence: errors.append(f'Unknown evidence key: {key}')
            elif attr.get('href') != evidence[key]['url']: errors.append(f'Evidence URL mismatch: {key}')
    for said,found in parser.lists:
        if said!=found: errors.append(f'List says {said}, holds {found}')
    return parser

def numbers(root: Path, pages: dict[str,DocumentParser], evidence: dict, errors: list[str], counts: Counter) -> None:
    """Every number on a page stands in assets/numbers.json with its unit or words and its source, and the other way round."""
    try: ledger=json.loads((root/'assets/numbers.json').read_text(encoding='utf-8'))
    except (OSError,UnicodeError,ValueError) as exc: errors.append(f'Number ledger is invalid: {exc}');return
    known={shown for entry in ledger['numbers'] for shown in entry['shown']}
    marks=[(shown,re.compile(r'(?<![\d,.])'+re.escape(shown)+r'(?!\d)')) for shown in sorted(known,key=len,reverse=True)]
    seen: set[str]=set()
    for name,parser in pages.items():
        text=' '.join(' '.join(parser.words).split())
        for word in sorted(ledger['names'],key=len,reverse=True): text=text.replace(word,' ')
        for shown,mark in marks:
            text,times=mark.subn(' ',text)
            if times: seen.add(shown)
        for token in NUMBER.findall(DATES.sub(' ',text)): errors.append(f'Number without a source in {name}: {token.rstrip(",")}')
    for shown in sorted(known-seen): errors.append(f'Number in the ledger but on no page: {shown}')
    for entry in ledger['numbers']:
        if not entry.get('source'): errors.append(f'Number without a source: {entry["shown"]}')
        if entry.get('evidence') and entry['evidence'] not in evidence: errors.append(f'Unknown evidence key: {entry["evidence"]}')
    lists=[found for _,found in pages['index.html'].lists] if 'index.html' in pages else []
    if lists and f'{sum(lists)}곳' not in ' '.join(pages['index.html'].words): errors.append('Total of the teaching record does not match its lists')
    counts['numbers']=len(seen)

def private(root: Path, pages: dict[str,DocumentParser], errors: list[str]) -> None:
    files=[p for p in root.rglob('*') if p.is_file() and not {'.git','__pycache__','node_modules'} & set(p.relative_to(root).parts)]
    for path in files:
        name=path.relative_to(root).as_posix()
        if path.suffix.lower()=='.pdf' and name!=PDF: errors.append(f'Unexpected PDF: {name}')
        if path.suffix.lower() not in TEXTS: continue
        text=path.read_text(encoding='utf-8',errors='replace')
        for kind,pattern in PRIVATE.items():
            if pattern.search(text): errors.append(f'Looks like a {kind}: {name}')
        for mail in re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+',text):
            if mail not in OWN_MAIL: errors.append(f'Mail address of somebody else: {name}')
    said={name:' '.join(' '.join(parser.words).split()) for name,parser in pages.items()}
    readme=root/'README.md'
    if readme.is_file(): said['README.md']=readme.read_text(encoding='utf-8')
    for name,text in said.items():
        for person in PERSON.findall(text):
            if person not in NOT_PERSONS: errors.append(f'Name of a person in {name}: {person}')
        for word,why in WORDS.items():
            if word in text: errors.append(f'Word in {name}: {word} ({why})')

def honest(root: Path, pages: dict[str,DocumentParser], evidence: dict, errors: list[str]) -> None:
    """Halves that belong together, names of schools, and the state of the event app that is linked."""
    readme=(root/'README.md').read_text(encoding='utf-8') if (root/'README.md').is_file() else ''
    said={name:parser.blocks for name,parser in pages.items()}; said['README.md']=readme.splitlines()
    for name,blocks in said.items():
        for sign,needed,why in TOGETHER:
            for block in blocks:
                block=' '.join(block.split())
                if sign in block and (lost:=[word for word in needed if word not in block]):
                    errors.append(f'Half of a claim in {name}: {sign} without {", ".join(lost)} ({why})')
    index=pages.get('index.html')
    if index:
        for entry in index.entries:
            if re.search(r'202[5-9]',entry): errors.append('Classes from 2025 on are told by kind of school, not by name')
        squeezed={name:re.sub(r'\s','',' '.join(parser.outside)) for name,parser in pages.items()}|{'README.md':re.sub(r'\s','',readme)}
        for school in index.listed:
            full=re.sub(r'\s','',school); full=re.sub('중$','중학교',re.sub('고$','고등학교',re.sub('여중$','여자중학교',re.sub('여고$','여자고등학교',full))))
            if not SCHOOL.search(full): continue
            for name,text in squeezed.items():
                if full in text: errors.append(f'Name of a school outside the list in {name}')
    links=[attr.get('href') or '' for parser in pages.values() for _,attr in parser.elements]+re.findall(r'https://[^\s)]+',readme)+[entry.get('url','') for entry in evidence.values()]
    for link in links:
        if EVENT_REPO in link and not any(f'/{pin}/' in link for pin in EVENT_PINS): errors.append(f'Event app linked at a state not read: {link}')

def message(text: str) -> list[str]:
    return [f'Not for a message: {line.strip()}' for line in text.splitlines() if SIGNPOST.search(line) and 'noreply' not in line]

def digest(path: Path) -> str: return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n') if path.suffix in TEXTS else path.read_bytes()).hexdigest()

def resume(root: Path, errors: list[str]) -> None:
    """The PDF cannot be read here, so it has to be the print of the résumé page that was checked."""
    pdf=root/PDF
    if not pdf.is_file(): errors.append(f'Missing local asset: {PDF}');return
    data=pdf.read_bytes()
    if not data.startswith(b'%PDF-'): errors.append('Resume asset is not a PDF');return
    if len(re.findall(rb'/Type\s*/Page(?!s)',data))!=1: errors.append('Resume PDF is not one page')
    try: printed=json.loads((root/PRINTED).read_text(encoding='utf-8'))
    except (OSError,UnicodeError,ValueError) as exc: errors.append(f'Print record is invalid: {exc}');return
    for name in ('resume.html','resume.css',PDF):
        if not (root/name).is_file() or printed.get(name)!=digest(root/name): errors.append(f'Print the resume again: {name} has changed')

def audit(root: Path) -> tuple[list[str],dict[str,int]]:
    errors: list[str] = []
    counts: Counter[str] = Counter()
    try:
        data=json.loads((root/'assets/evidence-map.json').read_text(encoding='utf-8'))
        evidence=data['evidence']
        if not isinstance(evidence,dict): raise ValueError('evidence must be an object')
    except (OSError,UnicodeError,ValueError,KeyError) as exc:
        evidence={};errors.append(f'Evidence map is invalid: {exc}')
    pages={name:parser for name in PAGES if (parser:=structure(root,name,evidence,errors,counts))}
    numbers(root,pages,evidence,errors,counts)
    private(root,pages,errors)
    honest(root,pages,evidence,errors)
    resume(root,errors)
    counts['evidence_records']=len(evidence)
    for key,entry in evidence.items():
        url=entry.get('url','')
        if entry.get('level')=='contribution-history':
            if not re.fullmatch(r'https://github\.com/[^/]+/[^/]+/pull/\d+',url):
                errors.append(f'Invalid PR evidence: {key}')
        else:
            sha=entry.get('revision','')
            if not re.fullmatch('[0-9a-f]{40}',sha): errors.append(f'Unpinned evidence: {key}')
            expected=f'https://github.com/{entry.get("repository")}/blob/{sha}/{entry.get("path")}'
            if url!=expected: errors.append(f'Invalid pinned URL: {key}')
        if not entry.get('scope'): errors.append(f'Evidence scope is missing: {key}')
    return errors,dict(counts)

def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--json',type=Path)
    ap.add_argument('--message',type=Path,help='also read the message of a commit or a pull request')
    ap.add_argument('--printed',action='store_true',help='record that the PDF was just printed from resume.html')
    args=ap.parse_args()
    if args.printed:
        record={name:digest(args.root/name) for name in ('resume.html','resume.css',PDF)}
        (args.root/PRINTED).write_text(json.dumps(record,indent=1)+'\n',encoding='utf-8')
    errors,counts=audit(args.root)
    if args.message: errors+=message(args.message.read_text(encoding='utf-8'))
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    report={'result':'FAIL' if errors else 'PASS','mode':'offline static checks','counts':counts,'errors':errors}
    if args.json: args.json.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return int(bool(errors))
if __name__=='__main__': sys.exit(main())
