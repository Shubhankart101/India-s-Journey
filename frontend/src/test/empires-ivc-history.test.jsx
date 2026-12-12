import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import AncientEmpiresAtlas from '../components/AncientEmpiresAtlas.jsx';
import IndusValleyAtlas from '../components/IndusValleyAtlas.jsx';
import { buildIvcArticleSections, buildEmpiresArticleSections } from '../components/SubgroupPage.jsx';
import sitesData from '../data/indus-civilisation.json';
import empiresData from '../data/ancient-empires.json';

describe('Ancient Empires Atlas: Detailed History & Primary Epigraphs', () => {
  it('renders detailed history chronicle and primary source documentation when history tab is selected', async () => {
    render(<AncientEmpiresAtlas initialEmpireId="maurya-empire" />);

    // Check empire title is present
    const headings = await screen.findAllByText(/Mauryan Empire & Pan-Indian Hegemony/i);
    expect(headings.length).toBeGreaterThanOrEqual(1);

    // Click on the History & Quotes tab
    const historyTab = screen.getByRole('tab', { name: /History & Quotes/i });
    expect(historyTab).toBeInTheDocument();
    fireEvent.click(historyTab);

    // Verify detailed history overview is present
    expect(screen.getByText(/Imperial Era & Historical Trajectory/i)).toBeInTheDocument();

    // Verify chronological era narrative is rendered
    expect(screen.getByText(/Chandragupta Maurya & Seleucid Treaty/i)).toBeInTheDocument();

    // Verify authentic quoted primary epigraphic sources are rendered
    expect(screen.getByText(/Ashoka Major Rock Edict XIII/i)).toBeInTheDocument();
    expect(screen.getByText(/Megasthenes, Indika/i)).toBeInTheDocument();

    // Verify the academic citation is present
    expect(screen.getByText(/Corpus Inscriptionum Indicarum/i)).toBeInTheDocument();
  });

  it('renders all decisive battles and historic locations tabs with rich metadata and layer toggles', () => {
    render(<AncientEmpiresAtlas initialEmpireId="maurya-empire" />);

    // Verify map layer switcher buttons exist
    const allLayerBtn = screen.getByRole('button', { name: /All \(/i });
    const battlesLayerBtn = screen.getByRole('button', { name: /Battles \(/i });
    const locationsLayerBtn = screen.getByRole('button', { name: /Locations \(/i });
    expect(allLayerBtn).toBeInTheDocument();
    expect(battlesLayerBtn).toBeInTheDocument();
    expect(locationsLayerBtn).toBeInTheDocument();

    // Switch to Battles tab in dossier
    const battlesTab = screen.getByRole('tab', { name: /Battles \(/i });
    expect(battlesTab).toBeInTheDocument();
    fireEvent.click(battlesTab);

    // Verify decisive Mauryan battles are rendered both on map canvas and in dossier list
    expect(screen.getAllByText(/The Kalinga War/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/Mauryan–Seleucid War/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/Overthrow of the Nanda Empire/i).length).toBeGreaterThanOrEqual(2);

    // Switch to Locations & Cities tab in dossier
    const locationsTab = screen.getByRole('tab', { name: /Locations & Cities \(/i });
    expect(locationsTab).toBeInTheDocument();
    fireEvent.click(locationsTab);

    // Verify historical locations and citadels are rendered both on map canvas and in dossier list
    expect(screen.getAllByText(/Taxila \(Uttarapatha\)/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/Sannati/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/Alexandropolis \/ Kandahar/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/Tamralipti/i).length).toBeGreaterThanOrEqual(2);

    // Switch to Milestones tab
    const milestonesTab = screen.getByRole('tab', { name: /Milestones \(/i });
    expect(milestonesTab).toBeInTheDocument();
    fireEvent.click(milestonesTab);

    // Verify dynastic milestones, shloka spotlight & step controls
    expect(screen.getByText(/Third Buddhist Council convened at Pataliputra/i)).toBeInTheDocument();
    const nextBtn = screen.getByRole('button', { name: /Next Event →/i });
    expect(nextBtn).toBeInTheDocument();
    fireEvent.click(nextBtn);
    expect(screen.getByText(/Event 2 of 12/i)).toBeInTheDocument();
  });

  it('allows selecting an event marker after panning the ancient empires map', () => {
    const { container } = render(<AncientEmpiresAtlas initialEmpireId="maurya-empire" />);
    const svg = container.querySelector('.empires-svg');
    const eventPins = container.querySelectorAll('.event-pin');
    const nextEvent = eventPins[1];

    fireEvent.pointerDown(svg, { button: 0, clientX: 10, clientY: 10 });
    fireEvent.pointerMove(svg, { clientX: 30, clientY: 30 });
    fireEvent.pointerUp(svg);
    fireEvent.pointerDown(nextEvent, { button: 0, clientX: 30, clientY: 30 });
    fireEvent.pointerUp(nextEvent);
    fireEvent.click(nextEvent);

    expect(nextEvent).toHaveClass('active');
  });

  it('guarantees 12 uniquely shloka-defined events and non-clipping viewboxes across all 10 empires', () => {
    const empires = empiresData.empires || [];
    expect(empires.length).toBe(10);
    const seenShlokas = new Set();
    let totalEvents = 0;
    for (const emp of empires) {
      expect((emp.events || []).length).toBe(12);
      const vb = emp.viewbox;
      expect(vb).toBeTruthy();
      for (const ev of emp.events) {
        totalEvents++;
        expect(ev.shloka?.text?.length).toBeGreaterThan(8);
        expect(seenShlokas.has(ev.shloka.text)).toBe(false);
        seenShlokas.add(ev.shloka.text);
        expect(ev.shloka?.translation?.length).toBeGreaterThan(10);
        expect(ev.shloka?.citation || ev.shloka?.source).toBeTruthy();
        if (ev.coords) {
          expect(ev.coords.x).toBeGreaterThanOrEqual(vb.x);
          expect(ev.coords.x).toBeLessThanOrEqual(vb.x + vb.w);
          expect(ev.coords.y).toBeGreaterThanOrEqual(vb.y);
          expect(ev.coords.y).toBeLessThanOrEqual(vb.y + vb.h);
        }
      }
    }
    expect(totalEvents).toBe(120);
    expect(seenShlokas.size).toBe(120);
    const maurya = empires.find(e => e.id === 'maurya-empire');
    const secTitles = buildEmpiresArticleSections(maurya, () => {}, empires).map(s => s.title);
    expect(secTitles.some(t => /Chronological Events & Defining Classical Shlokas/i.test(t))).toBe(true);
  });

  it('renders comparative Metrics tab inside AncientEmpiresAtlas', () => {
    render(<AncientEmpiresAtlas initialEmpireId="maurya-empire" />);
    const metricsTab = screen.getByRole('tab', { name: /Metrics/i });
    fireEvent.click(metricsTab);
    expect(screen.getByText(/Peak Territorial Extent Across 10 Imperial Eras/i)).toBeInTheDocument();
  });
});

describe('Indus Valley Atlas: Period Boundaries & ASI Memoirs', () => {
  it('renders period boundary selectors and toggles to Harappan Periods & ASI Memoirs tab', async () => {
    render(<IndusValleyAtlas />);

    // Verify the period horizon buttons are rendered
    expect(screen.getByRole('button', { name: /Early Harappan/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Mature Harappan/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Late Harappan/i })).toBeInTheDocument();

    // Switch to Harappan Periods & ASI Quotes tab
    const periodsTab = screen.getByRole('tab', { name: /Harappan Periods & ASI Quotes/i });
    expect(periodsTab).toBeInTheDocument();
    fireEvent.click(periodsTab);

    // Verify Archaeological Trajectory and Quoted ASI Memoirs are rendered
    expect(screen.getByText(/Archaeological Trajectory & Urban Morphology/i)).toBeInTheDocument();
    expect(screen.getByText(/Quoted Primary Excavation Memoirs/i)).toBeInTheDocument();

    // Verify chronological horizons are populated with era names (not empty colons)
    expect(screen.getByText(/Urban Revolution & Grid-Iron Planning/i)).toBeInTheDocument();

    // Verify quoted Director-General Sir John Marshall memoir or ASI memoir
    expect(screen.getByText(/Sir John Marshall/i)).toBeInTheDocument();
  });

  it('renders IVC article sections with populated stratigraphic phases and no empty colons', () => {
    const sections = buildIvcArticleSections(sitesData);
    expect(sections.length).toBe(5);

    const firstSectionContent = sections[0].content;
    render(firstSectionContent);

    // Verify badge and extent
    expect(screen.getByText(/REGIONAL POLITIES & RAVI\/KOT DIJI PHASES/i)).toBeInTheDocument();
    expect(screen.getByText(/~500,000 km²/i)).toBeInTheDocument();

    // Verify stratigraphic phase text is fully populated without empty colons
    expect(screen.getByText(/Hakra Ware & Early Pastoral-Agricultural Settlements/i)).toBeInTheDocument();
    expect(screen.queryByText(/^:$/)).not.toBeInTheDocument();
  });

  it('renders IVC quick site jump rail, resolved trade routes, basin charts tab and river toggles', () => {
    const { container } = render(<IndusValleyAtlas />);
    expect(screen.getByText(/Quick Site Jump \(49\):/i)).toBeInTheDocument();
    expect(container.querySelectorAll('.indus-routes path').length).toBe(3);
    const showAllBtn = screen.getByRole('button', { name: /\+ Show All 49/i });
    fireEvent.click(showAllBtn);
    expect(screen.getByRole('button', { name: /Show Compact ↑/i })).toBeInTheDocument();
    const riversBtn = screen.getByRole('button', { name: /Paleo-Rivers: On/i });
    fireEvent.click(riversBtn);
    expect(screen.getByRole('button', { name: /Paleo-Rivers: Off/i })).toBeInTheDocument();
    const dholaviraJump = screen.getByRole('button', { name: /★ Dholavira/i });
    fireEvent.click(dholaviraJump);
    expect(screen.getByRole('tab', { name: /Excavation Site \(Dholavira\)/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Pan-Indus & Gulf/i })).not.toHaveClass('active');
    fireEvent.click(screen.getByRole('tab', { name: /Basin Charts/i }));
    expect(screen.getByText(/Top Excavated Urban Footprints/i)).toBeInTheDocument();
  });

  it('explains when either atlas cannot load its geographic basemap', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({ ok: false, status: 404 });

    render(
      <>
        <IndusValleyAtlas />
        <AncientEmpiresAtlas initialEmpireId="maurya-empire" />
      </>
    );

    expect(await screen.findByText(/Site pins and historical overlays remain available/i)).toBeInTheDocument();
    expect(await screen.findByText(/Historical boundaries and map markers remain available/i)).toBeInTheDocument();
  });

  it('keeps the period filter applied during search and selects a visible site', () => {
    const { container } = render(<IndusValleyAtlas />);
    const matureSites = sitesData.sites.filter(site => !site.period_era || site.period_era === 'mature');
    const earlySite = sitesData.sites.find(site => site.period_era === 'early');

    fireEvent.click(screen.getByRole('button', { name: /Mature Harappan/i }));

    expect(container.querySelectorAll('.indus-site-pin')).toHaveLength(matureSites.length);
    expect(screen.getByRole('tab', { name: new RegExp(`Excavation Site \\(${matureSites[0].name}\\)`, 'i') })).toBeInTheDocument();

    fireEvent.change(screen.getByRole('searchbox', { name: /Search excavation sites/i }), { target: { value: earlySite.name } });

    expect(container.querySelectorAll('.indus-site-pin')).toHaveLength(0);
    expect(screen.getByText(/Showing 0 of 49 Excavations/i)).toBeInTheDocument();
  });

  it('restores pin clicks after panning the Indus map', () => {
    const { container } = render(<IndusValleyAtlas />);
    const svg = container.querySelector('.indus-svg');
    const pin = container.querySelector('.indus-site-pin:not(.selected)');
    const initialTab = screen.getByRole('tab', { name: /Excavation Site \(/i }).textContent;

    fireEvent.pointerDown(svg, { button: 0, clientX: 10, clientY: 10 });
    fireEvent.pointerMove(svg, { clientX: 30, clientY: 30 });
    fireEvent.pointerUp(svg);
    fireEvent.pointerDown(pin, { button: 0, clientX: 30, clientY: 30 });
    fireEvent.pointerUp(pin);
    fireEvent.click(pin);

    expect(screen.getByRole('tab', { name: /Excavation Site \(/i }).textContent).not.toBe(initialTab);
  });
});
