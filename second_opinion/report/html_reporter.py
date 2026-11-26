"""
HTML Reporter for Second Opinion.
Renders a self-contained, interactive-looking HTML report with inline SVG charts.
"""

from __future__ import annotations
import html
from typing import Dict, Any, List
from second_opinion.verdict import VerdictResult, VerdictStatus


def generate_svg_segment_chart(evidence_c4: Dict[str, Any]) -> str:
    """Generates an inline SVG forest plot / interval chart for segment lifts."""
    subgroups = evidence_c4.get("subgroups", {})
    if not subgroups:
        return ""

    entries = list(subgroups.items())
    row_height = 40
    height = max(180, len(entries) * row_height + 80)
    width = 640
    margin_left = 180
    plot_width = 400
    center_x = margin_left + plot_width / 2

    svg_parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" xmlns="http://www.w3.org/2000/svg" style="background:#0f172a; border-radius:8px; font-family:system-ui,sans-serif;">',
        f'<line x1="{center_x}" y1="30" x2="{center_x}" y2="{height-30}" stroke="#475569" stroke-width="2" stroke-dasharray="4"/>',
        f'<text x="{center_x}" y="22" fill="#94a3b8" font-size="11" text-anchor="middle">0% Lift (Null)</text>',
        f'<text x="{margin_left}" y="22" fill="#ef4444" font-size="11" text-anchor="middle">-50%</text>',
        f'<text x="{margin_left+plot_width}" y="22" fill="#22c55e" font-size="11" text-anchor="middle">+50%</text>',
    ]

    scale = plot_width  # -50% to +50% mapped to full plot width

    for idx, (name, data) in enumerate(entries):
        y = 55 + idx * row_height
        lift = data.get("relative_lift", 0.0)
        ci = data.get("ci_95", (lift - 0.05, lift + 0.05))
        is_harm = lift < 0 and ci[1] < 0

        # Map lift to X coord (-0.5 to +0.5)
        def map_x(val: float) -> float:
            clamped = max(-0.5, min(0.5, val))
            return center_x + clamped * scale

        x_pt = map_x(lift)
        x_lo = map_x(ci[0])
        x_hi = map_x(ci[1])

        color = "#ef4444" if is_harm else ("#22c55e" if lift > 0 else "#94a3b8")

        # Label
        clean_name = html.escape(name)
        svg_parts.append(f'<text x="{margin_left-15}" y="{y+4}" fill="#f8fafc" font-size="12" font-weight="500" text-anchor="end">{clean_name}</text>')
        # CI line
        svg_parts.append(f'<line x1="{x_lo}" y1="{y}" x2="{x_hi}" y2="{y}" stroke="{color}" stroke-width="2"/>')
        svg_parts.append(f'<line x1="{x_lo}" y1="{y-5}" x2="{x_lo}" y2="{y+5}" stroke="{color}" stroke-width="2"/>')
        svg_parts.append(f'<line x1="{x_hi}" y1="{y-5}" x2="{x_hi}" y2="{y+5}" stroke="{color}" stroke-width="2"/>')
        # Point
        svg_parts.append(f'<circle cx="{x_pt}" cy="{y}" r="5" fill="{color}"/>')
        # Value text
        svg_parts.append(f'<text x="{x_hi+8}" y="{y+4}" fill="{color}" font-size="11">{lift*100:+.1f}%</text>')

    svg_parts.append('</svg>')
    return "".join(svg_parts)


