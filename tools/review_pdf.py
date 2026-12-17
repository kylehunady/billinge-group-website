"""review/site-changes.pdf: the change record of the proposed Billinge Group website, for a reviewer who gets the PDF
and a link to the repository. Not needed to run or edit the site.

  front (2 pages)  1: what this is, the links, which old pages each new page replaces
                   2: the repository, one line per entry, and how the site updates
  old and new      one sheet per main page, in navigation order (plus one research area page, Talks and one old news
                   post as examples): the old page(s) on the left, the new page on the right, at the same scale.
                   Pages with a section worth seeing further down get a second sheet (LOWER). A page with no old
                   counterpart is shown alone, its top and further down.
  details          notable site-wide changes, then every item in content/edits.yml by page (old struck, new underlined)

Gates (any failure stops the PDF, exit 1):
  - content/edits.yml: every "changed"/"new"/"moved" text is in its built page and the old text of a "changed" item is
    gone; "markup"/"old_markup" checked against the HTML instead where given (see the header of edits.yml);
  - every write-up and old news post is linked from another page; every path in TREE exists.

Old pages are shot from their public URLs; new pages straight from site/ on disk. Reduced motion is forced, so Home
shows the finished logo. Needs Google Chrome (path in CH) and Pillow.

Usage: python build.py && python -I tools/review_pdf.py
"""
import html, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUT = ROOT / "review/site-changes.pdf"
LIVE = "https://kylehunady.github.io/billinge-group-website/"
REPO = "https://github.com/kylehunady/billinge-group-website"
WP, GH = "https://thebillingegroup.com", "https://billingegroup.github.io"
OLD_SITES = [  # (label, address, what it is)
    ("WordPress site", "thebillingegroup.com", "the group's narrative site: write-ups, news posts (last 2020), member pages; edited by hand"),
    ("Database site", "billingegroup.github.io", "generated from the group database (people, publications, projects); last built 2022"),
]
PAGES = {  # nav order: new page -> (built file, old pages it replaces); also the groups of edits.yml
    "Home": ("index.html", [WP + "/", GH + "/index.html"]),
    "Research": ("research.html", [WP + "/research/", GH + "/projects.html"]),
    "People": ("people.html", [WP + "/simon-billinge/", GH + "/former/"]),
    "Publications": ("publications.html", [GH + "/people/sbillinge.html"]),
    "Software": ("software.html", [WP + "/xpdfsuite-2/", WP + "/software-for-complex-modeling-and-nanostructure-determination-2/"]),
    "Join": ("join.html", [WP + "/opportunities/", GH + "/jobs/phdr.html"]),
}
GROUPS = {"Site-wide": "index.html", "Write-ups and news posts": None}  # edits.yml groups that are not one nav page
# page 1: new page -> what it takes from each old site (WordPress, database site)
PAGE_MAP = [
    ("Home", "home page: group statement, video, news", "home page: group statement, list of people, 5 news items"),
    ("Research", "Research, Areas, 6 research write-ups", "projects.html (the database projects)"),
    ("Research area pages (7)", "", "one per active project in the database"),
    ("People", "Simon Billinge, Former Members, 27 member pages", "people/*.html, former/ (about 180 pages)"),
    ("Publications", "", "people/sbillinge.html (his publication list)"),
    ("Talks (under Publications)", "", "talks were in the database but on neither site"),
    ("Software", "xPDFsuite, Software for Complex Modeling", ""),
    ("Join", "Opportunities, Contact", "jobs/phdr.html, jobs/ugmr.html"),
    ("Old news posts (76)", "every news post, kept whole as its own page", "news items (copied into the news list)"),
]
# the comparison sheets get a second sheet for these: anchor id on the new page -> what is there
# (Home is short enough that its news and papers are on the first sheet)
LOWER = {"research.html": ("projects", "Research area cards"),
         "people.html": ("photos", "Group photos and alumni"), "software.html": ("diffpy-cmi", "Program cards")}
EXAMPLE_POST = "news/2015-08-04-tfpdf-thin-film-pdf.html"  # the one old news post shown (any other if it is gone)

