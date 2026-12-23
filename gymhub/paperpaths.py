"""Paper paths from any arXiv paper: fetch the PDF, let a model draft the path, keep only what the PDF backs.

A paper path is the reader the Papers page shows (gymhub/board/static/papers.js): a few short steps, each with
links to the exact PDF pages, a plain-words reading aid, the authors' claims kept apart from that aid, and a
check; the last step is recall without notes. FlashAttention's path is written by hand. This module drafts the
rest so that adding a paper costs one model call (about $0.10-0.30) and a human look, not an afternoon.

    ids = parse_ids(text)                  # arXiv ids from links, a Hugging Face digest, or bare ids
    paper = fetch(arxiv_id)                # metadata + one text string per PDF page (pypdf)
    path, report = draft(paper, provider)  # the model's draft, then verify() against the page texts

What verify() enforces, so a wrong page or an invented number never reaches a learner:
- every claim carries a quote that appears word for word on the page it cites, and every number in the claim
  appears on that page; otherwise the claim is dropped (the report lists it);
- every "In the paper" link names a phrase (a heading or caption) found on that page; otherwise it is dropped;
- every check is well formed: one right choice among 3-5, or a number with a tolerance; choices are shuffled.
The reading aids are the model's explanation and are labelled as such on the page; an admin reviews the draft
before it is published (gymhub/board/papers.py).
"""

from __future__ import annotations

import io
import json
import math
import random
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

import httpx

ARXIV_ID = re.compile(r"(?<![\w.])(\d{4}\.\d{4,5})(?:v\d+)?(?![\w])")
USER_AGENT = "GymHub paper reader (+https://gymhub.dev)"
MAX_PDF_BYTES = 100 * 1024 * 1024  # image-model papers run to 50+ MB
PROMPT_CHARS = 200_000  # about 50k tokens of page text; longer papers lose their last pages (usually appendices)
MIN_QUOTE = 20  # letters and digits a quote needs to count as evidence


@dataclass
class Paper:
    arxiv: str
    title: str
    authors: list[str]
    abstract: str
    published: str = ""
    pages: list[str] = field(default_factory=list)  # pages[0] is page 1

    @property
    def pdf(self) -> str:
        return f"https://arxiv.org/pdf/{self.arxiv}"


# ---- finding and fetching papers -------------------------------------------------------------------------------

def parse_ids(text: str) -> list[str]:
    """arXiv ids in the order they appear, without duplicates or versions: arxiv.org/abs|pdf links, Hugging Face
    paper links (huggingface.co/papers/<id>), alphaxiv links and bare ids all work."""
    seen: list[str] = []
    for match in ARXIV_ID.finditer(text or ""):
        if match.group(1) not in seen:
            seen.append(match.group(1))
    return seen


def _client() -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(60, connect=15), follow_redirects=True, headers={"User-Agent": USER_AGENT})


def _get(client: httpx.Client, url: str, tries: int = 4, **kw) -> httpx.Response:
    """GET with a few spaced retries: arXiv answers 429 or stalls when several papers are fetched in a row."""
    for attempt in range(tries):
        try:
            reply = client.get(url, **kw)
            if reply.status_code not in (429, 502, 503, 504) or attempt == tries - 1:
                reply.raise_for_status()
                return reply
        except httpx.TransportError:
            if attempt == tries - 1:
                raise
        time.sleep(5 * 2 ** attempt)
    raise AssertionError("unreachable")


def metadata(arxiv_id: str, client: httpx.Client) -> dict:
    reply = _get(client, "https://export.arxiv.org/api/query", params={"id_list": arxiv_id, "max_results": 1})
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entry = ET.fromstring(reply.content).find("a:entry", ns)
    title = entry.findtext("a:title", "", ns) if entry is not None else ""
    if entry is None or not title.strip() or entry.findtext("a:id", "", ns).endswith("/api/errors"):
        raise LookupError(f"arXiv has no paper {arxiv_id}")
    squash = lambda s: re.sub(r"\s+", " ", s or "").strip()  # noqa: E731
    return {"title": squash(title), "abstract": squash(entry.findtext("a:summary", "", ns)),
            "published": (entry.findtext("a:published", "", ns) or "")[:10],
            "authors": [squash(a.findtext("a:name", "", ns)) for a in entry.findall("a:author", ns)]}


