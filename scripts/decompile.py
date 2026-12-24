#!/usr/bin/env python3
"""Decompile the official Minecraft 1.21.1 client JAR with Vineflower.

    python scripts/decompile.py --jar .minecraft/versions/1.21.1/1.21.1.jar \
        --out work/src --vineflower .tools/vineflower-1.11.2.jar

The output (work/src) is the Java source tree that later steps patch.
It is generated and never committed.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VINEFLOWER_VERSION = "1.11.2"
VINEFLOWER_URL = ("https://repo1.maven.org/maven2/org/vineflower/vineflower/"
                  "1.11.2/vineflower-1.11.2.jar")
VINEFLOWER_SHA256 = "e1e2415e7f78b34960402c4beddfc88e033d7842a23ecd132a8ec2eadd54f6bf"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_vineflower(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and sha256(path) == VINEFLOWER_SHA256:
        return
    print("downloading vineflower %s" % VINEFLOWER_VERSION, flush=True)
    part = path.with_name(path.name + ".part")
    with urllib.request.urlopen(VINEFLOWER_URL, timeout=120) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f)
    if sha256(part) != VINEFLOWER_SHA256:
        raise SystemExit("vineflower sha256 mismatch")
    os.replace(part, path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jar", default=str(REPO / ".minecraft/versions/1.21.1/1.21.1.jar"))
    parser.add_argument("--out", default=str(REPO / "work/src"))
    parser.add_argument("--vineflower", default=str(REPO / ".tools/vineflower-1.11.2.jar"))
    parser.add_argument("--heap", default="6g")
    parser.add_argument("--timeout", type=int, default=2400)
    args = parser.parse_args()

    jar = Path(args.jar)
    out = Path(args.out)
    if not jar.is_file():
        raise SystemExit("client jar not found: %s" % jar)
    ensure_vineflower(args.vineflower)
    out.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(jar) as z:
        classes = [n for n in z.namelist()
                   if n.endswith(".class") and not n.endswith("module-info.class")]
    print("classes in jar:", len(classes), flush=True)

    java = "java"
    if os.environ.get("JAVA_HOME"):
        java = str(Path(os.environ["JAVA_HOME"]) / "bin" / ("java.exe" if os.name == "nt" else "java"))
    cmd = [java, "-Xmx" + args.heap, "-jar", str(args.vineflower),
           "-dgs=1", "-rsy=1", "-log=WARN", str(jar), str(out)]
    print("running:", " ".join(cmd), flush=True)
    started = time.time()
    try:
        code = subprocess.run(cmd, timeout=args.timeout).returncode
    except subprocess.TimeoutExpired:
        print("vineflower timed out after %d s" % args.timeout, file=sys.stderr)
        raise SystemExit(124)
    seconds = time.time() - started
    java_files = list(out.rglob("*.java"))
    print("vineflower exit: %d, seconds: %.1f, java files: %d"
          % (code, seconds, len(java_files)), flush=True)
    if code != 0:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
