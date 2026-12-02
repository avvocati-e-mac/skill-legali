#!/usr/bin/env python3
"""Check local page links in a delivered memo (.md, .docx or .pdf). Read-only.

For every link to a local file it reports whether the target exists next to the
document with exactly the same name (case and Unicode form included, so the
folder still works on Linux or after being moved), whether the link is relative
and portable, and whether the requested physical page exists. Raw PDF actions
are read literally: /GoToR file names are not URL-decoded, and a named
destination such as (page=30) is reported as a name, not as page 30.

Standard library for .md/.docx; pypdf is needed to read .pdf documents and to
count the pages of target PDFs (otherwise pages are reported as unchecked).
Nothing is modified; no network access; external web links are listed only.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
import zipfile

MD_LINK = re.compile(r'(?<!!)\[([^\]]*)\]\(\s*(?:<([^>]+)>|([^)\s]+))(?:\s+"[^"]*")?\s*\)')
PAGE_FRAGMENT = re.compile(r'(?:^|&)page=(\d+)(?:&|$)', re.I)
WORD_NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
           'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
           'rel': 'http://schemas.openxmlformats.org/package/2006/relationships'}


def nfc(value):
    return unicodedata.normalize('NFC', value)


def resolve_exact(base, relative):
    """Walk path components comparing directory entries literally.

    Returns (path, issue): issue is None for an exact match,
    'case_or_unicode_mismatch' when only a case-insensitive/NFC match exists
    (works on default macOS/Windows file systems, breaks on Linux) or 'missing'.
    """
    current = base
    issue = None
    for part in [p for p in relative.split('/') if p not in ('', '.')]:
        if part == '..':
            current = current.parent
            continue
        try:
            entries = os.listdir(current)
        except OSError:
            return current/part, 'missing'
        if part in entries:
            current = current/part
            continue
        loose = [e for e in entries if nfc(e).casefold() == nfc(part).casefold()]
        if not loose:
            return current/part, 'missing'
        current, issue = current/loose[0], 'case_or_unicode_mismatch'
    return current, issue


def page_count(path, cache):
    if path not in cache:
        try:
            import logging
            import pypdf
            logging.getLogger('pypdf').setLevel(logging.ERROR)  # Keep the JSON output clean.
            cache[path] = len(pypdf.PdfReader(str(path)).pages)
        except ImportError:
            cache[path] = None
        except Exception:  # Unreadable or encrypted target: report, never guess.
            cache[path] = 'unreadable'
    return cache[path]


def check_target(document, raw, *, decoded_path, page, named_destination=None, cache):
    """Common checks once a link has been split into file path and page."""
    result = {'raw_target': raw, 'file': decoded_path, 'page': page, 'problems': [], 'warnings': []}
    if named_destination is not None:
        result['named_destination'] = named_destination
        result['problems'].append('named_destination_not_physical_page')
    if '\\' in decoded_path:
        result['problems'].append('backslash_in_path_not_portable')
    if decoded_path.startswith('/') or re.match(r'^[A-Za-z]:', decoded_path):
        result['problems'].append('absolute_path_breaks_when_folder_moves')
        return result
    target, issue = resolve_exact(document.parent, decoded_path.replace('\\', '/'))
    if issue == 'missing':
        result['problems'].append('target_file_missing')
        return result
    if issue:
        result['problems'].append(issue)
    if target.suffix.lower() == '.pdf' and page is not None:
        count = page_count(target, cache)
        if count is None:
            result['warnings'].append('page_not_checked_pypdf_missing')
        elif count == 'unreadable':
            result['warnings'].append('page_not_checked_target_unreadable')
        elif not 1 <= page <= count:
            result['problems'].append(f'page_out_of_range_1_to_{count}')
    elif target.suffix.lower() == '.pdf':
        result['warnings'].append('no_page_in_link')
    return result


def split_uri(raw):
    """Split an href/URI into (kind, decoded path, page)."""
    parts = urlsplit(raw)
    if parts.scheme.lower() in ('http', 'https', 'mailto'):
        return 'external', raw, None
    if parts.scheme.lower() == 'file':
        path = unquote(parts.path)
    elif parts.scheme and len(parts.scheme) > 1:
        return 'external', raw, None
    else:
        path = unquote(raw.split('#', 1)[0])
    fragment = parts.fragment if parts.scheme else (raw.split('#', 1)[1] if '#' in raw else '')
    match = PAGE_FRAGMENT.search(fragment)
    return 'local', path, int(match.group(1)) if match else None


def links_markdown(path):
    text = path.read_text(encoding='utf-8')
    for number, line in enumerate(text.splitlines(), 1):
        for match in MD_LINK.finditer(line):
            yield {'location': f'line {number}', 'label': match.group(1), 'kind': 'href',
                   'raw': match.group(2) or match.group(3)}


def links_docx(path):
    with zipfile.ZipFile(path) as archive:
        rels = ET.fromstring(archive.read('word/_rels/document.xml.rels'))
        targets = {r.get('Id'): r.get('Target') for r in rels.findall('rel:Relationship', WORD_NS)
                   if r.get('Type', '').endswith('/hyperlink')}
        body = ET.fromstring(archive.read('word/document.xml'))
    for index, link in enumerate(body.iter(f"{{{WORD_NS['w']}}}hyperlink"), 1):
        rid = link.get(f"{{{WORD_NS['r']}}}id")
        if rid not in targets:
            continue  # Internal bookmark only.
        raw = targets[rid]
        anchor = link.get(f"{{{WORD_NS['w']}}}anchor")
        if anchor and '#' not in raw:
            raw = f'{raw}#{anchor}'
        label = ''.join(t.text or '' for t in link.iter(f"{{{WORD_NS['w']}}}t"))
        yield {'location': f'hyperlink {index}', 'label': label, 'kind': 'href', 'raw': raw}


def filespec_name(value):
    value = value.get_object() if hasattr(value, 'get_object') else value
    if isinstance(value, dict):
        for key in ('/UF', '/F', '/Unix', '/DOS'):
            if key in value:
                return str(value[key])
        return None
    return str(value)


def links_pdf(path):
    try:
        import pypdf
    except ImportError as error:
        raise ImportError('Per leggere i link di un PDF serve pypdf: vedi «Prima di installare» '
                          'in references/evidenziazione-e-link.md.') from error
    reader = pypdf.PdfReader(str(path))
    for page_number, page in enumerate(reader.pages, 1):
        for annot in page.get('/Annots', []) or []:
            annot = annot.get_object()
            if annot.get('/Subtype') != '/Link' or '/A' not in annot:
                continue
            action = annot['/A'].get_object()
            kind = str(action.get('/S'))
            location = f'pdf page {page_number}'
            if kind == '/URI':
                yield {'location': location, 'kind': 'href', 'raw': str(action.get('/URI'))}
            elif kind in ('/GoToR', '/Launch'):
                name = filespec_name(action.get('/F')) if '/F' in action else None
                dest = action.get('/D')
                page, named = None, None
                if dest is not None:
                    dest = dest.get_object() if hasattr(dest, 'get_object') else dest
                    if isinstance(dest, list) and dest and isinstance(dest[0], int):
                        page = int(dest[0]) + 1
                    else:
                        named = str(dest)
                yield {'location': location, 'kind': kind[1:], 'raw': name or '', 'page': page,
                       'named_destination': named}


def check(document):
    document = Path(document).resolve(strict=True)
    suffix = document.suffix.lower()
    source = {'.md': links_markdown, '.markdown': links_markdown,
              '.docx': links_docx, '.pdf': links_pdf}.get(suffix)
    if source is None:
        raise ValueError('unsupported_document_type: use .md, .docx or .pdf')
    cache, results, external = {}, [], []
    for link in source(document):
        base = {k: link[k] for k in ('location', 'label', 'kind') if k in link}
        if link['kind'] == 'href':
            kind, path, page = split_uri(link['raw'])
            if kind == 'external':
                external.append({**base, 'raw_target': link['raw']})
                continue
            results.append({**base, **check_target(document, link['raw'], decoded_path=path,
                                                   page=page, cache=cache)})
        else:
            if not link['raw']:
                results.append({**base, 'raw_target': '', 'problems': ['missing_file_specification'],
                                'warnings': []})
                continue
            # Literal /F: never URL-decode (a %20 here is part of the name).
            results.append({**base, **check_target(document, link['raw'], decoded_path=link['raw'],
                                                   page=link.get('page'),
                                                   named_destination=link.get('named_destination'),
                                                   cache=cache)})
    problems = sum(bool(r['problems']) for r in results)
    return {'format_version': 1, 'document': document.name, 'local_links': len(results),
            'links_with_problems': problems,
            'status': 'ok' if not problems else 'problems_found',
            'links': results, 'external_links_not_checked': external,
            'reader_behaviour_checked': False,
            'note': ('File e pagine dei link locali esistono; resta da provare il clic nel lettore '
                     'PDF dell\'utente.' if not problems else
                     'Alcuni link non porterebbero al file o alla pagina indicati: vedi problems.')}


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('document', type=Path)
    parser.add_argument('--output', type=Path, help='New JSON report; never overwritten.')
    args = parser.parse_args()
    try:
        payload = json.dumps(check(args.document), ensure_ascii=False, indent=2) + '\n'
        if args.output:
            # Windows would create the target of a dangling symlink: refuse any existing name.
            if os.path.lexists(args.output):
                raise FileExistsError(f'output_already_exists: {args.output.name}')
            with open(args.output, 'x', encoding='utf-8') as stream:
                stream.write(payload)
        else:
            sys.stdout.write(payload)
    except (OSError, ValueError, ImportError, KeyError, zipfile.BadZipFile, ET.ParseError) as error:
        parser.exit(2, json.dumps({'status': 'check_unavailable', 'error': str(error)},
                                  ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