# page 2: the repository, one line per entry; every path must exist
TREE = [
    (".github/workflows/pages.yml", "builds and publishes the site (GitHub only looks for it here)"),
    ("README.md", "how the site works and which file each kind of change goes in"),
    ("CLAUDE.md", "short notes for an AI assistant (or anyone) working on the repo"),
    ("build.py", "content/ + the group database -> site/ (the finished site; never committed)"),
    ("template.html", "header and footer of every page"),
    ("style.css", "colours, fonts, layout (named at the top)"),
    ("site.js", "search boxes and pop-ups"),
    ("content/", "everything the site shows that is not in the group database:"),
    ("content/home.html", "page text (also research.html, software.html, join.html)"),
    ("content/news.yml", "news items: date, one sentence, link"),
    ("content/news-archive/", "the 76 old WordPress news posts, one file each"),
    ("content/essays/", "the old research write-ups"),
    ("content/research.yml", "per research area: picture, order, its papers"),
    ("content/software.yml", "the Software page's program cards"),
    ("content/site.yml", "address, email, footer links (also facilities.yml, photos.yml)"),
    ("content/images/", "pictures; brand/ = the logo and make_logo.py, its generator"),
    ("content/edits.yml", "this change record (read only by tools/review_pdf.py)"),
    ("tools/", "scripts run by hand, rarely: banner dots, tab icons, member photos, this PDF"),
]

# notable changes: (what, in plain words; which old site it departs from)
NOTABLE = [
    ("One site with six pages in place of the two old sites.", "Both"),
    ("One flat navigation bar, no dropdowns; the current page is marked, and every page but Home has a breadcrumb trail back.", "WordPress (dropdown menus); database site (its own menu)"),
    ("People, papers, talks and research areas are read from the group database at every build, so they stay current without editing the site.", "Database site (built by hand, last in 2022)"),
    ("Publishes itself: GitHub builds the site on every change and every night.", "WordPress.com hosting; database site built by hand"),
    ("A group logo (B and G with a PDF trace as the seam), and a browser-tab icon from it that follows light and dark browser themes.", "Neither had a logo"),
    ("One navy for bars, banner and headings, white pages, the group's own palette; navigation and the BILLINGE GROUP wordmark in Figtree, which travels with the site, so the wordmark looks the same on every computer.", "Both used stock themes"),
    ("Home: a banner with the logo and the group's tagline over measured PDF data, the group statement, one button to Research and a link to Join, then news and selected papers.", "WordPress home (statement and a video); database home (statement and a list of people)"),
    ("Works on phones: navigation as a 3 x 2 grid, two member photos to a row, stacked alumni entries, tap-sized links.", "Both were desktop layouts"),
    ("People: each card is photo, name and year joined. The institution shows only for visitors and alumni, because the database still names Columbia for current members who joined before the move. GitHub, ORCID and more open in a pop-up.", "Database site (a page per person)"),
    ("Talks have their own page under Publications, linked from the top of it, so Publications opens on the papers.", "Neither (talks were only in the database)"),
    ("Software: one card per program, of one shape: picture, name, 3 lines of Simon's words, two links and a More window with the rest and the program's paper (from the group database). The internal tool cards (style sheets, the database itself) were cut.", "WordPress software pages"),
    ("Join keeps its Contact section (address and email) though the footer repeats it: it is where people look for it.", "WordPress Opportunities and Contact pages"),
    ("News lives on Home: the 3 newest items, the rest folded under \u201cNews, 2011\u20132020\u201d. The old posts are kept whole as pages. Nothing between 2020 and 2025 was posted on either site.", "WordPress news (to 2020); database news (to 2019)"),
    ("The footer writes the email as \u201csbillinge (AT) ucsb.edu\u201d on purpose, against address-harvesting bots; Join and Software have a clickable address.", "Both showed Columbia addresses"),
    ("UCSB affiliation, title and address throughout. Columbia wording was changed only where it stated a fact that is no longer true; every change is listed on the following pages.", "Both (frozen at Columbia)"),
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


def site_of(text):
    """Which old site a URL or 'from' line names: (css class, label)."""
    t = str(text or "")
    if t.lower().startswith("neither"):
        return [("nw", "Neither old site")]
    out = []
    if "thebillingegroup.com" in t or "wordpress" in t.lower():
        out.append(("wp", "WordPress site"))
    if "billingegroup.github.io" in t or "database" in t.lower():
        out.append(("db", "Database site"))
    return out or [("nw", "Neither old site")]


def h1_of(f):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", main_html(f), re.S)
    return strip(m.group(1)) if m else f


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
                if it.get("markup") or it.get("old_markup") or it.get("link_only"):
                    continue
                if it["kind"] in ("changed", "new", "moved") and norm(it["new"]) not in text:
                    bad.append(f"{group} ({f}): new text not on the page: {it['new'][:80]}")
                if it["kind"] == "changed" and norm(it.get("gate_old") or it["old"]) in text:
                    bad.append(f"{group} ({f}): old text still on the page: {it['old'][:80]}")
            if len(files) > 1:  # a markup shared by several pages must be on at least one of them
                for m in as_list(it.get("markup")):
                    if not any(m in built(f) for f in files if (SITE / f).exists()):
                        bad.append(f"{group}: markup on none of its pages: {m}")
            if not it.get("from"):
                bad.append(f"{group}: item without 'from' (which old site): {(it.get('new') or it.get('old'))[:60]}")
    return bad


def gate_links():
    """Every write-up and old news post is reachable from another page; every path on page 2 exists."""
    bad = []
    pages_html = {p: p.read_text(encoding="utf-8") for p in [*SITE.glob("*.html"), *SITE.glob("research/*.html")]}
    for f in sorted((ROOT / "content/essays").glob("*.html")):
        if not any(f'research/{f.name}"' in t or f'href="{f.name}"' in t for p, t in pages_html.items() if p.name != f.name):
            bad.append(f"write-up research/{f.name} is linked from no page")
    idx = built("index.html")
    for f in sorted((ROOT / "content/news-archive").glob("*.html")):
        if f'news/{f.name}"' not in idx:
            bad.append(f"news post news/{f.name} is not linked from Home")
    bad += [f"TREE: {p} does not exist" for p, _ in TREE if not (ROOT / p).exists()]
    return bad


# ---------------------------------------------------------------- front pages
def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, encoding="utf-8").stdout.rstrip()


