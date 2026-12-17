"""review/site-changes.pdf: the living record of the Billinge Group website, rebuilt after each round of changes.

  1  summary: what the site is, where it lives, the site-wide changes, counts read from the built pages
  2  site structure: every page in nav order, its sections in order, and the file each section comes from
  3  how to edit: common tasks -> file -> what happens next
  4  what changed, page by page: old page(s) beside the new page, then every item in content/edits.yml
     (old struck through, new underlined, why)
  5  recent changes: dated list of commit subjects (git log), plus what is edited but not yet committed

Gates (any failure stops the PDF, exit 1):
  - content/edits.yml: every "changed"/"new"/"moved" text is in its built page and the old text of a "changed" item is
    gone; "markup"/"old_markup" checked against the HTML instead where given (see the header of edits.yml);
  - the structure table: every section it names is on the built page, and every <h2> on a built page is in the table;
  - the how-to-edit table: every file it names exists.
Questions for Simon are printed at the end of the run (for Kyle), never in the PDF.

Old pages are shot from their public URLs; new pages straight from site/ on disk (the site opens from disk), or from
a URL if one is given.

Usage: python build.py && python -I tools/review_pdf.py [http://127.0.0.1:<port>]
"""
import html, re, subprocess, sys, tempfile
from pathlib import Path
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUT = ROOT / "review/site-changes.pdf"
LIVE = "https://kylehunady.github.io/billinge-group-website/"
WP, GH = "https://thebillingegroup.com", "https://billingegroup.github.io"
PAGES = {  # nav order: new page -> (built file, old pages it replaces)
    "Home": ("index.html", [WP + "/", GH + "/index.html"]),
    "Research": ("research.html", [WP + "/research/", GH + "/projects.html"]),
    "People": ("people.html", [WP + "/simon-billinge/", GH + "/former/"]),
    "Publications": ("publications.html", [GH + "/people/sbillinge.html"]),
    "Software": ("software.html", [WP + "/xpdfsuite-2/", WP + "/software-for-complex-modeling-and-nanostructure-determination-2/"]),
    "Join": ("join.html", [WP + "/opportunities/", GH + "/jobs/phdr.html"]),
}
GROUPS = {"Site-wide": "index.html", "Write-ups and news posts": None}  # edits.yml groups that are not one nav page

SITE_WIDE = [
    "One site, six pages, one flat navigation bar (no dropdowns); the current page is marked.",
    "UC Santa Barbara affiliation, title and contact throughout; Columbia-era wording updated.",
    "Navy-and-white look in the group's own colors; navigation set in Figtree.",
    "New BG logo (Kyle's design). On Home it plays a 1 s animation once when the page loads.",
    "News lives on Home: the 3 newest items, the rest under \u201cEarlier news\u201d. There is no separate News page.",
    "People page: large rounded-square photos; Simon's photo larger; alumni in searchable tables.",
    "Selected papers appear on Home only; Publications lists everything, by year, with a filter box.",
    "The site opens from disk with a double click. GitHub Pages builds and publishes it on every push and every night.",
]

