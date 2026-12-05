"""Shared styles embedded in standalone HTML reports."""

from pathlib import Path

THEME_CSS = Path(__file__).with_suffix(".css").read_text(encoding="utf-8")
DATE_HEADING_SIZE = "clamp(1.5rem, 4vw, 1.875rem)"

EMBEDDED_REPORT_SPACING_CSS = """
  #embedded:target { padding-top: 28px; }
  #embedded:target > :is(.month-section, .chart-panel):first-of-type { margin-top: 0; }
"""

ACTIVITY_ROW_LINK_CSS = """
  tbody tr { position: relative; }
  .activity-detail-link { color: inherit; text-decoration: none; }
  .activity-detail-link::after { content: ""; position: absolute; inset: 0; cursor: pointer; }
  .activity-detail-link:active::after { background: var(--accent-wash); }
  .activity-detail-link:focus-visible { outline: none; }
  .activity-detail-link:focus-visible::after { outline: 2px solid var(--accent); outline-offset: -2px; }
"""

ROUTE_THUMBNAIL_CSS = """
  .map-column { width: 1%; text-align: center; }
  td.map-column { padding-block: 2px; }
  .route-thumbnail { display: block; margin-inline: auto; }
  @media (max-width: 420px) {
    table th, table td { padding-inline: 7px; }
    .route-thumbnail { width: 34px; height: 34px; }
  }
"""
