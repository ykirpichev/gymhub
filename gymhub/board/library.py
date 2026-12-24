"""Public reading pages. Only explicitly public, published repository courses qualify.

Reuse the guest revision marker and immutable browse catalogs. A warm course page costs
one marker lookup and (for an exercise) one problem lookup, even on large courses.
"""

import json
import re
from html import escape

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from markdown_it import MarkdownIt

from gymhub import catalog, gymversions, kinds, packages
from gymhub.board import gyms, papers, previews, seo, study
from gymhub.board.preview_examples import EXAMPLES
from gymhub.store import problem_id

router = APIRouter()
_md = MarkdownIt("commonmark", {"html": False}).enable("table")
LABEL = {"code": "Coding exercise", "lesson": "Lesson", "checklist": "Checklist", "essay": "Written response",
         "answer": "Short answer", "choice": "Multiple choice", "order": "Ordering", "match": "Matching",
         "fill": "Fill in the blanks"}


def _courses():
    return gyms.guest_view(gyms._board().store, "library", _outlines)


def _outlines(store, sources):
    courses = {}
    for gym, (doc, _) in sources.items():
        rows = catalog.browse(store, gym, doc, published_only=True)
        steps = [p for p in rows if p["kind"] in kinds.KINDS and packages.SLUG.fullmatch(p["slug"] or "")]
        if steps:
            steps.sort(key=lambda p: p["order"] or 0)
            courses[gym] = (doc, steps)
    return courses


def _papers():
    return [p for p in papers.published_papers()["papers"] if re.fullmatch(r"[\w-]+", p["id"])]


def _indexable_step(gym, step, allowed):
    # A chapter introduction alone isn't a distinct public reading.
    return (step["slug"] in allowed or bool((step.get("summary") or "").strip())
            or (gym, step["slug"]) in EXAMPLES)


def _course_reader(gym):
    """Only link a bundled edition from a published course with public access."""
    for path, page in ((study.PATH, study.PAGE), (study.CPU_PATH, study.CPU), (study.MEMORY_PATH, study.MEMORY)):
        if page and path == f"/study/{gym}" and not previews.limited(gym):
            return path
    return None


def public_paths():
    yield "/gyms"
    courses = _courses()
    for gym, (_, steps) in courses.items():
        yield f"/gyms/{gym}"
        allowed = previews.samples(gym, steps)
        for step in steps:
            if _indexable_step(gym, step, allowed):
                yield f'/gyms/{gym}/{step["slug"]}'
        if reader := _course_reader(gym):
            yield reader
    if study.PAPERS:
        yield study.PAPERS_PATH
    yield "/papers"
    for paper in _papers():
        yield f'/papers/{paper["id"]}'


def _snippet(value):
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", value or "")
    text = " ".join(text.replace("**", "").replace("`", "").split())
    if len(text) <= 165:
        return text
    sentence = text[:162].rpartition(". ")[0]
    return sentence + "." if len(sentence) > 65 else text[:162].rsplit(" ", 1)[0] + "…"


def _markdown(text):
    # Use ordinary links even when following a cross-reference in a lesson.
    text = re.sub(r"\]\(/?#/gym/([\w-]+)(/[\w-]+)?\)", r"](/gyms/\1\2)", text or "")
    # The member router merges the FlashAttention course and its kernel lab.
    text = re.sub(r"\]\(/gyms/flash-attention/(fa[1-4]|fp16_tiles|hopper|blackwell|forward|backward|shard_merge_triton)\)", r"](/gyms/flash-kernels/\1)", text)
    text = text.replace("](#/gyms/gpu-design)", "](/gyms?view=gpu-design)")
    text = text.replace("](#/gym/flash-attention/study/", "](/study/flash-attention#")
    # Never send raw HTML as markup. The app's sanitized renderer enhances diagrams,
    # callouts and math when JS is available. The HTML alone contains the full reading.
    # Restore only the two fixed self-check labels in the no-JavaScript reader.
    rendered = _md.render(text)
    rendered = re.sub(
        r"<p>&lt;details&gt;&lt;summary&gt;(Show the reasoning|Check your answer)&lt;/summary&gt;</p>(.*?)<p>&lt;/details&gt;</p>",
        r"<details><summary>\1</summary>\2</details>", rendered, flags=re.S,
    )
    return f'<div class="markdown">{rendered}</div>'


