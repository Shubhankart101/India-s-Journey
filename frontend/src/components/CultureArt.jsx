// Original line-art emblems and tiled backdrops for the four traditions. Colours come from --faith.

const PETALS = Array.from({ length: 8 }, (_, i) => i * 45);

export function FaithEmblem({ id, className = '' }) {
  return (
    <svg className={`faith-emblem ${className}`} viewBox="0 0 120 120" aria-hidden="true" focusable="false">
      {id === 'hindu' && (
        <g>
          {PETALS.map(angle => <ellipse key={`o${angle}`} cx="60" cy="26" rx="9" ry="22" transform={`rotate(${angle} 60 60)`} />)}
          {PETALS.map(angle => <ellipse key={`i${angle}`} cx="60" cy="38" rx="6" ry="14" transform={`rotate(${angle + 22.5} 60 60)`} />)}
          <circle cx="60" cy="60" r="9" />
        </g>
      )}
      {id === 'buddhist' && (
        <g>
          <circle cx="60" cy="60" r="50" />
          <circle cx="60" cy="60" r="42" />
          <circle cx="60" cy="60" r="9" />
          {PETALS.map(angle => (
            <g key={angle} transform={`rotate(${angle} 60 60)`}>
              <line x1="60" y1="51" x2="60" y2="18" />
              <circle cx="60" cy="13" r="3.5" />
            </g>
          ))}
        </g>
      )}
      {id === 'jain' && (
        <g>
          <ellipse cx="60" cy="60" rx="50" ry="52" />
          <path d="M26 44 Q60 4 94 44 Q60 24 26 44 Z" />
          <circle cx="60" cy="50" r="5" />
          <circle cx="42" cy="72" r="4.5" />
          <circle cx="60" cy="72" r="4.5" />
          <circle cx="78" cy="72" r="4.5" />
          <path d="M38 96 Q60 82 82 96" fill="none" />
        </g>
      )}
      {id === 'sikh' && (
        <g>
          <path d="M60 8 L67 30 L67 78 L60 92 L53 78 L53 30 Z" />
          <circle cx="60" cy="60" r="24" fill="none" />
          <circle cx="60" cy="60" r="17" fill="none" />
          <path d="M30 24 Q12 62 36 100" fill="none" strokeWidth="5" />
          <path d="M90 24 Q108 62 84 100" fill="none" strokeWidth="5" />
          <rect x="52" y="94" width="16" height="6" rx="2" />
        </g>
      )}
    </svg>
  );
}

const TILES = {
  hindu: <g><circle cx="20" cy="20" r="3" /><path d="M20 6 Q24 14 20 20 Q16 14 20 6 Z M34 20 Q26 24 20 20 Q26 16 34 20 Z M20 34 Q16 26 20 20 Q24 26 20 34 Z M6 20 Q14 16 20 20 Q14 24 6 20 Z" /></g>,
  buddhist: <g><circle cx="20" cy="20" r="11" fill="none" /><circle cx="20" cy="20" r="2.5" />{PETALS.map(a => <line key={a} x1="20" y1="20" x2="20" y2="9.5" transform={`rotate(${a} 20 20)`} />)}</g>,
  jain: <g><path d="M10 15 Q20 4 30 15 Q20 10 10 15 Z" /><circle cx="20" cy="19" r="1.8" /><circle cx="14" cy="28" r="1.6" /><circle cx="20" cy="28" r="1.6" /><circle cx="26" cy="28" r="1.6" /></g>,
  sikh: <g><path d="M20 6 L22.5 14 L22.5 28 L20 34 L17.5 28 L17.5 14 Z" /><circle cx="20" cy="21" r="8" fill="none" /></g>,
};

export function FaithBackdrop({ id }) {
  const pattern = `faith-tile-${id}`;
  return (
    <svg className="faith-backdrop" aria-hidden="true" focusable="false" width="100%" height="100%">
      <defs>
        <pattern id={pattern} width="40" height="40" patternUnits="userSpaceOnUse">{TILES[id]}</pattern>
      </defs>
      <rect width="100%" height="100%" fill={`url(#${pattern})`} />
    </svg>
  );
}
