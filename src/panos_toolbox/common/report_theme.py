"""Light / dark / system theme of the HTML reports (switch, dark palette, script).

Standard library only. The pieces are assembled by ``common/credits.py``, which every report
already includes.

The reports are written with the light palette. The dark theme is a set of overrides that apply
when the root element has ``data-theme="dark"``; "system" follows ``prefers-color-scheme``. Most
rules use ``:where()`` so that they keep the specificity of the rule they override. SVG charts set
their neutral colours as presentation attributes, so those are remapped with attribute selectors.
Printing always uses the light palette.
"""
from __future__ import annotations

THEME_STORAGE_KEY = "panos-toolbox-theme"
THEMES = (("system", "System"), ("light", "Light"), ("dark", "Dark"))
DEFAULT_THEME = "system"

THEME_SWITCH_HTML = (
    '<span class="themesw" role="group" aria-label="Colour theme">'
    + "".join(
        f'<button type="button" data-theme-set="{key}" '
        f'aria-pressed="{"true" if key == DEFAULT_THEME else "false"}">{label}</button>'
        for key, label in THEMES)
    + "</span>"
)

_SWITCH_CSS = (
    ".themesw{display:inline-flex}\n"
    ".themesw button{font:600 12px/1.4 system-ui,sans-serif;padding:3px 10px;cursor:pointer;"
    "background:transparent;color:inherit;border:1px solid #1f6f8b;border-radius:0;"
    "margin-left:-1px}\n"
    ".themesw button:first-child{border-radius:4px 0 0 4px;margin-left:0}\n"
    ".themesw button:last-child{border-radius:0 4px 4px 0}\n"
    ".themesw button[aria-pressed=true]{background:#1f6f8b;color:#fff}\n"
    ".themesw button:focus-visible{outline:2px solid #1f6f8b;outline-offset:2px}\n"
)

# Selector prefix that adds no specificity.
_D = ":where(:root[data-theme=dark])"

# (selectors, declarations); every selector gets the dark prefix.
_RULES = (
    # form controls and surfaces
    (("select", "input", "button"), "background:#222c36"),
    ((".tabs button", ".leg button", ".lnk"), "background:transparent"),
    ((".seg button[aria-pressed=true]", ".themesw button[aria-pressed=true]"),
     "background:#1f6f8b;color:#fff"),
    (("th",), "background:#222c36"),
    ((".help", ".banner li", ".msg", ".chip", ".sbox", "pre.det", ".fnd", ".pcap>summary",
      ".picked .pk"), "background:#1f2831"),
    ((".help code", ".bars .trk"), "background:#2a3541"),
    ((".meter",), "background:#2a3541"),
    ((".subpanel",), "background:var(--card)"),
    (("#gltip", ".tip", "#tip"), "background:#0b0f13;border:1px solid #3a4652"),
    # states
    ((".banner li.lvl-crit", "tr.anom-crit td", ".fnd.s-critical", ".sbox.foreign"),
     "background:#3d1d1c"),
    ((".banner li.lvl-warn", "tr.anom-warn td", ".fnd.s-warning", ".msg.na"),
     "background:var(--warn-bg)"),
    ((".alarm",), "background:#3d1d1c;color:#ffb4ab"),
    ((".okbox",), "background:#17301f"),
    ((".hl",), "background:#6b5b12"),
    (("tr.grp td",), "background:#2e2a1c"),
    (("tr.det>td",), "background:#161d24"),
    ((".det .steps tr.sect td", ".schip"), "background:#223449;border-color:#6d93c4"),
    (("tr.att:hover td",), "background:#22323d"),
    ((".b-historical",), "background:transparent;color:var(--mute);border-color:var(--mute)"),
    (("table.hm td.hot",), "outline-color:var(--ink)"),
    # coloured text
    ((".lnk", "a"), "color:var(--acc)"),
    ((".itbl td.nzc", ".pcap>summary .pk.hot", ".det .steps tr.lv-error td:nth-child(4)",
      ".gl.unk"), "color:#ff8b7e"),
    ((".det .steps tr.lv-warn td:nth-child(4)",), "color:#f0b955"),
    ((".itbl td.zc",), "color:#66737f"),
    # TSF summary page
    ((".n-crit",), "background:#3d1d1c;color:#ff8b7e"),
    ((".n-warn",), "background:#3a2f10;color:#f0b955"),
    ((".n-info",), "background:#26313c;color:#c3ced8"),
    ((".n.z",), "background:#1f2831;color:#7d8a96"),
    # credits box
    ((".credits",),
     ("background:#182a33;border-color:#2c4a58;border-left-color:#4fb3d4;"
      "color:var(--ink)")),
    (("#credits a.repo",), "color:#4fb3d4"),
    (("#credits a.profile",), "color:#fff"),
    ((".themebar",), "color:var(--ink)"),
    # SVG charts
    (('svg [fill="#5d6b7a"]',), "fill:var(--mute)"),
    (('svg [stroke="#5d6b7a"]',), "stroke:var(--mute)"),
    (('svg [fill="#1c2530"]', "svg text:not([fill]):not([class])"), "fill:var(--ink)"),
    (('svg [stroke="#1c2530"]', "#strip .mk:hover"), "stroke:var(--ink)"),
    (('svg [stroke="#e3e7ec"]', ".chart .gl", "#strip .ln", 'svg [stroke="#d8dde3"]'),
     "stroke:var(--line)"),
    (('svg [fill="#eef1f4"]',), "fill:#222c36"),
    (('svg [stroke="#fff"]',), "stroke:var(--card)"),
    # legend swatches of the series drawn in the dark ink colour
    (('[style*="background: rgb(28, 37, 48)"]',), "background:var(--ink)!important"),
)

