"""Clear local caches for the Windows one-click launcher and manual cleanup.

The script intentionally removes only regenerable cache data. It does not touch
uploads, workspaces, database volumes, or dependency folders unless explicitly
requested.
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import shutil
from collections.abc import Iterable
from pathlib import Path

WALK_PRUNE_DIRS = {
    ".git",
    ".venv",
    ".runtime",
    ".next",
    "node_modules",
    "data",
    "dist",
    "build",
    "htmlcov",
    "coverage",
}

STARTUP_CACHE_DIRS = (
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    "frontend/.next/cache",
    "frontend/.next/dev",
    ".runtime/pytest-tmp",
)

DEEP_CACHE_DIRS = (
    ".runtime/browser-profile",
    ".runtime/browser-profiles",
    ".runtime/edge-login-profiles",
    ".runtime/edge-profiles",
    ".runtime/chrome-ai-preview-profile",
    ".runtime/chrome-check",
    ".runtime/chrome-check-login",
    ".runtime/pytest-cache",
    ".runtime/tmp",
    ".runtime/pycache",
    ".runtime/3d_full_flow_20260528",
)

DEEP_CACHE_DIR_PATTERNS = (
    ".runtime/pytest-basetemp*",
    ".runtime/*_probe_*",
    ".runtime/*_probe",
    ".runtime/repro_*",
)

BUILD_CACHE_DIRS = (
    "frontend/.next",
    "frontend/test-results",
    "frontend/playwright-report",
)

BUILD_CACHE_FILES = (
    "frontend/tsconfig.tsbuildinfo",
)

DEPENDENCY_DIRS = (
    "frontend/node_modules",
    ".venv",
    ".runtime/node_modules",
    ".runtime/uv-cache",
)

RUNTIME_FILE_PATTERNS = (
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.webp",
    "*.webm",
    "*.log",
    "*.pid",
    "uv-*.lock",
)

REDIS_CACHE_PATTERNS = (
    "platform1:session:*",
    "cai_gou:session:*",
)

SERVICE_LOG_FILES = {
    "backend.out.log",
    "backend.err.log",
    "frontend.out.log",
    "frontend.err.log",
    "cache_cleanup.log",
}

OBSOLETE_ROOT_LOG_ARTIFACT_PATTERNS = (
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.webp",
    "*.webm",
    "playwright-*.json",
    "frontend-next-*.log",
    "backend-*.out.log",
    "backend-*.err.log",
)


def is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def remove_dir(path: Path, root: Path, label: str, dry_run: bool = False) -> tuple[int, int, int]:
    if not is_within(path, root):
        print(f"[skip] {label} path is outside project: {path}")
        return 0, 0, 0
    if not path.exists():
        return 0, 0, 0
    if not path.is_dir():
        print(f"[skip] {label} is not a directory: {path}")
        return 0, 0, 0

    removed_files = 0
    removed_dirs = 1
    removed_bytes = 0
    for child in path.rglob("*"):
        try:
            if child.is_file():
                removed_files += 1
                removed_bytes += child.stat().st_size
            elif child.is_dir():
                removed_dirs += 1
        except OSError:
            pass

    if dry_run:
        print(f"[dry-run] would remove {label}: {path}")
    else:
        try:
            shutil.rmtree(path)
            print(f"[ok] removed {label}: {path}")
        except OSError as exc:
            print(f"[warn] failed to remove {label}: {path} ({exc})")
            return 0, 0, 0

    return removed_dirs, removed_files, removed_bytes


def remove_file(path: Path, root: Path, label: str, dry_run: bool = False) -> tuple[int, int]:
    if not is_within(path, root):
        print(f"[skip] {label} path is outside project: {path}")
        return 0, 0
    if not path.exists() or not path.is_file():
        return 0, 0

    removed_bytes = 0
    try:
        removed_bytes = path.stat().st_size
        if dry_run:
            print(f"[dry-run] would remove {label}: {path}")
        else:
            path.unlink()
            print(f"[ok] removed {label}: {path}")
        return 1, removed_bytes
    except OSError as exc:
        print(f"[warn] failed to remove {label}: {path} ({exc})")
        return 0, 0


def clear_python_bytecode(root: Path, dry_run: bool = False) -> tuple[int, int, int]:
    removed_dirs = 0
    removed_files = 0
    removed_bytes = 0

    for current, dirs, files in os.walk(root):
        dirs[:] = [name for name in dirs if name not in WALK_PRUNE_DIRS]
        current_path = Path(current)

        if "__pycache__" in dirs:
            pycache_dir = current_path / "__pycache__"
            dirs.remove("__pycache__")
            dir_count, file_count, byte_count = remove_dir(
                pycache_dir,
                root,
                "__pycache__",
                dry_run,
            )
            removed_dirs += dir_count
            removed_files += file_count
            removed_bytes += byte_count

        for file_name in files:
            if not file_name.endswith((".pyc", ".pyo")):
                continue
            file_count, byte_count = remove_file(
                current_path / file_name,
                root,
                "python bytecode",
                dry_run,
            )
            removed_files += file_count
            removed_bytes += byte_count

    return removed_dirs, removed_files, removed_bytes


def clear_known_cache_dirs(root: Path, rel_paths: Iterable[str], dry_run: bool = False) -> tuple[int, int, int]:
    removed_dirs = 0
    removed_files = 0
    removed_bytes = 0

    for rel_path in rel_paths:
        dir_count, file_count, byte_count = remove_dir(root / rel_path, root, rel_path, dry_run)
        removed_dirs += dir_count
        removed_files += file_count
        removed_bytes += byte_count

    return removed_dirs, removed_files, removed_bytes


def is_obsolete_root_log_file(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.name in SERVICE_LOG_FILES:
        return False
    return any(
        fnmatch.fnmatchcase(path.name.lower(), pattern.lower())
        for pattern in OBSOLETE_ROOT_LOG_ARTIFACT_PATTERNS
    )


def clear_obsolete_root_log_files(root: Path, dry_run: bool = False) -> tuple[int, int]:
    log_dir = root / "logs"
    if not log_dir.exists() or not log_dir.is_dir():
        return 0, 0

    removed_files = 0
    removed_bytes = 0
    for path in sorted(log_dir.iterdir(), key=lambda item: item.name.lower()):
        if not is_obsolete_root_log_file(path):
            continue
        file_count, byte_count = remove_file(
            path,
            root,
            f"obsolete root log file {path.name}",
            dry_run,
        )
        removed_files += file_count
        removed_bytes += byte_count

    return removed_files, removed_bytes


def iter_existing_pattern_dirs(root: Path, patterns: Iterable[str]) -> Iterable[Path]:
    seen: set[Path] = set()
    for pattern in patterns:
        for path in root.glob(pattern):
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved in seen or not path.is_dir() or not is_within(path, root):
                continue
            seen.add(resolved)
            yield path


def clear_pattern_dirs(root: Path, patterns: Iterable[str], dry_run: bool = False) -> tuple[int, int, int]:
    removed_dirs = 0
    removed_files = 0
    removed_bytes = 0

    for path in sorted(iter_existing_pattern_dirs(root, patterns), key=lambda item: str(item).lower()):
        rel_path = path.relative_to(root).as_posix()
        dir_count, file_count, byte_count = remove_dir(
            path,
            root,
            rel_path,
            dry_run,
        )
        removed_dirs += dir_count
        removed_files += file_count
        removed_bytes += byte_count

    return removed_dirs, removed_files, removed_bytes


def clear_known_files(root: Path, rel_paths: Iterable[str], dry_run: bool = False) -> tuple[int, int]:
    removed_files = 0
    removed_bytes = 0

    for rel_path in rel_paths:
        file_count, byte_count = remove_file(root / rel_path, root, rel_path, dry_run)
        removed_files += file_count
        removed_bytes += byte_count

    return removed_files, removed_bytes


def clear_runtime_files(root: Path, dry_run: bool = False) -> tuple[int, int]:
    runtime_dir = root / ".runtime"
    if not runtime_dir.exists() or not runtime_dir.is_dir():
        return 0, 0

    removed_files = 0
    removed_bytes = 0
    for path in sorted(runtime_dir.iterdir(), key=lambda item: item.name.lower()):
        if not path.is_file():
            continue
        if not any(
            fnmatch.fnmatchcase(path.name.lower(), pattern.lower())
            for pattern in RUNTIME_FILE_PATTERNS
        ):
            continue
        file_count, byte_count = remove_file(
            path,
            root,
            f"runtime file {path.name}",
            dry_run,
        )
        removed_files += file_count
        removed_bytes += byte_count

    return removed_files, removed_bytes


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        values[name.strip()] = value
    return values


def get_redis_url(root: Path) -> str:
    values = parse_env_file(root / ".env.example")
    values.update(parse_env_file(root / ".env"))
    return os.environ.get("REDIS_URL") or values.get("REDIS_URL") or "redis://localhost:19379/0"


def chunked(items: Iterable[str], size: int) -> Iterable[list[str]]:
    batch: list[str] = []
    for item in items:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def clear_redis_cache(root: Path, dry_run: bool = False) -> int:
    if dry_run:
        print(f"[dry-run] would clear Redis keys: {', '.join(REDIS_CACHE_PATTERNS)}")
        return 0

    try:
        from redis import Redis
    except ImportError:
        print("[skip] redis package is not installed; Redis cache cleanup skipped")
        return 0

    redis_url = get_redis_url(root)
    client = Redis.from_url(
        redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )

    try:
        client.ping()
    except Exception as exc:
        print(f"[warn] Redis is not ready; Redis cache cleanup skipped ({exc})")
        client.close()
        return 0

    total_deleted = 0
    try:
        for pattern in REDIS_CACHE_PATTERNS:
            pattern_deleted = 0
            for keys in chunked(client.scan_iter(match=pattern, count=200), 200):
                pattern_deleted += int(client.delete(*keys))
            total_deleted += pattern_deleted
            if pattern_deleted:
                print(f"[ok] removed Redis keys {pattern}: {pattern_deleted}")
    finally:
        client.close()

    return total_deleted


def main() -> int:
    parser = argparse.ArgumentParser(description="Clear CAI_GOU local caches.")
    parser.add_argument("--project-dir", default=".", help="Project root directory.")
    parser.add_argument(
        "--deep",
        action="store_true",
        help="Also remove disposable browser profiles, test probes, runtime temp files, and diagnostics.",
    )
    parser.add_argument(
        "--include-build",
        action="store_true",
        help="Also remove frontend build/test output such as frontend/.next.",
    )
    parser.add_argument(
        "--include-deps",
        action="store_true",
        help="Also remove regenerable dependency folders such as .venv and node_modules.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be removed without deleting anything.",
    )
    args = parser.parse_args()

    root = Path(args.project_dir).resolve()
    print(f"[cache] project: {root}")
    if args.dry_run:
        print("[cache] dry run: no files will be deleted")
    print("[cache] clearing Python bytecode caches...")
    py_dirs, py_files, py_bytes = clear_python_bytecode(root, args.dry_run)

    print("[cache] clearing known local cache directories...")
    cache_dirs, cache_files, cache_bytes = clear_known_cache_dirs(
        root,
        STARTUP_CACHE_DIRS,
        args.dry_run,
    )

    print("[cache] clearing obsolete root log files...")
    log_files, log_bytes = clear_obsolete_root_log_files(root, args.dry_run)

    deep_dirs = 0
    deep_files = 0
    deep_bytes = 0
    runtime_files = 0
    runtime_bytes = 0
    if args.deep:
        print("[cache] clearing deep runtime caches...")
        deep_dirs, deep_files, deep_bytes = clear_known_cache_dirs(
            root,
            DEEP_CACHE_DIRS,
            args.dry_run,
        )
        pattern_dirs, pattern_files, pattern_bytes = clear_pattern_dirs(
            root,
            DEEP_CACHE_DIR_PATTERNS,
            args.dry_run,
        )
        deep_dirs += pattern_dirs
        deep_files += pattern_files
        deep_bytes += pattern_bytes
        runtime_files, runtime_bytes = clear_runtime_files(root, args.dry_run)

    build_dirs = 0
    build_files = 0
    build_bytes = 0
    build_extra_files = 0
    build_extra_bytes = 0
    if args.include_build:
        print("[cache] clearing frontend build/test output...")
        build_dirs, build_files, build_bytes = clear_known_cache_dirs(
            root,
            BUILD_CACHE_DIRS,
            args.dry_run,
        )
        build_extra_files, build_extra_bytes = clear_known_files(
            root,
            BUILD_CACHE_FILES,
            args.dry_run,
        )

    dep_dirs = 0
    dep_files = 0
    dep_bytes = 0
    if args.include_deps:
        print("[cache] clearing dependency folders...")
        dep_dirs, dep_files, dep_bytes = clear_known_cache_dirs(
            root,
            DEPENDENCY_DIRS,
            args.dry_run,
        )

    print("[cache] clearing Redis cache keys...")
    redis_deleted = clear_redis_cache(root, args.dry_run)

    total_dirs = py_dirs + cache_dirs + deep_dirs + build_dirs + dep_dirs
    total_files = (
        py_files
        + cache_files
        + log_files
        + deep_files
        + runtime_files
        + build_files
        + build_extra_files
        + dep_files
    )
    total_bytes = (
        py_bytes
        + cache_bytes
        + log_bytes
        + deep_bytes
        + runtime_bytes
        + build_bytes
        + build_extra_bytes
        + dep_bytes
    )
    print(
        "[cache] done: "
        f"dirs={total_dirs}, files={total_files}, bytes={total_bytes}, "
        f"redis_keys={redis_deleted}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
