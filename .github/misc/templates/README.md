# Packaging templates

This directory holds templates consumed by `.github/misc/gates.py package`:

- `Dockerfile` — generated Streamlit web-GUI container (non-root, health check,
  values derived from `pyproject.toml`). Local verification covers both `docker` and
  `podman`; GUI legs never enter online CI.
- Desktop installers (DEB/DMG/MSI) are produced on the matching platform developer
  machine from `[tool.pyseed.gui].desktop` configuration; Linux DEB is the local smoke
  target. No installer descriptor is duplicated in the repository outside this
  template/pyproject-driven generator.
