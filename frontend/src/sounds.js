// Everyday spelling for sounds whose phonetic symbol most people can't read.
const SPELLING = {
  θ: "th", ð: "th", ʃ: "sh", ʒ: "zh", tʃ: "ch", dʒ: "j", ŋ: "ng", ɹ: "r", j: "y", ɡ: "g",
};

export function spell(sound) {
  return SPELLING[sound] ?? sound;
}

const MOUTH_POSITIONS = {
  "between-teeth": ["θ", "ð"],
  "behind-teeth": ["s", "z", "t", "d", "n", "l"],
  "middle-up": ["ʃ", "ʒ", "tʃ", "dʒ"],
  "back-up": ["k", "g", "ɡ", "ŋ"],
  "lips-together": ["p", "b", "m"],
  "lip-to-teeth": ["f", "v"],
};

// Returns undefined for vowels and "r", which one still picture can't show well.
export function mouthPosition(sound) {
  return Object.keys(MOUTH_POSITIONS).find((name) => MOUTH_POSITIONS[name].includes(sound));
}
