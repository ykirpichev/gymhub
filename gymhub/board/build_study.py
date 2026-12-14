"""Build the public, standalone FlashAttention reader from repository course bundles only."""

import base64
import hashlib
import json
import tarfile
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
                pages[slug] = [title[2:], md.render(body)]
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
</style><main></main><script id="pages" type="application/json">{data}</script>{tags}</html>"""


if __name__ == "__main__":
    board = Path(__file__).parent
    bundles = Path("courses")
    if all((bundles / f"{name}.tar.gz").exists() for name in PUBLIC):
        (board / "flash-study.html").write_text(build(bundles, board / "static"))
