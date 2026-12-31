"""Read-only Git history analysis."""

from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import subprocess


class GitError(Exception):
    """Raised when a Git command fails."""


def _git(path: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, check=False
    )
    if result.returncode:
        raise GitError(result.stderr.decode("utf-8", "replace").strip() or "Git command failed")
    return result.stdout


def _text(value: bytes) -> str:
    return value.decode("utf-8", "replace")


def _has_branch(root: Path) -> bool:
    return subprocess.run(
        ["git", "-C", str(root), "symbolic-ref", "--quiet", "HEAD"],
        capture_output=True,
    ).returncode == 0


def human_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return "0 B"


def analyze(path: Path, limit: int = 500) -> dict:
    if limit < 1:
        raise ValueError("limit must be positive")
    root = Path(_text(_git(path, "rev-parse", "--show-toplevel")).strip())
    branch = _text(_git(root, "symbolic-ref", "--quiet", "--short", "HEAD")).strip() if _has_branch(root) else "HEAD"
    name = root.name

    has_commits = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"], capture_output=True).returncode == 0
    raw_commits = _text(_git(root, "log", f"-n{limit}", "--date=short", "--format=%H%x1f%an%x1f%ad%x1f%s")) if has_commits else ""
    commits = []
    for line in raw_commits.splitlines():
        parts = line.split("\x1f", 3)
        if len(parts) == 4:
            sha, author, day, subject = parts
            commits.append({"sha": sha, "author": author, "date": day, "subject": subject})

    monthly = Counter(commit["date"][:7] for commit in commits)
    authors = Counter(commit["author"] for commit in commits)
    all_months = []
    if commits:
        oldest = min(monthly)
        newest = max(monthly)
        year, month = map(int, oldest.split("-"))
        while f"{year:04d}-{month:02d}" <= newest:
            key = f"{year:04d}-{month:02d}"
            all_months.append({"month": key, "commits": monthly[key]})
            month += 1
            if month == 13:
                year, month = year + 1, 1

    tracked = _git(root, "ls-files", "-z").split(b"\0")
    files = []
    extensions = defaultdict(lambda: {"count": 0, "bytes": 0})
    for entry in tracked:
        if not entry:
            continue
        relative = _text(entry)
        item = root / relative
        try:
            size = item.stat().st_size if item.is_file() else 0
        except OSError:
            size = 0
        extension = item.suffix.lower() or "[none]"
        files.append({"path": relative.replace("\\", "/"), "bytes": size, "extension": extension})
        extensions[extension]["count"] += 1
        extensions[extension]["bytes"] += size
    files.sort(key=lambda item: item["path"].lower())

    # --numstat reports lines added and removed per path; binary files use '-'.
    history = _text(_git(root, "log", f"-n{limit}", "--numstat", "--format=COMMIT:%H")) if has_commits else ""
    hotspots = defaultdict(lambda: {"commits": 0, "added": 0, "removed": 0})
    seen = set()
    for line in history.splitlines():
        if line.startswith("COMMIT:"):
            seen = set()
            continue
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        added, removed, filename = parts
        if filename not in seen:
            hotspots[filename]["commits"] += 1
            seen.add(filename)
        if added.isdigit():
            hotspots[filename]["added"] += int(added)
        if removed.isdigit():
            hotspots[filename]["removed"] += int(removed)
    ranked = [
        {"path": filename, **values, "churn": values["added"] + values["removed"]}
        for filename, values in hotspots.items()
    ]
    ranked.sort(key=lambda item: (-item["churn"], -item["commits"], item["path"]))

    return {
        "name": name,
        "root": str(root),
        "branch": branch,
        "analyzed_commits": len(commits),
        "commit_limit": limit,
        "contributors": [{"name": key, "commits": count} for key, count in authors.most_common()],
        "activity": all_months,
        "files": files,
        "file_count": len(files),
        "total_bytes": sum(file["bytes"] for file in files),
        "extensions": [{"name": key, **value} for key, value in sorted(extensions.items(), key=lambda pair: (-pair[1]["bytes"], pair[0]))],
        "hotspots": ranked[:30],
        "recent_commits": commits[:12],
        "generated_on": date.today().isoformat(),
    }
