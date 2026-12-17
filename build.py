"""Build the Billinge Group website into site/.

    python build.py                 # reads content/ and the group database, writes site/
    python build.py --db PATH       # use another copy of rg-db-public/db

Reads: content/*.html (Simon's prose, edited by hand), content/news.yml, content/research.yml, content/essays/,
content/news-archive/, content/images/, and the group database rg-db-public/db (people.yml, citations.yml,
projects.yml, news.yml, institutions.yml), with the database's own field names. Writes plain HTML files that open
from disk with a double click and need no server. In content, a link written "@/people.html" becomes a relative link.
Lines like <!-- news:3 --> in content pages are filled in here; <!-- logo --> is the animated logo from logo.py. See EDITING.md.
"""
import html, re, shutil, sys
from datetime import date
from pathlib import Path
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))  # logo.py sits beside this file (python -I leaves it off the path)
import logo  # noqa: E402

ROOT = Path(__file__).resolve().parent
C, OUT = ROOT / "content", ROOT / "site"
DB = next((p for p in [Path(sys.argv[sys.argv.index("--db") + 1]) if "--db" in sys.argv else None,
                       ROOT / "db", ROOT / "sources/repos/rg-db-public/db"] if p and (p / "people.yml").exists()), None)
NAV = [("index.html", "Home"), ("research.html", "Research"), ("people.html", "People"),
       ("publications.html", "Publications"), ("software.html", "Software"), ("join.html", "Join")]
# no news page (Kyle 2026-12-16): Home lists the newest news, the rest sit under "Earlier news" there; old posts link back to it
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
e = html.escape
WARNINGS = {}  # database problems found while building (printed at the end; fix them in rg-db-public)


def warn(msg):
    WARNINGS[msg] = 1


def y(name):
    return yaml.safe_load((DB / name).read_text(encoding="utf-8")) or {}


def month(v):
    s = str(v or "").strip().lower()[:3]
    return int(s) if s.isdigit() else MONTHS.get(s, 0)


def tex(s):
    """Citation text as stored (BibTeX-ish) -> plain text."""
    s = str(s or "")
    s = re.sub(r"\\[`'^\"~]\{?(\w)\}?", r"\1", s).replace("--", "\u2013")
    s = re.sub(r"\$_\{?(\w+)\}?\$|_\{(\w+)\}", lambda m: m.group(1) or m.group(2), s)
    return re.sub(r"[{}$\\]", "", s).strip()


def linkify(s):
    return re.sub(r"(https?://[^\s<]+[^\s<.,)])", r'<a href="\1">\1</a>', e(s).replace("\\\n", " ").replace("\\ ", " "))


