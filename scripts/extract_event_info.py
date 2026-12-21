"""Extract the raw per-event section text (description, theme, design problem) from All HS Events.pdf.

Usage:
  python scripts/extract_event_info.py "C:/path/All HS Events .pdf" scripts/_work/event_sections.json

Output: list of { name, page, lines: [...] } where lines are the page text lines between an
event heading ("N. Event Name") and the first "Examples" line (or the next heading).
"""
import json
import re
import sys
from collections import defaultdict

import pypdf
from pypdf._text_extraction import mult

HEADING_RE = re.compile(r'^\d{1,2}\.\s?([A-Z].*)$')
ALIASES = {
    'Computer-Aided Design (CAD), Architecture': 'CAD, Architecture',
    'Computer-Aided Design (CAD), Engineering': 'CAD, Engineering',
    "Children\u2019s Stories": "Children's Stories",
}


def line_text(frags):
    return ' '.join(f['text'].strip() for f in sorted(frags, key=lambda f: f['x']) if f['text'].strip())


def main():
    pdf_path, out_path = sys.argv[1], sys.argv[2]
    reader = pypdf.PdfReader(pdf_path)
    lines_flow = []  # (page, y, text, size)
    for i, page in enumerate(reader.pages):
        frags = []

        def visitor(text, cm, tm, font_dict, font_size):
            if text and text.strip():
                m = mult(tm, cm)
                frags.append({'text': text, 'x': round(m[4], 1), 'y': round(m[5], 1),
                              'sz': round(font_size or 0, 1)})

        page.extract_text(visitor_text=visitor)
        by_y = defaultdict(list)
        for f in frags:
            by_y[round(f['y'])].append(f)
        for y in sorted(by_y.keys(), reverse=True):
            lines_flow.append((i + 1, y, line_text(by_y[y]), max(f['sz'] for f in by_y[y])))

    # locate headings
    secs = []
    cur = None
    for idx, (page, y, txt, sz) in enumerate(lines_flow):
        m = HEADING_RE.match(txt.strip())
        if m and sz > 13:
            name = m.group(1).strip()
            name = ALIASES.get(name, name)
            cur = {'name': name, 'page': page, 'lines': [], 'start': idx}
            secs.append(cur)
            continue
        if cur is None:
            continue
        if re.match(r'^Examples\b', txt.strip()):
            cur = None
            continue
        if txt.strip():
            cur['lines'].append(txt.strip())

    # strip trailing author notes that follow Examples marker only when Examples line was after
    out = []
    for s in secs:
        out.append({'name': s['name'], 'page': s['page'], 'lines': s['lines']})
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print('sections:', len(out))
    for s in out:
        print(f"--- {s['name']} (p{s['page']}) lines={len(s['lines'])}")


if __name__ == '__main__':
    main()
