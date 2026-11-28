"""Credits box shown at the top of every HTML report (logo, links, theme switch).

Standard library only: imported by the offline report tools (tsf, gp, runtime).
The links are plain outbound anchors and the logo is inlined as a data URI, so the reports still
load nothing external. The box also carries the theme switch (``common/report_theme.py``).
"""
from __future__ import annotations

import base64
from pathlib import Path

from panos_toolbox.common.report_theme import THEME_CSS, THEME_JS, THEME_SWITCH_HTML

REPO_URL = "https://github.com/netsec-monkeys/panos-toolbox"
AUTHOR_NAME = "Alberto Bernardi"
AUTHOR_URL = "https://www.linkedin.com/in/alberto-bernardi/"
# (name, profile URL), in the order shown in the box.
CONTRIBUTORS = (
    ("Manuel Vettorello", "https://www.linkedin.com/in/manuel-vettorello/"),
)

ORG_NAME = "netsec-monkeys"
LOGO_PATH = Path(__file__).with_name("assets") / "netsec-monkeys-logo.jpg"
LOGO_DATA_URI = "data:image/jpeg;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")

# Placeholder in the report markup, replaced with CREDITS_HTML when the template is assembled.
CREDITS_PLACEHOLDER = "__CREDITS__"

CREDITS_CSS = (
    ".credits{float:right;display:flex;flex-wrap:wrap;justify-content:flex-end;"
    "align-items:center;gap:10px;margin:0 0 8px 16px;padding:6px 12px 6px 6px;"
    "background:#e8f2f6;border:1px solid #b9d6e1;border-left:4px solid #1f6f8b;"
    "border-radius:6px;font-size:13px;line-height:1.45;color:#1c2530}\n"
    ".credits img{display:block;width:64px;height:64px;border-radius:4px}\n"
    ".credits strong{color:#1f6f8b}\n"
    ".credits a{display:inline-block;padding:3px 10px;border-radius:4px;background:#1f6f8b;"
    "color:#fff;font-weight:600;text-decoration:none;white-space:nowrap}\n"
    ".credits a:hover,.credits a:focus-visible{background:#17566c;outline:2px solid #17566c;"
    "outline-offset:1px}\n"
    "@media print{.credits{background:none;border-color:#999}"
    ".credits a{background:none;color:#1c2530;text-decoration:underline}"
    ".themesw{display:none}}\n"
) + THEME_CSS


def _link(url: str, label: str) -> str:
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label} &#8599;</a>'


_CONTRIBUTORS_HTML = "".join(
    f'<span>Contributor: <strong>{name}</strong></span>{_link(url, "LinkedIn")}'
    for name, url in CONTRIBUTORS)

CREDITS_HTML = (
    '<div class="credits" id="credits">'
    f'<img src="{LOGO_DATA_URI}" alt="{ORG_NAME} logo" width="64" height="64">'
    '<span>Generated with <strong>panos-toolbox</strong> by '
    f'<strong>{AUTHOR_NAME}</strong></span>{_link(AUTHOR_URL, "LinkedIn")}'
    f'{_CONTRIBUTORS_HTML}{_link(REPO_URL, "Git repository")}{THEME_SWITCH_HTML}</div>\n'
    + THEME_JS
)
