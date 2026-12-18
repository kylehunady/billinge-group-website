"""Fetch current members' GitHub profile photos into .avatars/<id>.jpg; the Pages workflow runs it before every build.

The database's "avatar" field is usually https://github.com/<user>.png, so a member who changes their GitHub photo
sees it on the site after the next build. .avatars/ is not committed. GitHub serves a generated pattern
("identicon") when a person has not uploaded a photo; those are skipped, and the site shows initials instead.
A photo placed by hand in content/images/people/<id>.jpg (committed) wins, and that person is not fetched.

Usage: python -I tools/fetch_avatars.py [--db PATH]
"""
import io, sys, urllib.request
from pathlib import Path
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# the copy of the group database that build.py pulls (run python build.py once first)
DB = Path(sys.argv[sys.argv.index("--db") + 1]) if "--db" in sys.argv else ROOT / ".rg-db-public/db"
OUT = ROOT / ".avatars"
HAND = ROOT / "content/images/people"


def is_identicon(im):
    small = im.convert("RGB").resize((40, 40), Image.NEAREST)
    return len(small.getcolors(1600)) <= 3


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    people = yaml.safe_load((DB / "people.yml").read_text(encoding="utf-8"))
    for pid, p in people.items():
        url = p.get("avatar") or ""
        if not (p.get("active") or pid == "sbillinge") or "github.com" not in url or any(HAND.glob(pid + ".*")):
            continue
        try:
            req = urllib.request.Request(url + "?size=320", headers={"User-Agent": "site-builder"})
            im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=20).read()))
        except Exception as ex:  # noqa: BLE001
            print(f"{pid}: not fetched ({ex})")
            continue
        if is_identicon(im):
            print(f"{pid}: no photo (generated pattern), initials used")
            (OUT / f"{pid}.jpg").unlink(missing_ok=True)
            continue
        im = im.convert("RGB")
        im.thumbnail((320, 320))
        im.save(OUT / f"{pid}.jpg", quality=86, optimize=True)
        print(f"{pid}: photo saved")


if __name__ == "__main__":
    main()
