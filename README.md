# Litmiq integrations

[Litmiq](https://litmiq.com/) grades the source code of MCP servers and AI agents from A+ to F. This repository connects those grades to the tools you already use. Everything here is free, MIT licensed and works without a Litmiq account or key.

[![Test](https://github.com/litmiq/integrations/actions/workflows/test.yml/badge.svg)](https://github.com/litmiq/integrations/actions/workflows/test.yml)

| Where | What it does | Folder |
| --- | --- | --- |
| MCP clients, Inspector and gateways | `litmiq-guard` starts a local MCP server only if its grade is good enough | [js](js), [python](python) |
| LangChain, LangGraph, LlamaIndex, CrewAI, OpenAI Agents SDK | Grade lookup tool and a check before connecting | [python](python) |
| Vercel AI SDK, Mastra, OpenAI Agents SDK for JavaScript | The same for TypeScript and JavaScript | [js](js) |
| CircleCI, Bitbucket, Azure Pipelines, Jenkins, Buildkite, Woodpecker, Drone, Argo Workflows, Tekton | Scan your own code and fail the build below a threshold | [ci](ci) |
| OWASP Dependency-Track, DefectDojo | Upload an SBOM or scan findings | [security](security) |
| Splunk, Datadog, Elasticsearch, Grafana, Loki, Sentry | Send grades and findings as events | [notify](notify) |
| Telegram, Mattermost, Google Chat, Zulip | Post a message when a grade changes | [notify](notify) |
| ServiceNow, Asana, Notion | Open an incident, a task or a report page | [notify](notify) |
| Kyverno, OPA and Conftest | Block MCP server workloads without a passing grade | [kubernetes](kubernetes) |
| Terraform and OpenTofu | Stop a plan when a grade is too low | [terraform](terraform) |
| Renovate | Show the grade in dependency pull requests | [renovate](renovate) |
| n8n | Watch grades every day, and a node for your own workflows | [n8n](n8n) |

Using GitHub Actions? The [Litmiq action](https://github.com/litmiq/mcp-security-scanner) is in its own repository. The API is described at [litmiq.com/developers](https://litmiq.com/developers/).

## Quick example

Put `litmiq-guard` in front of any local MCP server in your client's configuration:

```json
{
  "mcpServers": {
    "everything": {
      "command": "npx",
      "args": ["-y", "https://github.com/litmiq/integrations/releases/download/v1.0.0/litmiq-guard-1.0.0.tgz",
               "--repo", "modelcontextprotocol/servers", "--min-grade", "B", "--",
               "npx", "-y", "@modelcontextprotocol/server-everything"]
    }
  }
}
```

If the grade is below B, has a critical finding or cannot be read, the server does not start and the reason is written to the client's log.

## What to know

- Litmiq grades are static review signals from public source code. They describe the default branch of a repository, not a specific package version, and they are not proof that a server is safe or exploitable.
- You name the source repository yourself. Litmiq does not check that a published package or image was built from it.
- Lookups send the repository name to litmiq.com. CI scans run on your machine and upload nothing.
- Tokens are read from environment variables and are sent only to the service they belong to.

## Tests

Every push runs the unit tests, all framework adapters against their current releases, the Terraform module, the OPA policy, Kyverno in a real cluster, and uploads to real Dependency-Track, Loki, Grafana and Elasticsearch containers. The other destinations need an account or a license, so they are tested against their documented request format only.

Found a problem? [Open an issue](https://github.com/litmiq/integrations/issues). For security reports, write to hello@litmiq.com.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
