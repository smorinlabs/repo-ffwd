# Copyright (c) 2026, Steve Morin
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of
# this software and associated documentation files (the "Software"), to deal in
# the Software without restriction, including without limitation the rights to
# use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
# the Software, and to permit persons to whom the Software is furnished to do so,
# subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
# FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
# COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
# IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

"""Depth-bounded repository discovery with deduplication and exclude rules."""

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pathspec

from repo_ffwd.core.models import DiscoveredRepo, RemoteProtocol
from repo_ffwd.core.ports import GitPort
from repo_ffwd.core.settings import RootConfig

_GLOB_CHARS: frozenset[str] = frozenset("*?[")


@dataclass
class DiscoveryResult:
    """Discovered repositories plus skipped linked worktrees and scanned roots."""

    repos: list[DiscoveredRepo]
    skipped_worktrees: list[str]
    roots_scanned: list[str]


def classify_remote_protocol(url: str | None) -> RemoteProtocol:
    """Classify a git remote URL into ``https``, ``ssh``, ``local``, or ``none``."""
    if not url:
        return "none"
    lowered = url.lower()
    if lowered.startswith(("https://", "http://")):
        return "https"
    if lowered.startswith("ssh://") or (
        "@" in url and ":" in url and not lowered.startswith("file://")
    ):
        return "ssh"
    return "local"


def _split_excludes(
    raw_excludes: Sequence[str] | None,
) -> tuple[list[str], set[Path]]:
    """Split extra exclude values into gitignore patterns and resolved paths."""
    patterns: list[str] = []
    paths: set[Path] = set()
    for raw in raw_excludes or ():
        entry = raw.strip()
        if not entry:
            continue
        has_glob = any(ch in _GLOB_CHARS for ch in entry)
        if entry in {".", "..", "~"} or entry.startswith(
            ("~/", "~\\", "./", "../", ".\\", "..\\")
        ):
            candidate = Path(entry).expanduser()
            if not has_glob or candidate.exists():
                paths.add(candidate.resolve())
            else:
                patterns.append(entry)
            continue
        p = Path(entry)
        if p.is_absolute():
            if p.exists():
                paths.add(p.resolve())
                continue
            if not has_glob:
                paths.add(p.resolve())
            # Keep as pattern too so root-anchored gitignore rules like `/foo`
            # still match `<root>/foo` when `/foo` is not a filesystem path.
            patterns.append(entry)
            continue
        trimmed = entry.rstrip("/\\")
        if "/" in trimmed or "\\" in trimmed:
            candidate = p.expanduser()
            if candidate.exists():
                paths.add(candidate.resolve())
                if has_glob:
                    continue
        patterns.append(entry)
    return patterns, paths


def _is_excluded_path(path: Path, excluded_paths: set[Path]) -> bool:
    if not excluded_paths:
        return False
    return any(
        path == target or path.is_relative_to(target) for target in excluded_paths
    )


def _build_ignore_spec(
    root_dir: Path,
    global_excludes: list[str],
    root_excludes: list[str],
) -> pathspec.PathSpec | None:
    patterns: list[str] = [*global_excludes, *root_excludes]
    repoignore = root_dir / ".repoignore"
    if repoignore.is_file():
        try:
            patterns.extend(repoignore.read_text(encoding="utf-8").splitlines())
        except OSError:
            pass
    if not patterns:
        return None
    return pathspec.PathSpec.from_lines("gitignore", patterns)


def _is_excluded(spec: pathspec.PathSpec | None, rel_posix: str) -> bool:
    if spec is None:
        return False
    return spec.match_file(f"{rel_posix}/")


def _select_remote(git: GitPort, repo_path: Path, preferred: str) -> str | None:
    remotes = git.list_remotes(repo_path)
    if not remotes:
        return None
    if preferred in remotes:
        return preferred
    if len(remotes) == 1:
        return remotes[0]
    return None


