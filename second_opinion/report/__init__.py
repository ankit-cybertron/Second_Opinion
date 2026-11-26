"""
Report generation modules for Second Opinion.
"""

from second_opinion.report.html_reporter import format_html_report
from second_opinion.report.json_reporter import format_json_report
from second_opinion.report.markdown_reporter import (
    format_cli_card,
    format_markdown_report,
)

__all__ = [
    "format_cli_card",
    "format_html_report",
    "format_json_report",
    "format_markdown_report",
]