# ---------------------------------------------------------------- database -> view data
def people():
    ppl, inst = y("people.yml"), y("institutions.yml")
    year = lambda d: str(d.get("begin_year") or d.get("begin_date") or "")[:4]
    endy = lambda d: str(d.get("end_year") or d.get("end_date") or "")[:4]
    now_y = str(date.today().year)

    def org(o, who=""):
        """Institution name. A bare slug the database cannot resolve (e.g. 'upavia') is hidden and reported."""
        if not o:
            return ""
        if o in inst:
            return inst[o].get("name", o)
        if re.fullmatch(r"[a-z0-9_.-]+", str(o)):
            warn(f"{who}: institution '{o}' is not in institutions.yml (left off the page)")
            return ""
        return str(o)

    def in_group(d):
        return d.get("group") == "bg" or d.get("advisor") == "sbillinge"

    def kind(d):  # by the position held; the database "status" only when the position says nothing
        for t in (" " + str(d.get("position", "")) + " " + str(d.get("degree", "")) + " ", " " + str(d.get("status", "")) + " "):
            k = kind_of(t.lower())
            if k:
                return k
        return "Other members"

    def kind_of(t):
        for k, words in [("Visitors", ["visit"]), ("Undergraduate researchers", ["undergrad", "bs ", "summer"]),
                         ("Masters researchers", ["master", " ms", "ms "]), ("Graduate students", ["phd", "graduate"]),
                         ("Postdocs and scientists", ["postdoc", "post-doc", "post doc", "scientist", "fellow", "professor", "physicist"])]:
            if any(w in t for w in words):
                return k
        return None
    current, alumni = [], []
    for pid, p in ppl.items():
        if pid == "sbillinge":
            continue
        entries = [dict(x, _edu=False) for x in p.get("employment") or []] + [dict(x, _edu=True) for x in p.get("education") or []]
        mine = [d for d in entries if in_group(d)] or ([d for d in entries if d.get("organization") == "ucsb"] if p.get("active") else [])
        if not mine:
            continue
        # an entry with no start year sorts last if it has no end either (the open, current entry), else first
        mine.sort(key=lambda d: year(d) or ("9999" if not endy(d) else "0"))
        first, last = mine[0], mine[-1]
        row = {"id": pid, "name": p["name"], "avatar": p.get("avatar", ""), "orcid": p.get("orcid_id", ""),
               "github": p.get("github_id", ""), "kind": kind(last), "role": last.get("position") or last.get("degree", ""),
               "org": org(last.get("organization") or last.get("institution"), p["name"]), "from": year(first), "to": endy(last)}
        if row["org"] == org("ucsb"):  # the group's home: only other institutions are named on a card
            row["org"] = ""
        if p.get("active"):
            # "Joined" = start of the current stint (the open entry), not of the first one
            row["from"] = year(last)
            if not row["from"]:
                warn(f"{p['name']}: current group entry has no start year (no 'Joined' shown)")
            current.append(row)
        else:
            if row["to"] and (row["to"] > now_y or (row["from"] and row["to"] < row["from"])):
                warn(f"{p['name']}: impossible end year {row['to']} (start {row['from'] or '?'}); shown as unknown")
                row["to"] = "?"
            later = [d for d in entries if not d["_edu"] and not in_group(d) and year(d) >= (row["to"].strip("?") or "0")]
            later.sort(key=lambda d: year(d), reverse=True)
            now = later[0] if later else None
            pos = str(now.get("position_full") or now.get("position") or "") if now else ""
            pos = "" if pos.lower() == "unknown" else pos[:1].upper() + pos[1:]
            row["now"] = ", ".join(x for x in [pos, org(now.get("organization"), p["name"])] if x) if now else ""
            alumni.append(row)
    return ppl["sbillinge"], current, alumni


def papers():
    out = []
    for key, c in y("citations.yml").items():
        if c.get("entrytype") in ("misc", "unpublished"):
            continue
        auth = [tex(a) for a in c.get("author") or []]
        if len(auth) > 10:
            auth = auth[:7] + ["\u2026"] + auth[-2:]
        venue = tex(c.get("journal") or c.get("booktitle") or c.get("publisher") or c.get("school") or "")
        doi = str(c.get("doi") or "").strip()
        out.append({"key": key, "year": int(str(c.get("year") or 0)[:4] or 0), "m": month(c.get("month")),
                    "authors": auth, "title": tex(c.get("title")), "venue": venue, "vol": tex(c.get("volume") or ""),
                    "pages": re.sub(r"\s*\(\d{4}\)\s*$", "", tex(c.get("pages") or "")), "url": f"https://doi.org/{doi}" if doi and doi.lower() not in ("tbd", "none") else (c.get("url") or ""),
                    "tags": [t.strip() for t in str(c.get("tags") or "").split(",") if t.strip()]})
    return sorted(out, key=lambda p: (p["year"], p["m"]), reverse=True)


def news_items():
    items = []
    for n in y("news.yml").values():
        d = f"{n['year']:04d}-{month(n.get('month')):02d}-{int(n.get('day') or 1):02d}"
        items.append({"date": d, "body": linkify(n["body"]), "url": ""})
    for n in yaml.safe_load((C / "news.yml").read_text(encoding="utf-8")) or []:
        items.append({"date": str(n["date"]), "body": e(n["body"]), "url": n.get("url", "")})
    for f in (C / "news-archive").glob("*.html"):
        h = head(f)
        items.append({"date": h["date"], "body": e(h["title"]), "url": "@/news/" + f.name, "archive": True})
    return sorted(items, key=lambda n: n["date"], reverse=True)


