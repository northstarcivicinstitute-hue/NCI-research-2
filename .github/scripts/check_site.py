#!/usr/bin/env python3
"""Site integrity check for nciresearch.org.

Run from the repository root:  python3 .github/scripts/check_site.py

It fails (exit code 1) when an upload or edit:
  * replaces nci-public.css or nci-site.js with an older copy,
  * drops the shared page template (header, mobile menu, footer, site script),
  * breaks an internal link, anchor, asset or redirect,
  * lists a missing or redirect-only page in sitemap.xml.
Standard library only, so it runs anywhere Python 3.8+ is installed.
"""
import hashlib
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

ROOT = os.getcwd()
errors = []


def fail(where, message):
    errors.append(f'{where}: {message}')


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.refs, self.h1, self.meta, self.links = set(), [], 0, {}, {}
        self.classes, self.lang, self.title, self.refresh = set(), False, False, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        for c in (a.get('class') or '').split():
            self.classes.add(c)
        if tag == 'html' and a.get('lang'):
            self.lang = True
        if tag == 'title':
            self.title = True
        if tag == 'h1':
            self.h1 += 1
        if tag == 'meta':
            if a.get('name'):
                self.meta[a['name']] = a.get('content', '')
            if a.get('http-equiv', '').lower() == 'refresh':
                self.refresh = a.get('content', '')
        if tag == 'link' and a.get('rel'):
            self.links.setdefault(a['rel'], []).append(a.get('href', ''))
        for key in ('href', 'src'):
            if a.get(key):
                self.refs.append((tag, a[key]))
        if tag == 'script' and a.get('src'):
            self.links.setdefault('script', []).append(a['src'])


def load(name):
    p = Page()
    with open(os.path.join(ROOT, name), encoding='utf-8') as fh:
        p.feed(fh.read())
    return p


def resolve(source, url):
    """Return (local file, fragment) for an internal URL, or None for external ones."""
    u = urlparse(url)
    if u.scheme in ('http', 'https', 'mailto', 'tel', 'data', 'javascript') or url.startswith('//'):
        if u.netloc == 'nciresearch.org' and u.path not in ('', '/'):
            return unquote(u.path).lstrip('/'), u.fragment
        return None
    path = unquote(u.path)
    if not path:
        return source, u.fragment
    target = path.lstrip('/') if path.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(source), path))
    if target in ('', '.'):
        target = 'index.html'
    if os.path.isdir(os.path.join(ROOT, target)):
        target = os.path.join(target, 'index.html')
    return target, u.fragment


# Party caucus and campaign sites are not neutral sources for a nonpartisan publisher.
PARTISAN_HOSTS = ('democrats.senate.gov', 'republicans.senate.gov', 'democrats.house.gov', 'republicans.house.gov',
                  'gop.gov', 'dems.gov', 'democrats.org', 'gop.com', 'housedems', 'senatedems', 'housegop', 'senategop',
                  'actblue.com', 'winred.com')


def luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


# ---------------------------------------------------------------- shared assets
css = open(os.path.join(ROOT, 'nci-public.css'), encoding='utf-8').read()
REQUIRED_CSS = {
    '@font-face': 'self-hosted fonts',
    '.nav-toggle': 'mobile menu button',
    '.js .nav': 'collapsible mobile menu',
    '.site-footer--full': 'site footer',
    '.subscribe-form': 'email signup form',
    '.support-card': 'Support page cards',
    '.brief-tools': 'share/cite tools',
    '[hidden]': 'hidden-element rule',
    '.brand-hero': 'program page heroes',
    '.watch-subscribe': 'Policy Watch signup',
    '.action-band': 'home follow/support band',
}
for needle, what in REQUIRED_CSS.items():
    if needle not in css:
        fail('nci-public.css', f'missing "{needle}" ({what}). An older copy of the stylesheet may have been uploaded.')
for name, value in re.findall(r'--(nci-(?:muted|slate)):\s*(#[0-9a-fA-F]{6})', css):
    ratio = 1.05 / (luminance(value) + 0.05)
    if ratio < 4.5:
        fail('nci-public.css', f'--{name} {value} has contrast {ratio:.2f}:1 on white; WCAG AA needs 4.5:1.')

