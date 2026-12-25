#!/usr/bin/env python3
"""Sends a Litmiq result to the tools your team already uses. One file, standard library only, Python 3.8+.

  litmiq_notify.py --repo owner/repo --to telegram                       published grade or live scan of a public repository
  litmiq_notify.py --report litmiq-report.json --name my-app --to splunk  result of a scan in your own CI
  litmiq_notify.py --repo a/b --repo c/d --to google-chat --on change --state litmiq-state.json
  litmiq_notify.py --repo a/b --to datadog,loki --dry-run                print what would be sent

--on always | change (grade or finding counts differ from --state, the first run only records) | below (worse than --min-grade)

Settings come from the environment only, so keep them in your CI or scheduler secrets:
  splunk        SPLUNK_HEC_URL (https://host:8088), SPLUNK_HEC_TOKEN, optional SPLUNK_INDEX
  datadog       DD_API_KEY, optional DD_SITE (default datadoghq.com)
  elastic       ELASTIC_URL, ELASTIC_API_KEY, optional ELASTIC_INDEX (default litmiq-findings)
  loki          LOKI_URL, optional LOKI_USER and LOKI_TOKEN
  grafana       GRAFANA_URL, GRAFANA_TOKEN   (adds an annotation)
  sentry        SENTRY_DSN
  telegram      TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
  mattermost    MATTERMOST_WEBHOOK_URL
  google-chat   GOOGLE_CHAT_WEBHOOK_URL
  zulip         ZULIP_URL, ZULIP_BOT_EMAIL, ZULIP_API_KEY, ZULIP_CHANNEL, optional ZULIP_TOPIC
  servicenow    SERVICENOW_INSTANCE (name only), SERVICENOW_USER, SERVICENOW_PASSWORD   (opens an incident)
  asana         ASANA_TOKEN, ASANA_PROJECT   (creates a task)
  notion        NOTION_TOKEN, NOTION_PAGE_ID   (adds a report page under that page)"""
import argparse, base64, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, uuid

GRADES = ["A+", "A", "B", "C", "D", "F"]
SEV = ["critical", "high", "medium", "low"]
DD_SITES = ["datadoghq.com", "us3.datadoghq.com", "us5.datadoghq.com", "datadoghq.eu", "ap1.datadoghq.com", "ap2.datadoghq.com", "uk1.datadoghq.com", "ddog-gov.com", "us2.ddog-gov.com"]
NOTE = "Static review signals, not proof of exploitability."


class Problem(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):  # tokens must never follow a redirect
        return None


def env(k, default=None):
    v = os.environ.get(k) or default
    if v is None:
        raise Problem("set " + k)
    return v


def https(k, host=None):
    v = env(k).rstrip("/")
    u = urllib.parse.urlparse(v)
    if u.scheme != "https" and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1")):
        raise Problem(k + " must be an https URL (http is accepted for localhost only)")
    if host and u.hostname != host:
        raise Problem("%s must be on %s" % (k, host))
    return v


basic = lambda u, p: "Basic " + base64.b64encode((u + ":" + p).encode()).decode()
js = lambda o: json.dumps(o, separators=(",", ":")).encode()
clean = lambda s: re.sub(r"[^\w./ -]", "_", str(s or ""))[:160]      # file names come from the scanned code


# ---------- the result ----------
def shape(d, name=None):
    repo = name or d.get("full_name") or d.get("repo") or "scan"
    s = d["severity_counts"]
    if d["grade"] not in GRADES:
        raise Problem("unexpected grade")
    return {"repo": clean(repo), "grade": d["grade"], "score": d["score"], "counts": {k: int(s.get(k, 0)) for k in SEV}, "url": d.get("scorecard_url") or "",
            "scanned_at": d.get("scanned_at") or "", "scanner_version": d.get("scanner_version") or "",
            "findings": [{"rule_id": f.get("rule_id"), "severity": f.get("severity"), "category": f.get("category"), "title": f.get("title"),
                          "file": clean(f.get("file")), "line": f.get("line"), "fix": f.get("fix")} for f in d.get("findings") or []]}


