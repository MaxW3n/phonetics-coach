import { useEffect, useRef, useState } from "react";
import { analyze, usingSample, UserError } from "./api.js";
import { saveResult } from "./progress.js";
import { useRecorder } from "./useRecorder.js";
import { markWords, countCorrect } from "./words.js";
import { describeSound, mouthFor } from "./sounds.js";
import { VoiceBand, VoiceShape, describeVolume } from "./VoiceShape.jsx";
import MouthDiagram from "./MouthDiagram.jsx";

export default function Practice({ goal, number }) {
  const sentence = goal.sentences[number - 1];
  const [attempts, setAttempts] = useState([]);
  const [selected, setSelected] = useState(null);
  const [checking, setChecking] = useState(false);
  const [problem, setProblem] = useState("");
  const { recording, levels, start, stop } = useRecorder(checkRecording);

  // A failed check has no result, so don't show the older try's result beside the error.
  const latest = recording || problem ? null : attempts.at(-1);
  const words = latest ? latest.words : markWords(sentence, []);

  async function startRecording() {
    setProblem("");
    try {
      await start();
    } catch {
      setProblem("The app can't use your microphone. Allow it in your browser, then try again.");
    }
  }

  async function checkRecording(audio, voice) {
    setChecking(true);
    try {
      const marked = markWords(sentence, await analyze(audio, sentence));
      const correct = countCorrect(marked);
      const firstDifferent = marked.findIndex((word) => word.errors.length > 0);
      setAttempts((previous) => [...previous, { words: marked, correct, voice, audio }]);
      setSelected(firstDifferent === -1 ? null : firstDifferent);
      // Sample results aren't real progress, so they are never saved.
      if (!usingSample) saveResult(sentence, correct, marked.length);
    } catch (error) {
      setProblem(error instanceof UserError ? error.message : "The app couldn't check that recording. Try again.");
    }
    setChecking(false);
  }

  let buttonText = attempts.length > 0 ? "Record again" : "Record";
  if (checking) buttonText = "Checking";
  if (recording) buttonText = "Stop";

  let status = "Press Record, then read the sentence at your normal speed.";
  if (problem) status = problem;
  if (recording) status = describeVolume(levels);
  if (latest) status = latest.correct === words.length ? `All ${words.length} words matched.` : `${latest.correct} of ${words.length} words matched.`;

  return (
    <main className="practice">
      <h1 className="sentence">
        {words.map((word, index) =>
          word.errors.length > 0 ? (
            <button key={index} aria-pressed={selected === index} aria-label={`${word.text}, heard differently`} onClick={() => setSelected(index)}>
              {word.text}
            </button>
          ) : (
            <span key={index}>{word.text}</span>
          ),
        )}
      </h1>

      <VoiceBand levels={levels} />

      <div className="controls">
        <button className="record" onClick={recording ? stop : startRecording} disabled={checking}>
          <span className={recording ? "square" : "dot"} aria-hidden="true" />
          {buttonText}
        </button>
        <div>
          <p className="status" role={recording ? undefined : "status"}>{status}</p>
          {latest && latest.correct < words.length && <p>The app heard the underlined words differently. Choose one to check its sounds.</p>}
          {latest && usingSample && <p>These are sample results. The speech checker isn't connected yet.</p>}
        </div>
        <nav className="steps" aria-label="Sentences">
          {number > 1 && <a href={`#${goal.id}/${number - 1}`}>Previous sentence</a>}
          {number < goal.sentences.length ? (
            <a href={`#${goal.id}/${number + 1}`}>Next sentence</a>
          ) : (
            <a href="#">Finish</a>
          )}
        </nav>
      </div>

      {latest && selected !== null && <Difference word={words[selected]} />}
      {!recording && attempts.length > 0 && <Attempts attempts={attempts} total={words.length} />}
    </main>
  );
}

function Difference({ word }) {
  return (
    <section className="difference" aria-label={`The sounds in ${word.text}`}>
      {word.errors.map((error, index) => (
        <div key={index} className="sound">
          <div>
            <h2>In “{word.text}”</h2>
            {/* A skipped word has no single sound to compare, only a tip. */}
            {!error.skipped && (
              <dl>
                <Sound label="The app heard" className="heard" {...describeSound(error.heard, error.heard_example)} />
                <Sound label="You were going for" {...describeSound(error.expected, error.expected_example)} />
              </dl>
            )}
            <p className="tip">{error.tip}</p>
          </div>
          {!error.skipped && mouthFor(error.expected) && <MouthDiagram mouth={mouthFor(error.expected)} />}
        </div>
      ))}
    </section>
  );
}

function Sound({ label, intro, text, className }) {
  return (
    <div>
      <dt>{label} {intro}</dt>
      <dd className={className}>{text}</dd>
    </div>
  );
}

function Attempts({ attempts, total }) {
  return (
    <section className="attempts">
      <h2>Your tries</h2>
      <ol>
        {attempts.map((attempt, index) => (
          <li key={index}>
            <strong>{attempt.correct} of {total}</strong>
            <VoiceShape levels={attempt.voice} width={attempt.voice.length} />
            <Playback audio={attempt.audio} label={`Recording of try ${index + 1}`} />
          </li>
        ))}
      </ol>
    </section>
  );
}

function Playback({ audio, label }) {
  const player = useRef(null);
  useEffect(() => {
    const url = URL.createObjectURL(audio);
    player.current.src = url;
    return () => URL.revokeObjectURL(url);
  }, [audio]);
  return <audio ref={player} controls aria-label={label} />;
}
