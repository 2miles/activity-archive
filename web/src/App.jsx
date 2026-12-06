import { useEffect, useState } from 'react';

const FEATURED_PATHS = [
  'reports/activity_log.html',
  'reports/running_volume.html',
  'heatmaps/running_distance_grid.html',
  'heatmaps/map.html',
  'reports/personal_bests.html',
];

const TEXT_EXPORTS = [
  { path: 'activities.csv', label: 'Activities', format: 'CSV' },
  { path: 'reports/activity_log.txt', label: 'Activity Log', format: 'TXT' },
  { path: 'reports/runs_log.txt', label: 'Runs Log', format: 'TXT' },
  { path: 'reports/runs_log.md', label: 'Runs Log', format: 'Markdown' },
];

const FEATURED_LABELS = {
  'reports/runs_log.html': 'Running Log',
  'reports/running_volume.html': 'Graphs',
  'heatmaps/running_distance_grid.html': 'Grids',
  'reports/activity_log.html': 'Logs',
  'heatmaps/map.html': 'Heatmaps',
  'reports/personal_bests.html': 'Personal Bests',
};

const REPORT_TITLES = {
  'heatmaps/map.html': 'Activity Heatmaps',
  'heatmaps/running_distance_grid.html': 'Activity Grids',
  'reports/activity_log.html': 'Activity Logs',
  'reports/running_volume.html': 'Activity Graphs',
};

const HIDDEN_OUTPUT_PREFIXES = ['activity-details/', 'maps/', 'thumbnails/'];
const HIDDEN_OUTPUT_FILES = new Set(['README.md', '.DS_Store', 'reports/runs_log.html']);
const HIDDEN_OUTPUT_SEGMENTS = new Set(['@synoresource', '@eadir']);

function formatDateTime(value) {
  if (!value) {
    return 'Never';
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date);
}

function sortArtifacts(artifacts) {
  return [...artifacts].sort((a, b) => a.label.localeCompare(b.label));
}

async function copyText(text) {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return;
    } catch (error) {
      // Fall through for browsers that expose Clipboard API on an insecure URL.
    }
  }

  const textarea = document.createElement('textarea');
  textarea.value = text;
  textarea.setAttribute('readonly', '');
  textarea.style.position = 'fixed';
  textarea.style.opacity = '0';
  document.body.appendChild(textarea);
  textarea.select();
  const copied = document.execCommand('copy');
  textarea.remove();
  if (!copied) {
    throw new Error('Clipboard unavailable');
  }
}

function buildFeaturedArtifacts(artifacts) {
  const visibleArtifacts = artifacts.filter(
    (artifact) =>
      !HIDDEN_OUTPUT_FILES.has(artifact.path) &&
      !artifact.path
        .split('/')
        .some(
          (segment) =>
            segment.startsWith('@') ||
            HIDDEN_OUTPUT_SEGMENTS.has(segment.toLowerCase()),
        ) &&
      !HIDDEN_OUTPUT_PREFIXES.some((prefix) => artifact.path.startsWith(prefix)),
  );
  const byPath = new Map(
    visibleArtifacts.map((artifact) => [artifact.path, artifact]),
  );
  const featured = FEATURED_PATHS.map((path) => {
    const artifact = byPath.get(path);
    if (!artifact) {
      return null;
    }
    return {
      ...artifact,
      label: FEATURED_LABELS[path] || artifact.label,
    };
  }).filter(Boolean);
  const featuredPaths = new Set(featured.map((artifact) => artifact.path));
  const exportPaths = new Set(TEXT_EXPORTS.map((item) => item.path));
  const exports = TEXT_EXPORTS.map((item) => {
    const artifact = byPath.get(item.path);
    return artifact ? { ...artifact, ...item } : null;
  }).filter(Boolean);
  const remaining = visibleArtifacts.filter(
    (artifact) =>
      !featuredPaths.has(artifact.path) && !exportPaths.has(artifact.path),
  );
  return { featured, exports, remaining };
}

