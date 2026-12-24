#!/usr/bin/env python3
"""Print a short summary of a TeaVM link log so the Actions log stays readable.

    python scripts/summarize_teavm.py work/teavm-probe.log

The full log is uploaded as a workflow artifact.
"""
import re
import sys
from collections import Counter

PATTERNS = [
    ("not_found", re.compile(r"is not found|was not found|cannot find|NoClassDefFound|ClassNotFound", re.I)),
    ("not_supported", re.compile(r"is not supported|unsupported|not supported", re.I)),
    ("missing", re.compile(r"\bmissing\b", re.I)),
    ("native", re.compile(r"\bnative method\b|\bnative\b", re.I)),
    ("error", re.compile(r"\berror\b|\bexception\b", re.I)),
    ("problem", re.compile(r"\bproblem\b", re.I)),
]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "work/teavm-probe.log"
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    lines = text.splitlines()
    print("=== TeaVM probe log summary ===")
    print("log lines:", len(lines), "log chars:", len(text))

    for marker in ("BUILD SUCCESSFUL", "BUILD FAILED", "What went wrong", "FAILURE:"):
        hits = [l for l in lines if marker in l]
        if hits:
            print("marker:", marker, "x", len(hits), "|", hits[0].strip()[:200])

    counts = Counter()
    problem_lines = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        for name, regex in PATTERNS:
            if regex.search(s):
                counts[name] += 1
                problem_lines.append(s)
                break
    print("pattern counts:", dict(counts))

    # Deduplicate and rank the problem lines; TeaVM repeats the same message.
    unique = Counter(problem_lines)
    print("unique problem lines:", len(unique))
    print("--- most frequent problem lines ---")
    for line, n in unique.most_common(30):
        print("x%-4d %s" % (n, line[:220]))
    print("--- last 40 lines of the log ---")
    for line in lines[-40:]:
        print(line[:220])


if __name__ == "__main__":
    main()
