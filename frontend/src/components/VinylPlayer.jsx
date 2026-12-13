import { useEffect, useRef, useState } from 'react';

const GROUP_COLOURS = { INA: '#ff9933', National: '#138808', Patriotic: '#0a3d91', Speeches: '#b8860b', 'Freedom Struggle': '#c0392b', 'Vande Mataram': '#7b3fa0' };

function Record({ track, className = '' }) {
  const colour = GROUP_COLOURS[track.group] || '#ff9933';
  return (
    <div className={`vp-record ${className}`}>
      <div className="vp-grooves" />
      <div className="vp-label" style={{ background: `radial-gradient(circle at 50% 35%, #fff8e7, ${colour})` }}>
        <span className="vp-label-top">{track.group === 'INA' ? 'AZAD HIND' : "INDIA'S MUSIC"}</span>
        <span className="vp-label-title">{track.title}</span>
        <span className="vp-label-sub">{track.year || '33⅓ rpm'}</span>
      </div>
      <i className="vp-spindle" />
    </div>
  );
}

// Top view of a turntable: the old record is lifted away and the next one is lowered onto the platter.
export default function VinylPlayer({ track, index, playing, changing }) {
  const [leaving, setLeaving] = useState(null);
  const previous = useRef({ track, index });

  useEffect(() => {
    if (previous.current.index !== index) {
      setLeaving(previous.current.track);
      const timer = setTimeout(() => setLeaving(null), 800);
      previous.current = { track, index };
      return () => clearTimeout(timer);
    }
    return undefined;
  }, [index, track]);

  const spinning = playing && !changing;
  return (
    <div className="vinyl-player" role="img" aria-label={`Turntable ${spinning ? 'playing' : 'ready with'} ${track.title}`}>
      <div className="vp-plinth">
        <div className="vp-platter">
          <div className={`vp-spinner ${spinning ? 'spin' : ''}`}>
            <Record key={index} track={track} className={changing || leaving ? 'dropping' : 'resting'} />
          </div>
        </div>
        {leaving && <div className="vp-leaving"><Record track={leaving} /></div>}
        <div className="vp-power"><i className={spinning ? 'on' : ''} /><span>33⅓</span></div>
        <div className={`vp-arm ${spinning ? 'down' : ''}`}>
          <div className="vp-pivot" />
          <div className="vp-tube"><i className="vp-head" /></div>
          <div className="vp-counterweight" />
        </div>
      </div>
    </div>
  );
}
