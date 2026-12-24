import test from "node:test";
import assert from "node:assert";
import { markWords, countCorrect } from "./words.js";

test("marks only the word at the error's position, even when a word repeats", () => {
  const words = markWords("the sun and the moon", [{ word: "the", word_index: 3 }]);
  assert.deepEqual(words.map((word) => word.errors.length), [0, 0, 0, 1, 0]);
  assert.equal(countCorrect(words), 4);
});
