"""Costruisce un .docx valido (solo libreria standard) da un modello di documento."""
import io
import zipfile
from xml.sax.saxutils import escape, quoteattr

from modello_doc import seg

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = 'xmlns:w="%s" xmlns:r="%s"' % (W, R)
DATA = "2025-01-15T10:00:00Z"
HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def _rpr(f):
    return {"b": "<w:rPr><w:b/></w:rPr>", "i": "<w:rPr><w:i/></w:rPr>",
            "c": '<w:rPr><w:color w:val="1F3864"/></w:rPr>',
            "link": '<w:rPr><w:rStyle w:val="Hyperlink"/></w:rPr>'}.get(f, "")


def _t(t, tag="w:t"):
    return '<%s xml:space="preserve">%s</%s>' % (tag, escape(t), tag)


def _run(t, f=""):
    return "<w:r>%s%s</w:r>" % (_rpr(f), _t(t))


class _Ctx:
    def __init__(self, doc):
        self.doc = doc
        self.rev_id = 100
        self.rid = {}
        self.autore_rev = doc.extras.get("autore_revisione", "Autore")

    def rel_link(self, target):
        if target not in self.rid:
            self.rid[target] = "rId%d" % (10 + len(self.rid))
        return self.rid[target]


def _pezzi(parti, ctx):
    out = []
    for t, f, _md, ex in parti:
        if f == "del":
            ctx.rev_id += 1
            out.append('<w:del w:id="%d" w:author=%s w:date="%s"><w:r>%s</w:r></w:del>'
                       % (ctx.rev_id, quoteattr(ctx.autore_rev), DATA, _t(t, "w:delText")))
        elif f == "ins":
            ctx.rev_id += 1
            out.append('<w:ins w:id="%d" w:author=%s w:date="%s">%s</w:ins>'
                       % (ctx.rev_id, quoteattr(ctx.autore_rev), DATA, _run(t)))
        elif f == "cmt":
            out.append('<w:commentRangeStart w:id="%d"/>%s<w:commentRangeEnd w:id="%d"/>'
                       '<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr>'
                       '<w:commentReference w:id="%d"/></w:r>' % (ex, _run(t), ex, ex))
        elif f == "fn":
            out.append('<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr>'
                       '<w:footnoteReference w:id="%d"/></w:r>' % ex)
        elif f == "link":
            out.append('<w:hyperlink r:id="%s">%s</w:hyperlink>' % (ctx.rel_link(ex), _run(t, "link")))
        else:
            out.append(_run(t, f))
    return "".join(out)


def _par(parti, ctx, stile=None):
    ppr = '<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % stile if stile else ""
    return "<w:p>%s%s</w:p>" % (ppr, _pezzi(parti, ctx))


def _corpo(doc, ctx):
    out = []
    for kind, liv, dati in doc.blocchi:
        if kind == "h":
            out.append(_par(dati, ctx, "Heading%d" % liv))
        elif kind == "p":
            out.append(_par(dati, ctx))
        elif kind == "li":
            out.append(_par(dati, ctx, "ListParagraph"))
        elif kind == "img":
            out.append("<w:p/>")
        elif kind == "salto":
            out.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        elif kind == "t":
            ncol = max(len(r) for r in dati)
            tbl = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>'
                   + "".join('<w:%s w:val="single" w:sz="4" w:space="0" w:color="808080"/>' % s
                             for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
                   + "</w:tblBorders></w:tblPr><w:tblGrid>"
                   + '<w:gridCol w:w="2400"/>' * ncol + "</w:tblGrid>"]
            for riga in dati:
                tbl.append("<w:tr>")
                for cella in riga:
                    tbl.append('<w:tc><w:tcPr><w:tcW w:w="2400" w:type="dxa"/></w:tcPr>%s</w:tc>'
                               % _par(cella, ctx))
                tbl.append("</w:tr>")
            tbl.append("</w:tbl>")
            out.append("".join(tbl))
    return "".join(out)


def _stili():
    def st(i, nome, extra="", base="Normal"):
        return ('<w:style w:type="paragraph" w:styleId="%s"><w:name w:val="%s"/>'
                '<w:basedOn w:val="%s"/>%s</w:style>' % (i, nome, base, extra))
    return (HDR + '<w:styles xmlns:w="%s"><w:docDefaults><w:rPrDefault><w:rPr>'
            '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault>'
            '</w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
            '<w:name w:val="Normal"/></w:style>' % W
            + st("Heading1", "heading 1", "<w:rPr><w:b/><w:sz w:val=\"32\"/></w:rPr>")
            + st("Heading2", "heading 2", "<w:rPr><w:b/><w:sz w:val=\"26\"/></w:rPr>")
            + st("Heading3", "heading 3", "<w:rPr><w:b/></w:rPr>")
            + st("ListParagraph", "List Paragraph", '<w:pPr><w:ind w:left="720"/></w:pPr>')
            + '<w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/>'
              '<w:rPr><w:vertAlign w:val="superscript"/></w:rPr></w:style>'
            + '<w:style w:type="character" w:styleId="CommentReference"><w:name w:val="annotation reference"/>'
              '</w:style>'
            + '<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/>'
              '<w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/></w:rPr></w:style></w:styles>')


