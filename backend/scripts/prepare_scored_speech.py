"""Runs the recognizer over speechocean762 and saves its output next to the expert scores."""
import io
import pickle
import re
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

sys.path.insert(0, str(Path(__file__).parents[1]))
from phonetics.g2p import Expected  # noqa: E402
from phonetics.pipeline import PAD  # noqa: E402
from phonetics.recognizer import RATE, Recognizer, load_audio  # noqa: E402

REPO, REVISION = "mispeech/speechocean762", "06385584fad212b26134c656fdd3ccf9f093f33e"
OUT = Path(__file__).parents[1] / "results" / "per_file"
ARPA = dict(P="p", B="b", M="m", W="w", F="f", V="v", TH="θ", DH="ð", T="t", D="d", N="n", S="s", Z="z", L="l", R="ɹ", SH="ʃ", ZH="ʒ", CH="tʃ",
            JH="dʒ", Y="j", K="k", G="ɡ", NG="ŋ", HH="h", IY="i", IH="ɪ", EY="eɪ", EH="ɛ", AE="æ", AH="ʌ", ER="ɚ", AA="ɑ", AO="ɑ", OW="oʊ", UH="ʊ", UW="u",
            AY="aɪ", AW="aʊ", OY="ɔɪ")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    recognizer = Recognizer()
    for split in ("train", "test"):
        path = hf_hub_download(REPO, f"data/{split}-00000-of-00001.parquet", repo_type="dataset", revision=REVISION)
        rows, unknown = [], set()
        for batch in pq.ParquetFile(path).iter_batches(100):
            for r in batch.to_pylist():
                expected, scores = [], []
                for i, w in enumerate(r["words"]):
                    for phone, score in zip(w["phones"], w["phones-accuracy"], strict=True):
                        c = ARPA.get(re.sub(r"\d|\*", "", phone))
                        if c is None:
                            unknown.add(phone)
                            continue
                        expected.append(Expected(c, i, w["text"], {"ʌ", "ɪ"} if c in ("ʌ", "ɪ") else {c}))
                        scores.append(score)
                audio = np.pad(load_audio(io.BytesIO(r["audio"]["bytes"])), int(PAD * RATE))
                heard, probs = recognizer.recognize(audio)
                rows.append(dict(speaker=r["speaker"], age=r["age"], text=r["text"], expected=expected, scores=scores, heard=heard, probs=probs.astype(np.float16)))
            print(split, len(rows), flush=True)
        (OUT / f"scored_{split}.pkl").write_bytes(pickle.dumps(rows))
        print(split, "done; unknown phones:", unknown, flush=True)


if __name__ == "__main__":
    main()