# Site structure. Per page: (section, where its content comes from, probe). A probe is an <h2> text ("h2:...") or a
# string in the page's HTML. A section's "auto" regex lists what is in it, read from the built page.
STRUCTURE = {
    "Home": ("index.html", [
        ("Full-width band: animated logo + the group's tagline over a measured PDF", "content/home.html; logo.py; tagline: rg-db-public groups.yml; dots: tools/make_banner.py", 'class="band"', None),
        ("Group statement and buttons", "content/home.html", 'class="actions"', r'class="button[^"]*" href="[^"]*">([^<]+)<'),
        ("Figure and caption", "content/images/complex-modeling.jpg; caption in content/home.html", 'class="hero-figure"', None),
        ("News: 3 newest, the rest under \u201cEarlier news\u201d", "content/news.yml + titles of content/news-archive/", "h2:News", None),
        ("Selected papers: 3 newest tagged \u201chighlight\u201d", "rg-db-public citations.yml", "h2:Selected papers", None),
    ]),
    "Research": ("research.html", [
        ("Lead and about paragraph", "content/research.html", 'class="about"', None),
        ("Research areas: one card each, opening the area's own page", "rg-db-public projects.yml (name, summary); content/research.yml (order, picture)",
         "h2:Research areas", r'<article class="card topic"[^>]*>.*?<h3><a [^>]+>([^<]+)</a>'),
        ("Our approach, two key papers", "content/research.html", "h2:Our approach", None),
        ("Where we measure: facilities on 2+ papers of the last 5 years", "rg-db-public citations.yml (facility); content/facilities.yml (names, links)",
         "h2:Where we measure", r'<li><a href="[^"]+">([^<]+)</a><span class="where">'),
    ]),
    "People": ("people.html", [
        ("Simon J. L. Billinge: photo, title, bio, links", "photo content/images/people/sbillinge.jpg; title and bio: rg-db-public people.yml (sbillinge)",
         "h2:Simon J. L. Billinge", None),
        ("Current members, by role", "rg-db-public people.yml (active, with a group entry); photos content/images/people/<id>.jpg",
         'id="members"', r'<h2>([^<]+)</h2><ul class=.people.>'),
        ("Group photos with captions", "content/photos.yml + content/images/photos/", "h2:Photos", None),
        ("Alumni: search box, one folded table per role", "rg-db-public people.yml + institutions.yml", "h2:Alumni", None),
    ]),
    "Publications": ("publications.html", [
        ("Google Scholar and ORCID links, filter box, year links", "build.py; links from rg-db-public people.yml (sbillinge)", 'class="filter"', None),
        ("All papers, by year", "rg-db-public citations.yml", 'class="papers"', None),
        ("Upcoming talks, then a link to all talks", "rg-db-public presentations.yml", "h2:Upcoming talks", None),
    ]),
    "Talks (under Publications)": ("talks.html", [
        ("Upcoming, soonest first", "rg-db-public presentations.yml (accepted, not hidden)", 'class="talks"', r"<h2>(Upcoming)</h2>"),
        ("Past, by year, with year links", "rg-db-public presentations.yml; names from people.yml", "h2:Past", None),
    ]),
    "Software": ("software.html", [
        ("Lead and note", "content/software.html", 'class="note"', None),
        ("Program cards", "content/software.html", 'id="diffpy-cmi"', r'<article class="card" id="[^"]+">\s*<h3><a [^>]+>([^<]+)</a>'),
        ("Group tools", "content/software.html", "h2:Group tools", r'<article class="card"><h3><a [^>]+>([^<]+)</a>'),
    ]),
    "Join": ("join.html", [
        ("Lead", "content/join.html", 'class="lead"', None),
        ("Doing a PhD in Science or Engineering", "content/join.html", "h2:Doing a PhD in Science or Engineering", None),
        ("A PhD in the Billinge Group", "content/join.html", "h2:A PhD in the Billinge Group", None),
        ("Undergraduate and Masters research", "content/join.html", "h2:Undergraduate and Masters research", None),
        ("Contact", "content/join.html", "h2:Contact", None),
    ]),
}
EVERY_PAGE = [("Header: logo mark, BILLINGE GROUP, navigation", "template.html; the page list is NAV in build.py"),
              ("Footer: address, links, build date", "template.html; address and links in content/site.yml"),
              ("Look (colors, fonts, sizes)", "style.css"), ("Search boxes", "site.js")]

