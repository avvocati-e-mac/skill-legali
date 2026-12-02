"""Build tiny synthetic PDFs with pypdf only (no reportlab), for portable tests."""
from pypdf import PdfWriter
from pypdf.generic import (ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject,
                           DecodedStreamObject, RectangleObject, TextStringObject)


def _escape(text):
    return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def text_pdf(path, pages, *, rotate=None, mediabox=None, cropbox=None, password=None):
    """pages: list of pages; each page is a list of (x, y, text) in Helvetica 12."""
    writer = PdfWriter()
    font = writer._add_object(DictionaryObject({
        NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'),
        NameObject('/BaseFont'): NameObject('/Helvetica'),
        NameObject('/Encoding'): NameObject('/WinAnsiEncoding')}))
    for index, lines in enumerate(pages):
        page = writer.add_blank_page(width=595, height=842)
        ops = ['BT /F1 12 Tf'] + [f'1 0 0 1 {x} {y} Tm ({_escape(t)}) Tj' for x, y, t in lines] + ['ET']
        stream = DecodedStreamObject()
        stream.set_data('\n'.join(ops).encode('cp1252'))
        page[NameObject('/Contents')] = writer._add_object(stream)
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject(
            {NameObject('/F1'): font})})
        if mediabox and index in mediabox:
            page.mediabox = RectangleObject(mediabox[index])
        if cropbox and index in cropbox:
            page.cropbox = RectangleObject(cropbox[index])
        if rotate and index in rotate:
            page.rotate(rotate[index])
    if password:
        writer.encrypt(password, algorithm='RC4-128')  # No 'cryptography' needed.
    with open(path, 'wb') as stream:
        writer.write(stream)


def link_pdf(path, links, pages=1):
    """links: list of action dictionaries ({'S': '/GoToR', 'F': ..., 'D': ...} etc.)."""
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=595, height=842)
    for number, action in enumerate(links):
        entries = {NameObject('/S'): NameObject(action['S'])}
        if 'F' in action:
            entries[NameObject('/F')] = TextStringObject(action['F'])
        if 'URI' in action:
            entries[NameObject('/URI')] = TextStringObject(action['URI'])
        if 'D' in action:
            value = action['D']
            entries[NameObject('/D')] = (ArrayObject([NumberObject(value[0]), NameObject('/Fit')])
                                         if isinstance(value, list) else TextStringObject(value))
        annot = DictionaryObject({
            NameObject('/Type'): NameObject('/Annot'), NameObject('/Subtype'): NameObject('/Link'),
            NameObject('/Rect'): ArrayObject([FloatObject(v) for v in (50, 700 - 20*number, 200, 715 - 20*number)]),
            NameObject('/Border'): ArrayObject([NumberObject(0)] * 3),
            NameObject('/A'): DictionaryObject(entries)})
        writer.add_annotation(page_number=0, annotation=annot)
    with open(path, 'wb') as stream:
        writer.write(stream)
