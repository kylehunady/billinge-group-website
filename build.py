"""Build the Billinge Group website into site/.

    python build.py                 # pulls the group database, reads content/, writes site/
    python build.py --offline       # use the database copy already pulled (no network)
    python build.py --db PATH       # use another copy of rg-db-public/db

ONE SOURCE PER FACT. People, papers, talks and research areas come only from the group database,
github.com/Billingegroup/rg-db-public (people.yml, citations.yml, presentations.yml, projects.yml, institutions.yml,
groups.yml), pulled fresh into .rg-db-public/ (not committed). Everything else comes only from content/: page text
(*.html), news (news.yml), site facts used on several pages (site.yml), research-area pictures/tags/write-ups
(research.yml), facilities (facilities.yml), group photos (photos.yml), software cards
(software.yml), images. check_no_facts() stops the build if a
content page repeats something that has its own source. Writes plain HTML files that open from disk with a double click
and need no server. In content, a link written "@/people.html" becomes a relative link. Lines like <!-- news:3 --> in
content pages are filled in here. See README.md.
"""
import html, re, shutil, subprocess, sys, unicodedata
from datetime import date
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
C, OUT = ROOT / "content", ROOT / "site"
AVATARS = ROOT / ".avatars"  # GitHub profile photos fetched by tools/fetch_avatars.py (not committed)
DB_REPO = "https://github.com/Billingegroup/rg-db-public"


def find_db():
    """--db PATH, else a shallow clone of the group database in .rg-db-public/, refreshed on every build."""
    if "--db" in sys.argv:
        return Path(sys.argv[sys.argv.index("--db") + 1])
    cache = ROOT / ".rg-db-public"
    if not (cache / ".git").exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", DB_REPO, str(cache)], check=True)
    elif "--offline" not in sys.argv:
        r = subprocess.run(["git", "-C", str(cache), "pull", "-q", "--ff-only"], check=False)
        if r.returncode:
            print("warning: could not update the group database; building from the last copy pulled")
    return cache / "db"


DB = find_db()
SITE = yaml.safe_load((C / "site.yml").read_text(encoding="utf-8"))
NAV = [("index.html", "Home"), ("research.html", "Research"), ("people.html", "People"),
       ("publications.html", "Publications"), ("software.html", "Software"), ("join.html", "Join")]
# there is no news page: Home lists the newest news and folds the rest under "News, <years>"; old posts link back to it
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
e = html.escape
WARNINGS = {}  # database problems found while building (printed at the end; fix them in rg-db-public)


def warn(msg):
    WARNINGS[msg] = 1


def y(name):
    return yaml.safe_load((DB / name).read_text(encoding="utf-8")) or {}


def group_facts():
    """Who the group is and how to reach it, from groups.yml (site.yml 'group' names the entry) + institutions.yml."""
    g = y("groups.yml")[SITE["group"]]
    inst = y("institutions.yml").get(g.get("institution", ""), {})
    dept = ((inst.get("departments") or {}).get(g.get("department", "")) or {}).get("name", "")
    place = ", ".join(x for x in (inst.get("name", ""), inst.get("city", ""),
                                  " ".join(str(x) for x in (inst.get("state", ""), inst.get("zip", "")) if x)) if x)
    mail = re.sub(r"<[^>]+>", "", str(g.get("email", "")))
    mail = re.sub(r"\s*\(AT\)\s*", "@", mail).strip()
    return [x for x in (f"Prof. {g['pi_name']}", dept, place) if x], mail


SITE["contact"], SITE["email"] = group_facts()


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

    def span(d):  # "2013–2019", "since 2026", "2019" or ""
        b, en = year(d), endy(d)
        return "–".join(dict.fromkeys([b, en])) if b and en else (f"since {b}" if b else en)

    def more(pid, p):
        """What the People pop-up shows beyond the card, all from people.yml (professional fields only: no email,
        pronouns, funding or home details). 'bio' alone is the database's placeholder, not a bio."""
        cap = lambda s: str(s or "").strip()[:1].upper() + str(s or "").strip()[1:]
        where = lambda o: "" if str(o).lower() in ("unknown", "tbd") else org(o, p["name"])  # placeholders: say nothing
        jobs = sorted(p.get("employment") or [], key=lambda d: (year(d) or "9999", bool(endy(d))), reverse=True)
        seen = {}  # the same post entered twice (one copy left open) is listed once, with its end year
        for d in jobs:
            pos = cap(d.get("position_full") or d.get("position"))
            if pos.lower() not in ("", "unknown"):
                seen.setdefault((pos, where(d.get("organization"))), span(d))
        jobs = [", ".join(x for x in [pos, at, when] if x) for (pos, at), when in seen.items()]
        edu = sorted(p.get("education") or [], key=lambda d: year(d) or "9999", reverse=True)
        edu = [", ".join(x for x in [cap(d.get("degree")), where(d.get("institution")), span(d)] if x) for d in edu if d.get("degree")]
        bio = str(p.get("bio") or "").strip()
        bio = "" if bio.lower() in ("", "bio") else re.sub(r"\S+@\S+\.\w+", "", bio)
        url = lambda u: u if str(u or "").startswith("https://") else ""
        links = [("GitHub", f"https://github.com/{p['github_id']}" if p.get("github_id") else ""),
                 ("ORCID", f"https://orcid.org/{p['orcid_id']}" if p.get("orcid_id") else ""),
                 ("Google Scholar", url(p.get("google_scholar_url"))), ("LinkedIn", url(p.get("linkedin_url")))]
        return {"jobs": jobs, "edu": edu, "bio": bio, "links": [(l, u) for l, u in links if u],
                "focus": [str(d.get("description", d)) for d in p.get("research_focus_areas") or [] if d],
                "skills": [str(d.get("name", d)) for d in p.get("skills") or [] if d],
                "honors": [" ".join(x for x in [str(d.get("name", "")), f"({d['year']})" if d.get("year") else ""] if x)
                           for d in p.get("honors") or [] if isinstance(d, dict) and d.get("name")]}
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
        row["org_full"], row["more"] = row["org"], more(pid, p)  # the pop-up names the institution even when it is UCSB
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
    for n in y("news.yml").values():  # the group database: author, body, day, month, year (a link may end the body)
        body = str(n.get("body", "")).strip()
        m = re.search(r"\s*:?\\?\s*(https?://\S+)\s*$", body)
        url, body = (m.group(1), body[:m.start()].rstrip(" :")) if m else (n.get("url", ""), body)
        d = "-".join(f"{int(x):02d}" for x in (n["year"], month(n.get("month")) or 0, n.get("day") or 0) if int(x))
        items.append({"date": d, "body": e(body), "url": url})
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


