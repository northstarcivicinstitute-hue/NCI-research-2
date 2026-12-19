"""Independent edition guard: compare current research with a pinned reviewed commit.

No network, third-party packages or automatic re-baselining. Git history is required.
"""
import hashlib
import io
import json
import os
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

BASE_COMMIT = 'd1043072d35c1dce731f10c1939d3acdcfafe60b'  # merged PR #60
# One reviewed, immutable presentation change. This is NOT an edition source.
PR62_EDITORIAL_COMMIT = '02bf0f98461e9e91938224c7ac314b5db2b3d160'
PR62_PAGES = {
    'federal-college-sports-michigan-s4668.html',
    'youth-sports-gambling-exposure-michigan.html',
    'brief-prediction-markets-risk-ownership.html',
    'surveillance-pricing-michigan.html',
    'buy-outcomes-not-technology.html',
    'beyond-the-alert-gunshot-detection.html',
    'miui-transition-first-month.html',
}
PR62_NOTE_PAGES = {
    'brief-prediction-markets-risk-ownership.html',
    'miui-transition-first-month.html',
}
REGISTER = '.github/scholar-publications.json'
ORIGIN = 'https://nciresearch.org/'
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
BLOCK = set('address article aside blockquote br dd details div dl dt figcaption figure '
            'h1 h2 h3 h4 h5 h6 hr li main nav ol p pre section summary table tbody td '
            'th thead tfoot tr ul'.split())
# Ignore narrowly identified page furniture, not arbitrary CSS classes or all asides.
FURNITURE = {'brief-actions', 'brief-toc', 'related-briefs', 'back-to-top', 'tags', 'brief-tools'}
WORD_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
CONTENT_NS = 'http://schemas.openxmlformats.org/package/2006/content-types'
SHA = re.compile(r'[0-9a-f]{64}\Z')
COMMIT = re.compile(r'[0-9a-f]{40}\Z')
FILE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*\.(pdf|docx)\Z')


def norm(text):
    # Keep case, punctuation, digits, minus signs and word boundaries. HTMLParser
    # already resolves character references. Do not use fuzzy matching.
    return ' '.join(text.split())


