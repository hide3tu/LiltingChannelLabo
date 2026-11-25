#!/usr/bin/env python3
"""Trace OAI.* / ComparatorChallenges.* imports from root modules in an openai/math checkout.

Usage: trace_imports.py <repo lean dir> <root module> [<root module> ...]
Writes deps.txt (local module list) and external.txt (non-local import roots) to the cwd,
and prints the module count and total line count.
"""
import re
import sys
from pathlib import Path

lean_dir, roots = Path(sys.argv[1]), sys.argv[2:]
LOCAL = ("OAI", "ComparatorChallenges")
IMPORT_RE = re.compile(r"^(?:public\s+|private\s+)?(?:meta\s+)?import\s+(?:all\s+)?(\S+)")


def mod_path(m):
    return lean_dir / (m.replace(".", "/") + ".lean")


def imports(src):
    src = re.sub(r"/-.*?-/", "", src, flags=re.S)
    out = []
    for line in src.splitlines():
        t = re.sub(r"--.*", "", line).strip()
        if not t or t in ("module", "prelude"):
            continue
        m = IMPORT_RE.match(t)
        if not m:
            break  # header ends at the first non-import command
        out.append(m.group(1))
    return out


seen, external, stack = set(), set(), list(roots)
while stack:
    m = stack.pop()
    if m in seen:
        continue
    seen.add(m)
    for imp in imports(mod_path(m).read_text()):
        if imp.split(".")[0] in LOCAL:
            stack.append(imp)
        else:
            external.add(imp.split(".")[0])

Path("deps.txt").write_text("\n".join(sorted(seen)) + "\n")
Path("external.txt").write_text("\n".join(sorted(external)) + "\n")
lines = sum(len(mod_path(m).read_text().splitlines()) for m in seen)
print(f"modules={len(seen)} lines={lines} external={sorted(external)}")