def page_texts(pdf: bytes) -> list[str]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf))
    pages = []
    for page in reader.pages:
        try:
            pages.append(re.sub(r"[\ud800-\udfff]", "", page.extract_text() or ""))  # lone surrogates from math fonts
        except Exception:  # noqa: BLE001 - one broken page should not lose the paper
            pages.append("")
    return pages


def download(arxiv_id: str, client: httpx.Client) -> bytes:
    with client.stream("GET", f"https://arxiv.org/pdf/{arxiv_id}") as reply:
        reply.raise_for_status()
        chunks, size = [], 0
        for chunk in reply.iter_bytes():
            size += len(chunk)
            if size > MAX_PDF_BYTES:
                raise ValueError("The PDF is larger than 100 MB")
            chunks.append(chunk)
    pdf = b"".join(chunks)
    if not pdf.startswith(b"%PDF"):
        raise ValueError("arXiv did not return a PDF")
    return pdf


def fetch(arxiv_id: str, client: httpx.Client | None = None) -> Paper:
    client = client or _client()
    return from_pdf(arxiv_id, metadata(arxiv_id, client), download(arxiv_id, client))


def from_pdf(arxiv_id: str, meta: dict, pdf: bytes) -> Paper:
    pages = page_texts(pdf)
    if sum(len(p) for p in pages) < 2000:
        raise ValueError("The PDF has almost no extractable text (scanned?)")
    return Paper(arxiv_id, meta["title"], meta["authors"], meta["abstract"], meta["published"], pages)


# ---- the model's draft -----------------------------------------------------------------------------------------

SYSTEM = """You write a "paper path" for GymHub: a reader that helps an engineer understand one research paper in
30-60 minutes and then check themselves. You get the paper's text page by page, marked [Page N].

Return ONLY one JSON object, no prose around it:
{
  "short": "short title, at most 40 characters (the model or method name)",
  "topic": "one of: ai-infra, llm, agents, robotics, vision, audio, medical, evaluation, other",
  "blurb": "one or two plain sentences: what the paper does and why a reader would care",
  "steps": [ 4 or 5 steps, see below ]
}

Steps, in this order:
1. id "problem": the problem and the core idea, in plain words.
2. id "method": the key figure, equation or algorithm, explained (put the main equation in LaTeX $$...$$ if there is one).
3. id "results": what the authors measured and what it does and does not show.
4. id "new": what is actually new compared with prior work the paper cites; say plainly what is incremental.
5. id "recall": a recall question answered without notes. Set "recall": true, no "read", no "claims".

Each step:
{
  "id": "...", "title": "short title", "minutes": 3-15,
  "read": [{"label": "Section 3.1, ...", "page": N, "find": "verbatim heading or caption text on page N"}],
  "aid": "markdown, 80-220 words, your explanation in plain words. Concrete numbers from the paper are fine.",
  "claims": [{"text": "the authors' claim in one sentence", "page": N, "quote": "verbatim sentence fragment from page N, 8-40 words, that states it"}],
  "check": {...}
}

Checks test understanding, not trivia. Two kinds:
  {"kind": "choice", "prompt": "...", "choices": [["answer text", true], ["wrong but plausible", false], ...3-5 total, exactly one true], "why": "one or two sentences"}
  {"kind": "number", "prompt": "...", "answer": 6.0, "tolerance": 0.05, "why": "...", "hint": "what to reconsider if wrong"}
Prefer "predict the result" and "why does X happen" questions. A number check must be computable from the step
(say how many decimals). The recall question uses a new situation or numbers not shown in the steps.

Rules:
- Quotes and "find" phrases must be copied exactly from the cited page's text (same words, same numbers). If you
  cannot find a verbatim quote for a claim, leave the claim out. 1-4 claims for steps 1-4 (step 2 may have 0).
- Claims are the authors' statements; do not endorse them. Your own explanation goes in "aid".
- Write for an engineer, plain words, no hype. Do not invent numbers or results that are not in the text.
- Page numbers are the [Page N] markers, not the numbers printed in the paper.
"""


