# Raw mirrors of Simon Billinge's two public websites (provenance)

Fetched 2026-12-16 with unauthenticated public GETs. Reference and rollback only: never edited, never published.

| Mirror | Source | How | Integrity |
|---|---|---|---|
| `thebillingegroup.com/` | https://thebillingegroup.com (WordPress.com, theme Cerauno, last post 2020-03-27) | `tools/mirror_wp.py`: crawl of every same-host page + every referenced image/CSS/JS/PDF on the site and the WordPress.com CDNs | `MANIFEST.tsv` lists url, path, bytes, **sha256** and HTTP status for all 1,082 fetches (1,081 OK, 1 404). sha256 of MANIFEST.tsv itself: `f4c5e68e39971bb036fc57e7756d3397bd8acfd298fb7a7ae047021bf92f9b17`. The public WP REST API returned nothing (disabled on this site), so `wp-json/*.json` are empty. |
| `repos/billingegroup.github.io/` | https://github.com/Billingegroup/billingegroup.github.io (the served GitHub Pages site, last push 2022-09-21) | `git clone --depth 1` | commit `d4d5f95d5c9f21018af7fcf2b706c34c49caf864` |
| `repos/website/` | https://github.com/Billingegroup/website (regolith templates + static assets that build the site above) | `git clone --depth 1` | commit `601e49dd5746f74d42bd460b8e3f3b265b08c9de` |
| `repos/rg-db-public/` | https://github.com/Billingegroup/rg-db-public (the group's public regolith database: people, citations, grants, news, projects, jobs; last commit 2026-11-22) | `git clone --depth 1` | commit `f372de1784738884235ab7a3e56e663cc133c47d` |
| `repos/PublicWebsite/` | https://github.com/Billingegroup/PublicWebsite (served at billingegroup.github.io/PublicWebsite/, a collaborator FAQ; not one of the two main sites) | `git clone --depth 1` | commit `1f01fdf6ad1410c264c9f23c3a2c1b3cb3934a7d` |

Not mirrored: Columbia pages (apam.columbia.edu, engineering.columbia.edu) sit behind a Cloudflare check and are blocked by
policy in the built-in browser; the dead `slapper.apam.columbia.edu` publication server does not answer.

Licences: the repos carry their own LICENSE files; site text and images are the group's. Local use for the rebuild only.

## Archive (2026-12-16)

Deep recovery copy of everything public about the two sites and the group, in `archive/` (start at **`archive/INDEX.md`**: for each kind of information it names every copy, with manifests carrying sha256 for each file, and lists what could not be saved and why).

| Part | What | Where |
|---|---|---|
| WordPress gap-fill | sitemaps, RSS/Atom feeds (full post history), public WordPress.com API JSON (all 137 posts/pages with content), attachment pages, full-size image originals, a 70 MB lecture video | `archive/wp/`, `archive/MANIFEST_additions.tsv` |
| Full git history | `git clone --mirror` of all 25 public Billingegroup repos, ref/commit lists, Pages config, issues, PRs, releases; github.com/diffpy: 8 core repos mirrored, the rest listed (size limit) | `archive/github/` |
| Internet Archive | CDX capture lists for thebillingegroup.com, billingegroup.github.io, the old MSU group site, billingeresearch.com, slapper.apam.columbia.edu/bib, diffpy.org and more; raw (`id_`) downloads of the latest capture of every page not in our mirrors | `archive/wayback/` |
| Profiles | UCSB Materials and CNSI pages, UCSB news, Wikipedia, ORCID record, OpenAlex author + 614 works, Google Scholar header | `archive/profiles/` |

Wayback downloads are throttled by archive.org and may still be running or incomplete: `python archive/scripts/wb_download.py` resumes, `python archive/scripts/build_index.py` refreshes the counts in INDEX.md, `python archive/scripts/summarize.py` re-hashes every file. Not captured: Columbia live pages (Cloudflare, blocked by policy), the live MSU site (Incapsula bot-check, not circumvented; Wayback copies used), WordPress admin-only data. Nothing was submitted to archive.org and nothing was posted anywhere.
