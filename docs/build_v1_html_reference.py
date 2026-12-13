#!/usr/bin/env python3
"""Builds docs/v1-html-reference/ from docs/postulate_v1_language_reference.md.

No third-party packages. It understands only the Markdown the reference
uses. Run from anywhere:  python docs/build_v1_html_reference.py
"""
import html
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parent
SOURCE = DOCS / "postulate_v1_language_reference.md"
OUT = DOCS / "v1-html-reference"
TITLE = "Postulate v1 Language Reference"

# ---------------------------------------------------------------- splitting


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48].strip("-")


class Page:
    def __init__(self, number, title, filename, chapter=None):
        self.number, self.title, self.filename = number, title, filename
        self.chapter = chapter          # None for chapter pages and the index
        self.children = []
        self.lines = []

    @property
    def label(self):
        return f"{self.number} {self.title}" if self.number else self.title


def split_pages(source):
    index = Page("", "About this document", "index.html")
    chapters, current, fence = [], index, False
    for line in source.split("\n"):
        if line.startswith("```"):
            fence = not fence
        if not fence:
            chapter = re.match(r"^## (\d+)\. (.*)$", line)
            section = re.match(r"^### (\d+)\.(\d+) (.*)$", line)
            if chapter:
                number, title = chapter.groups()
                name = f"{int(number):02d}-{slug(title)}.html"
                current = Page(number, title, name)
                chapters.append(current)
                continue
            if section:
                major, minor, title = section.groups()
                name = f"{int(major):02d}-{int(minor):02d}-{slug(title)}.html"
                current = Page(f"{major}.{minor}", title, name, chapters[-1])
                chapters[-1].children.append(current)
                continue
            if line == "---" or line in ("## About this document",):
                continue
            if line.startswith("# "):
                continue
        current.lines.append(line)
    return index, chapters


# ---------------------------------------------------------------- inline

MATH = [
    (r"\bigwedge", "⋀"), (r"\bigvee", "⋁"), (r"\Rightarrow", "⇒"),
    (r"\forall", "∀"), (r"\wedge", "∧"), (r"\vee", "∨"), (r"\neg", "¬"),
    (r"\ldots", "…"), (r"\mathbb{Z}", "ℤ"), (r"\to", "→"), (r"\in", "∈"),
    (r"\pi", "π"),
]


def math_to_html(tex):
    for command, char in MATH:
        tex = tex.replace(command, char)
    tex = html.escape(" ".join(tex.split()))
    tex = re.sub(r"_\{([^}]*)\}", r"<sub>\1</sub>", tex)
    tex = re.sub(r"\^\{([^}]*)\}", r"<sup>\1</sup>", tex)
    tex = re.sub(r"_(\w)", r"<sub>\1</sub>", tex)
    return f'<span class="math">{tex}</span>'


class Inline:
    def __init__(self, links):
        self.links = links              # "3.9" -> file name

    def __call__(self, text):
        stash = []

        def keep(value):
            stash.append(value)
            return f"\x00{len(stash) - 1}\x00"

        text = re.sub(r"``\s?(.+?)\s?``|`([^`]+)`",
                      lambda m: keep(f"<code>{html.escape(m.group(1) or m.group(2))}</code>"),
                      text)
        text = re.sub(r"\$([^$]+)\$", lambda m: keep(math_to_html(m.group(1))), text)
        text = html.escape(text, quote=False)
        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<![\w*])\*(?!\s)([^*]+?)(?<!\s)\*(?![*])", r"<em>\1</em>", text)

        def reference(m):
            target = self.links.get(m.group(1))
            return f'<a href="{target}">§{m.group(1)}</a>' if target else m.group(0)

        text = re.sub(r"§(\d+(?:\.\d+)?)", reference, text)
        while "\x00" in text:
            text = re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], text)
        return text


# ---------------------------------------------------------------- blocks

ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def code_block(lines, language):
    body = html.escape("\n".join(lines), quote=False)
    if language == "postulate":
        body = re.sub(r"(//[^\n]*)", r'<span class="comment">\1</span>', body)
    return f"<pre><code>{body}</code></pre>"


def cells(row):
    parts = re.split(r"(?<!\\)\|", row.strip())[1:-1]
    return [part.strip().replace("\\|", "|") for part in parts]


