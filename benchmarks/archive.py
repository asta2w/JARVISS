"""Archive existing benchmark outputs immutably with SHA-256 verification.

This command does not run benchmarks or load models. It only copies completed
artifacts from results/ into a new evidence/benchmarks/<label>/ directory.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from jarvis.server import ROOT, checked


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def archive(label):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{2,63}", label):
        raise ValueError("Use um identificador simples de 3 a 64 caracteres.")
    source = checked(ROOT / "results")
    destination = checked(ROOT / "evidence" / "benchmarks" / label)
    if not source.is_dir():
        raise FileNotFoundError("Pasta results ausente.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.mkdir(exist_ok=False)

    entries = []
    total = 0
    for item in sorted(source.iterdir(), key=lambda p: p.name.casefold()):
        if item.is_symlink() or not item.is_file():
            continue
        resolved = checked(item)
        size = resolved.stat().st_size
        total += size
        if total > 250 * 1024 * 1024:
            raise ValueError("Arquivo de resultados excede o limite de 250 MiB.")
        target = destination / item.name
        shutil.copy2(resolved, target)
        source_hash = sha256(resolved)
        copied_hash = sha256(target)
        if source_hash != copied_hash:
            raise IOError(f"Falha na verificação SHA-256: {item.name}")
        entries.append({
            "file": item.name,
            "bytes": size,
            "sha256": source_hash,
            "verified_copy": True,
        })

    if not entries:
        raise ValueError("Nenhum resultado para arquivar.")

    report_path = checked(ROOT / "docs" / "BENCHMARK.md")
    shutil.copy2(report_path, destination / "BENCHMARK-source.md")
    exe = checked(ROOT / "JARVIS.exe")
    exe_info = {
        "file": "JARVIS.exe",
        "bytes": exe.stat().st_size,
        "sha256": sha256(exe),
    } if exe.is_file() else None
    try:
        commit = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=5
        ).strip()
    except (OSError, subprocess.SubprocessError):
        commit = None

    manifest = {
        "schema": "jarvis-benchmark-archive-v1",
        "label": label,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "archive_only": True,
        "benchmarks_executed_during_archive": False,
        "git_commit": commit,
        "executable": exe_info,
        "source_directory": "results/",
        "files_count": len(entries),
        "total_bytes": total,
        "files": entries,
        "verification": "Each copied artifact SHA-256 matched its source.",
        "limitations": [
            "Historical benchmark measurements are not rerun or independently reproduced by this archive.",
            "See BENCHMARK-source.md for test conditions and caveats."
        ],
    }
    (destination / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )
    summary = [
        f"# JARVIS benchmark archive — {label}",
        "",
        f"- Created (UTC): {manifest['created_utc']}",
        f"- Source artifacts: {len(entries)}",
        f"- Total copied: {total:,} bytes",
        f"- Git commit: {commit or 'unavailable'}",
        f"- Executable SHA-256: {exe_info['sha256'] if exe_info else 'unavailable'}",
        "- Archive-only operation: no model or benchmark was started.",
        "- Every copied source artifact passed SHA-256 verification.",
        "",
        "See `manifest.json` for per-file hashes and `BENCHMARK-source.md` for",
        "the benchmark methodology, historical measurements, and limitations.",
        "",
    ]
    (destination / "README.md").write_text("\n".join(summary), encoding="utf-8")
    return manifest, destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    manifest, destination = archive(args.label)
    print(json.dumps({
        "archive": str(destination),
        "files_count": manifest["files_count"],
        "total_bytes": manifest["total_bytes"],
        "git_commit": manifest["git_commit"],
        "executable_sha256": manifest["executable"]["sha256"] if manifest["executable"] else None,
        "verified": all(item["verified_copy"] for item in manifest["files"]),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