def _page(path, title, description, content, *, status=200, index=True, reader=None, **data):
    # Start with the same styles, asset hashes and scripts as the signed-in board.
    # Keep the article and crawlable links in place until the interactive view is ready.
    name = title + " · GymHub"
    head = seo.head_tags(path, name, _snippet(description), index=index and status == 200)
    member = "#" + path.replace("/gyms/", "/gym/", 1)
    html = gyms.guest_html().replace("<title>GymHub</title>", head, 1)
    if reader:
        # The interactive library replaces the main article. Keep this link available after it loads.
        nav = '<nav class="footer-links">'
        label = "December 15 paper collection" if reader == study.PAPERS_PATH else "Read the offline edition"
        html = html.replace(nav, nav + f'<a href="{escape(reader)}">{label}</a> ', 1)
    html = (html.replace("<body>", '<body class="guest-mode signed-out public-library">')
            .replace('<script src=', '<script defer src=')
            .replace('href="#/"', 'href="/guest"').replace('href="#/plans"', 'href="/guest#/plans"')
            .replace('href="#/gyms"', 'href="/gyms"').replace('href="#/papers"', 'href="/papers"')
            .replace('id="runner-pill"', 'id="runner-pill" hidden')
            .replace('class="user"></span>', f'class="user"><a class="button" href="/?signin=1{escape(member)}">Sign in</a></span>'))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    article = f'<main id="view">{content}</main><script type="application/json" id="library-data">{payload}</script>'
    html = html.replace('<main id="view"></main>', article)
    return HTMLResponse(html, status_code=status, headers={"Cache-Control": "no-cache"})


def _select(doc, fields):
    return {key: doc[key] for key in fields if key in doc}


def _catalog(courses, current=None):
    """Only include the outlines needed for this page. Never serialize store rows directly."""
    ids = {current}
    if current in ("flash-attention", "flash-kernels"):
        ids.update(("flash-attention", "flash-kernels"))
    if current in ("gpu-interview", "pytorch-numpy", "llm-fundamentals", "cuda"):
        ids.add("distributed-gpu")
    result = []
    listed = {gym: doc for gym, (doc, _) in courses.items()}
    for gym, (doc, steps) in courses.items():
        if current and gym not in ids:
            continue
        fields = ("description", "langs", "tracks", "levels", "sources", "requires", "order")
        allowed = previews.samples(gym, steps)
        rows = [_select(step, ("slug", "kind", "warmup", "track", "minutes", "summary", "langs", "difficulty", "order"))
                | {"title": _title(step), "locked": step["slug"] not in allowed} for step in steps]
        result.append(dict(_select(doc, fields), id=gym, title=doc.get("title") or gym, visibility="public",
                           preview=len(allowed) < len(steps),
                           sample_sections=_sample_sections(gym, steps, allowed),
                           problems=len(rows), problem_list=rows, path=gyms._board().course_links(gym, doc, listed)))
    return result


@router.get("/api/guest/courses/access")
def guest_access(activity: list[str] = Query(max_length=20)):
    """The home page needs access labels for a handful of labs, not the entire search index."""
    wanted = {}
    for key in activity:
        gym, _, slug = key.partition("/")
        wanted.setdefault(gym, set()).add(slug)
    courses = _courses()
    access = {}
    for gym, slugs in wanted.items():
        if gym not in courses:
            continue
        _, steps = courses[gym]
        allowed = previews.samples(gym, steps)
        for step in steps:
            slug = step["slug"]
            if slug in slugs:
                access[f"{gym}/{slug}"] = slug in allowed
    return {"access": access}


