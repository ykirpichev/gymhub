"""Build standalone public study readers from repository course bundles only."""

import base64
import hashlib
import json
import re
import tarfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path

# Public chapter statements only. Never enumerate files, read solutions or use board uploads.
PUBLIC = {
    "flash-attention": ("attention_basics", "memory_traffic", "version_map", "tile_bounds",
                        "overlap_tiles", "conditional_rescale", "kernel_lab"),
    "flash-kernels": ("fp16_tiles", "hopper", "blackwell", "backward"),
}

READER = """
const main = document.querySelector("main");
const pages = Object.fromEntries(Array.from(main.querySelectorAll("section[data-chapter]"), section =>
  [section.id, [section.querySelector("h2").textContent, section.querySelector(".markdown").innerHTML]]));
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
    # Store the chapters once, as readable HTML. Keep chapter links usable offline
    # and drop links to exercises that aren't part of this edition.
    def chapter_link(match):
        slug, label = match.groups()
        return f'<a href="#{slug}">{label}</a>' if slug in pages else label

    chapters = "".join(f'<section data-chapter id="{slug}"><h2>{escape(heading)}</h2>'
                       f'<div class="markdown">{body}</div></section>' for slug, (heading, body) in pages.items())
    chapters = re.sub(r'<a href="#/gym/[\w-]+/([\w-]+)">(.*?)</a>', chapter_link, chapters, flags=re.S)
    layout = f'<article class="cpu-study"><h1>FlashAttention</h1>{chapters}</article>'
    # Capture chapter markup before widgets.js replaces code blocks with live controls.
    scripts = [(static / "flashstudy.js").read_text(), READER, (static / "widgets.js").read_text()]
    return document(None, static, "FlashAttention", scripts, layout)


CPU_LESSONS = ("first_loop", "sum_program", "contract", "word_math", "formats", "branch_bits", "datapath", "memory", "links",
               "pipeline", "bypass", "interlock", "redirect", "step_model", "lockstep", "schedule",
               "prediction", "rtl_bridge", "cpu_project",
               "memory_project", "control_project", "design_review")

MEMORY_LESSONS = (
    "first_miss", "byte_addresses", "sensor_loop", "word_lab", "first_cache",
    "hierarchy", "sram", "charge", "dram", "route_lab",
    "address_map", "lookup", "read_lab", "conflicts", "ways",
    "replace_lab", "three_cs", "stride", "stored_sum", "stores",
    "store_bridge", "eviction", "dirty_lab", "amat", "pipeline_cost",
    "bandwidth", "ahead", "pending", "timed_lab", "handshake",
    "controller", "edge_reason", "lab_start", "lab_fill", "lab_dirty",
    "freeze", "cpu_lab", "lab_stress", "flush", "translation",
    "coherence", "sharing", "mutation_lab", "transactions", "banks",
    "roof", "sweep", "review",
)

HARDWARE_READER = """
const pages = JSON.parse(document.getElementById("pages").textContent);
const slugs = Object.keys(pages);
const chapter = document.querySelector("select");
let group;
for (const [i,slug] of slugs.entries()) {
  const [heading, , unit] = pages[slug];
  if (!group || group.label !== unit) {
    group = document.createElement("optgroup");
    group.label = unit;
    chapter.append(group);
  }
  group.append(new Option((i+1)+" · "+heading, slug));
}
chapter.onchange = () => { location.hash = chapter.value; };
function openChapter() {
  const lab = document.getElementById("machine-template");
  const inLab = lab && location.hash === "#simulator";
  const nav = document.getElementById("machine-link");
  if (nav) {
    nav.href = inLab ? "#"+(chapter.value||slugs[0]) : "#simulator";
    nav.textContent = inLab ? "← Return to lesson" : "Open simulator";
    document.getElementById("lesson-view").hidden = !!inLab;
    document.getElementById("machine-view").hidden = !inLab;
    document.getElementById("machine-view").replaceChildren();
  }
  if (inLab) {
    document.getElementById("cover").hidden = true;
    document.querySelector("article").replaceChildren();
    document.title = "Memory simulator · GymHub";
    document.getElementById("machine-view").append(lab.content.cloneNode(true));
    gymWidgets.draw();
    window.scrollTo(0,0);
    return;
  }
  const i = Math.max(0, slugs.indexOf(location.hash.slice(1)));
  chapter.value = slugs[i];
  const [heading, content, unit] = pages[slugs[i]];
  document.querySelector("#unit").textContent = "Unit " + unit;
  document.querySelector("#position").textContent = "Lesson " + (i+1) + " of " + slugs.length;
  document.querySelector("#cover").hidden = i !== 0;
  document.title = heading+" · "+document.querySelector("#course-title").textContent+" · GymHub";
  document.querySelector("h1").textContent = heading;
  const article = document.querySelector("article");
  article.innerHTML = content;
  for (const a of article.querySelectorAll('a[href^="#/"]')) a.href = "/" + a.hash;
  const kit = document.querySelector("#kit");
  for (const a of article.querySelectorAll('a[href="/static/'+kit.download+'"]')) {
    a.href = kit.href;
    a.download = kit.download;
  }
  const prev = document.querySelector("#prev"), next = document.querySelector("#next");
  prev.hidden = !i;
  prev.href = "#" + (slugs[i-1] || slugs[0]);
  next.href = "#" + (slugs[i+1] || slugs[0]);
  next.textContent = slugs[i+1] ? "Next · " + pages[slugs[i+1]][0] + " →" : "Back to start ↑";
  gymWidgets.draw();
  window.scrollTo(0,0);
}
window.addEventListener("hashchange",openChapter);
openChapter();
"""


def build_cpu(courses: Path, static: Path) -> str:
    return build_hardware(courses, static, "computer-architecture", CPU_LESSONS, "Computer Architecture",
                          "rv32-lab.zip", "rv32-core.webp", "CPU die in a ceramic package", "CPU")


def build_memory(courses: Path, static: Path) -> str:
    return build_hardware(courses, static, "memory-systems", MEMORY_LESSONS, "Memory Systems",
                          "cache-lab.zip", "cache-array.webp", "A selected row in a memory array", "cache")


def build_hardware(courses, static, course, lessons, name, archive, cover, alt, project) -> str:
    from markdown_it import MarkdownIt

    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    pages = {}
    with tarfile.open(courses / f"{course}.tar.gz") as bundle:
        with bundle.extractfile("gym.json") as manifest:
            units = {slug: track["name"] for track in json.load(manifest)["tracks"] for slug in track["exercises"]}
        for slug in lessons:
            member = bundle.getmember(f"problems/{slug}/PROBLEM.md")
            if not member.isfile():
                raise ValueError(slug)
            with bundle.extractfile(member) as source:
                title, body = source.read().decode().split("\n", 1)
            # The read-only edition embeds its own artwork and public project archive.
            body = re.sub(r'^<img class="gd-lesson-art" .*?>$', '', body, flags=re.M)
            # Keep raw HTML disabled. Only the fixed disclosure wrapper is emitted.
            opening = '<details class="cpu-check"><summary>Show the reasoning</summary>'
            before, check = body.split(opening)
            answer, after = check.split("</details>")
            html = md.render(before) + opening + md.render(answer) + "</details>" + md.render(after)
            pages[slug] = [title.removeprefix("# "), html, units[slug]]
    kit = base64.b64encode((static / archive).read_bytes()).decode()
    art = base64.b64encode((static / cover).read_bytes()).decode()
    shortcut = '<a id="machine-link" href="#simulator">Open simulator</a>' if course == "memory-systems" else ""
    simulator = """<section id="machine-view" hidden></section>
