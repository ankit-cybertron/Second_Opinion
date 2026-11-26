"""
Markdown reporter for Second Opinion.
Formats terminal outputs, PR comments, and GitHub Actions step summaries.
"""

from __future__ import annotations
from typing import Dict, Any
from second_opinion.verdict import VerdictResult, VerdictStatus


def format_markdown_report(result: VerdictResult) -> str:
    """Renders a comprehensive markdown report for PR comments and CI summaries."""
    status_emoji = {
        VerdictStatus.SHIP: "🟢",
        VerdictStatus.HOLD: "🟡",
        VerdictStatus.DONT_SHIP: "🔴",
        VerdictStatus.INSUFFICIENT_DATA: "⚪",
        VerdictStatus.ERROR: "💥",
    }.get(result.verdict, "❓")

    lines = []
    lines.append(f"## {status_emoji} Second Opinion: **{result.verdict.value}** (Exit Code {result.exit_code})")
    lines.append(f"**Experiment:** `{result.feature_name}` | **Environment:** `{result.environment_key}` | **Data Hash:** `{result.data_hash[:12]}`")
    lines.append("")

    # Flagsmith comparison table
    if result.flagsmith_comparison:
        fc = result.flagsmith_comparison
        lift_str = f"{fc.get('flagsmith_lift', 0.0) * 100:+.1f}%"
        win_str = f"{fc.get('flagsmith_chance_to_win', 0.0) * 100:.1f}%"
        loss_str = f"{fc.get('second_opinion_expected_loss', 0.0):.4f}"
        pval_str = f"{fc.get('second_opinion_frequentist_p', 1.0):.4f}"

        lines.append("### ⚖️ Flagsmith vs Second Opinion Cross-Check")
        lines.append("| Perspective | Status | Chance to Win | Observed Lift | Expected Loss | Frequentist p |")
        lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        lines.append(f"| **Flagsmith Dashboard** | {fc.get('flagsmith_dashboard_status', 'N/A')} | {win_str} | {lift_str} | *Deferred* | *Deferred* |")
        lines.append(f"| **Second Opinion Engine** | **{result.verdict.value}** | {win_str} | {lift_str} | {loss_str} | {pval_str} |")
        lines.append("")

    # Reasons
    lines.append("### 📋 Verdict Reasons")
    severity_icons = {
        "VETO": "🚨 **VETO**",
        "BLOCKER": "⛔ **BLOCKER**",
        "WARNING": "⚠️ **WARNING**",
        "INFO": "ℹ️ **INFO**",
        "OK": "✅ **PASS**",
    }
    for r in result.reasons:
        icon = severity_icons.get(r.severity, r.severity)
        lines.append(f"- {icon} `[{r.check_id}]`: {r.message}")
    lines.append("")

    # Detailed Checks Table
    lines.append("### 🔍 Seven Checks Evaluation")
    lines.append("| ID | Check | Status | Severity | Details |")
    lines.append("| :--- | :--- | :--- | :--- | :--- |")
    for c in result.checks:
        c_icon = "✅" if c.status == "PASS" else ("🚨" if c.status in ("VETO", "BLOCKER") else ("⚠️" if c.status == "WARNING" else "ℹ️"))
        lines.append(f"| `{c.check_id}` | **{c.name}** | {c_icon} {c.status} | {c.severity} | {c.message} |")
    lines.append("")

    lines.append("---")
    lines.append("*Second Opinion: Read-only Trust Layer for Flagsmith Experimentation*")
    return "\n".join(lines)


def format_cli_card(result: VerdictResult, total_identities: int = 0) -> str:
    """Formats the concise terminal verdict card."""
    lines = []
    lines.append(f"\033[1m{result.feature_name}\033[0m   environment: \033[36m{result.environment_key}\033[0m   {total_identities:,} identities")

    if result.flagsmith_comparison:
        fc = result.flagsmith_comparison
        lift_str = f"{fc.get('flagsmith_lift', 0.0) * 100:+.1f}%"
        win_str = f"{fc.get('flagsmith_chance_to_win', 0.0) * 100:.1f}%"
        status_raw = fc.get('flagsmith_dashboard_status', 'Winning')
        color = "\033[32m" if "win" in status_raw.lower() else "\033[33m"
        lines.append(f"Flagsmith:        {color}{status_raw}\033[0m, {win_str} chance to win, {lift_str} lift")

    v_color = {
        VerdictStatus.SHIP: "\033[1;32m",       # Bright Green
        VerdictStatus.HOLD: "\033[1;33m",       # Bright Yellow
        VerdictStatus.DONT_SHIP: "\033[1;31m",  # Bright Red
        VerdictStatus.INSUFFICIENT_DATA: "\033[1;37m",
        VerdictStatus.ERROR: "\033[1;35m",
    }.get(result.verdict, "\033[0m")

    lines.append(f"Second Opinion:   {v_color}{result.verdict.value}\033[0m (Exit {result.exit_code})")
    lines.append("")

    for r in result.reasons:
        if r.severity in ("VETO", "BLOCKER"):
            prefix = "\033[1;31m  VETO \033[0m"
        elif r.severity == "WARNING":
            prefix = "\033[1;33m  WARN \033[0m"
        elif r.severity == "OK":
            prefix = "\033[32m  ok   \033[0m"
        else:
            prefix = "\033[34m  info \033[0m"
        lines.append(f"{prefix} {r.message}")

    return "\n".join(lines)