# How to edit: (task, file(s) to change, what to do). Every path named in the middle column must exist.
EDIT = [
    ("Add a news item", "content/news.yml", "Three lines: date, body, url. Home shows the 3 newest."),
    ("Add a person, or change a role", "rg-db-public: people.yml",
     "<code>active: true</code> and an employment entry with <code>group: bg</code>. This is the group database on GitHub; the site picks it up at its next build (at least every night)."),
    ("Add a photo", "content/images/people/", "<code>&lt;id&gt;.jpg</code>, or run <code>python -I tools/fetch_avatars.py</code> to fetch GitHub photos."),
    ("Someone leaves", "rg-db-public: people.yml", "<code>active: false</code> and an end year: they move to Alumni."),
    ("Add a paper", "rg-db-public: citations.yml", "Listed on Publications at the next build."),
    ("Add a talk", "rg-db-public: presentations.yml", "<code>status: accepted</code> and a date: listed on Talks at the next build."),
    ("Make a paper a selected paper", "rg-db-public: citations.yml", "Add <code>highlight</code> to its tags. Home shows the 3 newest."),
    ("Change a research area", "rg-db-public: projects.yml; content/research.yml", "Text in projects.yml; order, picture, paper tags and write-ups in research.yml."),
    ("Change page text", "content/home.html, content/research.html, content/software.html, content/join.html",
     "Plain HTML: copy a paragraph or card and change the words. If you change Simon's words, add an entry to content/edits.yml."),
    ("Change the address, email or footer links", "content/site.yml", "One place for facts shown on several pages."),
    ("Add a picture", "content/images/", "Refer to it as <code>src=&quot;@/images/name.jpg&quot;</code>."),
    ("Logo size", "style.css", "{logo}"),
    ("Logo drawing or animation", "sources/logo/site/; logo.py", "See the notes at the top of logo.py."),
    ("Colors and fonts", "style.css", "Colors are named at the top."),
    ("Header, navigation, footer layout", "template.html; build.py", "The page list is NAV in build.py."),
]
STEPS = ["<code>python build.py</code> (pulls the group database, writes site/; never edit site/ by hand)",
         "double-click <code>site/index.html</code> to check",
         "<code>python -I tools/review_pdf.py</code> refreshes this document; it stops if the pages and content/edits.yml disagree",
         "commit and push: GitHub Pages builds and publishes the site in a minute or two. It also rebuilds every night, so a "
         "person or paper added to the group database appears by morning."]

SIMON = [
    "Domain: who holds the registration of thebillingegroup.com? If the group keeps it, the new site is served there (a CNAME file and DNS records) and billingegroup.github.io forwards to it; if not, billingegroup.github.io alone.",
    "Roster: the database marks 16 people active with a group entry; 8 list an institution other than UCSB (Columbia: Bohorquez, Myers, Tavani, Halloran, Castaldi, Xiao; Caltech: A. Yang; Penn: R. Hua). The People page shows the database as it is.",
    "Photo: is there a UCSB group photo or a preferred hero image? Home uses his complex-modeling figure until there is.",
    "Join: which UCSB PhD programs to name; whether the GRE line still holds; whether 'deadline around December, decisions in April, start in September' fits UCSB; UCSB undergraduate research programs to link.",
    "Research: are the citation tags that link papers to each project right (content/research.yml)?",
    "Software: is Beth Kauderer (techtransfer@columbia.edu) still the xPDFsuite contact, and is the licence still through Columbia?",
    "Statement: keep the old group statement on Home, or use his newer UCSB Materials version (data/updates.yml about_now)?",
]
e = html.escape


# ---------------------------------------------------------------- reading the built site
def built(f):
    return (SITE / f).read_text(encoding="utf-8")


def main_html(f):
    t = built(f)
    return t.split('<main id="main" class="wrap">', 1)[-1].split("</main>", 1)[0]


def area_pages():
    """research/<id>.html pages that are research areas (not the old write-ups), in Research-page order."""
    ids = re.findall(r'<article class="card topic" id="([^"]+)"', built("research.html"))
    return [f"research/{i}.html" for i in ids if (SITE / "research" / f"{i}.html").exists()]


