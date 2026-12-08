"""index.html AS ONE PAGE, FOR THE TOOLS (384.158).

From 384.158 the app's code is app.js beside index.html (index.html loads it as <script src="app.js?v=<APP_BUILD>">). Most of the
tools here were written when the code was inline: they read index.html, patch a line of the code (a stub for Firestore, a hook
on a function, the safe-area insets), serve the patched text in place of the page, or search the code's text. Against the split
page those patches and searches would silently find nothing.

`import appsrc` at the top of a tool makes every read of an index.html that has an app.js beside it return the page as it was
before the split: the app.js tag replaced by the code, inline, between two markers. A tool then patches, serves or searches it
exactly as before. Writing such a page back to an index.html that has an app.js beside it (gen-reactions.py, gen-app-icon.py, a
patch script) splits it again: the code between the markers goes to app.js, the page gets its tag back. A page written anywhere
else (a temp folder, another name) stays whole and stands on its own.

Only paths named index.html are touched, only when an app.js sits beside them, and only when the page loads app.js; everything
else (an older build's page, --against files, other files) is opened exactly as asked. Text reads are whole; BINARY reads are the
file as it is (a web server serving index.html from disk needs the real file, and the page loads app.js beside it, as on a phone);
writes in either mode split; append and update modes are passed through untouched.
  raw_open(...)       the real open, for a tool that must see the files as they are (check-js.py, check-b384-b158.py)
  inline(page, code)  the whole page; split(text) -> (page, code) or None"""
import builtins, io, os, re

TAG_RE = re.compile(r'<script src="app\.js\?v=([^"]*)"></script>')
BEGIN, END = "<script>/*@@app.js@@*/", "/*@@/app.js@@*/</script>"
raw_open = io.open


def inline(page, code):
    return TAG_RE.sub(lambda m: BEGIN + code + END, page, count=1)


def split(text):
    i = text.find(BEGIN)
    if i < 0: return None
    j = text.find(END, i)
    if j < 0: return None
    code = text[i + len(BEGIN):j]
    m = re.search(r'const APP_BUILD = "([^"]+)"', text)
    if not m: raise ValueError("appsrc: an index.html with the app inline but no APP_BUILD - cannot name app.js")
    return text[:i] + '<script src="app.js?v=%s"></script>' % m.group(1) + text[j + len(END):], code


def _pair(file):
    """(index.html, app.js) when `file` is an index.html with an app.js beside it, else None"""
    if isinstance(file, int): return None
    try: p = os.fsdecode(os.fspath(file))
    except TypeError: return None
    if os.path.basename(p) != "index.html": return None
    a = os.path.join(os.path.dirname(os.path.abspath(p)), "app.js")
    return (p, a) if os.path.isfile(a) else None


class _Writer(io.StringIO):
    """collects the page; on close, splits it back into index.html and app.js (or writes it whole when it carries no app)"""
    def __init__(self, pair, binary, encoding):
        super().__init__(newline="")
        self._pair, self._bin, self._enc = pair, binary, encoding or "utf-8"
    def write(self, s):
        return super().write(s.decode(self._enc) if isinstance(s, (bytes, bytearray)) else s)
    def close(self):
        if self.closed: return
        text = self.getvalue()
        super().close()
        parts = split(text)
        if parts is None:
            with raw_open(self._pair[0], "w", encoding=self._enc, newline="") as f: f.write(text)
            return
        page, code = parts
        with raw_open(self._pair[1], "w", encoding="utf-8", newline="") as f: f.write(code)
        with raw_open(self._pair[0], "w", encoding="utf-8", newline="") as f: f.write(page)
    def __exit__(self, *a):
        self.close()


def _open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    pair = _pair(file)
    if pair is None or "a" in mode or "+" in mode or "x" in mode:
        return raw_open(file, mode, buffering, encoding, errors, newline, closefd, opener)
    if "w" in mode:
        return _Writer(pair, "b" in mode, encoding)
    if "b" in mode:
        # BINARY READS ARE THE FILE AS IT IS: a web server (http.server) serves index.html from a real file (it needs its fileno), and
        # a page served from disk loads app.js beside it as a phone does. Only text reads - what a tool patches or searches - are whole.
        return raw_open(file, mode, buffering, encoding, errors, newline, closefd, opener)
    with raw_open(pair[0], "r", encoding="utf-8", newline="") as f: page = f.read()
    if not TAG_RE.search(page):
        return raw_open(file, mode, buffering, encoding, errors, newline, closefd, opener)
    with raw_open(pair[1], "r", encoding="utf-8", newline="") as f: code = f.read()
    return io.StringIO(inline(page, code), newline="")


builtins.open = _open
io.open = _open
