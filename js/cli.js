#!/usr/bin/env node
// litmiq-guard --repo owner/repo [--min-grade B] [-- command args...]
// Messages go to stderr, because stdout belongs to the MCP stdio protocol.
import { spawn } from "node:child_process";
import { constants } from "node:os";
import { parseArgs } from "node:util";
import { GRADES, LitmiqUnavailable, requireGrade } from "./index.js";

const say = s => process.stderr.write("litmiq-guard: " + s + "\n");
const USAGE = "Usage: litmiq-guard --repo owner/repo [--min-grade " + GRADES.join("|") + "] [--allow-critical] [--allow-unavailable] [-- command args...]";
const argv = process.argv.slice(2);
// Options first, then the command. It starts after "--", or at the first plain word, because some launchers drop "--".
let cut = 0;
while (cut < argv.length && argv[cut] !== "--" && argv[cut].startsWith("-")) cut += ["--repo", "--min-grade"].includes(argv[cut]) ? 2 : 1;
const cmd = argv.slice(argv[cut] === "--" ? cut + 1 : cut);

async function main() {
  let v;
  try {
    v = parseArgs({ args: argv.slice(0, cut), options: { repo: { type: "string" }, "min-grade": { type: "string", default: "B" }, "allow-critical": { type: "boolean" }, "allow-unavailable": { type: "boolean" }, help: { type: "boolean", short: "h" } } }).values;
  } catch (e) { say(e.message); say(USAGE); return 64; }
  if (v.help) { process.stdout.write(USAGE + "\n"); return 0; }
  if (!v.repo) { say(USAGE); return 64; }
  try {
    const g = await requireGrade(v.repo, { minGrade: v["min-grade"], allowCritical: v["allow-critical"] });
    say(`allowed. ${g.repo} has grade ${g.grade} (${g.score}/100). ${g.scorecardUrl}`);
  } catch (e) {
    if (e instanceof TypeError) { say(e.message); return 64; }
    if (!(e instanceof LitmiqUnavailable)) { say("blocked. " + e.message); return 2; }
    if (!v["allow-unavailable"]) { say("blocked. " + e.message); return 3; }
    say("warning, starting unchecked. " + e.message);
  }
  if (!cmd.length) return 0;
  // Windows needs a shell to start npx.cmd. Arguments are then passed through cmd.exe, so they are refused if they hold shell characters.
  const win = process.platform === "win32";
  if (win && cmd.some(a => /[&|<>^"%!\r\n]/.test(a))) { say("the command holds characters that are not safe to pass on Windows"); return 64; }
  const child = win ? spawn(cmd.map(a => /\s/.test(a) ? '"' + a + '"' : a).join(" "), { stdio: "inherit", shell: true }) : spawn(cmd[0], cmd.slice(1), { stdio: "inherit" });
  for (const s of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(s, () => child.kill(s));
  return new Promise(done => {
    child.on("error", e => { say("could not start " + cmd[0] + ": " + (e.code || e.message)); done(127); });
    child.on("exit", (code, sig) => done(code ?? 128 + (constants.signals[sig] || 0)));
  });
}
main().then(c => { process.exitCode = c; });
