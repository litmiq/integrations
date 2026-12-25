#!/usr/bin/env python3
"""Runs the open source Litmiq scanner on the checked out code. Used by every CI template in this folder. Python 3.8+, no packages.

Downloads three files of litmiq/mcp-security-scanner at one fixed commit, verifies their SHA-256, runs the scan in place.
Your code is read locally and is never uploaded.

Settings (environment): LITMIQ_PATH=.  LITMIQ_THRESHOLD=70  LITMIQ_ALLOW_CRITICAL=false  LITMIQ_OUT=litmiq-results
Writes litmiq-report.json, litmiq-report.md and litmiq-results.sarif to LITMIQ_OUT. Exit code 1 means the threshold was not met."""
import hashlib, os, subprocess, sys, tempfile, time, urllib.request

COMMIT = "5782568ee65c83cafec43d32d8fa6f9b845de9e7"  # litmiq/mcp-security-scanner v1.1.2
FILES = {
    "litmiq_scan.py": "333e61ba2fe311904973c9942315c3d55ec4a762e6fe6fa44715e2469e394f34",
    "scanner.py": "8f1ac3bb5bb76e3d6847b44761977615bf0264b81dbd6a199037541cf90ded96",
    "badge.py": "7b7b0588416541f706f475d1ba0b733fe9b40bfc99d14e1b4daa072944a0a90c",
}


def fetch(name):
    url = "https://raw.githubusercontent.com/litmiq/mcp-security-scanner/%s/%s" % (COMMIT, name)
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read()
        except OSError as e:
            if i == 3:
                sys.exit("litmiq: could not download the scanner: %s" % e)
            time.sleep(2 ** i)


def main():
    env = lambda k, d: os.environ.get(k) or d
    path, out = env("LITMIQ_PATH", "."), env("LITMIQ_OUT", "litmiq-results")
    if not os.path.isdir(path):
        sys.exit("litmiq: LITMIQ_PATH is not a directory: " + path)
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, digest in FILES.items():
            data = fetch(name)
            if hashlib.sha256(data).hexdigest() != digest:
                sys.exit("litmiq: checksum mismatch for %s, nothing was run" % name)
            with open(os.path.join(tmp, name), "wb") as f:
                f.write(data)
        cmd = [sys.executable, os.path.join(tmp, "litmiq_scan.py"), path, "--threshold", env("LITMIQ_THRESHOLD", "70"), "--format", "all"]
        for flag, name in (("--json-out", "litmiq-report.json"), ("--md-out", "litmiq-report.md"), ("--sarif-out", "litmiq-results.sarif")):
            cmd += [flag, os.path.join(out, name)]
        if env("LITMIQ_ALLOW_CRITICAL", "false").lower() == "true":
            cmd.append("--allow-critical")
        sys.exit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