def linkify(text):
    return re.sub(r"(https?://[^\s<]+[^\s<.,;)])", r'<a href="\1">\1</a>', e(str(text)))


def jobs_html():
    """Join page: every open position in the database's jobs.yml, as written there (its description is HTML)."""
    out = []
    for key, j in y("jobs.yml").items():
        if not j.get("open"):
            continue
        rows = [("Start", j.get("start_date")), ("Background", j.get("background_fields")),
                ("Support", j.get("compensation")), ("Contact", j.get("contact"))]
        dl = "".join(f"<dt>{k}</dt>" + "".join(f"<dd>{linkify(x)}</dd>" for x in (v if isinstance(v, list) else [v]))
                     for k, v in rows if v)
        out.append(f'<h2 id="{e(key)}">{e(j["title"])}</h2>{j.get("description", "")}<dl class="job">{dl}</dl>')
    return "".join(out)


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


def photo_of(pid):
    """The member's GitHub profile photo (people.yml 'avatar'), fetched into .avatars/ by tools/fetch_avatars.py."""
    return next(AVATARS.glob(f"{pid}.*"), None) if AVATARS.exists() else None


def face(p, big=False):
    """The person's photo (photo_of) if there is one, else their initials."""
    ini = "".join(w[0] for w in re.sub(r"\(.*?\)", "", p["name"]).split()[:2])
    pic = photo_of(p.get("id", "-"))
    img = f'<img src="@/images/people/{e(pic.name)}" alt="" loading="lazy">' if pic else ""
    return f'<span class="avatar{" big" if big else ""}" aria-hidden="true">{e(ini)}{img}</span>'


def pi_title(pi):
    """The PI's current positions, from his own employment entries (an "other" line "Full title: ..." wins)."""
    inst = y("institutions.yml")
    out = []
    for d in pi.get("employment") or []:
        if d.get("end_date") or d.get("end_year"):
            continue
        full = next((o.split(":", 1)[1].strip() for o in d.get("other") or [] if str(o).lower().startswith("full title:")), "")
        org = (inst.get(d.get("organization")) or {}).get("name", d.get("organization", ""))
        out.append(f"{full or str(d.get('position', '')).capitalize()}, {org}")
    return "; ".join(out)


def person_card(p, alumnus=False):
    """One person's pop-up, as an inert <template id="person-ID"> that site.js copies into the page's one <dialog class="bio">.
    Alumni get no bio: theirs were written while they were here ("is a rising sophomore...") and no longer hold."""
    m = p["more"]
    # the institution only where it is real information: a visitor's or other member's home institution, or where an
    # alumnus was while in the group. Current members are at the group's home; the database still names Columbia for
    # members who joined before the move.
    org = p["org_full"] if alumnus or p["kind"] in ("Visitors", "Other members") else ""
    role = ", ".join(e(x) for x in [p["role"][:1].upper() + p["role"][1:] if p["role"] else "", org] if x)
    yrs = "–".join(str(x) for x in dict.fromkeys([p["from"], p["to"]]) if x)
    when = (f"In the group {yrs}" if yrs else "") if alumnus else (f"Joined {p['from']}" if p["from"] else "")
    li = lambda xs: "<ul>" + "".join(f"<li>{e(x)}</li>" for x in xs) + "</ul>"
    parts = [f"<h3>{t}</h3>{body}" for t, body in [
        ("Now", f"<p>{e(p['now'])}</p>" if alumnus and p.get("now") and not (len(m["jobs"]) > 1 and m["jobs"][0].startswith(p["now"])) else ""),
        ("About", "".join(f"<p>{e(x.strip())}</p>" for x in m["bio"].split("\n\n") if x.strip()) if not alumnus else ""),
        ("Research focus", li(m["focus"]) if m["focus"] else ""),
        ("Positions", li(m["jobs"]) if len(m["jobs"]) > 1 else ""),
        ("Education", li(m["edu"]) if m["edu"] else ""),
        ("Honors", li(m["honors"]) if m["honors"] else ""),
        ("Skills", f"<p>{e(', '.join(m['skills']))}</p>" if m["skills"] else "")] if body]
    links = "".join(f'<a href="{e(u)}">{e(l)}</a>' for l, u in m["links"])
    return (f'<template id="person-{e(p["id"])}"><div class="bio-head">{face(p)}<div><h2 id="bio-name">{e(p["name"])}</h2>'
            f'{"<p class=bio-role>" + role + "</p>" if role else ""}{"<p class=bio-when>" + e(when) + "</p>" if when else ""}</div></div>'
            f'{"".join(parts)}{"<p class=bio-links>" + links + "</p>" if links else ""}</template>')


