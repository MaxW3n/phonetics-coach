# Backend

The speech analysis for Phonetics Coach. It takes a sentence and a recording of someone reading it, and returns which sounds were wrong and how to fix each one. It is built for deaf and hard-of-hearing speakers, so every tip describes something you can see or feel.

## Run it

Needs Python 3.12 and ffmpeg. The first start downloads a 1.3 GB model.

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

- `type` is `substitution` or `deletion`. For a deletion, `heard` is `null`. If a whole word was not heard, it gets one entry with `skipped` set to `true` and a tip that says so. Extra sounds are not reported yet.
- `focus` is up to three sounds to practise first. Show this before the full error list.
- When `reliable` is `false`, too much differed from the text to trust individual errors. Show the score and suggest a shorter sentence, and hide the tips.
- Show `expected_example` ("s as in sun") instead of the phonetic symbol.
- Bad input returns status 422 with a `detail` message you can show the user.

## How it works

1. `g2p.py`: espeak turns the text into expected phonemes, word by word. It allows for normal variation such as "an'" for "and".
2. `recognizer.py`: `facebook/wav2vec2-lv-60-espeak-cv-ft` gives the probability of 392 phonetic symbols, 50 times a second. `phones.py` folds them into 38 English sounds.
3. `align.py`: lines up expected and heard sounds, where similar sounds cost less to match.
4. `detector.py`: a detector we trained decides which mismatches are real errors.
5. `tips.py`: turns each error into an instruction based on voicing, place and airflow.

The phoneme model is used as released. On top of it we trained a small detector (gradient-boosted trees) on two kinds of label:

- **Expert scores.** In speechocean762, five experts scored each of 47,000 sounds from 125 learners of English.
- **Planted errors.** We took 5,599 sounds the experts scored as correct and changed the expected text, so a clear "fan" is checked against "van". The label is right by construction and needs no human. Voicing errors are chosen most often.

## Does it work

### Real errors, scored by experts

Tested on 125 other speakers from speechocean762. This is the share of wrong sounds caught when each method may wrongly flag the same share of correct ones. The fixed rule flags a mismatch when the phoneme model gave the expected sound a low probability.

| Correct sounds wrongly flagged | Fixed rule | Trained without planted errors | Our detector |
|---|---|---|---|
| 2% | 28.7% | 46.6% | 44.1% |
| 5% | 46.9% | 64.8% | 62.2% |
| 10% | 61.8% | 76.6% | 75.6% |

### Why the planted errors matter

Trained on expert scores alone, the detector missed most voicing errors, such as "fan" for "van". Those are common in deaf speech and rare in its training data. This test plants errors in clear speech from hearing speakers in a different corpus. Every method is allowed the same false-alarm rate, about 0.5%.

| Planted error | Fixed rule | Trained without planted errors | Our detector |
|---|---|---|---|
| Voicing (v/f, z/s, g/k) | 88.3% | 6.0% | 92.5% |
| Place (t/k, s/sh) | 96.2% | 82.2% | 95.5% |
| Other consonant | 94.7% | 89.6% | 95.9% |
| Similar vowel | 88.3% | 48.5% | 81.1% |
| Other vowel | 90.5% | 93.0% | 95.5% |

### Deaf speech

Two read passages from the Memphis corpus of deaf speech. The table shows the share of sounds flagged as wrong. 

| Group | Speakers | North Wind and the Sun | Grandfather Passage |
|---|---|---|---|
| Hearing | 5 | 0.4% | 0.7% |
| Deaf, high intelligibility | 6 | 0.5% | 0.5% |
| Deaf, medium | 5 | 20.0% | 21.2% |
| Deaf, low | 6 | 41.1% | 45.7% |

Rank correlation with the corpus's intelligibility ratings is 0.88 and 0.92 across 17 deaf speakers. Five more were left out because two sheets in the corpus disagree on their rating.

### Limits

- The expert-scored speakers are learners of English, not deaf. The only per-sound evidence on deaf speech is the listening test below.
- With a non-native accent, expect many more correct sounds to be flagged than for the hearing speakers above.
- We looked at the test sets more than once while improving the detector, so its figures may be slightly optimistic.
- The app can't judge the "oy" vowel well. The model often hears it as "or" or "oh" even from hearing speakers, so those are accepted.
- About half of the flags on deaf speech are still false alarms, by one listener's judgement. Word them as "check this sound", not "wrong".
- 17 deaf speakers is a small sample.
- A dropped final t or d is not reported, because fluent speakers often drop them too.
- Write numbers as words. "1999" is read as "nineteen hundred ninety-nine".
- It expects a General American accent and will flag some features of other accents.
- A speech-language pathologist has not reviewed the tips.

## Judge real deaf speech

Two student listeners each judge 250 sounds from 13 deaf speakers, without seeing what the app decided. 100 are shared to check that they agree. The clips are private: they never go in git, and each judge gets theirs directly.

**First listener (Max), 242 sounds.** Of the sounds the first version flagged, 29% were really wrong. The false alarms showed that the app rejected normal pronunciations, such as "ninedy" for "ninety", "trav'ler" and a dropped "r" in "north". After accepting those and raising the cutoff:

| Version | Flags that were right | Wrong sounds caught |
|---|---|---|
| Before | 29% | 91% |
| Now | 54% | 67% |

These figures are optimistic, because the fixes came from the same answers. The second listener's 150 separate sounds will be the fair test. The listeners are students, not phoneticians.

```bash
.venv/bin/python labelling/sample.py        # once, after scripts/evaluate.py
.venv/bin/python labelling/pack.py spencer  # zip of one judge's clips
.venv/bin/uvicorn labelling.server:app --port 8020
.venv/bin/python labelling/results.py       # any time
```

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
