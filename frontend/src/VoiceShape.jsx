// shortcut: limits are guesses for a laptop mic. Tune them once we test on real recordings.
const QUIET = 35;
const LOUD = 85;

export function describeVolume(levels) {
  // Looks at the last second, so the gaps between words don't count as too quiet.
  const loudest = Math.max(0, ...levels.slice(-20));
  if (loudest < QUIET) return "Too quiet. Speak up.";
  if (loudest > LOUD) return "Too loud. Ease off.";
  return "Good volume.";
}

// Draws loudness over time as a filled shape. `width` is how many samples fit across.
export function VoiceShape({ levels, width }) {
  const visible = levels.slice(-width);
  // Curves through the midpoints between samples, so the outline is smooth instead of jagged.
  const top = visible
    .map((level, index) => {
      const next = visible[index + 1] ?? level;
      return `Q${index} ${100 - level} ${index + 0.5} ${100 - (level + next) / 2}`;
    })
    .join(" ");
  return (
    <svg className="voice-shape" viewBox={`0 0 ${width - 1} 100`} preserveAspectRatio="none" aria-hidden="true">
      {visible.length > 1 && <path d={`M0 100 ${top} V100Z`} />}
    </svg>
  );
}

export function VoiceBand({ levels }) {
  return (
    <div className="voice-band">
      <div className="good-zone" style={{ top: `${100 - LOUD}%`, bottom: `${QUIET}%` }} />
      <VoiceShape levels={levels} width={160} />
      <span className="zone-label" style={{ top: `${100 - LOUD}%` }}>Good volume</span>
      <span className="zone-label" style={{ top: `${100 - QUIET}%` }}>Quiet</span>
    </div>
  );
}
