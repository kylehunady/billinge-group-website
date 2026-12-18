# Billinge Group website

The website of Simon Billinge's research group at UC Santa Barbara: https://kylehunady.github.io/not-billinge-group-website/
A rebuild of the group's two older sites, thebillingegroup.com and billingegroup.github.io, as one site.

## How it updates

- People, papers, talks and research areas come from the group database,
  [Billingegroup/rg-db-public](https://github.com/Billingegroup/rg-db-public). Everything else is in this repository.
- GitHub builds and publishes the site on every push to `main`, every 3 hours (so a database change appears the same day),
  and on demand: Actions tab > Pages > Run workflow. Nobody needs Python to edit; files can be changed on github.com.
- Each fact has one home: the build stops if page text repeats a member's name, Simon's email or the office address.

## How to change things

| To change | Edit |
|---|---|
| A person: add, change role, leave (`active: false` + an end date) | rg-db-public `db/people.yml` |
| A person's photo | their GitHub profile photo: rg-db-public `db/people.yml` `avatar` (fetched on every build) |
| A paper (add `highlight` to its tags to list it on Home) | rg-db-public `db/citations.yml` |
| A talk (`status: accepted` and a date) | rg-db-public `db/presentations.yml` |
| A research area's text and highlights | rg-db-public `db/projects.yml` |
| A research area's picture, order and paper tags | `content/research.yml` |
| The Home tagline | rg-db-public `db/groups.yml`, `bg` > `mission_statement` |
| News | rg-db-public `db/news.yml` (body, day, month, year; a link at the end of the body is linked) |
| Open positions on Join | rg-db-public `db/jobs.yml` (`open: true` to list it; title, description, start_date, background_fields, compensation, contact) |
| Text of Home, Research, Software, Join (the part above the positions) | `content/home.html`, `research.html`, `software.html`, `join.html` |
| A program on Software: card text, picture, papers (database keys), links, where a click on the card goes (`url`) | `content/software.yml` (pictures in `content/images/software/`) |
| Contact (name, department, institution, email) in the footer and on Join | rg-db-public `db/groups.yml`, `bg` (pi_name, department, institution, email) + `db/institutions.yml` |
| Footer links, site description | `content/site.yml` |
| Facilities on Research / group photos on People | `content/facilities.yml` / `content/photos.yml` |
| Colours and fonts | the variables at the top of `style.css` |
| Header and footer | `template.html` (the page list is `NAV` in `build.py`) |
| Logo and its animation, browser-tab icons | the settings at the top of `content/images/brand/make_logo.py`; run it, then `python tools/make_favicons.py` |

Rules for page text:
- Write `@email@` for Simon's email and `<!-- contact -->` for the address; both come from `content/site.yml`.
- Links to other pages of the site start with `@/` (`href="@/people.html"`).
- Keep marker comments such as `<!-- news:3 -->`, `<!-- featured:3 -->`, `<!-- projects -->`, `<!-- tagline -->`,
  `<!-- facilities -->` on their own lines: the build fills them in. Other comments are notes and never reach the site.
- Professional information only: no personal emails, phone numbers or home details.

## Layout

```
.github/workflows/pages.yml   builds and publishes the site (GitHub only looks for it here)
README.md                     this file
CLAUDE.md                     short notes for an AI assistant (or anyone) working on the repo
build.py                      content/ + the database -> site/ (the finished site; never committed)
template.html                 header and footer of every page
style.css                     colours, fonts, layout
site.js                       search boxes, People pop-ups
content/                      everything the site shows that is not in the database
  *.html                        page text
  news-archive/                 the old WordPress news posts, one file each (newer news: rg-db-public news.yml)
  essays/                       the old research write-ups
  research.yml, facilities.yml, photos.yml, software.yml, site.yml   lists and facts described in the table above
  images/                       pictures; brand/ = logo, icons/ = browser-tab icons, people/ = unused (photos come from GitHub)
  fonts/, data/                 Figtree font; nickel PDF data drawn as the Home banner dots
  edits.yml                     record of every change to the old sites' wording (for tools/review_pdf.py)
tools/                        fetch_avatars.py (every build runs it; run it once locally to see photos); by hand, rarely: make_banner.py, make_favicons.py,
                              review_pdf.py (a before/after PDF; needs Chrome)
```

## Build locally

```
pip install pyyaml
python build.py            # pulls the database, writes site/; open site/index.html
```

`python build.py --offline` reuses the last pulled database. Never edit `site/`: it is rewritten on every build.

## If the build fails

- The Actions tab shows a red run; open it and read the last lines of the "python build.py" step. The last good site stays online.
- "Hard-coded facts in content": a page names a current member, Simon's email or the address. Remove it from the page
  (a new member's name added to the database can trigger this).
- A traceback naming a database file: a YAML mistake or missing field in rg-db-public; fix it there.
- Scheduled builds stop after 60 days without a commit to this repository (a GitHub rule for public repositories). Any
  commit, or Run workflow, starts them again. After moving the repository to a new owner, set Settings > Pages > Source
  to "GitHub Actions".