def facts():
    ppl, idx, pubs = built("people.html"), built("index.html"), built("publications.html")
    alum = ppl.split('id="alumni"', 1)[-1]
    built_on = re.search(r"Updated (.+?) from", idx)
    return {"built": built_on.group(1) if built_on else "?", "members": ppl.count('class="person"'),
            "alumni": alum.count("<tr><td>"), "papers": pubs.count('class="paper"'), "areas": len(area_pages()),
            "posts": len(list((SITE / "news").glob("*.html"))), "talks": built("talks.html").count('class="talk"')}


def chips(text):
    return "".join(f'<span class="site {c}">{l}</span>' for c, l in site_of(text))


def cover_html(F):
    sha, dirty = git("rev-parse", "--short", "HEAD"), bool(git("status", "--porcelain"))
    sites = "".join(f'<li>{chips(a)} <b>{e(a)}</b>: {e(w)}.</li>' for _, a, w in OLD_SITES)
    pm = "".join(f'<tr><td><b>{e(n)}</b></td><td>{e(w) or "&ndash;"}</td><td>{e(d) or "&ndash;"}</td></tr>' for n, w, d in PAGE_MAP)
    return f"""<section class="first"><div class="band"><h1>A proposed website for the Billinge Group</h1>
<p>Old and new, page by page</p></div>
<p class="lede">A proposal: one new site to replace the group's two old ones. It keeps Simon's words, reads people, papers,
talks and research areas from the group database, and rebuilds and publishes itself. Nothing about the old sites has been
changed; both are still online.</p>
<p class="big">Live site: <a href="{LIVE}">{LIVE}</a><br>Repository: <a href="{REPO}">{REPO}</a></p>
<ul class="sites">{sites}</ul>
<table class="map"><tr><th>New page</th><th>Replaces, from the <span class="site wp">WordPress site</span></th>
<th>Replaces, from the <span class="site db">Database site</span></th></tr>{pm}</table>
<p class="meta">Page 2: the repository. Then each main page, old on the left and new on the right. The details of every
change are at the end. Built {F['built']} from commit {sha}{' plus edits not yet committed' if dirty else ''}:
{F['members']} current members, {F['alumni']} alumni, {F['papers']} publications, {F['talks']} talks,
{F['areas']} research-area pages, {F['posts']} old news posts.</p></section>"""


