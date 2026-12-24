const API_URL = import.meta.env.VITE_API_URL;

// Until the backend is running, the app shows these and labels them as sample results.
export const usingSample = !API_URL;

const SAMPLE_ERRORS = [
  { word: "soup", expected: "s", heard: "θ", type: "substitution", tip: "Keep your tongue behind your top teeth. Don't let it touch. Push air through the gap." },
  { word: "three", expected: "θ", heard: "t", type: "substitution", tip: "Rest your tongue tip lightly between your teeth. Let the air flow over it." },
  { word: "chicken", expected: "tʃ", heard: "ʃ", type: "substitution", tip: "Touch the roof of your mouth first. Then let the air burst out." },
  { word: "meeting", expected: "ŋ", heard: "n", type: "substitution", tip: "Lift the back of your tongue, not the tip. Air comes out of your nose." },
  { word: "monday", expected: "m", heard: "b", type: "substitution", tip: "Keep your lips closed. Let the air out of your nose." },
  { word: "shop", expected: "ʃ", heard: "s", type: "substitution", tip: "Pull your tongue back a little. Push your lips out." },
  { word: "sun", expected: "s", heard: "θ", type: "substitution", tip: "Keep your tongue behind your top teeth. Don't let it touch. Push air through the gap." },
  { word: "think", expected: "k", heard: null, type: "deletion", tip: "Lift the back of your tongue to the roof of your mouth. Then let it go." },
  { word: "should", expected: "ʃ", heard: "s", type: "substitution", tip: "Pull your tongue back a little. Push your lips out." },
  { word: "give", expected: "v", heard: "f", type: "substitution", tip: "Your mouth is in the right place for this. Turn your voice on." },
  { word: "ring", expected: "ɹ", heard: "w", type: "substitution", tip: "Pull your tongue back. Don't let the tip touch anything." },
];

function sampleErrors(sentence) {
  const words = sentence.toLowerCase().split(" ");
  return SAMPLE_ERRORS.filter((error) => words.includes(error.word)).map((error) => ({
    ...error,
    word_index: words.indexOf(error.word),
  }));
}

// Problems whose message is written for the user, as opposed to a crash or a lost connection.
export class UserError extends Error {}

export async function analyze(audio, sentence) {
  if (usingSample) {
    return sampleErrors(sentence);
  }
  const form = new FormData();
  form.append("audio", audio);
  form.append("sentence", sentence);
  const response = await fetch(`${API_URL}/analyze/details`, { method: "POST", body: form });
  if (response.status === 422) {
    const { detail } = await response.json();
    // The backend's own checks send a sentence. Anything else is a bug in our request.
    if (typeof detail === "string") throw new UserError(detail);
  }
  if (!response.ok) {
    throw new Error(`Backend answered ${response.status}`);
  }
  const result = await response.json();
  if (!result.reliable) {
    throw new UserError("The app couldn't match that recording to the sentence. Record it again, or choose a shorter sentence.");
  }
  return result.errors;
}
