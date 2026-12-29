#!/usr/bin/env python3
"""Build a deterministic release archive for the Generate Runbook plugin."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
EXCLUDED_PARTS = {".git", "__pycache__", ".DS_Store", "dist"}
INCLUDED_ROOTS = (
    ".agents",
    ".claude-plugin",
    ".github",
    "docs",
    "evals",
    "plugins",
    "scripts",
    "submission",
)


def included_files() -> list[tuple[Path, str]]:
    files: list[tuple[Path, str]] = [
        (ROOT / "README.md", "README.md"),
        (ROOT / "LICENSE", "LICENSE"),
        (ROOT / "VERSION", "VERSION"),
    ]
    for root_name in INCLUDED_ROOTS:
        root = ROOT / root_name
        for path in sorted(root.rglob("*")):
            if path.is_file() and not EXCLUDED_PARTS.intersection(path.parts):
                files.append((path, str(path.relative_to(ROOT))))
    return files


def submission_files() -> list[tuple[Path, str]]:
    """Package one portable plugin, excluding marketplace and development files."""
    plugin = ROOT / "plugins/generate-runbook"
    skill = "skills/generate-runbook"
    paths = [
        "plugin.json", "assets/logo.png", "assets/composer-icon.png",
        f"{skill}/SKILL.md", f"{skill}/agents/openai.yaml",
        f"{skill}/scripts/validate_runbook.py",
        f"{skill}/scripts/inspect_repository_target.py",
        f"{skill}/scripts/check_runbook_drift.py",
    ]
    for folder in ("assets", "references"):
        paths.extend(sorted(p.relative_to(plugin).as_posix()
                            for p in (plugin / skill / folder).glob("*.md")))
    files = [(ROOT / "LICENSE", "LICENSE")]
    for name in paths:
        path = plugin / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Missing or linked plugin file: {name}")
        files.append((path, name))
    return files


def build(output_directory: Path, *, submission: bool = False) -> tuple[Path, Path]:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    output_directory.mkdir(parents=True, exist_ok=True)
    suffix = "-submission" if submission else ""
    archive = output_directory / f"generate-runbook-v{version}{suffix}.zip"
    files = submission_files() if submission else included_files()

    with tempfile.NamedTemporaryFile(
        dir=output_directory, prefix=".generate-runbook-", suffix=".zip", delete=False
    ) as temporary:
        temporary_path = Path(temporary.name)

    try:
        with zipfile.ZipFile(
            temporary_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as bundle:
            for source, archive_name in files:
                info = zipfile.ZipInfo(archive_name, FIXED_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if source.suffix == ".py" else 0o644) << 16
                bundle.writestr(info, source.read_bytes())
        shutil.move(temporary_path, archive)
    finally:
        temporary_path.unlink(missing_ok=True)

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = archive.with_suffix(".zip.sha256")
    checksum.write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return archive, checksum


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--submission", action="store_true",
                        help="Build a standalone OpenAI directory upload")
    args = parser.parse_args()
    archive, checksum = build(args.output.resolve(), submission=args.submission)
    print(f"BUILT: {archive}")
    print(f"SHA256: {checksum}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