def head(f):
    m = re.match(r"<!--(.*?)-->", f.read_text(encoding="utf-8"), re.S)
    return {k.strip(): v.strip() for k, v in (x.split(":", 1) for x in m.group(1).split(" | "))}


# ---------------------------------------------------------------- HTML pieces
def nice_date(d):
    p = d.split("-")
    if len(p) == 1:
        return p[0]
    mon = list(MONTHS)[int(p[1]) - 1].capitalize() if int(p[1]) else ""
    return f"{mon} {p[0]}" if len(p) == 2 else f"{int(p[2])} {mon} {p[0]}"


def news_li(n):
    t = f'<a href="{e(n["url"])}">{n["body"]}</a>' if n["url"] else n["body"]
    return f'<li><time datetime="{e(n["date"])}">{nice_date(n["date"])}</time> <span>{t}</span></li>'


def paper_li(p, short=False):
    """One paper. short=True: title, journal, year only (Home)."""
    a = ", ".join(f"<b>{e(x)}</b>" if "Billinge" in x else e(x) for x in p["authors"])
    title = f'<a href="{e(p["url"])}">{e(p["title"])}</a>' if p["url"] else e(p["title"])
    parts = [f"<em>{e(p['venue'])}</em>" if p["venue"] else "", f"<b>{e(p['vol'])}</b>" if p["vol"] and not short else "",
             e(p["pages"]) if not short else "", str(p["year"])]
    tail = ", ".join(x for x in parts if x)
    au = "" if short else f'<span class="au">{a}</span>'
    return f'<li class="paper">{title}{au}<span class="src">{tail}</span></li>'


def face(p, big=False):
    """Photo from content/images/people/<id>.jpg if there is one, else the person's initials."""
    ini = "".join(w[0] for w in re.sub(r"\(.*?\)", "", p["name"]).split()[:2])
    pic = next((f for f in (C / "images/people").glob(f"{p.get('id', '-')}.*")), None) if (C / "images/people").exists() else None
    img = f'<img src="@/images/people/{e(pic.name)}" alt="" loading="lazy">' if pic else ""
    return f'<span class="avatar{" big" if big else ""}" aria-hidden="true">{e(ini)}{img}</span>'


