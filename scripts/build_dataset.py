"""Build the condensed TSA event-example dataset from the parsed PDF entries.

Inputs (produced by scripts/extract_pdf_links.py):
  scripts/_work/entries_v5.json   - entries with page, yline, label, url, event
  legacy data/examples.json copied to scripts/_work/legacy_examples.json

Outputs:
  data/examples.json          - merged master list grouped by event
  EXAMPLES.md                 - human-readable list grouped by event
  data/reconciliation.json    - PDF vs legacy site reconciliation details
"""
import json, re, os, sys
import html as html_mod
from collections import defaultdict, OrderedDict
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(HERE, '_work')
sys.path.insert(0, HERE)
from event_info import EVENT_INFO

entries = json.load(open(os.path.join(WORK, 'entries_v5.json'), encoding='utf-8'))
repo = json.load(open(os.path.join(WORK, 'legacy_examples.json'), encoding='utf-8'))
repo_events = OrderedDict((e['name'], e) for e in repo['events'])

DROP = {(17, 322)}   # raw duplicate of (16,215) in CAD Engineering

# Category corrections (legacy site metadata had these wrong)
CATEGORY_OVERRIDES = {
    'Technology Bowl': 'TECHNOLOGY & RESEARCH',
}

OV = {
 (1, 564):  {'title': 'TSA Animatronics Presentation', 'kind': 'resource', 'tags': ['overview']},
 (2, 437):  {'title': '2026 Architectural Design Theme & Problem Statement', 'type': 'pdf', 'kind': 'resource'},
 (10, 147): {'type': 'article', 'note': 'Source URL is a 2016 WordPress post while the label says CATSA 2025 First Place (possible mismatch in source PDF)'},
 (10, 592): {'title': '2024 Nationals Submission (Made Semifinals)', 'note': 'Courtesy https://www.bulbapp.com/u/audio-podcasting'},
 (10, 461): {'title': 'Portfolio for Nationals 2023 Seventh Place (Jasmine Gannaoui)', 'type': 'document', 'note': 'Google Docs viewer link (expiring signed URL)'},
 (17, 664): {'title': '2021 Submission', 'note': 'Author notes: this project is inaccurate'},
 (18, 203): {'title': 'Portfolio (Fifth Place at Nationals 2023)', 'type': 'document', 'note': 'Source text: "Portfolio for above (Fifth Place at Nationals 2023)" - Google Docs viewer link (expiring signed URL)'},
 (28, 477): {'title': 'YouTube Channel: @joshuawfinn', 'type': 'website'},
 (28, 155): {'title': 'Full Plane Example - Onshape Sketch', 'type': 'website', 'note': 'Author: "Full plane example? this link is just a sketch?"'},
 (31, 474): {'title': 'Onshape CAD Model', 'type': 'website', 'note': 'Link label in source is the raw Onshape URL'},
 (33, 434): {'title': 'Nationals 2023 First Place (Drive File)', 'type': 'document'},
 (39, 406): {'title': 'Unknown Second Place (Pine Crest)'},
 (40, 688): {'title': 'Nationals 2023 Fourth Place'},
 (40, 664): {'title': 'TSA Transportation Modeling (Third Place at Nationals 2023) - Kyle Purser', 'note': 'Repaired from a split source line ("Nationals 2023 Fourth Pl[link]ace")'},
 (43, 395): {'title': 'Nationals 2019 First Place (Reddit Thread)', 'type': 'social', 'note': 'Author: needs inspection'},
 (44, 448): {'type': 'website'},
 (44, 424): {'type': 'website'},
 (44, 400): {'type': 'website', 'note': 'Pine Crest TSA'},
 (44, 376): {'type': 'website', 'note': 'Pine Crest TSA'},
 (44, 352): {'type': 'website', 'note': 'Author: idk how to navigate ts'},
 (44, 472): {'type': 'website'},
 (38, 103): {'title': '2025-26 System Control Problem Statement (Regionals/States)', 'type': 'pdf', 'note': 'Author: "Regionals or States (idk) problem statement for this year"'},
 (38, 712): {'title': 'Unknown 2020 Bridge Testing (video 1)', 'note': 'Author: "but he edges it into 4 videos"'},
 (38, 688): {'title': 'The Actual Test for above (video 1)'},
 (38, 664): {'title': 'Unknown 2020 Teacher Lists our Requirements Met by Bridge'},
 (38, 640): {'title': 'Part two of above'},
 (9, 403): {'title': 'Ryan Woodhead - TSA 2021 Architecture Design Portfolio', 'note': 'Possible Repeat; source PCTSA'},
 (10, 75): {'title': 'Biotech Design project website (Nationals 2021)'},
 (20, 353): {'title': 'Nationals 2022 First Place', 'note': 'Source PDF labels this Nationals 2022 First Place, but the link is the COTSA 2015 First Place video (same URL as the entry above).'},
 (21, 377): {'title': '2019 Drawings and Air Sim (Pranamya P.)'},
 (27, 263): {'title': 'Independent Research Article on Pre-2013 TSA Fashion Design'},
 (28, 286): {'title': 'Flying Kits - Freedom Flight Models (alternate buy link)'},
 (29, 254): {'title': 'Future Technology Teacher examples (Bulb collection)'},
 (29, 604): {'title': 'Forensic Science Quizlet Flashcards (Set 1)'},
 (29, 580): {'title': 'Forensic Science Quizlet Flashcards (Set 2)'},
 (29, 556): {'title': 'Forensic Science Flashcards (Cram)'},
 (31, 110): {'title': 'TSA Blacksmith Song 2025 - Team #22537-2', 'note': 'Host domain is parked/expired (audio link appears dead)'},
 (2, 220): {'note': 'Link appears broken (404 when checked); kept from source list'},
 (28, 502): {'note': 'Facebook video'},
 (17, 712): {'title': '2023 CAD Engineering Prompt (all states)', 'note': 'All States get the same prompt'},
 (17, 688): {'title': '2025 CAD Engineering Regional Prompt', 'note': 'All Regions get the same prompt'},
 (14, 616): {'title': 'TXTSA 2023 Live Reading'},
 (1, 348): {'title': 'Nationals Prelims 2015'},
 (10, 520): {'title': 'NCTSA 2023 Portfolio (Pine Crest)'},
 (47, 449): {'title': 'Unknown 2023 Submission Demo'},
 (20, 568): {'title': 'WATSA 2025 First Place Portfolio'},
 (20, 544): {'title': 'WATSA 2025 First Place - Video'},
 (29, 207): {'title': 'WATSA 2025 First Place Portfolio'},
 (31, 134): {'title': 'WATSA 2025 First Place Portfolio'},
 (32, 568): {'title': 'Nationals 2021 First Place', 'note': 'Source PDF labels this Nationals 2021 First Place, but the link is the TXTSA 2022 First Place video (same URL as the entry above).'},
 (36, 544): {'note': 'Source PDF labels this WATSA 2021 First Place, but the uploaded file is titled "HS Software Dev 2nd Place".'},
 (43, 491): {'title': 'WATSA 2025 First Place VR Portfolio'},
 (40, 616): {'title': 'Nationals Report - Kyle Purser Portfolio'},
 (39, 335): {'title': 'HS Tech Problem Solving 2nd Place'},
}