def costruisci_docx(doc):
    """Restituisce i byte del .docx (deterministico)."""
    ctx = _Ctx(doc)
    ex = doc.extras
    corpo = _corpo(doc, ctx)
    sect = ('<w:sectPr><w:headerReference w:type="default" r:id="rId4"/>'
            '<w:footerReference w:type="default" r:id="rId5"/>'
            '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1134" '
            'w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
    documento = HDR + "<w:document %s><w:body>%s%s</w:body></w:document>" % (NS, corpo, sect)

    rels = [("rId1", "styles", "styles.xml"), ("rId2", "footnotes", "footnotes.xml"),
            ("rId3", "comments", "comments.xml"), ("rId4", "header", "header1.xml"),
            ("rId5", "footer", "footer1.xml")]
    rx = ['<Relationship Id="%s" Type="%s/%s" Target="%s"/>' % (i, R, t, f) for i, t, f in rels]
    for target, rid in sorted(ctx.rid.items(), key=lambda kv: kv[1]):
        rx.append('<Relationship Id="%s" Type="%s/hyperlink" Target=%s TargetMode="External"/>'
                  % (rid, R, quoteattr(target)))
    doc_rels = HDR + ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                      + "".join(rx) + "</Relationships>")

    header = HDR + "<w:hdr %s>%s</w:hdr>" % (NS, _par([seg(ex.get("header", ""))], ctx))
    footer = HDR + "<w:ftr %s>%s</w:ftr>" % (NS, _par([seg(ex.get("footer", ""))], ctx))

    fn = ['<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>',
          '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>']
    for i, t in enumerate(doc.note, 1):
        fn.append('<w:footnote w:id="%d"><w:p><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr>'
                  '<w:footnoteRef/></w:r>%s</w:p></w:footnote>' % (i, _run(" " + t)))
    footnotes = HDR + "<w:footnotes %s>%s</w:footnotes>" % (NS, "".join(fn))

    cm = []
    for i, c in enumerate(doc.commenti):
        ini = "".join(w[0] for w in c["autore"].split()[:2])
        cm.append('<w:comment w:id="%d" w:author=%s w:date="%s" w:initials=%s><w:p>%s</w:p></w:comment>'
                  % (i, quoteattr(c["autore"]), DATA, quoteattr(ini), _run(c["testo"])))
    comments = HDR + "<w:comments %s>%s</w:comments>" % (NS, "".join(cm))

    core = HDR + (
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        "<dc:title>%s</dc:title><dc:creator>%s</dc:creator><cp:lastModifiedBy>%s</cp:lastModifiedBy>"
        '<dcterms:created xsi:type="dcterms:W3CDTF">2025-01-10T09:00:00Z</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">2025-01-15T10:00:00Z</dcterms:modified>'
        "</cp:coreProperties>" % (escape(doc.tipo_atto), escape(ex.get("meta_autore", "")),
                                  escape(ex.get("meta_autore", ""))))
    app = HDR + ('<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
                 "<Application>Microsoft Office Word</Application><Company>%s</Company></Properties>"
                 % escape(ex.get("meta_studio", "")))

    CT = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    ctypes = HDR + (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="%sdocument.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="%sstyles+xml"/>'
        '<Override PartName="/word/header1.xml" ContentType="%sheader+xml"/>'
        '<Override PartName="/word/footer1.xml" ContentType="%sfooter+xml"/>'
        '<Override PartName="/word/footnotes.xml" ContentType="%sfootnotes+xml"/>'
        '<Override PartName="/word/comments.xml" ContentType="%scomments+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        "</Types>" % ((CT,) * 6))
    rels_root = HDR + (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="%s/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="%s/extended-properties" Target="docProps/app.xml"/>'
        "</Relationships>" % (R, R))

    parti = {"_rels/.rels": rels_root, "word/document.xml": documento,
             "word/_rels/document.xml.rels": doc_rels, "word/styles.xml": _stili(),
             "word/header1.xml": header, "word/footer1.xml": footer,
             "word/footnotes.xml": footnotes, "word/comments.xml": comments,
             "docProps/core.xml": core, "docProps/app.xml": app}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in ["[Content_Types].xml"] + sorted(parti):
            zi = zipfile.ZipInfo(nome, date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o600 << 16
            z.writestr(zi, (ctypes if nome == "[Content_Types].xml" else parti[nome]).encode("utf-8"))
    return buf.getvalue()