def people_page(pi, current, alumni):
    links = [f'<a href="{e(pi["google_scholar_url"])}">Google Scholar</a>' if pi.get("google_scholar_url") else "",
             f'<a href="https://orcid.org/{e(pi["orcid_id"])}">ORCID</a>' if pi.get("orcid_id") else "",
             '<a href="https://github.com/sbillinge">GitHub</a>']
    bio = "".join(f"<p>{e(x.strip())}</p>" for x in pi["bio"].split("\n\n") if x.strip())
    order = ["Postdocs and scientists", "Graduate students", "Masters researchers", "Undergraduate researchers", "Visitors", "Other members"]
    one = dict(zip(order, ["postdoc or scientist", "graduate student", "masters researcher", "undergraduate researcher", "visitor", "other member"]))
    h = ['<header class="page-head"><h1>People</h1></header>',
         f'<section class="pi" id="pi">{face({"name": pi["name"], "id": "sbillinge"}, True)}<div><h2>{e(pi["name"])}</h2>'
         f'<p class="role">Distinguished Professor of Materials and Director of the California NanoSystems Institute, UC Santa Barbara</p>'
         f'{bio}<p class="links">{" ".join(x for x in links if x)}</p></div></section>',
         '<section id="members">']
    for k in order:
        grp = sorted([p for p in current if p["kind"] == k], key=lambda p: p["name"].split()[-1])
        if not grp:
            continue
        h.append(f"<h2>{k}</h2><ul class='people'>")
        for p in grp:
            ext = " ".join(x for x in [f'<a href="https://github.com/{e(p["github"])}">GitHub</a>' if p["github"] else "",
                                       f'<a href="https://orcid.org/{e(p["orcid"])}">ORCID</a>' if p["orcid"] else ""] if x)
            # the heading already says the role; only visitors and other members, whose titles differ, show theirs
            role = [p["role"].capitalize()] if p["role"] and k in ("Visitors", "Other members") else []
            sub = ", ".join(e(x) for x in role + ([p["org"]] if p["org"] else []))
            h.append(f'<li class="person" id="{e(p["id"])}">{face(p)}<strong>{e(p["name"])}</strong>'
                     f'{"<span>" + sub + "</span>" if sub else ""}'
                     f'{"<span class=joined>Joined " + e(str(p["from"])) + "</span>" if p["from"] else ""}'
                     f'{"<span class=links>" + ext + "</span>" if ext else ""}</li>')
        h.append("</ul>")
    h.append('</section><section id="alumni"><h2>Alumni</h2><input class="filter" type="search" placeholder="Search alumni" '
             'aria-label="Search alumni" data-target="#alumni table tbody tr">')
    for k in order:
        grp = sorted([p for p in alumni if p["kind"] == k], key=lambda p: (str(p["to"].strip("?") or p["from"]), p["name"]), reverse=True)
        if not grp:
            continue
        h.append(f'<details class="role"><summary><h3>{k} <span class="count">{len(grp)}</span></h3></summary>'
                 '<table><thead><tr><th>Name</th><th>In the group</th><th>Latest position</th></tr></thead><tbody>')
        for p in grp:
            yrs = "\u2013".join(str(x) for x in dict.fromkeys([p["from"], p["to"]]) if x)
            now = e(p["now"]) if p["now"] else ""
            h.append(f'<tr><td>{e(p["name"])}</td><td>{e(yrs)}</td><td>{now}</td></tr>')
        h.append("</tbody></table></details>")
    return "\n".join(h) + "</section>"


def publications_page(pi, pubs):
    years = sorted({p["year"] for p in pubs}, reverse=True)
    h = ['<header class="page-head"><h1>Publications</h1>'
         f'<p class="jump"><a href="{e(pi.get("google_scholar_url", ""))}">Google Scholar</a> '
         f'<a href="https://orcid.org/{e(pi.get("orcid_id", ""))}">ORCID</a></p></header>',
         '<section id="all"><input class="filter" type="search" placeholder="Filter by author, title, journal or year" '
         'aria-label="Filter publications" data-target="#all li.paper">'
         '<p class="jump years">' + " ".join(f'<a href="#y{x}">{x}</a>' for x in years) + "</p>"]
    for yr in years:
        h.append(f'<h3 id="y{yr}">{yr}</h3><ol class="papers">' + "".join(paper_li(p) for p in pubs if p["year"] == yr) + "</ol>")
    return "\n".join(h) + "</section>"


