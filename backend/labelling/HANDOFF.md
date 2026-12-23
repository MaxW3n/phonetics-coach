# Handoff for Spencer's Claude: judging sounds

Spencer needs to listen to 250 short clips of deaf speakers and say whether one sound in each was right. Your job is to get the page running on Spencer's computer, then stay out of the way. Max has finished the same task. The first 100 sounds are the same for both, to check how often two people agree.

## Two rules

1. **Never commit or upload the clips, `items.json` or the answers.** They are private recordings, shared by a university lab for this project. They live in `data/`, which git ignores. Don't use `git add -f`.
2. **Don't influence the answers.** Until Spencer finishes, don't tell them what the app decided, how Max answered, or what mistakes to expect. Those details are in the backend README, tests and commit messages, so don't summarise them. Don't suggest answers for clips.

## Set up

Max sends `judging-clips-spencer.zip` (28 MB) directly, not through GitHub. Ask Spencer where they saved it.

From the top of the repo, on macOS or Linux:

```bash
git fetch && git switch backend && git pull
mkdir -p data && unzip /path/to/judging-clips-spencer.zip -d data
cd backend
python3 -m venv .venv
.venv/bin/pip install fastapi uvicorn
.venv/bin/uvicorn labelling.server:app --port 8020
```

On Windows, use `.venv\Scripts\` in place of `.venv/bin/`, and unzip so that `data\labelling\items.json` exists.

If Spencer has unsaved frontend work, commit it on `frontend` before switching branches. This page doesn't need the speech model, so skip `requirements.txt` for now.

Open http://localhost:8020 and click **Spencer**.

## Check it works

- The page says "0 of 250 judged" and plays a clip.
- `git status` doesn't list anything in `data/`.

## Judging

Use headphones. The page explains each answer. Keys: 1 right, 2 wrong, 3 unsure, 4 word skipped, Space replays the word, P plays the phrase, Backspace goes back. Answers save after every sound, so Spencer can stop and carry on later.

Judge only the one sound the page asks about, even if the rest of the word is wrong. Normal accents and everyday pronunciations count as right.

## When finished

Send `data/labelling/answers_spencer.json` to Max directly. Max puts it in the same folder on their computer and runs `labelling/results.py`. If time is short, the first 100 are the most useful, then as many more as possible.

After that, the frontend to-do list is in `FRONTEND_TODO.md` at the top of the repo.
