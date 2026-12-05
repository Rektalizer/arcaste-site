"""Build the two pages from page.html: Russian at / (index.html), English at /en/.

page.html is the one source (English text in the markup, both languages in the
script's T table). Each page gets its language baked into the HTML so search
engines read it without running the script; the EN/RU switch is plain links.
Run: python build.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
SRC = (ROOT / "page.html").read_text(encoding="utf-8")

HEAD = {
    "ru": {
        "title": "Arcaste — мрачный фэнтези-рогалик",
        "desc": "Мрачный фэнтези-рогалик: переписывай слова врагов сломанной машиной. Скоро на ПК.",
        "url": "https://arcaste.ru/",
        "locale": "ru_RU",
        "ui": {"Language": "Язык", "Close": "Закрыть", "Previous": "Назад", "Next": "Вперёд"},
    },
    "en": {
        "title": "Arcaste — a dark-fantasy roguelite",
        "desc": "A dark-fantasy roguelike: rewrite your enemies' words with a broken machine. Coming soon to PC.",
        "url": "https://arcaste.ru/en/",
        "locale": "en_US",
        "ui": {},
    },
}


def table(lang):
    """The script's T[lang] as a dict (its entries are simple JS string literals)."""
    m = re.search(r"\n    %s: \{\n(.*?)\n    \}" % lang, SRC, re.S)
    out = {}
    for k, v in re.findall(r'^\s*(\w+): (".*?")(?:,)?$', m.group(1), re.M):
        out[k] = json.loads(v)
    return out


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build(lang):
    t, h = table(lang), HEAD[lang]
    s = SRC
    # root-absolute asset paths, so /en/ finds them too
    s = re.sub(r'((?:src|href|poster)=")(img/|video/|favicon|icon-|apple-touch|og\.jpg)', r"\1/\2", s)
    s = s.replace('var base = "video/"', 'var base = "/video/"')
    # head
    s = s.replace('<html lang="en">', '<html lang="%s">' % lang, 1)
    s = re.sub(r"<title>.*?</title>", "<title>%s</title>" % esc(h["title"]), s, count=1)
    s = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*', lambda m: m.group(1) + esc(h["desc"]), s)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + esc(h["title"]), s)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + h["url"], s)
    s = re.sub(
        r'<link rel="canonical" href="[^"]*">',
        '<link rel="canonical" href="%s">\n<link rel="alternate" hreflang="ru" href="https://arcaste.ru/">\n'
        '<link rel="alternate" hreflang="en" href="https://arcaste.ru/en/">\n'
        '<link rel="alternate" hreflang="x-default" href="https://arcaste.ru/">\n'
        '<meta property="og:locale" content="%s">' % (h["url"], h["locale"]),
        s, count=1)
    # the language switch: links, the current one pressed
    s = re.sub(
        r'<div class="lang" role="group" aria-label="Language">.*?</div>',
        '<nav class="lang" aria-label="Language">\n'
        '  <a href="/en/" hreflang="en" lang="en"%s>EN</a>\n'
        '  <a href="/" hreflang="ru" lang="ru"%s>RU</a>\n</nav>'
        % (' aria-current="page"' if lang == "en" else "", ' aria-current="page"' if lang == "ru" else ""),
        s, count=1, flags=re.S)
    # the text, baked in
    def fill(m):
        k = m.group(2)
        return m.group(1) + (esc(t[k]) if k in t else m.group(3)) + m.group(4)
    s = re.sub(r'(<[^>]*\sdata-i="(\w+)"[^>]*>)([^<]*)(<)', fill, s)
    s = re.sub(r'(<img[^>]*\sdata-alt="(\w+)"[^>]*)', lambda m: m.group(1).replace('alt=""', 'alt="%s"' % esc(t.get(m.group(2), ""))), s)
    s = re.sub(r'(<p class="consequence" id="consequence">).*?(</p>)', lambda m: m.group(1) + t["before"] + m.group(2), s, count=1)
    s = s.replace("_en_poster.webp", "_%s_poster.webp" % lang)
    for en, loc in h["ui"].items():
        s = s.replace('aria-label="%s"' % en, 'aria-label="%s"' % loc)
    # the script: this page's language, no switching in place
    s = s.replace('  var lang = "en";', '  var lang = "%s";' % lang, 1)
    s = re.sub(r'\n  document\.querySelectorAll\("\.lang button"\)\.forEach\(function \(b\) \{\n    b\.addEventListener.*?\n  \}\);\n', "\n", s, count=1, flags=re.S)
    s = re.sub(r"\n  try \{\n    var saved = localStorage.*?\n  \} catch \(e\) \{\}\n", "\n", s, count=1, flags=re.S)
    return s


for lang, out in (("ru", ROOT / "index.html"), ("en", ROOT / "en" / "index.html")):
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(lang), encoding="utf-8", newline="\n")
    print("wrote", out.relative_to(ROOT))
