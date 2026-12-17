#!/usr/bin/env python3
"""
Web Development with HTML5, JavaScript and Python
=================================================
An interactive course you run in the terminal.

    macOS/Linux: python3 webdev_course.py
    Windows:     python webdev_course.py

Use ``python3 webdev_course.py --terminal`` to skip the graphical interface.
On macOS the terminal interface is used by default; add ``--gui`` to opt in.
The GUI requires a Python installation with working Tk support. Check it with
``python3 -m tkinter``; if that aborts on macOS, use a Python distribution with
its own Tk support (for example, the installer from python.org).

To build a double-clickable macOS app (run these commands on the Mac):
  python3 -m pip install pyinstaller
  python3 -m PyInstaller --clean --noconfirm --windowed \
      --name "Web Development Course" webdev_course.py
Then open ``dist/Web Development Course.app``. The packaged app starts the GUI;
Python 3 must also be installed to run Python exercise checks.

How it works
  * Pick a module, read the tutorial, then work through the tasks.
  * Starter files are created for you in ./webcourse_workspace/
  * Edit them in your own editor, then come back here and press Enter:
    the program checks your work automatically.
  * Progress is saved, so you can quit and resume any time.

Needs only Python 3.8+. Node.js is optional (used to test your JavaScript).
Options:  --workspace PATH   choose where files go
          --reset            wipe saved progress
          --terminal         use the original command-line interface
          --gui              use the graphical interface
"""
from __future__ import annotations

import argparse
import functools
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from html.parser import HTMLParser
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

tk = filedialog = ttk = None

# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


class Problem(Exception):
    """Raised by a checker with a friendly message."""


def read(d: Path, name: str) -> str:
    p = d / name
    if not p.exists():
        raise Problem(f'File not found: {name} (expected in {d})')
    return p.read_text(encoding='utf-8')


def compile_py(d: Path, name: str) -> str:
    code = read(d, name)
    try:
        compile(code, name, 'exec')
    except SyntaxError as e:
        raise Problem(f'{name} has a syntax error on line {e.lineno}: {e.msg}')
    return code


def run_py(d: Path, name: str, timeout: int = 10, env=None):
    executable = sys.executable
    if sys.platform == 'darwin' and getattr(sys, 'frozen', False):
        candidates = [
            os.environ.get('WEBCOURSE_PYTHON'),
            '/Library/Frameworks/Python.framework/Versions/Current/bin/python3',
            '/opt/homebrew/bin/python3',
            '/usr/local/bin/python3',
            shutil.which('python3'),
            '/usr/bin/python3',
        ]
        executable = next(
            (path for path in candidates if path and Path(path).is_file()), None)
        if executable is None:
            raise Problem('Python 3 is required to run Python exercise checks. '
                          'Install Python 3 or set WEBCOURSE_PYTHON to its path.')
    return subprocess.run([executable, name], cwd=d, capture_output=True,
                          text=True, timeout=timeout, env=env)


VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
        'meta', 'source', 'track', 'wbr'}


class Page(HTMLParser):
    """Tiny HTML inspector built on the standard library."""

    def __init__(self, html: str):
        super().__init__()
        self.elements = []      # (tag, attrs, ancestors)
        self.stack = []
        self.text = []
        self.doctype = False
        self.feed(html)

    def handle_decl(self, decl):
        if decl.lower().replace(' ', '') == 'doctypehtml':
            self.doctype = True

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs), tuple(self.stack)))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack:
                if self.stack.pop() == tag:
                    break

    def handle_data(self, data):
        self.text.append(data)

    def find(self, tag):
        return [a for t, a, _ in self.elements if t == tag]

    def count(self, tag):
        return len(self.find(tag))

    def by_id(self, ident):
        return any(a.get('id') == ident for _, a, _ in self.elements)

    def full_text(self):
        return ' '.join(self.text)


def parse_html(d: Path, name: str) -> Page:
    return Page(read(d, name))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


# --------------------------------------------------------------------------
# Checkers: each returns a list of problems (empty list = pass)
# --------------------------------------------------------------------------


def check_hello(d):
    if 'Hello, web!' not in read(d, 'index.html'):
        return ['index.html must contain the text: Hello, web!']
    return []


def check_serve(d):
    code = compile_py(d, 'serve.py')
    out = []
    if 'http.server' not in code:
        out.append('serve.py should use the http.server module.')
    if 'sys.argv' not in code:
        out.append('serve.py should read the port from sys.argv.')
    return out


def check_profile(d):
    pg = parse_html(d, 'profile.html')
    out = []
    if not pg.doctype:
        out.append('Start the file with <!DOCTYPE html>.')
    if not any(a.get('lang') for a in pg.find('html')):
        out.append("Add a lang attribute: <html lang='en'>.")
    if not any(a.get('charset') for a in pg.find('meta')):
        out.append("Add <meta charset='utf-8'> in the head.")
    if not pg.count('title'):
        out.append('Add a <title> element.')
    for tag in ('header', 'nav', 'main', 'footer'):
        if not pg.count(tag):
            out.append(f'Missing semantic element: <{tag}>.')
    if pg.count('article') < 2:
        out.append('Use at least two <article> elements inside <main>.')
    if pg.count('h1') != 1:
        out.append('Use exactly one <h1> on the page.')
    if any('alt' not in a for a in pg.find('img')):
        out.append('Every <img> needs an alt attribute.')
    if not (pg.count('ul') or pg.count('ol')):
        out.append('Add a list (<ul> or <ol>) of your skills.')
    if not pg.count('table'):
        out.append('Add a <table> of projects.')
    return out


def check_build(d):
    compile_py(d, 'build.py')
    res = run_py(d, 'build.py')
    if res.returncode != 0:
        return [f'build.py crashed:\n{res.stderr.strip()[-400:]}']
    pg = parse_html(d, 'projects.html')
    rows = sum(1 for t, _, anc in pg.elements if t == 'tr' and 'tbody' in anc)
    if rows < 3:
        return [f'projects.html should have at least 3 <tr> rows inside '
                f'<tbody> (found {rows}).']
    return []


def check_form(d):
    pg = parse_html(d, 'form.html')
    out = []
    if not pg.count('form'):
        out.append('Add a <form>.')
    fields = [a for a in pg.find('input')
              if a.get('type', 'text') not in ('submit', 'button', 'hidden')]
    nfields = len(fields) + pg.count('select') + pg.count('textarea')
    if nfields < 5:
        out.append(f'Need at least 5 fields (found {nfields}).')
    types = {a.get('type', 'text') for a in fields}
    if len(types) < 3:
        out.append(f'Use at least 3 different input types (found {sorted(types)}).')
    if pg.count('label') < min(nfields, 5):
        out.append('Give each field a <label for=...>.')
    allattrs = [a for _, a, _ in pg.elements]
    if not any('required' in a for a in allattrs):
        out.append('Use the required attribute somewhere.')
    if not any(k in a for a in allattrs for k in ('pattern', 'min', 'max')):
        out.append('Use pattern, min or max for validation.')
    if not pg.count('button') and not any(a.get('type') == 'submit' for a in pg.find('input')):
        out.append('Add a submit button.')
    return out


def check_css(d):
    css = read(d, 'style.css')
    out = []
    if 'grid' not in css:
        out.append('Use CSS grid (display: grid).')
    if '@media' not in css:
        out.append('Add a responsive @media query.')
    if 'var(' not in css:
        out.append('Use at least one CSS variable (var(--name)).')
    return out


