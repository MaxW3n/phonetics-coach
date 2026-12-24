# Frontend to-do (Spencer)

The backend is done, on the `backend` branch. It works with the app as is: merge `backend` into your branch, follow `backend/README.md` to start it, and put `VITE_API_URL=http://localhost:8000` in `frontend/.env.local`.

Three fixes from testing them together. If there's only time for one, do number 2, because wrong tips would mislead the people the app is for.

1. **Vowels show symbols like "æ".** Each error now has `expected_example` and `heard_example` (e.g. "cat"). For vowels, show "the vowel in cat" instead of the symbol. `heard_example` is `null` when no sound was heard.
2. **Very unclear speech still gets detailed tips.** Send the same form to `/analyze/details` instead. It returns `{ score, reliable, words, errors, focus }`, and `errors` is the list the app uses now. If `reliable` is false, hide the marked words and tips, and ask them to try again or pick a shorter sentence.
3. **Silence gets a vague message.** On a 422 response, show `detail` from the JSON. It's usually readable, e.g. "No speech was detected. Check the microphone and try again."

Optional: errors also have `word_index` (starting at 0), so a repeated word can be marked in the right place.

Also new:

- **Use softer wording.** By a listener's judgement, only about half of the flags on deaf speech are right. Say "check this sound" or "the app heard this differently", never "wrong".
- **Skipped words.** When a whole word wasn't heard, there is now one entry with `skipped: true`. Show only its `tip`, without the "heard" and "going for" sounds or the mouth picture.