def has_more(p, alumnus=False):
    """Does a pop-up add anything to what the card or alumni row already shows?"""
    m = p["more"]
    photo = photo_of(p["id"]) is not None
    return bool(m["links"] or m["edu"] or m["focus"] or m["skills"] or m["honors"] or len(m["jobs"]) > 1 or photo
                or (m["bio"] and not alumnus) or not alumnus)


# the page's one pop-up window; site.js fills it from a <template> (Esc, the backdrop or the close button shut it)
BIO_DIALOG = ('<dialog class="bio" aria-labelledby="bio-name"><div class="bio-inner">'
              '<button type="button" class="bio-close" aria-label="Close">&times;</button><div class="bio-body"></div></div></dialog>')


def software_html(kind, pubs=()):
    """Software page cards from content/software.yml ("programs" or "tools"). A program card: picture (or a navy name
    tile), name (linked to "url", which the whole card opens), summary cut to 3 lines, and a bottom row with the links
    and a "More" button. The button opens the
    page's one pop-up (the People mechanism: BIO_DIALOG + site.js) with the full summary, the "more" text and the
    program's papers. Papers are named by their citations.yml key and drawn exactly as on Publications (paper_li). Without JavaScript the button is hidden and the summary is shown whole."""
    sw = yaml.safe_load((C / "software.yml").read_text(encoding="utf-8")) or {}
    paras = lambda t: "".join(f"<p>{x.strip()}</p>" for x in str(t or "").split("\n\n") if x.strip())
    if kind == "tools":
        return '<div class="cards small">' + "".join(
            f'<article class="card"><h3><a href="{e(x["url"])}">{e(x["name"])}</a></h3><p>{x.get("summary", "")}</p></article>'
            for x in sw.get("tools") or []) + "</div>"
    cards, pops = [], []
    for x in sw.get("programs") or []:
        sid = re.sub(r"[^a-z0-9]+", "-", x["name"].lower()).strip("-")
        dest = x.get("url") or next((l["url"] for l in x.get("links") or []), "")  # a click anywhere on the card goes here
        name = f'<a href="{e(dest)}">{e(x["name"])}</a>' if dest else e(x["name"])
        if x.get("image"):
            pic = f'<img src="@/images/{e(x["image"])}" alt="{e(x.get("alt", ""))}" loading="lazy">'
        else:
            big, small = (list(x.get("tile") or [x["name"]]) + [""])[:2]
            pic = f'<span class="tile" aria-hidden="true">{e(big)}{"<small>" + e(small) + "</small>" if small else ""}</span>'
        by_key = {q["key"]: q for q in pubs}
        for k in x.get("papers") or []:
            if k not in by_key:
                warn(f"content/software.yml {x['name']}: paper '{k}' is not in citations.yml (left off)")
        papers = [by_key[k] for k in x.get("papers") or [] if k in by_key]
        a = lambda l: f'<a href="{e(l["url"])}">{e(l["label"])}</a>'
        card_links = x.get("links") or []
        if len(card_links) > 2:  # the footer must stay one line; extras belong in more_links
            warn(f"content/software.yml {x['name']}: {len(card_links)} links, the card shows 2 (move the rest to more_links)")
        extra = [l for l in x.get("more_links") or [] if l["url"] not in {c["url"] for c in card_links}]
        ls = [a(l) for l in card_links[:2]]
        links = "".join(ls + [a(l) for l in extra])  # the pop-up's buttons
        more = bool(x.get("more") or papers or extra)
        button = (f'<button type="button" class="sw-more" data-pop="sw-{e(sid)}" aria-haspopup="dialog">More'
                  f'<span class="sr-only"> about {e(x["name"])}</span></button>') if more else ""
        cards.append(f'<article class="card sw" id="{e(sid)}">{pic}<h3>{name}</h3>'
                     + (f'<p class="blurb">{x["summary"]}</p>' if x.get("summary") else "")
                     + (f'<div class="sw-foot"><p class="links">{"".join(ls)}</p>{button}</div>' if ls or button else "") + "</article>")
        if more:
            top = f'<img class="sw-pic" src="@/images/{e(x["image"])}" alt="" loading="lazy">' if x.get("image") else ""
            papers_html = (f'<h3>{"Paper" if len(papers) == 1 else "Papers"}</h3><ol class="papers">'
                           + "".join(paper_li(q) for q in papers) + "</ol>" if papers else "")
            pops.append(f'<template id="sw-{e(sid)}"><h2 id="bio-name" class="sw-name">{e(x["name"])}</h2>{top}{paras(x.get("summary"))}'
                        f'{paras(x.get("more"))}{papers_html}{"<p class=bio-links>" + links + "</p>" if links else ""}</template>')
    return '<div class="cards">' + "\n".join(cards) + "</div>\n" + "".join(pops) + ("\n" + BIO_DIALOG if pops else "")


