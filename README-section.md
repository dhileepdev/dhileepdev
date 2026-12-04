## 🏅 Achievement Registry

Publicly verifiable achievements and supported public metrics are collected into the machine-readable registry in [`data/achievements.json`](data/achievements.json). Provider profile URLs and adapter status are maintained in [`config/sources.json`](config/sources.json); metric snapshots and history are available in [`data/metrics.json`](data/metrics.json) and [`data/history.json`](data/history.json).

The weekly sync uses GitHub's unauthenticated public REST API for profile and public repository counts. Other configured profiles remain pending until a supported public interface or manually verified credential record is available. No private pages are accessed, and no LinkedIn content is published automatically. Run locally with `python -m unittest discover -s tests -v` followed by `python -m achievement_registry.sync`.
