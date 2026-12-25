# litmiq-guard for JavaScript and TypeScript

Checks the [Litmiq](https://litmiq.com/) grade of an MCP server before you connect to it. No dependencies, Node.js 20 or later.

```bash
npm install https://github.com/litmiq/integrations/releases/download/v1.0.0/litmiq-guard-1.0.0.tgz
```

## Start a server only if it passes

```bash
npx litmiq-guard --repo modelcontextprotocol/servers --min-grade B -- npx -y @modelcontextprotocol/server-everything
```

```text
litmiq-guard: allowed. modelcontextprotocol/servers has grade B (83/100). https://litmiq.com/score/modelcontextprotocol/servers/
```

It works in any client that starts local servers with a command, in the MCP Inspector, and in gateways that launch stdio servers. Exit codes: 2 the policy is not met, 3 no grade could be read, 64 wrong options. `--allow-unavailable` starts the server when no grade can be read. The default is to block.

## In code

```js
import { requireGrade, safeServers } from "litmiq-guard";

await requireGrade("github/github-mcp-server", { minGrade: "B" }); // throws UnsafeServerError or LitmiqUnavailable

const servers = await safeServers(
  { github: { url: "https://example.com/mcp" } },
  { github: "github/github-mcp-server" },          // server name to source repository
  { minGrade: "A", onBlock: (name, reason) => console.warn(name, reason) },
);
```

## As a tool for your agent

```js
// Vercel AI SDK
import { litmiqGrade } from "litmiq-guard/ai-sdk";
const result = await generateText({ model, tools: { litmiqGrade }, prompt });

// Mastra
import { litmiqGrade } from "litmiq-guard/mastra";
const agent = new Agent({ id: "reviewer", name: "Reviewer", instructions, model, tools: { litmiqGrade } });

// OpenAI Agents SDK
import { litmiqGrade } from "litmiq-guard/openai-agents";
const agent = new Agent({ name: "Reviewer", tools: [litmiqGrade] });
```

A tool only informs the model. To enforce a minimum, call `requireGrade` in your code before you connect.

Litmiq grades are static review signals from public source code. They describe the default branch of a repository, not a specific package version, and they are not proof that a server is safe or exploitable. Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