def from_pages_text(text: str, arxiv: str | None = None) -> Paper:
    """The Paper that `pages` printed (prompt_text's format), so a draft can be checked offline."""
    meta = dict(re.findall(r"^(Title|Authors|arXiv|Abstract): (.*)$", text.split("[Page 1]")[0], re.M))
    pages = [p.strip() for p in re.split(r"^\[Page \d+\]\n", text, flags=re.M)[1:]]
    authors = [a.strip() for a in meta.get("Authors", "").removesuffix(" et al.").split(",") if a.strip()]
    return Paper(arxiv or meta.get("arXiv", ""), meta.get("Title", ""), authors, meta.get("Abstract", ""), "", pages)


def prompt_text(paper: Paper, limit: int = PROMPT_CHARS) -> str:
    head = (f"Title: {paper.title}\nAuthors: {', '.join(paper.authors[:12])}{' et al.' if len(paper.authors) > 12 else ''}\n"
            f"arXiv: {paper.arxiv}\nAbstract: {paper.abstract}\n\n")
    parts, used = [], len(head)
    for n, text in enumerate(paper.pages, 1):
        block = f"[Page {n}]\n{text.strip()}\n\n"
        if used + len(block) > limit:
            parts.append(f"[Pages {n}-{len(paper.pages)} left out for length]\n")
            break
        parts.append(block)
        used += len(block)
    return head + "".join(parts)


def parse_json(text: str) -> dict:
    found = re.search(r"\{.*\}", text or "", re.S)
    if not found:
        raise ValueError("The model returned no JSON")
    value = json.loads(found.group(0))
    if not isinstance(value, dict):
        raise ValueError("The model returned no JSON object")
    return value


# ---- checking the draft against the PDF ------------------------------------------------------------------------

def _plain(text: str) -> str:
    """Letters and digits only, lowercased: PDF text extraction loses and adds spaces, hyphens and ligatures."""
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = re.sub(r"-\s*\n\s*", "", text)  # words hyphenated across lines
    return re.sub(r"[^0-9a-z]+", "", text)


def _numbers(text: str) -> set[str]:
    return {n.rstrip(".").replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", unicodedata.normalize("NFKC", text or ""))}


def on_page(phrase: str, pages: list[str], page: int) -> bool:
    if not isinstance(page, int) or not 1 <= page <= len(pages):
        return False
    needle = _plain(phrase)
    return bool(needle) and needle in _plain(pages[page - 1])


def claim_ok(claim: dict, pages: list[str]) -> str | None:
    """None when the claim is backed by its page, else why not."""
    page, quote, text = claim.get("page"), str(claim.get("quote") or ""), str(claim.get("text") or "")
    if not text.strip():
        return "no claim text"
    if len(_plain(quote)) < MIN_QUOTE:
        return "quote too short"
    if not on_page(quote, pages, page):
        return f"quote not found on page {page}"
    page_numbers = _numbers(pages[page - 1])
    missing = sorted(n for n in _numbers(text) if n not in page_numbers)
    if missing:
        return "numbers not on the page: " + ", ".join(missing)
    return None


def _check_ok(check: dict) -> str | None:
    if not isinstance(check, dict) or not str(check.get("prompt") or "").strip() or not str(check.get("why") or "").strip():
        return "check needs a prompt and a why"
    if check.get("kind") == "choice":
        choices = check.get("choices")
        if not isinstance(choices, list) or not 3 <= len(choices) <= 5:
            return "a choice check needs 3-5 choices"
        if any(not (isinstance(c, list) and len(c) == 2 and isinstance(c[0], str) and c[0].strip() and isinstance(c[1], bool))
               for c in choices):
            return "choices must be [text, true|false]"
        if sum(c[1] for c in choices) != 1:
            return "exactly one choice must be right"
        return None
    if check.get("kind") == "number":
        answer, tolerance = check.get("answer"), check.get("tolerance")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in (answer, tolerance)) or tolerance < 0:
            return "a number check needs a numeric answer and tolerance"
        return None
    return "unknown check kind"


def _slug(text: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower())).strip("-")[:48].strip("-")


