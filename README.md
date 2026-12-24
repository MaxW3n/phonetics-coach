# Phonetics Coach

Our ForgeHacks December 2026 entry. Deaf and hard-of-hearing speakers can't hear their own speech, so they can't tell which sounds came out wrong. Phonetics Coach listens to them read a sentence, finds each sound that was off, and tells them how to fix it.

## How it works

1. The user reads a target sentence aloud.
2. We convert the sentence text into the phonemes (individual speech sounds, like the "th" in "think") it should contain.
3. A pretrained phoneme model (`facebook/wav2vec2-lv-60-espeak-cv-ft`) listens to the recording and outputs the phonemes it actually heard.
4. We line the two sequences up and find sounds that were swapped, dropped or added.
5. Each error becomes a plain instruction, such as "/s/ came out as /θ/: keep your tongue behind your teeth."

No fine-tuning for the MVP. There is no public deaf-speech dataset with phoneme labels, and labelling our own takes 35 to 60 minutes per minute of audio.

## What the frontend gets

`POST /analyze` returns one entry per error:

```json
[
  {
    "word": "sun",
    "word_index": 1,
    "expected": "s",
    "heard": "θ",
    "type": "substitution",
    "tip": "Keep your teeth nearly closed and your tongue behind them. Blow a thin stream of air."
  }
]
```

`type` is `substitution` or `deletion`. For a deletion, `heard` is `null`. Setup, extra fields, test results and limits are in [backend/README.md](backend/README.md).

## UI to think about (Spencer)

- **Recording:** a big record button, a level meter (deaf users can't judge their own volume), and playback.
- **The sentence view:** the target sentence with wrong words highlighted, then tap a word to see which sound was off.
- **The fix:** how to show a tip visually. A mouth or tongue position diagram may beat text alone.
- **Progress:** a score per attempt, and whether it improves over repeats.
- **Accessibility:** everything visual, nothing that relies on sound, readable for someone who signs first and reads English second.

## Dates

- MVP: Dec 25, 12:00 PM ET
- Submission: Dec 27, 12:00 PM ET (demo video of 3 minutes or less, this repo, written description)

## Split

- **Max:** phoneme pipeline, error-to-tip mapping, 3 of 5 minutes of test labelling.
- **Spencer:** frontend, 2 of 5 minutes of test labelling.
- **Both:** integration and testing Dec 24 to 25; video and write-up Dec 25 to 27.
