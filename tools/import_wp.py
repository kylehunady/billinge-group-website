"""One-time import of Simon's WordPress prose into content/ (run once; content/ is then edited by hand).

Reads the WordPress.com API copy (sources/archive/wp/api/v11_posts_off*.json, all 137 posts and pages with their
full HTML) and writes:
  content/news-archive/<YYYY-MM-DD>-<slug>.html   the 76 posts + one news-like page, Simon's text unchanged
  content/essays/<slug>.html                      the six research essays (2014-2017)
  content/images/archive/<YYYY>-<MM>-<name>       every image they show, from the local mirror, max 1000 px wide
Each file starts with one header comment: <!-- title: ... | date: ... | old: <old URL> -->.

Only markup changes: WordPress wrappers, galleries and video players are removed; links to other pages of the old
site point to their new place (written "@/page.html", which build.py turns into a relative link); dead links in
data/updates.yml link_fixes are replaced. The words are not touched.

Usage: python -I tools/import_wp.py
"""
import html, json, re, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "sources/archive/wp/api"
MIRROR = ROOT / "sources/thebillingegroup.com/wp-content/uploads"
ASSETS = ROOT / "sources/archive/wp/assets"
OUT = ROOT / "content"
ESSAYS = {  # old slug -> short new slug
    "software-for-complex-modeling-and-nanostructure-determination-2": "complex-modeling",
    "ctpdf": "pdf-computed-tomography",
    "amorphous-and-nanostructured-pharmaceuticals-and-molecular-materials-2": "pharmaceuticals",
    "magnetic-pdf": "magnetic-pdf",
    "lattice-dynamics-and-bonding-strength-of-nanostructured-materials": "lattice-dynamics",
    "deblurring-our-view-of-atomic-arrangements-in-complex-materials": "deblurring",
}
NEWS_PAGES = {"unraveling-the-cuprates-scientists-demonstrate-link-between-key-components-in-high-temperature-superconductivity"}
PAGE_MAP = {  # old page slug -> new page
    "people": "people.html", "simon-billinge": "people.html", "former-members": "people.html#alumni",
    "opportunities": "join.html", "contact": "join.html#contact", "news": "news.html",
    "research": "research.html", "areas": "research.html", "software": "software.html", "software-2": "software.html",
    "xpdfsuite-2": "software.html#xpdfsuite", "pdfgui": "software.html#pdfgui", "pdfgetx3": "software.html#pdfgetx3",
    "diffpy-cmi": "software.html#diffpy-cmi", "epdfsuite": "software.html", "publications": "publications.html",
    "publications-2": "publications.html", "about": "index.html", "": "index.html",
}
LINK_FIXES = {"http://slapper.apam.columbia.edu/bib/papers/billinge_07_science.pdf": "https://doi.org/10.1126/science.1135080"}


def load():
    posts = []
    for f in sorted(API.glob("v11_posts_off*.json")):
        posts += json.loads(f.read_text(encoding="utf-8"))["posts"]
    return posts


def news_name(p):
    return f"{p['date'][:10]}-{p['slug']}"[:90]


def find_image(url):
    """Local copy of a WordPress image URL (largest available), or None."""
    path = re.sub(r"[?#].*", "", url)
    m = re.search(r"/(\d{4})/(\d{2})/([^/]+)$", path)
    if not m:
        return None
    y, mo, name = m.groups()
    cands = [MIRROR / y / mo / name] + list(ASSETS.glob(f"*/{y}/{mo}/{name}")) + list(ASSETS.glob(f"*/wp-content/uploads/{y}/{mo}/{name}"))
    cands = [c for c in cands if c.exists()]
    return max(cands, key=lambda c: c.stat().st_size) if cands else None


def copy_image(url, used):
    src = find_image(url)
    if not src:
        return None
    m = re.search(r"/(\d{4})/(\d{2})/([^/?#]+)", url)
    name = f"{m.group(1)}-{m.group(2)}-{m.group(3)}".lower()
    dst = OUT / "images/archive" / name
    if name not in used:
        dst.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(src)
        if im.width > 1000:
            im = im.resize((1000, round(im.height * 1000 / im.width)))
        if im.mode in ("P", "RGBA", "LA") and dst.suffix in (".jpg", ".jpeg"):
            im = im.convert("RGB")
        im.save(dst, optimize=True, **({"quality": 85} if dst.suffix in (".jpg", ".jpeg") else {}))
        used.add(name)
    return f"@/images/archive/{name}"


