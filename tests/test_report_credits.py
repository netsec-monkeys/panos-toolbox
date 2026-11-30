"""The credits box (git repository and authors) and the theme switch are in every HTML report.

Standard library only; no device is contacted.
"""
import re
import shutil
import subprocess

import pytest

from panos_toolbox.common.credits import (
    AUTHORS,
    CREDITS_CSS,
    CREDITS_HTML,
    CREDITS_JS,
    CREDITS_PLACEHOLDER,
    LOGO_DATA_URI,
    LOGO_PATH,
    REPO_URL,
)
from panos_toolbox.common.report_theme import DEFAULT_THEME, THEME_JS, THEME_SWITCH_HTML
from panos_toolbox.gp import report_template as gp_template
from panos_toolbox.runtime import report_template as runtime_template
from panos_toolbox.tsf import analyzer as tsf_analyzer
from panos_toolbox.tsf import report_template as tsf_template

LINKS = [REPO_URL] + [url for _, url in AUTHORS]

PAGES = {
    "tsf report": tsf_template.TEMPLATE,
    "tsf summary": tsf_analyzer.render_index([]),
    "gp report": gp_template.TEMPLATE,
    "runtime report": runtime_template.TEMPLATE,
}


@pytest.mark.parametrize("name", sorted(PAGES))
def test_every_report_has_the_credits_box_once(name):
    page = PAGES[name]
    assert page.count(CREDITS_HTML) == 1, name
    assert CREDITS_CSS in page, name
    assert CREDITS_PLACEHOLDER not in page, name
    # The box comes before the page title, so it sits at the top of the header.
    assert page.index(CREDITS_HTML) < page.index("<h1"), name


@pytest.mark.parametrize("name", sorted(PAGES))
def test_credits_are_the_only_outbound_links(name):
    page = PAGES[name]
    assert sorted(re.findall(r'href="(https?:[^"]*)"', page)) == sorted(LINKS), name
    assert not re.search(r"src=[\"']?https?:", page), name


def test_credits_links_open_in_a_new_tab_without_opener():
    for url in LINKS:
        assert f'href="{url}" target="_blank" rel="noopener noreferrer"' in CREDITS_HTML


def test_repository_name_is_the_repository_link():
    assert (f'<a class="repo" href="{REPO_URL}" target="_blank" rel="noopener noreferrer">'
            'panos-toolbox</a>') in CREDITS_HTML
    assert "Git repository" not in CREDITS_HTML


def test_theme_switch_is_outside_the_credits_box():
    assert CREDITS_HTML.index(THEME_SWITCH_HTML) < CREDITS_HTML.index('id="credits"')
    assert f'<div class="themebar">{THEME_SWITCH_HTML}</div>' in CREDITS_HTML


def test_credits_box_follows_the_scroll_and_fades():
    assert "position:sticky" in CREDITS_CSS
    assert ".credits.scrolled{opacity:" in CREDITS_CSS
    assert CREDITS_HTML.count(CREDITS_JS) == 1


def test_authors_have_the_same_standing():
    assert [name for name, _ in AUTHORS] == ["Alberto Bernardi", "Manuel Vettorello"]
    for name, url in AUTHORS:
        # Same markup for every author: bold name followed by the profile link.
        assert (f'<li><strong>{name}</strong><a class="profile" href="{url}" target="_blank" '
                'rel="noopener noreferrer">LinkedIn &#8599;</a></li>') in CREDITS_HTML
    assert "Contributor" not in CREDITS_HTML


@pytest.mark.parametrize("name", sorted(PAGES))
def test_every_report_has_the_logo_inline(name):
    assert PAGES[name].count(f'src="{LOGO_DATA_URI}"') == 1, name
    assert LOGO_PATH.read_bytes()[:3] == b"\xff\xd8\xff"


@pytest.mark.parametrize("name", sorted(PAGES))
def test_every_report_has_the_theme_switch_with_system_default(name):
    page = PAGES[name]
    assert page.count(THEME_SWITCH_HTML) == 1, name
    assert page.count(THEME_JS) == 1, name
    assert 'data-theme-set="system" aria-pressed="true"' in page
    for key in ("light", "dark"):
        assert f'data-theme-set="{key}" aria-pressed="false"' in page
    assert ":root[data-theme=dark]" in page


def test_default_theme_is_system():
    assert DEFAULT_THEME == "system"
    assert f"var mode='{DEFAULT_THEME}'" in THEME_JS


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
@pytest.mark.parametrize("script", [THEME_JS, CREDITS_JS], ids=["theme", "credits"])
def test_scripts_are_valid_javascript(tmp_path, script):
    js = tmp_path / "script.js"
    js.write_text(re.search(r"<script>(.*)</script>", script, re.DOTALL).group(1), "utf-8")
    res = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr
