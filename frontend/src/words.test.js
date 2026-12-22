import test from "node:test";
import assert from "node:assert";
import { markWords, countCorrect } from "./words.js";

test("attaches errors to the right word, ignoring case and punctuation", () => {
  const words = markWords("The Sun, is warm.", [{ word: "sun" }, { word: "warm" }]);
  assert.deepEqual(words.map((word) => word.errors.length), [0, 1, 0, 1]);
  assert.equal(countCorrect(words), 2);
});