def strip(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def norm(s):
    s = re.sub(r"</?(a|em|strong|b|i|span|ins|del)\b[^>]*>", "", s)  # inline tags join, block tags separate
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s.replace("\u2019", "'").replace("\u2018", "'").replace("\u00b7", "·")).strip()


def as_list(v):
    return v if isinstance(v, list) else [v] if v else []


# ---------------------------------------------------------------- gates
def gate_edits(edits):
    bad = []
    for group, items in edits.items():
        for it in items or []:
            if it.get("note_only"):
                continue
            files = as_list(it.get("file")) or [PAGES[group][0] if group in PAGES else GROUPS.get(group)]
            for f in files:
                if not f or not (SITE / f).exists():
                    bad.append(f"{group}: no built page {f!r} for: {(it.get('new') or it.get('old'))[:60]}")
                    continue
                raw, text = built(f), norm(built(f))
                for m in as_list(it.get("markup")):
                    if m not in raw and len(files) == 1:
                        bad.append(f"{group} ({f}): markup not on the page: {m}")
                for m in as_list(it.get("old_markup")):
                    if m in raw:
                        bad.append(f"{group} ({f}): old markup still on the page: {m}")
                if it.get("markup") or it.get("link_only"):
                    continue
                if it["kind"] in ("changed", "new", "moved") and norm(it["new"]) not in text:
                    bad.append(f"{group} ({f}): new text not on the page: {it['new'][:80]}")
                if it["kind"] == "changed" and norm(it.get("gate_old") or it["old"]) in text:
                    bad.append(f"{group} ({f}): old text still on the page: {it['old'][:80]}")
            if len(files) > 1:  # a markup shared by several pages must be on at least one of them
                for m in as_list(it.get("markup")):
                    if not any(m in built(f) for f in files if (SITE / f).exists()):
                        bad.append(f"{group}: markup on none of its pages: {m}")
    return bad


def gate_structure():
    bad = []
    for page, (f, rows) in STRUCTURE.items():
        m = re.sub(r"<template\b.*?</template>", "", main_html(f), flags=re.S)  # pop-up contents are not page sections
        covered = set()
        for label, src, probe, auto in rows:
            if probe.startswith("h2:"):
                if not re.search(r"<h2[^>]*>\s*" + re.escape(probe[3:]) + r"\s*</h2>", m):
                    bad.append(f"structure: {page} has no section '{probe[3:]}'")
                covered.add(probe[3:])
            elif probe not in m:
                bad.append(f"structure: {page} lost '{label}' ({probe})")
            if auto:
                covered.update(strip(x) for x in re.findall(auto, m))
        for h in (strip(x) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", m, re.S)):
            if h not in covered:
                bad.append(f"structure: section '{h}' on {page} is not in the structure table (tools/review_pdf.py STRUCTURE)")
    # every write-up and old news post must be reachable from another page
    pages_html = {p: p.read_text(encoding="utf-8") for p in [*SITE.glob("*.html"), *SITE.glob("research/*.html")]}
    for f in sorted((ROOT / "content/essays").glob("*.html")):
        if not any(f'research/{f.name}"' in t or f'href="{f.name}"' in t for p, t in pages_html.items() if p.name != f.name):
            bad.append(f"structure: write-up research/{f.name} is linked from no page")
    idx = built("index.html")
    for f in sorted((ROOT / "content/news-archive").glob("*.html")):
        if f'news/{f.name}"' not in idx:
            bad.append(f"structure: news post news/{f.name} is not linked from Home")
    for label, files, _ in EDIT:
        for p in re.split(r"[;,]\s*", files):
            if p and not p.startswith("rg-db-public") and not (ROOT / p.split(" ")[0]).exists():
                bad.append(f"how-to-edit: {p} does not exist")
    return bad


# ---------------------------------------------------------------- pieces of the document
def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, encoding="utf-8").stdout.rstrip()