@router.get("/api/guest/courses/search")
def search_catalog():
    """Home search spans the full library, including courses without Python examples."""
    fields = ("slug", "kind", "minutes", "track", "difficulty")
    result = []
    for gym, (doc, steps) in _courses().items():
        allowed = previews.samples(gym, steps)
        result.append({"id": gym, "title": doc.get("title") or gym, "langs": doc.get("langs") or [],
                       "preview": len(allowed) < len(steps),
                       "steps": [_select(s, fields) | {"title": _title(s), "locked": s["slug"] not in allowed}
                                 for s in steps]})
    return {"courses": result}


def _problem(gym, step, version):
    slug = step["slug"]
    p = gyms._board().store.get("problems", problem_id(gym, slug))
    if (not p or p.get("gym") != gym or p.get("slug") != slug or not gymversions.is_live(p, version)
            or p.get("kind") != step["kind"]):
        raise HTTPException(404, "Not found")
    return p


@router.post("/api/guest/courses/{gym}/{slug}/check")
def check(gym: str, slug: str, body: gyms.Answer):
    """Stateless practice only. No submissions, jobs, essay grading or model calls."""
    doc, steps = _courses().get(gym, ({}, []))
    step = next((s for s in steps if s["slug"] == slug and s["kind"] in kinds.REVEALABLE), None)
    if not step:
        raise HTTPException(404, "Not found")
    if slug not in previews.samples(gym, steps):
        raise HTTPException(401, "Sign in to practice this activity.")
    p = _problem(gym, step, doc["version"])
    key = gymversions.answer_key(gyms._board().store, gym, slug, doc, p)
    if (not key.get("key") or key.get("version") != p["version"] or key.get("kind") != p["kind"]
            or key.get("gym") != gym or key.get("slug") != slug):
        raise HTTPException(404, "Practice check unavailable")
    if len(json.dumps(body.response, ensure_ascii=False)) > kinds.MAX_RESPONSE:
        raise HTTPException(400, "Response too long")
    if isinstance(body.response, dict) and not all(isinstance(v, str) for v in body.response.values()):
        raise HTTPException(400, "Invalid answer")
    try:
        return kinds.grade(p["kind"], p, key["key"], body.response, ai=False)
    except kinds.BadResponse as error:
        raise HTTPException(400, str(error)) from error


# Expand the short picker names on public pages, preserving custom board titles.
_COURSE_HEADINGS = {
    ("rust", "Rust"): "Rust exercises on ownership, borrowing and traits",
    ("golang", "Go"): "Go (Golang) programming course with browser labs",
    ("rattle", "Rattle"): "Rattle programming and formal verification with AnTT",
}


def _card(path, label, title, summary):
    return f"""<a class="panel library-card" id="{path.rsplit("/", 1)[-1]}" href="{path}">
        <small>{escape(label)}</small><h2>{escape(title)}</h2><p>{escape(_snippet(summary))}</p></a>"""


@router.get("/gyms", response_class=HTMLResponse)
def library():
    courses = _courses()
    cards = []
    for gym, (doc, steps) in sorted(courses.items(), key=lambda item: item[1][0].get("title") or item[0]):
        label = f'{len(steps)} {"activity" if len(steps) == 1 else "activities"}'
        label += " · Preview" if previews.limited(gym) else " · Open course"
        title = doc.get("title") or gym
        cards.append(_card(f"/gyms/{gym}", label, _COURSE_HEADINGS.get((gym, title), title), doc.get("description")))
    intro = ("Explore Rust, Go (Golang) and Rattle coding labs, practice machine learning interviews "
             "or write GPU kernels in CUDA and Triton. Try sample lessons as a guest.")
    return _page("/gyms", "Programming courses and machine learning exercises", intro, f"""
        <h1>Programming courses and machine learning exercises</h1><p>{intro}</p>
        <nav class="library-links"><a href="/guest#/plans/numpy">NumPy lab</a><a href="/papers">Paper guides</a></nav>
        <div class="library-grid">{''.join(cards) or '<p>No courses are published yet.</p>'}</div>""", gyms=_catalog(courses))


def _title(step):
    return step.get("title") or step["slug"]