const ActivityLogPreview = () => {
  const rows = [
    [29, 'var(--activity-walk)'],
    [42, 'var(--activity-run)'],
    [55, 'var(--activity-ride)'],
    [68, 'var(--activity-hike)'],
  ];

  return (
    <svg className="artifact-preview" viewBox="0 0 132 84" aria-hidden="true">
      <line x1="10" y1="12" x2="122" y2="12" stroke="var(--accent)" strokeWidth="1" />
      <rect x="10" y="19" width="9" height="2" rx="1" fill="var(--label)" />
      <rect x="42" y="19" width="9" height="2" rx="1" fill="var(--label)" />
      <rect x="82" y="19" width="10" height="2" rx="1" fill="var(--label)" />
      <rect x="109" y="19" width="11" height="2" rx="1" fill="var(--label)" />
      {rows.map(([y, typeColor], index) => (
        <g key={y}>
          <line x1="10" y1={y + 5} x2="122" y2={y + 5} stroke="var(--line)" strokeWidth="1" />
          <rect x="10" y={y} width={14 + index * 2} height="2.5" rx="1" fill="var(--text)" />
          <rect x="42" y={y} width="17" height="2.5" rx="1" fill={typeColor} />
          <rect x="83" y={y} width="8" height="2.5" rx="1" fill="var(--text)" />
          <rect x="108" y={y} width="12" height="2.5" rx="1" fill="var(--text)" />
        </g>
      ))}
    </svg>
  );
};

const CalendarPreview = () => {
  const fills = [
    'var(--level-0)',
    'var(--level-1)',
    'var(--level-2)',
    'var(--level-3)',
    'var(--level-4)',
    'var(--level-5)',
  ];

  return (
    <svg className="artifact-preview" viewBox="0 0 132 84" aria-hidden="true">
      {Array.from({ length: 7 }).map((_, row) =>
        Array.from({ length: 12 }).map((__, col) => {
          const value = (row * 3 + col * 5 + (col > 7 ? 2 : 0)) % fills.length;
          return (
            <rect
              key={`${row}-${col}`}
              x={12 + col * 9}
              y={10 + row * 9}
              width="6"
              height="6"
              rx="1.5"
              fill={fills[value]}
            />
          );
        }),
      )}
    </svg>
  );
};

const VolumePreview = () => {
  const bars = [10, 24, 15, 36, 20, 46, 27, 55, 32, 49, 23, 52, 39, 28];

  return (
    <svg className="artifact-preview" viewBox="0 0 132 84" aria-hidden="true">
      <defs>
        <linearGradient id="volume-preview-gradient" x1="0" y1="74" x2="0" y2="16" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="var(--level-1)" />
          <stop offset="50%" stopColor="var(--level-3)" />
          <stop offset="100%" stopColor="var(--level-5)" />
        </linearGradient>
      </defs>
      <line x1="10" y1="12" x2="122" y2="12" stroke="var(--accent)" strokeWidth="1" />
      {[22, 39, 56, 74].map((y) => (
        <line key={y} x1="14" y1={y} x2="122" y2={y} stroke="var(--chart-grid-line)" strokeWidth="1" />
      ))}
      {[41, 68, 95].map((x) => (
        <line key={x} x1={x} y1="16" x2={x} y2="74" stroke="var(--chart-month-line)" strokeWidth="1" opacity="0.82" />
      ))}
      {bars.map((height, index) => (
        <rect
          key={index}
          x={16 + index * 7.4}
          y={74 - height}
          width="3"
          height={height}
          fill="url(#volume-preview-gradient)"
        />
      ))}
    </svg>
  );
};

const RoutesPreview = ({ variant = 'original' }) => {
  const routes = [
    'M14 24 L38 24 L38 42 L64 42 L64 28 L96 28 L96 57 L120 57',
    'M17 60 L37 60 L37 44 L64 44 L64 61 L88 61 L88 45 L117 45',
    'M25 15 L25 34 L51 34 L51 43 L78 43 L78 33 L111 33',
    'M13 50 L31 50 L31 35 L63 35 L63 17 L93 17 L93 34 L119 34',
    'M52 71 L52 56 L66 56 L66 41 L96 41 L96 20',
    'M21 43 L48 43 L48 31 L65 31 L65 43 L101 43 L101 62',
    'M32 66 L32 52 L63 52 L63 43 L87 43 L87 25',
    'M37 44 L64 44 L64 43 L92 43',
    'M39 42 L64 42 L64 44 L94 44',
    'M35 45 L63 45 L63 42 L90 42',
  ];
  const isGlow = variant === 'glow';

  return (
    <svg className="artifact-preview route-preview" viewBox="0 0 132 84" aria-hidden="true">
      {routes.map((route) =>
        isGlow ? (
          <g key={route}>
            <path d={route} fill="none" stroke="var(--map-halo-dark)" strokeWidth="6" strokeLinecap="round" opacity="0.1" />
            <path d={route} fill="none" stroke="var(--map-run)" strokeWidth="1.5" strokeLinecap="round" opacity="0.66" />
          </g>
        ) : (
          <path key={route} d={route} fill="none" stroke="var(--map-run)" strokeWidth="1.5" strokeLinecap="round" opacity="1" />
        ),
      )}
    </svg>
  );
};

