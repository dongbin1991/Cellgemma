#!/usr/bin/env python3
"""Download and verify CellGemma weights exclusively from this repository's GitHub Release."""

import argparse
import hashlib
import json
from pathlib import Path
import urllib.request


REPO = "dongbin1991/Cellgemma"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
BUFFER_SIZE = 8 * 1024 * 1024


def open_url(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Cellgemma-offline-download/1.0"}), timeout=180)


def get_release():
    with open_url(API) as response:
        release = json.load(response)
    assets = {item["name"]: item["browser_download_url"] for item in release["assets"]}
    if "manifest.json" not in assets:
        raise RuntimeError("Latest Release has no model manifest; upload is not complete")
    with open_url(assets["manifest.json"]) as response:
        manifest = json.load(response)
    if manifest.get("source") != "google/cellgemma-e4b" or manifest.get("format") != 1:
        raise RuntimeError("Unexpected model manifest")
    return release["html_url"], assets, manifest


def download(output_dir, assets, manifest):
    for entry in manifest["files"]:
        relative = Path(entry["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe path: {relative}")
        target = output_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file() and target.stat().st_size == entry["size"]:
            existing_hash = hashlib.sha256()
            with target.open("rb") as existing:
                while block := existing.read(BUFFER_SIZE):
                    existing_hash.update(block)
            if existing_hash.hexdigest() == entry["sha256"]:
                print(f"Already verified: {relative}", flush=True)
                continue
        temporary = target.with_name(target.name + ".partial")
        file_hash = hashlib.sha256()
        size = 0
        print(f"Downloading: {relative}", flush=True)
        try:
            with temporary.open("wb") as output:
                for part in entry["parts"]:
                    if part["asset"] not in assets:
                        raise RuntimeError(f"Missing Release asset: {part['asset']}")
                    part_hash = hashlib.sha256()
                    part_size = 0
                    with open_url(assets[part["asset"]]) as source:
                        while chunk := source.read(BUFFER_SIZE):
                            output.write(chunk)
                            part_hash.update(chunk)
                            file_hash.update(chunk)
                            part_size += len(chunk)
                            size += len(chunk)
                    if part_size != part["size"] or part_hash.hexdigest() != part["sha256"]:
                        raise RuntimeError(f"Corrupt Release asset: {part['asset']}")
            if size != entry["size"] or file_hash.hexdigest() != entry["sha256"]:
                raise RuntimeError(f"Corrupt reconstructed file: {relative}")
            temporary.replace(target)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("models/cellgemma-e4b"))
    args = parser.parse_args()
    url, assets, manifest = get_release()
    print(f"Source release: {url}", flush=True)
    download(args.output, assets, manifest)
    print(f"Verified {len(manifest['files'])} files in {args.output.resolve()}")