@router.get("/gyms/{gym}/", include_in_schema=False)
@router.get("/gyms/{gym}/{slug}/", include_in_schema=False)
def canonical_course(request: Request, gym: str):
    slug = request.path_params.get("slug")
    entry = _courses().get(gym)
    if not entry or (slug and not any(step["slug"] == slug for step in entry[1])):
        raise HTTPException(404, "Not found")
    path = f"/gyms/{gym}" + (f"/{slug}" if slug else "")
    query = request.url.query
    return RedirectResponse(path + ("?" + query if query else ""), status_code=308)


@router.get("/gyms/{gym}", response_class=HTMLResponse)
def outline(gym: str):
    return course(gym, "")


@router.get("/gyms/{gym}/{slug}", response_class=HTMLResponse)
def course(gym: str, slug: str):
    if not packages.GYM_ID.fullmatch(gym) or (slug and not packages.SLUG.fullmatch(slug)):
        raise HTTPException(404, "Not found")
    path = f"/gyms/{gym}"
    missing = '<h1>Page unavailable</h1><p>Sign in if you have access, or <a href="/gyms">browse public courses</a>.</p>'
    courses = _courses()
    entry = courses.get(gym)
    if not entry:
        return _page(path + ("/" + slug if slug else ""), "Page unavailable", "", missing, status=404)
    doc, steps = entry
    title = doc.get("title") or gym
    if slug:
        index = next((i for i, step in enumerate(steps) if step["slug"] == slug), None)
        if index is None:
            return _page(path + "/" + slug, "Page unavailable", "", missing, status=404)
        allowed = previews.samples(gym, steps)
        if slug not in allowed:
            return _preview(gym, title, doc, steps, index, allowed)
        p = _problem(gym, steps[index], doc["version"])
        return _exercise(path, title, steps, index, p, _catalog(courses, gym))
    return _outline(gym, title, doc, steps, _catalog(courses, gym))


def _sample_sections(gym, steps, allowed):
    entries = {}
    if len(allowed) < len(steps):
        for step in steps:
            if step["slug"] in allowed and (label := previews.section(gym, step)):
                entries.setdefault(label, step["slug"])
    return entries


def _preview(gym, title, doc, steps, index, allowed):
    """A public summary with stable links. Never send the locked exercise to the client."""
    path = f"/gyms/{gym}"
    step = steps[index]
    name = _title(step)
    track = step.get("track")
    summary = (step.get("summary") or "").strip()
    example = EXAMPLES.get((gym, step["slug"]), "")
    if not summary and example:
        summary, _, example = example.partition("\n\n")
    if not summary:
        summary = next((t.get("summary") for t in doc.get("tracks") or []
                        if t["name"] == track), None) or doc.get("description") or title
    reading = _markdown(summary)
    if example:
        reading += "<h2>Worked example</h2>" + _markdown(example)
    meta = [LABEL[step["kind"]], track, f'{step["minutes"]} min' if step.get("minutes") else None]
    sections = {slug: label for label, slug in _sample_sections(gym, steps, allowed).items()}
    samples = []
    for sample in steps:
        slug = sample["slug"]
        if slug in allowed:
            if slug in sections:
                samples.append(f"<h3>{escape(sections[slug])}</h3>")
            samples.append(f'<a class="library-row" href="{path}/{slug}">{escape(_title(sample))}</a>')
    href = f'/?signin=1#/gym/{gym}/{step["slug"]}'
    # Link neighboring readings in the same topic, even deep in a long syllabus.
    related = []
    for direction, label in ((-1, "← Previous preview"), (1, "Next preview →")):
        i = index + direction
        while 0 <= i < len(steps) and steps[i].get("track") == track:
            other = steps[i]
            if other["slug"] not in allowed and _indexable_step(gym, other, allowed):
                related.append(f'<a href="{path}/{other["slug"]}"><small>{label}</small>{escape(_title(other))}</a>')
                break
            i += direction
    links = f'<nav class="library-next">{"".join(related)}</nav>' if related else ""
    content = f"""<article class="panel">
        <a href="{path}">← {escape(title)}</a>
        <p class="library-meta">{escape(" · ".join(filter(None, meta)))}</p>
        <h1>{escape(name)}</h1>{reading}
        <section class="preview-offer">
          <h2>Continue with a free account</h2>
          <p>Unlock all {len(steps)} activities in {escape(title)}. New progress saves to your account.
          Guest work stays in this browser.</p>
          <a class="button" href="{href}">Sign up or sign in</a>
        </section>{links}
        <h2>Try this course without an account</h2>{''.join(samples)}
        <a class="library-row" href="{path}">View the full outline →</a></article>"""
    return _page(path + "/" + step["slug"], name + " · " + title, summary, content,
                 index=_indexable_step(gym, step, allowed))


