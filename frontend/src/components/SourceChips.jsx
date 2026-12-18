export const sourceName = source => (typeof source === 'string' ? source : source.name || source.label || source.url);

function Chip({ source }) {
  const name = sourceName(source);
  const series = typeof source === 'object' && source.series > 1 ? source.series : 0;
  const url = typeof source === 'object' ? source.url : '';
  const title = series ? `Cited by ${series.toLocaleString('en-IN')} series` : undefined;
  const label = <>{name}{series > 0 && <small className="explainer-source-count">{series.toLocaleString('en-IN')}</small>}</>;
  return <li title={title}>
    {url ? <a href={url} target="_blank" rel="noreferrer">{label}</a> : label}
  </li>;
}

export function SourceChips({ sources, visible = 5 }) {
  const chips = list => <ul className="explainer-sources">{list.map(source => <Chip key={sourceName(source)} source={source} />)}</ul>;
  return (
    <>
      {chips(sources.slice(0, visible))}
      {sources.length > visible && (
        <details className="explainer-sources-more">
          <summary>+{sources.length - visible} more publishers</summary>
          {chips(sources.slice(visible))}
        </details>
      )}
    </>
  );
}

export function SourceNotes({ notes = [] }) {
  if (!notes.length) return null;
  return <ul className="source-notes">{notes.map(note => <li key={note}>{note}</li>)}</ul>;
}