def projects_html(pubs):
    extra = yaml.safe_load((C / "research.yml").read_text(encoding="utf-8")) or {}
    out, used = ['<div class="cards">'], set()  # a paper is listed under one project only
    sentences = lambda s: [x for x in re.split(r"(?<=[.!?])\s+", s) if x]
    projs = sorted(y("projects.yml").items(), key=lambda kv: ((extra.get(kv[0]) or {}).get("order", 99), kv[1]["name"]))
    for pid, p in projs:
        if not p.get("active"):
            continue
        x = extra.get(pid) or {}
        img = f'<img src="@/images/{e(x["image"])}" alt="" loading="lazy">' if x.get("image") else ""
        hl = sorted(p.get("highlights") or [], key=lambda d: (d.get("year", 0), d.get("month", 0)))
        recent = "".join(f'<p class="recent"><b>{d["year"]}:</b> {e(d["description"])}</p>' for d in reversed(hl))
        tags = set(x.get("tags") or [])
        rel = [p2 for p2 in pubs if tags & set(p2["tags"]) and p2["key"] not in used][:2]
        used.update(q["key"] for q in rel)
        rel = '<p class="label">Recent papers</p><ol class="papers mini">' + "".join(paper_li(q) for q in rel) + "</ol>" if rel else ""
        essay = head(C / "essays" / f'{x["essay"]}.html')["title"] if x.get("essay") else ""
        links = " ".join(l for l in [f'<a href="@/research/{e(x["essay"])}.html">Write-up: {e(essay)}</a>' if essay else "",
                                     f'<a href="{e(p["website"])}">Website</a>' if p.get("website") else ""] if l)
        desc = re.sub(r"\s+", " ", p.get("description") or "").strip()
        # the card shows the database "summary"; a project without one shows the first two sentences of its description.
        # "More" then shows only what the card does not already say.
        summary = re.sub(r"\s+", " ", p.get("summary") or "").strip() or " ".join(sentences(desc)[:2])
        ds, ss = sentences(desc), sentences(summary)
        rest = " ".join(ds[len(ss):] if ds[:len(ss)] == ss else ds) if desc != summary else ""
        more = (f'<p>{e(rest)}</p>' if rest else "") + recent
        more = f"<details><summary>More about this project</summary>{more}</details>" if more else ""
        out.append(f'<article class="card project" id="{e(pid)}">{img}<h3>{e(p["name"])}</h3><p>{e(summary)}</p>'
                   f'{more}{rel}{"<p class=links>" + links + "</p>" if links else ""}</article>')
    return "\n".join(out) + "</div>"