RES_REF = [
 (1, 564, 'overview'), (1, 540, 'link'), (2, 437, 'prompt'), (2, 220, 'news'), (3, 113, 'news'),
 (4, 433, 'news'), (7, 346, 'news'), (9, 499, 'news'), (9, 475, 'informational video'),
 (9, 451, 'informational video'), (10, 664, 'informational video'), (13, 712, 'informational video'),
 (47, 366, 'news'), (48, 514, 'news'),
 (15, 688, 'informational video'), (15, 302, 'informational video'), (17, 712, 'prompt'),
 (17, 688, 'prompt'), (14, 664, 'informational video'), (14, 496, 'informational video'),
 (17, 175, 'template'), (18, 616, 'informational video'),
 (21, 664, 'guide'), (21, 640, 'guide'), (21, 520, 'guide'), (21, 472, 'guide'),
 (21, 449, 'guide'), (21, 401, 'guide'),
 (23, 346, 'discussion'), (23, 322, 'article'), (23, 298, 'article'), (23, 274, 'article'),
 (23, 202, 'talk'),
 (24, 122, 'informational video'),
 (25, 301, 'news'), (27, 287, 'news'), (27, 263, 'article'), (27, 239, 'news'),
 (28, 477, 'channel'), (28, 454, 'guide'), (28, 430, 'guide'), (28, 406, 'guide'),
 (28, 382, 'guide'), (28, 334, 'guide'), (28, 310, 'kit'), (28, 286, 'kit'), (28, 214, 'kit'),
 (29, 604, 'study'), (29, 580, 'study'), (29, 556, 'study'), (29, 461, 'discussion'),
 (29, 437, 'study'), (29, 413, 'study'), (29, 254, 'examples collection'),
 (30, 239, 'informational video'),
 (34, 473, 'informational video'), (34, 401, 'workshop'),
 (36, 103, 'guide'),
 (37, 517, 'article'),
 (38, 151, 'informational video'), (38, 103, 'prompt'),
 (39, 311, 'news'),
 (40, 568, 'news'), (42, 712, 'news'),
]
RES = {(p, y): t for p, y, t in RES_REF}

