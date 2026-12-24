import io

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from phonetics import pipeline
from phonetics.g2p import expected_phones
from phonetics.server import app

from .test_pipeline import Fake

client = TestClient(app)


@pytest.fixture(autouse=True)
def lisp(monkeypatch):
    phones = ["θ" if e.phone == "s" else e.phone for e in expected_phones("the sun")[1]]
    monkeypatch.setattr(pipeline, "_recognizer", Fake(phones))


def wav(seconds=2):
    out = io.BytesIO()
    sf.write(out, np.zeros(int(16_000 * seconds)), 16_000, format="WAV")
    return {"audio": ("a.wav", out.getvalue())}


def test_analyze_returns_the_list_the_frontend_expects():
    (e,) = client.post("/analyze", data={"sentence": "The sun"}, files=wav()).json()
    assert (e["word"], e["word_index"], e["expected"], e["heard"], e["type"]) == ("sun", 1, "s", "θ", "substitution")
    assert e["tip"]


def test_details_adds_the_summary():
    r = client.post("/analyze/details", data={"sentence": "The sun"}, files=wav()).json()
    assert set(r) == {"score", "reliable", "words", "errors", "focus"}


def test_bad_audio_is_a_readable_error():
    r = client.post("/analyze", data={"sentence": "The sun"}, files={"audio": ("a", b"nope")})
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_frontend_origin_is_allowed():
    r = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
