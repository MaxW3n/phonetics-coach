import test from "node:test";
import assert from "node:assert";
import { addResult, improvements } from "./progress.js";

test("keeps the first and best result, and only reports sentences that improved", () => {
  let progress = addResult({}, "hello there", 1, 2);
  progress = addResult(progress, "good day", 2, 2);
  assert.deepEqual(improvements(progress), []);
  progress = addResult(progress, "hello there", 2, 2);
  progress = addResult(progress, "hello there", 0, 2);
  assert.deepEqual(improvements(progress), [{ sentence: "hello there", first: 1, best: 2, total: 2 }]);
});
