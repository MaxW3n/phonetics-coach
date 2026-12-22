const API_URL = import.meta.env.VITE_API_URL;

// Until the backend is running, the app shows these and labels them as sample results.
export const usingSample = !API_URL;

const SAMPLE_ERRORS = [
  {
    word: "sun",
    expected: "s",
    heard: "θ",
    type: "substitution",
    tip: "Keep your tongue behind your top teeth and push air through the gap.",
  },
  {
    word: "think",
    expected: "k",
    heard: null,
    type: "deletion",
    tip: "Lift the back of your tongue to the roof of your mouth, then let it go.",
  },
];

export async function analyze(audio, sentence) {
  if (usingSample) {
    return SAMPLE_ERRORS;
  }
  const form = new FormData();
  form.append("audio", audio);
  form.append("sentence", sentence);
  const response = await fetch(`${API_URL}/analyze`, { method: "POST", body: form });
  if (!response.ok) {
    throw new Error(`Backend answered ${response.status}`);
  }
  return response.json();
}
