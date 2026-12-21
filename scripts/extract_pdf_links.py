"""Extract every embedded link from "All HS Events .pdf" and assign it to its TSA event.

Usage:
  python scripts/extract_pdf_links.py "C:/path/to/All HS Events .pdf" scripts/_work/entries_v5.json

Pipeline:
  1. Read each page's text fragments (with x/y positions) and link annotations.
  2. Group fragments into lines; attach each annotation to its text line.
  3. Label each annotation from its line: full line text when the link starts at the
     line start and is the only link on the line, otherwise the text under the rect.
  4. Append unlinked continuation lines while parentheses are unbalanced (long notes
     in the source PDF wrap onto lines that are not part of the link).
  5. Merge wrapped multi-line link annotations that share one URL.
  6. Repair the known split line in Transportation Modeling.
  7. Assign each entry to the nearest preceding "N. Event Name" heading.
"""
import json
import re
import sys
from collections import defaultdict

import pypdf
from pypdf._text_extraction import mult

LEVEL_HEADING_RE = re.compile(r'^\d{1,2}\.\s?([A-Z].*)$')

# Normalise PDF event headings to the canonical event names used by the site.
EVENT_ALIASES = {
    'Computer-Aided Design (CAD), Architecture': 'CAD, Architecture',
    'Computer-Aided Design (CAD), Engineering': 'CAD, Engineering',
    "Children\u2019s Stories": "Children's Stories",
    "Children's Stories": "Children's Stories",
}

# Event name -> canonical site event name. Headings with font size <= 13 are ignored.
def read_pages(pdf_path):
    reader = pypdf.PdfReader(pdf_path)
    pages = []
    for i, page in enumerate(reader.pages):
        frags = []

        def visitor(text, cm, tm, font_dict, font_size):
            if text and text.strip():
                m = mult(tm, cm)
                frags.append({'text': text, 'x': round(m[4], 1), 'y': round(m[5], 1),
                              'sz': round(font_size or 0, 1)})

        page_text = page.extract_text(visitor_text=visitor) or ''
        annots = []
        for a in (page.get('/Annots') or []):
            o = a.get_object()
            if o.get('/Subtype') != '/Link':
                continue
            uri = None
            action = o.get('/A')
            if action:
                action = action.get_object()
                if action.get('/URI'):
                    uri = str(action['/URI'])
            if not uri:
                continue
            rect = [float(v) for v in o.get('/Rect', [])]
            annots.append({'uri': uri.strip(), 'rect': rect})
        pages.append({'page': i + 1, 'text': page_text, 'frags': frags, 'annots': annots})
    return pages


def line_text(frags):
    return ' '.join(f['text'].strip() for f in sorted(frags, key=lambda f: f['x']) if f['text'].strip())


def extract_annotations(pages):
    """Return raw annotation entries with labels resolved against page text lines."""
    out = []
    for p in pages:
        lines = defaultdict(list)
        for f in p['frags']:
            lines[round(f['y'])].append(f)
        ys = sorted(lines.keys(), reverse=True)
        if not ys:
            continue
        line_txt = {y: line_text(lines[y]) for y in ys}
        line_start = {y: min(f['x'] for f in lines[y]) for y in ys}

        annots = []
        for a in p['annots']:
            x0, x1 = sorted((a['rect'][0], a['rect'][2]))
            y0, y1 = sorted((a['rect'][1], a['rect'][3]))
            # Text baseline sits ~2.6pt above the bottom of the link rectangle.
            yline = min(ys, key=lambda y: abs(y - (y0 + 2.6)))
            annots.append({'x0': x0, 'x1': x1, 'yline': yline, 'url': a['uri']})
        byline = defaultdict(list)
        for a in annots:
            byline[a['yline']].append(a)

        for y in ys:
            for a in byline.get(y, []):
                single = len(byline[y]) == 1
                if single and a['x0'] <= line_start[y] + 4:
                    label = line_txt[y]
                else:
                    inside = [f for f in lines[y] if a['x0'] - 4 <= f['x'] <= a['x1'] + 4]
                    label = line_text(inside)
                out.append({'page': p['page'], 'yline': y, 'x0': round(a['x0'], 1),
                            'x1': round(a['x1'], 1), 'label': label.strip(), 'url': a['url'],
                            'linefull': line_txt[y]})
        # keep page ordering
        out.sort(key=lambda e: (e['page'], -e['yline']))
    return out, {p['page']: p for p in pages}


