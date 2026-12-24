// Everyday spelling for sounds whose phonetic symbol most people can't read.
const SPELLING = {
  θ: "th", ð: "th", ʃ: "sh", ʒ: "zh", tʃ: "ch", dʒ: "j", ŋ: "ng", ɹ: "r", j: "y", ɡ: "g",
};

const VOWELS = ["i", "ɪ", "eɪ", "ɛ", "æ", "ʌ", "ɚ", "ɑ", "oʊ", "ʊ", "u", "aɪ", "aʊ", "ɔɪ"];

// Vowels have no single everyday spelling, so they are shown by a word that has them.
export function describeSound(sound, example) {
  if (sound === null) return { text: "no sound" };
  if (VOWELS.includes(sound)) return { intro: "the vowel in", text: example };
  return { text: SPELLING[sound] ?? sound };
}

const VOICED = ["b", "d", "g", "ɡ", "v", "z", "ʒ", "dʒ", "ð", "m", "n", "ŋ", "l"];
const NASAL = ["m", "n", "ŋ"];

const POSITIONS = [
  { shape: "between-teeth", sounds: ["θ", "ð"], label: "Tongue tip between your teeth." },
  { shape: "ridge-touch", sounds: ["t", "d", "n", "l"], label: "Tongue tip touching the bumpy ridge behind your top teeth." },
  { shape: "ridge-gap", sounds: ["s", "z"], label: "Tongue close behind your top teeth, not touching. Teeth nearly closed." },
  { shape: "roof-gap", sounds: ["ʃ", "ʒ"], label: "Front of your tongue near the roof, not touching. Lips pushed out." },
  { shape: "roof-touch", sounds: ["tʃ", "dʒ"], label: "Start with your tongue touching behind the ridge, then open. Lips pushed out." },
  { shape: "back-touch", sounds: ["k", "g", "ɡ", "ŋ"], label: "Back of your tongue touching the soft roof at the back." },
  { shape: "lips-together", sounds: ["p", "b", "m"], label: "Lips pressed together." },
  { shape: "lip-to-teeth", sounds: ["f", "v"], label: "Bottom lip touching your top teeth." },
];

// Returns null for sounds one still picture can't show well: vowels, r, w, y and h.
export function mouthFor(sound) {
  const position = POSITIONS.find(({ sounds }) => sounds.includes(sound));
  if (!position) return null;
  return {
    shape: position.shape,
    label: position.label,
    voiced: VOICED.includes(sound),
    nasal: NASAL.includes(sound),
  };
}