def check_receive(d):
    code = compile_py(d, 'receive.py')
    out = []
    if 'do_POST' not in code:
        out.append('Define a do_POST method.')
    if 'parse_qs' not in code:
        out.append('Parse the body with urllib.parse.parse_qs.')
    return out


def load_module(d: Path, name: str):
    compile_py(d, name)
    spec = importlib.util.spec_from_file_location(name[:-3], d / name)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_py_funcs(d):
    m = load_module(d, 'functions.py')
    out = []
    for fn in ('is_palindrome', 'fizz_buzz', 'word_count'):
        if not hasattr(m, fn):
            out.append(f'Missing function: {fn}')
    if out:
        return out
    if m.is_palindrome('A man, a plan, a canal: Panama') is not True:
        out.append("is_palindrome should ignore case/punctuation: "
                   "'A man, a plan, a canal: Panama' -> True")
    if m.is_palindrome('hello') is not False:
        out.append("is_palindrome('hello') should be False")
    fb = m.fizz_buzz(15)
    ok = (isinstance(fb, list) and len(fb) == 15 and str(fb[0]) == '1'
          and fb[2] == 'Fizz' and fb[4] == 'Buzz' and fb[14] == 'FizzBuzz')
    if not ok:
        out.append('fizz_buzz(15) should RETURN a list of 15 items: '
                   "'1', '2', 'Fizz', ... 'FizzBuzz'")
    if m.word_count('the cat the dog') != {'the': 2, 'cat': 1, 'dog': 1}:
        out.append("word_count('the cat the dog') should be {'the': 2, 'cat': 1, 'dog': 1}")
    return out


JS_TESTS = r'''
;const assert = require('assert');
assert.strictEqual(isPalindrome('A man, a plan, a canal: Panama'), true);
assert.strictEqual(isPalindrome('hello'), false);
const fb = fizzBuzz(15);
assert.ok(Array.isArray(fb) && fb.length === 15, 'fizzBuzz must return an array of 15');
assert.strictEqual(String(fb[0]), '1');
assert.strictEqual(fb[2], 'Fizz');
assert.strictEqual(fb[4], 'Buzz');
assert.strictEqual(fb[14], 'FizzBuzz');
assert.deepStrictEqual(wordCount('the cat the dog'), {the: 2, cat: 1, dog: 1});
console.log('ok');
'''


def check_js_funcs(d):
    code = read(d, 'app.js')
    if not shutil.which('node'):
        raise Problem('Node.js was not found, so the JavaScript cannot be '
                      'run automatically. Install it from nodejs.org, or type '
                      "'s' to skip this task.")
    fd, tmp = tempfile.mkstemp(suffix='.js', dir=d)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(code + '\n' + JS_TESTS)
        res = subprocess.run(['node', tmp], capture_output=True, text=True, timeout=10)
    finally:
        os.remove(tmp)
    if res.returncode != 0:
        msg = (res.stderr or res.stdout).strip().splitlines()
        return ['Your JavaScript failed:\n  ' + '\n  '.join(msg[:6])]
    return []


def script_text(d, pg_name):
    """HTML plus the contents of any local <script src> files."""
    html = read(d, pg_name)
    pg = Page(html)
    for a in pg.find('script'):
        src = a.get('src')
        if src and not src.startswith(('http:', 'https:', '//')):
            f = d / src
            if f.exists():
                html += '\n' + f.read_text(encoding='utf-8')
    return pg, html


def check_todo(d):
    pg, allsrc = script_text(d, 'todo.html')
    out = []
    for ident in ('task', 'add', 'list'):
        if not pg.by_id(ident):
            out.append(f"Missing element with id='{ident}'.")
    for needle in ('addEventListener', 'createElement', 'textContent'):
        if needle not in allsrc:
            out.append(f'Your script should use {needle}.')
    if 'innerHTML' in allsrc:
        out.append('Avoid innerHTML with user text. Use textContent instead.')
    if 'remove(' not in allsrc:
        out.append('Add a way to delete tasks (e.g. element.remove()).')
    return out


def check_dom_test(d):
    code = compile_py(d, 'test_dom.py')
    out = []
    if 'def test_' not in code:
        out.append('Write at least one function named test_...')
    if 'HTMLParser' not in code and 'bs4' not in code:
        out.append('Use html.parser.HTMLParser (or bs4) to inspect todo.html.')
    return out


def check_fetch_page(d):
    pg, allsrc = script_text(d, 'fetch.html')
    out = []
    for needle in ('fetch(', 'async', 'await', '.ok', 'catch'):
        if needle not in allsrc:
            out.append(f'Your page should use: {needle}')
    if 'loading' not in allsrc.lower():
        out.append("Show a 'Loading...' message while waiting.")
    return out


def check_fetch_py(d):
    code = compile_py(d, 'fetch_demo.py')
    out = []
    if 'urllib' not in code and 'requests' not in code:
        out.append('Use urllib.request (or requests) to fetch the API.')
    if 'json' not in code:
        out.append('Parse the response with the json module.')
    return out


def http(method, url, body=None):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode()
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            raw, status = r.read(), r.status
    except urllib.error.HTTPError as e:
        raw, status = e.read(), e.code
    try:
        return status, json.loads(raw or b'null')
    except ValueError:
        return status, None