TITLE_FIX = [
 ('Unknowkn', 'Unknown'), ('Unkonwn', 'Unknown'), ('Unkown', 'Unknown'), ('Uknown', 'Unknown'),
 ('Qulaity', 'Quality'), ('Qaulity', 'Quality'), ('lowquality', 'low quality'),
 ('Write=Up', 'Write-Up'), ('Trhead', 'Thread'), ('SUbmission', 'Submission'),
 ('2025States', '2025 States'), ('3d Model', '3D Model'), ('YoutubePlaylist', 'YouTube Playlist'),
 ('Pine crest', 'Pine Crest'), ('Courtesy:WATSA', 'Courtesy: WATSA'),
]

def clean_title(t):
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s*-+>\s*$', '', t)
    for a, b in TITLE_FIX:
        t = t.replace(a, b)
    return t

DOC_HOSTS = ('drive.google.com', 'docs.google.com', 'canva.com', 'prezi.com',
             'scribd.com', 'coursehero.com', 'bulbapp.com')
ARTICLE_HOSTS = ('timesnews.net', 'gettysburgtimes.com', 'bedfordgazette.com', 'fl-ate.org',
 'newjerseyhills.com', 'fox13now.com', 'thenorthernlight.com', 'yourobserver.com',
 'lewistownsentinel.com', 'journal-advocate.com', 'barrow.k12.ga.us', 'bishopcarroll.com',
 'eurekalert.org', 'edventures.com', 'characterfashiondesign.blogspot.com',
 'centennialtsa.wordpress.com')

def classify_type(url):
    u = url.lower()
    p = urlparse(u)
    host = p.netloc.replace('www.', '')
    path = p.path
    if 'youtube.com' in host or host == 'youtu.be':
        return 'video'
    if host.endswith('facebook.com') and ('/videos/' in path or '/share/v/' in path or '/reel/' in path):
        return 'video'
    if host.endswith('instagram.com') and '/reel/' in path:
        return 'video'
    if (host.endswith('facebook.com') or host.endswith('instagram.com')
            or host.endswith('linkedin.com') or host.endswith('reddit.com')):
        return 'social'
    if host in DOC_HOSTS:
        return 'document'
    if path.endswith('.pdf'):
        return 'pdf'
    if path.endswith(('.pptx', '.ppt', '.docx', '.xlsx')):
        return 'document'
    if path.endswith('.mp3'):
        return 'audio'
    if host in ARTICLE_HOSTS:
        return 'article'
    return 'website'

