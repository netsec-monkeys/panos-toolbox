"""Theme switch and credits box of every HTML report (logo, links).

Standard library only: imported by the offline report tools (tsf, gp, runtime).
The links are plain outbound anchors and the logo is inlined as a data URI, so the reports still
load nothing external. The theme switch (``common/report_theme.py``) is a separate control that
stays at the top of the page; the credits box follows the scroll and turns see-through.
"""
from __future__ import annotations

import base64
from pathlib import Path

from panos_toolbox.common.report_theme import THEME_CSS, THEME_JS, THEME_SWITCH_HTML

REPO_URL = "https://github.com/netsec-monkeys/panos-toolbox"
# (name, profile URL). All authors have the same standing; listed by surname.
AUTHORS = (
    ("Alberto Bernardi", "https://www.linkedin.com/in/alberto-bernardi/"),
    ("Manuel Vettorello", "https://www.linkedin.com/in/manuel-vettorello/"),
)

ORG_NAME = "netsec-monkeys"
LOGO_PATH = Path(__file__).with_name("assets") / "netsec-monkeys-logo.jpg"
LOGO_DATA_URI = "data:image/jpeg;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")

# Placeholder in the report markup, replaced with CREDITS_HTML when the template is assembled.
CREDITS_PLACEHOLDER = "__CREDITS__"

CREDITS_CSS = (
    ".themebar{float:right;clear:right;margin:0 0 6px 16px;color:#1c2530}\n"
    ".credits{float:right;clear:right;position:sticky;top:8px;z-index:40;display:flex;"
    "align-items:center;gap:10px;margin:0 0 8px 16px;padding:5px 10px 5px 6px;"
    "background:#e8f2f6;border:1px solid #b9d6e1;border-left:4px solid #1f6f8b;"
    "border-radius:6px;font-size:12px;line-height:1.4;color:#1c2530;"
    "transition:opacity .2s}\n"
    # Set by CREDITS_JS once the page is scrolled; pointing at the box restores it.
    ".credits.scrolled{opacity:.45}\n"
    ".credits.scrolled:hover,.credits.scrolled:focus-within{opacity:1}\n"
    ".credits img{display:block;width:52px;height:52px;border-radius:4px}\n"
    ".credits ul{list-style:none;margin:0;padding:0}\n"
    ".credits li{display:flex;align-items:center;justify-content:space-between;gap:10px;"
    "margin-top:2px;white-space:nowrap}\n"
    ".credits a.repo{display:block;font-weight:700;font-size:13px;color:#1f6f8b;"
    "text-decoration:underline;text-underline-offset:2px}\n"
    ".credits a.profile{padding:0 6px;border-radius:3px;background:#1f6f8b;color:#fff;"
    "font-size:10px;font-weight:600;line-height:16px;text-decoration:none}\n"
    ".credits a:focus-visible{outline:2px solid #1f6f8b;outline-offset:1px}\n"
    ".credits a.profile:hover{background:#17566c}\n"
    "@media print{.credits{position:static;opacity:1!important;background:none;"
    "border-color:#999}"
    ".credits a.repo,.credits a.profile{background:none;color:#1c2530;"
    "text-decoration:underline}"
    ".themebar{display:none}}\n"
) + THEME_CSS

CREDITS_JS = (
    "<script>(function(){\n"
    "var box=document.getElementById('credits');\n"
    "function fade(){box.classList.toggle('scrolled',window.scrollY>40);}\n"
    "window.addEventListener('scroll',fade,{passive:true});\n"
    "fade();\n"
    "})();</script>\n"
)


def _link(url: str, css: str, label: str) -> str:
    return (f'<a class="{css}" href="{url}" target="_blank" rel="noopener noreferrer">'
            f'{label}</a>')


_AUTHORS_HTML = "".join(
    f'<li><strong>{name}</strong>{_link(url, "profile", "LinkedIn &#8599;")}</li>'
    for name, url in AUTHORS)

# The box must stay a direct child of the page body or <main>, otherwise it stops following.
CREDITS_HTML = (
    f'<div class="themebar">{THEME_SWITCH_HTML}</div>\n'
    '<div class="credits" id="credits">'
    f'<img src="{LOGO_DATA_URI}" alt="{ORG_NAME} logo" width="52" height="52">'
    f'<div>{_link(REPO_URL, "repo", "panos-toolbox")}<ul>{_AUTHORS_HTML}</ul></div></div>\n'
    + CREDITS_JS + THEME_JS
)