def check_api(d):
    compile_py(d, 'api.py')
    port = free_port()
    env = dict(os.environ, PORT=str(port))
    proc = subprocess.Popen([sys.executable, 'api.py'], cwd=d, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    base = f'http://127.0.0.1:{port}/api/tasks'
    try:
        for _ in range(50):
            if proc.poll() is not None:
                raise Problem('api.py exited immediately:\n' + (proc.stderr.read() or '')[-400:])
            try:
                socket.create_connection(('127.0.0.1', port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise Problem('Server did not start. Does api.py read PORT from the environment?')
        out = []
        st, data = http('GET', base)
        if st != 200 or not isinstance(data, list):
            out.append(f'GET /api/tasks should return 200 and a JSON list (got {st}).')
        st, _ = http('POST', base, {'title': '   '})
        if st != 400:
            out.append(f'POST with an empty title should return 400 (got {st}).')
        st, task = http('POST', base, {'title': 'Learn HTTP'})
        if st != 201 or not isinstance(task, dict) or task.get('title') != 'Learn HTTP' or 'id' not in task:
            out.append(f'POST with a valid title should return 201 and the task '
                       f'with an id (got {st}: {task}).')
            return out
        st, data = http('GET', base)
        if not any(isinstance(t, dict) and t.get('id') == task['id'] for t in (data or [])):
            out.append('The created task should appear in GET /api/tasks.')
        st, _ = http('DELETE', f"{base}/{task['id']}")
        if st != 200:
            out.append(f'DELETE /api/tasks/<id> should return 200 (got {st}).')
        st, _ = http('DELETE', f"{base}/{task['id']}")
        if st != 404:
            out.append(f'Deleting a missing task should return 404 (got {st}).')
        return out
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()


def check_tests(d):
    code = compile_py(d, 'test_api.py')
    n = code.count('def test_')
    if n < 6:
        return [f'Write at least 6 test functions (found {n}).']
    if 'api' not in code.lower().replace('test_api', ''):
        return ['Your tests should exercise your API (e.g. urllib calls to /api/tasks).']
    return []


def check_escape(d):
    m = load_module(d, 'safety.py')
    if not hasattr(m, 'escape_html'):
        return ['Define a function escape_html(text).']
    r = m.escape_html('<script>alert(1)</script>')
    out = []
    if '<' in r or '>' in r:
        out.append('escape_html must remove raw < and > characters.')
    if 'script' not in r:
        out.append('Escape the text, do not delete it: the word script should remain.')
    if m.escape_html('Tom & Jerry') != 'Tom &amp; Jerry':
        out.append("& must become &amp; (escape it first!).")
    if '"' in m.escape_html('say "hi"'):
        out.append('Double quotes should become &quot;.')
    return out


def check_readme(d):
    txt = read(d, 'README.md')
    out = []
    if len(txt) < 300:
        out.append('README.md is too short. Describe the project, installation and how to run it (300+ characters).')
    low = txt.lower()
    for word in ('install', 'run'):
        if word not in low:
            out.append(f"README.md should explain how to {word}.")
    if not (d / 'requirements.txt').exists():
        out.append('Create requirements.txt (try: pip freeze > requirements.txt).')
    return out


# --------------------------------------------------------------------------
# Starter files
# --------------------------------------------------------------------------

S_SERVE = '''\
import sys
# TODO: read the port from sys.argv (default 8000) and start an HTTPServer
# using http.server.SimpleHTTPRequestHandler.
'''

S_PROFILE = '''\
<!-- TODO: build a semantic profile page.
     Need: doctype, lang, charset, title, one h1, header, nav, main with
     two articles, an img with alt, a skills list, a projects table, footer. -->
'''

S_BUILD = '''\
projects = [
    {'name': 'Todo app', 'year': 2026, 'desc': 'My first full-stack app'},
    # TODO: add at least two more projects
]

# TODO: build <tr> rows from the list and write projects.html containing
# <table><tbody> ...rows... </tbody></table>
'''

S_FORM = '''\
<!-- TODO: a sign-up form with 5+ fields of 3+ different types.
     Use <label for>, required, and pattern/min/max. -->
'''

S_CSS = '''\
/* TODO: a CSS variable, a grid layout, and a responsive @media query */
'''

S_RECEIVE = '''\
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

class Handler(BaseHTTPRequestHandler):
    pass  # TODO: add do_POST that reads the form body, prints it, replies 'Thanks!'

# HTTPServer(('', 8000), Handler).serve_forever()
'''

S_FUNCTIONS = '''\
def is_palindrome(text):
    pass

def fizz_buzz(n):
    """Return a list of n strings: '1', '2', 'Fizz', '4', 'Buzz', ..."""
    pass

def word_count(text):
    """Return a dict mapping each word to how many times it appears."""
    pass
'''

S_APPJS = '''\
// Translate your Python functions into JavaScript.
function isPalindrome(text) {
}

function fizzBuzz(n) {
  // return an array of n items
}

function wordCount(text) {
  // return a plain object like { the: 2, cat: 1 }
}
'''

S_TODO = '''\
<!DOCTYPE html>
<html lang='en'>
<head><meta charset='utf-8'><title>Todo</title></head>
<body>
  <input id='task' placeholder='New task'>
  <button id='add'>Add</button>
  <ul id='list'></ul>
  <script>
    // TODO: add tasks (createElement + textContent), toggle on click,
    // and give every task a delete button (use remove()).
  </script>
</body>
</html>
'''

S_TEST_DOM = '''\
from html.parser import HTMLParser

# TODO: write test_todo_page_has_required_elements() that parses todo.html
# and asserts the ids task, add and list exist.
'''

S_FETCH = '''\
<!DOCTYPE html>
<html lang='en'>
<head><meta charset='utf-8'><title>Fetch demo</title></head>
<body>
  <div id='out'></div>
  <script>
    // TODO: async function that shows 'Loading...', fetches
    // https://jsonplaceholder.typicode.com/users, checks response.ok,
    // renders names, and shows an error message in a catch block.
  </script>
</body>
</html>
'''

S_FETCH_PY = '''\
import json
import urllib.request

# TODO: fetch https://jsonplaceholder.typicode.com/users, parse the JSON
# and print the first three names.
'''

S_API = '''\
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

tasks = []
next_id = 1


class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get('Content-Length', 0))
        try:
            return json.loads(self.rfile.read(length) or b'null')
        except ValueError:
            return None

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/api/tasks':
            self.send_json(tasks)
        else:
            self.send_json({'error': 'not found'}, 404)

    def do_POST(self):
        # TODO: read JSON, reject a missing/blank title with 400,
        # otherwise add {'id', 'title', 'done': False} and return it with 201.
        self.send_json({'error': 'not implemented'}, 501)

    def do_DELETE(self):
        # TODO: path looks like /api/tasks/3. Remove that task and return 200,
        # or return 404 if it does not exist.
        self.send_json({'error': 'not implemented'}, 501)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8001))
    print(f'API running on http://127.0.0.1:{port}/api/tasks')
    HTTPServer(('127.0.0.1', port), Handler).serve_forever()
'''

S_TEST_API = '''\
import unittest
import urllib.request

# TODO: write 6+ tests named test_... for your API: create, list, delete,
# empty title, missing id, and response is JSON.
# Tip: start api.py on a port in setUpClass using subprocess.
'''

S_SAFETY = '''\
def escape_html(text):
    """Make text safe to place inside HTML. Escape & first, then < > and quotes."""
    return text
'''

S_README = '''\
# My Project

TODO: describe the project, how to install it and how to run it.
'''

# --------------------------------------------------------------------------
# Course content
# --------------------------------------------------------------------------

MODULES = [
    {
        'title': 'Setup',
        'lesson': r'''
Create a project folder and a virtual environment (optional but good practice):

    python -m venv .venv
    source .venv/bin/activate        (Windows: .venv\Scripts\activate)

Python ships with a small web server. From any folder containing index.html:

    python -m http.server 8000

then open http://localhost:8000. Inside this program you can press 'p' on any
task to start a preview server for your workspace folder.

Why serve over http:// instead of opening the file directly (file://)?
Browsers restrict features such as fetch() on file:// pages, and real
websites are always served by a server.

Open your browser DevTools (F12). Find the Elements, Console and Network tabs.
You will use them all course.
''',
        'tasks': [
            {'title': "Create index.html saying 'Hello, web!'",
             'text': "Create index.html in the module folder containing the text: Hello, web!\nThen press 'p' to preview it in your browser.",
             'files': {'index.html': ''}, 'check': check_hello,
             'hint': "<!DOCTYPE html><html><body><h1>Hello, web!</h1></body></html>"},
            {'title': 'Write your own server script',
             'text': "Write serve.py that starts a static file server on a port\ngiven as a command-line argument (default 8000).",
             'files': {'serve.py': S_SERVE}, 'check': check_serve,
             'hint': "port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000\n"
                     "HTTPServer(('', port), SimpleHTTPRequestHandler).serve_forever()"},
        ],
    },
    {
        'title': 'HTML5 structure and semantics',
        'lesson': r'''
HTML describes the MEANING and structure of content. A minimal page:

    <!DOCTYPE html>
    <html lang='en'>
    <head>
      <meta charset='utf-8'>
      <meta name='viewport' content='width=device-width, initial-scale=1'>
      <title>My First Page</title>
    </head>
    <body>
      <header><h1>My Site</h1><nav><a href='#about'>About</a></nav></header>
      <main>
        <article>
          <h2>Latest post</h2>
          <p>Some <em>emphasised</em> and <strong>important</strong> text.</p>
          <img src='cat.jpg' alt='A grey cat asleep on a sofa'>
        </article>
      </main>
      <footer><small>&copy; 2026</small></footer>
    </body>
    </html>

Key ideas
  * Semantic elements (header, nav, main, article, section, footer) help
    accessibility and search engines.
  * Every image needs alt text.
  * Headings h1..h6 form an outline. Use ONE h1 per page.
  * Lists: ul, ol, li. Tables: table, thead, tbody, tr, th, td.

Python can generate HTML from data:

    rows = ''.join(f"<tr><td>{p['name']}</td></tr>" for p in projects)
''',
        'tasks': [
            {'title': 'Build a semantic profile page',
             'text': 'Fill in profile.html: header, nav, main with two articles,\nan image with alt, a skills list, a projects table, and a footer.',
             'files': {'profile.html': S_PROFILE}, 'check': check_profile,
             'hint': "Put <h1> inside <header>. Put two <article> blocks inside <main>.\nA table needs <table><thead>..</thead><tbody>..</tbody></table>."},
            {'title': 'Generate HTML with Python',
             'text': 'Complete build.py so running it writes projects.html with a table\nwhose <tbody> has one row per project (at least 3 projects).',
             'files': {'build.py': S_BUILD}, 'check': check_build,
             'hint': "rows = ''.join(f\"<tr><td>{p['name']}</td><td>{p['year']}</td><td>{p['desc']}</td></tr>\" for p in projects)\n"
                     "Path('projects.html').write_text(f'<table><tbody>{rows}</tbody></table>', encoding='utf-8')"},
        ],
    },
    {
        'title': 'Forms, media and basic CSS',
        'lesson': r'''
Forms collect input. HTML5 adds many input types and built-in validation:

    <form action='/signup' method='post'>
      <label for='email'>Email</label>
      <input id='email' name='email' type='email' required>
      <label for='age'>Age</label>
      <input id='age' name='age' type='number' min='13' max='120'>
      <select id='plan' name='plan'>
        <option value='free'>Free</option>
        <option value='pro'>Pro</option>
      </select>
      <button type='submit'>Sign up</button>
    </form>

Other HTML5 features: <audio controls>, <video controls>, <canvas>,
<details>/<summary>.

CSS controls appearance:

    :root { --accent: #2563eb; }
    header { background: var(--accent); color: white; padding: 1rem; }
    .grid { display: grid; gap: 1rem;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
    @media (max-width: 600px) { header { text-align: center; } }

Remember: client-side validation is a CONVENIENCE, never a security measure.
Anyone can bypass it, so the server must validate too (Module 6).

A Python handler for form posts uses parse_qs:

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            n = int(self.headers['Content-Length'])
            data = parse_qs(self.rfile.read(n).decode())
''',
        'tasks': [
            {'title': 'Build a validated sign-up form',
             'text': 'In form.html build a form with 5+ fields of 3+ input types.\nUse labels, required, and pattern/min/max.',
             'files': {'form.html': S_FORM}, 'check': check_form,
             'hint': "Types to mix: text, email, number, password, date, checkbox, select."},
            {'title': 'Style it: variable, grid, media query',
             'text': 'Write style.css using a CSS variable, display:grid and an @media query.',
             'files': {'style.css': S_CSS}, 'check': check_css,
             'hint': ':root { --accent: #2563eb; }  .cards { display: grid; }  @media (max-width: 600px) { ... }'},
            {'title': 'Receive form posts in Python',
             'text': 'In receive.py add a do_POST handler that parses the form body with\nparse_qs, prints it, and replies Thanks!',
             'files': {'receive.py': S_RECEIVE}, 'check': check_receive,
             'hint': "Handler body: read Content-Length bytes, parse_qs(decoded), then\nsend_response(200); end_headers(); wfile.write(b'Thanks!')"},
        ],
    },
    {
        'title': 'JavaScript fundamentals',
        'lesson': r'''
JavaScript runs in the browser (and in Node.js). Add it to a page with:

    <script src='app.js' defer></script>

Python -> JavaScript cheat sheet

    x = 5                        let x = 5;  /  const x = 5;
    def add(a, b): return a+b    function add(a, b) { return a + b; }
    lambda a: a * 2              a => a * 2
    list, dict                   Array, Object
    for item in items:           for (const item of items) { }
    f'Hi {name}'                 `Hi ${name}`
    None                         null / undefined
    ==  (value equality)         ===  (use this, not ==)

Array methods you will use constantly:

    const nums = [1, 2, 3, 4, 5];
    nums.map(n => n * 2);                    // [2, 4, 6, 8, 10]
    nums.filter(n => n % 2 === 0);           // [2, 4]
    nums.reduce((sum, n) => sum + n, 0);     // 15

    const { name, langs } = { name: 'Ada', langs: ['Python', 'JS'] };

let can be reassigned; const cannot. Prefer const.
''',
        'tasks': [
            {'title': 'Python first: three functions',
             'text': 'Complete functions.py. Functions must RETURN values, not print them.',
             'files': {'functions.py': S_FUNCTIONS}, 'check': check_py_funcs,
             'hint': "is_palindrome: keep only letters/digits with str.isalnum(), lowercase, compare to reversed.\n"
                     "fizz_buzz: if i % 15 == 0 -> 'FizzBuzz', elif % 3 -> 'Fizz', elif % 5 -> 'Buzz', else str(i).\n"
                     "word_count: loop over text.lower().split() and count in a dict."},
            {'title': 'Now translate them to JavaScript',
             'text': 'Complete app.js with the same three functions (requires Node.js to auto-check).\nwordCount returns a plain object.',
             'files': {'app.js': S_APPJS}, 'check': check_js_funcs,
             'hint': "isPalindrome: const s = text.toLowerCase().replace(/[^a-z0-9]/g, ''); return s === [...s].reverse().join('');\n"
                     "wordCount: for (const w of text.toLowerCase().split(/\\s+/)) counts[w] = (counts[w] || 0) + 1;"},
        ],
    },
    {
        'title': 'The DOM and events',
        'lesson': r'''
The DOM is the browser's live tree of your page. JavaScript reads and edits it.

    const input = document.querySelector('#task');
    const list  = document.querySelector('#list');

    document.querySelector('#add').addEventListener('click', () => {
      const text = input.value.trim();
      if (!text) return;
      const li = document.createElement('li');
      li.textContent = text;
      li.addEventListener('click', () => li.classList.toggle('done'));
      list.append(li);
      input.value = '';
    });

Key ideas
  * Select with querySelector / querySelectorAll.
  * Use textContent (NOT innerHTML) for user text. innerHTML parses HTML,
    which lets attackers inject scripts (XSS).
  * Event delegation: one listener on the parent, check event.target:
        list.addEventListener('click', e => {
          if (e.target.matches('button.delete')) e.target.parentElement.remove();
        });
  * Forms: form.addEventListener('submit', e => { e.preventDefault(); ... });
''',
        'tasks': [
            {'title': 'Build the to-do list',
             'text': 'Finish todo.html: add tasks, toggle done on click, and a delete\nbutton on each task. Use textContent, not innerHTML.',
             'files': {'todo.html': S_TODO}, 'check': check_todo,
             'hint': "Create a <button>, set button.textContent = 'x', and in its click handler call li.remove()."},
            {'title': 'Test your HTML with Python',
             'text': 'In test_dom.py write a test that parses todo.html with\nhtml.parser.HTMLParser and asserts the ids task, add and list exist.',
             'files': {'test_dom.py': S_TEST_DOM}, 'check': check_dom_test,
             'hint': "Subclass HTMLParser, collect dict(attrs).get('id') in handle_starttag."},
        ],
    },
    {
        'title': 'Asynchronous JavaScript and fetch',
        'lesson': r'''
Browsers never freeze while waiting for the network. Promises and async/await
handle this (similar to Python's asyncio).

    async function loadUsers() {
      out.textContent = 'Loading...';
      try {
        const response = await fetch('https://jsonplaceholder.typicode.com/users');
        if (!response.ok) throw new Error('HTTP ' + response.status);
        const users = await response.json();
        out.textContent = users.map(u => u.name).join(', ');
      } catch (err) {
        out.textContent = 'Failed: ' + err.message;
      }
    }

fetch only rejects on network failure. A 404 or 500 still "succeeds", so
ALWAYS check response.ok.

Sending JSON:

    await fetch('/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: 'Learn fetch' }),
    });

Also learn: setTimeout, Promise.all for parallel requests, and use the
Network tab to watch every request.

The same call in Python (standard library):

    with urllib.request.urlopen(url) as r:
        users = json.load(r)
''',
        'tasks': [
            {'title': 'Fetch and render in the browser',
             'text': "Finish fetch.html. Show 'Loading...', fetch the users API,\ncheck response.ok, render names, and handle errors with try/catch.",
             'files': {'fetch.html': S_FETCH}, 'check': check_fetch_page,
             'hint': "out.textContent = 'Loading...'; then after await response.json() replace it."},
            {'title': 'Same request in Python',
             'text': 'Finish fetch_demo.py: fetch the same URL with urllib and print three names.\nRun it yourself: python fetch_demo.py',
             'files': {'fetch_demo.py': S_FETCH_PY}, 'check': check_fetch_py,
             'hint': "with urllib.request.urlopen(URL) as r: users = json.load(r)\nfor u in users[:3]: print(u['name'])"},
        ],
    },
    {
        'title': 'A Python backend: your own JSON API',
        'lesson': r'''
A web server receives HTTP requests and returns responses. HTTP basics:

    GET     read             200 OK
    POST    create           201 Created
    PUT/PATCH update         400 Bad request (client error)
    DELETE  remove           404 Not found
                             500 Server error

This module uses only the standard library (http.server) so nothing needs
installing. The skeleton in api.py already handles GET and JSON responses.

Pattern for POST:

    def do_POST(self):
        data = self.read_json()
        if not isinstance(data, dict) or not str(data.get('title', '')).strip():
            return self.send_json({'error': 'title is required'}, 400)
        ...create the task...
        self.send_json(task, 201)

Pattern for DELETE /api/tasks/3:

    task_id = int(self.path.rsplit('/', 1)[1])

Later you may switch to Flask, which does the routing for you:

    @app.post('/api/tasks')
    def add_task(): ...

Your front end then talks to the API with fetch (Module 5).
''',
        'tasks': [
            {'title': 'Implement POST and DELETE',
             'text': "Finish api.py. This program will start your server on a free port and\nsend real HTTP requests to test it: list, bad POST (400), good POST (201),\nDELETE (200), second DELETE (404).",
             'files': {'api.py': S_API}, 'check': check_api,
             'hint': "Use global next_id. Create {'id': next_id, 'title': title, 'done': False}, append, next_id += 1.\n"
                     "For DELETE find the task with next((t for t in tasks if t['id'] == tid), None)."},
        ],
    },
    {
        'title': 'Testing, security and quality',
        'lesson': r'''
Automated tests catch bugs before users do. With unittest:

    class ApiTests(unittest.TestCase):
        def test_create_task(self):
            ...
            self.assertEqual(status, 201)

Security essentials
  * NEVER trust input. Validate on the server even if the browser validates.
  * XSS: escape output (Jinja2 does by default; in JS use textContent).
        & -> &amp;   < -> &lt;   > -> &gt;   " -> &quot;
    Escape & FIRST, otherwise you double-escape.
  * SQL injection: always use parameterised queries:
        cur.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
  * Secrets (API keys, passwords) live in environment variables, never in
    front-end code or git.

Quality habits: validate your HTML, try keyboard-only navigation, test on a
narrow window, and run Lighthouse in Chrome DevTools.
''',
        'tasks': [
            {'title': 'Write six tests for your API',
             'text': 'In test_api.py write at least 6 test_ functions covering create, list,\ndelete, empty title, missing id, JSON response.\nRun with: python -m unittest test_api',
             'files': {'test_api.py': S_TEST_API}, 'check': check_tests,
             'hint': "Copy api.py into this folder, start it in setUpClass with subprocess.Popen and a PORT env var."},
            {'title': 'Write an HTML escaper',
             'text': 'Implement escape_html in safety.py (&, <, >, and double quote).',
             'files': {'safety.py': S_SAFETY}, 'check': check_escape,
             'hint': "text.replace('&', '&amp;').replace('<', '&lt;') ... (order matters)."},
        ],
    },
    {
        'title': 'Deployment and documentation',
        'lesson': r'''
To put an app online you need a production server and a host.

    pip install gunicorn            (for Flask apps)
    pip freeze > requirements.txt
    gunicorn app:app

Beginner-friendly hosts include Render, Railway, Fly.io and PythonAnywhere.
Check each one's current free-tier terms. Static front-end-only projects can
go on GitHub Pages or Netlify.

Before deploying: set debug=False, read secrets from os.environ, and write a
README that a stranger could follow: what the project is, how to install it,
how to run it.

Where next: deeper CSS (Flexbox, Grid), a front-end framework (React, Vue,
Svelte), Flask or FastAPI, accessibility (WCAG), and performance.
''',
        'tasks': [
            {'title': 'Write README.md and requirements.txt',
             'text': 'Fill in README.md (project, install, run: 300+ characters) and create\nrequirements.txt (an empty file is fine if you have no dependencies).',
             'files': {'README.md': S_README, 'requirements.txt': ''}, 'check': check_readme,
             'hint': 'Headings: # Title, ## Install, ## Run, ## Tests.'},
        ],
    },
]

CAPSTONE = {
    'title': 'Capstone: Notes and Tasks app',
    'lesson': r'''
Build a complete full-stack app that combines everything.

Requirements
  1. Semantic, accessible HTML5 with a responsive layout.
  2. A JavaScript front end that loads, adds, edits, completes and deletes
     items without page reloads.
  3. A JSON API (your api.py, or Flask) with input validation and correct
     status codes.
  4. SQLite persistence (Python's built-in sqlite3 module).
  5. A filter or search feature.
  6. At least eight automated tests, all passing.
  7. A README and a live deployment.

Stretch ideas: user accounts, due dates, drag-and-drop ordering, CSV export.

Marking rubric (100 points)
  HTML structure and accessibility ........ 15
  CSS and responsiveness .................. 10
  JavaScript functionality ................ 25
  API design and validation ............... 20
  Tests ................................... 15
  Security (escaping, parameterised SQL) .. 10
  README and deployment ................... 5
''',
    'items': [
        'Semantic, accessible, responsive HTML5',
        'JavaScript front end (add/edit/complete/delete without reload)',
        'JSON API with validation and correct status codes',
        'SQLite persistence',
        'Filter or search feature',
        '8+ passing tests',
        'README written and app deployed',
    ],
}

# --------------------------------------------------------------------------
# Program
# --------------------------------------------------------------------------

LINE = '=' * 64
_server = {'httpd': None, 'root': None, 'page': None}


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise SystemExit(0)


def say(text: str = ''):
    print(textwrap.dedent(text).strip('\n') if text else '')


def load_tkinter():
    global tk, filedialog, ttk
    try:
        import tkinter as tk_module
        from tkinter import filedialog as filedialog_module
        from tkinter import ttk as ttk_module
    except ImportError:
        return False
    tk, filedialog = tk_module, filedialog_module
    ttk = ttk_module
    return True


class Progress:
    def __init__(self, path: Path):
        self.path = path
        self.data = {'done': [], 'skipped': [], 'capstone': []}
        if path.exists():
            try:
                self.data.update(json.loads(path.read_text()))
            except ValueError:
                pass

    def save(self):
        self.path.write_text(json.dumps(self.data, indent=2))

    def is_done(self, key):
        return key in self.data['done']

    def mark(self, key):
        if key not in self.data['done']:
            self.data['done'].append(key)
        self.save()

    def skip(self, key):
        if key not in self.data['skipped']:
            self.data['skipped'].append(key)
        self.save()


def choose_preview_page(folder: Path, task=None) -> str:
    if task:
        for name in task['files']:
            if name.lower().endswith('.html'):
                page = folder / name
                if page.exists():
                    return name

    preferred = ('index.html', 'profile.html', 'form.html', 'projects.html',
                 'todo.html', 'fetch.html')
    for name in preferred:
        if (folder / name).exists():
            return name
    return ''


def start_preview(root: Path, page: str = ''):
    root = root.resolve()
    page = page.lstrip('/\\')
    if _server['httpd'] and _server['root'] == root and _server['page'] == page:
        url = f"http://localhost:{_server['port']}/{page}"
        print(f"Preview already running: {url}")
        webbrowser.open(url)
        return

    if _server['httpd']:
        _server['httpd'].shutdown()
        _server['httpd'].server_close()
        _server.update(httpd=None)

    if not root.exists():
        print(f'Preview folder not found: {root}')
        return
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(root))
    handler.log_message = lambda *a, **k: None  # silence request logs
    port = 8000
    httpd = None
    for p in range(8000, 8020):
        try:
            httpd = HTTPServer(('127.0.0.1', p), handler)
            port = p
            break
        except OSError:
            continue
    if not httpd:
        print('Could not find a free port for the preview server.')
        return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    _server.update(httpd=httpd, port=port, root=root, page=page)
    url = f'http://localhost:{port}/{page}'
    print(f'Preview server running: {url}  (serving {root})')
    webbrowser.open(url)


def run_check(task, folder: Path):
    try:
        problems = task['check'](folder)
    except Problem as e:
        problems = [str(e)]
    except subprocess.TimeoutExpired:
        problems = ['Your program took too long to run (infinite loop?).']
    except Exception as e:  # student code can raise anything
        problems = [f'Running your code raised {type(e).__name__}: {e}']
    return problems


def do_task(mi, ti, mod, task, folder: Path, prog: Progress, root: Path):
    key = f'{mi}.{ti}'
    for name, content in task['files'].items():
        f = folder / name
        if not f.exists():
            f.write_text(content, encoding='utf-8')
    print('\n' + LINE)
    print(f"Task {mi}.{ti}: {task['title']}" + ('   [DONE]' if prog.is_done(key) else ''))
    print(LINE)
    print(task['text'])
    print(f'\nFiles are in: {folder}')
    while True:
        cmd = ask('\n[Enter] check my work   [t] submit to tests   [h] hint   '
                  '[p] preview   [s] skip   [b] back > ').lower()
        if cmd in ('', 't'):
            problems = run_check(task, folder)
            if not problems:
                prog.mark(key)
                print('\nPASSED! Nice work.')
                return True
            print('\nNot quite yet:')
            for p in problems:
                print('  - ' + p.replace('\n', '\n    '))
        elif cmd == 'h':
            print('\nHint:\n' + textwrap.indent(task['hint'], '  '))
        elif cmd == 'p':
            start_preview(folder, choose_preview_page(folder, task))
        elif cmd == 's':
            prog.skip(key)
            return False
        elif cmd == 'b':
            return False


def do_module(mi, mod, prog: Progress, root: Path):
    folder = root / f'module{mi}'
    folder.mkdir(parents=True, exist_ok=True)
    print('\n' + LINE)
    print(f"MODULE {mi}: {mod['title']}")
    print(LINE)
    print(mod['lesson'].strip('\n'))
    ask('\nPress Enter to start the tasks...')
    for ti, task in enumerate(mod['tasks'], 1):
        do_task(mi, ti, mod, task, folder, prog, root)
    print(f"\nEnd of module {mi}.")


def do_capstone(prog: Progress):
    print('\n' + LINE)
    print(CAPSTONE['title'])
    print(LINE)
    print(CAPSTONE['lesson'].strip('\n'))
    print('\nSelf-assessment: answer y/n for each requirement.')
    done = []
    for i, item in enumerate(CAPSTONE['items']):
        if ask(f'  {item}? [y/n] ').lower().startswith('y'):
            done.append(i)
    prog.data['capstone'] = done
    prog.save()
    print(f"\nCapstone requirements met: {len(done)}/{len(CAPSTONE['items'])}")
    if len(done) == len(CAPSTONE['items']):
        print('Congratulations, you have completed the course!')


def menu(prog: Progress, root: Path):
    while True:
        print('\n' + LINE)
        print('  WEB DEVELOPMENT: HTML5, JAVASCRIPT AND PYTHON')
        print(LINE)
        total = done = 0
        for mi, mod in enumerate(MODULES):
            n = len(mod['tasks'])
            d = sum(prog.is_done(f'{mi}.{ti}') for ti in range(1, n + 1))
            total += n
            done += d
            print(f"  {mi}. {mod['title']:<42} {d}/{n}")
        print(f"  C. {CAPSTONE['title']:<42} {len(prog.data['capstone'])}/{len(CAPSTONE['items'])}")
        print(f'\n  Overall task progress: {done}/{total}')
        print("  [number] open module   [c] capstone   [p] preview   [q] quit")
        cmd = ask('> ').lower()
        if cmd == 'q':
            return
        if cmd == 'p':
            index = root / 'module0' / 'index.html'
            if index.exists():
                start_preview(index.parent, 'index.html')
            else:
                start_preview(root)
        elif cmd == 'c':
            do_capstone(prog)
        elif cmd.isdigit() and int(cmd) < len(MODULES):
            mi = int(cmd)
            do_module(mi, MODULES[mi], prog, root)
        else:
            print('Please choose a module number, c, p or q.')


class CourseGUI:
    def __init__(self, prog: Progress, root: Path):
        self.prog = prog
        self.root = root
        self.current_module = None
        self.current_task_index = None
        self.editors = {}

        self.window = tk.Tk()
        self.window.title('Web Development Course')
        self.window.geometry('1100x720')
        self.window.minsize(800, 550)
        self.window.resizable(True, True)
        self.window.protocol('WM_DELETE_WINDOW', self.close)

        top = ttk.Frame(self.window, padding=8)
        top.pack(fill='x')
        ttk.Label(top, text='Web Development with HTML5, JavaScript and Python',
                  font=('Segoe UI', 15, 'bold')).pack(side='left')
        ttk.Button(top, text='Choose folder', command=self.choose_folder).pack(side='right', padx=4)
        ttk.Button(top, text='Open folder', command=self.open_folder).pack(side='right', padx=4)
        ttk.Button(top, text='Preview', command=self.preview).pack(side='right', padx=4)

        submit_bar = ttk.Frame(self.window, padding=(8, 0, 8, 8))
        submit_bar.pack(fill='x')
        ttk.Button(submit_bar, text='Submit Task', command=self.submit_task).pack(side='left')
        ttk.Label(submit_bar, text='Save your edits and run the task checks.').pack(
            side='left', padx=8)

        paned = ttk.PanedWindow(self.window, orient='horizontal')
        paned.pack(fill='both', expand=True, padx=8, pady=(0, 8))
        left = ttk.Frame(paned, width=230)
        paned.add(left, weight=0)
        ttk.Label(left, text='Course', font=('Segoe UI', 11, 'bold')).pack(anchor='w', pady=(0, 6))
        self.module_list = tk.Listbox(left, activestyle='dotbox', font=('Segoe UI', 10))
        self.module_list.pack(fill='both', expand=True)
        self.module_list.bind('<<ListboxSelect>>', self.select_module)

        right = ttk.PanedWindow(paned, orient='vertical')
        paned.add(right, weight=1)
        task_pane = ttk.Frame(right)
        right.add(task_pane, weight=1)
        self.lesson = tk.Text(task_pane, height=10, wrap='word', font=('Segoe UI', 10),
                              padx=10, pady=8)
        self.lesson.pack(side='top', fill='x')

        task_frame = ttk.LabelFrame(task_pane, text='Tasks', padding=8)
        task_frame.pack(fill='x', pady=(8, 0))
        self.task_list = tk.Listbox(task_frame, height=5, activestyle='dotbox')
        self.task_list.pack(fill='x')
        self.task_list.bind('<<ListboxSelect>>', self.select_task)

        self.task_title = ttk.Label(task_pane, text='', font=('Segoe UI', 11, 'bold'))
        self.task_title.pack(anchor='w', pady=(8, 2))
        self.task_text = tk.Text(task_pane, height=5, wrap='word', state='disabled',
                                 font=('Segoe UI', 10), padx=8, pady=6)
        self.task_text.pack(fill='x')
        self.capstone_frame = ttk.Frame(task_pane)
        self.capstone_checks = []

        editor_frame = ttk.LabelFrame(
            right, text='Exercise files (drag divider to resize)', padding=6)
        right.add(editor_frame, weight=3)
        self.file_tabs = ttk.Notebook(editor_frame)
        self.file_tabs.pack(fill='both', expand=True)

        actions = ttk.Frame(editor_frame)
        actions.pack(fill='x', pady=(8, 0))
        ttk.Button(actions, text='Save', command=self.save_current).pack(side='left')
        ttk.Button(actions, text='Hint', command=self.show_hint).pack(side='left')
        ttk.Button(actions, text='Preview', command=self.preview).pack(side='left', padx=4)
        ttk.Button(actions, text='Mark skipped', command=self.skip_task).pack(side='right')
        self.status = ttk.Label(editor_frame, text='', foreground='#555', wraplength=900)
        self.status.pack(anchor='w', pady=(6, 0))

        self.refresh_module_list()
        if MODULES:
            self.module_list.selection_set(0)
            self.show_module(0)
        self.window.mainloop()

    def refresh_module_list(self):
        self.module_list.delete(0, 'end')
        for mi, mod in enumerate(MODULES):
            done = sum(self.prog.is_done(f'{mi}.{ti}')
                       for ti in range(1, len(mod['tasks']) + 1))
            self.module_list.insert('end',
                                    f'{mi}: {mod["title"]}  [{done}/{len(mod["tasks"])}]')
        done = len(self.prog.data['capstone'])
        self.module_list.insert(
            'end', f'C: {CAPSTONE["title"]}  [{done}/{len(CAPSTONE["items"])}]')

    def select_module(self, _event=None):
        selection = self.module_list.curselection()
        if not selection:
            return
        index = selection[0]
        if index < len(MODULES):
            self.show_module(index)
        else:
            self.show_capstone()

    def show_module(self, mi):
        self.save_current()
        self.current_module = mi
        self.capstone_frame.pack_forget()
        mod = MODULES[mi]
        self.lesson.configure(state='normal')
        self.lesson.delete('1.0', 'end')
        self.lesson.insert('1.0', mod['lesson'].strip())
        self.lesson.configure(state='disabled')
        self.task_list.delete(0, 'end')
        for ti, task in enumerate(mod['tasks'], 1):
            marker = ' [DONE]' if self.prog.is_done(f'{mi}.{ti}') else ''
            self.task_list.insert('end', f'{ti}. {task["title"]}{marker}')
        self.task_list.selection_set(0)
        self.show_task(0)

    def show_task(self, ti):
        self.save_current()
        mi = self.current_module
        if mi is None:
            return
        task = MODULES[mi]['tasks'][ti]
        self.current_task_index = ti
        folder = self.root / f'module{mi}'
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in task['files'].items():
            file_path = folder / name
            if not file_path.exists():
                file_path.write_text(content, encoding='utf-8')

        key = f'{mi}.{ti + 1}'
        marker = ' [DONE]' if self.prog.is_done(key) else ''
        self.task_title.configure(text=f'Task {mi}.{ti + 1}: {task["title"]}{marker}')
        self.task_text.configure(state='normal')
        self.task_text.delete('1.0', 'end')
        self.task_text.insert('1.0', task['text'])
        self.task_text.configure(state='disabled')
        self.load_editors(folder, task['files'].keys())
        self.status.configure(
            text=f'Edit the files below, then click "Submit Task" to run the checks. '
                 f'Working folder: {folder}')

    def select_task(self, _event=None):
        selection = self.task_list.curselection()
        if selection:
            self.show_task(selection[0])

    def load_editors(self, folder, names):
        for tab in self.file_tabs.tabs():
            self.file_tabs.forget(tab)
        self.editors = {}
        for name in names:
            frame = ttk.Frame(self.file_tabs)
            text = tk.Text(frame, wrap='none', undo=True, font=('Consolas', 11),
                           padx=8, pady=8)
            x_scroll = ttk.Scrollbar(frame, orient='horizontal', command=text.xview)
            y_scroll = ttk.Scrollbar(frame, orient='vertical', command=text.yview)
            text.configure(xscrollcommand=x_scroll.set, yscrollcommand=y_scroll.set)
            text.grid(row=0, column=0, sticky='nsew')
            y_scroll.grid(row=0, column=1, sticky='ns')
            x_scroll.grid(row=1, column=0, sticky='ew')
            frame.rowconfigure(0, weight=1)
            frame.columnconfigure(0, weight=1)
            file_path = folder / name
            text.insert('1.0', file_path.read_text(encoding='utf-8'))
            self.editors[name] = (text, file_path)
            self.file_tabs.add(frame, text=name)

    def save_current(self):
        for _name, (text, file_path) in getattr(self, 'editors', {}).items():
            file_path.write_text(text.get('1.0', 'end-1c'), encoding='utf-8')

    def submit_task(self):
        self.save_current()
        self.check_work()

    def check_work(self):
        if self.current_module is None or self.current_task_index is None:
            return
        mi = self.current_module
        ti = self.current_task_index
        task = MODULES[mi]['tasks'][ti]
        folder = self.root / f'module{mi}'
        self.save_current()
        problems = run_check(task, folder)
        if not problems:
            key = f'{mi}.{ti + 1}'
            self.prog.mark(key)
            self.refresh_module_list()
            self.show_task(ti)
            self.status.configure(text='Checks passed! Your progress has been saved.')
            self.show_message('Checks passed', 'Your task passed and progress was saved.')
        else:
            message = '\n'.join(
                f'- {problem.replace(chr(10), chr(10) + "  ")}'
                for problem in problems)
            self.status.configure(text='Checks did not pass. Fix the issues and try again.')
            self.show_message('Checks did not pass', message)

    def show_hint(self):
        if self.current_module is None or self.current_task_index is None:
            return
        hint = MODULES[self.current_module]['tasks'][self.current_task_index]['hint']
        self.show_message('Hint', textwrap.dedent(hint).strip())

    def show_message(self, title, message):
        dialog = tk.Toplevel(self.window)
        dialog.title(title)
        dialog.geometry('640x420')
        dialog.minsize(400, 260)
        dialog.resizable(True, True)
        dialog.transient(self.window)

        content = ttk.Frame(dialog, padding=12)
        content.pack(fill='both', expand=True)
        text = tk.Text(content, wrap='word', font=('Segoe UI', 10),
                       padx=8, pady=8)
        scrollbar = ttk.Scrollbar(content, orient='vertical', command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        text.insert('1.0', message)
        text.configure(state='disabled')
        text.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        buttons = ttk.Frame(dialog, padding=(12, 0, 12, 12))
        buttons.pack(fill='x')
        ttk.Button(buttons, text='Close', command=dialog.destroy).pack(side='right')
        dialog.bind('<Escape>', lambda _event: dialog.destroy())
        dialog.protocol('WM_DELETE_WINDOW', dialog.destroy)
        dialog.grab_set()
        dialog.wait_window()

    def skip_task(self):
        if self.current_module is None or self.current_task_index is None:
            return
        key = f'{self.current_module}.{self.current_task_index + 1}'
        self.prog.skip(key)
        self.status.configure(text='Task marked as skipped.')
        self.refresh_module_list()

    def preview(self):
        if self.current_module is None:
            start_preview(self.root)
            return
        folder = self.root / f'module{self.current_module}'
        task = None
        if self.current_task_index is not None:
            task = MODULES[self.current_module]['tasks'][self.current_task_index]
        page = choose_preview_page(folder, task)
        start_preview(folder, page)
        if _server['httpd']:
            self.status.configure(
                text=f"Preview: http://localhost:{_server['port']}/{page}")

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self.window, initialdir=str(self.root),
                                         title='Choose the exercise workspace')
        if folder:
            self.save_current()
            self.root = Path(folder).resolve()
            self.root.mkdir(parents=True, exist_ok=True)
            self.prog.path = self.root / '.progress.json'
            saved_progress = Progress(self.prog.path)
            self.prog.data = saved_progress.data
            self.refresh_module_list()
            self.status.configure(text=f'Working folder: {self.root}')
            if self.current_module is not None:
                self.show_module(self.current_module)

    def open_folder(self):
        self.save_current()
        self.root.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith('win'):
            os.startfile(str(self.root))
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', str(self.root)])
        else:
            subprocess.Popen(['xdg-open', str(self.root)])

    def show_capstone(self):
        self.save_current()
        self.current_module = None
        self.current_task_index = None
        self.lesson.configure(state='normal')
        self.lesson.delete('1.0', 'end')
        self.lesson.insert('1.0', CAPSTONE['lesson'].strip())
        self.lesson.configure(state='disabled')
        self.task_list.delete(0, 'end')
        for item in CAPSTONE['items']:
            self.task_list.insert('end', item)
        self.task_title.configure(text=CAPSTONE['title'])
        self.task_text.configure(state='normal')
        self.task_text.delete('1.0', 'end')
        self.task_text.insert(
            '1.0', 'Use the checkboxes below the task list to update your self-assessment.')
        self.task_text.configure(state='disabled')
        for tab in self.file_tabs.tabs():
            self.file_tabs.forget(tab)
        for child in self.capstone_frame.winfo_children():
            child.destroy()
        self.capstone_checks = []
        self.capstone_frame.pack(fill='x', pady=(4, 0))
        for index, item in enumerate(CAPSTONE['items']):
            var = tk.BooleanVar(
                value=index in self.prog.data['capstone'])
            check = ttk.Checkbutton(
                self.capstone_frame,
                text=item,
                variable=var,
                command=lambda: self.save_capstone())
            check.pack(anchor='w')
            self.capstone_checks.append(var)
        self.status.configure(
            text=f"Capstone requirements met: {len(self.prog.data['capstone'])}/"
                 f"{len(CAPSTONE['items'])}")

    def save_capstone(self):
        done = [index for index, var in enumerate(self.capstone_checks) if var.get()]
        self.prog.data['capstone'] = done
        self.prog.save()
        self.status.configure(
            text=f'Capstone requirements met: {len(done)}/{len(CAPSTONE["items"])}')
        self.refresh_module_list()

    def close(self):
        self.save_current()
        if _server['httpd']:
            _server['httpd'].shutdown()
            _server.update(httpd=None)
        self.window.destroy()


def main():
    ap = argparse.ArgumentParser(description='Interactive web development course.')
    is_macos_app = sys.platform == 'darwin' and getattr(sys, 'frozen', False)
    default_workspace = (Path.home() / 'webcourse_workspace'
                         if is_macos_app else Path('webcourse_workspace'))
    ap.add_argument(
        '--workspace', default=str(default_workspace),
        help=f'folder for your course files (default: {default_workspace})')
    ap.add_argument('--reset', action='store_true', help='erase saved progress')
    interface = ap.add_mutually_exclusive_group()
    interface.add_argument('--terminal', action='store_true',
                           help='use the command-line interface')
    interface.add_argument('--gui', action='store_true',
                           help='use the graphical interface (requires Tk support)')
    args = ap.parse_args()

    root = Path(args.workspace).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    pfile = root / '.progress.json'
    if args.reset and pfile.exists():
        pfile.unlink()
        print('Progress reset.')
    prog = Progress(pfile)

    if sys.version_info < (3, 8):
        sys.exit('Python 3.8 or newer is required.')

    use_terminal = args.terminal or (
        sys.platform == 'darwin' and not args.gui and not is_macos_app)
    if not use_terminal:
        if not load_tkinter():
            print('Tkinter is not available. Falling back to the terminal interface.')
        else:
            try:
                CourseGUI(prog, root)
            except tk.TclError as e:
                print(f'Tkinter could not start ({e}). Falling back to the '
                      'terminal interface.')
            else:
                return

    print(f'Workspace folder: {root}')
    print('Edit the files there in your own code editor, then return here.')
    if not shutil.which('node'):
        print('Note: Node.js not found. JavaScript tasks in module 3 need it for auto-checking.')
    try:
        menu(prog, root)
    finally:
        if _server['httpd']:
            _server['httpd'].shutdown()
    print('Progress saved. See you next time!')


if __name__ == '__main__':
    main()
