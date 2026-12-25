"""litmiq-guard --repo owner/repo [--min-grade B] [-- command args...]

Checks the grade, then starts the MCP server command only when the policy is met. Messages go to stderr, because stdout
belongs to the MCP stdio protocol."""
import argparse
import os
import shutil
import subprocess
import sys

from .core import GRADES, GuardError, LitmiqUnavailable, require_grade


def split(argv):
    """Options first, then the command. The command starts after "--", or at the first plain word, because some launchers drop "--"."""
    i = 0
    while i < len(argv):
        if argv[i] == "--":
            return argv[:i], argv[i + 1:]
        if not argv[i].startswith("-"):
            return argv[:i], argv[i:]
        i += 2 if argv[i] in ("--repo", "--min-grade", "--timeout") else 1
    return argv, []


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    argv, cmd = split(argv)
    p = argparse.ArgumentParser(prog="litmiq-guard", usage="litmiq-guard --repo owner/repo [options] [-- command args...]",
                                description="Start an MCP server only if its source repository meets your minimum Litmiq grade.")
    p.add_argument("--repo", required=True, help="public GitHub repository of the server, as owner/repo")
    p.add_argument("--min-grade", default="B", choices=GRADES)
    p.add_argument("--allow-critical", action="store_true", help="do not block on critical findings alone")
    p.add_argument("--allow-unavailable", action="store_true", help="start the server even if no grade can be read (default: block)")
    p.add_argument("--timeout", type=float, default=30)
    a = p.parse_args(argv)
    say = lambda s: print("litmiq-guard: " + s, file=sys.stderr, flush=True)
    try:
        g = require_grade(a.repo, a.min_grade, allow_critical=a.allow_critical, timeout=a.timeout)
        say(f"allowed. {g.repo} has grade {g.grade} ({g.score}/100). {g.scorecard_url}")
    except LitmiqUnavailable as e:
        if not a.allow_unavailable:
            say(f"blocked. {e}")
            return 3
        say(f"warning, starting unchecked. {e}")
    except GuardError as e:
        say(f"blocked. {e}")
        return 2
    except ValueError as e:
        say(str(e))
        return 64
    if not cmd:
        return 0
    exe = shutil.which(cmd[0])
    if not exe:
        say(f"command not found: {cmd[0]}")
        return 127
    if os.name == "nt":
        return subprocess.call([exe, *cmd[1:]])
    os.execv(exe, [cmd[0], *cmd[1:]])


if __name__ == "__main__":
    sys.exit(main())