js = open(os.path.join(ROOT, 'nci-site.js'), encoding='utf-8').read()
for needle, what in {'nav-toggle': 'mobile menu', 'data-subscribe': 'email signup', 'brief-tools': 'share/cite tools',
                     'NCI_LINKS': 'newsletter/giving settings', 'data-expires': 'self-expiring dates'}.items():
    if needle not in js:
        fail('nci-site.js', f'missing "{needle}" ({what}). An older copy of the script may have been uploaded.')

# ---------------------------------------------------------------- pages
# Business Hub verification is a static ownership proof, not a public content page.
VERIFICATION_FILE = 'openai-business-profile-907e8389f340a3962bb94183b34069e64e6a9a9c5c666656f2ebb22b16ffc0dd.html'
VERIFICATION_SHA256 = 'e5c28bac8a288b4ccafb000a3105ed480be74b5a3fb7eab9212f26fbb66892b4'
pages = sorted(f for f in os.listdir(ROOT) if f.endswith('.html'))
parsed = {f: load(f) for f in pages}
redirects = {f for f, p in parsed.items() if p.refresh is not None}

for f in pages:
    p = parsed[f]
    if f == VERIFICATION_FILE:
        with open(os.path.join(ROOT, f), 'rb') as verification_file:
            if hashlib.sha256(verification_file.read()).hexdigest() != VERIFICATION_SHA256:
                fail(f, 'verification file differs from the original upload')
        continue
    if f in redirects:
        target = re.sub(r'^\s*\d+\s*;\s*url=', '', p.refresh, flags=re.I).strip()
        hit = resolve(f, target)
        if not hit or not os.path.exists(os.path.join(ROOT, hit[0])):
            fail(f, f'redirects to a missing page: {target}')
        elif hit[0] in redirects:
            fail(f, f'redirects to another redirect: {target}')
        continue
    if not p.lang:
        fail(f, 'missing <html lang>')
    if not p.title:
        fail(f, 'missing <title>')
    if 'description' not in p.meta:
        fail(f, 'missing meta description')
    if p.h1 != 1:
        fail(f, f'has {p.h1} <h1> elements (expected 1)')
    for cls, what in (('nav-toggle', 'mobile menu button'), ('site-footer--full', 'site footer'),
                      ('site-header', 'site header')):
        if cls not in p.classes:
            fail(f, f'missing the shared {what} (.{cls})')
    if 'site-nav' not in p.ids:
        fail(f, 'missing the primary navigation (#site-nav)')
    if 'nci-site.js' not in [u.lstrip('/') for u in p.links.get('script', [])]:
        fail(f, 'does not load /nci-site.js')
    if 'nci-public.css' not in [u.lstrip('/') for u in p.links.get('stylesheet', [])]:
        fail(f, 'does not load /nci-public.css')
    note = re.search(r'<div class="brief-footer-note">(.*?)</div>', open(os.path.join(ROOT, f), encoding='utf-8').read(), re.S)
    if note and 'endorse or oppose' not in note.group(1):
        fail(f, 'brief footer is missing the nonpartisan statement ("does not endorse or oppose ...")')
    for tag, url in p.refs:
        hit = resolve(f, url)
        host = urlparse(url).netloc.lower()
        if any(p in host for p in PARTISAN_HOSTS):
            fail(f, f'links a party or campaign site; cite the official record instead: {url}')
        if not hit:
            if url.startswith('http://'):
                fail(f, f'insecure http:// link: {url}')
            continue
        target, fragment = hit
        if not os.path.exists(os.path.join(ROOT, target)):
            fail(f, f'broken {tag} link: {url}')
            continue
        if fragment and target.endswith('.html') and target in parsed and target not in redirects:
            if fragment not in parsed[target].ids and fragment != 'top':
                fail(f, f'link to a missing section: {url}')

# ---------------------------------------------------------------- sitemap
sitemap = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()
for loc in re.findall(r'<loc>(.*?)</loc>', sitemap):
    path = urlparse(loc).path.lstrip('/') or 'index.html'
    if not os.path.exists(os.path.join(ROOT, path)):
        fail('sitemap.xml', f'lists a missing page: {loc}')
    elif path == VERIFICATION_FILE:
        fail('sitemap.xml', f'lists a verification file: {loc}')
    elif path in redirects:
        fail('sitemap.xml', f'lists a redirect page: {loc}')
    elif parsed.get(path) and 'noindex' in parsed[path].meta.get('robots', ''):
        fail('sitemap.xml', f'lists a noindex page: {loc}')

