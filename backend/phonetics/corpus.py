"""Finds recordings and ratings in the Memphis deaf speech corpus (not in this repo).

Set DEAF_CORPUS to the corpus folder. It holds personal data, so never commit it.
"""
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("DEAF_CORPUS", Path(__file__).parents[2] / "data" / "Corpus of Deaf Speech1")).expanduser()
# Two sheets in the corpus disagree on these speakers' medium/low rating.
DISPUTED = {11, 12, 14, 15, 22, 23, 24, 27, 28}

TEXTS = {
    "NWS": ("The North Wind and the Sun.", "The North Wind and the Sun were disputing which was the stronger, when a traveller came along wrapped in a warm cloak. They agreed that the one who first succeeded in making the traveller take his cloak off should be considered stronger than the other. Then the North Wind blew as hard as he could, but the more he blew the more closely did the traveller fold his cloak around him, and at last the North Wind gave up the attempt. Then the Sun shone out warmly, and immediately the traveller took off his cloak. And so the North Wind was obliged to confess that the Sun was the stronger of the two."),
    "GP": ("The Grandfather Passage.", "You wished to know all about my grandfather. Well, he is nearly ninety-three years old; he dresses himself in an ancient black frock coat, usually minus several buttons; yet he still thinks as swiftly as ever. A long, flowing beard clings to his chin, giving those who observe him a pronounced feeling of the utmost respect. When he speaks, his voice is just a bit cracked and quivers a trifle. Twice each day he plays skilfully and with zest upon our small organ. Except in the winter when the ooze or snow or ice prevents, he slowly takes a short walk in the open air each day. We have often urged him to walk more and smoke less, but he always answers, Banana oil! Grandfather likes to be modern in his language."),
}


def recordings(passage: str):
    """Yields (group, speaker number, path), one recording per speaker."""
    for folder, group in ((ROOT, "deaf"), (ROOT / "Normal Hearing", "hearing")):
        pattern = "Subject *" if group == "deaf" else "NH*"
        for d in sorted(folder.glob(pattern)):
            number = int(re.sub(r"\D", "", d.name))
            files = [f for f in sorted((d / "Passages").rglob("*")) if f.suffix.lower() == ".wav" and re.search(rf"\d{passage}", f.name.upper())]
            if files:
                yield group, number, files[-1]


def ratings() -> dict[int, str]:
    """Speaker -> H, M or L intelligibility, from the corpus summary sheet."""
    import xml.etree.ElementTree as ET
    import zipfile

    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(ROOT / "Copy of NSF data 7.28.2016.xlsx")
    strings = ["".join(t.text or "" for t in s.iter(ns + "t")) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]

    def cells(sheet):
        out = {}
        for c in ET.fromstring(z.read(f"xl/worksheets/{sheet}.xml")).iter(ns + "c"):
            v = c.find(ns + "v")
            if v is not None:
                out[c.get("r")] = strings[int(v.text)] if c.get("t") == "s" else v.text
        return out

    result = {}
    for sheet, who, rate in (("sheet3", "B", "A"), ("sheet5", "B", "J")):
        c = cells(sheet)
        for i in range(3, 60):
            if c.get(f"{who}{i}", "").isdigit() and c.get(f"{rate}{i}") in ("H", "M", "L"):
                result[int(c[f"{who}{i}"])] = c[f"{rate}{i}"]
    return result
