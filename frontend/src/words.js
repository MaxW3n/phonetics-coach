// Splits the sentence into words and attaches each error to its word by position.
export function markWords(sentence, errors) {
  return sentence.split(" ").map((text, index) => ({
    text,
    errors: errors.filter((error) => error.word_index === index),
  }));
}

export function countCorrect(words) {
  return words.filter((word) => word.errors.length === 0).length;
}