const TextExportsPreview = () => {
  return (
    <svg className="artifact-preview" viewBox="0 0 132 84" aria-hidden="true">
      <path d="M37 17h48l12 12v40H37z" fill="none" stroke="var(--chart-axis)" strokeWidth="1.5" />
      <path d="M85 17v12h12" fill="none" stroke="var(--chart-axis)" strokeWidth="1.5" />
      <rect x="47" y="37" width="38" height="3" rx="1.5" fill="var(--text)" />
      <rect x="47" y="47" width="30" height="3" rx="1.5" fill="var(--label)" />
      <rect x="47" y="57" width="35" height="3" rx="1.5" fill="var(--label)" />
    </svg>
  );
};

const TrophyPreview = () => (
  <svg className="artifact-preview" viewBox="0 0 132 84" aria-hidden="true">
    <path
      d="M48 27H36v5c0 11 7 17 17 17m31-22h12v5c0 11-7 17-17 17M66 56v11m-15 0h30"
      fill="none"
      stroke="var(--accent)"
      strokeWidth="3"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <path d="M48 20h36v16c0 11-8 20-18 20s-18-9-18-20z" fill="var(--accent)" />
    <path d="m66 26 2.5 5.5 6 .7-4.5 4 1.3 6-5.3-3-5.3 3 1.3-6-4.5-4 6-.7z" fill="var(--panel)" />
  </svg>
);

const ArtifactPreview = ({ path }) => {
  if (path === 'reports/running_volume.html') {
    return <VolumePreview />;
  }
  if (path === 'reports/activity_log.html') {
    return <ActivityLogPreview />;
  }
  if (path === 'heatmaps/running_distance_grid.html') {
    return <CalendarPreview />;
  }
  if (path === 'heatmaps/map.html') {
    return <RoutesPreview variant="glow" />;
  }

  if (path === 'reports/personal_bests.html') {
    return <TrophyPreview />;
  }

  return null;
};

function ReportIndexLink({ artifact }) {
  return (
    <a className="report-index-row" href={reportHref(artifact)}>
      <span>{artifact.label}</span>
      <ArtifactPreview path={artifact.path} />
    </a>
  );
}

function reportHref(artifact) {
  return `/?${new URLSearchParams({ report: artifact.path })}`;
}

function hideEmbeddedReportTitle(event) {
  const report = event.currentTarget.contentDocument;
  const heading = report?.querySelector('main > header > h1');
  if (heading) {
    const header = heading.parentElement;
    const titleOnly = header.childElementCount === 1;
    (titleOnly ? header : heading).hidden = true;
  }
}