def photos_html():
    """People page: a strip of group photos from content/photos.yml (file in content/images/, caption, year)."""
    f = C / "photos.yml"
    items = (yaml.safe_load(f.read_text(encoding="utf-8")) or []) if f.exists() else []
    if not items:
        return ""
    # alt="": the caption right below describes the photo, so a screen reader would read it twice
    figs = "".join(f'<figure><img src="@/images/{e(x["file"])}" alt="" loading="lazy">'
                   f'<figcaption>{e(x["caption"])}{", " + e(str(x["year"])) if x.get("year") else ""}'
                   f'{" <span class=credit>Photo: " + e(x["credit"]) + "</span>" if x.get("credit") else ""}</figcaption></figure>'
                   for x in items)
    return f'<section id="photos"><h2>Photos</h2><div class="photos">{figs}</div></section>'


def people_page(pi, current, alumni):
    links = [f'<a href="{e(pi["google_scholar_url"])}">Google Scholar</a>' if pi.get("google_scholar_url") else "",
             f'<a href="https://orcid.org/{e(pi["orcid_id"])}">ORCID</a>' if pi.get("orcid_id") else "",
             f'<a href="https://github.com/{e(pi["github_id"])}">GitHub</a>' if pi.get("github_id") else ""]
    bio = "".join(f"<p>{e(x.strip())}</p>" for x in pi["bio"].split("\n\n") if x.strip())
    order = ["Postdocs and scientists", "Graduate students", "Masters researchers", "Undergraduate researchers", "Visitors", "Other members"]
    one = dict(zip(order, ["postdoc or scientist", "graduate student", "masters researcher", "undergraduate researcher", "visitor", "other member"]))
    h = ['<header class="page-head"><h1>People</h1></header>',
         f'<section class="pi" id="pi">{face({"name": pi["name"], "id": "sbillinge"}, True)}<div><h2>{e(pi["name"])}</h2>'
         f'<p class="role">{e(pi_title(pi))}</p>'
         f'{bio}<p class="links">{" ".join(x for x in links if x)}</p></div></section>',
         '<section id="members">']
    for k in order:
        grp = sorted([p for p in current if p["kind"] == k], key=lambda p: p["name"].split()[-1])
        if not grp:
            continue
        h.append(f"<h2>{k}</h2><ul class='people'>")
        for p in grp:
            # card = photo, name, year joined. The heading already says the role, so only visitors and other members,
            # whose titles differ, show theirs, with their home institution. Links are in the pop-up.
            role = [p["role"][:1].upper() + p["role"][1:]] if p["role"] and k in ("Visitors", "Other members") else []
            sub = ", ".join(e(x) for x in role + ([p["org"]] if p["org"] and k in ("Visitors", "Other members") else []))
            # photo + name are a button that opens the pop-up
            h.append(f'<li class="person" id="{e(p["id"])}"><button type="button" class="who" data-person="{e(p["id"])}" '
                     f'aria-haspopup="dialog">{face(p)}<strong>{e(p["name"])}</strong></button>'
                     f'{"<span>" + sub + "</span>" if sub else ""}'
                     f'{"<span class=joined>Joined " + e(str(p["from"])) + "</span>" if p["from"] else ""}</li>')
        h.append("</ul>")
    h.append('</section>' + photos_html() + '<section id="alumni"><h2>Alumni</h2><input class="filter" type="search" placeholder="Search alumni" '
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
            name = (f'<button type="button" class="who-row" data-person="{e(p["id"])}" aria-haspopup="dialog">{e(p["name"])}</button>'
                    if has_more(p, True) else e(p["name"]))
            h.append(f'<tr><td>{name}</td><td>{e(yrs)}</td><td>{now}</td></tr>')
        h.append("</tbody></table></details>")
    cards = [person_card(p) for p in current] + [person_card(p, True) for p in alumni if has_more(p, True)]
    return "\n".join(h) + "</section>\n" + "\n".join(cards) + "\n" + BIO_DIALOG


def publications_page(pi, pubs):
    years = sorted({p["year"] for p in pubs}, reverse=True)
    h = ['<header class="page-head"><h1>Publications</h1>'
         f'<p class="jump"><a href="{e(pi.get("google_scholar_url", ""))}">Google Scholar</a> '
         f'<a href="https://orcid.org/{e(pi.get("orcid_id", ""))}">ORCID</a> <a href="@/talks.html">Talks</a></p>'
         '</header>',
         '<section id="all"><h2 class="sr-only">Publications by year</h2>'
         '<input class="filter" type="search" placeholder="Filter by author, title, journal or year" '
         'aria-label="Filter publications" data-target="#all li.paper">'
         '<p class="jump years">' + " ".join(f'<a href="#y{x}">{x}</a>' for x in years) + "</p>"]
    for yr in years:
        h.append(f'<h3 id="y{yr}">{yr}</h3><ol class="papers">' + "".join(paper_li(p) for p in pubs if p["year"] == yr) + "</ol>")
    return "\n".join(h) + "</section>"


def projects(pubs):
    """Active projects (database projects.yml) + their extras (content/research.yml), in page order.
    Each research field gets one card on the Research page and its own page, research/<id>.html, with its papers,
    highlights and older write-ups."""
    extra = yaml.safe_load((C / "research.yml").read_text(encoding="utf-8")) or {}
    sentences = lambda s: [x for x in re.split(r"(?<=[.!?])\s+", s) if x]
    out, used = [], set()  # a paper is listed under one field only
    for pid, p in sorted(y("projects.yml").items(), key=lambda kv: ((extra.get(kv[0]) or {}).get("order", 99), kv[1]["name"])):
        if not p.get("active"):
            continue
        x = extra.get(pid) or {}
        essays = [f for f in (C / "essays" / f"{s}.html" for s in x.get("essays") or []) if f.exists()]
        img = x.get("image") and f"@/images/{x['image']}"
        for f in essays:  # no picture of its own: use its first write-up's
            m = re.search(r'<img src="([^"]+)"', f.read_text(encoding="utf-8"))
            img = img or (m and m.group(1))
        tags = set(x.get("tags") or [])
        rel = [q for q in pubs if tags & set(q["tags"]) and q["key"] not in used][:5]
        used.update(q["key"] for q in rel)
        desc = re.sub(r"\s+", " ", p.get("description") or "").strip()
        summary = re.sub(r"\s+", " ", p.get("summary") or "").strip() or " ".join(sentences(desc)[:2])
        ds, ss = sentences(desc), sentences(summary)
        rest = " ".join(ds[len(ss):] if ds[:len(ss)] == ss else ds) if desc != summary else ""
        if desc and desc.lower().startswith(summary.rstrip(". ").lower()):
            lead, rest = desc, ""      # the description just extends the summary: show it once, not both
        else:
            lead = summary
        hl = sorted(p.get("highlights") or [], key=lambda d: (d.get("year", 0), d.get("month", 0)), reverse=True)
        out.append(dict(id=pid, name=p["name"], summary=summary, lead=lead, rest=rest, img=img, papers=rel, highlights=hl,
                        essays=essays, website=p.get("website"), credit=x.get("credit")))
    return out


def projects_html(pubs):
    """The Research page grid: one card per field, the whole card opens the field's page."""
    cards = []
    for t in projects(pubs):
        pic = f'<img src="{e(t["img"])}" alt="" loading="lazy">' if t["img"] else '<span class="tile" aria-hidden="true"><img src="@/images/brand/BG-white.svg" alt=""></span>'
        cards.append(f'<article class="card topic" id="{e(t["id"])}">{pic}<h3><a href="@/research/{e(t["id"])}.html">{e(t["name"])}</a></h3>'
                     f'<p>{e(t["summary"])}</p></article>')
    return '<div class="cards">' + "\n".join(cards) + "</div>"


def highlight_li(d):
    """One highlight, its text exactly as the database has it: web addresses become links, and a long one shows
    its first two sentences with the rest under "More"."""
    link = lambda s: re.sub(r"(https?://[^\s<]+?)([.,;)]?(?:\s|$))", r'<a href="\1">\1</a>\2', e(s))
    words = re.sub(r"\s+", " ", d.get("description") or "").strip()
    s = [x for x in re.split(r"(?<=[.!?])\s+", words) if x]
    head, more = (" ".join(s[:2]), " ".join(s[2:])) if len(words.split()) > 60 else (words, "")
    fold = f'<details><summary>More</summary><p>{link(more)}</p></details>' if more else ""
    return f'<li><time>{d.get("year", "")}</time> <div><p>{link(head)}</p>{fold}</div></li>'


def project_page(t):
    """research/<id>.html: everything about one field."""
    h = [f'<article class="topic-page"><h1>{e(t["name"])}</h1>',
         f'<div class="topic-head"><div class="prose"><p class="lead">{e(t["lead"])}</p>{"<p>" + e(t["rest"]) + "</p>" if t["rest"] else ""}'
         f'{"<p class=links><a href=" + chr(34) + e(t["website"]) + chr(34) + ">Project website</a></p>" if t["website"] else ""}</div>'
         f'{"<figure><img src=" + chr(34) + e(t["img"]) + chr(34) + " alt=" + chr(34) * 2 + ">" if t["img"] else ""}'
         f'{"<figcaption class=credit>" + e(t["credit"]) + "</figcaption>" if t["img"] and t["credit"] else ""}{"</figure>" if t["img"] else ""}</div>']
    if t["highlights"]:
        h.append("<h2>Highlights</h2><ul class=\"news highlights\">" + "".join(highlight_li(d) for d in t["highlights"]) + "</ul>")
    if t["papers"]:
        h.append('<h2>Recent papers</h2><ol class="papers">' + "".join(paper_li(q) for q in t["papers"]) + "</ol>")
    if t["essays"]:
        h.append("<h2>Background reading</h2><ul class=\"essays\">" + "".join(
            f'<li><a href="@/research/{f.stem}.html">{e(head(f)["title"])}</a> <span>{nice_date(head(f)["date"])[-4:]}</span></li>' for f in t["essays"]) + "</ul>")
    return "\n".join(h) + "</article>"


# ---------------------------------------------------------------- talks (presentations.yml) and facilities (citations.yml)
TALK_KIND = {"keynote": "Keynote", "plenary": "Plenary", "invited": "Invited", "seminar": "Seminar", "colloquium": "Colloquium",
             "tutorial": "Tutorial", "workshop": "Workshop", "poster": "Poster", "contributed_poster": "Poster",
             "contributed_oral": "Contributed", "oral_contributed": "Contributed", "award": "Award lecture"}


def clean(s, where):
    """Talk text as stored -> plain text: LaTeX accents and letters, braces dropped, mojibake repaired; what is left is reported."""
    s =re.sub(r"\s+", " ", str(s or "")).strip(" ,")
    if re.search("[\u00c2\u00c3][\u0080-\u00bf]", s):  # UTF-8 read as Latin-1 ("Ã©" for "é")
        try:
            s = s.encode("cp1252").decode("utf-8")
        except UnicodeError:
            pass
    acc = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303"}
    s = re.sub(r"\\([`'^\"~])\{?(\w)\}?", lambda m: unicodedata.normalize("NFC", m.group(2) + acc[m.group(1)]), s)
    s = re.sub(r"\\(AA|aa|o|O|ss)\b ?", lambda m: {"AA": "\u00c5", "aa": "\u00e5", "o": "\u00f8", "O": "\u00d8", "ss": "\u00df"}[m.group(1)], s)
    s = re.sub(r"[{}]", "", s)
    if re.search(r"[\\$\ufffd\u00c3]", s) or s.count("\u201c") != s.count("\u201d"):
        warn(f"presentations.yml {where}: could not clean {s!r}")
    return s


def talks():
    """Accepted, not hidden talks with a date: (ISO date, <li>), unsorted."""
    ppl, inst = y("people.yml"), y("institutions.yml")
    out = []
    for key, t in y("presentations.yml").items():
        if t.get("status") != "accepted" or t.get("hide"):
            continue
        if t.get("begin_date"):
            iso = str(t["begin_date"])[:10]
        elif t.get("begin_year"):
            m, d = month(t.get("begin_month")), int(t.get("begin_day") or 0)
            iso = f'{int(t["begin_year"]):04d}' + (f"-{m:02d}" if m else "") + (f"-{d:02d}" if m and d else "")
        else:
            continue
        title = clean(t.get("title"), key)
        title = "" if title.lower() in ("tbd", "none") else title
        url = str(t.get("presentation_url") or "")
        if title and url.startswith("http"):
            title = f'<a href="{e(url)}">{e(title)}</a>'
        else:
            title = e(title)
        meeting = clean(t.get("meeting_name"), key)
        if not meeting:  # a seminar or colloquium: department, institution
            i = inst.get(t.get("institution"))
            dep = ((i or {}).get("departments") or {}).get(t.get("department"))
            org = i.get("name", "") if i else ("" if re.fullmatch(r"[a-z0-9_.-]*", str(t.get("institution") or "")) else str(t["institution"]))
            meeting = ", ".join(x for x in [dep.get("name", "") if isinstance(dep, dict) and org else "", org] if x)
        who = str(t.get("presenter") or (t.get("authors") or [""])[0])
        by = "" if who == "sbillinge" else " ".join((ppl[who]["name"] if who in ppl else (who if " " in who else "")).split())
        if who != "sbillinge" and not by:
            warn(f"presentations.yml {key}: presenter '{who}' is not in people.yml (no 'presented by')")
        kind = TALK_KIND.get(str(t.get("type")), "")
        src = ", ".join(e(x) for x in [meeting, clean(t.get("location"), key)] if x)
        out.append((iso, f'<li class="talk"><time datetime="{iso}">{nice_date(iso)}</time><span>'
                         f'{title}{" <span class=kind>" + kind + "</span>" if kind else ""}'
                         f'<span class="src">{src}{" &middot; " if src and by else ""}{"presented by " + e(by) if by else ""}</span></span></li>'))
    return out


def tagline_html():
    """The group's tagline (groups.yml \"bg\" mission_statement) on two lines, split at its first comma."""
    t = (y("groups.yml").get("bg") or {}).get("mission_statement", "")
    a, _, b = t.partition(", ")
    return f'{e(a)},<br><span class="tag2">{e(b)}</span>' if b else e(t)


def talks_page():
    today = date.today().isoformat()
    ts = talks()
    up, past = sorted(t for t in ts if t[0] >= today), sorted((t for t in ts if t[0] < today), reverse=True)
    years = list(dict.fromkeys(t[0][:4] for t in past))
    h = ['<header class="page-head"><h1>Talks</h1></header>']
    if up:
        h.append('<section id="upcoming"><h2>Upcoming</h2><ul class="talks">' + "".join(li for _, li in up) + "</ul></section>")
    h.append('<section id="past"><h2>Past</h2><p class="jump years">' + " ".join(f'<a href="#y{x}">{x}</a>' for x in years) + "</p>")
    for yr in years:
        h.append(f'<h3 id="y{yr}">{yr}</h3><ul class="talks">' + "".join(li for d, li in past if d[:4] == yr) + "</ul>")
    return "\n".join(h) + "</section>"


def facilities_html():
    """Research page, "Where we measure": facilities named on at least 2 papers of the last 5 years (citations.yml
    "facility"), each with its beamlines; names, places and links from content/facilities.yml."""
    table = yaml.safe_load((C / "facilities.yml").read_text(encoding="utf-8"))
    since = date.today().year - 5
    tag_of = {}
    for name, f in table["facilities"].items():
        tag_of.update({t: (name, "") for t in f.get("tags") or []})
        tag_of.update({t: (name, b) for t, b in (f.get("beamlines") or {}).items()})
    papers_at, lines = {}, {}
    for key, c in y("citations.yml").items():
        if c.get("entrytype") in ("misc", "unpublished") or int(str(c.get("year") or 0)[:4] or 0) < since:
            continue
        raw = c.get("facility") or ""
        for tag in (str(x).strip().lower() for x in (raw if isinstance(raw, list) else re.split(r"[,\s]+", str(raw)))):
            if not tag or tag in (table.get("ignore") or []):
                continue
            if tag not in tag_of:
                warn(f"citations.yml {key}: facility tag '{tag}' is not in content/facilities.yml (left off Research)")
                continue
            name, bl = tag_of[tag]
            papers_at.setdefault(name, set()).add(key)
            lines.setdefault(name, set()).update([bl] if bl else [])
    li = []
    for n in sorted((n for n in papers_at if len(papers_at[n]) >= 2), key=lambda n: (-len(papers_at[n]), n)):
        f = table["facilities"][n]
        li.append(f'<li><a href="{e(f["url"])}">{e(n)}</a><span class="where">{e(", ".join(x for x in [f.get("lab"), f.get("country")] if x))}</span>'
                  + (f'<span class="lines">{e(", ".join(sorted(lines[n])))}</span>' if lines[n] else "")
                  + f'<span class="count">{len(papers_at[n])} papers since {since}</span></li>')
        # counts come from the database's facility tags at every build, so they need no upkeep
    return '<ul class="facilities">' + "".join(li) + "</ul>"


# ---------------------------------------------------------------- page assembly
def crumbs(path, title, section, trail):
    """Home > section > ... > this page, on every page but Home. trail = extra (label, href) steps between."""
    if path == "index.html":
        return ""
    steps = [("Home", "@/index.html")]
    if path != section and section != "index.html":
        steps.append((dict(NAV).get(section, "Home"), f"@/{section}"))
    steps += trail or []
    here = title.split(" | ")[0]
    return ('<nav class="crumbs" aria-label="Breadcrumb"><ol>' + "".join(f'<li><a href="{h}">{e(l)}</a></li>' for l, h in steps)
            + f'<li aria-current="page">{e(here)}</li></ol></nav>')


def describe(main):
    """A page's meta description when none is given: its lead paragraph, else its first real paragraph, cut to ~160 chars."""
    paras = re.findall(r'<p class="lead">(.*?)</p>', main, re.S) + re.findall(r"<p>(.*?)</p>", main, re.S)
    for p in paras:
        s = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p))).strip()
        if len(s) >= 40:
            return s if len(s) <= 160 else s[:157].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return ""