def git(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if result.returncode:
        raise ValueError('Git history unavailable or invalid: ' + ' '.join(args) +
                         '; use a full checkout of the approved commit')
    return result.stdout


def committed(root, commit, path):
    return git(root, 'show', commit + ':' + path)


def read_registry(data):
    reg = json.loads(data)
    if not isinstance(reg, dict) or reg.get('schema_version') != 1 or not isinstance(reg.get('publications'), list):
        raise ValueError('invalid publication register')
    return reg


def by_id(reg):
    result = {}
    for rec in reg['publications']:
        work = rec['work_id']
        if not isinstance(work, str) or not work or work in result:
            raise ValueError('invalid or duplicated work_id')
        result[work] = rec
    return result


def archives(reg):
    result = {}
    for asset in reg.get('preserved_assets', []):
        path = asset['path']
        if not FILE.fullmatch(path) or path in result:
            raise ValueError('invalid or duplicated preserved asset')
        result[path] = asset
    return result


def withdrawn_assets(reg):
    # Withdrawn editions leave the public repository but keep their exact
    # identity here, so the byte-identical private copy can be verified later.
    result = {}
    for asset in reg.get('withdrawn_assets', []):
        path = asset['path']
        if not FILE.fullmatch(path) or path in result:
            raise ValueError('invalid or duplicated withdrawn asset')
        for key in ('git_blob_sha1', 'bytes', 'sha256', 'withdrawn', 'private_copy'):
            if not asset.get(key):
                raise ValueError('withdrawn asset record incomplete: ' + key)
        result[path] = asset
    return result


class Node:
    def __init__(self, tag, attrs=()):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []

    @property
    def classes(self):
        return set((self.attrs.get('class') or '').split())


class MainParser(HTMLParser):
    """Parse the explicitly closed <main> structure used by all seven works.

    A missing/duplicate main or malformed research markup fails closed. Do not
    silently infer browser repair of damaged article markup.
    """
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.mains = []

    def handle_starttag(self, tag, attrs):
        if tag == 'main' and self.stack:
            raise ValueError('nested main is not allowed')
        if tag == 'main' and not self.stack:
            node = Node(tag, attrs)
            self.mains.append(node)
            self.stack.append(node)
        elif self.stack:
            node = Node(tag, attrs)
            self.stack[-1].children.append(node)
            if tag not in VOID:
                self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self.stack and tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.stack:
            if self.stack[-1].tag != tag:
                raise ValueError('malformed main markup near </' + tag + '>')
            self.stack.pop()

    def handle_data(self, data):
        if self.stack:
            self.stack[-1].children.append(data)


def parse_main(source):
    p = MainParser()
    p.feed(source)
    p.close()
    if p.stack or len(p.mains) != 1:
        raise ValueError('expected one explicitly closed main')
    return p.mains[0]


def walk(node):
    yield node
    for child in node.children:
        if isinstance(child, Node):
            yield from walk(child)


def plain(node):
    parts = [' '] if node.tag in BLOCK else []
    for child in node.children:
        parts.append(child if isinstance(child, str) else plain(child))
    if node.tag in BLOCK:
        parts.append(' ')
    return ''.join(parts)


def hidden(node):
    a = node.attrs
    return ('hidden' in a or 'inert' in a or (a.get('aria-hidden') or '').lower() == 'true'
            or bool(re.search(r'(?:display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse))\b',
                              a.get('style') or '', re.I)))


def local_href(page, href):
    # Equivalent root-relative, page-relative and canonical same-origin URLs.
    return urljoin(ORIGIN + page, href)


def asset_path(page, src):
    url = urlsplit(local_href(page, src))
    path = unquote(url.path).lstrip('/')
    if (url.scheme != 'https' or url.netloc != 'nciresearch.org' or url.query or url.fragment
            or not path or any(part in ('', '.', '..') for part in path.split('/'))
            or '\\' in path or '\x00' in path):
        raise ValueError('research figure must be a safe local asset')
    return path


def read_local(root, path):
    target = root / path
    if not target.is_file() or target.is_symlink() or root.resolve() not in target.resolve().parents:
        raise ValueError('missing or unsafe local file: ' + path)
    return target.read_bytes()


def direct_download(main, page, path):
    def visit(node, blocked=False):
        blocked = blocked or hidden(node) or node.tag in ('script', 'style', 'template')
        if (not blocked and node.tag == 'a' and node.attrs.get('href')
                and local_href(page, node.attrs['href']) == ORIGIN + path
                and norm(plain(node) + ' ' + (node.attrs.get('aria-label') or ''))):
            return True
        return any(visit(c, blocked) for c in node.children if isinstance(c, Node))
    return visit(main)


def _editorial_node_signature(node):
    """Exact parsed subtree, including attributes and decoded character references."""
    return (node.tag, tuple(sorted(node.attrs.items())), tuple(
        _editorial_node_signature(c) if isinstance(c, Node) else c
        for c in node.children))


def reconcile_pr62_editorial(main, approved_main, editorial_main, page):
    """Map only the reviewed citation and two version-note renderings to PR #60.

    Compare the complete candidate subtree to the pinned PR #62 subtree. Never
    skip a citation, accept a prefix as an alias, or normalize arbitrary dates.
    The actual document links are checked before this in-memory substitution.
    """
    if page not in PR62_PAGES:
        return

    def summary(tree):
        matches = [n for n in walk(tree) if 'scholarly-summary' in n.classes]
        if len(matches) != 1:
            raise ValueError('expected one scholarly summary for PR #62 editorial review')
        return matches[0]

    def select(parent, predicate):
        matches = [n for n in parent.children if isinstance(n, Node) and predicate(n)]
        if len(matches) != 1:
            raise ValueError('pinned editorial or edition paragraph missing or ambiguous')
        return matches[0]

    def citation(n):
        return n.tag == 'p' and n.attrs.get('id') == 'scholarly-citation'

    def note(prefix):
        return lambda n: (n.tag == 'p' and not n.attrs.get('id')
                          and norm(plain(n)).startswith(prefix))

    current, approved, editorial = map(summary, (main, approved_main, editorial_main))
    selectors = [(citation, citation)]
    if page in PR62_NOTE_PAGES:
        selectors.append((note('Matching document editions ('),
                          note('Current PDF and Word files (')))
    for old_selector, new_selector in selectors:
        old = select(approved, old_selector)
        new = select(editorial, new_selector)
        signature = _editorial_node_signature(new)
        matches = [i for i, n in enumerate(current.children)
                   if isinstance(n, Node) and _editorial_node_signature(n) == signature]
        if len(matches) > 1:
            raise ValueError('duplicate PR #62 editorial paragraph')
        if matches:
            current.children[matches[0]] = old


def apply_pr62_editorial(root, main, approved_main, page, source_commit):
    # Later editions must be compared against their own reviewed source, not PR #62.
    if source_commit != BASE_COMMIT or page not in PR62_PAGES:
        return
    git(root, 'merge-base', '--is-ancestor', PR62_EDITORIAL_COMMIT, 'HEAD')
    editorial = parse_main(committed(root, PR62_EDITORIAL_COMMIT, page).decode('utf-8'))
    reconcile_pr62_editorial(main, approved_main, editorial, page)


def content(main, page, read_asset):
    """Text, citation targets, table semantics and local figure bytes.

    Generic wrappers and style attributes do not enter the comparison. Preserve
    inline word boundaries; ignore indentation, entities and block line wraps.
    """
    bodies = [n for n in walk(main) if n.tag == 'article' and 'brief-body' in n.classes]
    if len(bodies) != 1 or sum(n.tag == 'h1' for n in walk(main)) != 1:
        raise ValueError('expected one brief-body article and one title in main')
    for ident in ('scholarly-abstract', 'scholarly-citation'):
        if sum(n.attrs.get('id') == ident for n in walk(main)) != 1:
            raise ValueError('expected exactly one ' + ident)
    text, links, structure, figures = [], [], [], []

    def visit(node, parent=None):
        tag, a = node.tag, node.attrs
        if tag in ('script', 'style', 'template'):
            raise ValueError('dynamic or non-rendered markup inside protected main')
        if (node.classes & FURNITURE or 'edition-note' in node.classes):
            return
        # Version-note paragraphs in the scholarly summary are protected.
        # Reading-time and cosmetic Updated date can change independently of
        # research_revision. Keep published date, author, standards and byline.
        if parent is not None and 'meta-row' in parent.classes and tag == 'span':
            first = next((c for c in node.children if isinstance(c, Node)), None)
            if first is not None and first.tag == 'strong' and norm(plain(first)) in ('Reading time', 'Updated'):
                return
        if hidden(node):
            raise ValueError('protected research contains hidden markup')
        if tag in ('svg', 'picture', 'iframe', 'object', 'embed', 'canvas', 'video', 'audio', 'math'):
            raise ValueError('unsupported research media; review and extend guard before publication')
        if tag in BLOCK:
            text.append(' ')
        if tag == 'a' and a.get('href'):
            links.append((norm(plain(node)), local_href(page, a['href'])))
        if tag in ('table', 'tr', 'td', 'th', 'ol', 'ul', 'li', 'dl', 'dt', 'dd'):
            # Preserve cell/row and list boundaries even if concatenated text
            # is unchanged. Ignore classes, responsive wrappers and thead/tbody.
            attrs = tuple((k, a[k]) for k in ('rowspan', 'colspan', 'scope', 'headers', 'start', 'value', 'reversed') if k in a)
            structure.append((tag, attrs))
        if tag == 'img':
            if a.get('alt') is None or not a.get('src') or a.get('srcset'):
                raise ValueError('research image needs alt and a single local source')
            path = asset_path(page, a['src'])
            figures.append((path, norm(a['alt']), hashlib.sha256(read_asset(path)).hexdigest()))
        for c in node.children:
            if isinstance(c, str):
                text.append(c)
            else:
                visit(c, node)
        if tag in ('table', 'tr', 'td', 'th', 'ol', 'ul', 'li', 'dl', 'dt', 'dd'):
            # Include cell/item text: moving a word between adjacent cells can
            # change the finding while leaving flattened text and tags unchanged.
            structure.append(('/' + tag, norm(plain(node))))
        if tag in BLOCK:
            text.append(' ')

    visit(main)
    return {'research text': norm(''.join(text)), 'citation/link targets': links,
            'table/list structure': structure, 'figures and alt text': figures}


def validate_docx(data):
    if not data.startswith(b'PK\x03\x04') or len(data) > 5_000_000:
        raise ValueError('Word edition is not a supported DOCX or exceeds 5 MB')
    try:
        with ZipFile(io.BytesIO(data)) as z:
            infos = z.infolist()
            names = [i.filename for i in infos]
            if (len(infos) > 2000 or sum(i.file_size for i in infos) > 50_000_000
                    or len(names) != len(set(names)) or any(i.flag_bits & 1 for i in infos)):
                raise ValueError('unsafe DOCX package')
            if any(n.lower().endswith('vbaproject.bin') for n in names):
                raise ValueError('macro-enabled Word edition is not allowed')
            if not {'[Content_Types].xml', '_rels/.rels', 'word/document.xml'} <= set(names):
                raise ValueError('DOCX package lacks required Word parts')
            if z.testzip() is not None:
                raise ValueError('corrupt DOCX package')
            types = ET.fromstring(z.read('[Content_Types].xml'))
            if not any(n.get('PartName') == '/word/document.xml' and n.get('ContentType') ==
                       'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'
                       for n in types.findall('{' + CONTENT_NS + '}Override')):
                raise ValueError('DOCX main part is not a standard editable Word document')
            doc = ET.fromstring(z.read('word/document.xml'))
            if doc.tag != '{' + WORD_NS + '}document' or not any(
                    norm(n.text or '') for n in doc.findall('.//{' + WORD_NS + '}body//{' + WORD_NS + '}t')):
                raise ValueError('DOCX main document has no editable text')
    except (BadZipFile, ET.ParseError, RuntimeError, NotImplementedError, OSError) as exc:
        raise ValueError('invalid DOCX package: ' + str(exc)) from exc


def pair(record):
    pdf, docx = record['equivalent_pdf'], record['equivalent_docx']
    if not isinstance(pdf, dict) or not isinstance(docx, dict):
        raise ValueError('both approved PDF and Word records are required')
    url = pdf['url']
    if not isinstance(url, str) or not url.startswith(ORIGIN):
        raise ValueError('invalid equivalent PDF URL')
    paths = (url[len(ORIGIN):], docx['path'])
    if any(not isinstance(p, str) or not FILE.fullmatch(p) or not p.endswith('.' + suffix)
           for p, suffix in zip(paths, ('pdf', 'docx'))):
        raise ValueError('equivalent editions must use safe root PDF/Word filenames')
    revision = record['research_revision']
    if record.get('download_edition') != revision or any(a.get('research_revision') != revision for a in (pdf, docx)):
        raise ValueError('PDF/Word/download revision does not match research revision')
    if (pdf.get('verified_fulltext') is not True or pdf.get('title') != record['title']
            or pdf.get('authors') != record['authors']):
        raise ValueError('PDF identity is not approved')
    if any(not isinstance(a.get('sha256'), str) or not SHA.fullmatch(a['sha256']) for a in (pdf, docx)):
        raise ValueError('invalid approved edition SHA-256')
    if not set(paths) <= set(record['existing_downloads']):
        raise ValueError('approved editions missing from existing_downloads')
    return tuple(zip(paths, (pdf['sha256'], docx['sha256'])))


def archive_pair(root, old_record, new_record, preserved, initial_commit):
    old = pair(old_record)
    new = pair(new_record)
    if old == new:
        if new_record.get('edition_source_commit', initial_commit) != old_record.get('edition_source_commit', initial_commit):
            raise ValueError('cannot re-baseline an unchanged PDF/Word pair')
        return
    # A new research edition must not overwrite either earlier edition, even
    # if its register hash is changed. Historical files remain byte-identical.
    if set(p for p, _ in old) & set(p for p, _ in new):
        raise ValueError('new edition must use new PDF and Word filenames')
    if any(before[1] == after[1] for before, after in zip(old, new)):
        raise ValueError('new edition must replace both approved document hashes')
    if new_record['research_revision'] < old_record['research_revision']:
        raise ValueError('research revision cannot move backward')
    for path, digest in old:
        data = read_local(root, path)
        blob = hashlib.sha1(('blob %d\0' % len(data)).encode() + data).hexdigest()
        if (hashlib.sha256(data).hexdigest() != digest or path not in preserved
                or preserved[path].get('git_blob_sha1') != blob or preserved[path].get('bytes') != len(data)):
            raise ValueError('prior approved edition must be retained in preserved_assets: ' + path)
        if path not in new_record['existing_downloads']:
            raise ValueError('prior edition removed from existing_downloads: ' + path)


def check_edition_integrity(root, report_failure, *, initial_commit=BASE_COMMIT, previous_commit=None):
    root = Path(root)
    def fail(path, message):
        report_failure(str(path), 'Edition integrity: ' + message)

    try:
        current = read_registry((root / REGISTER).read_bytes())
        if not COMMIT.fullmatch(initial_commit):
            raise ValueError('initial source commit must be a full Git SHA')
        initial = read_registry(committed(root, initial_commit, REGISTER))
        prior = [initial]
        if previous_commit:
            if not COMMIT.fullmatch(previous_commit):
                raise ValueError('previous commit must be a full Git SHA')
            prior.append(read_registry(committed(root, previous_commit, REGISTER)))
        now = by_id(current)
        preserved = archives(current)
        withdrawn = withdrawn_assets(current)
        listed = set().union(*(set(r.get('existing_downloads', [])) for r in current['publications']))
        for path in withdrawn:
            if path in preserved:
                fail(path, 'asset listed as both preserved and withdrawn')
            if path in listed:
                fail(path, 'withdrawn asset is still a registered download')
            if (root / path).exists():
                fail(path, 'withdrawn asset is still in the repository')
        for old_registry in prior:
            for path, asset in withdrawn_assets(old_registry).items():
                if withdrawn.get(path) != asset:
                    fail(path, 'previous withdrawn asset record removed or changed')
            for path, asset in archives(old_registry).items():
                if path in withdrawn:
                    if (withdrawn[path].get('git_blob_sha1') != asset['git_blob_sha1']
                            or withdrawn[path].get('bytes') != asset['bytes']):
                        fail(path, 'withdrawn asset does not match its preserved record')
                    continue
                if preserved.get(path) != asset:
                    fail(path, 'previous preserved asset record removed or changed')
                else:
                    try:
                        data = read_local(root, path)
                        blob = hashlib.sha1(('blob %d\0' % len(data)).encode() + data).hexdigest()
                        if len(data) != asset['bytes'] or blob != asset['git_blob_sha1']:
                            raise ValueError('previous preserved asset bytes changed')
                    except (KeyError, TypeError, ValueError, OSError) as exc:
                        fail(path, str(exc))
            for work, old in by_id(old_registry).items():
                if work not in now:
                    fail(work, 'previous registered work removed')
                    continue
                try:
                    if not set(old['existing_downloads']) <= set(now[work]['existing_downloads']):
                        raise ValueError('historical downloads removed from register')
                    archive_pair(root, old, now[work], preserved, initial_commit)
                except (KeyError, TypeError, ValueError, OSError) as exc:
                    fail(work, str(exc))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        fail(REGISTER, str(exc)); return

    approved_registries = {initial_commit: by_id(initial)}
    seen_files = set()
    for work, rec in now.items():
        path = rec.get('path', work)
        try:
            if not isinstance(path, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*\.html', path):
                raise ValueError('unsafe canonical article path')
            commit = rec.get('edition_source_commit', initial_commit)
            if not isinstance(commit, str) or not COMMIT.fullmatch(commit):
                raise ValueError('edition_source_commit must be a full reviewed Git SHA')
            if commit not in approved_registries:
                # The exact content commit must be part of the checkout history.
                # Do not fetch or follow mutable branch names from a candidate.
                git(root, 'merge-base', '--is-ancestor', commit, 'HEAD')
                approved_registries[commit] = by_id(read_registry(committed(root, commit, REGISTER)))
            if work not in approved_registries[commit]:
                raise ValueError('work absent from approved source commit; review required')
            approved = approved_registries[commit][work]
            for key in ('path', 'canonical', 'title', 'authors', 'institution', 'original_publication',
                        'citation_publication_date', 'research_revision', 'report_number', 'download_edition',
                        'equivalent_pdf', 'equivalent_docx'):
                if rec.get(key) != approved.get(key):
                    raise ValueError('current ' + key + ' differs from reviewed edition register')
            files = pair(rec)
            if any(p in seen_files for p, _ in files):
                raise ValueError('duplicate equivalent edition path across works')
            seen_files.update(p for p, _ in files)
            main = parse_main(read_local(root, path).decode('utf-8'))
            old_main = parse_main(committed(root, commit, path).decode('utf-8'))
            for (name, expected), suffix in zip(files, ('pdf', 'docx')):
                data = read_local(root, name)
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError('approved ' + suffix + ' SHA-256 mismatch: ' + name)
                if hashlib.sha256(committed(root, commit, name)).hexdigest() != expected:
                    raise ValueError('reviewed source commit does not contain the approved ' + suffix)
                if suffix == 'docx':
                    validate_docx(data)
                elif not data.startswith(b'%PDF-') or len(data) > 5_000_000:
                    raise ValueError('invalid approved PDF')
                if not direct_download(main, path, name):
                    raise ValueError('approved ' + suffix + ' has no visible direct article link')
            apply_pr62_editorial(root, main, old_main, path, commit)
            old = content(old_main, path, lambda p: committed(root, commit, p))
            new = content(main, path, lambda p: read_local(root, p))
            changes = [key for key in old if old[key] != new[key]]
            if changes:
                raise ValueError('current article differs from reviewed edition (' + ', '.join(changes) +
                                 '); review and synchronize both downloads before changing edition_source_commit')
        except (KeyError, TypeError, ValueError, OSError) as exc:
            fail(path, str(exc))


if __name__ == '__main__':
    problems = []
    check_edition_integrity(Path.cwd(), lambda p, msg: problems.append(p + ': ' + msg),
                            previous_commit=os.environ.get('NCI_EDITION_PREVIOUS_COMMIT') or None)
    for problem in problems:
        print(problem)
    if problems:
        raise SystemExit(1)
    print('Edition integrity check passed.')