def facts():
    ppl, idx, pubs = built("people.html"), built("index.html"), built("publications.html")
    alum = ppl.split('id="alumni"', 1)[-1]
    built_on = re.search(r"Built (\d{4}-\d{2}-\d{2})", idx)
    return {"built": built_on.group(1) if built_on else "?", "members": ppl.count('class="person"'),
            "alumni": alum.count("<tr><td>"), "papers": pubs.count('class="paper"'),
            "news": len(re.findall(r"<li><time", idx)), "writeups": len(list((ROOT / "content/essays").glob("*.html"))), "areas": len(area_pages()),
            "posts": len(list((SITE / "news").glob("*.html")))}


def logo_sizes():
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    w = re.findall(r"\.bg-logo \{[^}]*?width: (\d+px)", css)
    h = re.findall(r"\.brand \.mark \{[^}]*?height: (\d+px)", css)
    return (f"Home logo: <code>.bg-logo</code> width (now {w[-1] if w else '?'}). "
            f"Header logo: <code>.brand .mark</code> height (now {h[-1] if h else '?'}). The last rule in the file wins.")


def summary_html(F):
    sha, dirty = git("rev-parse", "--short", "HEAD"), bool(git("status", "--porcelain"))
    return f"""<section class="first"><h1>A proposed website for the Billinge Group</h1>
<p class="meta">Built {F['built']} from commit {sha}{' plus edits not yet committed' if dirty else ''}.
Live: <a href="{LIVE}">{LIVE}</a></p>
<p class="big">A possible new group website, built from the group&rsquo;s own content. One site in place of the two old ones: <b>thebillingegroup.com</b> (WordPress, last post 2020) and
<b>billingegroup.github.io</b> (built from the group database, last build 2022).</p>
<div class="cols"><div><h2>Site-wide changes</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in SITE_WIDE)}</ul></div>
<div><h2>On the site today</h2><table class="facts">
<tr><td>Pages in the navigation</td><td>{len(PAGES)}</td></tr><tr><td>Research area pages</td><td>{F['areas']}</td></tr><tr><td>Research write-ups (old site)</td><td>{F['writeups']}</td></tr>
<tr><td>Archived news posts</td><td>{F['posts']}</td></tr><tr><td>News items (on Home)</td><td>{F['news']}</td></tr>
<tr><td>Current members</td><td>{F['members']}</td></tr><tr><td>Alumni</td><td>{F['alumni']}</td></tr>
<tr><td>Publications</td><td>{F['papers']}</td></tr></table>
<p class="small">Two sources feed every page: <code>content/</code> in this repository (Simon's prose, news, pictures; edited
by hand) and the group database, <b>rg-db-public</b> on GitHub (people, papers, research areas), pulled fresh at every
build. <code>python build.py</code> turns them into <code>site/</code>.</p></div></div>
<p class="small">Contents: 1 Summary · 2 Site structure · 3 How to edit · 4 What changed, page by page · 5 Recent changes</p></section>"""