<template id="machine-template">
<h2>RISC-V memory simulator</h2>
<p>Choose Sensor loop and advance one clock at a time. On the first miss, watch the CPU hold its place
while four words arrive. Pin the run and adjust the wait per beat to see what changes.</p>
<pre><code class="language-widget">cache-machine scene=sum</code></pre>
<details class="cpu-check"><summary>How to read the machine</summary>
<p>Only the two sensor programs include a five-stage pipeline and report cycles per retired instruction.
The other workloads replay data requests and count memory service cycles. Each step shows the stage
occupants for that edge and the resulting state. Clock advances one edge. Access advances to a completed
load or store. Retire advances to a completed instruction.</p>
<p>Every line holds four words. V and D mean valid and dirty. The pair beside RAM shows accepted reads
and writes. A gap of two rejects each beat twice before acceptance. One completed miss counts once,
including the replay. Hit rate is computed on first lookups. Bus traffic counts both directions.</p>
<p>In My trace enter up to 32 aligned requests such as R0 W4=99 R64 R4. Select bytes 0–15 in the RAM
inspector and compare word 1 after cycles 7 and 10 at the default geometry. Save CSV exports the
full run. Reset rewinds it. Load lesson setup restores the default sensor loop here. A pin and your
current settings are local to this browser when storage is available.</p>
<p>The baseline RTL has four lines and one way. Other geometries are simulated alternatives.
Timings assume a constant clock period unless you apply the Chapter 10 cost model.</p>
</details></template>""" if shortcut else ""
    layout = f"""<div class="cpu-study">
