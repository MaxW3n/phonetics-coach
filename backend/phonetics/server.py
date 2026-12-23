"""Local API for the frontend. Both routes take form fields `sentence` and `audio`.

POST /analyze returns the list of errors. POST /analyze/details adds the score,
word results, reliability and the sounds to practise first.
"""
import io
import subprocess
from contextlib import asynccontextmanager

import numpy as np
import soundfile as sf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .pipeline import MAX_SECONDS, InputError, analyze, get_recognizer
from .recognizer import RATE, load_audio

MAX_BYTES = 40_000_000


@asynccontextmanager
async def warm_up(_):
    """Load the model and run it once, so the first user does not wait for it."""
    get_recognizer().recognize(np.zeros(RATE, np.float32))
    yield


app = FastAPI(title="Phonetics pipeline", lifespan=warm_up)
app.add_middleware(CORSMiddleware, allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?", allow_methods=["*"], allow_headers=["*"])


def decode(data: bytes) -> np.ndarray:
    """WAV and FLAC directly; browser WebM or MP4 through ffmpeg."""
    try:
        return load_audio(io.BytesIO(data))
    except sf.LibsndfileError:
        pass
    try:
        # One second over the limit, so analyze() still rejects recordings that are too long.
        run = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-t", str(MAX_SECONDS + 1), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1"],
                             input=data, capture_output=True, timeout=30)
    except FileNotFoundError:
        raise HTTPException(500, "ffmpeg is not installed on the server.")
    except subprocess.TimeoutExpired:
        raise HTTPException(422, "The recording took too long to read.")
    if run.returncode or not run.stdout:
        raise HTTPException(422, "The recording could not be read.")
    return np.frombuffer(run.stdout, dtype="<f4")


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/analyze")
def errors_route(sentence: str = Form(...), audio: UploadFile = File(...)) -> list[dict]:
    return details_route(sentence, audio)["errors"]


@app.post("/analyze/details")
def details_route(sentence: str = Form(...), audio: UploadFile = File(...)) -> dict:
    data = audio.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The recording is too large.")
    try:
        return analyze(decode(data), sentence)
    except InputError as e:
        raise HTTPException(422, str(e))