def structure_html():
    rows = []
    for page, (f, secs) in STRUCTURE.items():
        m = main_html(f)
        for i, (label, src, probe, auto) in enumerate(secs):
            items = list(dict.fromkeys(strip(x) for x in re.findall(auto, m))) if auto else []
            if page == "Publications" and probe == 'class="papers"':
                yrs = re.findall(r'<h3 id="y(\d{4})">', m)
                items = [f"{m.count('class=\"paper\"')} entries, {yrs[0]} back to {yrs[-1]}"] if yrs else []
            sub = f'<div class="sub">{e("; ".join(items))}</div>' if items else ""
            head = f'<td class="pg" rowspan="{len(secs)}"><b>{page}</b><br><span class="small">{f}</span></td>' if i == 0 else ""
            rows.append(f"<tr>{head}<td>{e(label)}{sub}</td><td class=src>{e(src)}</td></tr>")
    essays = sorted((ROOT / "content/essays").glob("*.html"))
    titles = [re.match(r"<!--\s*title:\s*(.*?)\s*\|", p.read_text(encoding="utf-8")).group(1) for p in essays]
    posts = sorted((ROOT / "content/news-archive").glob("*.html"))
    areas = area_pages()
    if areas:
        heads = list(dict.fromkeys(strip(h) for f in areas for h in re.findall(r"<h2[^>]*>(.*?)</h2>", main_html(f), re.S)))
        rows.append(f'<tr><td class="pg"><b>Research area pages</b><br><span class="small">research/&lt;id&gt;.html</span></td>'
                    f'<td>{len(areas)} pages, one per card on Research: summary and description, then {e(", ".join(heads))} where the area has them'
                    f'</td><td class=src>rg-db-public projects.yml + citations.yml; content/research.yml (paper tags, write-ups)</td></tr>')
    rows.append(f'<tr><td class="pg"><b>Research write-ups</b><br><span class="small">research/&lt;name&gt;.html</span></td>'
                f'<td>{len(essays)} pages from the old site (2014–2017), linked from{" their area page" if areas else " Research"}'
                f'<div class="sub">{e("; ".join(titles))}</div></td><td class=src>content/essays/&lt;name&gt;.html</td></tr>')
    rows.append(f'<tr><td class="pg"><b>News posts</b><br><span class="small">news/&lt;date-title&gt;.html</span></td>'
                f'<td>{len(posts)} posts from the old WordPress site ({posts[0].name[:4]}\u2013{posts[-1].name[:4]}), linked from Home, Earlier news</td>'
                f'<td class=src>content/news-archive/</td></tr>')
    rows.append(f'<tr><td class="pg" rowspan="{len(EVERY_PAGE)}"><b>Every page</b></td>'
                + "</tr><tr>".join(f"<td>{e(a)}</td><td class=src>{e(b)}</td>" for a, b in EVERY_PAGE) + "</tr>")
    return ('<section class="brk"><h1>2 Site structure</h1><p class="small">Pages in navigation order; sections top to bottom; '
            'the file each section comes from. Grey lines list what is in a section today, read from the built page.</p>'
            f'<table class="struct"><tr><th>Page</th><th>Section</th><th>Comes from</th></tr>{"".join(rows)}</table></section>')


def edit_html():
    rows = "".join(f"<tr><td><b>{e(t)}</b></td><td class=src>{e(f)}</td><td>{n.format(logo=logo_sizes())}</td></tr>" for t, f, n in EDIT)
    return ('<section class="brk"><h1>3 How to edit</h1>'
            f'<table class="edit"><tr><th>To</th><th>Edit</th><th>Notes</th></tr>{rows}</table>'
            '<h2>Then</h2><ol class="steps">' + "".join(f"<li>{s}</li>" for s in STEPS) + "</ol>"
            '<p class="small">Full notes: EDITING.md in the repository. Professional information only: no personal emails, '
            'phone numbers or home details on any page.</p></section>')


def shoot(url, out, w=1280, h=1400):
    prof = tempfile.mkdtemp()
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}", f"--window-size={w},{h}",
                    "--virtual-time-budget=8000", f"--screenshot={out}", url], capture_output=True, timeout=180)
    if Path(out).exists():
        Image.open(out).convert("RGB").save(Path(out).with_suffix(".jpg"), quality=72)
        return Path(out).with_suffix(".jpg").as_uri()
    return ""


def item_html(it):
    k = "note" if it.get("note_only") else it["kind"]
    where = ", ".join(as_list(it.get("file"))) if it.get("file") and len(as_list(it["file"])) == 1 else ""
    frm = f'<span class="from">{e(it["from"])}{" → " + e(where) if where else ""}</span>' if it.get("from") else ""
    if k == "changed":
        body = f'<p><del>{e(it["old"])}</del></p><p><ins>{e(it["new"])}</ins></p>'
    elif k == "dropped":
        body = f'<p><del>{e(it["old"])}</del></p>'
    elif k == "note":
        body = f'<p>{e(it["old"])}</p>'
    else:
        body = f'<p>&ldquo;{e(it["new"])}&rdquo;</p>'
    if it.get("image"):
        body += f'<p><img class="shown" src="{(ROOT / it["image"]).as_uri()}" alt=""></p>'
    return f'<div class="item {k}"><span class="tag">{k}</span>{frm}{body}<p class="why">{e(it["why"])}</p></div>'