def fetch(repo):
    url = os.environ.get("LITMIQ_API", "https://litmiq.com") + "/api/scan?repo=" + urllib.parse.quote(repo, safe="")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "litmiq-notify/1.0"}), timeout=60) as r:
            return shape(json.load(r))
    except urllib.error.HTTPError as e:
        raise Problem("no grade for %s (HTTP %d)" % (repo, e.code))
    except (OSError, ValueError, KeyError) as e:
        raise Problem("no grade for %s (%s)" % (repo, type(e).__name__))


def title(r):
    was = r.get("previous")
    return "%s: Litmiq grade %s (%s/100)%s" % (r["repo"], r["grade"], r["score"], ", was " + was if was and was != r["grade"] else "")


def body(r, top=5):
    out = [", ".join("%d %s" % (r["counts"][k], k) for k in SEV) + " findings"]
    for f in r["findings"][:top]:
        out.append("- %s: %s%s" % (f["severity"], f["title"], " (%s%s)" % (f["file"], ":%s" % f["line"] if f["line"] else "") if f["file"] else ""))
    if len(r["findings"]) > top:
        out.append("- and %d more" % (len(r["findings"]) - top))
    return "\n".join(out + ([r["url"]] if r["url"] else []) + [NOTE])


def events(r):
    """One summary event, then one event for each finding, so each can be searched and counted."""
    base = {"repo": r["repo"], "grade": r["grade"], "score": r["score"], "scorecard_url": r["url"], "scanner_version": r["scanner_version"]}
    yield dict(base, type="litmiq.scan", message=title(r), previous_grade=r.get("previous"), **{k + "_count": v for k, v in r["counts"].items()})
    for f in r["findings"][:200]:
        yield dict(base, type="litmiq.finding", message=f["title"], **{k: f[k] for k in ("rule_id", "severity", "category", "file", "line", "fix")})


# ---------- destinations: each returns (url, headers, body bytes) ----------
def splunk(r):
    extra = {"index": os.environ["SPLUNK_INDEX"]} if os.environ.get("SPLUNK_INDEX") else {}
    data = b"\n".join(js(dict({"time": int(time.time()), "source": "litmiq", "sourcetype": "_json", "event": e}, **extra)) for e in events(r))
    return https("SPLUNK_HEC_URL") + "/services/collector/event", {"Authorization": "Splunk " + env("SPLUNK_HEC_TOKEN")}, data


def datadog(r):
    site = env("DD_SITE", "datadoghq.com")
    if site not in DD_SITES:
        raise Problem("DD_SITE must be one of " + ", ".join(DD_SITES))
    status = lambda e: {"critical": "critical", "high": "error", "medium": "warning"}.get(e.get("severity"), "info")
    data = js([dict(e, ddsource="litmiq", service="litmiq", status=status(e), ddtags="repo:%s,grade:%s" % (r["repo"], r["grade"])) for e in events(r)])
    return "https://http-intake.logs.%s/api/v2/logs" % site, {"DD-API-KEY": env("DD_API_KEY")}, data


def elastic(r):
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    data = b"".join(b'{"create":{}}\n' + js(dict(e, **{"@timestamp": now})) + b"\n" for e in events(r))
    return "%s/%s/_bulk" % (https("ELASTIC_URL"), urllib.parse.quote(env("ELASTIC_INDEX", "litmiq-findings"), safe="")), {"Authorization": "ApiKey " + env("ELASTIC_API_KEY"), "Content-Type": "application/x-ndjson"}, data


def loki(r):
    t, streams = time.time_ns(), {}
    for i, e in enumerate(events(r)):
        streams.setdefault((e["type"], e.get("severity") or "info"), []).append([str(t + i), js(e).decode()])
    h = {"Authorization": basic(env("LOKI_USER"), env("LOKI_TOKEN"))} if os.environ.get("LOKI_TOKEN") else {}
    return https("LOKI_URL") + "/loki/api/v1/push", h, js({"streams": [{"stream": {"app": "litmiq", "type": k[0], "severity": k[1]}, "values": v} for k, v in streams.items()]})


