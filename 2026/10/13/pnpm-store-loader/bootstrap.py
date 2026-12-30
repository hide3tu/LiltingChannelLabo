#!/usr/bin/env python3
"""Download pinned toolchains into a private work directory; change no global tools."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile
import urllib.request

NODE_VERSION = "26.10.0"
PNPM_VERSION = "12.11.2"


def download(url, target):
    if not target.exists():
        with urllib.request.urlopen(url, timeout=60) as response, target.open("wb") as out:
            shutil.copyfileobj(response, out)
    return target.read_bytes()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("work_dir", type=Path)
    parser.add_argument("--node-version", default=NODE_VERSION)
    parser.add_argument("--toolchain-file", default="toolchain.json")
    args = parser.parse_args()
    work = args.work_dir.resolve()
    downloads = work / "downloads"
    tools = work / "tools"
    downloads.mkdir(parents=True, exist_ok=True)
    tools.mkdir(exist_ok=True)

    node_version = args.node_version
    name = f"node-v{node_version}-darwin-arm64.tar.gz"
    base = f"https://nodejs.org/dist/v{node_version}/"
    sums = urllib.request.urlopen(base + "SHASUMS256.txt", timeout=30).read().decode()
    expected = next(line.split()[0] for line in sums.splitlines() if line.split()[-1] == name)
    archive = downloads / name
    data = download(base + name, archive)
    assert hashlib.sha256(data).hexdigest() == expected, "Node.js checksum mismatch"
    if not (tools / name.removesuffix(".tar.gz")).exists():
        with tarfile.open(archive) as tar:
            tar.extractall(tools, filter="data")
    print(f"Node.js {node_version}: SHA-256 verified", flush=True)

    metadata_url = f"https://registry.npmjs.org/@pnpm/exe.darwin-arm64/{PNPM_VERSION}"
    metadata = json.load(urllib.request.urlopen(metadata_url, timeout=30))
    archive = downloads / f"pnpm-{PNPM_VERSION}-darwin-arm64.tgz"
    data = download(metadata["dist"]["tarball"], archive)
    expected = metadata["dist"]["integrity"].removeprefix("sha512-")
    assert base64.b64encode(hashlib.sha512(data).digest()).decode() == expected, "pnpm SRI mismatch"
    dest = tools / f"pnpm-{PNPM_VERSION}"
    dest.mkdir(exist_ok=True)
    with tarfile.open(archive) as tar:
        tar.extractall(dest, filter="data")
    bins = [p for p in dest.rglob("pnpm") if p.is_file()]
    assert len(bins) == 1, bins
    bins[0].chmod(0o755)
    bindir = tools / "bin"
    bindir.mkdir(exist_ok=True)
    link = bindir / "pnpm"
    if not link.exists():
        link.symlink_to(bins[0])
    print(f"pnpm {PNPM_VERSION}: SHA-512 SRI verified", flush=True)
    toolchain = {
        "node": str(tools / f"node-v{node_version}-darwin-arm64/bin/node"),
        "pnpm": str(link),
        "node_sha256": hashlib.sha256((downloads / name).read_bytes()).hexdigest(),
        "pnpm_integrity": metadata["dist"]["integrity"],
    }
    (work / args.toolchain_file).write_text(json.dumps(toolchain, indent=2) + "\n")


if __name__ == "__main__":
    main()
