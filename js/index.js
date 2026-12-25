// Reads public grades from https://litmiq.com/api/scan. No key, no dependencies.
export const GRADES = ["A+", "A", "B", "C", "D", "F"];
export const TOOL_NAME = "litmiq_grade";
export const TOOL_DESCRIPTION = "Look up the Litmiq security grade (A+ to F) of an MCP server or AI agent repository before connecting to it. Input is a public GitHub repository as owner/repo.";
const REPO = /^(?:https?:\/\/(?:www\.)?github\.com\/)?([A-Za-z0-9][A-Za-z0-9-]{0,38})\/([A-Za-z0-9._-]{1,100}?)(?:\.git)?\/?$/;

export class GuardError extends Error { constructor(m) { super(m); this.name = new.target.name; } }
/** No grade could be read: network trouble, rate limit, or the repository is not public. */
export class LitmiqUnavailable extends GuardError {}
/** The grade is known and does not meet the policy. */
export class UnsafeServerError extends GuardError { constructor(m, grade) { super(m); this.grade = grade; } }

export function normalizeRepo(repo) {
  const m = REPO.exec(String(repo ?? "").trim());
  if (!m || m[2] === "." || m[2] === "..") throw new TypeError("Use a public GitHub repository as owner/repo");
  return m[1] + "/" + m[2];
}
const checkMin = g => { if (!GRADES.includes(g)) throw new TypeError("minGrade must be one of " + GRADES.join(", ")); };

export async function getGrade(repo, { timeoutMs = 30000, api = globalThis.process?.env?.LITMIQ_API || "https://litmiq.com" } = {}) {
  const full = normalizeRepo(repo);
  let r, d;
  try {
    r = await fetch(api.replace(/\/+$/, "") + "/api/scan?repo=" + encodeURIComponent(full), { headers: { Accept: "application/json", "User-Agent": "litmiq-guard-js/1.0" }, signal: AbortSignal.timeout(timeoutMs) });
    d = await r.json();
  } catch (e) { throw new LitmiqUnavailable("No grade for " + full + ": " + (e?.name || "network error")); }
  if (!r.ok) throw new LitmiqUnavailable("No grade for " + full + ": " + (d?.message || "HTTP " + r.status));
  const s = d?.severity_counts;
  if (!GRADES.includes(d?.grade) || !Number.isFinite(d.score) || !s || !["critical", "high", "medium", "low"].every(k => Number.isInteger(s[k])))
    throw new LitmiqUnavailable("No grade for " + full + ": unexpected answer from Litmiq");
  return { repo: d.full_name, grade: d.grade, score: d.score, critical: s.critical, high: s.high, medium: s.medium, low: s.low, scorecardUrl: d.scorecard_url || "", scannedAt: d.scanned_at || "", findings: d.findings || [] };
}

/** Returns the reason a grade fails the policy, or null when it passes. */
export function evaluate(g, { minGrade = "B", allowCritical = false } = {}) {
  checkMin(minGrade);
  if (GRADES.indexOf(g.grade) > GRADES.indexOf(minGrade)) return `${g.repo} has Litmiq grade ${g.grade} (${g.score}/100), below the required ${minGrade}. ${g.scorecardUrl}`.trim();
  if (g.critical && !allowCritical) return `${g.repo} has ${g.critical} critical finding${g.critical === 1 ? "" : "s"}. ${g.scorecardUrl}`.trim();
  return null;
}

/** Throws UnsafeServerError or LitmiqUnavailable unless the repository meets the policy. Fails closed. */
export async function requireGrade(repo, options = {}) {
  checkMin(options.minGrade ?? "B");
  const g = await getGrade(repo, options), why = evaluate(g, options);
  if (why) throw new UnsafeServerError(why, g);
  return g;
}

/** Keeps only the MCP servers whose source repository meets the policy. A server without an entry in repos is dropped. */
export async function safeServers(servers, repos, { onBlock, ...options } = {}) {
  checkMin(options.minGrade ?? "B");
  const keep = {};
  await Promise.all(Object.keys(servers).map(async name => {
    try {
      if (!Object.hasOwn(repos, name)) throw new GuardError("no source repository given, so it was not checked");
      await requireGrade(repos[name], options);
      keep[name] = servers[name];
    } catch (e) { onBlock?.(name, e.message); }
  }));
  return Object.fromEntries(Object.keys(servers).filter(n => Object.hasOwn(keep, n)).map(n => [n, keep[n]]));
}

/** Plain text for a model. Never throws. Contains no text taken from the scanned repository. */
export async function gradeSummary(repo, options) {
  let g;
  try { g = await getGrade(repo, options); } catch (e) { return "No Litmiq grade available, so treat this server as unchecked. " + e.message; }
  return [`${g.repo}: Litmiq grade ${g.grade}, ${g.score}/100.`, `Findings: ${g.critical} critical, ${g.high} high, ${g.medium} medium, ${g.low} low.`,
    ...g.findings.slice(0, 5).map(f => `- ${f.severity}: ${f.title} (${f.rule_id})`), "Scorecard: " + g.scorecardUrl,
    "Static review signals, not proof that a server is safe or exploitable."].join("\n");
}
