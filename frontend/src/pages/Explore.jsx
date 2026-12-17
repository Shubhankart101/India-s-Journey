import { useEffect, useMemo, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api.js';
import { useAsync, useBatchedCount, useDebounced, useDocumentTitle } from '../hooks.js';
import IndicatorCard from '../components/IndicatorCard.jsx';
import { Empty, ErrorState, Loading } from '../components/States.jsx';
import ArtBackdrop from '../components/ArtBackdrop.jsx';
import { AMBIENT_ART } from '../art.js';
import ExplainerArticle from '../components/ExplainerArticle.jsx';
import { SubgroupPage } from '../components/SubgroupPage.jsx';
import GroupCards from '../components/GroupCards.jsx';
import { articleFor } from '../subgroup.js';
import { EXPLORE_KICKER, groupSanskrit } from '../sanskrit.js';
import { assetUrl } from '../config.js';

const PAGE_SIZE = 24;
// Maps draw lazily, so the India in Maps group loads every card (100 per request, the API maximum).
const MAP_CATEGORY = 'india-in-maps';
const MAP_PAGE_SIZE = 100;
const FILTER_KEYS = ['q', 'category', 'subgroup', 'live', 'chart', 'sort'];

const toSlug = value => String(value || '').toLowerCase().replace(/&/g, ' ').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

function resolveLegacyFilters(categorySlug, subgroupSlug, categories, aliases) {
  const normCat = toSlug(categorySlug);
  const normSub = toSlug(subgroupSlug);

  // Direct metro alias resolution
  if (['metro', 'metro-in-maps', 'metro-atlas', 'delhi-metro', 'indian-metro-networks'].includes(normCat)
    || ['metro', 'metro-in-maps', 'metro-atlas', 'delhi-metro', 'indian-metro-networks'].includes(normSub)
    || (normCat.includes('map') && normSub.includes('metro'))) {
    return { category: 'india-in-maps', subgroup: 'metro-in-maps' };
  }

  // Maps category alias
  if (normCat === 'maps' || normCat === 'india-maps') {
    return { category: 'india-in-maps', subgroup: normSub || '' };
  }

  const legacyGroupAliases = new Map(Object.entries(aliases?.groups || {}).map(([name, target]) => [toSlug(name), target]));
  const legacySubgroupAliases = new Map(Object.entries(aliases?.subgroups || {}).map(([key, target]) => {
    const [group, subgroup] = key.split('|');
    return [`${toSlug(group)}|${toSlug(subgroup)}`, target];
  }));
  const target = legacySubgroupAliases.get(`${normCat}|${normSub}`)
    || legacySubgroupAliases.get(`india-in-maps|${normSub}`)
    || legacyGroupAliases.get(normCat);
  if (!target) return { category: categorySlug, subgroup: subgroupSlug };
  const targetGroupName = typeof target === 'object' ? target.group : target;
  const targetSubName = typeof target === 'object' ? target.subgroup : '';
  const category = (categories || []).find(item => item.slug === toSlug(targetGroupName) || toSlug(item.name) === toSlug(targetGroupName));
  if (!category) return { category: categorySlug, subgroup: subgroupSlug };
  const resolvedSubSlug = targetSubName ? toSlug(targetSubName) : normSub;
  const subgroup = resolvedSubSlug
    ? category.subgroups.find(item => item.slug === resolvedSubSlug || toSlug(item.name) === resolvedSubSlug || (resolvedSubSlug.includes('metro') && item.slug.includes('metro')))
    : null;
  return { category: category.slug, subgroup: subgroup?.slug || '' };
}

function ExploreBrowse() {
  const { group: routeGroup } = useParams();
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState(params.get('q') || '');
  const debouncedQuery = useDebounced(query.trim(), 300);
  const filters = useMemo(() => {
    const map = Object.fromEntries(FILTER_KEYS.map(key => [key, params.get(key) || '']));
    if (!map.category && routeGroup) map.category = routeGroup;
    return map;
  }, [params, routeGroup]);
  const categories = useAsync(signal => api.categories(signal), []);
  const rawCategory = (categories.data || []).find(item => item.slug === filters.category);
  const category = useMemo(() => {
    if (!rawCategory) return null;
    if (['india-in-maps', 'india-maps'].includes(rawCategory.slug)) {
      const hasMetro = rawCategory.subgroups?.some(s => s.slug === 'metro-in-maps' || toSlug(s.name).includes('metro'));
      if (!hasMetro) {
        return {
          ...rawCategory,
          subgroups: [
            {
              name: 'Metro Networks & Transit Atlas',
              slug: 'metro-in-maps',
              order: 0,
              title: '🚇 Indian Metro Networks & Transit Atlas',
              description: 'Interactive dual-representation maps (warm PolityPolicy cartographic terrain and clean MetroSafar schematic line diagrams) for all 17 operational Indian metro networks with Dijkstra route planner, fare slabs, and live IST intervals.',
              art: 'metro-atlas.svg',
              format: 'map',
              interactive: true,
              indicator_count: 1,
            },
            ...(rawCategory.subgroups || []),
          ],
        };
      }
    }
    return rawCategory;
  }, [rawCategory]);
  const subgroup = category?.subgroups.find(item => item.slug === filters.subgroup);
  useDocumentTitle(subgroup?.name || category?.name || 'Explore');

  const update = changes => {
    const next = new URLSearchParams(params);
    Object.entries(changes).forEach(([key, value]) => (value ? next.set(key, value) : next.delete(key)));
    setParams(next, { replace: true });
  };

  useEffect(() => {
    if (!categories.data || !filters.category) return undefined;
    const currentCategory = categories.data.find(item => item.slug === filters.category);
    const currentSubgroup = currentCategory?.subgroups.some(item => item.slug === filters.subgroup);
    if (currentCategory && (!filters.subgroup || currentSubgroup)) return undefined;
    let active = true;
    import('../data/legacy-aliases.json').then(({ default: aliases }) => {
      if (!active) return;
      const resolved = resolveLegacyFilters(filters.category, filters.subgroup, categories.data, aliases);
      if (resolved.category === filters.category && resolved.subgroup === filters.subgroup) return;
      const next = new URLSearchParams(params);
      next.set('category', resolved.category);
      if (resolved.subgroup) next.set('subgroup', resolved.subgroup);
      else if (!filters.subgroup) next.delete('subgroup');
      setParams(next, { replace: true });
    });
    return () => { active = false; };
  }, [categories.data, filters.category, filters.subgroup, params, setParams]);

  const urlQuery = params.get('q') || '';
  useEffect(() => {
    if (debouncedQuery !== urlQuery) update({ q: debouncedQuery });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedQuery]);
  useEffect(() => {
    // Only external URL changes (back button, clear filters) should overwrite what the user is typing.
    if (urlQuery !== debouncedQuery) setQuery(urlQuery);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [urlQuery]);

  const [pages, setPages] = useState({ items: [], next: null, count: 0, page: 1 });
  const [loadingMore, setLoadingMore] = useState(false);
  const [moreError, setMoreError] = useState(null);
  const filterKey = JSON.stringify(filters);
  const showAll = filters.category === MAP_CATEGORY;
  const pageSize = showAll ? MAP_PAGE_SIZE : PAGE_SIZE;
  const first = useAsync(signal => api.indicators({ ...filters, page_size: pageSize }, signal), [filterKey]);
  useEffect(() => {
    if (first.data) setPages({ items: first.data.results, next: first.data.next, count: first.data.count, page: 1, key: filterKey });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [first.data, filterKey]);
  const activePages = pages.key === filterKey
    ? pages
    : (first.data
      ? { items: first.data.results, next: first.data.next, count: first.data.count, page: 1, key: filterKey }
      : { items: [], next: null, count: 0, page: 1, key: filterKey });

  const [shown, sentinel, windowDone] = useBatchedCount(activePages.items.length, filterKey);

  const loadMore = async () => {
    setLoadingMore(true);
    setMoreError(null);
    try {
      const data = await api.indicators({ ...filters, page_size: pageSize, page: activePages.page + 1 });
      setPages(current => ({
        ...activePages,
        items: [...(current.key === filterKey ? current.items : activePages.items), ...data.results],
        next: data.next,
        count: data.count,
        page: activePages.page + 1,
        key: filterKey,
      }));
    } catch (error) {
      setMoreError(error);
    } finally {
      setLoadingMore(false);
    }
  };
  useEffect(() => {
    if (showAll && activePages.key === filterKey && activePages.next && !loadingMore && !moreError) loadMore();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [showAll, activePages.key, activePages.next, loadingMore, moreError]);

  const heroArt = useMemo(() => {
    if (subgroup) return subgroup.art || category?.art || AMBIENT_ART;
    if (category) return [...new Set([category.art, ...category.subgroups.map(item => item.art)].filter(Boolean))];
    return AMBIENT_ART;
  }, [category, subgroup]);
  const activeFilters = FILTER_KEYS.filter(key => filters[key] && key !== 'sort').length;

  return (
    <>
      <section className="page-hero with-art">
        <ArtBackdrop art={heroArt} />
        <p className="eyebrow">{category ? 'Group' : 'Explore'}<span className="sa-kicker" lang="sa" aria-hidden="true">{category ? groupSanskrit(category.slug) : EXPLORE_KICKER}</span></p>
        <h1>{subgroup?.title || category?.title || 'Every indicator, one search away.'}</h1>
        <p className="lead">{subgroup?.description || category?.description || 'Filter by group and subgroup, search any keyword, then open an indicator for the full chart, data table and downloads.'}</p>
      </section>

      {category && <ExplainerArticle category={category} subgroup={subgroup} indicators={first.data?.results || []} />}
      {['india-in-maps', 'india-maps'].includes(category?.slug) && (
        <div className="subgroup-callout metro-portal-callout" style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', marginBlock: '1rem', background: 'rgba(2, 132, 199, 0.08)', borderColor: '#0284c7' }}>
          <div>
            <strong>🚇 All 17 Indian Metro Networks &amp; Live Transit Atlas:</strong> Real geographic alignments, live IST schematic route planner, and authentic cartographic terrain maps for Delhi-NCR, Mumbai, Bengaluru, and all operational metro rail systems.
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <Link to="/explore/india-in-maps/metro-in-maps" className="btn btn-primary btn-sm">Explore Metro in Maps Atlas →</Link>
          </div>
        </div>
      )}
      {category?.slug === 'elections-democracy' && <p className="subgroup-callout">Looking for results by place? Open the <Link to="/elections">State and Union Territory election map</Link> for Lok Sabha and Assembly histories.</p>}
      {['indus-valley-civilisation', 'indus-valley'].includes(category?.slug) && (
        <div className="subgroup-callout ivc-portal-callout" style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', marginBlock: '1rem' }}>
          <div>
            <strong>🏛️ Indus Valley Archaeological Corpus & Epigraphy:</strong> Complete GIS excavations atlas (49+ sites across 9 countries with official ASI monographs) & computational script decryption workbench.
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <Link to={`/explore/${category.slug}/${category.subgroups[0]?.slug || 'the-indus-valley-civilisation-comprehensive-excavation-map'}`} className="btn btn-primary btn-sm">Explore Excavations Atlas →</Link>
            <Link to="/ivc-translator" className="btn btn-secondary btn-sm">Indus Script Decryption Workbench →</Link>
          </div>
        </div>
      )}
      {['empires-of-ancient-india', 'empires-ancient-india'].includes(category?.slug) && (
        <div className="subgroup-callout empires-portal-callout" style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', marginBlock: '1rem' }}>
          <div>
            <strong>⚔️ Empires of Ancient India Atlas (600 BCE – 850 CE):</strong> Interactive changing imperial boundaries, decisive battle sites, and epigraphic inscriptions in Sanskrit, Ashokan Brahmi, Ancient Greek, and Sangam Tamil.
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <Link to={`/explore/${category.slug}/${category.subgroups[0]?.slug || 'empires-of-ancient-india-atlas'}`} className="btn btn-primary btn-sm">Explore Ancient Empires Atlas →</Link>
          </div>
        </div>
      )}
      {category?.slug === 'india-canada-trade-cepa' && (
        <div className="subgroup-callout trade-portal-callout" style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', marginBlock: '1rem', background: 'rgba(213, 43, 30, 0.08)', borderColor: '#d52b1e' }}>
          <div>
            <strong>🍁 How to Read CEPA:</strong> These charts come from Tushar Gupta&apos;s PolityPolicy explainer on the India–Canada Comprehensive Economic Partnership Agreement, which reads India&apos;s and Canada&apos;s customs records side by side.
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <a href="https://politypolicy.com/HowToReadCEPA" target="_blank" rel="noopener noreferrer" className="btn btn-primary btn-sm">Read How to Read CEPA ↗</a>
            <a href="https://www.international.gc.ca/trade-commerce/trade-agreements-accords-commerciaux/agr-acc/india-inde/cepa-apeg/index.aspx" target="_blank" rel="noopener noreferrer" className="btn btn-secondary btn-sm">Government of Canada: CEPA ↗</a>
          </div>
        </div>
      )}
      {category?.slug === 'india-in-the-us-market' && (
        <div className="subgroup-callout trade-portal-callout" style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', marginBlock: '1rem', background: 'rgba(59, 130, 246, 0.08)', borderColor: '#3b82f6' }}>
          <div>
            <strong>🗽 India in the US Market:</strong> These charts come from Tushar Gupta&apos;s PolityPolicy explainer on India&apos;s place in America&apos;s US$3.4 trillion import market, built from US Census Bureau customs records.
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <a href="https://politypolicy.com/IndiaInTheUSMarket" target="_blank" rel="noopener noreferrer" className="btn btn-primary btn-sm">Read India in the US Market ↗</a>
            <a href="https://www.census.gov/data/developers/data-sets/international-trade.html" target="_blank" rel="noopener noreferrer" className="btn btn-secondary btn-sm">US Census trade API ↗</a>
          </div>
        </div>
      )}

      {/* Quick Jump Bar for all 15 groups */}
      <nav className="explore-groups-nav" aria-label="Groups of India's Journey">
        <button
          type="button"
          className={`explore-group-pill ${!filters.category ? 'active' : ''}`}
          onClick={() => update({ category: '', subgroup: '' })}
        >
          All Groups
        </button>
        <Link
          to="/explore/india-in-maps/metro-in-maps"
          className="explore-group-pill metro-atlas-pill"
          style={{ borderColor: 'var(--accent)', color: 'var(--accent)', fontWeight: '700' }}
        >
          🚇 Metro Atlas (17 Cities)
        </Link>
        {(categories.data || []).map(group => {
          const isActive = filters.category === group.slug || (category && category.name === group.name);
          return (
            <button
              key={group.slug}
              type="button"
              className={`explore-group-pill ${isActive ? 'active' : ''}`}
              onClick={() => update({ category: group.slug, subgroup: '' })}
            >
              {group.name}
            </button>
          );
        })}
      </nav>

      <section className="explore-browse" aria-label="Browse">
        <div className="explore-browse-head">
          <h2>{category ? `Inside ${category.name}` : 'Browse by group'}</h2>
          <span className="muted">{category ? `${category.subgroups.length} subgroups` : `${(categories.data || []).length} groups`}</span>
        </div>
        {categories.loading && !categories.data && <Loading label="Loading groups…" />}
        {categories.error && <ErrorState error={categories.error} onRetry={categories.reload} />}
        {category ? (
          <div className="explore-grid" role="list" aria-label="Subgroups">
            <button type="button" role="listitem" className="explore-tile explore-tile-back" onClick={() => update({ category: '', subgroup: '' })}>
              <span className="explore-tile-name">← All groups</span>
              <span className="explore-tile-meta">Back to every group</span>
            </button>
            {category.subgroups.map(item => {
              const info = articleFor(category.name, item.name).subgroup;
              const rawArt = (item.art || category.art || 'parliament.svg').split('?')[0];
              const artUrl = assetUrl(`art/${rawArt}`);
              return (
                <Link
                  role="listitem"
                  key={item.slug}
                  to={`/explore/${category.slug}/${item.slug}`}
                  className="explore-tile explore-article-card"
                  style={{ '--card-art': `url(${artUrl})` }}
                >
                  <span className="explore-tile-art" aria-hidden="true">
                    <img
                      src={artUrl}
                      alt=""
                      loading="lazy"
                      decoding="async"
                      onError={e => {
                        e.currentTarget.onerror = null;
                        e.currentTarget.src = assetUrl('art/india-maps.svg');
                      }}
                    />
                  </span>
                  <div className="explore-tile-content">
                    <span className="explore-tile-count">{item.indicator_count}</span>
                    <span className="explore-tile-name">{item.name}</span>
                    {item.description && <span className="explore-tile-dek">{item.description}</span>}
                    <span className="explore-tile-meta">{item.indicator_count} charts · {info?.format === 'map' ? 'Map + articles' : 'Long-form article'}</span>
                  </div>
                </Link>
              );
            })}
          </div>
        ) : (categories.data || []).length > 0 && <GroupCards categories={categories.data} />}
      </section>

      <section className="filters" aria-label="Filters">
        <div className="filter-row">
          <label className="search">
            <span className="sr-only">Search indicators</span>
            <input
              type="search"
              placeholder="Search e.g. coal, GDP, Lok Sabha, tourism"
              value={query}
              onChange={event => setQuery(event.target.value)}
            />
          </label>
          <label>
            <span className="sr-only">Group</span>
            <select value={filters.category} onChange={event => update({ category: event.target.value, subgroup: '' })} aria-label="Group">
              <option value="">All groups</option>
              {(categories.data || []).map(item => <option key={item.slug} value={item.slug}>{item.name}</option>)}
            </select>
          </label>
          <label>
            <span className="sr-only">Subgroup</span>
            <select value={filters.subgroup} onChange={event => update({ subgroup: event.target.value })} disabled={!category} aria-label="Subgroup">
              <option value="">All subgroups</option>
              {(category?.subgroups || []).map(item => <option key={item.slug} value={item.slug}>{item.name} ({item.indicator_count})</option>)}
            </select>
          </label>
          <label>
            <span className="sr-only">Chart type</span>
            <select value={filters.chart} onChange={event => update({ chart: event.target.value })} aria-label="Chart type">
              <option value="">All chart types</option>
              <option value="radial">Pie charts</option>
              <option value="line">Line charts</option>
              <option value="bar">Bar charts</option>
            </select>
          </label>
          <label>
            <span className="sr-only">Sort</span>
            <select value={filters.sort} onChange={event => update({ sort: event.target.value })} aria-label="Sort">
              <option value="">Default order</option>
              <option value="title">A–Z</option>
              <option value="points">Most data points</option>
              <option value="recent">Recently updated</option>
            </select>
          </label>
          {activeFilters > 0 && (
            <button type="button" className="btn btn-ghost" onClick={() => { setQuery(''); setParams({}, { replace: true }); }}>
              Clear filters
            </button>
          )}
        </div>
        <p className="filter-summary muted">
          {first.loading ? 'Counting…' : `${activePages.count.toLocaleString('en-IN')} indicator${activePages.count === 1 ? '' : 's'}`}
          {category ? ` in ${subgroup?.name || category.name}` : ' across every group'}
        </p>
      </section>

      <section className="section" aria-live="polite">
        {first.loading && <Loading label="Finding indicators…" />}
        {first.error && <ErrorState error={first.error} onRetry={first.reload} />}
        {!first.loading && !first.error && (
          <>
            {activePages.items.length === 0 ? <Empty>No indicators match. Try a broader search.</Empty> : (
              <div className="card-grid">
                {activePages.items.slice(0, shown).map(indicator => <IndicatorCard key={indicator.key} indicator={indicator} />)}
                {!windowDone && <div ref={sentinel} className="card-sentinel" aria-hidden="true" />}
              </div>
            )}
            {moreError && <ErrorState error={moreError} />}
            {activePages.next && (
              <div className="center">
                <button type="button" className="btn btn-primary" onClick={loadMore} disabled={loadingMore}>
                  {loadingMore ? 'Loading…' : `Load more (${activePages.count - activePages.items.length} left)`}
                </button>
              </div>
            )}
          </>
        )}
      </section>
    </>
  );
}

const isConsolidatedArticle = cat => {
  const s = toSlug(cat?.slug || cat?.name || '');
  return (s.includes('indus') && !s.includes('industry')) || s.includes('harapp') || s.includes('empire') || s.includes('ancient');
};

// A group + subgroup URL opens that subgroup's article (or map selector); consolidated groups open directly; everything else is the browser above.
export default function Explore() {
  const { group: routeGroup } = useParams();
  const [params] = useSearchParams();
  const categories = useAsync(signal => api.categories(signal), []);
  const categorySlug = params.get('category') || routeGroup || '';
  const subgroupSlug = params.get('subgroup') || '';
  // Direct resolution for metro aliases
  const isMetroReq = ['metro', 'metro-in-maps', 'metro-atlas', 'delhi-metro', 'indian-metro-networks'].includes(toSlug(categorySlug))
    || ['metro', 'metro-in-maps', 'metro-atlas', 'delhi-metro', 'indian-metro-networks'].includes(toSlug(subgroupSlug))
    || ['metro', 'metro-in-maps', 'metro-atlas', 'delhi-metro', 'indian-metro-networks'].includes(toSlug(routeGroup))
    || (toSlug(categorySlug).includes('map') && toSlug(subgroupSlug).includes('metro'));
  if (isMetroReq) {
    return <SubgroupPage categorySlug="india-in-maps" subgroupSlug="metro-in-maps" />;
  }

  if (categorySlug && categories.loading) return <Loading label="Loading the article…" />;
  const category = (categories.data || []).find(item => item.slug === categorySlug || toSlug(item.slug) === toSlug(categorySlug) || toSlug(item.name) === toSlug(categorySlug));
  if (category && (subgroupSlug || isConsolidatedArticle(category))) {
    const targetSubSlug = subgroupSlug || category.subgroups[0]?.slug;
    return <SubgroupPage categorySlug={category.slug} subgroupSlug={targetSubSlug} />;
  }
  return <ExploreBrowse />;
}