def _outline(gym, title, doc, steps, gyms_data):
    path = f"/gyms/{gym}"
    rows = []
    allowed = previews.samples(gym, steps)
    if gym == "pytorch-numpy" and "idioms_lesson" in allowed:
        lessons = sum(step["kind"] == "lesson" for step in steps)
        rows.append(f'<p>{len(steps)} activities · {lessons} lessons · {len(steps) - lessons} graded exercises</p>')
        rows.append(f'<nav class="library-links"><a href="{path}/idioms_lesson">Idioms index</a>'
                    '<a href="/static/numpy-pytorch-idioms.ipynb" download>Download the idioms notebook</a></nav>')
    for label, slug in _sample_sections(gym, steps, allowed).items():
        rows.append(f'<a class="library-row" href="{path}/{slug}">Preview {escape(label)} →</a>')
    summaries = {t["name"]: t.get("summary") for t in doc.get("tracks") or []}
    track = None
    for step in steps:
        if step["track"] and track != step["track"]:
            track = step["track"]
            rows.append(f'<h2>{escape(track)}</h2>')
            if summaries.get(track):
                rows.append(_markdown(summaries[track]))
        access = " · Sign in" if step["slug"] not in allowed else ""
        rows.append(f"""<a class="library-row" href="{path}/{step['slug']}">
            <span>{escape(_title(step))}</span><small>{LABEL[step['kind']]}{access}</small></a>""")
    sources = "".join(f'<li><a href="{escape(s["url"])}">{escape(s["title"])}</a></li>'
                      for s in doc.get("sources") or [] if s.get("url", "").startswith(("http://", "https://")))
    if sources:
        rows.append(f'<h2>Further reading</h2><ul>{sources}</ul>')
    description = doc.get("description") or f"Explore {len(steps)} activities in {title}."
    heading = _COURSE_HEADINGS.get((gym, title), title)
    if heading != title:
        for entry in gyms_data:
            if entry["id"] == gym:
                entry["public_heading"] = heading
    return _page(path, heading, description, f"""<article class="panel">
        <a href="/gyms">← All courses</a><h1>{escape(heading)}</h1>{_markdown(description)}
        {''.join(rows)}</article>""", gyms=gyms_data, reader=_course_reader(gym))


def _prompt(p):
    kind = p["kind"]
    if kind == "code":
        starters = "".join(f'<h2>Starter code · {escape(lang)}</h2><pre><code>{escape(code)}</code></pre>'
                           for lang, code in (p.get("starters") or {}).items())
        if not gymversions.guest_activity(p, p["version"]):
            return starters
        rows = []
        for case in json.loads(p["examples"])["cases"]:
            if isinstance(case, dict) and "args" in case and "expected" in case:
                args = json.dumps(case["args"], ensure_ascii=False)
                expected = json.dumps(case["expected"], ensure_ascii=False)
                rows.append(f'<pre>{escape(args)} → {escape(expected)}</pre>')
        if rows:
            starters += '<details><summary>Example inputs and outputs</summary>' + "".join(rows) + '</details>'
        return starters
    if kind == "fill":
        text = kinds.BLANK.sub("______", p["text"])
        return f'<pre>{escape(text)}</pre>' if p.get("code") else _markdown(text)
    fields = {"choice": ["choices"], "match": ["prompts", "options"], "order": ["items"], "checklist": ["items"]}
    parts = []
    for key in fields.get(kind, []):
        items = "".join(f'<li>{_markdown(item if isinstance(item, str) else item["text"])}</li>' for item in p[key])
        parts.append(f"<ol>{items}</ol>")
    return "".join(parts)