def page(path, title, main, section, description="", trail=None):
    depth = path.count("/")
    root = "../" * depth
    nav = "".join(f'<li><a href="{root}{href}"{" aria-current=page" if href == section else ""}>{label}</a></li>' for href, label in NAV)
    t = (ROOT / "template.html").read_text(encoding="utf-8")
    # footer, left column: the address on one line (without the name, which heads the column), the email on the next
    contact = "<span>" + ", ".join(e(x) for x in SITE["contact"][1:]) + "</span><span>" + obfuscated(SITE["email"]) + "</span>"
    links = "".join(f'<li><a href="{e(h)}">{e(l)}</a></li>' for l, h in SITE["links"].items())
    for k, v in {"title": e(title), "description": e(description or describe(main) or SITE["description"]), "nav": nav,
                 "crumbs": crumbs(path, title, section, trail), "contact": contact, "links": links,
                 "main": main, "built": nice_date(date.today().isoformat())}.items():
        t = t.replace("{{" + k + "}}", v)
    t = t.replace("@/", root)
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(t, encoding="utf-8")


def obfuscated(addr):
    user, dom = addr.split("@")
    return f'{e(user)} <span aria-hidden="true">(AT)</span><span class="sr-only">at</span> {e(dom)}'


def check_no_facts(pages):
    """One source per fact: a content page may not repeat a group member's name, an email or the office address."""
    _, current, _ = people()
    bad = []
    for name, text in pages.items():
        for p in current:
            if p["name"] in text:
                bad.append(f"{name}: '{p['name']}' (people come from people.yml)")
        if SITE["email"] in text or SITE["contact"][1] in text:
            bad.append(f"{name}: Simon's email or office address (write @email@ or <!-- contact -->; both come from content/site.yml)")
    if bad:
        sys.exit("Hard-coded facts in content (each has its own source; see README.md):\n  " + "\n  ".join(bad))