def render(lines, inline):
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
        elif stripped.startswith("```"):
            indent = len(line) - len(line.lstrip())
            language, body = stripped[3:].strip().lower(), []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i][indent:])
                i += 1
            out.append(code_block(body, language))
            i += 1
        elif re.match(r"^#{3,4} ", line):
            level = len(line) - len(line.lstrip("#"))
            text = line[level:].strip()
            tag = "h2" if level == 3 else "h3"
            out.append(f'<{tag} id="{slug(text)}">{inline(text)}</{tag}>')
            i += 1
        elif stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            body = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
                for row in rows[2:])
            out.append(f'<div class="table"><table><thead><tr>{head}</tr></thead>'
                       f"<tbody>{body}</tbody></table></div>")
        elif ITEM.match(line):
            first = ITEM.match(line)
            base = len(first.group(1))
            ordered = first.group(2)[0].isdigit()
            items = []
            while i < len(lines):
                match = ITEM.match(lines[i])
                if match and len(match.group(1)) == base:
                    if match.group(2)[0].isdigit() != ordered:
                        break
                    width = len(lines[i]) - len(match.group(3))
                    items.append((width, [match.group(3)]))
                elif not lines[i].strip():
                    following = next((l for l in lines[i + 1:] if l.strip()), "")
                    other = ITEM.match(following)
                    indented = following.startswith(" " * (base + 2))
                    if not (indented or (other and len(other.group(1)) == base)):
                        break
                    items[-1][1].append("")
                elif lines[i].startswith(" " * (base + 1)):
                    width = items[-1][0]
                    cut = min(width, len(lines[i]) - len(lines[i].lstrip()))
                    items[-1][1].append(lines[i][cut:])
                else:
                    break
                i += 1
            tag = "ol" if ordered else "ul"
            rendered = []
            for _, content in items:
                body = render(content, inline)
                if body.count("<p>") == 1 and body.startswith("<p>"):
                    body = body.replace("<p>", "", 1).replace("</p>", "", 1)
                rendered.append(f"<li>{body}</li>")
            start = int(first.group(2)[:-1]) if ordered else 1
            attr = f' start="{start}"' if start != 1 else ""
            out.append(f"<{tag}{attr}>{''.join(rendered)}</{tag}>")
        else:
            text = [stripped]
            i += 1
            while (i < len(lines) and lines[i].strip()
                   and not lines[i].strip().startswith(("```", "|", "#"))
                   and not ITEM.match(lines[i])):
                text.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(chr(10).join(text))}</p>")
    return "\n".join(out)


# ---------------------------------------------------------------- pages

CSS = """\
:root { --bg:#fff; --fg:#1d1f23; --muted:#687080; --line:#e1e4ea;
        --panel:#f6f7f9; --link:#1d5fbf; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#16181c; --fg:#dfe2e7; --muted:#9aa1ad; --line:#2e323a;
          --panel:#1e2127; --link:#7fb0ff; }
}
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
       font:16px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif; }
a { color:var(--link); text-decoration:none; }
a:hover { text-decoration:underline; }
header { border-bottom:1px solid var(--line); padding:.7rem 1.2rem;
         display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; }
header a.brand { color:var(--fg); font-weight:600; }
.layout { display:flex; align-items:flex-start; }
nav { width:19rem; flex:none; padding:1rem 1.2rem; font-size:.92rem;
      border-right:1px solid var(--line); position:sticky; top:0;
      max-height:100vh; overflow-y:auto; }
nav ul { list-style:none; margin:0; padding:0; }
nav ul ul { padding-left:1rem; border-left:1px solid var(--line); margin:.2rem 0 .4rem; }
nav li { margin:.15rem 0; }
nav a.current { font-weight:700; color:var(--fg); }
main { flex:1; min-width:0; max-width:54rem; padding:1rem 2rem 4rem; }
h1 { font-size:1.7rem; line-height:1.25; }
h2 { font-size:1.25rem; margin-top:2rem; }
h3 { font-size:1.05rem; margin-top:1.5rem; }
code { font-family:ui-monospace, "Cascadia Code", Consolas, monospace; font-size:.9em;
       font-variant-ligatures:none;
       background:var(--panel); border-radius:3px; padding:.05em .3em; }
pre { background:var(--panel); border:1px solid var(--line); border-radius:6px;
      padding:.8rem 1rem; overflow-x:auto; line-height:1.45; }
pre code { background:none; padding:0; }
.comment { color:var(--muted); }
.math { font-family:"Cambria Math", "Times New Roman", serif; }
.table { overflow-x:auto; }
table { border-collapse:collapse; margin:1rem 0; }
th, td { border:1px solid var(--line); padding:.35rem .7rem; text-align:left;
         vertical-align:top; }
th { background:var(--panel); }
.pager { display:flex; justify-content:space-between; gap:1rem; margin-top:3rem;
         border-top:1px solid var(--line); padding-top:1rem; }
.pager span:last-child { margin-left:auto; text-align:right; }
@media (max-width: 52rem) {
  .layout { flex-direction:column-reverse; align-items:stretch; }
  nav { width:auto; position:static; max-height:none; border-right:0;
        border-top:1px solid var(--line); }
  main { padding:1rem 1.2rem 2rem; }
}
"""