def discover_repositories(
    roots: list[RootConfig],
    *,
    git: GitPort,
    default_depth: int = 2,
    global_excludes: list[str] | None = None,
    extra_excludes: Sequence[str] | None = None,
    include_worktrees: bool = False,
    tags: list[str] | None = None,
    preferred_remote: str = "origin",
) -> DiscoveryResult:
    """Discover git repositories across ``roots`` without scanning anything twice.

    - Breadth-first walk up to each root's ``depth`` (falling back to
      ``default_depth``).
    - Stops descending at any ``.git`` boundary so nested repos/submodules are
      never double-scanned.
    - Deduplicates by resolved realpath *and* (when ``include_worktrees=False``)
      by ``git --git-common-dir`` so overlapping roots, symlinks, and linked
      worktrees never trigger duplicate fetches.
    - Honors ``global_excludes``, per-root excludes, ``.repoignore``, and
      ``extra_excludes`` (CLI ``--exclude`` patterns or filesystem paths,
      evaluated as an additive exclusion layer that cannot re-include
      repositories excluded by config or ``.repoignore``).
    - Returns deterministic ordering by ``(root_index, relative_path)``.
    """
    excludes = list(global_excludes or [])
    extra_patterns, excluded_paths = _split_excludes(extra_excludes)
    cli_spec = (
        pathspec.PathSpec.from_lines("gitignore", extra_patterns)
        if extra_patterns
        else None
    )
    unanchored_cli_patterns = [p for p in extra_patterns if not p.startswith("/")]
    cli_root_spec = (
        pathspec.PathSpec.from_lines("gitignore", unanchored_cli_patterns)
        if unanchored_cli_patterns
        else None
    )
    tag_filter = set(tags or [])

    seen_realpaths: set[Path] = set()
    seen_common_dirs: set[Path] = set()
    discovered: list[tuple[int, str, DiscoveredRepo]] = []
    skipped_worktrees: list[str] = []
    roots_scanned: list[str] = []

    for root_idx, root_cfg in enumerate(roots):
        if tag_filter and not (tag_filter & set(root_cfg.tags)):
            continue
        root_dir = Path(root_cfg.path).expanduser().resolve()
        if not root_dir.is_dir():
            continue
        if _is_excluded_path(root_dir, excluded_paths):
            continue
        if (root_dir / ".git").exists() and _is_excluded(cli_root_spec, root_dir.name):
            continue
        roots_scanned.append(str(root_dir))
        max_depth = root_cfg.depth if root_cfg.depth is not None else default_depth
        config_spec = _build_ignore_spec(root_dir, excludes, root_cfg.exclude)

        queue: deque[tuple[Path, int]] = deque([(root_dir, 0)])
        visited_walk: set[Path] = set()

        while queue:
            current, depth = queue.popleft()
            real = current.resolve()
            if real in visited_walk:
                continue
            visited_walk.add(real)
            if _is_excluded_path(real, excluded_paths):
                continue

            dotgit = current / ".git"
            if dotgit.exists():
                is_worktree = dotgit.is_file()
                if is_worktree and not include_worktrees:
                    skipped_worktrees.append(str(real))
                    continue

                if real in seen_realpaths:
                    continue

                common_dir = git.git_common_dir(real)
                if (
                    not include_worktrees
                    and common_dir is not None
                    and common_dir in seen_common_dirs
                ):
                    skipped_worktrees.append(str(real))
                    continue

                seen_realpaths.add(real)
                if common_dir is not None:
                    seen_common_dirs.add(common_dir)

                rel = (
                    current.name
                    if current == root_dir
                    else current.relative_to(root_dir).as_posix()
                )
                remote_name = _select_remote(git, real, preferred_remote)
                remote_url = git.remote_url(real, remote_name) if remote_name else None
                repo_info = DiscoveredRepo(
                    path=str(real),
                    name=current.name,
                    root=str(root_dir),
                    relative_path=rel,
                    is_worktree=is_worktree,
                    common_dir=str(common_dir) if common_dir else "",
                    remote_url=remote_url,
                    remote_protocol=classify_remote_protocol(remote_url),
                    tags=list(root_cfg.tags),
                )
                discovered.append((root_idx, rel, repo_info))
                # Stop descending at .git boundary.
                continue

            if depth >= max_depth:
                continue

            try:
                children = sorted(current.iterdir(), key=lambda p: p.name)
            except OSError:
                continue

            for child in children:
                if not child.is_dir():
                    continue
                rel_posix = child.relative_to(root_dir).as_posix()
                if _is_excluded(config_spec, rel_posix) or _is_excluded(
                    cli_spec, rel_posix
                ):
                    continue
                if excluded_paths and _is_excluded_path(
                    child.resolve(), excluded_paths
                ):
                    continue
                queue.append((child, depth + 1))

    discovered.sort(key=lambda item: (item[0], item[1]))
    return DiscoveryResult(
        repos=[item[2] for item in discovered],
        skipped_worktrees=sorted(set(skipped_worktrees)),
        roots_scanned=roots_scanned,
    )
