"""The board's privacy policy and terms of use: public pages, readable before signing in.

The text is in gymhub/board/legal/*.html (a DRAFT for the operator to review; not legal advice). Who
runs the board and how to reach them come from the environment, so a self-hosted board names its own
operator:

    GYMHUB_OPERATOR        who runs the board, as people should read it  (default: "the board's admins")
    GYMHUB_CONTACT_EMAIL   where privacy and terms questions go          (default: the board's admins)
    GYMHUB_LEGAL_UPDATED   the "Last updated" date                        (default: LAST_UPDATED)
    GYMHUB_LEGAL_REVIEWED  1: the operator has read the text and adopts it, so the "Draft" note is hidden
"""

import html
import os
import re
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from gymhub.board import seo

TEXTS = Path(__file__).parent / "legal"
LAST_UPDATED = "7 December 2026"
PAGES = {"privacy": "Privacy policy", "terms": "Terms of use"}

DESCRIPTIONS = {
    "privacy": "How GymHub handles account information, code submissions and learning activity.",
    "terms": "Terms for using GymHub, including course content, submitted code and connected machines.",
}

router = APIRouter()


def _contact() -> str:
    email = os.environ.get("GYMHUB_CONTACT_EMAIL", "").strip()
    if not email:
        return "the board's admins"
    quoted = html.escape(email)
    return f'<a href="mailto:{quoted}">{quoted}</a>'


def render(name: str) -> str:
    body = (TEXTS / f"{name}.html").read_text()
    if os.environ.get("GYMHUB_LEGAL_REVIEWED", "").strip() == "1":
        body = re.sub(r'<div class="draft-note">.*?</div>\n?', "", body, flags=re.S)
    fields = {
        "operator": html.escape(os.environ.get("GYMHUB_OPERATOR", "").strip() or "the board's admins"),
        "contact": _contact(),
        "updated": html.escape(os.environ.get("GYMHUB_LEGAL_UPDATED", "").strip() or LAST_UPDATED),
    }
    for key, value in fields.items():
        body = body.replace("{{" + key + "}}", value)
    links = " · ".join(f'<a href="/{page}">{title}</a>' for page, title in PAGES.items() if page != name)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {seo.head_tags("/" + name, PAGES[name] + " · GymHub", DESCRIPTIONS[name])}
  <link rel="stylesheet" href="/static/style.css">
</head>
<body class="legal-page">
  <header class="app-header"><a class="brand" href="/"><span class="logo"></span>GymHub</a></header>
  <main class="legal">
{body}
  <p class="muted small legal-links"><a href="/">Back to the board</a> · {links}</p>
  </main>
</body>
</html>"""


def _page(name: str):
    def page():
        return HTMLResponse(render(name), headers={"Cache-Control": "no-cache"})

    page.__name__ = f"{name}_page"
    return page


for _name in PAGES:
    router.add_api_route(f"/{_name}", _page(_name), methods=["GET"], include_in_schema=False)