def fill(text, blocks):
    text = re.sub(r"<!--(?!\s*(" + "|".join(blocks) + r")\b).*?-->\n?", "", text, flags=re.S)  # keep only known markers
    text = re.sub(r"<!--\s*(\w+)(?::(\d+))?\s*-->", lambda m: blocks[m.group(1)](int(m.group(2) or 0)), text)
    return text.replace("@email@", f'<a href="mailto:{e(SITE["email"])}">{e(SITE["email"])}</a>')  # last: blocks may use it


def build():
    pi, current, alumni = people()
    pubs, news = papers(), news_items()

    def news_block(n):
        rest = news[n:]
        years = sorted({x["date"][:4] for x in rest})
        label = "News, " + "–".join(dict.fromkeys([years[0], years[-1]])) if rest else ""
        return ('<ul class="news">' + "".join(news_li(x) for x in news[:n]) + "</ul>"
                + (f'<details class="earlier"><summary>{label}</summary><ul class="news">{"".join(news_li(x) for x in rest)}</ul></details>' if rest else ""))
    blocks = {"news": news_block,
              "featured": lambda n: '<ol class="papers">' + "".join(paper_li(p, short=True) for p in [p for p in pubs if "highlight" in p["tags"]][:n]) + "</ol>",
              "projects": lambda n: projects_html(pubs),
              "contact": lambda n: "<p>" + "<br>".join(e(x) for x in SITE["contact"]) + "</p><p>" + obfuscated(SITE["email"]) + "</p>",
              "jobs": lambda n: jobs_html(),
              # the group's own tagline: groups.yml "bg" mission_statement in the database
              "tagline": lambda n: tagline_html(),
              "facilities": lambda n: facilities_html(),
              "software": lambda n: software_html("programs", pubs),
              "tools": lambda n: software_html("tools")}
    check_no_facts({n: (C / n).read_text(encoding="utf-8") for n in ("home.html", "research.html", "software.html", "software.yml", "join.html")})
    content = lambda name: fill((C / name).read_text(encoding="utf-8"), blocks)
    years = [p["year"] for p in pubs if p["year"]]
    page("index.html", "Billinge Group | UC Santa Barbara", content("home.html"), "index.html", SITE["description"])
    page("research.html", "Research | Billinge Group", content("research.html"), "research.html")
    page("people.html", "People | Billinge Group", people_page(pi, current, alumni), "people.html",
         f"{pi['name']}, the current members of the Billinge Group by role, and {len(alumni)} alumni with where they are now.")
    page("publications.html", "Publications | Billinge Group", publications_page(pi, pubs), "publications.html",
         f"{len(pubs)} papers, books and theses from the Billinge Group, {min(years)}–{max(years)}, by year, with a filter.")
    page("talks.html", "Talks | Billinge Group", talks_page(), "publications.html",  # under Publications, not a tab
         f"Talks by {pi['name']} and members of the Billinge Group: upcoming, then past talks by year.")
    page("software.html", "Software | Billinge Group", content("software.html"), "software.html")
    page("join.html", "Join us | Billinge Group", content("join.html"), "join.html")
    area_of = {}  # write-up -> the research area that lists it (for its breadcrumb)
    for t_ in projects(pubs):
        page(f"research/{t_['id']}.html", f"{t_['name']} | Billinge Group", project_page(t_), "research.html", t_["summary"])
        area_of.update({f.stem: (t_["name"], f"@/research/{t_['id']}.html") for f in t_["essays"]})
    for f in sorted((C / "essays").glob("*.html")):
        if f.stem not in area_of:  # a write-up is published only under a current research area (content/research.yml)
            warn(f"content/essays/{f.name} is not listed under any research area in content/research.yml: not published")
            continue
        h = head(f)
        body = fill(f.read_text(encoding="utf-8"), blocks)
        page(f"research/{f.stem}.html", f"{h['title']} | Billinge Group",
             f'<article class="prose post"><h1>{e(h["title"])}</h1>{body}</article>', "research.html", trail=[area_of[f.stem]])
    for f in sorted((C / "news-archive").glob("*.html")):
        h = head(f)
        body = fill(f.read_text(encoding="utf-8"), blocks)
        page(f"news/{f.name}", f"{h['title']} | Billinge Group",
             f'<article class="prose post"><h1>{e(h["title"])}</h1>'
             f'<p class="note"><time datetime="{h["date"]}">{nice_date(h["date"])}</time></p>{body}</article>',
             "index.html", trail=[("News", "@/index.html#news")])
    shutil.copytree(C / "fonts", OUT / "fonts", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.md"))
    for name in ("style.css", "site.js"):
        shutil.copy2(ROOT / name, OUT / name)
    shutil.copytree(C / "images", OUT / "images", dirs_exist_ok=True, ignore=shutil.ignore_patterns("logo-reference", "*.md"))
    for f in AVATARS.glob("*.jpg") if AVATARS.exists() else []:
        (OUT / "images/people").mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, OUT / "images/people" / f.name)
    # the site is for visitors: no notes about how it was made
    meta = re.compile(r"earlier website|old site|previous website|this website (reads|uses)|imported from|to confirm", re.I)
    leaks = [f"{p.relative_to(OUT)}: {m.group(0)!r}" for p in OUT.rglob("*.html") for m in [meta.search(re.sub(r"<[^>]+>", " ", p.read_text(encoding='utf-8')))] if m]
    if leaks:
        sys.exit("Behind-the-scenes text on visitor pages (move it into an HTML comment in the content file):\n  " + "\n  ".join(leaks))
    (OUT / ".nojekyll").write_text("")
    return len(current), len(alumni), len(pubs), len(news)


def main():
    OUT.mkdir(exist_ok=True)
    lock = OUT / ".building"  # marks a build in progress, so a local copy job can skip a half-written site/
    lock.write_text("build in progress\n")
    try:
        for p in OUT.iterdir():
            if p != lock:
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        n = build()
    finally:
        lock.unlink(missing_ok=True)
    print(f"site/ built from {DB}: {n[0]} current members, {n[1]} alumni, {n[2]} publications, {n[3]} news items")
    if WARNINGS:
        print(f"database warnings ({len(WARNINGS)}), fix in rg-db-public:\n  " + "\n  ".join(WARNINGS))


if __name__ == "__main__":
    main()
