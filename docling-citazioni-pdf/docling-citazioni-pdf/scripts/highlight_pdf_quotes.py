#!/usr/bin/env python3
"""Create a separately named copy of a PDF with verified quotations highlighted.

Requires pypdfium2 (locate characters) and pypdf (PDF objects).
The original is never modified: the copy is an incremental update, so the
original bytes remain an identical prefix of the new file, followed by a
cross-reference section of the same kind (table or stream) as the original. Only quotations with
exactly one valid text-layer match on the requested pages are highlighted;
ambiguous, missing or boundary-uncertain quotations are skipped and reported.
No OCR, no network, no visual verification.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import re
import sys

from check_pdf_quote import match_pages

MISSING_HELP = ('Manca il componente {name}, necessario per {why}. '
                'Non installarlo senza permesso: segui la sezione «Prima di installare» '
                'in references/evidenziazione-e-link.md.')
HIGHLIGHT_RGB = (1.0, 0.92, 0.23)


def require(module, name, why):
    try:
        return __import__(module)
    except ImportError as error:
        raise ImportError(MISSING_HELP.format(name=name, why=why)) from error


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def boxes_to_lines(boxes, tolerance=0.5):
    """Group (left, bottom, right, top) character boxes into line rectangles.

    A new line starts when a box's vertical centre leaves the current line band
    or the text moves back to the left. Zero-area boxes (spaces, generated line
    breaks) are skipped: they carry no visible geometry.
    """
    lines = []
    current = None
    for left, bottom, right, top in boxes:
        if right - left <= 0 or top - bottom <= 0:
            continue
        centre = (bottom + top) / 2
        if (current is not None and current[1] - tolerance <= centre <= current[3] + tolerance
                and left >= current[0] - tolerance):
            current = [current[0], min(current[1], bottom), max(current[2], right), max(current[3], top)]
            lines[-1] = current
        else:
            current = [left, bottom, right, top]
            lines.append(current)
    return [tuple(line) for line in lines]


def quad_points(lines):
    """QuadPoints in the order used by common readers: TL, TR, BL, BR."""
    points = []
    for left, bottom, right, top in lines:
        points += [left, top, right, top, left, bottom, right, bottom]
    return points


def load_quotes(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data, list) or not data:
        raise ValueError('quotes_file_must_be_nonempty_list')
    seen = set()
    for item in data:
        if not isinstance(item, dict) or set(item) - {'id', 'quote', 'pages'}:
            raise ValueError('quote_entry_must_have_only_id_quote_pages')
        if not isinstance(item.get('id'), str) or not item['id'].strip() or item['id'] in seen:
            raise ValueError('quote_id_must_be_unique_nonempty_string')
        if not isinstance(item.get('quote'), str) or not isinstance(item.get('pages'), list):
            raise ValueError('quote_and_pages_required')
        seen.add(item['id'])
    return data


def default_output(pdf):
    return pdf.with_name(pdf.stem + '.evidenziato.pdf')


def refuse_alias(output, source):
    # lexists also catches dangling symlinks, which Windows would follow on creation.
    if os.path.lexists(output):
        raise FileExistsError(f'output_exists_never_overwritten: {output.name}')
    if output.resolve() == source.resolve():
        raise ValueError('output_must_differ_from_original')


def signature_present(reader):
    root = reader.trailer['/Root']
    form = root.get('/AcroForm')
    if form is None:
        return False
    form = form.get_object()
    if int(form.get('/SigFlags', 0)) & 1:
        return True
    return any(field.get_object().get('/FT') == '/Sig' for field in form.get('/Fields', []))


def locate(pdf_path, quotes):
    """Return per-quote match reports and, for unique matches, line rectangles."""
    pdfium = require('pypdfium2', 'pypdfium2', 'trovare la posizione delle parole nel PDF')
    results = []
    document = pdfium.PdfDocument(str(pdf_path))
    try:
        count = len(document)
        for entry in quotes:
            report = {'id': entry['id'], 'quote_requested': entry['quote']}
            pages = entry['pages']
            try:
                match_pages(dict.fromkeys(pages, ''), entry['quote'])
                if any(page > count for page in pages):
                    raise ValueError('physical_page_out_of_range')
            except ValueError as error:
                results.append({**report, 'status': 'invalid_request', 'error': str(error), 'highlighted': False})
                continue
            texts, charboxes, aligned = {}, {}, True
            try:
                for number in pages:
                    page = document[number - 1]
                    textpage = page.get_textpage()
                    charboxes[number] = (page, textpage)
                    text = textpage.get_text_range()
                    if textpage.count_chars() != len(text):
                        aligned = False  # Character indices would not map to boxes.
                    texts[number] = text
                matched = match_pages(texts, entry['quote'])
                report.update({'status': matched['status'], 'pages_examined': matched['pages_examined'],
                               'occurrences': len(matched['matches'])})
                if not aligned:
                    report['status'] = 'unverified_text_boundaries'
                    report['error'] = 'pdfium_character_count_differs_from_extracted_text'
                if report['status'] != 'text_match_found':
                    results.append({**report, 'highlighted': False})
                    continue
                rectangles = {}
                for location in matched['matches'][0]['page_locations']:
                    number = location['physical_page']
                    _, textpage = charboxes[number]
                    start, end = location['page_text_interval']
                    boxes = [textpage.get_charbox(i, loose=True) for i in range(start, end)]
                    lines = boxes_to_lines(boxes)
                    if lines:
                        rectangles[number] = lines
                report.update({'physical_pages': sorted(rectangles), 'rectangles': {
                    str(k): [list(map(lambda v: round(v, 2), r)) for r in v] for k, v in rectangles.items()}})
                if not rectangles:
                    report.update({'status': 'no_visible_geometry'})
                results.append({**report, 'highlighted': bool(rectangles), '_rects': rectangles})
            finally:
                for page, textpage in charboxes.values():
                    textpage.close()
                    page.close()
    finally:
        document.close()
    return results, count


def appearance(lines, generic):
    """Yellow rectangles with Multiply blending, so text stays readable."""
    left = min(r[0] for r in lines)
    bottom = min(r[1] for r in lines)
    right = max(r[2] for r in lines)
    top = max(r[3] for r in lines)
    ops = ['/GS0 gs', '%.3f %.3f %.3f rg' % HIGHLIGHT_RGB]
    ops += ['%.2f %.2f %.2f %.2f re f' % (l - left, b - bottom, r - l, t - b) for l, b, r, t in lines]
    stream = generic.DecodedStreamObject()
    stream.set_data(' '.join(ops).encode('ascii'))
    gs = generic.DictionaryObject({generic.NameObject('/Type'): generic.NameObject('/ExtGState'),
                                   generic.NameObject('/BM'): generic.NameObject('/Multiply')})
    stream.update({
        generic.NameObject('/Type'): generic.NameObject('/XObject'),
        generic.NameObject('/Subtype'): generic.NameObject('/Form'),
        generic.NameObject('/BBox'): generic.ArrayObject([generic.FloatObject(0), generic.FloatObject(0),
                                                          generic.FloatObject(right - left),
                                                          generic.FloatObject(top - bottom)]),
        generic.NameObject('/Matrix'): generic.ArrayObject([generic.FloatObject(v) for v in (1, 0, 0, 1, 0, 0)]),
        generic.NameObject('/Resources'): generic.DictionaryObject({
            generic.NameObject('/ExtGState'): generic.DictionaryObject({generic.NameObject('/GS0'): gs})}),
    })
    return stream, (left, bottom, right, top)


def last_startxref(data):
    found = re.findall(rb'startxref\s+(\d+)', data[-4096:])
    if not found:
        raise ValueError('startxref_not_found_pdf_may_be_damaged')
    return int(found[-1])


def runs(numbers):
    """Contiguous runs of sorted object numbers, as (first, count)."""
    result = []
    for number in sorted(numbers):
        if result and result[-1][0] + result[-1][1] == number:
            result[-1][1] += 1
        else:
            result.append([number, 1])
    return result


def incremental_update(original, reader, additions, generic):
    """Append new objects plus a cross-reference section of the same kind as the original.

    additions: {page_index: [(annotation_dictionary, appearance_stream)]}.
    The original bytes are written unchanged; only objects are appended.
    """
    prev = last_startxref(original)
    if prev >= len(original):
        raise ValueError('startxref_out_of_range_pdf_may_be_damaged')
    uses_stream = original[prev:prev + 4] != b'xref'
    trailer = reader.trailer
    next_id = int(trailer['/Size'])
    out = io.BytesIO()
    out.write(original)
    if not original.endswith((b'\n', b'\r')):
        out.write(b'\n')
    offsets = {}

    def ref(number, generation=0):
        return generic.IndirectObject(number, generation, reader)

    def emit(number, generation, obj):
        offsets[number] = (out.tell(), generation)
        out.write(f'{number} {generation} obj\n'.encode('ascii'))
        obj.write_to_stream(out)
        out.write(b'\nendobj\n')

    for page_index in sorted(additions):
        page = reader.pages[page_index]
        page_ref = page.indirect_reference
        new_refs = []
        for annotation, stream in additions[page_index]:
            stream_id, annot_id = next_id, next_id + 1
            next_id += 2
            emit(stream_id, 0, stream)
            annotation[generic.NameObject('/AP')] = generic.DictionaryObject(
                {generic.NameObject('/N'): ref(stream_id)})
            annotation[generic.NameObject('/P')] = ref(page_ref.idnum, page_ref.generation)
            emit(annot_id, 0, annotation)
            new_refs.append(ref(annot_id))
        raw_annots = page.raw_get('/Annots') if '/Annots' in page else None
        if isinstance(raw_annots, generic.IndirectObject):
            # Replace only the shared annotation array, leaving the page object untouched.
            existing = list(raw_annots.get_object())
            emit(raw_annots.idnum, raw_annots.generation, generic.ArrayObject(existing + new_refs))
        else:
            existing = list(raw_annots) if raw_annots is not None else []
            copy = generic.DictionaryObject({key: page.raw_get(key) for key in page})
            copy[generic.NameObject('/Annots')] = generic.ArrayObject(existing + new_refs)
            emit(page_ref.idnum, page_ref.generation, copy)

    keys = {}
    for key in ('/Root', '/Info', '/ID'):
        if key in trailer:
            keys[generic.NameObject(key)] = trailer.raw_get(key)
    xref_position = out.tell()
    if uses_stream:
        xref_id = next_id
        next_id += 1
        offsets[xref_id] = (xref_position, 0)
        width = max(4, (xref_position.bit_length() + 7) // 8)
        data = b''.join(b'\x01' + offsets[n][0].to_bytes(width, 'big') + offsets[n][1].to_bytes(2, 'big')
                        for n in sorted(offsets))
        stream = generic.DecodedStreamObject()
        stream.set_data(data)
        stream.update(keys)
        stream.update({
            generic.NameObject('/Type'): generic.NameObject('/XRef'),
            generic.NameObject('/Size'): generic.NumberObject(next_id),
            generic.NameObject('/Prev'): generic.NumberObject(prev),
            generic.NameObject('/W'): generic.ArrayObject(
                [generic.NumberObject(1), generic.NumberObject(width), generic.NumberObject(2)]),
            generic.NameObject('/Index'): generic.ArrayObject(
                [generic.NumberObject(v) for run in runs(offsets) for v in run]),
        })
        out.write(f'{xref_id} 0 obj\n'.encode('ascii'))
        stream.write_to_stream(out)
        out.write(b'\nendobj\n')
    else:
        out.write(b'xref\n')
        for first, count in runs(offsets):
            out.write(f'{first} {count}\n'.encode('ascii'))
            for number in range(first, first + count):
                position, generation = offsets[number]
                out.write(f'{position:010d} {generation:05d} n\r\n'.encode('ascii'))
        trailer_dict = generic.DictionaryObject(keys)
        trailer_dict[generic.NameObject('/Size')] = generic.NumberObject(next_id)
        trailer_dict[generic.NameObject('/Prev')] = generic.NumberObject(prev)
        out.write(b'trailer\n')
        trailer_dict.write_to_stream(out)
        out.write(b'\n')
    out.write(f'startxref\n{xref_position}\n%%EOF\n'.encode('ascii'))
    return out.getvalue(), 'xref_stream' if uses_stream else 'xref_table'


def highlight(pdf, quotes_file, output=None, report_path=None):
    pdf = Path(pdf).resolve(strict=True)
    output = Path(output) if output else default_output(pdf)
    refuse_alias(output, pdf)
    if report_path:
        report_path = Path(report_path)
        refuse_alias(report_path, pdf)
    pypdf = require('pypdf', 'pypdf', 'aggiungere le evidenziazioni a una copia del PDF')
    from pypdf import generic
    from pypdf.annotations import Highlight

    quotes = load_quotes(quotes_file)
    before = sha256_file(pdf)
    reader = pypdf.PdfReader(str(pdf))
    if reader.is_encrypted:
        raise ValueError('encrypted_pdf_refused: chiedi all\'utente una copia non protetta')
    signed = signature_present(reader)
    results, page_count = locate(pdf, quotes)
    additions = {}
    annotations = 0
    for result in results:
        for number, lines in result.pop('_rects', {}).items():
            stream, rect = appearance(lines, generic)
            annot = Highlight(rect=rect, quad_points=generic.ArrayObject(
                generic.FloatObject(v) for v in quad_points(lines)), highlight_color='ffeb3b', printing=True)
            annot[generic.NameObject('/Contents')] = generic.TextStringObject(result['id'])
            additions.setdefault(number - 1, []).append((annot, stream))
            annotations += 1
    if annotations == 0:
        raise ValueError('nothing_highlighted: nessun passo ha un riscontro unico; copia non creata')
    original_bytes = pdf.read_bytes()
    if hashlib.sha256(original_bytes).hexdigest() != before:
        raise ValueError('source_changed_during_highlighting')
    updated, xref_kind = incremental_update(original_bytes, reader, additions, generic)
    check = pypdf.PdfReader(io.BytesIO(updated))
    found = sum(1 for page in check.pages for a in (page.get('/Annots') or [])
                if a.get_object().get('/Subtype') == '/Highlight')
    before_count = sum(1 for page in reader.pages for a in (page.get('/Annots') or [])
                       if a.get_object().get('/Subtype') == '/Highlight')
    if len(check.pages) != len(reader.pages) or found != before_count + annotations:
        raise ValueError('incremental_update_not_readable_back; copia non creata')
    with open(output, 'xb') as stream:
        stream.write(updated)
    after_original = sha256_file(pdf)
    if after_original != before:
        raise ValueError('source_changed_during_highlighting')
    copy = output.read_bytes()
    original = original_bytes
    highlighted = [r['id'] for r in results if r['highlighted']]
    report = {
        'format_version': 1, 'pdf_path': pdf.name, 'pdf_sha256': before,
        'output_path': output.name, 'output_sha256': hashlib.sha256(copy).hexdigest(),
        'original_bytes_preserved_as_prefix': copy.startswith(original),
        'cross_reference_kind': xref_kind,
        'physical_page_count': page_count, 'annotations_added': annotations,
        'highlighted_ids': highlighted,
        'skipped_ids': [r['id'] for r in results if not r['highlighted']],
        'highlight_covers_all_citations': len(highlighted) == len(results),
        'digital_signature_present': signed,
        'warnings': (['La copia evidenziata è una copia di lavoro: non presentarla come '
                      'originale firmato; verifica la firma solo sul file originale.'] if signed else []),
        'quotes': results,
        'method': 'pdf_text_layer_unique_match', 'visual_verification_performed': False,
        'semantic_support_checked': False,
        'readers': {'pypdfium2': importlib.metadata.version('pypdfium2'),
                    'pypdf': importlib.metadata.version('pypdf')},
    }
    if not report['original_bytes_preserved_as_prefix']:
        raise ValueError('incremental_update_failed_original_not_prefix')
    payload = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if report_path:
        with open(report_path, 'x', encoding='utf-8') as stream:
            stream.write(payload)
    return report, payload


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', required=True, type=Path)
    parser.add_argument('--quotes', required=True, type=Path,
                        help='JSON list of {"id", "quote", "pages"} taken from the claim register.')
    parser.add_argument('--output', type=Path, help='New PDF; default <name>.evidenziato.pdf; never overwritten.')
    parser.add_argument('--report', type=Path, help='New JSON report; never overwritten.')
    args = parser.parse_args()
    try:
        _, payload = highlight(args.pdf, args.quotes, args.output, args.report)
        if not args.report:
            sys.stdout.write(payload)
    except (OSError, ValueError, TypeError, ImportError, RuntimeError) as error:
        parser.exit(2, json.dumps({'status': 'highlight_unavailable', 'error': str(error)},
                                  ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
