import { GOALS } from "./sentences.js";
import { loadImprovements } from "./progress.js";
import { VoiceShape } from "./VoiceShape.jsx";

// Loudness of someone saying four words, to show what the app draws.
const EXAMPLE_VOICE = [
  0, 2, 14, 46, 70, 78, 74, 58, 30, 10, 4, 3, 10, 38, 58, 66, 60, 42, 50, 62, 57, 36, 14, 5, 3, 4,
  20, 60, 84, 90, 86, 80, 68, 48, 26, 9, 4, 3, 8, 30, 54, 64, 70, 66, 52, 38, 24, 12, 5, 2, 0,
];

export default function Start() {
  const improved = loadImprovements();
  return (
    <main className="start">
      <div className="intro">
        <h1>See your own voice</h1>
        <p>Read a sentence out loud. The app shows which sounds it heard differently, and how your mouth makes them.</p>
      </div>

      <nav className="goals" aria-label="What do you want to practice?">
        <h2>What do you want to practice?</h2>
        {GOALS.map((goal) => (
          <a key={goal.id} href={`#${goal.id}/1`}>
            <strong>{goal.name}</strong>
            <span>{goal.sentences[0]}</span>
          </a>
        ))}
      </nav>

      {improved.length > 0 && (
        <section className="improved">
          <h2>What you've improved</h2>
          <ul>
            {improved.map((result) => (
              <li key={result.sentence}>
                <strong>{result.first} to {result.best} of {result.total} words</strong>
                <span>{result.sentence}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="example">
        <VoiceShape levels={EXAMPLE_VOICE} width={EXAMPLE_VOICE.length} />
      </div>
    </main>
  );
}