<nav><b>GymHub · Study</b><a href="/#/gym/{course}">Open practice ↗</a></nav>
<img id="cover" class="gd-lesson-art" alt="{alt}" src="data:image/webp;base64,{art}">
<nav><strong id="course-title">{name}</strong>{shortcut}
<a id="kit" href="data:application/zip;base64,{kit}" download="{archive}">Download {project} project ↓</a></nav>
{simulator}<div id="lesson-view">
<p class="muted small">Study at your own pace. Open Practice for graded exercises and saved progress.</p>
<div class="cpu-location"><strong id="unit"></strong><span id="position"></span></div>
<select aria-label="Jump to lesson"></select><h1></h1><article class="markdown"></article>
<nav><a id="prev">← Previous lesson</a><a id="next"></a></nav></div></div>"""
    return document(pages, static, name, [(static / "widgets.js").read_text(), HARDWARE_READER], layout)


def document(pages, static, title, scripts, layout):
    payload = ""
    if pages is not None:
        data = json.dumps(pages, ensure_ascii=False).replace("<", r"\u003c")
        payload = f'<script id="pages" type="application/json">{data}</script>'
    hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'"
                      for s in scripts)
    tags = "".join(f"<script>{s}</script>" for s in scripts)
    style = (static / "style.css").read_text()
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; script-src {hashes}; base-uri 'none'; form-action 'none'">
<title>{title} · GymHub</title><link rel="icon" href="data:,">
<style>{style}
body {{ display:block; height:auto; overflow:auto }}
main {{ padding:clamp(10px,3vw,24px); height:auto; overflow:visible }}
.cpu-study {{ max-width: 780px; margin: auto; padding: 12px 0 40px; line-height: 1.6; overflow-wrap:anywhere }}
.cpu-study nav {{ display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px; margin:12px 0 24px }}
.cpu-location {{ display:flex; justify-content:space-between; gap:6px; flex-wrap:wrap; color:var(--d-a-ink); margin:22px 0 8px; font-size:14px }}
.cpu-study #cover[hidden], .cpu-study #lesson-view[hidden], .cpu-study #machine-view[hidden] {{ display:none }}
.cpu-study #next {{ margin-left:auto; flex:1 1 260px; text-align:right }}
.cpu-study article h4 {{ margin:1.7em 0 .55em; font-size:1.22em; line-height:1.3 }}
.cpu-study select {{ width:100%; max-width:100%; padding:10px; font-size:16px }}
.cpu-study h1 {{ line-height:1.15; font-size:clamp(25px,4vw,38px) }}
.cpu-study article {{ font-size:16px; line-height:1.65 }}
.cpu-study table {{ display:block; max-width:100%; overflow-x:auto }}
</style><svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><marker id="d-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="d-arrowhead" d="M0 0L10 5L0 10z"/></marker></defs></svg><main>{layout}</main>{payload}{tags}</html>"""


if __name__ == "__main__":
    board = Path(__file__).parent
    bundles = Path("courses")
    if all((bundles / f"{name}.tar.gz").exists() for name in PUBLIC):
        (board / "flash-study.html").write_text(build(bundles, board / "static"))

    if (bundles / "computer-architecture.tar.gz").exists():
        (board / "cpu-study.html").write_text(build_cpu(bundles, board / "static"))

    if (bundles / "memory-systems.tar.gz").exists():
        (board / "memory-study.html").write_text(build_memory(bundles, board / "static"))
