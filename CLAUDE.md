# Notes for whoever edits this repo (people or AI assistants)

Static website of the Billinge Group (UCSB). `build.py` merges `content/` with the group database
(github.com/Billingegroup/rg-db-public) into `site/`; GitHub Pages publishes it. Read `README.md` first:
its "How to change things" table says which file each kind of change goes in.

- Build: `pip install pyyaml`, then `python build.py --offline` (reuses the last pulled database; drop `--offline`
  to pull it). Preview: open `site/index.html`.
- The build stops if page text hard-codes a member's name, the group email or the address: write `@email@`,
  `<!-- contact -->`, and keep marker comments (`<!-- news:3 -->` etc.) on their own lines. Site links start with `@/`.
- People and their photos, papers, talks, research-area text, news, open positions and the group's contact details
  live in the database, not here.
- Never edit `site/` (rebuilt every time) or the logo SVGs by hand (`content/images/brand/make_logo.py` makes them).
- Check a change: the build passes, and the page looks right at phone (~375 px) and desktop width.
- Rewording the old sites' text? Add an entry to `content/edits.yml`; `tools/review_pdf.py` (optional, needs Chrome)
  checks those entries against the built site and prints a before/after PDF.