# ---------- real link titles (fetched by scripts/fetch_link_titles.py) ----------
TITLE_CACHE = {}
_tc_file = os.path.join(WORK, 'link_titles.json')
if os.path.exists(_tc_file):
    TITLE_CACHE = json.load(open(_tc_file, encoding='utf-8'))

SMALL_WORDS = {'a', 'an', 'and', 'as', 'at', 'by', 'for', 'from', 'in', 'of', 'on', 'or', 'the', 'to', 'vs', 'with', 'x'}
ACRONYMS = {'tsa': 'TSA', 'cad': 'CAD', 'uav': 'UAV', 'vr': 'VR', '3d': '3D', 'co2': 'CO2', '2d': '2D',
            'hs': 'HS', 'ms': 'MS', 'ai': 'AI', 'ui': 'UI', 'id': 'ID', 'pdf': 'PDF', 'usb': 'USB', 'diy': 'DIY',
            'watsa': 'WATSA', 'fltsa': 'FLTSA', 'gatsa': 'GATSA', 'nctsa': 'NCTSA', 'patsa': 'PATSA',
            'txtsa': 'TXTSA', 'vatsa': 'VATSA', 'njtsa': 'NJTSA', 'motsa': 'MOTSA', 'kstsa': 'KSTSA',
            'intsa': 'INTSA', 'oktsa': 'OKTSA', 'cotsa': 'COTSA', 'tsace': 'TSACE', 'detsa': 'DETSA', 'ttsa': 'TTSA'}

def slug_pretty(slug, strip_id=True):
    s = slug.replace('_', '-')
    if strip_id:
        s = re.sub(r'-\d{1,3}$', '', s)
    out = []
    for part in [x for x in s.split('-') if x]:
        low = part.lower()
        if low in ACRONYMS:
            out.append(ACRONYMS[low])
        elif low == 's' and out:
            out[-1] = out[-1] + "'s"
        elif low in SMALL_WORDS and out:
            out.append(low)
        else:
            out.append(part[:1].upper() + part[1:])
    t = ' '.join(out)
    t = re.sub(r'(\d{4}) (\d{4})', '\\1\u2013\\2', t)
    return t.strip()

def slug_title_for(url):
    """Derive a readable title from the URL for hosts that block bots or return generic titles."""
    p = urlparse(url); host = p.netloc.replace('www.', '').lower(); path = p.path
    try:
        if host == 'grabcad.com':
            m = re.search(r'/library/([^/]+?)/?$', path)
            if m:
                return slug_pretty(m.group(1))
        if host == 'stlfinder.com':
            m = re.search(r'/model/([^/]+)/', path)
            if m:
                slug = m.group(1)
                parts = slug.rsplit('-', 1)
                if len(parts) == 2 and len(parts[1]) >= 5 and (not parts[1].islower() or any(ch.isdigit() for ch in parts[1])):
                    slug = parts[0]
                return slug_pretty(slug, strip_id=False)
        if host in ('behance.net', 'coroflot.com'):
            seg = path.strip('/').split('/')[-1]
            if seg:
                return slug_pretty(seg, strip_id=False)
        if host == 'coursehero.com':
            seg = path.strip('/').split('/')[-1]
            if seg.endswith('pdf') and not seg.endswith('-pdf'):
                seg = seg[:-3]
            return slug_pretty(seg, strip_id=False)
        if host == 'cram.com':
            seg = path.strip('/').split('/')[-1]
            return slug_pretty(re.sub(r'-\d+$', '', seg), strip_id=False)
        if host == 'docsity.com':
            m = re.search(r'/docs/([^/]+)/', path)
            if m:
                return slug_pretty(m.group(1), strip_id=False)
        if host == 'studypool.com':
            seg = path.strip('/').split('/')[-1]
            return slug_pretty(seg, strip_id=False)
    except Exception:
        pass
    return ''