_DARK_VARS = (
    ":root[data-theme=dark]{color-scheme:dark;--ink:#e3e9ef;--mute:#9aa8b6;--line:#34404c;"
    "--bg:#11161b;--card:#1a2129;--acc:#4fb3d4;--warn-bg:#3a2f10;--warn-bd:#c98a00}\n"
    # The TSF summary page has no CSS variables for its body.
    f"{_D} body{{background:var(--bg);color:var(--ink)}}\n"
    f"{_D} td,{_D} th{{border-color:var(--line)}}\n"
)

_DARK_CSS = _DARK_VARS + "".join(
    ",".join(f"{_D} {sel}" for sel in selectors) + "{" + declarations + "}\n"
    for selectors, declarations in _RULES)

# "screen" only: printed reports stay light.
THEME_CSS = _SWITCH_CSS + "@media screen{\n" + _DARK_CSS + "}\n"

THEME_JS = (
    "<script>(function(){\n"
    f"var KEY='{THEME_STORAGE_KEY}',root=document.documentElement,"
    "mq=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;\n"
    f"var mode='{DEFAULT_THEME}';\n"
    "try{var s=localStorage.getItem(KEY);if(s==='light'||s==='dark')mode=s;}catch(e){}\n"
    "function apply(){\n"
    " root.setAttribute('data-theme',mode==='system'?(mq&&mq.matches?'dark':'light'):mode);\n"
    " document.querySelectorAll('[data-theme-set]').forEach(function(b){\n"
    "  b.setAttribute('aria-pressed',String(b.getAttribute('data-theme-set')===mode));});\n"
    "}\n"
    "document.addEventListener('click',function(ev){\n"
    " var b=ev.target.closest&&ev.target.closest('[data-theme-set]');if(!b)return;\n"
    " mode=b.getAttribute('data-theme-set');\n"
    " try{localStorage.setItem(KEY,mode);}catch(e){}\n"
    " apply();});\n"
    "if(mq){if(mq.addEventListener)mq.addEventListener('change',apply);"
    "else if(mq.addListener)mq.addListener(apply);}\n"
    "apply();\n"
    "})();</script>\n"
)
