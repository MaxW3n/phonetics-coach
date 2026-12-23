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
3. `align.py`: lines up expected and heard sounds, where similar sounds cost less to match. A mismatch counts as an error only if the model also gave the expected sound a probability below 0.25.
4. `tips.py`: turns each error into an instruction based on voicing, place and airflow.

There is no fine-tuning. The 0.25 threshold was set on five hearing speakers.

## Does it work

Tested on two read passages from the Memphis corpus of deaf speech. The table shows the share of sounds flagged as wrong. Hearing speakers here were not used to set the threshold.

| Group | Speakers | North Wind and the Sun | Grandfather Passage |
|---|---|---|---|
| Hearing | 5 | 1.6% | 3.0% |
| Deaf, high intelligibility | 6 | 1.7% | 2.8% |
| Deaf, medium | 5 | 30.3% | 34.1% |
| Deaf, low | 6 | 57.4% | 60.5% |

Rank correlation with the corpus's intelligibility ratings is 0.90 and 0.92 across 17 deaf speakers. Five more were left out because two sheets in the corpus disagree on their rating.

To check individual diagnoses, we swapped 1,200 sounds in the expected text of clear hearing speech. The pipeline flagged 97.5% of them and named the sound actually spoken in 93%.

### Limits

- That second test used clear speech. Accuracy on individual sounds in deaf speech is unmeasured, because the corpus has no per-sound labels.
- 17 deaf speakers is a small sample.
- A dropped final t or d is not reported, because fluent speakers often drop them too.
- Write numbers as words. "1999" is read as "nineteen hundred ninety-nine".
- It expects a General American accent and will flag some features of other accents.
- A speech-language pathologist has not reviewed the tips.

## Reproduce

The corpus is available from the University of Memphis on request. It contains personal data, so keep it and `results/per_file/` out of git. Put it in `data/` at the top of the repo, or set `DEAF_CORPUS` to its folder.

```bash
.venv/bin/python scripts/evaluate.py
.venv/bin/python scripts/diagnosis_check.py
.venv/bin/python -m pytest
```

Corpus: Mendel, L.L., Lee, S., Pousson, M., Patro, C., McSorley, S., Banerjee, B., Najnin, S. & Kapourchali, M.H. (2017). Corpus of deaf speech for acoustic and speech production research. *Journal of the Acoustical Society of America*, 142(1), EL102–107. DOI: 10.1121/1.4994288
