"""review/before-and-after.pdf: what changed between the two old sites and the new one.

  page 1   one table: each new page, the old pages it replaces, and how many items moved / changed / are new / dropped;
           then the questions only Simon can answer
  then     per new page: old page(s) (left) beside the new page (right), then every item from content/edits.yml
           (changed words: old struck through, new underlined, with the reason)

Gate first: every "changed"/"new"/"moved" text in content/edits.yml must be in the built page, and the old text of a
"changed" item must be gone. An item with "markup:" (something drawn, such as the logo) is checked by that markup instead,
and an item with "image:" (a path from the project root) shows the image in the PDF. Any failure stops the PDF (exit 1).
Old pages are shot from the public URLs; new pages from a local server of site/ (python -m research_kit.serve_page).

Usage: python -I tools/review_pdf.py http://127.0.0.1:<port>
"""
import html, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUT = ROOT / "review/before-and-after.pdf"
WP, GH = "https://thebillingegroup.com", "https://billingegroup.github.io"
PAGES = {  # new page -> (file, old pages it replaces)
    "Home": ("index.html", [WP + "/", GH + "/index.html"]),
    "Research": ("research.html", [WP + "/research/", GH + "/projects.html"]),
    "People": ("people.html", [WP + "/simon-billinge/", GH + "/former/"]),
    "Publications": ("publications.html", [GH + "/people/sbillinge.html"]),
    "Software": ("software.html", [WP + "/xpdfsuite-2/", WP + "/software-for-complex-modeling-and-nanostructure-determination-2/"]),
    "News": ("news.html", [WP + "/news/", GH + "/blog/"]),
    "Join": ("join.html", [WP + "/opportunities/", GH + "/jobs/phdr.html"]),
}
SIMON = [
    "Who holds the registration of thebillingegroup.com? If the group keeps it, the new site is served there (a CNAME file and DNS records) and billingegroup.github.io forwards to it; if not, billingegroup.github.io alone.",
    "The current UCSB roster. The database marks 16 people active with a group entry; 8 list an institution other than UCSB: Columbia for Bohorquez, Myers, Tavani, Halloran, Castaldi and Xiao; Caltech for A. Yang; Penn for R. Hua. The People page shows the database as it is.",
    "Is there a UCSB group photo (or a preferred hero image)? The home page uses his complex-modeling figure until there is.",
    "Join page: which UCSB PhD programs to name, whether the GRE line still holds, and UCSB undergraduate research programs to link.",
    "Research page: the citation tags chosen to link papers to each project (content/research.yml).",
]
e = html.escape


def norm(s):
    s = re.sub(r"</?(a|em|strong|b|i|span|ins|del)\b[^>]*>", "", s)  # inline tags join, block tags separate
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s.replace("\u2019", "'").replace("\u2018", "'").replace("\u00b7", "·")).strip()


def gate(edits):
    bad = []
    for page, items in edits.items():
        text = norm((ROOT / "site" / PAGES[page][0]).read_text(encoding="utf-8"))
        for it in items:
            if it.get("link_only") or it.get("note_only"):
                continue
            if it.get("markup"):  # something drawn rather than written (the logo): its markup must be in the page
                if it["markup"] not in (ROOT / "site" / PAGES[page][0]).read_text(encoding="utf-8"):
                    bad.append(f"{page}: markup not on the page: {it['markup']}")
                continue
            if it["kind"] in ("changed", "new", "moved") and norm(it["new"]) not in text:
                bad.append(f"{page}: new text not on the page: {it['new'][:80]}")
            if it["kind"] == "changed" and norm(it["old"]) in text:
                bad.append(f"{page}: old text still on the page: {it['old'][:80]}")
    return bad


def shoot(url, out, w=1280, h=1400):
    prof = tempfile.mkdtemp()
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}", f"--window-size={w},{h}",
                    "--virtual-time-budget=8000", f"--screenshot={out}", url], capture_output=True, timeout=180)
    if Path(out).exists():
        Image.open(out).convert("RGB").save(Path(out).with_suffix(".jpg"), quality=72)
        return Path(out).with_suffix(".jpg").as_uri()
    return ""


def item_html(it):
    k = it["kind"] if not it.get("note_only") else "note"
    frm = f'<div class="from">from {e(it["from"])}</div>' if it.get("from") else ""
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