def append_continuations(entries, pages):
    """For labels with unbalanced parentheses, append following unlinked lines."""
    by_page = defaultdict(list)
    for e in entries:
        by_page[e['page']].append(e)
    for pn, items in by_page.items():
        p = pages[pn]
        lines = defaultdict(list)
        for f in p['frags']:
            lines[round(f['y'])].append(f)
        ys = sorted(lines.keys(), reverse=True)
        linked_ys = {e['yline'] for e in items}
        for e in items:
            if e['label'].count('(') <= e['label'].count(')'):
                continue
            y = e['yline']
            idx = ys.index(y) if y in ys else -1
            if idx < 0:
                continue
            pad = e['label']
            for j in range(idx + 1, len(ys)):
                yy = ys[j]
                if yy in linked_ys:
                    break
                if yy >= y - 3 or y - yy > 40:
                    break
                pad = pad + ' ' + line_text(lines[yy]).strip()
                y = yy
                if pad.count('(') <= pad.count(')'):
                    break
            e['label'] = re.sub(r'\s+', ' ', pad).strip()
    return entries


def merge_wrapped(entries):
    """Merge wrapped multi-line annotations that repeat the same URL."""
    merged = []
    for r in entries:
        if merged:
            m = merged[-1]
            last = m['parts'][-1] if m['parts'] else m
            same_url = m['url'] == r['url'] and m['page'] == r['page']
            adjacent = 8 <= last['yline'] - r['yline'] <= 24
            wrapped = last['x1'] >= 460 or ' ' not in last['label']
            if same_url and adjacent and wrapped:
                m['parts'].append(r)
                m['yline_end'] = r['yline']
                continue
        merged.append(dict(r, parts=[], yline_end=r['yline']))
    for m in merged:
        if m['parts']:
            pieces = [m['label']] + [x['label'] for x in m['parts']]
            if all(' ' not in x for x in pieces):
                m['label'] = ''.join(pieces)
            else:
                m['label'] = ' '.join(pieces)
    return merged


def repair_known_splits(entries):
    """Fix the Transportation Modeling line 'Pl[link]ace' (page 40, y=664).

    The source line reads: 'Pl' (link A) + 'TSA Transportation Modeling ... Kyle Purser'
    (link B) + 'ace' (link A). Keep link B only; its title is cleaned in build_dataset.
    'Nationals 2023 Fourth' + 'Place' belongs to the link A entry on the line above.
    """
    fixed = []
    for e in entries:
        if e['page'] == 40 and e['yline'] == 664:
            if 'shorts/AMdSoLdPoVY' in e['url']:
                continue  # drop the split 'Pl' / 'ace' fragments
        if e['page'] == 40 and e['yline'] == 688 and e['label'] == 'Nationals 2023 Fourth':
            e['label'] = 'Nationals 2023 Fourth Place'
        fixed.append(e)
    return fixed


def find_headings(pages):
    headings = []
    for p in pages:
        lines = defaultdict(list)
        for f in p['frags']:
            lines[round(f['y'])].append(f)
        for y in sorted(lines.keys(), reverse=True):
            txt = line_text(lines[y])
            sz = max(f['sz'] for f in lines[y])
            m = LEVEL_HEADING_RE.match(txt.strip())
            if m and sz > 13:
                name = m.group(1).strip()
                name = EVENT_ALIASES.get(name, name)
                headings.append((p['page'], y, name))
    return headings


def assign_events(entries, headings):
    for e in entries:
        cur = None
        for hp, hy, name in headings:
            if hp < e['page'] or (hp == e['page'] and hy >= e['yline'] - 2):
                cur = name
            else:
                break
        e['event'] = cur
    return entries


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    pdf_path, out_path = sys.argv[1], sys.argv[2]
    pages = read_pages(pdf_path)
    entries, page_map = extract_annotations(pages)
    print('annotations:', len(entries))
    entries = append_continuations(entries, page_map)
    entries = merge_wrapped(entries)
    entries = repair_known_splits(entries)
    headings = find_headings(pages)
    print('events found in PDF:', len(headings))
    entries = assign_events(entries, headings)
    entries.sort(key=lambda e: (e['page'], -e['yline']))
    bad = [e for e in entries if not e.get('event')]
    print('entries:', len(entries), 'unassigned:', len(bad))
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(entries, f, indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