def verify(paper: Paper, raw: dict, seed: str | None = None) -> tuple[dict, dict]:
    """The publishable path and a report of everything dropped. Raises ValueError when too little survives."""
    pages = paper.pages
    rng = random.Random(seed or paper.arxiv)
    report = {"claims_kept": 0, "claims_dropped": [], "links_dropped": [], "steps_dropped": []}
    steps = []
    for index, step in enumerate(raw.get("steps") or []):
        if not isinstance(step, dict):
            continue
        sid = _slug(str(step.get("id") or "")) or f"step-{index + 1}"
        problem = _check_ok(step.get("check"))
        if problem:
            report["steps_dropped"].append({"step": sid, "why": problem})
            continue
        recall = bool(step.get("recall"))
        read = []
        for link in [] if recall else step.get("read") or []:
            label, page = str((link or {}).get("label") or "").strip(), (link or {}).get("page")
            if label and on_page(str(link.get("find") or label), pages, page):
                read.append([label[:120], page])
            else:
                report["links_dropped"].append({"step": sid, "label": label, "page": page})
        claims = []
        for claim in [] if recall else step.get("claims") or []:
            claim = claim if isinstance(claim, dict) else {}
            why = claim_ok(claim, pages)
            if why:
                report["claims_dropped"].append({"step": sid, "text": str(claim.get("text", ""))[:300], "page": claim.get("page"), "why": why})
                continue
            claims.append([str(claim["text"]).strip()[:400], claim["page"], re.sub(r"\s+", " ", str(claim["quote"])).strip()[:400]])
            report["claims_kept"] += 1
        check = dict(step["check"])
        out_check = {"kind": check["kind"], "prompt": str(check["prompt"]).strip(), "why": str(check["why"]).strip()}
        if check["kind"] == "choice":
            choices = [[str(text).strip(), ok] for text, ok in check["choices"]]
            rng.shuffle(choices)
            out_check["choices"] = choices
        else:
            out_check.update(answer=float(check["answer"]), tolerance=float(check["tolerance"]))
        if str(check.get("hint") or "").strip():
            out_check["hint"] = str(check["hint"]).strip()[:300]
        extra = {}
        prediction = step.get("prediction")
        if sid == "results" and claims and isinstance(prediction, dict):
            options = prediction.get("options")
            correct = prediction.get("correct")
            if (isinstance(options, list) and len(options) == 2 and type(correct) is int and correct in (0, 1)
                    and all(isinstance(v, str) and v.strip() and len(v) <= 600
                            for v in [*options, prediction.get("why"), prediction.get("prompt")])
                    and options[0].strip().casefold() != options[1].strip().casefold()):
                if rng.randrange(2):
                    options, correct = options[::-1], 1 - correct
                extra["prediction"] = dict(prompt=prediction["prompt"], options=options, correct=correct, why=prediction["why"])
        minutes = step.get("minutes")
        steps.append({**extra, "id": sid, "title": str(step.get("title") or sid).strip()[:80],
                      "minutes": int(minutes) if isinstance(minutes, (int, float)) and 1 <= minutes <= 30 else 8,
                      **({"recall": True} if recall else {"read": read, "claims": claims}),
                      "aid": str(step.get("aid") or "").strip(), "check": out_check})
    ids = [s["id"] for s in steps]
    if len(set(ids)) != len(ids):
        raise ValueError("Two steps share an id")
    reading = [s for s in steps if not s.get("recall")]
    if len(reading) < 3 or not any(s.get("recall") for s in steps):
        raise ValueError("The draft needs at least three reading steps and a recall step after checking")
    if not any(s["read"] for s in reading):
        raise ValueError("No page link in the draft matched the PDF")
    if steps[-1].get("recall") is not True:  # recall last
        steps = reading + [s for s in steps if s.get("recall")][:1]
    short = str(raw.get("short") or "").strip()[:60] or paper.title[:60]
    path = {
        "id": _slug(short) or _slug(paper.arxiv),
        "title": short, "full": paper.title,
        "authors": _authors(paper.authors) + (f" · {paper.published[:4]}" if paper.published else ""),
        "arxiv": paper.arxiv, "pdf": paper.pdf,
        "topic": str(raw.get("topic") or "other").strip()[:20],
        "blurb": str(raw.get("blurb") or "").strip()[:400] or paper.abstract[:300],
        "claimsNote": "(as stated in the paper; quotes checked against the PDF, results not re-run by GymHub)",
        "steps": steps,
    }
    report["pages"] = len(pages)
    return path, report