JUNK_EXACT = {'video', 'error', 'onshape', 'adobe portfolio', 'client challenge', 'powerpoint presentation',
              'captcha challenge\u2026', 'captcha challenge...', 'instagram', 'reddit', 'facebook', 'home',
              'technology student association (tsa)'}
JUNK_SUBSTR = ['free cad designs', 'build software better', 'just a moment', 'attention required',
               'sign up | linkedin', '404 - file', 'client challenge', 'adobe portfolio', 'captcha challenge',
               'google drive', 'sign in', 'login', 'home |', 'barrow county school system']

def clean_fetched(t):
    if not t:
        return ''
    t = html_mod.unescape(t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'^\d+(?:\.\d+)?[KkMm]?\s+views?\s*(?:\u00b7\s*\d+\s+reactions?)?\s*\|\s*', '', t)
    t = re.sub(r'^\d+\s+reactions?\s*\|\s*', '', t)
    if '+' in t and ' ' not in t:
        t = t.replace('+', ' ')
    t = re.sub(r'_{2,}', ' ', t)
    t = re.sub(r'(\w)_(\w)', r'\1 \2', t)
    t = re.sub(r'\.(pdf|mp4|mov|jpe?g|png|docx?|pptx?|xlsx?|mp3)$', '', t, flags=re.I).strip()
    t = re.sub(r'\s+', ' ', t)
    if len(t) > 150:
        cut = t[:150].rsplit(' ', 1)[0].rstrip(' ,;:')
        t = cut + '\u2026'
    return t

def is_junk(t):
    if not t or len(t) < 3:
        return True
    low = t.lower()
    if low in JUNK_EXACT:
        return True
    if any(s in low for s in JUNK_SUBSTR):
        return True
    if re.fullmatch(r'[\d\W_]+', t):
        return True
    if re.fullmatch(r'\d+(?:st|nd|rd|th)\s+place', low):
        return True
    if re.match(r'^\d{3,4}-\d+[\s,]*', t):
        return True
    if re.fullmatch(r'[a-z0-9]{1,3}', low):
        return True
    return False

def link_title_for(url):
    st = slug_title_for(url)
    if st:
        return st
    c = TITLE_CACHE.get(url)
    if c and c.get('ok'):
        t = clean_fetched(c.get('title', ''))
        if t and not is_junk(t):
            return t
    return ''

final_events = OrderedDict()
for name, ev in repo_events.items():
    info = EVENT_INFO.get(name, {})
    cat = CATEGORY_OVERRIDES.get(name, ev['tsaCategory'])
    final_events[name] = {'slug': ev['slug'], 'name': name, 'tsaCategory': cat,
                          'icon': ev.get('icon', ''),
                          'description': info.get('description', ''),
                          'theme': info.get('theme', ''),
                          'examples': []}

by = defaultdict(list)
for e in entries:
    by[e['event']].append(e)

dropped = []
for name in repo_events:
    idx = 0
    for e in by.get(name, []):
        key = (e['page'], e['yline'])
        if key in DROP:
            dropped.append({'event': name, 'title': e['label'], 'url': e['url'],
                            'reason': 'duplicate raw URL already listed under (16,215) in the same event'})
            continue
        ov = OV.get(key, {})
        source_title = clean_title(e['label'])
        note = ov.get('note', '')
        if not ov.get('title'):
            m = re.search(r'\s+\(', source_title)
            if m:
                tail = source_title[m.start():].strip()
                if len(tail) > 28:
                    source_title = source_title[:m.start()].strip()
                    tail = re.sub(r'\)\s*\(', '; ', tail).strip('()').strip()
                    note = (note + ' ' if note else '') + tail
        url = e['url'].strip()
        title = ov.get('title') or link_title_for(url) or source_title
        typ = ov.get('type') or classify_type(url)
        kind = ov.get('kind') or ('resource' if key in RES else 'example')
        tags = []
        if key in RES and 'tags' not in ov:
            tags = [RES[key]]
        if ov.get('tags'):
            tags = ov['tags']
        idx += 1
        ex = OrderedDict()
        ex['id'] = f"{repo_events[name]['slug']}-{idx:02d}"
        ex['title'] = title
        if title != source_title:
            ex['sourceTitle'] = source_title
        ex['url'] = url
        ex['type'] = typ
        ex['kind'] = kind
        if tags:
            ex['tags'] = tags
        if note:
            ex['note'] = note
        ex['event'] = name
        ex['tsaCategory'] = final_events[name]['tsaCategory']
        final_events[name]['examples'].append(ex)

