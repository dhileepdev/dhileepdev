"""Sync only provider data exposed by supported public interfaces."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "sources.json"
OUTPUT = ROOT / "data" / "achievements.json"
METRICS = ROOT / "data" / "metrics.json"
HISTORY = ROOT / "data" / "history.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def fetch_json(url: str) -> Any:
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "achievement-registry/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def fetch_github_repositories(username: str) -> list[dict[str, Any]]:
    """Read every page of public repositories so aggregate stars are complete."""
    repositories: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = fetch_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated&page={page}"
        )
        if not isinstance(batch, list):
            raise ValueError("GitHub repositories endpoint returned an unexpected response.")
        repositories.extend(batch)
        if len(batch) < 100:
            return repositories
        page += 1


def github_adapter(source: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    username = source["url"].rstrip("/").split("/")[-1]
    profile = fetch_json(f"https://api.github.com/users/{username}")
    repos = fetch_github_repositories(username)
    metrics = [
        {"name": "public_repositories", "value": profile.get("public_repos"), "unit": "repositories"},
        {"name": "followers", "value": profile.get("followers"), "unit": "people"},
        {"name": "public_repository_stars", "value": sum(int(repo.get("stargazers_count", 0)) for repo in repos), "unit": "stars"}
    ]
    return [], metrics, "ok"


def pending_adapter(source: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    return [], [], "pending_public_interface"


ADAPTERS = {"github_rest": github_adapter, "manual_public_review": pending_adapter}


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sync() -> None:
    config = read_json(CONFIG, {})
    timestamp = utc_now()
    achievements: list[dict[str, Any]] = []
    metric_records: list[dict[str, Any]] = []
    results = []
    for source in config.get("sources", []):
        if source.get("status") == "pending":
            results.append({"source_id": source["id"], "status": "pending", "message": "Profile URL not provided."})
            continue
        adapter = ADAPTERS.get(source.get("adapter"))
        if adapter is None:
            results.append({"source_id": source["id"], "status": "pending", "message": "No adapter configured."})
            continue
        try:
            items, metrics, status = adapter(source)
            for item in items:
                item.update({"source_id": source["id"], "source_url": source["url"], "fetched_at": timestamp})
            for metric in metrics:
                metric_records.append({**metric, "source_id": source["id"], "source_url": source["url"], "fetched_at": timestamp})
            results.append({"source_id": source["id"], "status": status, "message": source.get("note")})
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
            results.append({"source_id": source["id"], "status": "unavailable", "message": str(exc)[:240]})
    doc = {"schema_version": 1, "generated_at": timestamp, "portfolio": config.get("portfolio", {}), "sources": results, "achievements": achievements}
    metrics_doc = {"schema_version": 1, "generated_at": timestamp, "metrics": metric_records}
    history = read_json(HISTORY, {"schema_version": 1, "snapshots": []})
    snapshot = {"fetched_at": timestamp, "metrics": metric_records}
    if not history["snapshots"] or history["snapshots"][-1].get("metrics") != metric_records:
        history["snapshots"].append(snapshot)
    write_json(OUTPUT, doc)
    write_json(METRICS, metrics_doc)
    write_json(HISTORY, history)


if __name__ == "__main__":
    sync()
