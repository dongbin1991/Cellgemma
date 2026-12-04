#!/usr/bin/env python3
"""Stream the public CellGemma Hub snapshot into a draft GitHub Release."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from huggingface_hub import HfApi, hf_hub_url
import requests


MODEL_ID = "google/cellgemma-e4b"
PART_SIZE = 500_000_000  # smaller than both the upstream connection window and Release asset limit
BUFFER_SIZE = 8 * 1024 * 1024


def gh(*args):
    subprocess.run(["gh", *args], check=True)


def fetch_range(session, url, start, end, destination):
    """Retry a bounded HTTP range; never advance on a partial response."""
    for attempt in range(5):
        try:
            with session.get(url, stream=True, timeout=(30, 180), headers={
                "User-Agent": "Cellgemma-GitHub-Mirror/1.0",
                "Range": f"bytes={start}-{end}",
            }) as response:
                response.raise_for_status()
                expected_header = f"bytes {start}-{end}/"
                if response.status_code != 206 or not response.headers.get("Content-Range", "").startswith(expected_header):
                    raise RuntimeError(f"Upstream did not honor HTTP Range {start}-{end}: {response.status_code}")
                size = 0
                with destination.open("wb") as output:
                    for block in response.iter_content(chunk_size=BUFFER_SIZE):
                        output.write(block)
                        size += len(block)
                if size != end - start + 1:
                    raise IOError(f"Short HTTP range: got {size}, expected {end - start + 1}")
                return
        except (requests.RequestException, IOError) as error:
            destination.unlink(missing_ok=True)
            if attempt == 4:
                raise
            print(f"Retrying {start}-{end} after {type(error).__name__} ({attempt + 1}/5)", flush=True)


def mirror():
    api = HfApi()
    info = api.model_info(MODEL_ID, files_metadata=True)
    revision = info.sha
    tag = f"model-{revision[:12]}"
    repository = os.environ["GITHUB_REPOSITORY"]
    files = sorted((s.rfilename, s.size, s.lfs.get("sha256") if s.lfs else None)
                   for s in info.siblings if s.rfilename not in {".gitattributes", "README.md"})
    if subprocess.run(["gh", "release", "view", tag], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode != 0:
        gh("release", "create", tag, "--draft", "--title", f"CellGemma {revision[:12]}",
           "--notes", f"Official {MODEL_ID} snapshot {revision}. Download using scripts/download_model.py.")
    manifest = {"format": 1, "source": MODEL_ID, "revision": revision, "files": []}
    with tempfile.TemporaryDirectory() as directory, requests.Session() as session:
        tempdir = Path(directory)
        for index, (path, expected_size, expected_hash) in enumerate(files):
            if expected_size is None:
                raise RuntimeError(f"No authoritative upstream size for {path}")
            url = hf_hub_url(MODEL_ID, filename=path, revision=revision)
            digest = hashlib.sha256()
            parts = []
            print(f"Transferring {path}", flush=True)
            for part_number, start in enumerate(range(0, expected_size, PART_SIZE)):
                end = min(start + PART_SIZE, expected_size) - 1
                name = f"f{index:04d}-p{part_number:03d}.part"
                part_path = tempdir / name
                fetch_range(session, url, start, end, part_path)
                part_hash = hashlib.sha256()
                with part_path.open("rb") as input_file:
                    while block := input_file.read(BUFFER_SIZE):
                        part_hash.update(block)
                        digest.update(block)
                print(f"Uploading {name} ({end - start + 1} bytes)", flush=True)
                gh("release", "upload", tag, str(part_path), "--clobber")
                part_path.unlink()
                parts.append({"asset": name, "size": end - start + 1, "sha256": part_hash.hexdigest()})
            actual_size = sum(p["size"] for p in parts)
            if expected_size is not None and actual_size != expected_size:
                raise RuntimeError(f"Source size mismatch for {path}: {actual_size} != {expected_size}")
            if expected_hash and digest.hexdigest() != expected_hash:
                raise RuntimeError(f"Source SHA256 mismatch for {path}")
            manifest["files"].append({"path": path, "size": actual_size,
                                      "sha256": digest.hexdigest(), "parts": parts})
        manifest_path = tempdir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        gh("release", "upload", tag, str(manifest_path), "--clobber")
        gh("release", "edit", tag, "--draft=false")
    print(f"Published https://github.com/{repository}/releases/tag/{tag}")


if __name__ == "__main__":
    mirror()