def repo_html():
    sub = lambda p: p.startswith("content/") and p != "content/"
    rows = "".join(f'<tr><td class="src{" sub2" if sub(p) else ""}">{e(p[8:] if sub(p) else p)}</td><td>{e(w)}</td></tr>' for p, w in TREE)
    return f"""<section class="brk"><h1>The repository</h1>
<div class="cols"><div><table class="tree">{rows}</table></div>
<div><h2>How it updates</h2><ul class="how">
<li><b>People, papers, talks, research areas</b> live in the group database (<b>rg-db-public</b> on GitHub), as before.
The site reads it at every build, so a new member or paper appears without touching this repository.</li>
<li><b>Everything else</b> (page text, news, pictures, software cards, colours) is in this repository, in <code>content/</code>
and a few files at the top.</li>
<li><b>Publishing</b>: GitHub builds and publishes the site on every change, every night, and on demand
(Actions tab, Run workflow). Nobody needs Python: a file can be edited on github.com.</li>
<li><b>Safety</b>: the build stops if page text hard-codes a member's name, Simon's email or the address, so each fact
has one home. A failed build leaves the last good site online.</li>
<li><b>Where to edit what</b>: the table in README.md (one row per kind of change).</li>
</ul>
<p class="small">Before: the WordPress site was edited in the WordPress editor; the database site was generated from the
database by hand, last in 2022.</p></div></div></section>"""


# ---------------------------------------------------------------- old and new, side by side
COL_W = lambda n: (10.1 - .16 * (n - 1)) / n  # inches across the page for n columns
SHOT_H = 6.7  # inches of screenshot height on a sheet
px = lambda n: int(SHOT_H / COL_W(n) * 1280)  # page pixels (at 1,280 wide) that fill one column of n


def shoot(url, out, anchor=None, tmp=None):
    """A 1,280 px wide screenshot of url, 5,000 px tall, to out (PNG). anchor: the page (on disk) pulled up in an
    iframe so the element with that id sits at the top (headless Chrome paints a scrolled page blank)."""
    if anchor:
        wrap = Path(tmp) / (Path(out).stem + "_wrap.html")
        wrap.write_text(f'<!DOCTYPE html><body style="margin:0;overflow:hidden"><iframe id="f" src="{e(url)}" '
                        f'style="width:1280px;height:16000px;border:0;display:block"></iframe><script>'
                        f'document.getElementById("f").addEventListener("load", function () {{ var d = this.contentDocument, '
                        f'x = d && d.getElementById("{anchor}"); if (x) this.style.marginTop = -(x.getBoundingClientRect().top - 24) + "px"; }});'
                        f'</script></body>', encoding="utf-8")
        url = wrap.as_uri()
    # reduced motion: Home then shows the still logo (the animation's end state), never a frame from mid-sweep
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-prefers-reduced-motion",
                    "--allow-file-access-from-files", f"--user-data-dir={tempfile.mkdtemp()}", "--window-size=1280,5000",
                    "--virtual-time-budget=8000", f"--screenshot={out}", url], capture_output=True, timeout=180)
    return Path(out) if Path(out).exists() else None


def seg(png, y0, h, out):
    """Rows y0..y0+h of a shot as a JPEG file URI (white below the page's end); None if that stretch is blank."""
    if not png:
        return None
    im = Image.open(png).convert("RGB")
    part = im.crop((0, y0, 1280, min(y0 + h, im.height)))
    g = part.convert("L").point(lambda v: 255 if v < 235 else 0)
    if sum(g.histogram()[255:]) < .004 * part.width * part.height:
        return None
    canvas = Image.new("RGB", (1280, h), "white")
    canvas.paste(part, (0, 0))
    canvas.save(out, quality=70)
    return Path(out).as_uri()


