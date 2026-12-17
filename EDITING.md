# Editing the Billinge Group website

Every fact has exactly one home. People, papers and research areas live in the group database,
[Billingegroup/rg-db-public](https://github.com/Billingegroup/rg-db-public), which also feeds the group's CVs, grant
forms and collaborator lists. Everything else lives in `content/` in this repository. Nothing is typed twice: the build
stops if a page repeats a member's name, Simon's email or the office address.

| To change | Edit | Where |
|---|---|---|
| Add or remove a person, or change their role | `db/people.yml` (example below) | rg-db-public |
| A person's photo | `content/images/people/<their id>.jpg` | here |
| Add a paper | `db/citations.yml`; add `highlight` to its `tags` to list it on Home | rg-db-public |
| A research area's text, highlights or website | `db/projects.yml` | rg-db-public |
| A research area's picture, order, paper tags or older write-ups | `content/research.yml` | here |
| A news item | `content/news.yml` (date, body, url) | here |
| Text of Home, Research, Software or Join | `content/home.html`, `research.html`, `software.html`, `join.html` | here |
| Address, email, footer links, site description | `content/site.yml` | here |
| A picture in page text | put it in `content/images/`, write `src="@/images/name.jpg"` | here |
| The logo | `content/images/brand/` (unchanged copies of the approved SVGs; see `logo.py`) | here |
| Colors and layout | `style.css`; header and footer markup: `template.html` | here |

**Publishing.** Push to `main`, or merge a change in rg-db-public: GitHub builds and publishes the site
(`.github/workflows/pages.yml`) on every push here and every night, so a database change appears by the next morning.
Actions tab > Pages > Run workflow publishes at once. Nobody needs Python to edit; a file can be changed on github.com.

**Checking a change on your own computer.** `python build.py` (needs Python 3 and PyYAML) pulls the database and writes
`site/`; double-click `site/index.html`. `python build.py --offline` reuses the last pulled database. `site/` is output:
never edit it, and it is not committed.

**A new group member** (in rg-db-public `db/people.yml`; the id is first initial + last name, lower case):

```yaml
jdoe:
  active: true
  name: Jane Doe
  github_id: janedoe              # optional; used for the GitHub link
  orcid_id: 0000-0000-0000-0000   # optional
  employment:
  - organization: ucsb
    position: graduate student
    group: bg
    advisor: sbillinge
    begin_date: 2027-01-01
```

When someone leaves, set `active: false` and add an `end_date` to that employment entry: they move to Alumni.

**Rules**
- In page text write `@email@` for Simon's email and `<!-- contact -->` for the contact block; both come from
  `content/site.yml`. Links to other pages of the site start with `@/` (`href="@/people.html"`).
- Keep the marker comments (`<!-- news:3 -->`, `<!-- featured:3 -->`, `<!-- projects -->`, `<!-- logo -->`,
  `<!-- contact -->`) on their own lines: the build fills them in.
- Changed Simon's words? Add an entry to `content/edits.yml` (old, new, why), then rebuild the change record:
  `python build.py && python -I tools/review_pdf.py` writes `review/site-changes.pdf` and refuses to build if the record
  and the pages disagree.
- Professional information only: no personal emails, phone numbers or home details.
