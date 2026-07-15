"""
Generate the Dutch (/nl/) site from the English source pages.

    python build-nl.py

English pages in the repo root are the single source of truth. This script:
  1. adds the EN/NL switch + hreflang tags to the English pages (idempotent)
  2. writes translated copies into /nl/
  3. reports any English string that is neither translated in i18n/nl.json
     nor listed in its "_keep" array -- so the two languages cannot drift
     apart silently when the English copy changes.

Re-run it after every English copy change.
"""
import json, pathlib, re, sys
from bs4 import BeautifulSoup, Comment

ROOT = pathlib.Path(__file__).parent
NLDIR = ROOT / "nl"
BASE = "https://signalsurge.nl"
# title is handled explicitly in the head pass; re-visiting it in the text pass
# would re-check the already-translated string and report a false drift.
SKIP_TAGS = {"script", "style", "title"}

PAGES = ["index.html", "services.html", "sectors.html", "projects.html",
         "3d-engineering.html", "about.html", "contact.html",
         "404.html", "thanks.html"]

cfg = json.loads((ROOT / "i18n" / "nl.json").read_text(encoding="utf-8"))
KEEP = set(cfg.get("_keep", []))
TR = {k: v for k, v in cfg.items() if not k.startswith("_")}

missing = {}

def tr(s, where):
    t = s.strip()
    if not t or len(t) <= 1:
        return s
    if t in TR:
        return s.replace(t, TR[t])
    if t in KEEP:
        return s
    missing.setdefault(t, set()).add(where)
    return s

def url_for(page, lang):
    slug = "/" if page == "index.html" else f"/{page}"
    return f"{BASE}{slug}" if lang == "en" else f"{BASE}/nl{slug}"

def lang_switch(page, lang):
    en_href = "/" if page == "index.html" else f"/{page}"
    nl_href = "/nl/" if page == "index.html" else f"/nl/{page}"
    if lang == "en":
        return (f'<div class="lang-switch"><span class="lang-current" aria-current="true">EN</span>'
                f'<a href="{nl_href}" hreflang="nl" lang="nl">NL</a></div>')
    return (f'<div class="lang-switch"><a href="{en_href}" hreflang="en" lang="en">EN</a>'
            f'<span class="lang-current" aria-current="true">NL</span></div>')

def add_head_links(soup, page, lang):
    head = soup.head
    for el in head.select('link[rel="alternate"]'):
        el.decompose()
    for hl, href in [("en", url_for(page, "en")), ("nl", url_for(page, "nl")),
                     ("x-default", url_for(page, "en"))]:
        tag = soup.new_tag("link", rel="alternate", href=href)
        tag["hreflang"] = hl
        head.append(tag)
    can = head.select_one('link[rel="canonical"]')
    if can: can["href"] = url_for(page, lang)
    for sel, val in [('meta[property="og:url"]', url_for(page, lang)),
                     ('meta[property="og:locale"]', "en_GB" if lang == "en" else "nl_NL")]:
        el = head.select_one(sel)
        if el: el["content"] = val

def add_switch(soup, page, lang):
    nav = soup.select_one("header.topbar .nav")
    if not nav: return
    for old in nav.select(".lang-switch"):
        old.decompose()
    frag = BeautifulSoup(lang_switch(page, lang), "html.parser")
    menu = nav.select_one("nav.menu")
    menu.insert_after(frag)

# ---------- 1) English pages: switch + hreflang ----------
for name in PAGES:
    f = ROOT / name
    if not f.exists(): continue
    soup = BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
    add_head_links(soup, name, "en")
    add_switch(soup, name, "en")
    f.write_text(str(soup), encoding="utf-8")
print(f"english pages updated: {len(PAGES)}")

# ---------- 2) Dutch pages ----------
NLDIR.mkdir(exist_ok=True)
for name in PAGES:
    f = ROOT / name
    if not f.exists(): continue
    soup = BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")

    soup.html["lang"] = "nl"

    # translate head metadata
    if soup.title and soup.title.string:
        soup.title.string = tr(soup.title.string, f"{name}:<title>")
    for sel in ['meta[name="description"]', 'meta[property="og:title"]',
                'meta[property="og:description"]', 'meta[property="og:image:alt"]',
                'meta[name="twitter:title"]', 'meta[name="twitter:description"]']:
        for el in soup.select(sel):
            if el.get("content"):
                el["content"] = tr(el["content"], f"{name}:{sel}")

    # translate attributes
    for attr in ("alt", "aria-label", "placeholder"):
        for el in soup.find_all(attrs={attr: True}):
            el[attr] = tr(el[attr], f"{name}:{attr}")

    # translate visible text
    for node in soup.find_all(string=True):
        if isinstance(node, Comment): continue
        if node.parent.name in SKIP_TAGS: continue
        new = tr(str(node), f"{name}:text")
        if new != str(node):
            node.replace_with(new)

    # /nl/ is one level deep: fix relative asset paths
    for el, attr in [(e, "src") for e in soup.find_all(src=True)] + \
                    [(e, "href") for e in soup.find_all(href=True)]:
        v = el.get(attr, "")
        if v.startswith(("http", "//", "#", "mailto:", "/")): continue
        if v.startswith("assets/"):
            el[attr] = "../" + v

    # Absolute in-site targets must stay inside /nl/. This covers <a href> AND
    # <form action> -- a Dutch form posting to /thanks.html would dump the user
    # on the English success page.
    for attr in ("href", "action"):
        for el in soup.find_all(attrs={attr: True}):
            v = el[attr]
            if el.get("hreflang") == "en":
                continue                      # the EN language switch must stay pointing at EN
            m = re.fullmatch(r"/([a-z0-9\-]+\.html)", v)
            if m:
                el[attr] = f"/nl/{m.group(1)}"
            elif v == "/":
                el[attr] = "/nl/"

    add_head_links(soup, name, "nl")
    add_switch(soup, name, "nl")
    (NLDIR / name).write_text(str(soup), encoding="utf-8")

print(f"dutch pages written: {len(list(NLDIR.glob('*.html')))} -> {NLDIR}")

# ---------- 3) Drift report ----------
if missing:
    print(f"\n!! {len(missing)} UNTRANSLATED STRING(S) - add to i18n/nl.json or its _keep list:", file=sys.stderr)
    for s in sorted(missing, key=len, reverse=True):
        print(f"   [{sorted(missing[s])[0]}] {s[:100]}", file=sys.stderr)
    sys.exit(1)
print("\nno untranslated strings - EN and NL are in sync")
