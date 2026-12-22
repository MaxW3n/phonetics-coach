import { useState } from "react";
import { analyze, usingSample } from "./api.js";
import { useRecorder } from "./useRecorder.js";
import { markWords, countCorrect } from "./words.js";
import { spell, mouthPosition } from "./sounds.js";
import MouthDiagram from "./MouthDiagram.jsx";

const SENTENCES = [
  "I think the sun is warm",
  "She has a red ship",
  "My dog can run very fast",
  "Please bring three clean cups",
];

export default function App() {
  const [sentenceIndex, setSentenceIndex] = useState(0);
  const [attempts, setAttempts] = useState([]);
  const [selected, setSelected] = useState(null);
  const [checking, setChecking] = useState(false);
  const [problem, setProblem] = useState("");
  const { recording, level, start, stop } = useRecorder(checkRecording);

  const sentence = SENTENCES[sentenceIndex];
  const latest = attempts.at(-1);
  const words = latest ? latest.words : markWords(sentence, []);

  async function startRecording() {
    setProblem("");
    try {
      await start();
    } catch {
      setProblem("We can't use your microphone. Allow it in your browser, then try again.");
    }
  }

  async function checkRecording(audio) {
    setChecking(true);
    try {
      const marked = markWords(sentence, await analyze(audio, sentence));
      const firstWrong = marked.findIndex((word) => word.errors.length > 0);
      setAttempts((previous) => [
        ...previous,
        { words: marked, correct: countCorrect(marked), audioUrl: URL.createObjectURL(audio) },
      ]);
      setSelected(firstWrong === -1 ? null : firstWrong);
    } catch {
      setProblem("We couldn't check that recording. Try again.");
    }
    setChecking(false);
  }

  function nextSentence() {
    attempts.forEach((attempt) => URL.revokeObjectURL(attempt.audioUrl));
    setSentenceIndex((sentenceIndex + 1) % SENTENCES.length);
    setAttempts([]);
    setSelected(null);
    setProblem("");
  }

  return (
    <>
      <header>
        <strong>Phonetics Coach</strong>
        <span>Sentence {sentenceIndex + 1} of {SENTENCES.length}</span>
      </header>

      <main>
        <section className="sentence">
          <h1>{latest ? `${latest.correct} of ${words.length} words clear` : "Read this out loud"}</h1>
          <p className="words">
            {words.map((word, index) =>
              word.errors.length > 0 ? (
                <button
                  key={index}
                  className="word wrong"
                  aria-pressed={selected === index}
                  onClick={() => setSelected(index)}
                >
                  {word.text}
                  <small>✕ fix</small>
                </button>
              ) : (
                <span key={index} className="word">
                  {word.text}
                  {latest && <small>✓</small>}
                </span>
              ),
            )}
          </p>
        </section>

        <section className="record">
          <button className={recording ? "primary recording" : "primary"} onClick={recording ? stop : startRecording} disabled={checking}>
            {checking ? "Checking…" : recording ? "■ Stop" : latest ? "● Try again" : "● Record"}
          </button>
          <LevelMeter level={level} recording={recording} />
          <button onClick={nextSentence} disabled={recording || checking}>Next sentence</button>
        </section>

        <p className="problem" role="alert">{problem}</p>

        {latest && usingSample && (
          <p className="sample">Sample results. The speech checker isn't connected yet.</p>
        )}

        {latest && (
          <div className="results">
            {selected !== null && <Fix word={words[selected]} />}
            <Attempts attempts={attempts} total={words.length} />
          </div>
        )}
      </main>
    </>
  );
}

function LevelMeter({ level, recording }) {
  // shortcut: limits are guesses for a laptop mic. Tune them once we test on real recordings.
  let message = "Good volume";
  if (level < 35) message = "Louder";
  if (level > 85) message = "Softer";
  return (
    <div className="meter">
      <div className="track" aria-hidden="true">
        <div className="target" />
        <div className="fill" style={{ width: `${level}%` }} />
      </div>
      <span>{recording ? message : "Your volume shows here"}</span>
    </div>
  );
}

function Fix({ word }) {
  return (
    <section className="card">
      <h2>How to fix “{word.text}”</h2>
      {word.errors.map((error, index) => (
        <div key={index} className="fix">
          <Comparison error={error} />
          <p className="tip">{error.tip}</p>
          {mouthPosition(error.expected) && error.type !== "insertion" && (
            <MouthDiagram position={mouthPosition(error.expected)} />
          )}
        </div>
      ))}
    </section>
  );
}

function Comparison({ error }) {
  return (
    <dl className="comparison">
      <div className="wrong">
        <dt>You said</dt>
        <dd>{error.type === "deletion" ? "nothing" : spell(error.heard)}</dd>
      </div>
      <div className="right">
        <dt>Goal</dt>
        <dd>{error.type === "insertion" ? "no sound" : spell(error.expected)}</dd>
      </div>
    </dl>
  );
}

function Attempts({ attempts, total }) {
  return (
    <section className="card">
      <h2>Your tries</h2>
      <ol className="attempts">
        {attempts.map((attempt, index) => (
          <li key={index}>
            <span>Try {index + 1}</span>
            <div className="track" aria-hidden="true">
              <div className="fill" style={{ width: `${(attempt.correct / total) * 100}%` }} />
            </div>
            <span>{attempt.correct} of {total}</span>
          </li>
        ))}
      </ol>
      <h3>Last recording</h3>
      <audio controls src={attempts.at(-1).audioUrl} />
    </section>
  );
}
