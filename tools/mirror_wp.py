"""Mirror the public WordPress.com site thebillingegroup.com into sources/thebillingegroup.com/.

What it does (public, unauthenticated GETs only, ~1 req/0.3 s):
  1. Dumps the public WP REST API (pages, posts, media, categories, tags, users*) as JSON under wp-json/.
     (*users = public author slugs only; WordPress.com exposes no more than that.)
  2. Crawls every same-host HTML page reachable from / and the sitemap, saving raw HTML.
  3. Downloads every asset those pages reference (CSS, JS, images, PDFs) from the site host
     and WordPress.com CDNs (*.files.wordpress.com, i0-i3.wp.com, s0-s2.wp.com, stats excluded).
  4. Writes MANIFEST.tsv (url, local path, bytes, sha256, http status) for the provenance README.

Re-run: python tools/mirror_wp.py   (overwrites the mirror; fetch date goes in MANIFEST header)
"""
import hashlib, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1] / "sources" / "thebillingegroup.com"
SITE = "https://thebillingegroup.com"
HOST = "thebillingegroup.com"
ASSET_HOSTS = re.compile(r"^(thebillingegroup\.com|[a-z0-9-]+\.files\.wordpress\.com|i[0-3]\.wp\.com|s[0-2]\.wp\.com|fonts\.wp\.com)$")
SKIP = re.compile(r"(xmlrpc\.php|wp-login|/feed/?$|replytocom=|/wp-admin|remote-login|\?share=|/comments/feed|\.\./|#)")
UA = {"User-Agent": "Mozilla/5.0 (site-archive; personal research use)"}
manifest = []


def get(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, "", b""
    except Exception as e:  # noqa: BLE001
        print("ERR", url, e, file=sys.stderr)
        return 0, "", b""
    finally:
        time.sleep(0.3)


def local_path(url):
    p = urllib.parse.urlsplit(url)
    path = p.path or "/"
    if path.endswith("/"):
        path += "index.html"
    if p.query:
        path += "__" + re.sub(r"[^A-Za-z0-9=._-]", "_", p.query)[:80]
    base = ROOT if p.netloc == HOST else ROOT / "_cdn" / p.netloc
    return base / path.lstrip("/")


def save(url, status, body):
    lp = local_path(url)
    lp.parent.mkdir(parents=True, exist_ok=True)
    lp.write_bytes(body)
    manifest.append((url, str(lp.relative_to(ROOT)).replace("\\", "/"), len(body), hashlib.sha256(body).hexdigest(), status))
    return lp


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pages, self.assets = set(), set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ("href", "src", "data-orig-file", "data-large-file", "data-src"):
            v = a.get(k)
            if not v:
                continue
            (self.pages if tag == "a" and k == "href" else self.assets).add(v)
        if a.get("srcset"):
            for part in a["srcset"].split(","):
                self.assets.add(part.strip().split(" ")[0])
        if tag == "link" and a.get("href"):
            self.assets.add(a["href"])


def norm(u, base):
    u = urllib.parse.urljoin(base, u.strip())
    u = u.split("#")[0]
    return u if u.startswith("http") else None


def dump_api():
    out = ROOT / "wp-json"
    out.mkdir(parents=True, exist_ok=True)
    for kind in ("pages", "posts", "media", "categories", "tags", "users"):
        items, page = [], 1
        while True:
            st, _, body = get(f"{SITE}/wp-json/wp/v2/{kind}?per_page=100&page={page}")
            if st != 200:
                break
            batch = json.loads(body or b"[]")
            if not batch:
                break
            items += batch
            if len(batch) < 100:
                break
            page += 1
        if kind == "users":  # keep only public display fields
            items = [{k: u.get(k) for k in ("id", "name", "slug")} for u in items]
        b = json.dumps(items, indent=1).encode()
        (out / f"{kind}.json").write_bytes(b)
        manifest.append((f"{SITE}/wp-json/wp/v2/{kind}", f"wp-json/{kind}.json", len(b), hashlib.sha256(b).hexdigest(), 200))
        print(kind, len(items))
    return json.loads((out / "pages.json").read_text()), json.loads((out / "posts.json").read_text()), json.loads((out / "media.json").read_text())


def main():
    pages, posts, media = dump_api()
    queue = [SITE + "/"] + [p["link"] for p in pages + posts]
    st, _, sm = get(SITE + "/sitemap.xml")
    if st == 200:
        save(SITE + "/sitemap.xml", st, sm)
        queue += re.findall(rb"<loc>([^<]+)</loc>", sm) and [u.decode() for u in re.findall(rb"<loc>([^<]+)</loc>", sm)]
    seen_pages, assets = set(), set(m.get("source_url") for m in media if m.get("source_url"))
    while queue:
        u = queue.pop(0)
        if u in seen_pages or SKIP.search(u) or urllib.parse.urlsplit(u).netloc != HOST:
            continue
        seen_pages.add(u)
        st, ct, body = get(u)
        if st != 200:
            manifest.append((u, "", 0, "", st)); continue
        if "xml" in ct and u.endswith(".xml"):
            save(u, st, body)
            queue += [x.decode() for x in re.findall(rb"<loc>([^<]+)</loc>", body)]
            continue
        if "html" not in ct:
            save(u, st, body); continue
        save(u, st, body)
        lp = Links(); lp.feed(body.decode("utf-8", "replace"))
        for h in lp.pages:
            n = norm(h, u)
            if not n:
                continue
            if urllib.parse.urlsplit(n).netloc == HOST and not re.search(r"\.(jpe?g|png|gif|pdf|svg|webp|zip|docx?|pptx?)$", n, re.I):
                queue.append(n)
            else:
                assets.add(n)
        assets |= {x for x in (norm(a, u) for a in lp.assets) if x}
    for a in sorted(assets):
        host = urllib.parse.urlsplit(a).netloc
        if not ASSET_HOSTS.match(host) or "stats.wp.com" in a or SKIP.search(a):
            continue
        if host == HOST and not re.search(r"\.(css|js|jpe?g|png|gif|pdf|svg|webp|ico|woff2?|ttf|zip|docx?|pptx?)(\?|$)", a, re.I):
            continue
        st, _, body = get(a)
        if st == 200:
            save(a, st, body)
        else:
            manifest.append((a, "", 0, "", st))
    with open(ROOT / "MANIFEST.tsv", "w", encoding="utf-8") as f:
        f.write(f"# fetched {time.strftime('%Y-%m-%dT%H:%M:%S%z')} by tools/mirror_wp.py\nurl\tpath\tbytes\tsha256\tstatus\n")
        for row in manifest:
            f.write("\t".join(map(str, row)) + "\n")
    print(f"pages {len(seen_pages)}  files {sum(1 for m in manifest if m[4]==200)}  errors {sum(1 for m in manifest if m[4]!=200)}")


if __name__ == "__main__":
    main()
