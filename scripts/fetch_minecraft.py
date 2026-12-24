#!/usr/bin/env python3
"""Fetch the official Minecraft 1.21.1 files from Mojang's public servers.

    python scripts/fetch_minecraft.py --minecraft-dir .minecraft

The repository holds no game code and no assets. This script downloads the
client JAR, the libraries and (optionally) the asset store for the version in
port_version.json, checks every SHA-1 and writes them in the launcher layout
the build expects. It does not need a Mojang account: these files are served
publicly.

Modeled on axolotl-client's scripts/fetch_minecraft.py.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
ASSETS = "https://resources.download.minecraft.net/%s/%s"


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get(url, path, want_sha1=None, size=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and (not size or path.stat().st_size == size) \
            and (not want_sha1 or sha1(path) == want_sha1):
        return "cached"
    part = path.with_name(path.name + ".part")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(part, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            if size and part.stat().st_size != size:
                raise ValueError("size")
            if want_sha1 and sha1(part) != want_sha1:
                raise ValueError("sha1")
            os.replace(part, path)
            return "ok"
        except Exception as error:  # retry any download problem
            if attempt == 3:
                raise SystemExit("failed to download %s: %s" % (url, error))
    return "failed"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minecraft-dir", default=str(REPO / ".minecraft"))
    parser.add_argument("--version", default=None)
    parser.add_argument("--jobs", type=int, default=16)
    parser.add_argument("--skip-assets", action="store_true",
                        help="download only the client jar, libraries and asset index")
    args = parser.parse_args()

    pinned = json.loads((REPO / "port_version.json").read_text())
    version = args.version or pinned["version"]
    root = Path(args.minecraft_dir).resolve()

    with urllib.request.urlopen(MANIFEST, timeout=120) as r:
        manifest = json.load(r)
    entry = next((v for v in manifest["versions"] if v["id"] == version), None)
    if entry is None:
        raise SystemExit("version %s is not in Mojang's manifest" % version)
    with urllib.request.urlopen(entry["url"], timeout=120) as r:
        meta = json.load(r)

    version_dir = root / "versions" / version
    version_dir.mkdir(parents=True, exist_ok=True)
    (version_dir / (version + ".json")).write_text(json.dumps(meta, indent=1))

    client = meta["downloads"]["client"]
    print("client:", get(client["url"], version_dir / (version + ".jar"),
                         client["sha1"], client["size"]), flush=True)
    if version == pinned["version"] and client["sha1"] != pinned["client_sha1"]:
        raise SystemExit("client sha1 %s does not match port_version.json" % client["sha1"])

    jobs = []
    for lib in meta["libraries"]:
        artifact = lib.get("downloads", {}).get("artifact")
        if artifact:
            jobs.append((artifact["url"], root / "libraries" / artifact["path"],
                         artifact["sha1"], artifact["size"]))

    index = meta["assetIndex"]
    index_path = root / "assets" / "indexes" / (index["id"] + ".json")
    print("asset index:", get(index["url"], index_path, index["sha1"], index["size"]), flush=True)
    objects = json.loads(index_path.read_text())["objects"]
    print("asset objects:", len(objects), flush=True)
    if not args.skip_assets:
        for obj in objects.values():
            digest = obj["hash"]
            jobs.append((ASSETS % (digest[:2], digest),
                         root / "assets" / "objects" / digest[:2] / digest,
                         digest, obj["size"]))

    print("downloads:", len(jobs), "files", flush=True)
    failures = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(get, *job) for job in jobs]
        for i, future in enumerate(futures, 1):
            try:
                future.result()
            except SystemExit as error:
                failures.append(str(error))
            if i % 500 == 0:
                print("  %d/%d" % (i, len(jobs)), flush=True)

    (root / "fetched.json").write_text(json.dumps({
        "version": version,
        "clientSha1": client["sha1"],
        "clientSize": client["size"],
        "assets": index["id"],
        "assetsDownloaded": not args.skip_assets,
        "libraries": sum(1 for lib in meta["libraries"]
                         if lib.get("downloads", {}).get("artifact")),
    }, indent=2))
    if failures:
        print("\n".join(failures), file=sys.stderr)
        raise SystemExit(1)
    print("done:", root, flush=True)


if __name__ == "__main__":
    main()