# ---------------------------------------------------------------- analytics
# Keep the third-party tag behind the shared opt-in controller.
excluded = redirects | {'404.html', 'ledger-strategy-group.html', VERIFICATION_FILE}
research_pages = {
    'beyond-the-alert-gunshot-detection.html', 'brief-prediction-markets-risk-ownership.html',
    'buildready.html', 'buy-outcomes-not-technology.html', 'civic-governance-atlas.html',
    'federal-college-sports-michigan-s4668.html', 'film-room.html', 'growready.html',
    'michigan-high-school-nil.html', 'michigan-license-plate-readers.html', 'michigan-workforce-pell.html',
    'michigan-sports-opportunity.html', 'next-play.html', 'nfa-short-barreled-firearms-michigan.html',
    'policy-watch.html', 'surveillance-pricing-michigan.html',
    'youth-sports-gambling-exposure-michigan.html',
}
for f in pages:
    source = open(os.path.join(ROOT, f), encoding='utf-8').read()
    scripts = parsed[f].links.get('script', [])
    count = sum(s.lstrip('/') == 'nci-tracking.js' for s in scripts)
    if 'googletagmanager.com/gtag/js' in source or re.search(r"gtag\s*\(\s*['\"]config", source):
        fail(f, 'direct Google tag bypasses opt-in analytics')
    expected = 0 if f in excluded else 1
    if count != expected:
        fail(f, f'expected {expected} analytics controller(s), found {count}')
    if f.startswith('archive-') or f in research_pages:
        if not re.search(r'<body\b[^>]*\bdata-nci-research\b', source):
            fail(f, 'research page missing data-nci-research')
    if expected and not re.search(r'<script\b(?=[^>]*\bsrc=["\']/nci-tracking\.js["\'])(?=[^>]*\bdefer\b)', source):
        fail(f, 'analytics controller must be deferred')
privacy_source = open(os.path.join(ROOT, 'privacy.html'), encoding='utf-8').read()
if 'data-nci-analytics-settings' not in privacy_source or 'does not use cookies, advertising or analytics tracking' in privacy_source:
    fail('privacy.html', 'analytics privacy disclosure or settings missing')

