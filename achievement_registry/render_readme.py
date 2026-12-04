"""Render verified achievements and public metrics into marked README section."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
ACHIEVEMENTS = ROOT / "data" / "achievements.json"
METRICS = ROOT / "data" / "metrics.json"
START = "<!-- ACHIEVEMENTS:START -->"
END = "<!-- ACHIEVEMENTS:END -->"


def escape(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def render(achievements_doc: dict[str, Any], metrics_doc: dict[str, Any]) -> str:
    lines = [START, "### Verified achievements", ""]
    achievements = achievements_doc.get("achievements", [])
    if achievements:
        lines.extend(["| Achievement | Provider | Earned |", "|---|---|---|"])
        for item in achievements:
            label = escape(item.get("name") or item.get("title") or item.get("id") or "Verified achievement")
            url = item.get("verification_url") or item.get("url") or item.get("source_url")
            if url:
                label = f"[{label}]({url})"
            provider = escape(item.get("provider_name") or item.get("source_id") or "")
            earned = escape(item.get("earned_at") or item.get("issued_at") or "")
            lines.append(f"| {label} | {provider} | {earned} |")
    else:
        lines.append("No verified achievements are available yet.")

    metrics = metrics_doc.get("metrics", [])
    if metrics:
        lines.extend(["", "### Public metrics", "", "| Metric | Value | Source |", "|---|---:|---|"])
        for item in metrics:
            name = escape(item.get("name", ""))
            value = escape(item.get("value", ""))
            unit = escape(item.get("unit", ""))
            source = escape(item.get("source_id", ""))
            if unit:
                value = f"{value} {unit}"
            url = item.get("source_url")
            if url:
                source = f"[{source}]({url})"
            lines.append(f"| {name} | {value} | {source} |")
    lines.append(END)
    return "\n".join(lines)


def update_readme(readme: str, section: str) -> str:
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("README.md must contain exactly one ACHIEVEMENTS:START and ACHIEVEMENTS:END marker.")
    before, remainder = readme.split(START, 1)
    _, after = remainder.split(END, 1)
    return before + section + after


def main() -> None:
    achievements = json.loads(ACHIEVEMENTS.read_text(encoding="utf-8"))
    metrics = json.loads(METRICS.read_text(encoding="utf-8"))
    readme = README.read_text(encoding="utf-8")
    README.write_text(update_readme(readme, render(achievements, metrics)) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
