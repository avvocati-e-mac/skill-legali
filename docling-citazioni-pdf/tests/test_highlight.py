"""Highlighted copy: pure geometry checks plus real PDFs when pypdfium2 and pypdf exist."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT.parent/'docling-citazioni-pdf/scripts/highlight_pdf_quotes.py'
FIXTURE = ROOT/'fixtures/fascicolo-sintetico.pdf'
sys.path.insert(0, str(SCRIPT.parent))
sys.path.insert(0, str(ROOT))
import highlight_pdf_quotes as hl

LIBS = bool(importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('pypdf'))


class GeometryTests(unittest.TestCase):
    def test_boxes_on_one_baseline_become_one_line(self):
        boxes = [(10, 100, 15, 110), (15, 100, 20, 110), (0, 0, 0, 0), (21, 99, 30, 111)]
        self.assertEqual(hl.boxes_to_lines(boxes), [(10, 99, 30, 111)])

    def test_wrapped_text_becomes_two_lines(self):
        boxes = [(300, 100, 310, 110), (310, 100, 320, 110), (50, 80, 60, 90), (60, 80, 70, 90)]
        self.assertEqual(hl.boxes_to_lines(boxes), [(300, 100, 320, 110), (50, 80, 70, 90)])

    def test_zero_area_boxes_produce_nothing(self):
        self.assertEqual(hl.boxes_to_lines([(5, 5, 5, 9), (1, 1, 2, 1)]), [])

    def test_quad_points_order_top_left_top_right_bottom_left_bottom_right(self):
        self.assertEqual(hl.quad_points([(1, 2, 3, 4)]), [1, 4, 3, 4, 1, 2, 3, 2])

    def test_quotes_file_rejects_duplicates_and_unknown_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'q.json'
            for bad in ([], [{'id': 'A', 'quote': 'x', 'pages': [1]}, {'id': 'A', 'quote': 'y', 'pages': [1]}],
                        [{'id': 'A', 'quote': 'x', 'pages': [1], 'note': 'n'}]):
                path.write_text(json.dumps(bad), encoding='utf-8')
                with self.assertRaises(ValueError):
                    hl.load_quotes(path)

    def test_default_output_name_keeps_original_stem(self):
        self.assertEqual(hl.default_output(Path('Contratto firmato.pdf')).name,
                         'Contratto firmato.evidenziato.pdf')


class ConsentGuideTests(unittest.TestCase):
    """The install-consent protocol must survive future edits of the guides."""
    GUIDE = ROOT.parent/'docling-citazioni-pdf/references/evidenziazione-e-link.md'

    def test_six_points_wait_for_yes_and_no_system_wide_install(self):
        text = self.GUIDE.read_text(encoding='utf-8')
        for point in ('**Cosa manca**', '**Perché serve**', '**Dove lo installerai e con quale comando**',
                      '**Cosa non farai**', '**Come annullare**', "**L'alternativa senza installazione**",
                      'attendi un sì esplicito', '--break-system-packages', 'PowerShell'):
            self.assertIn(point, text)

    def test_skill_and_install_guide_point_to_the_protocol(self):
        skill = (ROOT.parent/'docling-citazioni-pdf/SKILL.md').read_text(encoding='utf-8')
        install = (ROOT.parent/'docling-citazioni-pdf/references/installazione.md').read_text(encoding='utf-8')
        self.assertIn('attendi il suo sì', skill)
        self.assertIn('permesso esplicito', install)
        self.assertIn('evidenziazione-e-link.md', install)


@unittest.skipUnless(LIBS, 'requires optional pypdfium2 and pypdf')
class HighlightLiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def quotes(self, entries):
        path = self.dir/f'q{len(list(self.dir.iterdir()))}.json'
        path.write_text(json.dumps(entries), encoding='utf-8')
        return path

    def annotations(self, path):
        import pypdf
        reader = pypdf.PdfReader(str(path))
        return {i + 1: [a.get_object() for a in page.get('/Annots', [])] for i, page in enumerate(reader.pages)}

    def text_under(self, path, page, annot):
        import pypdfium2 as pdfium
        points = [float(v) for v in annot['/QuadPoints']]
        document = pdfium.PdfDocument(str(path))
        try:
            textpage = document[page - 1].get_textpage()
            parts = [textpage.get_text_bounded(points[i], points[i + 5], points[i + 2], points[i + 1])
                     for i in range(0, len(points), 8)]
            textpage.close()
        finally:
            document.close()
        return ' '.join(p.strip() for p in parts)

    def test_fixture_unique_quote_highlighted_and_original_untouched(self):
        original = FIXTURE.read_bytes()
        output = self.dir/'out.pdf'
        report, _ = hl.highlight(FIXTURE, self.quotes([
            {'id': 'C01', 'quote': 'consegna avvenuta il 12 marzo 2026', 'pages': [2]},
            {'id': 'C02', 'quote': 'Documento dimostrativo', 'pages': [2, 3]},
            {'id': 'C03', 'quote': 'frase assente', 'pages': [1]}]), output)
        self.assertEqual(FIXTURE.read_bytes(), original)
        self.assertTrue(output.read_bytes().startswith(original))
        self.assertTrue(report['original_bytes_preserved_as_prefix'])
        self.assertEqual(report['highlighted_ids'], ['C01'])
        self.assertEqual(report['skipped_ids'], ['C02', 'C03'])
        self.assertFalse(report['highlight_covers_all_citations'])
        self.assertFalse(report['visual_verification_performed'])
        statuses = {q['id']: q['status'] for q in report['quotes']}
        self.assertEqual(statuses, {'C01': 'text_match_found', 'C02': 'ambiguous_text_match',
                                    'C03': 'text_not_found'})
        annots = self.annotations(output)
        self.assertEqual([len(annots[p]) for p in (1, 2, 3)], [0, 1, 0])
        self.assertEqual(annots[2][0]['/Subtype'], '/Highlight')
        self.assertEqual(annots[2][0]['/Contents'], 'C01')
        self.assertNotIn('/T', annots[2][0])  # No author name leaks into the copy.
        self.assertEqual(self.text_under(output, 2, annots[2][0]), 'consegna avvenuta il 12 marzo 2026')
        self.qpdf_check(output)

    def test_wrapped_and_cross_page_quote_get_one_annotation_per_page(self):
        source = self.dir/'a capo.pdf'
        from pdf_builder import text_pdf
        text_pdf(source, [[(72, 700, 'Il conduttore si obbliga a restituire'), (72, 680, "l'immobile entro il")],
                          [(72, 760, '30 giugno senza ulteriore avviso.')]])
        report, _ = hl.highlight(source, self.quotes([{
            'id': 'C10', 'quote': "restituire l'immobile entro il 30 giugno", 'pages': [1, 2]}]))
        self.assertEqual(report['output_path'], 'a capo.evidenziato.pdf')
        self.assertEqual(report['quotes'][0]['physical_pages'], [1, 2])
        annots = self.annotations(self.dir/'a capo.evidenziato.pdf')
        self.assertEqual(len(annots[1][0]['/QuadPoints']), 16)  # Two lines on page 1.
        self.assertEqual(self.text_under(self.dir/'a capo.evidenziato.pdf', 1, annots[1][0]),
                         "restituire l'immobile entro il")
        self.assertEqual(self.text_under(self.dir/'a capo.evidenziato.pdf', 2, annots[2][0]), '30 giugno')

    def test_rotated_page_and_shifted_boxes_keep_alignment(self):
        source = self.dir/'ruotato.pdf'
        from pdf_builder import text_pdf
        text_pdf(source, [[(150, 500, 'Clausola penale di euro 5.000')]] * 2,
                 rotate={0: 90}, mediabox={1: [100, 100, 595, 842]}, cropbox={1: [120, 150, 580, 800]})
        for page in (1, 2):
            output = self.dir/f'r{page}.pdf'
            hl.highlight(source, self.quotes([{'id': 'R', 'quote': 'euro 5.000', 'pages': [page]}]), output)
            annot = self.annotations(output)[page][0]
            self.assertEqual(self.text_under(output, page, annot), 'euro 5.000')

    def test_cross_reference_stream_original_gets_stream_update(self):
        source = ROOT/'fixtures/fascicolo-sintetico-xrefstream.pdf'
        original = source.read_bytes()
        output = self.dir/'xs.pdf'
        report, _ = hl.highlight(source, self.quotes([
            {'id': 'C01', 'quote': 'consegna avvenuta il 12 marzo 2026', 'pages': [2]}]), output)
        self.assertEqual(report['cross_reference_kind'], 'xref_stream')
        self.assertTrue(output.read_bytes().startswith(original))
        annot = self.annotations(output)[2][0]
        self.assertEqual(self.text_under(output, 2, annot), 'consegna avvenuta il 12 marzo 2026')
        self.qpdf_check(output)

    def test_existing_annotations_and_document_info_are_kept(self):
        from pdf_builder import text_pdf
        import pypdf
        from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, TextStringObject
        plain = self.dir/'base.pdf'
        text_pdf(plain, [[(72, 700, 'Prima nota esistente e testo da evidenziare')]])
        writer = pypdf.PdfWriter(clone_from=str(plain))
        writer.add_metadata({'/Title': 'Fascicolo di prova'})
        writer.add_annotation(0, DictionaryObject({
            NameObject('/Type'): NameObject('/Annot'), NameObject('/Subtype'): NameObject('/Text'),
            NameObject('/Rect'): ArrayObject([FloatObject(v) for v in (10, 10, 30, 30)]),
            NameObject('/Contents'): TextStringObject('nota')}))
        source = self.dir/'con nota.pdf'
        with open(source, 'wb') as stream:
            writer.write(stream)
        report, _ = hl.highlight(source, self.quotes([{'id': 'N1', 'quote': 'testo da evidenziare', 'pages': [1]}]))
        output = self.dir/report['output_path']
        self.assertEqual(report['cross_reference_kind'], 'xref_table')
        reader = pypdf.PdfReader(str(output))
        self.assertEqual(reader.metadata.title, 'Fascicolo di prova')
        self.assertEqual(sorted(str(a.get_object()['/Subtype']) for a in reader.pages[0]['/Annots']),
                         ['/Highlight', '/Text'])
        self.qpdf_check(output)

    def test_signed_form_is_reported_as_working_copy(self):
        from pdf_builder import text_pdf
        import pypdf
        from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject
        plain = self.dir/'base.pdf'
        text_pdf(plain, [[(72, 700, 'Atto sottoscritto digitalmente')]])
        writer = pypdf.PdfWriter(clone_from=str(plain))
        writer._root_object[NameObject('/AcroForm')] = DictionaryObject({
            NameObject('/Fields'): ArrayObject(), NameObject('/SigFlags'): NumberObject(3)})
        source = self.dir/'firmato.pdf'
        with open(source, 'wb') as stream:
            writer.write(stream)
        report, _ = hl.highlight(source, self.quotes([{'id': 'S', 'quote': 'sottoscritto', 'pages': [1]}]))
        self.assertTrue(report['digital_signature_present'])
        self.assertIn('copia di lavoro', report['warnings'][0])

    def qpdf_check(self, path):
        import shutil
        if not shutil.which('qpdf'):
            return  # Independent validator optional; installed in CI.
        run = subprocess.run(['qpdf', '--check', str(path)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_encrypted_pdf_refused_without_output(self):
        source = self.dir/'protetto.pdf'
        from pdf_builder import text_pdf
        text_pdf(source, [[(72, 700, 'Testo riservato')]], password='prova')
        with self.assertRaisesRegex(ValueError, 'encrypted_pdf_refused'):
            hl.highlight(source, self.quotes([{'id': 'X', 'quote': 'Testo', 'pages': [1]}]))
        self.assertFalse((self.dir/'protetto.evidenziato.pdf').exists())

    def test_nothing_unique_means_no_copy(self):
        with self.assertRaisesRegex(ValueError, 'nothing_highlighted'):
            hl.highlight(FIXTURE, self.quotes([{'id': 'C', 'quote': 'Documento dimostrativo', 'pages': [2, 3]}]),
                         self.dir/'none.pdf')
        self.assertFalse((self.dir/'none.pdf').exists())

    def test_cli_never_overwrites_and_writes_utf8_report(self):
        quotes = self.quotes([{'id': 'C01', 'quote': 'Il pagamento è subordinato', 'pages': [2]}])
        output, report = self.dir/'out.pdf', self.dir/'rapporto.json'
        output.write_bytes(b'existing')
        command = [sys.executable, '-B', str(SCRIPT), '--pdf', str(FIXTURE), '--quotes', str(quotes)]
        refused = subprocess.run(command + ['--output', str(output)], capture_output=True)
        self.assertEqual(refused.returncode, 2)
        self.assertEqual(output.read_bytes(), b'existing')
        self.assertEqual(subprocess.run(command + ['--output', str(self.dir/'alias.pdf'), '--report', str(FIXTURE)],
                                        capture_output=True).returncode, 2)
        dangling, absent = self.dir/'orfano.pdf', self.dir/'non-deve-esistere.pdf'
        try:
            dangling.symlink_to(absent)
        except OSError:
            pass  # Symlinks not permitted on this machine.
        else:
            alt0 = self.quotes([{'id': 'C01', 'quote': 'consegna avvenuta', 'pages': [2]}])
            refused = subprocess.run([sys.executable, '-B', str(SCRIPT), '--pdf', str(FIXTURE), '--quotes',
                                      str(alt0), '--output', str(dangling)], capture_output=True)
            self.assertEqual(refused.returncode, 2)
            self.assertFalse(absent.exists())
        alt = self.quotes([{'id': 'C01', 'quote': 'consegna avvenuta', 'pages': [2]}])
        done = subprocess.run([sys.executable, '-B', str(SCRIPT), '--pdf', str(FIXTURE), '--quotes', str(alt),
                               '--output', str(self.dir/'nuovo.pdf'), '--report', str(report)], capture_output=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(report.read_text(encoding='utf-8'))['annotations_added'], 1)


if __name__ == '__main__':
    unittest.main()