events_list = list(final_events.values())
for ev in events_list:
    ev['exampleCount'] = len(ev['examples'])

total = sum(ev['exampleCount'] for ev in events_list)
kinds = defaultdict(int)
types = defaultdict(int)
for ev in events_list:
    for ex in ev['examples']:
        kinds[ex['kind']] += 1
        types[ex['type']] += 1

out = OrderedDict()
out['meta'] = OrderedDict([
 ('name', 'TSA Resource Center - Event Examples'),
 ('version', '2.0'),
 ('generatedAt', '2026-12-21'),
 ('description', 'Merged master list of TSA high school competitive event examples. Supersedes the 40 legacy HTML pages in tsarc v1.'),
 ('sources', [
   {'name': 'All HS Events.pdf', 'detail': '48-page Google Docs export with 360 embedded link annotations across 39 events (Chapter Team absent)', 'pages': 48, 'linkAnnotations': 360},
   {'name': 'tsarc v1 site (legacy)', 'detail': '40 event pages, 138 example links; all 138 URLs are present in the PDF', 'events': 40, 'examples': 138},
 ]),
 ('reconciliation', {
   'pdfLinkAnnotations': 360,
   'mergedWrappedLinkAnnotations': 9,
   'repairedSplitEntries': 1,
   'droppedDuplicates': len(dropped),
   'finalExamples': total,
   'eventsInPdf': 39,
   'eventsTotal': 40,
   'eventsWithExamples': sum(1 for ev in events_list if ev['exampleCount'] > 0),
   'eventsWithoutExamples': [ev['name'] for ev in events_list if ev['exampleCount'] == 0],
   'legacyExamplesMissingFromPdf': 0,
   'examplesAddedOverLegacy': total - 138,
 }),
 ('fieldGuide', {
   'type': ['video', 'document', 'pdf', 'article', 'website', 'social', 'audio'],
   'kind': ['example (a student submission/project)', 'resource (guides, prompts, news, study material, informational videos, etc.)'],
 }),
])
out['events'] = events_list

json.dump(out, open(os.path.join(ROOT, 'data', 'examples.json'), 'w', encoding='utf-8'),
          indent=2, ensure_ascii=False)

md = []
md.append('# TSA Event Examples (Master List)\n')
md.append(f'Generated: {out["meta"]["generatedAt"]}  ')
nz = sum(1 for ev in events_list if ev['exampleCount'] > 0)
md.append(f'**{total} entries across {nz} of 40 events** (no examples yet: {", ".join(out["meta"]["reconciliation"]["eventsWithoutExamples"])}).\n')
md.append('Each entry has a `type` (`video`, `document`, `pdf`, `article`, `website`, `social`, `audio`) and a `kind` (`example` = a student submission, `resource` = other resources: guides, prompts, news, study material, informational videos, etc.).\n')
for ev in events_list:
    md.append(f'## {ev["name"]} ({ev["exampleCount"]})\n')
    md.append(f'*{ev["tsaCategory"]}*\n')
    if ev.get('description'):
        md.append(f'{ev["description"]}\n')
    if ev.get('theme'):
        md.append(f'**2025-26 Theme / Problem:** {ev["theme"]}\n')
    if not ev['examples']:
        md.append('_No examples yet._\n')
        continue
    for i, ex in enumerate(ev['examples'], 1):
        tg = [ex['kind']] + ex.get('tags', [])
        extra = ' _(' + ', '.join(tg) + ')_'
        note = f' - {ex["note"]}' if ex.get('note') else ''
        md.append(f'{i}. [{ex["title"]}]({ex["url"]}) `{ex["type"]}`{extra}{note}')
    md.append('')
