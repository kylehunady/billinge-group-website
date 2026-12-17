# Editing the Billinge Group website

The site is plain HTML built by one script. Edit a file, run `python build.py`, open `site/index.html` (a double
click works, no server needed), commit. Written so a student or an AI assistant can follow it.

| To change | Edit | Notes |
|---|---|---|
| A person (add, leave, new role) | `people.yml` in **rg-db-public** | Set `active: true/false`; the person needs an `employment` (or `education`) entry with `group: bg` or `advisor: sbillinge`. Then `python tools/fetch_avatars.py` to pick up a GitHub photo, or drop `content/images/people/<id>.jpg` in by hand. |
| A paper | `citations.yml` in **rg-db-public** | Tag it `highlight` to put it under Selected papers on Home (newest three). The Publications page lists all papers by year. |
| A research project | `projects.yml` in **rg-db-public** | Card = `summary`; `description` and `highlights` open under "More". Image, order, paper tags and "Read more" page: `content/research.yml`. |
| A news item | `content/news.yml` (three lines: date, body, url) | `news.yml` in rg-db-public is read too. |
| Home, Research, Software, Join text | `content/home.html`, `research.html`, `software.html`, `join.html` | Plain HTML. Copy a paragraph or a `<article class="card">` block and change the words. |
| A picture | `content/images/` | Refer to it as `src="@/images/name.jpg"`. |
| A link to another page of the site | write `href="@/people.html"` | `@/` becomes the right relative path on every page. |
| The look | `style.css` (colors at the top), `template.html` (header, nav, footer) | |

Rules:
- Keep the marker comments (`<!-- news:3 -->`, `<!-- featured:3 -->`, `<!-- faces -->`, `<!-- projects -->`,
  `<!-- essays -->`) on their own lines: the build fills them in.
- If you change Simon's words on a page, add an entry to `content/edits.yml` (old, new, why). The review PDF
  (`python tools/review_pdf.py <local URL>`) lists every entry and refuses to build if the page and the list disagree.
- Professional information only: no personal emails, phone numbers or home details on any page.
- `site/` is output: never edit it by hand, the next build replaces it. While `build.py` runs it holds
  `site/.building`, and the Desktop copy (`tools/sync_desktop.cmd`) waits for it to go.

Where the database comes from: `build.py` reads `db/` if it exists, else `sources/repos/rg-db-public/db`, or
`--db PATH`. To publish, the built `site/` goes to the root of the `Billingegroup/billingegroup.github.io`
repository (GitHub Pages serves it as is: no Actions, no tokens).