def format_html_report(result: VerdictResult) -> str:
    """Renders a complete, stand-alone HTML report with responsive dark-mode styling."""
    verdict_colors = {
        VerdictStatus.SHIP: {"bg": "#14532d", "border": "#22c55e", "text": "#86efac", "badge": "bg-green"},
        VerdictStatus.HOLD: {"bg": "#713f12", "border": "#eab308", "text": "#fde047", "badge": "bg-yellow"},
        VerdictStatus.DONT_SHIP: {"bg": "#7f1d1d", "border": "#ef4444", "text": "#fca5a5", "badge": "bg-red"},
        VerdictStatus.INSUFFICIENT_DATA: {"bg": "#1e293b", "border": "#64748b", "text": "#cbd5e1", "badge": "bg-gray"},
    }.get(result.verdict, {"bg": "#1e293b", "border": "#64748b", "text": "#cbd5e1", "badge": "bg-gray"})

    c4 = next((c for c in result.checks if c.check_id == "C4"), None)
    c4_svg = generate_svg_segment_chart(c4.evidence) if c4 else ""

    fc = result.flagsmith_comparison or {}
    fs_status = fc.get("flagsmith_dashboard_status", "N/A")
    fs_lift = f"{fc.get('flagsmith_lift', 0.0)*100:+.1f}%" if "flagsmith_lift" in fc else "N/A"
    fs_win = f"{fc.get('flagsmith_chance_to_win', 0.0)*100:.1f}%" if "flagsmith_chance_to_win" in fc else "N/A"

    reasons_html = []
    for r in result.reasons:
        sev_color = {
            "VETO": "#ef4444",
            "BLOCKER": "#ef4444",
            "WARNING": "#eab308",
            "INFO": "#38bdf8",
            "OK": "#22c55e",
        }.get(r.severity, "#94a3b8")
        reasons_html.append(
            f'<li style="margin-bottom:8px; display:flex; gap:10px; align-items:flex-start;">'
            f'<span style="background:{sev_color}22; color:{sev_color}; border:1px solid {sev_color}; padding:2px 8px; border-radius:4px; font-weight:700; font-size:11px;">{html.escape(r.severity)} [{html.escape(r.check_id)}]</span>'
            f'<span style="color:#e2e8f0; font-size:14px;">{html.escape(r.message)}</span>'
            f'</li>'
        )

    checks_html = []
    for c in result.checks:
        c_color = {
            "PASS": "#22c55e",
            "WARNING": "#eab308",
            "VETO": "#ef4444",
            "BLOCKER": "#ef4444",
            "HOLD": "#eab308",
            "SKIPPED": "#94a3b8",
        }.get(c.status, "#94a3b8")
        checks_html.append(
            f'<div style="background:#1e293b; border-left:4px solid {c_color}; border-radius:6px; padding:16px; margin-bottom:12px;">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">'
            f'<div style="font-weight:600; font-size:15px; color:#f8fafc;"><span style="color:#94a3b8; margin-right:8px;">{c.check_id}</span>{html.escape(c.name)}</div>'
            f'<span style="background:{c_color}22; color:{c_color}; border:1px solid {c_color}; padding:2px 10px; border-radius:12px; font-size:12px; font-weight:700;">{c.status}</span>'
            f'</div>'
            f'<div style="color:#cbd5e1; font-size:13px; line-height:1.5;">{html.escape(c.message)}</div>'
            f'</div>'
        )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Second Opinion: {html.escape(result.feature_name)}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: #0b0f19;
      color: #f1f5f9;
      margin: 0;
      padding: 30px 20px;
      display: flex;
      justify-content: center;
    }}
    .container {{
      max-width: 900px;
      width: 100%;
    }}
    .hero-banner {{
      background: {verdict_colors['bg']};
      border: 2px solid {verdict_colors['border']};
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 24px;
      box-shadow: 0 10px 25px rgba(0,0,0,0.5);
    }}
    .card {{
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 10px;
      padding: 20px;
      margin-bottom: 24px;
    }}
    .comparison-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 24px;
    }}
    .comp-box {{
      background: #1e293b;
      border-radius: 8px;
      padding: 16px;
      border: 1px solid #334155;
    }}
    h1, h2, h3 {{ margin-top: 0; }}
    ul {{ padding-left: 0; list-style: none; margin: 0; }}
    .footer {{
      color: #64748b;
      font-size: 12px;
      text-align: center;
      margin-top: 40px;
      border-top: 1px solid #1e293b;
      padding-top: 20px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
      <div style="font-size:20px; font-weight:700; color:#38bdf8; display:flex; align-items:center; gap:8px;">
        🛡️ Second Opinion
      </div>
      <div style="color:#94a3b8; font-size:13px;">Toggle Wars Track 03 Project</div>
    </div>

    <!-- Hero Verdict Banner -->
    <div class="hero-banner">
      <div style="font-size:12px; text-transform:uppercase; letter-spacing:1px; color:#cbd5e1; margin-bottom:4px;">
        Experiment Verdict • Exit Code {result.exit_code}
      </div>
      <div style="font-size:36px; font-weight:800; color:{verdict_colors['text']}; margin-bottom:8px;">
        {result.verdict.value}
      </div>
      <div style="color:#e2e8f0; font-size:15px;">
        Feature: <code>{html.escape(result.feature_name)}</code> &nbsp;|&nbsp;
        Environment: <code>{html.escape(result.environment_key)}</code>
      </div>
    </div>

    <!-- Comparison Grid -->
    <div class="comparison-grid">
      <div class="comp-box">
        <div style="font-size:12px; color:#94a3b8; text-transform:uppercase; font-weight:700; margin-bottom:8px;">
          🚩 Flagsmith Dashboard View
        </div>
        <div style="font-size:20px; font-weight:700; color:#38bdf8; margin-bottom:6px;">{fs_status}</div>
        <div style="font-size:13px; color:#cbd5e1;">Chance to Win: <strong>{fs_win}</strong></div>
        <div style="font-size:13px; color:#cbd5e1;">Reported Lift: <strong>{fs_lift}</strong></div>
        <div style="font-size:11px; color:#94a3b8; margin-top:8px;">*Expected loss & frequentist engine deferred</div>
      </div>
      <div class="comp-box" style="border-color:{verdict_colors['border']};">
        <div style="font-size:12px; color:#94a3b8; text-transform:uppercase; font-weight:700; margin-bottom:8px;">
          🛡️ Second Opinion Trust Layer
        </div>
        <div style="font-size:20px; font-weight:700; color:{verdict_colors['text']}; margin-bottom:6px;">
          {result.verdict.value}
        </div>
        <div style="font-size:13px; color:#cbd5e1;">Expected Loss: <strong>{fc.get('second_opinion_expected_loss', 0.0):.5f}</strong></div>
        <div style="font-size:13px; color:#cbd5e1;">Frequentist p: <strong>{fc.get('second_opinion_frequentist_p', 1.0):.4f}</strong></div>
        <div style="font-size:11px; color:#94a3b8; margin-top:8px;">*Enforces guardrail vetoes, novelty decay, segment harm & lint</div>
      </div>
    </div>

    <!-- Reasons -->
    <div class="card">
      <h3 style="color:#f8fafc; font-size:16px; margin-bottom:14px;">Decision Reasons & Findings</h3>
      <ul>
        {''.join(reasons_html)}
      </ul>
    </div>

    <!-- Subgroup SVG Forest Plot if available -->
    {f'''<div class="card">
      <h3 style="color:#f8fafc; font-size:16px; margin-bottom:12px;">Subgroup & Segment Lift (95% CI)</h3>
      {c4_svg}
    </div>''' if c4_svg else ''}

    <!-- Seven Checks -->
    <div class="card">
      <h3 style="color:#f8fafc; font-size:16px; margin-bottom:14px;">Comprehensive Seven Checks Review</h3>
      {''.join(checks_html)}
    </div>

    <div class="footer">
      Data Hash: <code>{html.escape(result.data_hash)}</code> &nbsp;|&nbsp; Second Opinion v0.1.0 • Built on Open Source Flagsmith
    </div>
  </div>
</body>
</html>
"""
    return html_content
