import { load, save } from "./storage.js";

export function addResult(progress, sentence, correct, total) {
  const previous = progress[sentence] ?? { first: correct, best: correct };
  return {
    ...progress,
    [sentence]: { first: previous.first, best: Math.max(previous.best, correct), total },
  };
}

export function improvements(progress) {
  return Object.entries(progress)
    .map(([sentence, result]) => ({ sentence, ...result }))
    .filter((result) => result.best > result.first);
}

export function saveResult(sentence, correct, total) {
  save("progress", addResult(load("progress", {}), sentence, correct, total));
}

export function loadImprovements() {
  return improvements(load("progress", {}));
}
