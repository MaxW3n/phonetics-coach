"""Makes the zip one judge needs: their clips and questions, nothing else.

Leaves out what the app decided, the other judge's answers and speaker numbers.
Send the zip directly to the judge. Never put it on GitHub: the recordings are private.
"""
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from phonetics.corpus import ROOT  # noqa: E402

DATA = ROOT.parent / "labelling"
KEEP = ("id", "word", "before", "after", "phone", "example", "position", "sounds")

if len(sys.argv) != 2 or sys.argv[1] not in ("max", "spencer"):
    sys.exit("Usage: python labelling/pack.py max|spencer")
who = sys.argv[1]
items = [{**{k: x[k] for k in KEEP}, "who": [who]} for x in json.loads((DATA / "items.json").read_text()) if who in x["who"]]
out = DATA / f"judging-clips-{who}.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("labelling/items.json", json.dumps(items, ensure_ascii=False))
    for x in items:
        for part in ("word", "phrase"):
            z.write(DATA / "clips" / f"{x['id']}_{part}.wav", f"labelling/clips/{x['id']}_{part}.wav")
print(out, f"{out.stat().st_size / 1e6:.0f} MB, {len(items)} sounds")
