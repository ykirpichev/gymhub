"""Build the public, standalone FlashAttention reader from repository course bundles only."""

import base64
import hashlib
import json
import re
import tarfile
from html.parser import HTMLParser
from pathlib import Path

# Public chapter statements only. Never enumerate files, read solutions or use board uploads.
PUBLIC = {
    "flash-attention": ("attention_basics", "memory_traffic", "version_map", "tile_bounds",
                        "overlap_tiles", "conditional_rescale", "kernel_lab"),
    "flash-kernels": ("fp16_tiles", "hopper", "blackwell", "backward"),
}

READER = """
const pages = JSON.parse(document.getElementById("pages").textContent);
const main = document.querySelector("main");
function openChapter() {
  const list = flashStudy.chapters.filter(([slug]) => pages[slug]);
  const index = Math.max(0, list.findIndex(([slug]) => slug === location.hash.slice(1)));
  const slug = list[index][0];
  const [heading, content] = pages[slug];
  document.title = heading + " · FlashAttention · GymHub";
  flashStudy.render(main, {list, index, heading, content, studyHref:key => "#" + key,
    bar:'<div class="ft-modebar"><b>GymHub · Study</b><a href="/#/gym/flash-attention">Return to Practice ↗</a></div>',
    status:"Read-only · Progress won’t sync", end:'<a href="#attention_basics">Back to the start ↑</a>'});
  // Every internal link stays in the reader unless the learner explicitly returns to Practice.
  for (const a of main.querySelectorAll('.markdown a[href^="#/"], .markdown a[href^="/"]')) {
    a.replaceWith(a.textContent);
  }
}
window.addEventListener("hashchange", openChapter);
openChapter();
"""


# Lessons may hold <figure class="diagram"> blocks of plain SVG shapes. Everything else in a
# chapter stays escaped (html=False); a figure is kept only if it uses these tags and attributes.
FIGURE = re.compile(r'^<figure class="diagram">\n.*?\n</figure>$', re.M | re.S)
SHAPES = {"figure": {"class"}, "figcaption": set(), "em": set(), "a": {"href"},
          "svg": {"role", "aria-label", "viewbox", "width", "style", "text-anchor"},
          "rect": {"x", "y", "width", "height", "rx", "class"}, "text": {"x", "y", "class"},
          "path": {"class", "d", "marker-end"}}


class _Check(HTMLParser):
    def handle_starttag(self, tag, attrs):
        allowed = SHAPES.get(tag)
        if allowed is None:
            raise ValueError(f"Diagram tag <{tag}> is not allowed in the reader")
        for name, value in attrs:
            ok = name in allowed and not (
                (name == "href" and not (value or "").startswith("https://")) or
                (name == "style" and value != "max-width:100%") or
                (name == "marker-end" and value != "url(#d-arrow)"))
            if not ok:
                raise ValueError(f"Diagram attribute {name}={value!r} on <{tag}> is not allowed")


def render(md, body: str) -> str:
    figures = []

    def keep(match):
        _Check().feed(match.group(0))
        figures.append(match.group(0))
        return f"DIAGRAM{len(figures) - 1}"

    html = md.render(FIGURE.sub(keep, body))
    for i, figure in enumerate(figures):
        html = html.replace(f"<p>DIAGRAM{i}</p>", figure)
    return html


def build(courses: Path, static: Path) -> str:
    from markdown_it import MarkdownIt  # build dependency only

    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    pages = {}
    for gym, slugs in PUBLIC.items():
        with tarfile.open(courses / f"{gym}.tar.gz") as bundle:
            for slug in slugs:
                member = bundle.getmember(f"problems/{slug}/PROBLEM.md")
                if not member.isfile():
                    raise ValueError(slug)
                with bundle.extractfile(member) as source:
                    title, body = source.read().decode().split("\n", 1)
                if not title.startswith("# "):
                    raise ValueError(f"Missing chapter title in {slug}")
                # The optional repair exercise depends on online starter downloads.
                if slug == "kernel_lab":
                    body = body.split("#### Shorter challenge")[0]
                pages[slug] = [title[2:], render(md, body)]
    data = json.dumps(pages, ensure_ascii=False).replace("<", r"\u003c")
    scripts = [(static / name).read_text() for name in ("widgets.js", "flashstudy.js")] + [READER]
    hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'"
                      for s in scripts)
    tags = "".join(f"<script>{s}</script>" for s in scripts)
    style = (static / "style.css").read_text()
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src {hashes}; base-uri 'none'; form-action 'none'">
<title>FlashAttention · GymHub</title><link rel="icon" href="data:,">
<style>{style}
body {{ display:block; height:auto; overflow:auto }}
main {{ padding:clamp(10px,3vw,24px); height:auto; overflow:visible }}
</style><svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><marker id="d-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="d-arrowhead" d="M0 0L10 5L0 10z"/></marker></defs></svg><main></main><script id="pages" type="application/json">{data}</script>{tags}</html>"""


if __name__ == "__main__":
    board = Path(__file__).parent
    bundles = Path("courses")
    if all((bundles / f"{name}.tar.gz").exists() for name in PUBLIC):
        (board / "flash-study.html").write_text(build(bundles, board / "static"))
