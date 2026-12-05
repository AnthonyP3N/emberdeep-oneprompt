"""Shared helpers for headless Emberdeep checks (Playwright + Chromium)."""
import os, re, subprocess, sys, json
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
GAME = os.path.join(ROOT, 'game', 'index.html')
URL = 'file://' + GAME


def static_checks():
    out = {}
    files = ['game/index.html', 'game/levels.js', 'levels.json', 'levels.md', 'game-design.md']
    if os.path.exists(os.path.join(ROOT, 'VERIFY.md')):
        files.append('VERIFY.md')
    bad = {}
    for rel in files:
        data = open(os.path.join(ROOT, rel), 'rb').read()
        nonascii = [i for i, b in enumerate(data) if b > 127]
        if data[:3] == b'\xef\xbb\xbf' or nonascii:
            bad[rel] = nonascii[:5]
    out['ascii_bad'] = bad
    html = open(GAME, encoding='ascii').read()
    scripts = re.findall(r'<script>(.*?)</script>', html, re.S)
    tmp = os.path.join(ROOT, 'tools', '_inline.js')
    open(tmp, 'w').write('\n'.join(scripts))
    r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
    out['node_check'] = (r.returncode, r.stderr.strip())
    lines = sum(len(s.splitlines()) for s in scripts)
    out['js_lines'] = lines
    out['math_random'] = len(re.findall(r'Math\.random', html))
    out['starts_doctype'] = html.startswith('<!DOCTYPE html>')
    out['meta_utf8'] = '<meta charset="utf-8">' in html
    return out


class Session:
    def __init__(self, query=''):
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.ctx = self.browser.new_context(viewport={'width': 1000, 'height': 720})
        self.page = self.ctx.new_page()
        self.errors, self.requests = [], []
        self.page.on('console', lambda m: self.errors.append(m.text) if m.type == 'error' else None)
        self.page.on('pageerror', lambda e: self.errors.append('pageerror: ' + str(e)))
        self.page.on('request', lambda r: self.requests.append(r.url))
        self.page.goto(URL + query)
        self.page.wait_for_function('window.GAME_TEST !== undefined')

    def js(self, expr, arg=None):
        return self.page.evaluate(expr, arg)

    def state(self):
        return self.js('GAME_TEST.state()')

    def close(self):
        self.browser.close()
        self.pw.stop()


def network_requests(reqs):
    return [u for u in reqs if not u.startswith('file://') and not u.startswith('data:')]
