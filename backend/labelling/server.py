"""Judging page for Max and Spencer. Runs on this computer only: the clips are private."""
import json
import threading
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from phonetics.corpus import ROOT

DATA = ROOT.parent / "labelling"
Who = Literal["max", "spencer"]
app = FastAPI(title="Sound judging")
_lock = threading.Lock()


def _items():
    return json.loads((DATA / "items.json").read_text())


def _answers(who) -> dict:
    path = DATA / f"answers_{who}.json"
    return json.loads(path.read_text()) if path.exists() else {}


@app.get("/")
def page():
    return FileResponse(Path(__file__).with_name("index.html"), headers={"Cache-Control": "no-store"})


@app.get("/items")
def items(who: Who):
    """Leaves out what the app decided, so it cannot influence the judge."""
    return {"items": [{k: v for k, v in x.items() if k not in ("hidden", "who", "speaker", "passage")} for x in _items() if who in x["who"]], "answers": _answers(who)}


@app.get("/clip/{item}/{part}")
def clip(item: int, part: Literal["word", "phrase"]):
    path = DATA / "clips" / f"{item}_{part}.wav"
    if not path.exists():
        raise HTTPException(404)
    return FileResponse(path, media_type="audio/wav")


class Answer(BaseModel):
    who: Who
    item: int
    answer: Literal["right", "wrong", "unsure", "skipped"] | None  # None takes the answer back


@app.post("/answer")
def answer(a: Answer):
    if not any(x["id"] == a.item and a.who in x["who"] for x in _items()):
        raise HTTPException(422, "This sound is not on your list.")
    with _lock:
        saved = _answers(a.who)
        if a.answer is None:
            saved.pop(str(a.item), None)
        else:
            saved[str(a.item)] = a.answer
        path = DATA / f"answers_{a.who}.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(saved))
        temp.replace(path)
    return {"done": len(saved)}
