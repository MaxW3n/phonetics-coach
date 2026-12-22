const RESTING_TONGUE = "M88 140 Q100 124 150 122 Q230 122 262 190 L110 190 Q92 165 88 140Z";

const TONGUES = {
  "between-teeth": "M54 113 Q58 106 90 104 Q150 92 200 110 Q250 130 262 190 L110 190 Q104 150 88 122 Q60 121 54 113Z",
  "behind-teeth": "M90 82 Q110 76 130 92 Q170 100 210 115 Q252 135 262 190 L110 190 Q104 140 88 96 Q84 86 90 82Z",
  "middle-up": "M98 112 Q102 86 128 68 Q160 56 185 80 Q245 110 262 190 L110 190 Q100 150 98 112Z",
  "back-up": "M88 150 Q92 136 120 134 Q160 120 190 76 Q215 46 238 66 Q262 100 264 190 L110 190 Q92 170 88 150Z",
};

const LIPS = {
  "lips-together": { upper: [46, 103], lower: [46, 122] },
  "lip-to-teeth": { upper: [44, 84], lower: [60, 114] },
};
const OPEN_LIPS = { upper: [44, 86], lower: [48, 142] };

const LABELS = {
  "between-teeth": "Tongue tip between your teeth",
  "behind-teeth": "Tongue tip up, just behind your top teeth",
  "middle-up": "Middle of your tongue up, tip not touching",
  "back-up": "Back of your tongue up",
  "lips-together": "Lips pressed together",
  "lip-to-teeth": "Bottom lip touching your top teeth",
};

export default function MouthDiagram({ position }) {
  const lips = LIPS[position] ?? OPEN_LIPS;
  const lipsDoTheWork = position in LIPS;
  return (
    <figure className="mouth">
      <svg viewBox="20 20 270 180" role="img" aria-label={`Side view of a mouth. ${LABELS[position]}.`}>
        <path className="roof" d="M74 84 Q90 86 100 68 Q130 40 180 44 Q230 48 256 84 Q264 96 262 112" />
        <path className={lipsDoTheWork ? "tongue" : "tongue active"} d={TONGUES[position] ?? RESTING_TONGUE} />
        <rect className="tooth" x="62" y="80" width="12" height="24" rx="4" />
        <rect className="tooth" x="68" y="124" width="12" height="24" rx="4" />
        <ellipse className={lipsDoTheWork ? "lip active" : "lip"} cx={lips.upper[0]} cy={lips.upper[1]} rx="12" ry="10" />
        <ellipse className={lipsDoTheWork ? "lip active" : "lip"} cx={lips.lower[0]} cy={lips.lower[1]} rx="12" ry="10" />
      </svg>
      <figcaption>{LABELS[position]}</figcaption>
    </figure>
  );
}