def sheets():
    """(title, built file, old URLs, caption) for the comparison, in navigation order."""
    areas = area_pages()
    posts = sorted((SITE / "news").glob("*.html"))
    post = EXAMPLE_POST if (SITE / EXAMPLE_POST).exists() else f"news/{posts[0].name}"
    old_post = re.search(r"old: (\S+)", (ROOT / "content/news-archive" / Path(post).name).read_text(encoding="utf-8"))
    cap = {"Home": "Two home pages become one: logo banner, the group statement, then news and selected papers.",
           "Research": "The WordPress research page and the database projects list become one page of research-area cards.",
           "People": "Simon's page and the alumni list join the current members on one page.",
           "Publications": "Simon's publication list, read from the database at every build, by year with a filter box.",
           "Software": "Two WordPress software pages become one page of program cards.",
           "Join": "Opportunities, Contact and the database job pages become one page."}
    out = []
    for name, (f, olds) in PAGES.items():
        out.append((name, f, olds, cap[name]))
        if name == "Research" and areas:
            out.append((f"Research area: {h1_of(areas[0])}", areas[0], [],
                        f"An example: one of the {len(areas)} research area pages, one per active project in the group database."))
        if name == "Publications":
            out.append(("Talks", "talks.html", [], "Talks were in the database but on neither site; now a page under Publications."))
    out.append((f"Old news post: {h1_of(post)}", post, [old_post.group(1).replace("http://", "https://")] if old_post else [],
                f"An example: each of the {len(posts)} WordPress news posts is kept whole as its own page, linked from Home."))
    return out


def label(kind, url, lower=False):
    far = " &middot; further down" if lower else ""
    tag = {"wp": "BEFORE &middot; WordPress site", "db": "BEFORE &middot; Database site", "new": "AFTER &middot; new site",
           "only": "NEW &middot; no old page"}[kind]
    return f'<div class="lab"><span class="site {"nw" if kind == "only" else kind}">{tag}{far}</span><span class="url">{e(url.split("://", 1)[-1])}</span></div>'


def compare_html(T):
    S = sheets()
    jobs = []
    for i, (_, f, olds, _) in enumerate(S):
        jobs += [(o, T / f"o{i}_{k}.png", {}) for k, o in enumerate(olds)]
        jobs.append(((SITE / f).as_uri(), T / f"n{i}.png", {}))
        if f in LOWER:
            jobs.append(((SITE / f).as_uri(), T / f"n{i}_low.png", {"anchor": LOWER[f][0], "tmp": T}))
    with ThreadPoolExecutor(4) as pool:
        shot = dict(zip([j[1] for j in jobs], pool.map(lambda j: shoot(j[0], j[1], **j[2]), jobs)))
    out, n_sheet = [], 0

    def sheet(title, caption, cols):
        nonlocal n_sheet
        n_sheet += 1
        figs = "".join(f"<figure>{lab}<img src=\"{img}\"></figure>" for lab, img in cols)
        out.append(f'<section class="brk cmp"><div class="sh-head"><h2>{title}</h2><span class="cap">{e(caption)}</span></div>'
                   f'<div class="cols{len(cols)}">{figs}</div></section>')

    for i, (title, f, olds, caption) in enumerate(S):
        url = LIVE + f
        n = len(olds) + 1 if olds else 2
        cols = [(label(site_of(o)[0][0], o), seg(shot[T / f"o{i}_{k}.png"], 0, px(n), T / f"o{i}_{k}.jpg")) for k, o in enumerate(olds)]
        cols.append((label("new" if olds else "only", url), seg(shot[T / f"n{i}.png"], 0, px(n), T / f"n{i}_a.jpg")))
        if not olds:  # no old page: the new page's top and, beside it, further down
            cols.append((label("only", url, True), seg(shot[T / f"n{i}.png"], px(2), px(2), T / f"n{i}_b.jpg")))
        sheet(e(title), caption, [c for c in cols if c[1]])
        if f in LOWER:  # the old pages further down (where not blank) beside the new page's lower section
            y0 = px(n)
            keep = [(k, o) for k, o in enumerate(olds) if seg(shot[T / f"o{i}_{k}.png"], y0, px(2), T / f"chk{i}_{k}.jpg")]
            m = max(len(keep) + 1, 2)
            cols = [(label(site_of(o)[0][0], o, True), seg(shot[T / f"o{i}_{k}.png"], y0, px(m), T / f"o{i}_{k}_l.jpg")) for k, o in keep]
            low = shot[T / f"n{i}_low.png"]
            cols.append((label("new", f"{url}#{LOWER[f][0]}", True), seg(low, 0, px(m), T / f"n{i}_l.jpg")))
            if len(cols) == 1:
                cols.append((label("new", url, True), seg(low, px(m), px(m), T / f"n{i}_l2.jpg")))
            sheet(f"{e(title)}, further down", f"{LOWER[f][1]}.", [c for c in cols if c[1]])
    return "".join(out)


