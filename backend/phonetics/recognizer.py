"""Audio -> the probability of each phoneme class, 50 times a second."""
import threading

import numpy as np
import soundfile as sf
import soxr
import torch
from huggingface_hub import hf_hub_download
from transformers import Wav2Vec2ForCTC

from .phones import CLASSES, INDEX, fold

REPO = "facebook/wav2vec2-lv-60-espeak-cv-ft"
REVISION = "ae45363bf3413b374fecd9dc8bc1df0e24c3b7f4"
RATE = 16_000
HOP = 320  # samples per model frame
CHUNK, CONTEXT = 20 * RATE, 1 * RATE


def load_audio(source) -> np.ndarray:
    audio, rate = sf.read(source, dtype="float32", always_2d=True)
    audio = audio.mean(axis=1)
    return soxr.resample(audio, rate, RATE) if rate != RATE else audio


class Recognizer:
    def __init__(self, device: str | None = None):
        import json

        self.device = device or ("mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu")
        self.model = Wav2Vec2ForCTC.from_pretrained(REPO, revision=REVISION).to(self.device).eval()
        vocab = json.load(open(hf_hub_download(REPO, "vocab.json", revision=REVISION)))
        self.tokens = {i: t for t, i in vocab.items()}
        self.blank = vocab["<pad>"]
        self.special = {vocab[t] for t in ("<s>", "<pad>", "</s>", "<unk>") if t in vocab}
        self.folds = {i: ([] if i in self.special else fold(t)) for i, t in self.tokens.items()}
        m = np.zeros((len(vocab), len(CLASSES)), dtype=np.float32)
        for i, cs in self.folds.items():
            for c in cs:
                m[i, INDEX[c]] = 1
        self.to_class = m
        self._lock = threading.Lock()

    def token_probs(self, audio: np.ndarray) -> np.ndarray:
        """Frame-by-token probabilities. Long audio runs in overlapping chunks."""
        audio = np.asarray(audio, dtype=np.float32)
        audio = (audio - audio.mean()) / np.sqrt(audio.var() + 1e-7)
        parts = []
        for start in range(0, len(audio), CHUNK):
            left = min(start, CONTEXT)
            piece = audio[start - left:start + CHUNK + CONTEXT]
            if len(piece) < 400:
                break
            with self._lock, torch.inference_mode():
                logits = self.model(torch.from_numpy(piece)[None].to(self.device)).logits[0]
                probs = logits.float().softmax(-1).cpu().numpy()
            first = left // HOP
            last = first + CHUNK // HOP if start + CHUNK < len(audio) else None
            parts.append(probs[first:last])
        return np.concatenate(parts) if parts else np.zeros((0, len(self.tokens)), np.float32)

    def recognize(self, audio: np.ndarray):
        """Returns heard phones as (class, first_frame, last_frame, prob) and class probabilities."""
        probs = self.token_probs(audio)
        best = probs.argmax(1) if len(probs) else np.zeros(0, int)
        heard, t = [], 0
        while t < len(best):
            u = t
            while u + 1 < len(best) and best[u + 1] == best[t]:
                u += 1
            for c in self.folds[int(best[t])]:
                heard.append((c, t, u, float(probs[t:u + 1, best[t]].max())))
            t = u + 1
        return heard, probs @ self.to_class