def _exercise(path, course_title, steps, index, p, gyms_data):
    title = _title(p)
    statement = p.get("statement") or ""
    if statement.partition("\n")[0].strip() == "# " + title:
        statement = statement.partition("\n")[2].lstrip()
    hints = "".join(f'<details><summary>Hint {i}</summary>{_markdown(h)}</details>'
                    for i, h in enumerate(p.get("hints") or [], 1))
    problem = _select(p, kinds.PUBLIC_FIELDS | {"slug", "kind", "statement", "hints", "starters", "difficulty",
                                               "track", "benchable", "langs", "summary"})
    problem["title"] = title
    if p["kind"] == "code":
        problem["langs"] = p.get("langs") or list(p.get("starters") or {})
        if gymversions.guest_activity(p, p["version"]):
            problem["examples"] = p["examples"]
    links = []
    for offset, label in ((-1, "← Previous"), (1, "Next →")):
        if 0 <= index + offset < len(steps):
            other = steps[index + offset]
            links.append(f'<a href="{path}/{other["slug"]}"><small>{label}</small>{escape(_title(other))}</a>')
    extra = " tensor-idioms" if path == "/gyms/pytorch-numpy" and p["slug"] == "idioms_lesson" else ""
    content = f"""<article class="panel{extra}">
        <a href="{path}">← {escape(course_title)}</a>
        <p class="library-meta">{LABEL[p['kind']]} · {index + 1} of {len(steps)}</p>
        <h1>{escape(title)}</h1>{_markdown(statement)}
        <section class="markdown">{_prompt(p)}</section>{hints}
        <nav class="library-next">{''.join(links)}</nav></article>"""
    return _page(path + "/" + p["slug"], title + " · " + course_title, p.get("summary") or statement or title, content,
                 gyms=gyms_data, problem=problem)


@router.get("/papers", response_class=HTMLResponse)
def paper_list():
    guides = _papers()
    cards = "".join(_card("/papers/" + p["id"], p["topic"] or "Paper", p["title"], p["blurb"]) for p in guides)
    return _page("/papers", "Research paper guides", "Read guided explanations and test your understanding.", f"""
        <h1>Research paper guides</h1>
        <p><a href="/guest#/papers/flash-attention">Explore the interactive FlashAttention guide →</a></p>
        <div class="library-grid">{cards}</div>""", papers=guides,
        reader=study.PAPERS_PATH if study.PAPERS else None)


@router.get("/papers/{paper_id}", response_class=HTMLResponse)
def paper_page(paper_id: str):
    if not re.fullmatch(r"[\w-]+", paper_id):
        raise HTTPException(404, "Not found")
    paper = papers.published_paper(paper_id)
    title = paper.get("full") or paper["title"]
    parts = [f'<a href="/papers">← All paper guides</a><h1>{escape(title)}</h1>',
             f'<p>{escape(paper.get("authors") or "")}</p>', _markdown(paper.get("blurb"))]
    arxiv = paper.get("arxiv") or ""
    valid_arxiv = re.fullmatch(r"\d{4}\.\d{4,5}", arxiv)
    if valid_arxiv:
        parts.append(f'<a href="https://arxiv.org/abs/{arxiv}">Read the paper on arXiv ↗</a>')
    for step in paper["steps"]:
        parts.append(f'<h2>{escape(step["title"])}</h2>{_markdown(step.get("aid"))}')
        if valid_arxiv:
            for label, page in step.get("read") or []:
                href = f"https://arxiv.org/pdf/{arxiv}#page={int(page)}"
                parts.append(f'<p><a href="{href}">{escape(label)} · p. {int(page)} ↗</a></p>')
        check = step.get("check") or {}
        if check.get("prompt"):
            choices = "".join(f"<li>{escape(label)}</li>" for label, _ in check.get("choices") or [])
            options = f"<ol>{choices}</ol>" if choices else ""
            parts.append(f'<blockquote>{escape(check["prompt"])}{options}</blockquote>')
    return _page("/papers/" + paper_id, title, paper.get("blurb") or title, '<article class="panel">' + "".join(parts) + '</article>', paper=paper)