def grafana(r):
    return https("GRAFANA_URL") + "/api/annotations", {"Authorization": "Bearer " + env("GRAFANA_TOKEN")}, js({"time": int(time.time() * 1000), "tags": ["litmiq", "grade:" + r["grade"], r["repo"]], "text": title(r) + "\n" + body(r)})


def sentry(r):
    dsn = https("SENTRY_DSN"); u = urllib.parse.urlparse(dsn)
    if not u.username or not re.search(r"/\d+$", u.path):
        raise Problem("SENTRY_DSN is not a valid DSN")
    prefix, project = u.path.rsplit("/", 1); eid = uuid.uuid4().hex
    ev = {"event_id": eid, "timestamp": time.time(), "platform": "other", "logger": "litmiq", "level": "error" if r["counts"]["critical"] or r["counts"]["high"] else "warning",
          "message": {"formatted": title(r)}, "fingerprint": ["litmiq", r["repo"], r["grade"]], "tags": {"litmiq.repo": r["repo"], "litmiq.grade": r["grade"]}, "extra": {"details": body(r), "score": r["score"]}}
    host = u.hostname + (":%d" % u.port if u.port else "")
    return "%s://%s%s/api/%s/envelope/" % (u.scheme, host, prefix, project), {"Content-Type": "application/x-sentry-envelope", "X-Sentry-Auth": "Sentry sentry_version=7, sentry_client=litmiq-notify/1.0, sentry_key=" + u.username}, js({"event_id": eid}) + b"\n" + js({"type": "event"}) + b"\n" + js(ev) + b"\n"


def telegram(r):
    tok = env("TELEGRAM_BOT_TOKEN")
    if not re.match(r"^\d+:[\w-]+$", tok):
        raise Problem("TELEGRAM_BOT_TOKEN is not a valid bot token")
    return "https://api.telegram.org/bot%s/sendMessage" % tok, {}, js({"chat_id": env("TELEGRAM_CHAT_ID"), "text": (title(r) + "\n\n" + body(r))[:4000], "link_preview_options": {"is_disabled": True}})


def mattermost(r):
    return https("MATTERMOST_WEBHOOK_URL"), {}, js({"username": "Litmiq", "text": "**%s**\n\n%s" % (title(r), body(r))})


def google_chat(r):
    return https("GOOGLE_CHAT_WEBHOOK_URL", "chat.googleapis.com"), {}, js({"text": ("*%s*\n%s" % (title(r), body(r)))[:4000]})


def zulip(r):
    data = urllib.parse.urlencode({"type": "stream", "to": env("ZULIP_CHANNEL"), "topic": env("ZULIP_TOPIC", "Litmiq"), "content": ("**%s**\n\n%s" % (title(r), body(r)))[:9000]}).encode()
    return https("ZULIP_URL") + "/api/v1/messages", {"Authorization": basic(env("ZULIP_BOT_EMAIL"), env("ZULIP_API_KEY")), "Content-Type": "application/x-www-form-urlencoded"}, data


def servicenow(r):
    inst = env("SERVICENOW_INSTANCE")
    if not re.match(r"^[a-z0-9-]+$", inst):
        raise Problem("SERVICENOW_INSTANCE is the name before .service-now.com")
    urgency = "1" if r["counts"]["critical"] else "2" if r["counts"]["high"] else "3"
    return "https://%s.service-now.com/api/now/table/incident" % inst, {"Authorization": basic(env("SERVICENOW_USER"), env("SERVICENOW_PASSWORD"))}, js({"short_description": title(r)[:160], "description": body(r, 25), "urgency": urgency, "correlation_id": "litmiq:" + r["repo"]})


def asana(r):
    return "https://app.asana.com/api/1.0/tasks", {"Authorization": "Bearer " + env("ASANA_TOKEN")}, js({"data": {"name": title(r), "notes": body(r, 25), "projects": [env("ASANA_PROJECT")]}})


