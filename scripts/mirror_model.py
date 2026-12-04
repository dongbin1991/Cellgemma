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
PART_SIZE = 1_500_000_000  # safely below GitHub's 2 GiB per-asset limit
BUFFER_SIZE = 8 * 1024 * 1024


def gh(*args):
    subprocess.run(["gh", *args], check=True)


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
    with tempfile.TemporaryDirectory() as directory:
        tempdir = Path(directory)
        for index, (path, expected_size, expected_hash) in enumerate(files):
            url = hf_hub_url(MODEL_ID, filename=path, revision=revision)
            digest = hashlib.sha256()
            parts = []
            print(f"Transferring {path}", flush=True)
            with requests.get(url, stream=True, timeout=(30, 180), headers={"User-Agent": "Cellgemma-GitHub-Mirror/1.0"}) as response:
                response.raise_for_status()
                # Each file is read and uploaded one part at a time, without storing the full model.
                data = response.iter_content(chunk_size=BUFFER_SIZE)
                part_number = 0
                pending_size = 0
                part_path = None
                part_hash = None
                output = None
                try:
                    for block in data:
                        if not block:
                            continue
                        offset = 0
                        while offset < len(block):
                            if output is None:
                                name = f"f{index:04d}-p{part_number:03d}.part"
                                part_path = tempdir / name
                                output = part_path.open("wb")
                                part_hash = hashlib.sha256()
                                pending_size = 0
                            piece = block[offset:offset + min(PART_SIZE - pending_size, len(block) - offset)]
                            output.write(piece)
                            digest.update(piece)
                            part_hash.update(piece)
                            pending_size += len(piece)
                            offset += len(piece)
                            if pending_size == PART_SIZE:
                                output.close()
                                gh("release", "upload", tag, str(part_path), "--clobber")
                                part_path.unlink()
                                parts.append({"asset": name, "size": pending_size, "sha256": part_hash.hexdigest()})
                                output = None
                                part_number += 1
                    if output is not None:
                        output.close()
                        gh("release", "upload", tag, str(part_path), "--clobber")
                        part_path.unlink()
                        parts.append({"asset": name, "size": pending_size, "sha256": part_hash.hexdigest()})
                finally:
                    if output is not None and not output.closed:
                        output.close()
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
