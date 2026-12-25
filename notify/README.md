# Send grades to your tools

`litmiq_notify.py` is one file with no dependencies. Run it from CI or on a schedule.

```bash
curl -fsSLO https://raw.githubusercontent.com/litmiq/integrations/v1.0.0/notify/litmiq_notify.py
export GOOGLE_CHAT_WEBHOOK_URL="https://chat.googleapis.com/v1/spaces/..."
python3 litmiq_notify.py --repo github/github-mcp-server --to google-chat --on change --state litmiq-state.json
```

| Destination | Settings |
| --- | --- |
| `splunk` | `SPLUNK_HEC_URL`, `SPLUNK_HEC_TOKEN` |
| `datadog` | `DD_API_KEY`, `DD_SITE` |
| `elastic` | `ELASTIC_URL`, `ELASTIC_API_KEY` |
| `loki` | `LOKI_URL`, `LOKI_USER`, `LOKI_TOKEN` |
| `grafana` | `GRAFANA_URL`, `GRAFANA_TOKEN` |
| `sentry` | `SENTRY_DSN` |
| `telegram` | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` |
| `mattermost` | `MATTERMOST_WEBHOOK_URL` |
| `google-chat` | `GOOGLE_CHAT_WEBHOOK_URL` |
| `zulip` | `ZULIP_URL`, `ZULIP_BOT_EMAIL`, `ZULIP_API_KEY`, `ZULIP_CHANNEL` |
| `servicenow` | `SERVICENOW_INSTANCE`, `SERVICENOW_USER`, `SERVICENOW_PASSWORD` |
| `asana` | `ASANA_TOKEN`, `ASANA_PROJECT` |
| `notion` | `NOTION_TOKEN`, `NOTION_PAGE_ID` |

Give several destinations separated by commas. Use `--report litmiq-report.json --name my-app` for a scan of your own code, and `--dry-run` to see the message first. `--on below --min-grade B` sends only when a grade is worse than B.

Example message:

```text
github/github-mcp-server: Litmiq grade A (90/100)
0 critical, 1 high, 0 medium, 0 low findings
- high: Go exec.Command runs a shell or a non-literal program (cmd/mcpcurl/main.go:388)
https://litmiq.com/score/github/github-mcp-server/
Static review signals, not proof of exploitability.
```

Splunk, Datadog, Elasticsearch and Loki get one `litmiq.scan` event and one `litmiq.finding` event for each finding.

Only https addresses are accepted, redirects are not followed and errors never print an address or token. `--on change` opens a new ServiceNow incident, Asana task or Notion page for each change.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