# ---------------------------------------------------------------- details
def notable_html():
    rows = "".join(f"<tr><td>{e(w)}</td><td>{chips(d) if 'Both' not in d else chips('thebillingegroup.com billingegroup.github.io')}<div class=small>{e(d)}</div></td></tr>"
                   for w, d in NOTABLE)
    return ('<section class="brk"><h1>Details: notable site-wide changes</h1>'
            '<p class="small">Site-wide decisions, in plain words. The right column says which old site each departs from.</p>'
            f'<table class="notable"><tr><th>What changed</th><th>Departs from</th></tr>{rows}</table></section>')


def item_html(it):
    k = "note" if it.get("note_only") else it["kind"]
    where = ", ".join(as_list(it.get("file"))) if it.get("file") and len(as_list(it["file"])) == 1 else ""
    frm = (f'<span class="from">{chips(it.get("from"))} {e(it.get("from") or "")}{" → " + e(where) if where else ""}</span>')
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


def changes_html(edits):
    order = ["Site-wide", *PAGES, "Write-ups and news posts"]
    rows = []
    for g in order:
        c = counts(edits.get(g) or [])
        olds = "<br>".join(f'{chips(o)} {e(o)}' for o in PAGES[g][1]) if g in PAGES else ""
        rows.append(f"<tr><td><b>{g}</b></td><td class=small>{olds}</td>" + "".join(f"<td class=num>{c[k] or ''}</td>" for k in c) + "</tr>")
    out = ['<section class="brk"><h1>Details: every change of wording, by page</h1>'
           f'<table><tr><th>New page</th><th>Old pages</th><th>Moved</th><th>Changed</th><th>New</th><th>Dropped</th></tr>{"".join(rows)}</table>'
           '<p class="small"><i>moved</i> = Simon\'s words unchanged, in a new place. <i>changed</i> = edited because a fact went out '
           'of date or for a typo (old struck through, new underlined). <i>new</i> = words on neither old site. <i>dropped</i> = left off '
           'the new site (the old sites are still online). <i>note</i> = a remark on layout or design. Each item names the old site it '
           'comes from. Text and citations that come from the group database are shown as the database gives them.</p>']
    for g in order:
        items = edits.get(g) or []
        if items:
            out.append(f'<section class="items"><h2>{g}</h2>{"".join(item_html(i) for i in items)}</section>')
    return "".join(out) + "</section>"


