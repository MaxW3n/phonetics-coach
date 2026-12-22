function clean(word) {
  return word.toLowerCase().replace(/[^a-z']/g, "");
}

// Splits the sentence into words and attaches each backend error to its word.
// shortcut: matches by spelling, so a word used twice gets marked twice.
// Upgrade when the backend sends a word position.
export function markWords(sentence, errors) {
  return sentence.split(" ").map((text) => ({
    text,
    errors: errors.filter((error) => clean(error.word) === clean(text)),
  }));
}

export function countCorrect(words) {
  return words.filter((word) => word.errors.length === 0).length;
}
