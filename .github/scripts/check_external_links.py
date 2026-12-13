#!/usr/bin/env python3
"""Check every outside link on the published pages (weekly; see external-links.yml).

The site check (check_site.py) covers links between NCI pages. This script follows
the links that leave the site: official records, court dockets, news stories.

  Broken          404 / 410, or the website's name no longer exists. Fails the run.
  Could not check 401 / 403 / 429 / 5xx or a timeout (after one slower retry). Many government and news sites
                  turn away automated checks, so these are listed but do not fail the
                  run. Open them in a browser if the same one appears week after week.

To run it on your own computer, from the repository folder:

    python3 .github/scripts/check_external_links.py
"""
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Links that are not pages to read, or that refuse every automated check.
SKIP_HOSTS = {'nciresearch.org', 'www.nciresearch.org', 'schema.org', 'www.sitemaps.org',
              'fonts.googleapis.com', 'fonts.gstatic.com', 'www.googletagmanager.com',
              'www.linkedin.com', 'linkedin.com', 'x.com', 'twitter.com'}
HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; NCI-link-check/1.0)',
           'Accept': 'text/html,application/pdf,*/*;q=0.8'}
DEAD = {404, 410}
PAUSE = 1.5  # seconds between two requests to the same website, so it does not throttle the check


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('http-equiv') or tag in ('link', 'meta', 'script'):
            return
        for key in ('href', 'src'):
            if (a.get(key) or '').startswith(('http://', 'https://')):
                self.urls.append(a[key].strip())


def collect():
    found = {}
    for name in sorted(os.listdir(ROOT)):
        if not name.endswith('.html'):
            continue
        p = Links()
        with open(os.path.join(ROOT, name), encoding='utf-8') as fh:
            p.feed(fh.read())
        for url in p.urls:
            if urlparse(url).netloc.lower() not in SKIP_HOSTS:
                found.setdefault(url.split('#')[0], set()).add(name)
    return found


def fetch(url, timeout):
    """Return ('ok' | 'broken' | 'unknown', detail)."""
    last = None
    for method in ('HEAD', 'GET'):
        req = urllib.request.Request(url, headers=HEADERS, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return 'ok', str(r.status)
        except urllib.error.HTTPError as e:
            last = e.code
            if method == 'HEAD' and e.code in (400, 403, 404, 405, 406, 429, 500, 501, 503):
                continue  # many servers answer HEAD wrongly; confirm with GET
            break
        except urllib.error.URLError as e:
            if isinstance(e.reason, socket.gaierror):
                return 'broken', 'website name not found'
            return 'unknown', str(e.reason)[:80]
        except Exception as e:  # timeouts, TLS and connection resets
            return 'unknown', type(e).__name__
    return ('broken' if last in DEAD else 'unknown'), f'HTTP {last}'


def check(url):
    result = fetch(url, 25)
    if result[0] == 'unknown' and not result[1].startswith('HTTP 4'):
        time.sleep(PAUSE * 4)  # timeouts and refused connections: one slower retry
        result = fetch(url, 60)
    return result


def check_site(urls):
    """Check one website's links one at a time, pausing between requests."""
    out = {}
    for i, url in enumerate(urls):
        if i:
            time.sleep(PAUSE)
        out[url] = check(url)
    return out


def main():
    links = collect()
    by_site = {}
    for url in links:
        by_site.setdefault(urlparse(url).netloc.lower(), []).append(url)
    results = {}
    # Different websites run side by side; each website sees one request at a time.
    with ThreadPoolExecutor(max_workers=12) as pool:
        for done in pool.map(check_site, by_site.values()):
            results.update(done)
    broken = sorted(u for u, (s, _) in results.items() if s == 'broken')
    unknown = sorted(u for u, (s, _) in results.items() if s == 'unknown')

    lines = [f'## Outside links: {len(links)} checked, {len(broken)} broken, {len(unknown)} could not be checked', '']
    for title, group in (('Broken: fix or replace these', broken),
                         ('Could not check (site refused or timed out)', unknown)):
        if group:
            lines += [f'### {title}', '', '| Link | Result | On pages |', '|---|---|---|']
            lines += [f'| {u} | {results[u][1]} | {", ".join(sorted(links[u]))} |' for u in group]
            lines.append('')
    report = '\n'.join(lines)
    print(report)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as fh:
            fh.write(report + '\n')
    return 1 if broken else 0


if __name__ == '__main__':
    sys.exit(main())