def notion(r):
    text = lambda s: [{"type": "text", "text": {"content": s[:1900]}}]
    lines = body(r, 40).split("\n")
    blocks = [{"object": "block", "type": "bulleted_list_item", "bulleted_list_item": {"rich_text": text(l[2:])}} if l.startswith("- ") else {"object": "block", "type": "paragraph", "paragraph": {"rich_text": text(l)}} for l in lines]
    return "https://api.notion.com/v1/pages", {"Authorization": "Bearer " + env("NOTION_TOKEN"), "Notion-Version": "2025-09-03"}, js({"parent": {"type": "page_id", "page_id": env("NOTION_PAGE_ID")}, "properties": {"title": {"title": text(title(r))}}, "children": blocks})


TO = {"splunk": splunk, "datadog": datadog, "elastic": elastic, "loki": loki, "grafana": grafana, "sentry": sentry, "telegram": telegram, "mattermost": mattermost,
      "google-chat": google_chat, "zulip": zulip, "servicenow": servicenow, "asana": asana, "notion": notion}


def deliver(name, r):
    url, headers, data = TO[name](r)
    h = dict({"Content-Type": "application/json", "User-Agent": "litmiq-notify/1.0"}, **headers)
    for i in range(3):
        try:
            with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url, data=data, headers=h, method="POST"), timeout=30) as res:
                answer = res.read(2_000_000)
            if name == "elastic" and json.loads(answer).get("errors"):
                raise Problem("elastic refused some documents, check the index mapping")
            return
        except urllib.error.HTTPError as e:
            # A POST is repeated only when the service says it was not accepted, so nothing is sent twice.
            if e.code not in (429, 503) or i == 2:
                raise Problem("%s answered HTTP %d" % (name, e.code))
        except (OSError, ValueError) as e:      # the address is left out on purpose, it can hold a token
            raise Problem("%s could not be reached (%s)" % (name, type(e).__name__))
        time.sleep(2 * (i + 1))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repo", action="append", default=[], help="public GitHub repository, repeatable")
    p.add_argument("--report", help="litmiq-report.json from the scanner")
    p.add_argument("--name", help="name to show for --report")
    p.add_argument("--to", required=True, help="comma separated: " + ", ".join(TO))
    p.add_argument("--on", choices=["always", "change", "below"], default="always")
    p.add_argument("--min-grade", choices=GRADES, default="B")
    p.add_argument("--state", help="file that remembers the last result, needed for --on change")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    dest = [x.strip() for x in a.to.split(",") if x.strip()]
    bad = [x for x in dest if x not in TO]
    if bad or not dest: p.error("unknown destination: " + ", ".join(bad))
    if not a.repo and not a.report: p.error("give --repo or --report")
    if a.on == "change" and not a.state: p.error("--on change needs --state")
    state, failed = {}, 0
    if a.state and os.path.exists(a.state):
        with open(a.state) as f: state = json.load(f)
    say = lambda s: print("litmiq-notify: " + s, file=sys.stderr)
    jobs = [("repo", x) for x in a.repo] + ([("report", a.report)] if a.report else [])
    for kind, x in jobs:
        try:
            if kind == "repo":
                r = fetch(x)
            else:
                with open(x) as f: r = shape(json.load(f), a.name)
        except (Problem, OSError, ValueError, KeyError) as e:
            say(str(e)); failed = 1; continue
        now, old = {"grade": r["grade"], "counts": r["counts"]}, state.get(r["repo"])
        r["previous"] = (old or {}).get("grade")
        send = {"always": True, "change": bool(old) and old != now, "below": GRADES.index(r["grade"]) > GRADES.index(a.min_grade)}[a.on]
        ok = True
        for d in dest if send else []:
            if a.dry_run:
                print("[%s] %s\n%s\n" % (d, title(r), body(r))); continue
            try:
                deliver(d, r); say("%s sent to %s" % (r["repo"], d))
            except Problem as e:
                say(str(e)); ok, failed = False, 1
        if not send:
            say("%s: grade %s, nothing to send" % (r["repo"], r["grade"]))
        if ok and not a.dry_run:      # a failed delivery is tried again next time
            state[r["repo"]] = now
    if a.state and not a.dry_run:
        with open(a.state + ".tmp", "w") as f: json.dump(state, f, indent=1, sort_keys=True)
        os.replace(a.state + ".tmp", a.state)
    return failed


if __name__ == "__main__":
    sys.exit(main())
