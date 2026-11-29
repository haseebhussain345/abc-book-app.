"""Fails if any arm64-v8a native library is not aligned for 16 KB pages.

Usage: python tools/check_16kb.py bin/*.aab
Google Play requires 16 KB support for 64-bit native code in apps targeting API 35+.
"""

import subprocess
import sys
import tempfile
import zipfile

REQUIRED = 0x4000  # 16 KB


def is_elf(path):
    with open(path, "rb") as f:
        return f.read(4) == b"\x7fELF"


def load_alignments(path):
    out = subprocess.run(
        ["readelf", "-lW", path], capture_output=True, text=True, check=True
    ).stdout
    aligns = []
    for line in out.splitlines():
        parts = line.split()
        if parts and parts[0] == "LOAD":
            aligns.append(int(parts[-1], 16))
    return aligns


def main(paths):
    if not paths:
        print("No files given.")
        return 2
    checked = 0
    bad = []
    skipped = []
    for path in paths:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if not name.endswith(".so") or "/arm64-v8a/" not in "/" + name:
                    continue
                with tempfile.TemporaryDirectory() as tmp:
                    local = archive.extract(name, tmp)
                    if not is_elf(local):
                        # Some ".so" files (for example libpybundle.so) are zip
                        # archives of Python files, not native code. Skip them.
                        skipped.append(name)
                        continue
                    aligns = load_alignments(local)
                checked += 1
                if not aligns or any(a < REQUIRED for a in aligns):
                    bad.append("%s (%s)" % (name, ", ".join(hex(a) for a in aligns) or "no LOAD segments"))
    for name in skipped:
        print("Skipped (not native code): " + name)
    if checked == 0:
        print("FAILED: no arm64-v8a native libraries found to check.")
        return 1
    if bad:
        print("FAILED: these libraries are not 16 KB aligned:")
        for item in bad:
            print("  " + item)
        return 1
    print("OK: %d arm64-v8a libraries are 16 KB aligned." % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