def rewrite_link(href, slugs):
    href = html.unescape(href)
    href = re.sub(r"^https?://href\.li/\?", "", href)
    if href in LINK_FIXES:
        return LINK_FIXES[href]
    m = re.match(r"https?://(?:www\.)?(?:thebillingegroup\.com|billingeresearch\.wordpress\.com)(/.*)?$", href)
    if not m:
        return href
    path = (m.group(1) or "/").strip("/")
    d = re.match(r"(\d{4})/(\d{2})/(\d{2})/([^/]+)", path)
    if d and d.group(4) in slugs:
        return "@/news/" + slugs[d.group(4)] + ".html"
    first = path.split("/")[0]
    if first in ESSAYS:
        return "@/research/" + ESSAYS[first] + ".html"
    if first in slugs:
        return "@/news/" + slugs[first] + ".html"
    return "@/" + PAGE_MAP.get(first, "people.html" if re.match(r"^[a-z]+-[a-z-]+$", first) else "index.html")


def clean(content, slugs, used, dropped):
    h = content
    for tag in ("script", "style", "iframe", "noscript"):
        if re.search(f"<{tag}", h):
            dropped.append(tag)
        h = re.sub(rf"<{tag}\b.*?</{tag}>", "", h, flags=re.S | re.I)
    h = re.sub(r"<meta[^>]*>|<!--.*?-->", "", h, flags=re.S)

    def img(m):
        src = re.search(r'src="([^"]+)"', m.group(0))
        alt = re.search(r'alt="([^"]*)"', m.group(0))
        local = copy_image(src.group(1), used) if src else None
        if not local:
            dropped.append("image " + (src.group(1) if src else "?"))
            return ""
        return f'<img src="{local}" alt="{html.escape(html.unescape(alt.group(1)) if alt else "")}" loading="lazy">'
    h = re.sub(r"<img\b[^>]*>", img, h, flags=re.I)

    def a(m):
        href = re.search(r'href="([^"]*)"', m.group(0))
        if not href:
            return "<a>"
        new = rewrite_link(href.group(1), slugs)
        if re.search(r"\.(png|jpe?g|gif)$", new, re.I) or "/wp-content/uploads/" in new:
            loc = copy_image(href.group(1), used)
            new = loc or new
        ext = not new.startswith("@/")
        return f'<a href="{html.escape(new, quote=True)}"' + (' rel="noopener"' if ext else "") + ">"
    h = re.sub(r"<a\b[^>]*>", a, h, flags=re.I)
    # strip layout wrappers and attributes, keep the text structure
    h = re.sub(r"</?(div|span|figure|section|article)\b[^>]*>", "", h, flags=re.I)
    h = re.sub(r"<(p|h[1-6]|ul|ol|li|em|strong|b|i|blockquote|figcaption|table|tr|td|th|tbody|thead)\b[^>]*>", r"<\1>", h, flags=re.I)
    h = re.sub(r"<a>\s*</a>|<a href=\"[^\"]*\"[^>]*>\s*</a>", "", h)
    h = re.sub(r"<p>(\s|&nbsp;|<br ?/?>)*</p>", "", h)
    h = re.sub(r"\n{3,}", "\n\n", h).strip()
    if "<p>" not in h:  # WordPress autop: blank-line paragraphs
        h = "\n".join(f"<p>{x.strip()}</p>" if not re.match(r"\s*<(h\d|ul|ol|table|blockquote)", x) else x
                      for x in re.split(r"\n\s*\n", h) if x.strip())
    return h


def main():
    posts = load()
    by_slug = {p["slug"]: p for p in posts}
    news = [p for p in posts if p["type"] == "post"] + [by_slug[s] for s in NEWS_PAGES]
    slugs = {p["slug"]: news_name(p) for p in news}
    used, report = set(), []
    for d in ("news-archive", "essays"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    for p in news:
        dropped = []
        body = clean(p["content"], slugs, used, dropped)
        title = html.unescape(p["title"]).strip()
        head = f"<!-- title: {title} | date: {p['date'][:10]} | old: {p['URL']} -->\n"
        (OUT / "news-archive" / f"{slugs[p['slug']]}.html").write_text(head + body + "\n", encoding="utf-8")
        report.append((p["URL"], f"news/{slugs[p['slug']]}.html", dropped))
    for old, new in ESSAYS.items():
        p, dropped = by_slug[old], []
        body = clean(p["content"], slugs, used, dropped)
        head = f"<!-- title: {html.unescape(p['title']).strip()} | date: {p['modified'][:10]} | old: {p['URL']} -->\n"
        (OUT / "essays" / f"{new}.html").write_text(head + body + "\n", encoding="utf-8")
        report.append((p["URL"], f"research/{new}.html", dropped))
    (ROOT / "review").mkdir(exist_ok=True)
    (ROOT / "review/import_wp.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    n_drop = sum(1 for r in report for d in r[2] if d.startswith("image"))
    print(f"{len(news)} news pages, {len(ESSAYS)} essays, {len(used)} images copied, {n_drop} images not found locally")


if __name__ == "__main__":
    sys.exit(main())
