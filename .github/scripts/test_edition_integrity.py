"""Offline regression tests with disposable local Git fixtures, not the live repository."""
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from check_edition_integrity import (CONTENT_NS, WORD_NS, REGISTER, check_edition_integrity,
                                     content, parse_main, validate_docx,
                                     reconcile_pr62_editorial, apply_pr62_editorial)

PAGE = 'study.html'
WORK = 'nci:study'
PDF = 'study-2026-12-13.pdf'
DOCX = 'study-2026-12-13.docx'
FIGURE = 'social/grid.svg'
SOURCE = '''<!doctype html><html><head><title>Study</title></head><body>
<header><p>Header and menu</p></header><main id="main">
<section class="brief-hero"><div class="container"><p class="brief-kicker">Policy brief</p>
<h1>Study</h1><p class="brief-subtitle">Limits of evidence.</p>
<div class="meta-row"><span><strong>Published</strong> December 13, 2026</span><span><strong>Author</strong> NCI</span><span><strong>Updated</strong> December 13, 2026</span><span><strong>Reading time</strong> 10 min</span></div>
<div class="tags"><span>Policy</span></div><div class="scholarly-summary">
<p id="scholarly-abstract"><strong>Abstract.</strong> The rate was 46% &amp; the evidence is preliminary.</p>
<p id="scholarly-citation"><strong>Suggested citation.</strong> NCI (2026). Study. Research revision: 2026-12-13.</p>
<p class="muted">Matching document editions (research revision 2026-12-13): <a href="/study-2026-12-13.pdf">PDF</a> · <a href="/study-2026-12-13.docx">Word</a>.</p></div>
<div class="brief-actions"><a href="/study-2026-12-13.pdf">PDF</a><a href="/study-2026-12-13.docx">Word</a><a href="/briefs.html">All briefs</a></div>
<p class="edition-note">Earlier editions retained.</p></div></section>
<div class="brief-layout"><article class="brief-body reading"><div class="callout"><p>Not a causal result.</p></div>
<section id="findings"><h2>Findings</h2><p>Estimate: <strong>-6.5%</strong> (2026). A small sample.</p>
<p>Costs $50 per unit. <a href="#s1">[1]</a></p>
<table><thead><tr><th scope="col">Group</th><th>Rate</th></tr></thead><tbody><tr><td>Group A</td><td>46%</td></tr><tr><td>Group B</td><td>20%</td></tr></tbody></table>
<img src="/social/grid.svg" alt="Rate comparison" width="800" height="400"/>
<details><summary>Method</summary><p>Records checked through December 13.</p></details></section>
<section id="sources"><h2>References</h2><ol><li id="s1"><a href="https://example.org/record">Primary record</a>.</li></ol></section>
<section class="related-briefs"><h2>Related analysis</h2><article><p>Other brief.</p></article></section>
<p class="back-to-top"><a href="#top">Back to top</a></p>
<div class="brief-footer-note"><p>Independent analysis, not an endorsement.</p></div></article>
<aside class="brief-toc"><a href="#findings">Findings</a></aside></div></main>
<footer>Footer</footer></body></html>'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def word(text='Original research', missing=False, macro=False):
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as z:
        z.writestr('[Content_Types].xml', '<Types xmlns="%s"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>' % CONTENT_NS)
        z.writestr('_rels/.rels', '<Relationships/>')
        if not missing:
            z.writestr('word/document.xml', '<w:document xmlns:w="%s"><w:body><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:body></w:document>' % (WORD_NS, text))
        if macro:
            z.writestr('word/vbaProject.bin', b'macro')
    return buf.getvalue()


class Fixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Local test fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.write(PAGE, SOURCE)
        self.write(FIGURE, b'<svg>rate 46%</svg>')
        self.write(PDF, b'%PDF-1.4\nfixture approved PDF\n')
        self.write(DOCX, word())
        self.write('archive.pdf', b'%PDF-1.4\narchive\n')
        self.reg = {'schema_version': 1, 'publications': [{
            'work_id': WORK, 'path': PAGE, 'canonical': 'https://nciresearch.org/' + PAGE,
            'title': 'Study', 'authors': ['NCI'], 'institution': 'NCI',
            'original_publication': '2026-12-13', 'citation_publication_date': '2026',
            'report_number': None, 'research_revision': '2026-12-13', 'download_edition': '2026-12-13',
            'equivalent_pdf': {'url': 'https://nciresearch.org/' + PDF, 'sha256': sha(self.read(PDF)),
                               'verified_fulltext': True, 'title': 'Study', 'authors': ['NCI'], 'research_revision': '2026-12-13'},
            'equivalent_docx': {'path': DOCX, 'sha256': sha(self.read(DOCX)), 'research_revision': '2026-12-13'},
            'existing_downloads': [PDF, DOCX, 'archive.pdf']}],
            'preserved_assets': [self.archive('archive.pdf')]}
        self.save()
        self.base = self.commit('reviewed editions')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.STDOUT).decode().strip()

    def write(self, path, data):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data.encode() if isinstance(data, str) else data)

    def read(self, path):
        return (self.root / path).read_bytes()

    def edit(self, old, new):
        source = self.read(PAGE).decode()
        self.assertIn(old, source)
        self.write(PAGE, source.replace(old, new))

    @property
    def record(self):
        return self.reg['publications'][0]

    def save(self):
        self.write(REGISTER, json.dumps(self.reg))

    def archive(self, path):
        data = self.read(path)
        return {'path': path, 'bytes': len(data), 'git_blob_sha1': hashlib.sha1(('blob %d\0' % len(data)).encode() + data).hexdigest()}

    def commit(self, message):
        self.git('add', '.')
        self.git('commit', '-qm', message)
        return self.git('rev-parse', 'HEAD')

    def problems(self, previous=None, base=None):
        problems = []
        check_edition_integrity(self.root, lambda path, why: problems.append(path + ': ' + why),
                                initial_commit=base or self.base, previous_commit=previous)
        return '\n'.join(problems)

    def reject(self, message, previous=None):
        self.assertIn(message, self.problems(previous))

    def test_01_reviewed_baseline_passes(self):
        self.assertEqual(self.problems(), '')

    def test_02_format_whitespace_entities_inline_wrappers_pass(self):
        self.edit('46% &amp; the evidence', '46% &#38;\n  the <span>evidence</span>')
        self.edit('<strong>-6.5%</strong>', '<em class="new-font">-6.5%</em>')
        self.edit('A small sample.', 'A   small\n sample.')
        self.edit('<section id="findings">', '<section id="findings" class="new-grid">\n<div>')
        self.edit('</details></section>', '</details></div>\n</section>')
        self.edit('width="800" height="400"', 'width="600" height="300"')
        self.edit('<thead>', '<thead class="sticky">')
        self.edit('<article class="brief-body reading">', '<article class="reading brief-body extra">')
        self.assertEqual(self.problems(), '')

    def test_03_chrome_toc_related_download_labels_pass(self):
        self.edit('Header and menu', 'Different menu')
        self.edit('Footer</footer>', 'New footer</footer>')
        self.edit('Other brief.', 'Different recommendation card.')
        self.edit('Back to top', 'Return to beginning')
        self.edit('>All briefs<', '>Library<')
        self.edit('>Findings</a></aside>', '>Read findings</a></aside>')
        self.edit('10 min', '12 min')
        self.edit('<strong>Updated</strong> December 13, 2026', '<strong>Updated</strong> December 14, 2026')
        self.edit('href="/study-2026-12-13.docx">Word</a><a href="/briefs.html">',
                  'href="study-2026-12-13.docx">Editable file</a><a href="/briefs.html">')
        self.assertEqual(self.problems(), '')

    def test_04_css_and_same_origin_link_spelling_pass(self):
        self.write('nci-public.css', b'.reading { max-width: 80ch }')
        self.edit('href="#s1"', 'href="https://nciresearch.org/study.html#s1"')
        self.edit('src="/social/grid.svg"', 'src="social/grid.svg"')
        self.assertEqual(self.problems(), '')

    def test_05_numeric_finding_fails(self):
        self.edit('-6.5%', '6.5%')
        self.reject('research text')

    def test_06_negation_and_limitations_fail(self):
        self.edit('Not a causal result.', 'A causal result.')
        self.reject('research text')

    def test_07_abstract_fails(self):
        self.edit('evidence is preliminary', 'evidence is definitive')
        self.reject('research text')

    def test_08_subtitle_fails(self):
        self.edit('Limits of evidence.', 'Final evidence.')
        self.reject('research text')

    def test_09_citation_text_fails(self):
        self.edit('NCI (2026).', 'NCI (2025).')
        self.reject('research text')

    def test_10_source_target_fails_even_when_label_same(self):
        self.edit('https://example.org/record', 'https://example.org/other')
        self.reject('citation/link targets')

    def test_11_table_cell_move_fails_even_same_flat_text(self):
        self.edit('<td>Group A</td><td>46%</td>', '<td>Group</td><td>A 46%</td>')
        self.reject('table/list structure')

    def test_12_table_span_fails(self):
        self.edit('<td>46%</td>', '<td colspan="2">46%</td>')
        self.reject('table/list structure')

    def test_13_figure_bytes_fails_even_same_src(self):
        self.write(FIGURE, b'<svg>rate 90%</svg>')
        self.reject('figures and alt text')

    def test_14_alt_text_fails(self):
        self.edit('alt="Rate comparison"', 'alt="Unrelated figure"')
        self.reject('figures and alt text')

    def test_15_hidden_research_fails(self):
        self.edit('<p>Not a causal result.</p>', '<p hidden>Not a causal result.</p>')
        self.reject('hidden markup')

    def test_16_missing_docx_record_fails(self):
        del self.record['equivalent_docx']; self.save()
        self.assertTrue(self.problems())

    def test_17_docx_revision_mismatch_fails(self):
        self.record['equivalent_docx']['research_revision'] = '2026-12-12'; self.save()
        self.reject('equivalent_docx differs')

    def test_18_docx_bytes_changed_fails(self):
        self.write(DOCX, word('Changed research'))
        self.reject('docx SHA-256 mismatch')

    def test_19_missing_docx_fails(self):
        (self.root / DOCX).unlink()
        self.reject('missing or unsafe local file')

    def test_20_direct_link_missing_or_hidden_fails(self):
        self.edit('href="/study-2026-12-13.docx"', 'href="/archive.pdf"')
        self.reject('no visible direct article link')
        self.write(PAGE, SOURCE.replace('href="/study-2026-12-13.docx"', 'hidden href="/study-2026-12-13.docx"'))
        self.reject('no visible direct article link')

    def test_21_wrong_pdf_bytes_fails(self):
        self.write(PDF, b'%PDF-1.4\nwrong bytes')
        self.reject('pdf SHA-256 mismatch')

    def test_22_hash_rewrite_without_review_fails(self):
        self.write(DOCX, word('Changed research'))
        self.record['equivalent_docx']['sha256'] = sha(self.read(DOCX)); self.save()
        self.reject('new edition must use new PDF and Word filenames')

    def test_23_rebaseline_old_pair_fails(self):
        self.edit('-6.5%', '6.5%')
        commit = self.commit('unapproved web-only changes')
        self.record['edition_source_commit'] = commit; self.save()
        self.reject('cannot re-baseline an unchanged PDF/Word pair')

    def test_24_preserved_asset_record_removed_fails(self):
        self.reg['preserved_assets'] = []; self.save()
        self.reject('previous preserved asset record removed')

    def withdraw_fixture(self):
        self.write('legacy.pdf', b'%PDF-1.4\nlegacy\n')
        self.reg['preserved_assets'].append(self.archive('legacy.pdf')); self.save()
        base = self.commit('legacy preserved')
        record = dict(self.archive('legacy.pdf'), sha256=sha(self.read('legacy.pdf')),
                      withdrawn='2026-12-18', private_copy='NCI private edition archive')
        self.reg['preserved_assets'] = [a for a in self.reg['preserved_assets'] if a['path'] != 'legacy.pdf']
        return base, record

    def test_24a_withdrawn_asset_removed_with_matching_record_passes(self):
        base, record = self.withdraw_fixture()
        (self.root / 'legacy.pdf').unlink()
        self.reg['withdrawn_assets'] = [record]; self.save()
        self.assertEqual(self.problems(previous=base), '')

    def test_24b_withdrawn_asset_still_present_fails(self):
        base, record = self.withdraw_fixture()
        self.reg['withdrawn_assets'] = [record]; self.save()
        self.reject('withdrawn asset is still in the repository', previous=base)

    def test_24c_withdrawn_asset_hash_mismatch_fails(self):
        base, record = self.withdraw_fixture()
        (self.root / 'legacy.pdf').unlink()
        record['git_blob_sha1'] = '0' * 40
        self.reg['withdrawn_assets'] = [record]; self.save()
        self.reject('withdrawn asset does not match its preserved record', previous=base)

    def test_24d_registered_download_cannot_be_withdrawn(self):
        record = dict(self.archive('archive.pdf'), sha256=sha(self.read('archive.pdf')),
                      withdrawn='2026-12-18', private_copy='NCI private edition archive')
        (self.root / 'archive.pdf').unlink()
        self.reg['preserved_assets'] = []; self.reg['withdrawn_assets'] = [record]; self.save()
        self.reject('withdrawn asset is still a registered download')

    def test_24e_withdrawn_record_cannot_be_dropped_later(self):
        base, record = self.withdraw_fixture()
        (self.root / 'legacy.pdf').unlink()
        self.reg['withdrawn_assets'] = [record]; self.save()
        later = self.commit('withdrawn')
        self.reg['withdrawn_assets'] = []; self.save()
        self.reject('previous withdrawn asset record removed or changed', previous=later)

    def test_25_registration_removed_fails(self):
        self.reg['publications'] = []; self.save()
        self.reject('previous registered work removed')

    def test_26_missing_history_fails_closed(self):
        self.assertIn('Git history unavailable', self.problems(base='0' * 40))

    def test_27_malformed_article_fails(self):
        self.edit('</details></section>', '</section>')
        self.reject('malformed main markup')

    def test_28_package_validator(self):
        validate_docx(word())
        for broken in (b'not a ZIP', b'PK\x03\x04junk', word(missing=True), word(''), word(macro=True)):
            with self.subTest(broken=broken[:12]), self.assertRaises(ValueError):
                validate_docx(broken)

    def new_pair(self, revision, preserve=True, update_word=True):
        old_pdf = self.record['equivalent_pdf']['url'].rsplit('/', 1)[1]
        old_doc = self.record['equivalent_docx']['path']
        new_pdf, new_doc = 'study-' + revision + '.pdf', 'study-' + revision + '.docx'
        self.write(new_pdf, b'%PDF-1.4\n' + revision.encode())
        self.write(new_doc, word('New ' + revision) if update_word else self.read(old_doc))
        self.edit(old_pdf, new_pdf); self.edit(old_doc, new_doc)
        self.edit('Research revision: ' + self.record['research_revision'], 'Research revision: ' + revision)
        self.record['research_revision'] = self.record['download_edition'] = revision
        self.record['equivalent_pdf'].update(url='https://nciresearch.org/' + new_pdf, sha256=sha(self.read(new_pdf)), research_revision=revision)
        self.record['equivalent_docx'].update(path=new_doc, sha256=sha(self.read(new_doc)), research_revision=revision)
        self.record['existing_downloads'] += [new_pdf, new_doc]
        if preserve:
            self.reg['preserved_assets'] += [self.archive(old_pdf), self.archive(old_doc)]
        self.record.pop('edition_source_commit', None)
        self.save()
        commit = self.commit('reviewed new text and both matching files (fixture)')
        self.record['edition_source_commit'] = commit; self.save()
        return commit

    def test_29_new_reviewed_pair_passes_and_previous_is_retained(self):
        self.edit('-6.5%', '-7.0%')
        self.new_pair('2026-12-14')
        self.assertEqual(self.problems(previous=self.base), '')

    def test_30_new_pair_without_archive_fails(self):
        self.edit('-6.5%', '-7.0%')
        self.new_pair('2026-12-14', preserve=False)
        self.reject('prior approved edition must be retained')

    def test_31_one_unchanged_binary_fails(self):
        self.edit('-6.5%', '-7.0%')
        self.new_pair('2026-12-14', update_word=False)
        self.reject('must replace both approved document hashes')

    def test_32_second_revision_must_retain_intermediate_pair(self):
        self.edit('-6.5%', '-7.0%')
        self.new_pair('2026-12-14')
        first = self.commit('first source pin (fixture)')
        self.edit('-7.0%', '-8.0%')
        self.new_pair('2026-12-15', preserve=False)
        self.reject('prior approved edition must be retained', previous=first)

    def test_33_record_path_traversal_rejected(self):
        self.record['equivalent_docx']['path'] = '../study.docx'; self.save()
        self.reject('safe root PDF/Word filenames')

    def test_34_preserved_current_pair_cannot_be_overwritten(self):
        self.edit('-6.5%', '-7.0%'); self.new_pair('2026-12-14')
        self.write(PDF, b'%PDF-1.4\nchanged old edition')
        self.reject('prior approved edition must be retained')

    def test_35_new_source_commit_must_be_available(self):
        self.record['edition_source_commit'] = 'f' * 40; self.save()
        self.reject('Git history unavailable')

    def test_36_scholarly_version_note_is_protected(self):
        self.edit('Matching document editions (research revision 2026-12-13):', 'Matching document editions (research revision 2026-12-13): download files')
        self.reject('research text')

    def test_37_addition_outside_body_but_inside_main_fails(self):
        self.edit('<div class="brief-layout">', '<p>New research conclusion.</p><div class="brief-layout">')
        self.reject('research text')

    def test_38_nonpartisan_disclaimer_change_fails(self):
        self.edit('Independent analysis, not an endorsement.', 'We endorse the bill.')
        self.reject('research text')

    def test_39_historical_archive_bytes_changed_fails(self):
        self.write('archive.pdf', b'%PDF-1.4\nreplacement')
        self.reject('previous preserved asset bytes changed')

    def test_40_nested_main_fails(self):
        self.edit('<div class="brief-layout">', '<main><div class="brief-layout">')
        self.reject('nested main')


class PR62EditorialTests(unittest.TestCase):
    # Representative literal citation and version-note formats from PR #62.
    PAGE = 'brief-prediction-markets-risk-ownership.html'
    OLD_CITATION = ('<p id="scholarly-citation" class="muted"><strong>Suggested citation.</strong> '
                    'Norman, D. (2026). <em>Who Owns the Risk? Sports Event Contracts in Michigan</em>. '
                    'Northstar Civic Institute. <a href="https://nciresearch.org/' + PAGE + '">'
                    'Canonical web edition</a>. Original publication: 2026-10-21. '
                    'Research revision: 2026-12-13.</p>')
    NEW_CITATION = OLD_CITATION.replace('Canonical web edition', 'Online edition').replace(
        'Original publication: 2026-10-21. Research revision: 2026-12-13.',
        'First published October 21, 2026; updated December 13, 2026.')
    OLD_NOTE = ('<p class="muted">Matching document editions (research revision 2026-12-13): '
                '<a href="/brief-prediction-markets-risk-ownership-2026-12-13.pdf">PDF</a> '
                '\u00b7 <a href="/brief-prediction-markets-risk-ownership-2026-12-13.docx">Word</a>. '
                'Earlier editions (research revision 2026-12-10, before the December 13 corrections and updates): '
                '<a href="/brief-prediction-markets-risk-ownership-2026-12-10.pdf">PDF</a> '
                '\u00b7 <a href="/brief-prediction-markets-risk-ownership-2026-12-10.docx">Word</a>.</p>')
    NEW_NOTE = OLD_NOTE.replace('Matching document editions (research revision 2026-12-13):',
                                'Current PDF and Word files (updated December 13, 2026):').replace(
        'Earlier editions (research revision 2026-12-10, before', 'Earlier files (December 10, 2026, before')

    def fixture(self, citation, note):
        return ('<main><h1>Study</h1><div class="scholarly-summary">'
                '<p id="scholarly-abstract">Evidence is preliminary.</p>' + citation + note +
                '</div><article class="brief-body"><p>Finding: 46%.</p>'
                '<p>Not causal. <a href="https://example.org/record">Source</a></p>'
                '</article></main>')

    def setUp(self):
        self.approved = self.fixture(self.OLD_CITATION, self.OLD_NOTE)
        self.editorial = self.fixture(self.NEW_CITATION, self.NEW_NOTE)

    def signature(self, source, page=None, reconcile=True):
        page = page or self.PAGE
        main = parse_main(source)
        if reconcile:
            reconcile_pr62_editorial(main, parse_main(self.approved), parse_main(self.editorial), page)
        return content(main, page, lambda _: b'')

    def assert_drift(self, source):
        self.assertNotEqual(self.signature(self.approved, reconcile=False), self.signature(source))

    def test_exact_aliases_pass(self):
        self.assertNotEqual(self.signature(self.approved, reconcile=False),
                            self.signature(self.editorial, reconcile=False))
        self.assertEqual(self.signature(self.approved, reconcile=False), self.signature(self.editorial))

    def test_original_rendering_still_passes(self):
        self.assertEqual(self.signature(self.approved, reconcile=False), self.signature(self.approved))

    def test_surrounding_layout_still_passes(self):
        self.assertEqual(self.signature(self.approved, reconcile=False), self.signature(
            self.editorial.replace('<h1>', '<h1 class="new-style">').replace('Finding: 46%.', 'Finding:   46%.')))

    def test_mutated_dates_title_author_and_link_rejected(self):
        for old, new in (
            ('October 21, 2026', 'October 22, 2026'),
            ('updated December 13, 2026', 'updated December 14, 2026'),
            ('Norman, D.', 'Different, A.'),
            ('Who Owns the Risk?', 'A Different Report'),
            ('https://nciresearch.org/' + self.PAGE, 'https://example.org/wrong.html'),
            ('Online edition', 'Corrected edition'),
        ):
            with self.subTest(old=old):
                self.assert_drift(self.editorial.replace(old, new, 1))

    def test_substantive_edits_rejected(self):
        for old, new in (('46%', '47%'), ('Not causal.', 'Causal.'),
                         ('Evidence is preliminary.', 'Evidence is conclusive.'),
                         ('https://example.org/record', 'https://example.org/other')):
            with self.subTest(old=old):
                self.assert_drift(self.editorial.replace(old, new))

    def test_version_note_mutations_rejected(self):
        for old, new in (('Earlier files', 'Current files'),
                         ('-2026-12-10.docx', '-2026-12-11.docx'),
                         ('December 10, 2026', 'December 11, 2026'),
                         ('Current PDF and Word files', 'Matching document editions (unreviewed)')):
            with self.subTest(old=old):
                self.assert_drift(self.editorial.replace(old, new, 1))

    def test_hidden_citation_rejected(self):
        with self.assertRaisesRegex(ValueError, 'hidden markup'):
            self.signature(self.editorial.replace('id="scholarly-citation"', 'id="scholarly-citation" hidden'))

    def test_duplicate_alias_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate PR #62'):
            self.signature(self.editorial.replace(self.NEW_NOTE, self.NEW_NOTE * 2))

    def test_unlisted_page_not_aliased(self):
        self.assertNotEqual(self.signature(self.approved, page='other.html', reconcile=False),
                            self.signature(self.editorial, page='other.html'))

    def test_later_edition_not_aliased(self):
        main = parse_main(self.editorial)
        # No repo access should be attempted for a different reviewed edition SHA.
        apply_pr62_editorial(Path('/nonexistent'), main, parse_main(self.approved), self.PAGE, 'f' * 40)
        self.assertEqual(content(main, self.PAGE, lambda _: b''), self.signature(self.editorial, reconcile=False))


if __name__ == '__main__':
    unittest.main(verbosity=2)
