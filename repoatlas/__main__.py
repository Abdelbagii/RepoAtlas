"""RepoAtlas CLI."""

import argparse
import json
from pathlib import Path

from .analysis import GitError, analyze
from .server import serve


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Explore a Git repository in a local dashboard.")
    parser.add_argument("repository", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--limit", type=int, default=500, help="recent commits to analyze")
    parser.add_argument("--json", type=Path, metavar="FILE", help="export report and exit")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535 or args.limit < 1:
        parser.error("port must be 1-65535 and limit must be positive")
    try:
        report = analyze(args.repository, args.limit)
    except (GitError, OSError) as exc:
        parser.exit(1, f"repoatlas: {exc}\n")
    if args.json:
        args.json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {args.json}")
    else:
        serve(Path(report["root"]), args.port, args.limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
