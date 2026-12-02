"""Link checker: Markdown and DOCX with the standard library, PDF links with pypdf."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT.parent/'docling-citazioni-pdf/scripts/check_links.py'
sys.path.insert(0, str(SCRIPT.parent))
sys.path.insert(0, str(ROOT))
import check_links as cl

PYPDF = bool(importlib.util.find_spec('pypdf'))
DOCX_RELS = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="'
             'http://schemas.openxmlformats.org/package/2006/relationships">{}</Relationships>')
DOCX_BODY = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="'
             'http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="'
             'http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body><w:p>{}'
             '</w:p></w:body></w:document>')
HYPERLINK = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink'


def problems(report):
    return [tuple(link['problems']) for link in report['links']]


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir/'Contratto firmato.pdf').write_bytes(b'%PDF-1.4 placeholder')

    def tearDown(self):
        self.tmp.cleanup()

    def test_uri_split_decodes_hrefs_and_reads_page_fragment(self):
        self.assertEqual(cl.split_uri('Contratto%20firmato.pdf#page=4'), ('local', 'Contratto firmato.pdf', 4))
        self.assertEqual(cl.split_uri('doc.pdf#zoom=50&page=2'), ('local', 'doc.pdf', 2))
        self.assertEqual(cl.split_uri('https://www.normattiva.it/x#page=1')[0], 'external')

    def test_markdown_flags_case_absolute_backslash_and_missing(self):
        memo = self.dir/'memo.md'
        memo.write_text('\n'.join([
            'Consegna (p. 4)[^1]: [p. 4](<Contratto firmato.pdf#page=4>)',
            '[p. 2](Contratto%20firmato.pdf#page=2)',
            '[p. 1](<contratto FIRMATO.pdf#page=1>)',
            '[p. 1](</percorso/assoluto/Contratto firmato.pdf#page=1>)',
            r'[p. 3](<sub\Contratto firmato.pdf#page=3>)',
            '[p. 5](assente.pdf#page=5)',
            '[web](https://www.example.org/a.pdf#page=3)',
            '![immagine](figura.png)']), encoding='utf-8')
        report = cl.check(memo)
        self.assertEqual(report['local_links'], 6)
        found = problems(report)
        self.assertEqual(found[0], ())
        self.assertEqual(found[1], ())
        self.assertIn('case_or_unicode_mismatch', found[2])
        self.assertIn('absolute_path_breaks_when_folder_moves', found[3])
        self.assertIn('backslash_in_path_not_portable', found[4])
        self.assertIn('target_file_missing', found[5])
        self.assertEqual(len(report['external_links_not_checked']), 1)
        self.assertEqual(report['status'], 'problems_found')
        self.assertFalse(report['reader_behaviour_checked'])

    def test_unicode_form_difference_is_reported(self):
        stored = 'Caffe\u0300.pdf'  # Decomposed accent (NFD), as some Mac tools write it.
        (self.dir/stored).write_bytes(b'%PDF-1.4')
        memo = self.dir/'memo.md'
        memo.write_text('[p. 1](Caff\u00e8.pdf#page=1)', encoding='utf-8')
        found = problems(cl.check(memo))[0]
        if stored in __import__('os').listdir(self.dir):  # File system kept the NFD form.
            self.assertIn('case_or_unicode_mismatch', found)
        else:
            self.assertEqual(found, ())

    def test_docx_relationship_targets_and_anchor(self):
        docx = self.dir/'memo.docx'
        rels = ''.join(f'<Relationship Id="rId{i}" Type="{HYPERLINK}" Target="{t}" TargetMode="External"/>'
                       for i, t in enumerate(['Contratto%20firmato.pdf#page=3', 'manca.pdf',
                                              'https://www.example.org'], 1))
        links = ('<w:hyperlink r:id="rId1"><w:r><w:t>p. 3</w:t></w:r></w:hyperlink>'
                 '<w:hyperlink r:id="rId2" w:anchor="page=2"><w:r><w:t>p. 2</w:t></w:r></w:hyperlink>'
                 '<w:hyperlink r:id="rId3"><w:r><w:t>web</w:t></w:r></w:hyperlink>'
                 '<w:hyperlink w:anchor="_Toc1"><w:r><w:t>indice</w:t></w:r></w:hyperlink>')
        with zipfile.ZipFile(docx, 'w') as archive:
            archive.writestr('word/_rels/document.xml.rels', DOCX_RELS.format(rels))
            archive.writestr('word/document.xml', DOCX_BODY.format(links))
        report = cl.check(docx)
        self.assertEqual([link['label'] for link in report['links']], ['p. 3', 'p. 2'])
        self.assertEqual(report['links'][0]['page'], 3)
        self.assertEqual(report['links'][1]['page'], 2)
        self.assertIn('target_file_missing', report['links'][1]['problems'])
        self.assertEqual(len(report['external_links_not_checked']), 1)

    def test_unsupported_type_and_cli_never_overwrites(self):
        other = self.dir/'nota.txt'
        other.write_text('testo', encoding='utf-8')
        with self.assertRaises(ValueError):
            cl.check(other)
        memo = self.dir/'memo.md'
        memo.write_text('[p. 1](<Contratto firmato.pdf>)', encoding='utf-8')
        out = self.dir/'esito.json'
        out.write_text('keep', encoding='utf-8')
        run = subprocess.run([sys.executable, '-B', str(SCRIPT), str(memo), '--output', str(out)],
                             capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(out.read_text(encoding='utf-8'), 'keep')
        run = subprocess.run([sys.executable, '-B', str(SCRIPT), str(memo)], capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout.decode('utf-8'))
        self.assertIn('no_page_in_link', report['links'][0]['warnings'])


@unittest.skipUnless(PYPDF, 'requires optional pypdf')
class PdfLinkTests(unittest.TestCase):
    def test_raw_pdf_actions_pages_named_destinations_and_literal_names(self):
        from pdf_builder import link_pdf, text_pdf
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            text_pdf(folder/'Contratto firmato.pdf', [[(72, 700, 'uno')], [(72, 700, 'due')], [(72, 700, 'tre')]])
            report_pdf = folder/'memo.pdf'
            link_pdf(report_pdf, [
                {'S': '/GoToR', 'F': 'Contratto firmato.pdf', 'D': [2]},
                {'S': '/GoToR', 'F': 'Contratto firmato.pdf', 'D': 'page=3'},
                {'S': '/GoToR', 'F': 'Contratto%20firmato.pdf', 'D': [0]},
                {'S': '/GoToR', 'F': 'Contratto firmato.pdf', 'D': [9]},
                {'S': '/URI', 'URI': 'Contratto%20firmato.pdf#page=2'},
                {'S': '/URI', 'URI': 'https://www.example.org'}])
            report = cl.check(report_pdf)
            links = report['links']
            self.assertEqual(links[0]['page'], 3)
            self.assertEqual(links[0]['problems'], [])
            self.assertIn('named_destination_not_physical_page', links[1]['problems'])
            self.assertIn('target_file_missing', links[2]['problems'])  # %20 is literal in /F.
            self.assertIn('page_out_of_range_1_to_3', links[3]['problems'])
            self.assertEqual(links[4]['problems'], [])
            self.assertEqual(len(report['external_links_not_checked']), 1)


if __name__ == '__main__':
    unittest.main()