# NCI scholarly publication guard. Added to existing site check; standard library.
def check_scholar_registry(root, report_failure):
    import hashlib
    import json
    import re
    from datetime import date
    from html import unescape
    from html.parser import HTMLParser
    from pathlib import Path
    from urllib.parse import urlsplit
    from xml.etree import ElementTree as ET

    root = Path(root)
    registry_path = root / '.github/scholar-publications.json'
    def fail_record(path, why):
        report_failure(str(path), 'Scholar publication guard: ' + why)

    class ScholarPage(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.in_head = False
            self.h1_depth = 0
            self.titles = []
            self.citations = {}
            self.canonicals = []
            self.robots = []
            self.links = []
            self.ids = set()
            self.active_marker = None
            self.marker_text = {}
            self.marker_invalid = set()
            self.marker_depth = 0
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == 'head': self.in_head = True
            if tag == 'h1': self.h1_depth += 1; self.titles.append('')
            if tag == 'meta':
                name = a.get('name','').lower()
                if name.startswith('citation_'):
                    self.citations.setdefault(name,[]).append((a.get('content',''),self.in_head))
                if name in ('robots','googlebot'): self.robots.append(a.get('content','').lower())
            if tag == 'link' and 'canonical' in a.get('rel','').lower().split():
                self.canonicals.append(a.get('href',''))
            if tag == 'a': self.links.append(a.get('href',''))
            ident=a.get('id')
            if ident in ('scholarly-abstract','scholarly-citation'):
                if ident in self.ids: self.marker_invalid.add(ident)
                self.ids.add(ident)
                self.active_marker=ident
                self.marker_text[ident]=''
                self.marker_depth=1
                if tag!='p' or 'hidden' in a or a.get('aria-hidden','').lower()=='true' or re.search(r'display\s*:\s*none|visibility\s*:\s*hidden',a.get('style',''),re.I):
                    self.marker_invalid.add(ident)
            elif self.active_marker and tag not in ('br','img','meta','link','input','hr','wbr','source'):
                self.marker_depth+=1
        def handle_endtag(self, tag):
            if tag=='head': self.in_head=False
            if tag=='h1' and self.h1_depth: self.h1_depth-=1
            if self.active_marker and tag not in ('br','img','meta','link','input','hr','wbr','source'):
                self.marker_depth-=1
                if self.marker_depth<=0: self.active_marker=None
        def handle_data(self,data):
            if self.h1_depth and self.titles: self.titles[-1]+=data
            if self.active_marker: self.marker_text[self.active_marker]+=data

    try:
        registry=json.loads(registry_path.read_text(encoding='utf-8'))
        if registry.get('schema_version')!=1: raise ValueError('unsupported registry version')
        records=registry['publications']
        if not isinstance(records,list) or not records: raise ValueError('empty publication registry')
        ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
        sitemap=ET.parse(root/'sitemap.xml')
        dates={}
        for node in sitemap.findall('s:url',ns):
            loc=node.findtext('s:loc',namespaces=ns)
            if loc in dates: fail_record('sitemap.xml','duplicate URL: '+str(loc))
            dates[loc]=node.findtext('s:lastmod',namespaces=ns)
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as e:
        fail_record(registry_path,str(e)); return

    seen_ids=set(); seen_titles=set(); seen_paths=set(); seen_pdfs=set()
    pages={}
    for path in root.glob('*.html'):
        try:
            source=path.read_text(encoding='utf-8')
            parser=ScholarPage(); parser.feed(source); parser.close()
            pages[path.name]=(source,parser)
        except (OSError,UnicodeError,ValueError) as e:
            fail_record(path,str(e))
    for r in records:
        try:
            path=r['path']; canonical=r['canonical']; title=r['title']; authors=r['authors']; pubdate=r['citation_publication_date']; work=r['work_id']
            normalized=' '.join(title.casefold().split())
            if work in seen_ids or path in seen_paths or normalized in seen_titles:
                fail_record(path,'duplicate work ID, canonical path or normalized title')
            seen_ids.add(work); seen_paths.add(path); seen_titles.add(normalized)
            if canonical!='https://nciresearch.org/'+path or '/' in path or not path.endswith('.html'):
                fail_record(path,'canonical must be the registered root HTML path')
            if path not in pages: fail_record(path,'registered page missing'); continue
            source,p=pages[path]
            expected={'citation_title':[title],'citation_author':authors,'citation_publication_date':[pubdate],'citation_technical_report_institution':[r['institution']]}
            if r.get('report_number'): expected['citation_technical_report_number']=[r['report_number']]
            if not authors or not all(isinstance(a,str) and a.strip() for a in authors): fail_record(path,'no credited author')
            if re.fullmatch(r'\d{4}',pubdate):
                if int(pubdate)>date.today().year: fail_record(path,'publication year in future')
            elif re.fullmatch(r'\d{4}/\d{1,2}/\d{1,2}',pubdate):
                if date(*map(int,pubdate.split('/')))>date.today(): fail_record(path,'publication date in future')
            else: fail_record(path,'invalid citation publication date')
            approved_pdf=r.get('equivalent_pdf')
            if approved_pdf is not None:
                url=approved_pdf['url']; u=urlsplit(url); target=root/u.path.lstrip('/')
                if u.scheme!='https' or u.netloc!='nciresearch.org' or u.query or u.fragment or not re.fullmatch(r'/[^/]+\.pdf',u.path) or url in seen_pdfs:
                    fail_record(path,'invalid or duplicated equivalent PDF URL')
                seen_pdfs.add(url)
                if approved_pdf.get('verified_fulltext') is not True or approved_pdf.get('title')!=title or approved_pdf.get('authors')!=authors or approved_pdf.get('research_revision')!=r['research_revision']:
                    fail_record(path,'PDF identity or revision not verified in registry')
                elif target.is_file():
                    data=target.read_bytes()
                    if not data.startswith(b'%PDF-') or len(data)>5_000_000 or hashlib.sha256(data).hexdigest()!=approved_pdf.get('sha256'):
                        fail_record(path,'PDF header, size or approved hash does not match')
                else: fail_record(path,'approved equivalent PDF missing')
                if url not in p.links and u.path not in p.links and u.path.lstrip('/') not in p.links:
                    fail_record(path,'equivalent PDF has no direct HTML link')
                expected['citation_pdf_url']=[url]
            for name,values in expected.items():
                got=p.citations.get(name,[])
                if [v for v,_ in got]!=values or not all(in_head for _,in_head in got):
                    fail_record(path,'missing, duplicated or inconsistent '+name)
            for name in ('citation_pdf_url','citation_technical_report_number'):
                if name in p.citations and name not in expected: fail_record(path,'unapproved '+name)
            if any(not inside for values in p.citations.values() for _,inside in values): fail_record(path,'citation metadata outside head')
            if p.canonicals!=[canonical] or p.titles!=[title]: fail_record(path,'canonical or visible title mismatch')
            if any(re.search(r'\b(noindex|nofollow|none)\b',v) for v in p.robots): fail_record(path,'crawler blocked by page metadata')
            for ident,label in [('scholarly-abstract','Abstract.'),('scholarly-citation','Suggested citation.')]:
                if ident in p.marker_invalid or not p.marker_text.get(ident,'').strip().startswith(label) or len(p.marker_text.get(ident,'').strip())<len(label)+35:
                    fail_record(path,'missing, hidden or incomplete '+ident)
            if not re.search(r'<section\b[^>]*\bid="sources"[^>]*>[\s\S]*?<h2>References</h2>[\s\S]*?<ol\b[^>]*>[\s\S]*?<li\b',source,re.I):
                fail_record(path,'standard References heading and ordered list required')
            byline=re.search(r'<div class="meta-row">([\s\S]*?)</div>',source)
            byline_text=unescape(re.sub(r'<[^>]+>',' ',byline[1])) if byline else ''
            if not all(a in byline_text for a in authors): fail_record(path,'credited authors absent from visible byline')
            day=dates.get(canonical)
            if not day: fail_record(path,'canonical missing sitemap date')
            elif not (date.fromisoformat(r['research_revision'])<=date.fromisoformat(day)<=date.today()): fail_record(path,'sitemap date precedes research revision or is in future')
        except (KeyError,TypeError,ValueError,OSError) as e:
            fail_record(r.get('path','registry') if isinstance(r,dict) else 'registry',str(e))
    for path,(_,p) in pages.items():
        if p.citations and path not in seen_paths: fail_record(path,'citation metadata on unregistered work')
    for asset in registry.get('preserved_assets',[]):
        try:
            p=asset['path']
            if not re.fullmatch(r'[^/]+\.(?:pdf|docx)',p): raise ValueError('invalid archive path')
            target=root/p
            data=target.read_bytes()
            sha=hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
            if len(data)!=asset['bytes'] or sha!=asset['git_blob_sha1']:
                fail_record(p,'preserved edition changed; retain original and use a new versioned filename')
        except (KeyError,TypeError,ValueError,OSError) as e:
            fail_record('preserved_assets',str(e))

check_scholar_registry(ROOT, fail)

# Compare current research independently against the reviewed edition snapshot.
from check_edition_integrity import check_edition_integrity
check_edition_integrity(ROOT, fail, previous_commit=os.environ.get('NCI_EDITION_PREVIOUS_COMMIT') or None)

# Edits below the "generated" line are lost the next time the dark colors are rebuilt.
from make_dark_css import stale
for sheet in stale():
    fail(sheet, 'dark colors do not match the rules above them. Run python3 .github/scripts/make_dark_css.py; keep hand adjustments in its EXTRA list.')

live = len(pages) - len(redirects | ({VERIFICATION_FILE} & set(pages)))
if errors:
    print(f'Site check failed with {len(errors)} problem(s):')
    for e in errors:
        print('  -', e)
    sys.exit(1)
print(f'Site check passed: {live} pages, {len(redirects)} redirects, shared CSS/JS and sitemap OK.')