CSS = """
@page { size: 11in 8.5in; margin: .45in; }
body { font: 10pt/1.38 "Segoe UI", Arial, sans-serif; color: #1f2933; margin: 0; }
h1 { color: #13294b; font-size: 20pt; margin: 0 0 8px; } h2 { color: #13294b; font-size: 14pt; margin: 0 0 8px; }
.band { background: #13294b; color: #fff; padding: .18in .3in .14in; margin-bottom: 10px; }
.band h1 { color: #fff; font-size: 24pt; margin: 0; } .band p { margin: 2px 0 0; color: #cfe0f5; font-size: 12pt; }
.lede { font-size: 11.5pt; margin: 0 0 6px; } .big { font-size: 11pt; margin: 0 0 4px; }
.meta { color: #52606d; font-size: 8.5pt; margin: 6px 0 0; }
ul.sites { margin: 0 0 4px; padding-left: 0; list-style: none; font-size: 9pt; } ul.sites li { margin: 1px 0; }
.cols { display: grid; grid-template-columns: 1.05fr 1fr; gap: 26px; }
.small { font-size: 8.5pt; color: #52606d; font-weight: 400; } code { font-size: 9pt; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 8px; } th, td { border-bottom: 1px solid #d5dbe1; padding: 4px 8px; text-align: left; vertical-align: top; }
th { font-size: 8.5pt; color: #52606d; text-transform: uppercase; } td.num { text-align: center; font-weight: 700; font-size: 12pt; }
table.map td { font-size: 9pt; padding: 3px 8px; } table.map td:first-child { width: 2in; }
table.tree td { padding: 3px 6px; font-size: 9pt; line-height: 1.3; } table.tree td.sub2 { padding-left: 20px; }
td.src { font-family: Consolas, monospace; font-size: 8.6pt; color: #13294b; width: 2.2in; }
ul.how { padding-left: 18px; margin: 0 0 10px; } ul.how li { margin: 0 0 7px; }
table.notable td { padding: 3px 8px; font-size: 9pt; line-height: 1.3; } table.notable td:last-child { width: 2.6in; }
table.notable tr, .item { page-break-inside: avoid; }
.brk { page-break-before: always; } .items h2 { margin: 14px 0 6px; break-after: avoid; }
.site { display: inline-block; font-size: 7.5pt; font-weight: 700; padding: 1px 6px; border-radius: 3px; margin-right: 4px; color: #fff; white-space: nowrap; }
.site.wp { background: #7c3aed; } .site.db { background: #0f766e; } .site.nw { background: #52606d; } .site.new { background: #13294b; }
.cmp { page-break-inside: avoid; }
.sh-head { display: flex; align-items: baseline; gap: 4px 14px; margin-bottom: 5px; }
.sh-head h2 { margin: 0; white-space: nowrap; } .cap { font-size: 9pt; color: #52606d; }
.cols1, .cols2, .cols3 { display: grid; gap: .16in; align-items: start; }
.cols2 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .cols3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.cmp figure { margin: 0; min-width: 0; } .cmp img { display: block; width: 100%; height: auto; border: 1px solid #c9d1da; }
.cmp .lab { margin: 0 0 3px; }
.cmp .lab .site { font-size: 8.5pt; padding: 2px 8px; } .url { display: block; font-size: 7.2pt; color: #52606d; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.item { border: 1px solid #e1e5ea; border-radius: 6px; padding: 5px 10px; margin: 0 0 6px; }
.item p { margin: 3px 0; } .tag { display: inline-block; font-size: 8pt; font-weight: 700; text-transform: uppercase; padding: 1px 6px; border-radius: 3px; margin-right: 6px; color: #fff; }
.changed .tag { background: #b45309; } .dropped .tag { background: #b91c1c; } .moved .tag { background: #1d4ed8; } .new .tag { background: #047857; } .note .tag { background: #52606d; }
.from { font-size: 8.5pt; color: #52606d; } del { color: #b91c1c; } ins { color: #047857; text-decoration: underline; }
.why { font-size: 9pt; color: #52606d; } img.shown { height: .6in; width: auto; border: 0; }
"""


def main():
    edits = yaml.safe_load((ROOT / "content/edits.yml").read_text(encoding="utf-8"))
    unknown = [g for g in edits if g not in PAGES and g not in GROUPS]
    bad = [f"edits.yml: unknown group '{g}'" for g in unknown] + gate_edits(edits) + gate_links()
    if bad:
        print("GATE FAILED\n  " + "\n  ".join(bad))
        sys.exit(1)
    T = Path(tempfile.mkdtemp())
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
           + cover_html(facts()) + repo_html() + compare_html(T) + notable_html() + changes_html(edits) + "</body></html>")
    src = T / "review.html"
    src.write_text(doc, encoding="utf-8")
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".part")
    subprocess.run([CH, "--headless=new", "--disable-gpu", f"--user-data-dir={tempfile.mkdtemp()}", "--no-pdf-header-footer",
                    f"--print-to-pdf={tmp}", src.as_uri()], capture_output=True, timeout=300)
    tmp.replace(OUT)
    print(f"gate OK; wrote {OUT} ({OUT.stat().st_size // 1024} KB); html {src}")


if __name__ == "__main__":
    main()