open(os.path.join(ROOT, 'EXAMPLES.md'), 'w', encoding='utf-8').write('\n'.join(md))

def norm(u):
    return u.strip().rstrip('/').replace('https://', '').replace('http://', '').replace('www.', '')

url_counter = defaultdict(list)
for ev in events_list:
    for ex in ev['examples']:
        url_counter[norm(ex['url'])].append({'event': ev['name'], 'title': ex['title']})
dups = {u: v for u, v in url_counter.items() if len(v) > 1}

recon = OrderedDict()
recon['pdf'] = {
 'file': 'All HS Events .pdf',
 'pages': 48, 'events': 39, 'linkAnnotations': 360, 'uniqueRawUrls': 341,
 'notes': [
   '9 wrapped multi-line link annotations merged into 5 entries (Architectural theme URL, 2 Google Docs viewer portfolio links, 2 Onshape models).',
   '1 split entry repaired: Transportation Modeling line "Nationals 2023 Fourth Pl[link]ace" -> one entry "Nationals 2023 Fourth Place" plus one "TSA Transportation Modeling (Third Place at Nationals 2023) - Kyle Purser".',
   'Event sections with zero links in the PDF: Coding, Extemporaneous Speech, Robotics, Technology Bowl. Chapter Team has no section in the PDF.',
 ],
}
recon['legacySite'] = {'events': 40, 'examples': 138, 'allPresentInPdf': True, 'missingFromPdf': 0}
recon['merge'] = {'finalEntries': total, 'kinds': dict(kinds), 'types': dict(types),
                  'dropped': dropped, 'duplicateUrlEntries': len(dups)}
recon['duplicateUrlEntries'] = [{'url': u, 'entries': v} for u, v in dups.items()]
recon['dataNotes'] = [
 '4 entries are Google Docs viewer links with expiring signed URLs (Audio Podcasting x2, Data Science, Future Technology Teacher); they may stop working after the signature expires.',
 '19 URL values are listed more than once (same link labelled with two different placements, or shared between two events, e.g. the yourobserver article in Fashion Design and Transportation Modeling). All are kept; see duplicateUrlEntries.',
 'Titles come from the PDF link text; obvious typos were corrected (Unknown, Quality, Write-Up, Thread, Submission) and long parenthetical notes were moved to the note field. Informal author wording is otherwise preserved.',
 'News articles labelled with a placement (e.g. "Nationals 2023 First Place" linking to a newspaper story) are kept and tagged kind=resource, tags=[news]; they point to coverage rather than the project file.',
 'The user expected 247+ or 400+ examples: the PDF contains 360 link annotations (349 entries after merging/repair, 348 after removing one duplicate), not 400. No larger source was found in the repo or its history.',
]
recon['ideasFromSourcePdf'] = [
 {'event': 'Extemporaneous Speech', 'note': 'Instead of examples on the website, give students a random topic to talk about, and have the AI record and grade their speaking.'},
 {'event': 'Robotics', 'note': 'Only a plain-text design-problem URL was given in the PDF; no example links.'},
]
recon['perEvent'] = [{'event': ev['name'], 'legacy': len(repo_events[ev['name']]['examples']),
                      'merged': ev['exampleCount'],
                      'added': ev['exampleCount'] - len(repo_events[ev['name']]['examples'])}
                     for ev in events_list]
json.dump(recon, open(os.path.join(ROOT, 'data', 'reconciliation.json'), 'w', encoding='utf-8'),
          indent=2, ensure_ascii=False)

print('events', len(events_list), 'entries', total)
print('kinds', dict(kinds))
print('types', dict(types))
print('dropped', dropped)
for r in recon['perEvent']:
    print(f"  {r['event'][:32]:32} legacy={r['legacy']:2d} merged={r['merged']:2d} (+{r['added']})")
