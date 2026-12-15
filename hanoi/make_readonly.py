#!/usr/bin/env python3
"""Turn the live Claude journal (an editable artifact page) into the read-only
copy served from GitHub Pages at /hanoi/.

Usage: python3 hanoi/make_readonly.py LIVE.html hanoi/index.html

Every replacement must match exactly once. If the journal's code has changed
so a step no longer matches, the script stops without writing anything, so a
broken page is never pushed.
"""
import re
import subprocess
import sys
import tempfile

STEPS = [
    # keep it out of search engines
    ('<title>Our Hanoi Journal</title>\n',
     '<title>Our Hanoi Journal</title>\n<meta name="robots" content="noindex, nofollow">\n'),
    # start read-only, no saving
    ('var artifact = null, ready = false, readOnly = false, status = "connecting"',
     'var artifact = null, ready = true, readOnly = true, status = "readonly"'),
    ('readonly:"View only. Ask Nathan for edit access to write in it."',
     'readonly:"A read-only copy of our Hanoi journal ♡"'),
    ("'</span><span>Saves when you tap away</span></div>'",
     "'</span>'+(readOnly ? '' : '<span>Saves when you tap away</span>')+'</div>'"),
    # visitors may still switch cover colours (save() does nothing when read-only)
    ('  if(readOnly) return;\n  if(a === "theme"){ state.theme = t.getAttribute("data-theme"); render(); save(); return; }',
     '  if(a === "theme"){ state.theme = t.getAttribute("data-theme"); render(); save(); return; }\n  if(readOnly) return;'),
    # never try to reach Claude's save channel
    ('(function connect(){\n', '(function connect(){ return;\n'),
    # hide empty writing spaces
    ('.ro textarea,.ro input{pointer-events:none}',
     '.ro textarea,.ro input{pointer-events:none}\n.ro ::placeholder{color:transparent}\n.ro .en:placeholder-shown{display:none}'),
]


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if not s.lstrip().startswith("<!DOCTYPE html>"):
        sys.exit("input is not the full journal page")
    for old, new in STEPS:
        n = s.count(old)
        if n != 1:
            sys.exit("step did not match exactly once (%d): %r" % (n, old[:60]))
        s = s.replace(old, new)
    m = re.search(r'<script id="app">(.*?)</script>', s, re.S)
    if not m:
        sys.exit("app script not found")
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(m.group(1))
    if subprocess.run(["node", "--check", f.name]).returncode != 0:
        sys.exit("app script has a syntax error; nothing written")
    open(dst, "w", encoding="utf-8").write(s)
    print("wrote", dst, len(s), "bytes")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