def counts(items):
    return {k: sum(1 for i in items if i["kind"] == k and not i.get("note_only")) for k in ("moved", "changed", "new", "dropped")}


def changes_html(edits, base, T):
    order = ["Site-wide", *PAGES, "Write-ups and news posts"]
    rows = []
    for g in order:
        c = counts(edits.get(g) or [])
        olds = "<br>".join(e(o) for o in PAGES[g][1]) if g in PAGES else ""
        rows.append(f"<tr><td><b>{g}</b></td><td class=small>{olds}</td>" + "".join(f"<td class=num>{c[k] or ''}</td>" for k in c) + "</tr>")
    out = ['<section class="brk"><h1>4 What changed, page by page</h1>'
           f'<table><tr><th>New page</th><th>Replaces</th><th>Moved</th><th>Changed</th><th>New</th><th>Dropped</th></tr>{"".join(rows)}</table>'
           '<p class="small"><i>moved</i> = Simon\'s words unchanged, in a new place. <i>changed</i> = edited because a fact went out '
           'of date or for a typo (old struck through, new underlined). <i>new</i> = words on neither old site. <i>dropped</i> = left off '
           'the new site; everything dropped is kept in the project\'s <code>sources/</code> mirrors. Each page below: the old page(s) '
           'on the left, the new page on the right (top 1,400 px at 1,280 px wide), then the list.</p></section>']
    for g in order:
        items = edits.get(g) or []
        if g in PAGES:
            f, olds = PAGES[g]
            old_imgs = "".join(f'<figure><img src="{shoot(o, T / f"{g}_old{i}.png")}"><figcaption>{e(o)}</figcaption></figure>' for i, o in enumerate(olds))
            new_url = f"{base}/{f}" if base else (SITE / f).as_uri()
            new_img = f'<figure><img src="{shoot(new_url, T / f"{g}_new.png")}"><figcaption>new: {f}</figcaption></figure>'
            out.append(f'<section class="brk"><h2>{g} <span class=small>{f}</span></h2><div class="pair"><div class="old"><h3>Before</h3>{old_imgs}</div>'
                       f'<div class="new"><h3>After</h3>{new_img}</div></div></section>')
        if items:
            out.append(f'<section class="items brk"><h2>{g}: the words</h2>{"".join(item_html(i) for i in items)}</section>')
    return "".join(out)


def recent_html():
    log = [l.split("\t", 2) for l in git("log", "--date=short", "--format=%ad%x09%h%x09%s", "-n", "40").splitlines() if l]
    days = {}
    for d, h, s in log:
        days.setdefault(d, []).append((h, s))
    body = "".join(f"<h3>{d}</h3><ul>" + "".join(f"<li>{e(s)} <span class=small>{h}</span></li>" for h, s in v) + "</ul>" for d, v in days.items())
    pend = [l[3:] for l in git("status", "--porcelain").splitlines()]
    tops = sorted({p.strip('"').split("/")[0] + ("/" if "/" in p else "") for p in pend})
    pend_html = (f'<h3>Edited, not yet committed</h3><p>{len(pend)} files, in: {e(", ".join(tops))}</p>' if pend else "")
    return f'<section class="brk"><h1>5 Recent changes</h1>{pend_html}{body}</section>'


