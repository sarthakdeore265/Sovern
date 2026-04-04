"""
Centralized logging using the `rich` library for beautiful terminal output.
"""

import logging
from rich.logging import RichHandler
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich import box
from utils.config import config

console = Console()


def get_logger(name: str) -> logging.Logger:
    logging.basicConfig(
        level=getattr(logging, config.app.log_level.upper(), logging.INFO),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True, markup=True)],
    )
    return logging.getLogger(name)


def print_agent_message(agent_name: str, message: str, role_color: str = "cyan") -> None:
    console.print(f"  [bold {role_color}][{agent_name}][/bold {role_color}] {message}")


def print_decision_report(report: dict) -> None:
    table = Table(title="📋 Decision Report", box=box.ROUNDED, border_style="bright_blue")
    table.add_column("Field", style="bold cyan", no_wrap=True)
    table.add_column("Value", style="white")

    for key, value in report.items():
        if isinstance(value, list):
            value = "\n".join(f"• {v}" for v in value)
        elif isinstance(value, dict):
            value = "\n".join(f"{k}: {v}" for k, v in value.items())
        table.add_row(key.replace("_", " ").title(), str(value))

    console.print(table)


def print_banner(title: str, subtitle: str = "") -> None:
    text = Text(title, style="bold white")
    console.print(Panel(text, subtitle=subtitle, border_style="bright_cyan", expand=False))


def print_step(step: int, total: int, description: str) -> None:
    console.print(f"  [dim][{step}/{total}][/dim] {description}")
