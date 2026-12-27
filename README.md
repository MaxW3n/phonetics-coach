# Phonetics Coach

Read a sentence out loud and see which sounds came out different, and how your mouth makes them. Built for deaf and hard-of-hearing people.

Made for ForgeHacks December 2026 by Max Wen (speech model and backend) and Spencer Schächer (design and frontend).

## What it does

1. Pick a sentence and read it out loud. The app draws your volume as you talk.
2. It underlines the words it heard differently.
3. Choose a word to see the sound it heard, the sound you were going for, and a tip. Many sounds also have a mouth picture.
4. Try again and compare your tries.

Nothing depends on hearing. You can change the color, brightness, and text size, or use high contrast.

## How it works

1. espeak turns the sentence into the sounds it should contain.
2. `facebook/wav2vec2-lv-60-espeak-cv-ft` finds the sounds in the recording.
3. The backend lines up the two lists.
4. A detector we trained decides which differences are real mistakes.
5. Each mistake becomes a tip about something you can see or feel.

We use the speech model as released. The detector is ours, trained on expert-scored speech plus mistakes we planted in correct speech.

## Run it

You need Python 3.12, ffmpeg, and Node 20 or newer. The first start downloads a 1.3 GB model.

Start the backend:

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn phonetics.server:app --port 8000
```

In a second terminal, start the app:

```bash
cd frontend
echo "VITE_API_URL=http://localhost:8000" > .env.local
npm install
npm run dev
```

Open the link it prints and allow the microphone. Without the backend, the app shows sample results and says so.

## Test results

| Test | Simple cutoff rule | Our detector |
|---|---|---|
| Real mistakes caught, with 5% of correct sounds wrongly flagged | 46.9% | 62.2% |
| Planted voicing mistakes caught, such as "fan" for "van" | 88.3% | 92.5% |

The first row uses 125 learners of English the detector wasn't trained on. The second uses hearing speakers, with about 0.5% of correct sounds wrongly flagged. We looked at the test sets more than once, so these numbers may be slightly high.

Full results, including recordings of deaf speech, are in [backend/README.md](backend/README.md).

## Limits

- No deaf person has used the app yet. We tested the model on recordings of deaf speakers.
- A speech therapist hasn't checked the tips or mouth pictures.
- About half of the flags on deaf speech are false alarms, based on one student listener.
- It expects a General American accent.

## Code

- `backend/`: speech model, detector, tips, and API
- `frontend/`: React app

The deaf speech recordings we tested on are private and aren't in this repo.

## Sources

- Mendel et al. (2017), Corpus of deaf speech for acoustic and speech production research. DOI: 10.1121/1.4994288
- Zhang et al. (2021), speechocean762. Interspeech 2021.
