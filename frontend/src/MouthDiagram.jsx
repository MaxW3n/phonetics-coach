// Side view of a head facing left, cut down the middle.
const TONGUES = {
  "between-teeth": "M54 112 Q58 105 90 103 Q150 92 200 110 Q250 130 262 192 L112 192 Q104 150 88 121 Q60 120 54 112Z",
  "ridge-touch": "M86 92 Q84 80 92 78 Q106 74 126 92 Q170 102 210 116 Q252 136 262 192 L112 192 Q104 142 86 92Z",
  "ridge-gap": "M88 96 Q86 88 94 86 Q104 74 122 88 Q160 98 205 112 Q252 134 262 192 L112 192 Q104 144 88 96Z",
  "roof-gap": "M94 100 Q94 88 104 76 Q116 62 138 66 Q180 76 212 104 Q252 132 262 192 L112 192 Q102 148 94 100Z",
  "roof-touch": "M92 100 Q92 78 102 66 Q112 56 134 66 Q180 78 212 104 Q252 132 262 192 L112 192 Q102 148 92 100Z",
  "back-touch": "M88 152 Q92 138 120 134 Q160 118 188 74 Q206 44 234 54 Q260 74 264 192 L112 192 Q92 172 88 152Z",
  resting: "M88 142 Q100 124 150 120 Q230 120 262 192 L112 192 Q92 168 88 142Z",
};

// How far the lower jaw lifts, and where each lip sits.
const JAWS = {
  "between-teeth": { lift: 0, upper: [40, 88], lower: [44, 140] },
  "ridge-touch": { lift: 14, upper: [40, 88], lower: [44, 128] },
  "ridge-gap": { lift: 18, upper: [40, 88], lower: [44, 122] },
  "roof-gap": { lift: 18, upper: [30, 90], lower: [32, 122] },
  "roof-touch": { lift: 18, upper: [30, 90], lower: [32, 122] },
  "back-touch": { lift: 0, upper: [40, 88], lower: [44, 140] },
  "lips-together": { lift: 14, upper: [38, 95], lower: [40, 115] },
  "lip-to-teeth": { lift: 14, upper: [38, 84], lower: [56, 113] },
};

const RAISED_SOFT_PALATE = "M212 34 Q262 24 304 42 L304 64 Q258 50 212 50Z";
const LOWERED_SOFT_PALATE = "M212 34 Q262 36 278 88 Q276 102 264 94 Q246 52 212 50Z";

export default function MouthDiagram({ mouth }) {
  const { shape, label, voiced, nasal } = mouth;
  const { lift, upper, lower } = JAWS[shape];
  const tongueMoves = shape in TONGUES;
  // The lower front of the mouth rises with the jaw.
  const opening = `M32 98 L66 98 L74 84 Q90 86 100 68 Q130 38 180 44 Q214 46 262 60 L264 192 L112 192 Q92 172 86 ${150 - lift} L32 ${134 - lift}Z`;

  return (
    <figure className="mouth">
      <svg viewBox="-34 -62 364 312" role="img" aria-label={`Side view of a mouth. ${label}`}>
        <path className="head" d="M62 -62 C58 -30 42 -6 6 34 Q-4 48 16 56 L34 60 Q40 70 32 78 L34 150 Q26 162 34 172 Q26 204 58 220 Q110 232 170 250 L330 250 L330 -62Z" />
        <path className="air" d="M14 50 Q44 16 90 2 Q180 -18 262 6 Q306 22 306 70 L306 250 L264 250 L258 84 Q240 40 222 36 Q130 14 60 44 Q36 56 14 50Z" />
        <path className="air" d={opening} />
        <path className="head" d={nasal ? LOWERED_SOFT_PALATE : RAISED_SOFT_PALATE} />
        <path className={tongueMoves ? "tongue active" : "tongue"} d={TONGUES[shape] ?? TONGUES.resting} />
        <rect className="tooth" x="62" y="80" width="12" height="25" rx="4" />
        <rect className="tooth" x="68" y={125 - lift} width="12" height="25" rx="4" />
        <ellipse className={tongueMoves ? "lip" : "lip active"} cx={upper[0]} cy={upper[1]} rx="15" ry="11" />
        <ellipse className={tongueMoves ? "lip" : "lip active"} cx={lower[0]} cy={lower[1]} rx="15" ry="11" />
        {nasal && <path className="airflow" d="M190 2 Q90 0 30 38 M30 38 l4 -14 M30 38 l14 -2" />}
        {voiced && <path className="buzz" d="M270 214 l8 -9 l8 9 l8 -9 l8 9 M270 230 l8 -9 l8 9 l8 -9 l8 9" />}
      </svg>
      <figcaption>
        <strong>{label}</strong>
        <span>
          {voiced
            ? "Voice on. Put a hand on your throat: you should feel a buzz."
            : "Voice off. Put a hand on your throat: there should be no buzz."}
        </span>
        {nasal && <span>Air comes out of your nose.</span>}
      </figcaption>
    </figure>
  );
}
