# Backend

The speech analysis for Phonetics Coach. It takes a sentence and a recording of someone reading it, and returns which sounds were wrong and how to fix each one. It is built for deaf and hard-of-hearing speakers, so every tip describes something you can see or feel.

## Run it

Needs Python 3.12 and ffmpeg. The first request downloads a 1.3 GB model.

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn phonetics.server:app --port 8000
```

Then put `VITE_API_URL=http://localhost:8000` in `frontend/.env.local` and restart the frontend.

Both routes take form data with `sentence` (text) and `audio` (WAV, or whatever the browser records):

- `POST /analyze` returns only the `errors` list below. The frontend uses this one.
- `POST /analyze/details` returns everything below.

## What comes back

```json
{
  "score": 97,
  "reliable": true,
  "words": [{ "word": "sun", "index": 1, "ok": false, "score": 67 }],
  "errors": [{
    "word": "sun", "word_index": 1,
    "expected": "s", "expected_example": "sun",
    "heard": "θ", "heard_example": "think",
    "type": "substitution",
    "tip": "Keep your teeth nearly closed and your tongue behind them. Blow a thin stream of air.",
    "start": 0.42, "end": 0.48, "confidence": 0.93
  }],
  "focus": [{ "phone": "s", "example": "sun", "count": 3 }]
}
```

- `type` is `substitution` or `deletion`. For a deletion, `heard` is `null`. Extra sounds are not reported yet.
- `focus` is up to three sounds to practise first. Show this before the full error list.
- When `reliable` is `false`, too much differed from the text to trust individual errors. Show the score and suggest a shorter sentence, and hide the tips.
- Show `expected_example` ("s as in sun") instead of the phonetic symbol.
- Bad input returns status 422 with a `detail` message you can show the user.

## How it works

1. `g2p.py`: espeak turns the text into expected phonemes, word by word. It allows for normal variation such as "an'" for "and".
2. `recognizer.py`: `facebook/wav2vec2-lv-60-espeak-cv-ft` gives the probability of 392 phonetic symbols, 50 times a second. `phones.py` folds them into 38 English sounds.
3. `align.py`: lines up expected and heard sounds, where similar sounds cost less to match.
4. `detector.py`: decides which mismatches are real errors. It averages two scores: how little probability the model gave the expected sound, and the output of a detector we trained.
5. `tips.py`: turns each error into an instruction based on voicing, place and airflow.

The phoneme model is used as released. On top of it we trained a small detector (gradient-boosted trees) on speechocean762, where five experts scored each of 47,000 sounds from 125 learners of English.

## Does it work

### Real errors, scored by experts

Tested on 125 other speakers from speechocean762. This is the share of wrong sounds caught when each method may wrongly flag the same share of correct ones.

| Correct sounds wrongly flagged | Fixed rule | Trained detector | Both (what we use) |
|---|---|---|---|
| 2% | 28.7% | 46.6% | 41.9% |
| 5% | 46.9% | 64.8% | 57.9% |
| 10% | 61.8% | 76.6% | 73.3% |

### Why we don't use the detector alone

We swapped sounds in the expected text of clear hearing speech, so the speaker "said" a known wrong sound. Alone, the detector missed most voicing errors, such as "fan" for "van". Those are common in deaf speech and rare in its training data.

| Planted error | Fixed rule | Trained detector | Both |
|---|---|---|---|
| Voicing (v/f, z/s, g/k) | 97.7% | 31.2% | 94.2% |
| Place (t/k, s/sh) | 98.3% | 93.7% | 98.3% |
| Other consonant | 97.2% | 97.2% | 97.2% |
| Similar vowel | 98.9% | 76.9% | 97.1% |
| Other vowel | 99.1% | 97.1% | 98.4% |

### Deaf speech

Two read passages from the Memphis corpus of deaf speech. The table shows the share of sounds flagged as wrong. The cutoff was set on five other hearing speakers.

| Group | Speakers | North Wind and the Sun | Grandfather Passage |
|---|---|---|---|
| Hearing | 5 | 1.4% | 2.8% |
| Deaf, high intelligibility | 6 | 1.6% | 2.8% |
| Deaf, medium | 5 | 32.1% | 35.7% |
| Deaf, low | 6 | 60.5% | 63.8% |

Rank correlation with the corpus's intelligibility ratings is 0.89 and 0.92 across 17 deaf speakers. Five more were left out because two sheets in the corpus disagree on their rating.

### Limits

- Accuracy on individual sounds in deaf speech is unmeasured, because the corpus has no per-sound labels. The expert-scored speakers are learners of English, not deaf.
- With a non-native accent, expect many more correct sounds to be flagged than the 1 to 3% seen for hearing speakers.
- We compared the methods on the test sets before choosing the mix, so its figures may be slightly optimistic.
- 17 deaf speakers is a small sample.
- A dropped final t or d is not reported, because fluent speakers often drop them too.
- Write numbers as words. "1999" is read as "nineteen hundred ninety-nine".
- It expects a General American accent and will flag some features of other accents.
- A speech-language pathologist has not reviewed the tips.

## Reproduce

The corpus is available from the University of Memphis on request. It contains personal data, so keep it and `results/per_file/` out of git. Put it in `data/` at the top of the repo, or set `DEAF_CORPUS` to its folder.

```bash
.venv/bin/pip install pyarrow
.venv/bin/python scripts/evaluate.py               # model output for the Memphis corpus, fixed rule only
.venv/bin/python scripts/prepare_scored_speech.py  # 644 MB download, about 5 minutes on an M4 Max
.venv/bin/python scripts/train_detector.py
.venv/bin/python scripts/compare_methods.py
.venv/bin/python scripts/compare_on_deaf_speech.py
.venv/bin/python -m pytest
```

Corpus: Mendel, L.L., Lee, S., Pousson, M., Patro, C., McSorley, S., Banerjee, B., Najnin, S. & Kapourchali, M.H. (2017). Corpus of deaf speech for acoustic and speech production research. *Journal of the Acoustical Society of America*, 142(1), EL102–107. DOI: 10.1121/1.4994288

Scored speech: Zhang, J., Zhang, Z., Wang, Y., Yan, Z., Song, Q., Huang, Y., Li, K., Povey, D. & Wang, Y. (2021). speechocean762: An open-source non-native English speech corpus for pronunciation assessment. *Interspeech 2021*. Apache-2.0.