function ReportView({ path }) {
  const [reportDocument, setReportDocument] = useState(null);
  const [activityPrefix, setActivityPrefix] = useState('');
  const [showScrollToTop, setShowScrollToTop] = useState(false);

  useEffect(() => {
    const filter = reportDocument?.getElementById('activity-filter');
    function updateTitle() {
      setActivityPrefix(filter?.selectedOptions[0]?.dataset.titlePrefix || '');
    }

    updateTitle();
    filter?.addEventListener('change', updateTitle);
    return () => filter?.removeEventListener('change', updateTitle);
  }, [reportDocument]);

  useEffect(() => {
    const reportWindow = reportDocument?.defaultView;
    if (!reportWindow) {
      setShowScrollToTop(false);
      return;
    }

    function updateScrollButton() {
      setShowScrollToTop(reportWindow.scrollY >= reportWindow.innerHeight);
    }

    updateScrollButton();
    reportWindow.addEventListener('scroll', updateScrollButton, { passive: true });
    reportWindow.addEventListener('resize', updateScrollButton);
    return () => {
      reportWindow.removeEventListener('scroll', updateScrollButton);
      reportWindow.removeEventListener('resize', updateScrollButton);
    };
  }, [reportDocument]);

  function scrollToTop() {
    const reportWindow = reportDocument.defaultView;
    const reduceMotion = reportWindow.matchMedia('(prefers-reduced-motion: reduce)').matches;
    reportWindow.scrollTo({ top: 0, behavior: reduceMotion ? 'instant' : 'smooth' });
  }

  const hasEmbeddedTitle = Object.hasOwn(FEATURED_LABELS, path) && path !== 'heatmaps/map.html';
  const segments = path.split('/');
  const filename = segments.at(-1);
  const isReport =
    /\.html?$/i.test(filename) &&
    segments.every((segment) => segment && segment !== '.' && segment !== '..');
  const baseTitle = REPORT_TITLES[path] || FEATURED_LABELS[path] ||
    filename.replace(/\.html?$/i, '').replace(/[_-]/g, ' ');
  const title = activityPrefix ? baseTitle.replace(/^Activity /, `${activityPrefix} `) : baseTitle;
  const titleBreak = title.lastIndexOf(' ');

  return (
    <main className="report-view">
      <div className="report-bar">
        <nav className="report-nav" aria-label="Report navigation">
          <a href="/" aria-label="Back to dashboard" title="Back to dashboard">
            <svg className="report-nav-icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="m3 10 9-7 9 7M5 9v11h5v-6h4v6h5V9" />
            </svg>
          </a>
          {isReport && (
            <h1 className="report-title">
              {titleBreak < 0 ? title : <>{title.slice(0, titleBreak)} <em>{title.slice(titleBreak + 1)}</em></>}
            </h1>
          )}
          {showScrollToTop && (
            <button className="scroll-to-top" type="button" onClick={scrollToTop}
              aria-label="Scroll to top" title="Scroll to top">
              <svg className="report-nav-icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M12 19V5m-6 6 6-6 6 6" />
              </svg>
            </button>
          )}
        </nav>
      </div>
      {isReport ? (
        <iframe
          className="report-frame"
          title={title}
          src={`/derived/${segments.map(encodeURIComponent).join('/')}${hasEmbeddedTitle ? '#embedded' : ''}`}
          onLoad={(event) => {
            if (hasEmbeddedTitle) hideEmbeddedReportTitle(event);
            setReportDocument(event.currentTarget.contentDocument);
          }}
        />
      ) : <p>Report unavailable.</p>}
    </main>
  );
}

const TextExportsToggle = ({ expanded, onToggle }) => (
  <button
    className="report-index-row text-exports-toggle"
    type="button"
    aria-expanded={expanded}
    aria-controls="text-exports-panel"
    onClick={onToggle}
  >
    <span>Exports</span>
    <span className="text-exports-indicator" aria-hidden="true">
      <TextExportsPreview />
      <svg className="report-index-icon" viewBox="0 0 24 24">
        <path d="m6 9 6 6 6-6" />
      </svg>
    </span>
  </button>
);

const TextExportsPanel = ({ artifacts, copyStatus, onCopy }) => (
  <div className="text-exports-panel" id="text-exports-panel">
    {artifacts.map((artifact) => (
      <div className="text-export-row" key={artifact.path}>
        <div>
          <strong>{artifact.label}</strong>
          <span>{artifact.format}</span>
        </div>
        <div className="text-export-actions">
          <button type="button" onClick={() => onCopy(artifact)}>
            {copyStatus[artifact.path] || 'Copy'}
          </button>
          <a href={artifact.url} target="_blank" rel="noreferrer">Open</a>
        </div>
      </div>
    ))}
  </div>
);