CSS = """
@page { size: 11in 8.5in; margin: .45in; }
body { font: 10pt/1.38 "Segoe UI", Arial, sans-serif; color: #1f2933; }
h1 { color: #0B3C5D; font-size: 20pt; margin: 0 0 6px; } h2 { color: #0B3C5D; font-size: 14pt; margin: 0 0 8px; }
h3 { margin: 8px 0 4px; font-size: 10.5pt; color: #52606d; text-transform: uppercase; letter-spacing: .06em; }
.first h1 { font-size: 26pt; } .meta { color: #52606d; margin: 0 0 10px; } .big { font-size: 13pt; max-width: 9in; }
.cols { display: grid; grid-template-columns: 1.25fr 1fr; gap: 28px; margin-top: 10px; } .cols ul { margin: 0; padding-left: 18px; } .cols li { margin: 4px 0; }
.small { font-size: 8.5pt; color: #52606d; font-weight: 400; } code { font-size: 9pt; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; } th, td { border-bottom: 1px solid #d5dbe1; padding: 4px 8px; text-align: left; vertical-align: top; }
th { font-size: 8.5pt; color: #52606d; text-transform: uppercase; } td.num { text-align: center; font-weight: 700; font-size: 12pt; }
table.facts td:last-child { text-align: right; font-weight: 700; } table.facts { width: auto; min-width: 3.2in; }
table.struct td, table.edit td { font-size: 9pt; padding: 3px 8px; } td.pg { border-right: 1px solid #d5dbe1; width: 1.35in; background: #f5f8fa; }
td.src { font-family: Consolas, monospace; font-size: 8.3pt; color: #0B3C5D; width: 3.5in; } .sub { color: #6b7785; font-size: 8pt; }
table.struct tr, table.edit tr, .item { page-break-inside: avoid; }
.steps li { margin: 3px 0; }
.brk { page-break-before: always; } .pair { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.pair figure { margin: 0 0 8px; } .pair .old img { width: 100%; max-height: 3.05in; object-fit: cover; object-position: top; border: 1px solid #ccc; }
.pair .new img { width: 100%; max-height: 6.3in; object-fit: cover; object-position: top; border: 2px solid #0B3C5D; }
figcaption { font-size: 8pt; color: #52606d; }
.item { border: 1px solid #e1e5ea; border-radius: 6px; padding: 5px 10px; margin: 0 0 6px; }
.item p { margin: 3px 0; } .tag { display: inline-block; font-size: 8pt; font-weight: 700; text-transform: uppercase; padding: 1px 6px; border-radius: 3px; margin-right: 6px; color: #fff; }
.changed .tag { background: #b45309; } .dropped .tag { background: #b91c1c; } .moved .tag { background: #1d4ed8; } .new .tag { background: #047857; } .note .tag { background: #52606d; }
.from { font-size: 8.5pt; color: #52606d; } del { color: #b91c1c; } ins { color: #047857; text-decoration: underline; }
.why { font-size: 9pt; color: #52606d; } img.shown { height: 1in; width: auto; border: 0; }
section ul li .small { margin-left: 6px; }
"""


def main():
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else ""
    edits = yaml.safe_load((ROOT / "content/edits.yml").read_text(encoding="utf-8"))
    unknown = [g for g in edits if g not in PAGES and g not in GROUPS]
    bad = [f"edits.yml: unknown group '{g}'" for g in unknown] + gate_edits(edits) + gate_structure()
    if bad:
        print("GATE FAILED\n  " + "\n  ".join(bad))
        sys.exit(1)
    T = Path(tempfile.mkdtemp())
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
           + summary_html(facts()) + structure_html() + edit_html() + changes_html(edits, base, T) + recent_html() + "</body></html>")
    src = T / "review.html"
    src.write_text(doc, encoding="utf-8")
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".part")
    subprocess.run([CH, "--headless=new", "--disable-gpu", f"--user-data-dir={tempfile.mkdtemp()}", "--no-pdf-header-footer",
                    f"--print-to-pdf={tmp}", src.as_uri()], capture_output=True, timeout=300)
    tmp.replace(OUT)
    print(f"gate OK; wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