def navigation(index, chapters, page, inline):
    def link(target):
        current = ' class="current" aria-current="page"' if target is page else ""
        return f'<a href="{target.filename}"{current}>{inline(target.label)}</a>'

    open_chapter = page.chapter or page
    items = [f"<li>{link(index)}</li>"]
    for chapter in chapters:
        sub = ""
        if chapter is open_chapter and chapter.children:
            sub = "<ul>" + "".join(f"<li>{link(c)}</li>" for c in chapter.children) + "</ul>"
        items.append(f"<li>{link(chapter)}{sub}</li>")
    return "<ul>" + "".join(items) + "</ul>"


def build():
    source = SOURCE.read_text(encoding="utf-8").replace("\r\n", "\n")
    index, chapters = split_pages(source)
    order = [index]
    for chapter in chapters:
        order.append(chapter)
        order.extend(chapter.children)

    links = {p.number: p.filename for p in order if p.number}
    inline = Inline(links)
    plain = Inline({})                 # titles: no nested links

    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.html"):
        old.unlink()
    (OUT / "style.css").write_text(CSS, encoding="utf-8", newline="\n")

    for position, page in enumerate(order):
        body = [f"<h1>{plain(page.label)}</h1>", render(page.lines, inline)]
        if page is index or page.children:
            listed = chapters if page is index else page.children
            heading = "Contents" if page is index else "In this chapter"
            body.append(f"<h2>{heading}</h2><ul>" + "".join(
                f'<li><a href="{c.filename}">{plain(c.label)}</a></li>'
                for c in listed) + "</ul>")

        pager = []
        if position > 0:
            p = order[position - 1]
            pager.append(f'<span>← <a href="{p.filename}">{plain(p.label)}</a></span>')
        if position + 1 < len(order):
            p = order[position + 1]
            pager.append(f'<span><a href="{p.filename}">{plain(p.label)}</a> →</span>')

        tab = html.escape(page.label.replace("`", ""))
        document = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{tab} — {TITLE}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header><a class="brand" href="index.html">{TITLE}</a></header>
<div class="layout">
<nav aria-label="Contents">{navigation(index, chapters, page, plain)}</nav>
<main>
{chr(10).join(body)}
<div class="pager">{''.join(pager)}</div>
</main>
</div>
</body>
</html>
"""
        (OUT / page.filename).write_text(document, encoding="utf-8", newline="\n")

    check(order)


def check(order):
    files = {p.name: p.read_text(encoding="utf-8") for p in OUT.glob("*.html")}
    problems = []
    for name, text in files.items():
        for target in re.findall(r'(?:href|src)="([^"]*)"', text):
            if "://" in target or target.startswith("/"):
                problems.append(f"{name}: not relative: {target}")
            elif target != "style.css" and target.split("#")[0] not in files:
                problems.append(f"{name}: broken link: {target}")
        visible = re.sub(r"<pre>.*?</pre>|<code>.*?</code>", "", text, flags=re.S)
        for leftover in ("**", "```", "`", "\x00", "$", "\\"):
            if leftover in visible:
                at = visible.index(leftover)
                problems.append(f"{name}: leftover {leftover!r}: {visible[max(0, at-40):at+40]!r}")
    print(f"{len(files)} pages written to {OUT.name}/ ({len(order)} expected)")
    print("\n".join(problems) or "links and markup: no problems found")


if __name__ == "__main__":
    build()