def _authors(names: list[str]) -> str:
    names = [n for n in names if n.strip(" :")]  # arXiv lists a team as "DeepSeek-AI, :, First Author"
    if len(names) <= 3:
        return ", ".join(names) or "Unknown authors"
    return f"{names[0]}, {names[1]} et al."


def draft(paper: Paper, provider, complete=None, max_tokens: int = 12000) -> tuple[dict, dict]:
    """One model call, then verify(). Returns (path, report); report has the model, tokens and cost."""
    from gymhub import llm

    complete = complete or llm.complete
    reply = complete(provider, SYSTEM, prompt_text(paper), max_tokens=max_tokens, effort="balanced")
    if getattr(reply, "stop", "end") == "length":
        raise ValueError("The model ran out of tokens before finishing the path")
    path, report = verify(paper, parse_json(reply.text))
    report.update(model=getattr(reply, "model", ""), provider=getattr(provider, "id", ""), usd=round(getattr(reply, "usd", 0.0), 4),
                  input_tokens=getattr(reply, "input_tokens", 0), output_tokens=getattr(reply, "output_tokens", 0))
    return path, report


# ---- command line: for agents and people with their own model keys ------------------------------------------------

def spec() -> str:
    """What a draft must look like: the same instructions the board's model gets. An agent writing a draft itself
    follows this, then `check` (or the board's admin import) verifies it against the PDF."""
    return SYSTEM


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys
    from pathlib import Path

    parser = argparse.ArgumentParser(prog="python -m gymhub.paperpaths", description=(
        "Paper paths from arXiv papers. `draft` asks a model (ANTHROPIC_API_KEY/OPENAI_API_KEY); `check` verifies a draft "
        "an agent wrote itself (`spec` prints the format); `pages` prints the PDF text by page for an agent to read."))
    sub = parser.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draft", help="fetch the paper, draft a path with a model, verify it")
    d.add_argument("link", nargs="+", help="arXiv or Hugging Face links, ids, or a file of them (@file)")
    d.add_argument("--model", default="claude", help="provider id from gymhub/llm.py (default claude)")
    d.add_argument("--out", type=Path, default=Path("."), help="folder for <id>.json and <id>.report.json")
    c = sub.add_parser("check", help="verify an agent-written draft (JSON in the spec's shape) against the PDF")
    c.add_argument("link")
    c.add_argument("draft", type=Path)
    c.add_argument("--pages", type=Path, help="use this `pages` output instead of fetching the PDF")
    c.add_argument("--out", type=Path, default=Path("."))
    p = sub.add_parser("pages", help="print the paper's metadata and page-numbered text (what the model reads)")
    p.add_argument("link")
    sub.add_parser("spec", help="print the draft format")
    args = parser.parse_args(argv)

    def ids_of(values):
        text = " ".join(Path(v[1:]).read_text() if v.startswith("@") else v for v in values)
        found = parse_ids(text)
        if not found:
            parser.error("no arXiv id found")
        return found

    def write(path, report, out):
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{path['id']}.json").write_text(json.dumps(path, indent=2, ensure_ascii=False) + "\n")
        (out / f"{path['id']}.report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        print(f"{path['arxiv']} -> {out / (path['id'] + '.json')}: {report['claims_kept']} claims kept, "
              f"{len(report['claims_dropped'])} dropped, {len(report['links_dropped'])} links dropped"
              + (f", ${report['usd']}" if report.get("usd") is not None else ""))

    if args.cmd == "spec":
        print(SYSTEM)
        return 0
    if args.cmd == "pages":
        print(prompt_text(fetch(ids_of([args.link])[0]), limit=10**9))
        return 0
    if args.cmd == "check":
        arxiv = ids_of([args.link])[0]
        paper = from_pages_text(args.pages.read_text(), arxiv) if args.pages else fetch(arxiv)
        path, report = verify(paper, parse_json(args.draft.read_text()))
        write(path, report, args.out)
        return 0
    from gymhub import llm

    provider = llm.get(args.model)
    if provider is None or not provider.configured():
        print(f"model {args.model!r} is not configured (set its API key)", file=sys.stderr)
        return 2
    failed = 0
    for arxiv in ids_of(args.link):
        try:
            write(*draft(fetch(arxiv), provider), args.out)
        except Exception as error:  # noqa: BLE001 - one bad paper should not stop a digest
            failed += 1
            print(f"{arxiv}: {error}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
