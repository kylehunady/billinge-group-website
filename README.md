# Billinge Group website: redesign (restarted 2026-12-16)

Simon J. L. Billinge (UCSB Distinguished Professor of Materials and CNSI Director since Jan 2026; Columbia
2008-2025) has two public GROUP sites, both frozen at Columbia: thebillingegroup.com (WordPress.com, narrative:
research, news, member pages) and billingegroup.github.io (regolith from the YAML db `Billingegroup/rg-db-public`:
people, papers, projects, jobs). His personal pages are faculty profiles, not either site.

Kyle set aside the first, page-for-page rebuild (`archive/2026-12-16_first-rebuild/`, its own README) as "still
kind of clunky": dropdowns, unclear navigation, no sense of where you are. The restart is a near-total rewrite:
- research first: exemplar sites (`research/exemplars/`), Simon's self-presentation (`research/simon_presence.md`),
  why the old sites rotted + content inventory + one-site-or-two (`research/DIAGNOSIS.md`), objective audit of the
  old sites (`research/site_review.md`);
- then a design brief, then the build: likely ONE consolidated site, simple directory, frequently edited content
  (news, people, papers) in obvious files, Simon's prose kept, every change shown in an evident before/after PDF.

Rules (Kyle): Simon's wording kept where it still holds; professional information only; nothing deployed, pushed
or sent until Kyle has seen it; Simon does not want WordPress (GitHub Pages instead); a double-clicked .html must
open the site from disk.

**The new site (built 2026-12-16 to `research/DESIGN_BRIEF.md`):** `python build.py` turns `content/` (Simon's prose)
+ the group database `rg-db-public/db` into `site/` (6 flat pages, no news page: news lives on Home; plus 7 research-area pages, the 6 research essays and 76 old news posts
as their own pages). How to edit: `EDITING.md`. Change record: `content/edits.yml` -> `python -I tools/review_pdf.py` ->
`review/site-changes.pdf` (summary, site structure, how to edit, every change, recent commits; refuses to build if the
record and the pages disagree; questions for Simon print to the console, not the PDF). One-time
importers: `tools/import_wp.py` (WordPress prose into `content/`), `tools/fetch_avatars.py` (members' GitHub photos).
Nothing deployed, pushed or sent.

Layout now: `sources/` mirrors + provenance (and `sources/archive/`, the full recovery archive); `research/`;
`data/updates.yml` (UCSB facts, news added, link fixes, prose edits); `tools/` (`mirror_wp.py`, `sync_desktop.cmd`
-> Desktop\simon-billinge, every 10 min, `launcher.html`); `archive/`.

**Repository (2026-12-16):** public, https://github.com/kylehunady/billinge-group-website (push from this machine as the
kylehunady account; see the planning memory on credential overrides). It holds the build source, `content/`, `db/` (a copy
of rg-db-public `db/`, which `build.py` reads first) and the built `site/`. `.gitignore` keeps out `sources/` mirrors,
`archive/`, `research/` and `review/`. Live preview: https://kylehunady.github.io/billinge-group-website/ (GitHub Pages;
`.github/workflows/pages.yml` publishes the committed `site/` on every push to main, so build locally and commit `site/`).
