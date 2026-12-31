# RepoAtlas

RepoAtlas is a local dashboard for exploring a Git repository. It shows commit activity, contributors, tracked file types, and files with the most change history. It reads Git data directly and never modifies the repository.

## Features

- Overview of commits, contributors, tracked files, and repository size
- Monthly activity chart and contributor leaderboard
- Change hotspots based on lines added and removed in Git history
- Searchable file explorer with type and size filters
- Recent commit feed
- JSON report export via the CLI
- Local HTTP server bound to `127.0.0.1`
- GitHub Actions test matrix for Python 3.10 and 3.13

## Quick start

Requires Python 3.10+ and Git. No Python dependencies.

From this folder:

```powershell
python -m repoatlas .
```

Open <http://127.0.0.1:8765>. To inspect another repository:

```powershell
python -m repoatlas "C:\path\to\repository" --port 9000
python -m repoatlas "C:\path\to\repository" --json report.json
```

Install as a command with `python -m pip install -e .`, then run `repoatlas PATH`.

`--limit` controls how many recent commits are included in the activity and hotspot analysis (default 500). The tracked-file view reflects the current checkout. Binary changes are counted as changed files but have no line count. Git submodules and linked worktrees are supported through Git's own repository discovery.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Architecture

- `repoatlas/analysis.py`: Git commands, parsing, aggregation
- `repoatlas/server.py`: local HTTP API and static file server
- `repoatlas/static/`: dependency-free dashboard
- `tests/`: temporary Git repository integration tests

The server exposes `GET /api/report` and serves only bundled assets. It does not accept repository paths over HTTP.