def essays_html():
    out = ['<div class="cards">']
    for f in sorted((C / "essays").glob("*.html")):
        h, body = head(f), f.read_text(encoding="utf-8")
        img = re.search(r'<img src="([^"]+)"', body)
        body_text = re.sub(r"<img[^>]*>", "", body.split("-->", 1)[1])
        # the teaser starts at the first sentence: skip headings and label-only paragraphs such as "Background:"
        body_text = re.sub(r"<h\d[^>]*>.*?</h\d>|<p>\s*<(strong|b)>[^<]{0,40}</\1>\s*</p>", " ", body_text, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", body_text)
        first = re.sub(r"\s+", " ", html.unescape(text)).strip()
        first = re.match(r"(.{60,260}?[.!?])\s", first + " ").group(1) if len(first) > 60 else first
        out.append(f'<article class="card essay">{"<img src=" + chr(34) + img.group(1) + chr(34) + " alt=" + chr(34) * 2 + " loading=lazy>" if img else ""}'
                   f'<h3><a href="@/research/{f.stem}.html">{e(h["title"])}</a></h3><p>{e(first)}</p></article>')
    return "\n".join(out) + "</div>"


def faces_html(current):
    return '<ul class="faces">' + "".join(f'<li><a href="@/people.html#{e(p["id"])}">{face(p)}<span>{e(p["name"])}</span></a></li>'
                                          for p in sorted(current, key=lambda p: p["name"].split()[-1])) + "</ul>"


# ---------------------------------------------------------------- page assembly
def page(path, title, main, section, description=""):
    depth = path.count("/")
    root = "../" * depth
    nav = "".join(f'<li><a href="{root}{href}"{" aria-current=page" if href == section else ""}>{label}</a></li>' for href, label in NAV)
    t = (ROOT / "template.html").read_text(encoding="utf-8")
    for k, v in {"title": e(title), "description": e(description), "nav": nav, "main": main, "built": date.today().isoformat()}.items():
        t = t.replace("{{" + k + "}}", v)
    t = t.replace("@/", root)
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(t, encoding="utf-8")


def fill(text, blocks):
    text = re.sub(r"<!--(?!\s*(news|featured|faces|projects|essays|logo)\b).*?-->\n?", "", text, flags=re.S)
    return re.sub(r"<!--\s*(\w+)(?::(\d+))?\s*-->", lambda m: blocks[m.group(1)](int(m.group(2) or 0)), text)


def build():
    pi, current, alumni = people()
    pubs, news = papers(), news_items()
    blocks = {"news": lambda n: '<ul class="news">' + "".join(news_li(x) for x in news[:n]) + "</ul>"
                      + (f'<details class="earlier"><summary>Earlier news</summary><ul class="news">{"".join(news_li(x) for x in news[n:])}</ul></details>' if news[n:] else ""),
              "featured": lambda n: '<ol class="papers">' + "".join(paper_li(p, short=True) for p in [p for p in pubs if "highlight" in p["tags"]][:n]) + "</ol>",
              "faces": lambda n: faces_html(current), "logo": lambda n: logo.hero_svg(), "projects": lambda n: projects_html(pubs), "essays": lambda n: essays_html()}
    desc = "The Billinge Group at UC Santa Barbara studies the atomic structure of materials at the nanoscale."
    content = lambda name: fill((C / name).read_text(encoding="utf-8"), blocks)
    page("index.html", "The Billinge Group | UC Santa Barbara", content("home.html"), "index.html", desc)
    page("research.html", "Research | The Billinge Group", content("research.html"), "research.html", desc)
    page("people.html", "People | The Billinge Group", people_page(pi, current, alumni), "people.html", desc)
    page("publications.html", "Publications | The Billinge Group", publications_page(pi, pubs), "publications.html", desc)
    page("software.html", "Software | The Billinge Group", content("software.html"), "software.html", desc)
    page("join.html", "Join us | The Billinge Group", content("join.html"), "join.html", desc)
    for f in sorted((C / "essays").glob("*.html")):
        h = head(f)
        body = fill(f.read_text(encoding="utf-8"), blocks)
        page(f"research/{f.stem}.html", f"{h['title']} | The Billinge Group",
             f'<p class="crumb"><a href="@/research.html#topics">Research</a></p><article class="prose post"><h1>{e(h["title"])}</h1>'
             f'<p class="note">Written for the group&rsquo;s earlier website (last edited {nice_date(h["date"])}).</p>{body}</article>', "research.html")
    for f in sorted((C / "news-archive").glob("*.html")):
        h = head(f)
        body = fill(f.read_text(encoding="utf-8"), blocks)
        page(f"news/{f.name}", f"{h['title']} | The Billinge Group",
             f'<p class="crumb"><a href="@/index.html#news">News</a></p><article class="prose post"><h1>{e(h["title"])}</h1>'
             f'<p class="note"><time datetime="{h["date"]}">{nice_date(h["date"])}</time></p>{body}</article>', "index.html")
    shutil.copytree(C / "fonts", OUT / "fonts", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.md"))
    for name in ("style.css", "site.js"):
        shutil.copy2(ROOT / name, OUT / name)
    shutil.copytree(C / "images", OUT / "images", dirs_exist_ok=True, ignore=shutil.ignore_patterns("logo-reference", "logo"))
    (OUT / "images/bg-logo.svg").write_text(logo.static_svg(), encoding="utf-8")  # header mark (still)
    (OUT / ".nojekyll").write_text("")
    return len(current), len(alumni), len(pubs), len(news)


def main():
    if DB is None:
        sys.exit("No database found: put rg-db-public/db in db/ or pass --db PATH")
    OUT.mkdir(exist_ok=True)
    lock = OUT / ".building"  # tools/sync_desktop.cmd skips its copy while this file exists
    lock.write_text("build in progress\n")
    try:
        for p in OUT.iterdir():
            if p != lock:
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        n = build()
    finally:
        lock.unlink(missing_ok=True)
    print(f"site/ built from {DB}: {n[0]} current members, {n[1]} alumni, {n[2]} publications, {n[3]} news items")
    print(logo.check())
    if WARNINGS:
        print(f"database warnings ({len(WARNINGS)}), fix in rg-db-public:\n  " + "\n  ".join(WARNINGS))


if __name__ == "__main__":
    main()