const Dashboard = () => {
  const [health, setHealth] = useState('loading');
  const [syncStatus, setSyncStatus] = useState(null);
  const [artifacts, setArtifacts] = useState([]);
  const [syncMessage, setSyncMessage] = useState('');
  const [syncSubmitting, setSyncSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [exportsOpen, setExportsOpen] = useState(false);
  const [copyStatus, setCopyStatus] = useState({});

  useEffect(() => {
    let cancelled = false;

    async function loadDashboard() {
      try {
        const [healthResponse, statusResponse, artifactsResponse] =
          await Promise.all([
            fetch('/api/health'),
            fetch('/api/sync/status'),
            fetch('/api/artifacts'),
          ]);

        if (!healthResponse.ok || !statusResponse.ok || !artifactsResponse.ok) {
          throw new Error('Backend request failed');
        }

        const [healthJson, statusJson, artifactsJson] = await Promise.all([
          healthResponse.json(),
          statusResponse.json(),
          artifactsResponse.json(),
        ]);

        if (cancelled) {
          return;
        }

        setHealth(healthJson.status);
        setSyncStatus(statusJson);
        setArtifacts(sortArtifacts(artifactsJson));
        setErrorMessage('');
      } catch (error) {
        if (!cancelled) {
          setHealth('error');
          setErrorMessage('Could not reach the FastAPI server.');
        }
      }
    }

    loadDashboard();

    const timer = window.setInterval(loadDashboard, 5000);

    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  async function handleSync() {
    setSyncSubmitting(true);
    setSyncMessage('');
    setErrorMessage('');

    try {
      const response = await fetch('/api/sync', {
        method: 'POST',
      });
      const payload = await response.json();

      if (!response.ok) {
        const message = payload?.detail?.message || 'Could not start sync.';
        setSyncMessage(message);
        if (payload?.detail?.status) {
          setSyncStatus(payload.detail.status);
        }
        return;
      }

      setSyncStatus(payload.status);
      setSyncMessage(payload.message);
    } catch (error) {
      setErrorMessage('Sync request failed.');
    } finally {
      setSyncSubmitting(false);
    }
  }

  async function handleCopyExport(artifact) {
    setCopyStatus((current) => ({ ...current, [artifact.path]: 'Copying…' }));
    try {
      const response = await fetch(artifact.url);
      if (!response.ok) {
        throw new Error('Could not load export');
      }
      await copyText(await response.text());
      setCopyStatus((current) => ({ ...current, [artifact.path]: 'Copied' }));
      window.setTimeout(() => {
        setCopyStatus((current) => ({ ...current, [artifact.path]: 'Copy' }));
      }, 1600);
    } catch (error) {
      setCopyStatus((current) => ({ ...current, [artifact.path]: 'Failed' }));
    }
  }

  const { featured, exports, remaining } = buildFeaturedArtifacts(artifacts);
  const syncState = syncStatus?.running ? 'running' : syncStatus?.state;
  const syncStateLabel = syncStatus
    ? syncStatus.running
      ? 'Running'
      : syncStatus.state.charAt(0).toUpperCase() + syncStatus.state.slice(1)
    : 'Loading';

  return (
    <main>
      <header className="dashboard-header">
        <div className="hero-copy">
          <h1>Activity <span>Archive</span></h1>
        </div>
      </header>

      <div className="page-shell">
        <section className="hero-panel">
          <div className="sync-panel">
            <div className="sync-stat">
              <span className="label">Connection</span>
              <strong>{health === 'ok' ? 'Connected' : 'Unavailable'}</strong>
            </div>

            <div className="sync-stat">
              <span className="label">Status</span>
              <strong className={`sync-state ${syncState || ''}`}>
                {syncStateLabel}
              </strong>
            </div>

            <div className="sync-stat">
              <span className="label">Last sync</span>
              <strong>{formatDateTime(syncStatus?.last_success_at)}</strong>
            </div>

            <button
              className="sync-button"
              type="button"
              onClick={handleSync}
              disabled={syncSubmitting || syncStatus?.running || health !== 'ok'}
            >
              {syncSubmitting
                ? 'Starting...'
                : syncStatus?.running
                  ? 'Sync Running'
                  : 'Run Sync'}
            </button>

            {syncMessage ? <p className="notice success">{syncMessage}</p> : null}
            {errorMessage ? <p className="notice error">{errorMessage}</p> : null}
          </div>
        </section>

        <section className="artifact-section" aria-label="Featured outputs">
          <div className="report-index">
            {featured.map((artifact) => (
              <ReportIndexLink key={artifact.path} artifact={artifact} />
            ))}
            <TextExportsToggle
              expanded={exportsOpen}
              onToggle={() => setExportsOpen((open) => !open)}
            />
          </div>
          {exportsOpen ? (
            <TextExportsPanel
              artifacts={exports}
              copyStatus={copyStatus}
              onCopy={handleCopyExport}
            />
          ) : null}
        </section>

        {remaining.length ? (
          <section className="artifact-section" aria-label="Additional outputs">
            <div className="artifact-list">
              {remaining.map((artifact) => (
                <a
                  key={artifact.path}
                  className="artifact-row"
                  href={artifact.kind === 'html' ? reportHref(artifact) : artifact.url}
                  target={artifact.kind === 'html' ? undefined : '_blank'}
                  rel="noreferrer"
                >
                  <span>{artifact.label}</span>
                  <span>{artifact.kind}</span>
                </a>
              ))}
            </div>
          </section>
        ) : null}
      </div>
    </main>
  );
};

function App() {
  const report = new URLSearchParams(window.location.search).get('report');
  return report === null ? <Dashboard /> : <ReportView path={report} />;
}

export default App;
