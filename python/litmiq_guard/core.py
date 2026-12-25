"""Standard library only. Reads public grades from https://litmiq.com/api/scan. No key needed."""
from __future__ import annotations

import asyncio
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

GRADES = ("A+", "A", "B", "C", "D", "F")
API = "https://litmiq.com"
_REPO = re.compile(r"^(?:https?://(?:www\.)?github\.com/)?([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?$")


class GuardError(Exception):
    """Base class. Catch this to treat every guard problem the same way."""


class LitmiqUnavailable(GuardError):
    """No grade could be read: network trouble, rate limit, or the repository is not public."""


class UnsafeServerError(GuardError):
    """The grade is known and does not meet the policy."""

    def __init__(self, message: str, grade: "Grade"):
        super().__init__(message)
        self.grade = grade


@dataclass(frozen=True)
class Grade:
    repo: str
    grade: str
    score: int
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    scorecard_url: str = ""
    scanned_at: str = ""
    findings: list = field(default_factory=list, repr=False)


def normalize_repo(repo: str) -> str:
    m = _REPO.match((repo or "").strip())
    if not m or m.group(2) in (".", ".."):
        raise ValueError("Use a public GitHub repository as owner/repo")
    return f"{m.group(1)}/{m.group(2)}"


def get_grade(repo: str, *, timeout: float = 30) -> Grade:
    """Published grade for repositories in the Litmiq index, or a live static scan for any other public GitHub repository."""
    full = normalize_repo(repo)
    url = os.environ.get("LITMIQ_API", API).rstrip("/") + "/api/scan?repo=" + urllib.parse.quote(full, safe="")
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "litmiq-guard-python/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        try:
            why = json.load(e).get("message")
        except Exception:
            why = None
        raise LitmiqUnavailable(f"No grade for {full}: {why or f'HTTP {e.code}'}") from None
    except (OSError, ValueError) as e:
        raise LitmiqUnavailable(f"No grade for {full}: {type(e).__name__}") from None
    try:
        if d["grade"] not in GRADES:
            raise ValueError
        s = d["severity_counts"]
        return Grade(d["full_name"], d["grade"], int(d["score"]), *(int(s[k]) for k in ("critical", "high", "medium", "low")),
                     scorecard_url=d.get("scorecard_url") or "", scanned_at=d.get("scanned_at") or "", findings=d.get("findings") or [])
    except (KeyError, TypeError, ValueError):
        raise LitmiqUnavailable(f"No grade for {full}: unexpected answer from Litmiq") from None


def evaluate(g: Grade, min_grade: str = "B", allow_critical: bool = False) -> str | None:
    """Returns the reason a grade fails the policy, or None when it passes."""
    if min_grade not in GRADES:
        raise ValueError("min_grade must be one of " + ", ".join(GRADES))
    if GRADES.index(g.grade) > GRADES.index(min_grade):
        return f"{g.repo} has Litmiq grade {g.grade} ({g.score}/100), below the required {min_grade}. {g.scorecard_url}".strip()
    if g.critical and not allow_critical:
        return f"{g.repo} has {g.critical} critical finding{'s' if g.critical != 1 else ''}. {g.scorecard_url}".strip()
    return None


def require_grade(repo: str, min_grade: str = "B", *, allow_critical: bool = False, timeout: float = 30) -> Grade:
    """Raises UnsafeServerError or LitmiqUnavailable unless the repository meets the policy. Fails closed."""
    if min_grade not in GRADES:
        raise ValueError("min_grade must be one of " + ", ".join(GRADES))
    g = get_grade(repo, timeout=timeout)
    why = evaluate(g, min_grade, allow_critical)
    if why:
        raise UnsafeServerError(why, g)
    return g


async def arequire_grade(repo: str, min_grade: str = "B", **kw) -> Grade:
    return await asyncio.to_thread(require_grade, repo, min_grade, **kw)


def safe_servers(servers: dict, repos: dict, min_grade: str = "B", *, on_block=None, **kw) -> dict:
    """Keeps only the MCP connections whose source repository meets the policy.

    servers: the connection mapping you give to an MCP client, by server name.
    repos:   server name to owner/repo. A server without an entry is dropped, because it was never checked.
    on_block(name, reason) is called for every server that is dropped.
    """
    keep = {}
    for name, conn in servers.items():
        try:
            if name not in repos:
                raise GuardError("no source repository given, so it was not checked")
            require_grade(repos[name], min_grade, **kw)
            keep[name] = conn
        except (GuardError, ValueError) as e:
            if isinstance(e, ValueError) and min_grade not in GRADES:
                raise
            if on_block:
                on_block(name, str(e))
    return keep


def grade_summary(repo: str) -> str:
    """Plain text for a model. Never raises, so an agent gets a usable answer. Contains no text taken from the scanned repository."""
    try:
        g = get_grade(repo)
    except (GuardError, ValueError) as e:
        return f"No Litmiq grade available, so treat this server as unchecked. {e}"
    out = [f"{g.repo}: Litmiq grade {g.grade}, {g.score}/100.",
           f"Findings: {g.critical} critical, {g.high} high, {g.medium} medium, {g.low} low."]
    out += [f"- {f.get('severity')}: {f.get('title')} ({f.get('rule_id')})" for f in g.findings[:5]]
    out.append(f"Scorecard: {g.scorecard_url}")
    out.append("Static review signals, not proof that a server is safe or exploitable.")
    return "\n".join(out)