def main():
    base = sys.argv[1].rstrip("/")
    edits = yaml.safe_load((ROOT / "content/edits.yml").read_text(encoding="utf-8"))
    bad = gate(edits)
    if bad:
        print("GATE FAILED\n" + "\n".join(bad))
        sys.exit(1)
    T = Path(tempfile.mkdtemp())
    rows, sheets = [], []
    for page, (f, olds) in PAGES.items():
        items = edits.get(page, [])
        cnt = {k: sum(1 for i in items if i["kind"] == k and not i.get("note_only")) for k in ("moved", "changed", "new", "dropped")}
        rows.append(f"<tr><td><b>{page}</b><br><span class=small>{f}</span></td><td class=small>{'<br>'.join(e(o) for o in olds)}</td>"
                    + "".join(f"<td class=num>{cnt[k] or ''}</td>" for k in cnt) + "</tr>")
        old_imgs = "".join(f'<figure><img src="{shoot(o, T / f"{page}_old{i}.png")}"><figcaption>{e(o)}</figcaption></figure>' for i, o in enumerate(olds))
        new_img = f'<figure><img src="{shoot(base + "/" + f, T / f"{page}_new.png")}"><figcaption>new: site/{f}</figcaption></figure>'
        sheets.append(f'<section class="sheet"><h2>{page} <span class=small>site/{f}</span></h2><div class="pair"><div class="old"><h3>Before</h3>{old_imgs}</div>'
                      f'<div class="new"><h3>After</h3>{new_img}</div></div></section>'
                      f'<section class="items"><h2>{page}: every difference in the words</h2>{"".join(item_html(i) for i in items)}</section>')
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page {{ size: 11in 8.5in; margin: .45in; }}
body {{ font: 10pt/1.35 "Segoe UI", Arial, sans-serif; color: #1f2933; }}
td {{ padding-top: 3px !important; padding-bottom: 3px !important; }} .box ol {{ margin: 4px 0; }}
h1 {{ color: #003660; font-size: 24pt; margin: 0 0 4px; }} h2 {{ color: #003660; font-size: 15pt; margin: 0 0 8px; }}
h3 {{ margin: 0 0 4px; font-size: 11pt; color: #52606d; text-transform: uppercase; letter-spacing: .06em; }}
.small {{ font-size: 8.5pt; color: #52606d; font-weight: 400; }}
table {{ border-collapse: collapse; width: 100%; margin: 10px 0 14px; }} th, td {{ border-bottom: 1px solid #d5dbe1; padding: 5px 8px; text-align: left; vertical-align: top; }}
th {{ font-size: 9pt; color: #52606d; text-transform: uppercase; }} td.num {{ text-align: center; font-weight: 700; font-size: 13pt; }}
.box {{ border-left: 4px solid #febc11; background: #fff8e6; padding: 8px 14px; }} .box li {{ margin: 3px 0; }}
.sheet {{ page-break-before: always; }} .pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
.old figure, .new figure {{ margin: 0 0 8px; }} .old img {{ width: 100%; max-height: 3.1in; object-fit: cover; object-position: top; border: 1px solid #ccc; }}
.new img {{ width: 100%; max-height: 6.4in; object-fit: cover; object-position: top; border: 2px solid #003660; }}
figcaption {{ font-size: 8pt; color: #52606d; }}
.items {{ page-break-before: always; }} .item {{ border: 1px solid #e1e5ea; border-radius: 6px; padding: 6px 10px; margin: 0 0 7px; page-break-inside: avoid; }}
.item p {{ margin: 3px 0; }} .tag {{ display: inline-block; font-size: 8pt; font-weight: 700; text-transform: uppercase; padding: 1px 6px; border-radius: 3px; margin-right: 6px; color: #fff; }}
.changed .tag {{ background: #b45309; }} .dropped .tag {{ background: #b91c1c; }} .moved .tag {{ background: #1d4ed8; }} .new .tag {{ background: #047857; }} .note .tag {{ background: #52606d; }}
.from {{ display: inline; font-size: 8.5pt; color: #52606d; }} del {{ color: #b91c1c; }} ins {{ color: #047857; text-decoration: underline; }}
.why {{ font-size: 9pt; color: #52606d; }} img.shown {{ height: 1.1in; }}
</style></head><body>
<h1>Billinge Group website: before and after</h1>
<p class="small">{date.today().isoformat()} · two old sites (thebillingegroup.com, WordPress, last post 2020; billingegroup.github.io, last build 2022) become one site of seven pages, built from <code>content/</code> and the group database <code>rg-db-public</code>. Nothing deployed.</p>
<table><tr><th>New page</th><th>Replaces</th><th>Moved</th><th>Changed</th><th>New</th><th>Dropped</th></tr>{''.join(rows)}</table>
<p class="small"><b>How to read this:</b> <i>moved</i> = Simon's words unchanged, in a new place. <i>changed</i> = his words edited because a fact went out of date (old struck through, new underlined). <i>new</i> = words on neither old site. <i>dropped</i> = left off the new site, with where it can still be found. Everything dropped is kept in <code>sources/</code> (mirrors with sha256 manifests). The 76 WordPress news posts and 6 research essays are kept whole as pages.</p>
<div class="box"><b>Only Simon can answer</b><ol>{''.join(f'<li>{e(q)}</li>' for q in SIMON)}</ol></div>
{''.join(sheets)}
</body></html>"""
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
