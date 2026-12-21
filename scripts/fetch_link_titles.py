"""Fetch the real title of every example link (YouTube, Google Drive/Docs, websites, PDFs).

Usage:
  python scripts/fetch_link_titles.py [data/examples.json] [scripts/_work/link_titles.json]

Results are cached in scripts/_work/link_titles.json as { url: {ok, source, title, detail} }.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, parse_qs, unquote

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(HERE, '_work')

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')
HEADERS = {'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9'}


def clean_title(t):
    if not t:
        return ''
    t = re.sub(r'\s+', ' ', t).strip()
    for suffix in [' - Google Drive', ' - Google Docs', ' - Google Slides', ' - Google Sheets',
                   ' - Google Forms', ' - YouTube', ' | Scribd', ' - Canva', ' - Prezi']:
        if t.endswith(suffix):
            t = t[:-len(suffix)].strip()
    return t


def html_titles(text):
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', text, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', text, re.I)
    og = m.group(1) if m else None
    m2 = re.search(r'<title[^>]*>(.*?)</title>', text, re.I | re.S)
    ti = m2.group(1) if m2 else None
    return (og.strip() if og else None, re.sub(r'\s+', ' ', ti).strip() if ti else None)


def yt_id(url):
    m = re.search(r'(?:youtube\.com/(?:watch\?[^#]*v=|shorts/|embed/)|youtu\.be/)([A-Za-z0-9_-]{6,})', url)
    return m.group(1) if m else None


def fetch_get(url, timeout=15, limit=120_000):
    r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True, stream=True)
    ctype = r.headers.get('content-type', '')
    chunks = []
    total = 0
    for chunk in r.iter_content(8192):
        if not chunk:
            continue
        chunks.append(chunk)
        total += len(chunk)
        if total >= limit:
            break
    r.close()
    return r, b''.join(chunks), ctype


def resolve(url):
    host = urlparse(url).netloc.replace('www.', '').lower()
    out = {'ok': False, 'source': '', 'title': '', 'detail': '', 'finalUrl': url}

    # Google Docs viewer wrapper: resolve the underlying file
    if host == 'docs.google.com' and '/viewerng/' in url:
        qs = parse_qs(urlparse(url).query)
        inner = qs.get('url', [''])[0]
        if inner:
            try:
                r, body, ctype = fetch_get(inner, timeout=20, limit=200_000)
                out['finalUrl'] = inner
                fname = unquote(os.path.basename(urlparse(inner).path))
                if 'pdf' in ctype.lower() or fname.lower().endswith('.pdf'):
                    try:
                        import io
                        import pypdf
                        rd = pypdf.PdfReader(io.BytesIO(body if len(body) == r.headers.get('content-length', '') else _full(inner)))
                        meta = rd.metadata or {}
                        t = (meta.get('/Title') or '').strip()
                        if t:
                            out.update(ok=True, source='pdf-meta', title=t, detail=fname)
                            return out
                    except Exception:
                        pass
                out.update(ok=True, source='filename', title=re.sub(r'[_-]+', ' ', os.path.splitext(fname)[0]), detail=fname)
                return out
            except Exception as e:
                out['detail'] = f'viewer inner failed: {e}'

    # YouTube
    if 'youtube.com' in host or host == 'youtu.be':
        if 'playlist' in url:
            try:
                r, body, _ = fetch_get(url)
                og, ti = html_titles(body.decode('utf-8', 'replace'))
                t = clean_title(og or ti or '')
                if t:
                    out.update(ok=True, source='youtube-page', title=t)
                    return out
            except Exception as e:
                out['detail'] = str(e)
        else:
            try:
                r = requests.get('https://www.youtube.com/oembed', params={'url': url, 'format': 'json'},
                                 headers=HEADERS, timeout=15)
                if r.ok:
                    j = r.json()
                    out.update(ok=True, source='youtube-oembed', title=clean_title(j.get('title', '')),
                               detail=j.get('author_name', ''))
                    return out
                out['detail'] = f'oembed http {r.status_code}'
            except Exception as e:
                out['detail'] = str(e)

    # Facebook / Instagram / LinkedIn / Reddit block bots; try anyway with light handling
    try:
        r, body, ctype = fetch_get(url)
        out['finalUrl'] = r.url
        if 'pdf' in ctype.lower():
            fname = unquote(os.path.basename(urlparse(r.url).path))
            try:
                import io
                import pypdf
                rd = pypdf.PdfReader(io.BytesIO(body if len(body) >= r.headers.get('content-length', '0') else _full(r.url)))
                meta = rd.metadata or {}
                t = (meta.get('/Title') or '').strip()
                if t:
                    out.update(ok=True, source='pdf-meta', title=t, detail=fname)
                    return out
            except Exception:
                pass
            out.update(ok=True, source='filename', title=re.sub(r'[_-]+', ' ', os.path.splitext(fname)[0]), detail=fname)
            return out
        text = body.decode('utf-8', 'replace')
        og, ti = html_titles(text)
        title = clean_title(og or ti or '')
        low = title.lower()
        bad = (not title or low in ('google drive', 'google docs', 'instagram', 'reddit', 'linkedin', 'sign up | linkedin',
                                    'facebook', 'tiktok', 'log in', 'login')
               or 'sign in' in low or 'sign-in' in low or low.startswith('before you continue')
               or 'just a moment' in low or 'attention required' in low)
        if not bad:
            s = 'og:title' if og else 'html-title'
            out.update(ok=True, source=s, title=title)
        else:
            out['detail'] = f'blocked or generic title: {title!r} (http {r.status_code})'
    except Exception as e:
        out['detail'] = out['detail'] or f'{type(e).__name__}: {e}'
    return out


def _full(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    return r.content


def main():
    data_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'examples.json')
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(WORK, 'link_titles.json')
    data = json.load(open(data_path, encoding='utf-8'))
    urls = []
    seen = set()
    for ev in data['events']:
        for ex in ev['examples']:
            u = ex['url']
            if u not in seen:
                seen.add(u)
                urls.append(u)
    cache = {}
    if os.path.exists(out_path):
        try:
            cache = json.load(open(out_path, encoding='utf-8'))
        except Exception:
            cache = {}
    todo = [u for u in urls if u not in cache or not cache[u].get('ok')]
    print(f'{len(urls)} unique urls, {len(todo)} to fetch')

    def work(u):
        try:
            return u, resolve(u)
        except Exception as e:
            return u, {'ok': False, 'source': '', 'title': '', 'detail': f'{type(e).__name__}: {e}', 'finalUrl': u}

    done = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        futs = [pool.submit(work, u) for u in todo]
        for fut in as_completed(futs):
            u, res = fut.result()
            cache[u] = res
            done += 1
            if done % 25 == 0:
                print(f'  {done}/{len(todo)}')
                json.dump(cache, open(out_path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump(cache, open(out_path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    ok = sum(1 for u in urls if cache.get(u, {}).get('ok'))
    print(f'fetched ok: {ok}/{len(urls)}')
    bad = [(u, cache.get(u, {}).get('detail', '')) for u in urls if not cache.get(u, {}).get('ok')]
    for u, d in bad[:30]:
        print('  FAIL', u[:90], '|', d[:100])


if __name__ == '__main__':
    main()
