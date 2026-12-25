"""Assemble course/index.html from the parts in course/src/.

Each part is plain HTML. A marker like  <!--CODE:03_linebot/03_linebot.ino-->
is replaced by the file from course/code/, HTML-escaped, with a header bar
(file name, download link, copy button). Edit the code files, then run:

    python course/build.py
"""
import html
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
LANGS = {'.ino': 'cpp', '.py': 'python', '.xml': 'xml', '.cfg': 'ini'}


def code_block(match):
    rel = match.group(1)
    path = ROOT / 'code' / rel
    text = path.read_text(encoding='utf-8').rstrip('\n')
    lang = LANGS.get(path.suffix, 'text')
    return (
        f'<div class="codeblock" data-lang="{lang}">'
        f'<div class="codehead"><span class="fname">code/{rel}</span>'
        f'<span class="codeacts"><a href="code/{rel}" download>Download</a>'
        f'<button type="button" class="copy">Copy</button></span></div>'
        f'<pre><code>{html.escape(text, quote=False)}</code></pre></div>'
    )


def main():
    parts = sorted((ROOT / 'src').glob('*.html'))
    page = ''.join(p.read_text(encoding='utf-8') for p in parts)
    page, n = re.subn(r'<!--\s*CODE:(\S+?)\s*-->', code_block, page)
    (ROOT / 'index.html').write_text(page, encoding='utf-8')
    print(f'Built index.html from {len(parts)} parts, {n} code blocks, {len(page) // 1024} KB')


if __name__ == '__main__':
    main()
