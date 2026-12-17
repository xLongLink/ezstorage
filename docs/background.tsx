const barTops = [
  712, 670, 624, 640, 584, 528, 556, 576, 528, 476, 480, 500, 460, 420, 432, 448, 396, 360, 372,
  384, 344, 304, 320, 328, 296, 252, 216, 232, 240, 204, 160, 142, 116,
];

export function Background() {
  return (
    <svg className="ledger-background" aria-hidden="true" fill="none" stroke="currentColor">
      <defs>
        <pattern id="ledger-grid" width="96" height="32" patternUnits="userSpaceOnUse">
          <path d="M0 32V0H96" strokeWidth="2" opacity=".085" />
        </pattern>
        <g id="journal">
          <path d="M0 0H192 M0 160H192 M0 192H192 M0 196H192 M96 0V192" opacity=".5" />
          <g className="journal-entries" fill="currentColor" stroke="none" textAnchor="end">
            <text x="82" y="-11">
              Debit
            </text>
            <text x="178" y="-11">
              Credit
            </text>
            <text x="82" y="21">
              1,250.00
            </text>
            <text x="178" y="53">
              1,250.00
            </text>
            <text x="82" y="85">
              480.00
            </text>
            <text x="178" y="117">
              320.00
            </text>
            <text x="178" y="149">
              160.00
            </text>
            <text x="82" y="181">
              1,730.00
            </text>
            <text x="178" y="181">
              1,730.00
            </text>
          </g>
        </g>
        <path
          id="balance"
          pathLength="100"
          d="M0 674 96 596 144 612 240 502 336 544 432 446 528 464 624 394 720 416 816 324 912 354 1008 272 1104 290 1248 186 1344 212 1440 128 1536 86"
        />
        <linearGradient id="bars" gradientUnits="userSpaceOnUse" x2="0" y2="880">
          <stop stopColor="currentColor" stopOpacity=".15" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <rect width="100%" height="100%" fill="url(#ledger-grid)" stroke="none" />
      <use href="#journal" x="96" y="192" opacity=".2" />
      <use href="#journal" className="right-journal" y="320" opacity=".32" />
      <svg viewBox="0 0 1536 896" preserveAspectRatio="none">
        {barTops.map((top, i) => (
          <rect
            key={i}
            x={i * 48 - 13}
            y={top}
            width="26"
            height={880 - top}
            fill="url(#bars)"
            stroke="none"
          />
        ))}
        <use href="#balance" opacity=".3" strokeWidth="1.5" />
        <use href="#balance" className="signal" strokeWidth="2" strokeLinecap="round" />
        <g fill="currentColor" opacity=".55">
          <circle cx="96" cy="596" r="3" />
          <circle cx="240" cy="502" r="3" />
          <circle cx="624" cy="394" r="3" />
          <circle cx="816" cy="324" r="3" />
          <circle cx="1248" cy="186" r="3" />
          <circle cx="1344" cy="212" r="3" />
        </g>
      </svg>
    </svg>
  );
}
