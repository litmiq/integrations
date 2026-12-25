# litmiq-guard for Python

Checks the [Litmiq](https://litmiq.com/) grade of an MCP server before your agent connects to it. The core has no dependencies. Python 3.10 or later.

```bash
pip install "litmiq-guard @ git+https://github.com/litmiq/integrations@v1.0.0#subdirectory=python"
```

## Check before you connect

```python
from litmiq_guard import arequire_grade, safe_servers

await arequire_grade("github/github-mcp-server", "B")   # raises UnsafeServerError or LitmiqUnavailable

servers = safe_servers(
    {"github": {"url": "https://example.com/mcp"}},
    {"github": "github/github-mcp-server"},              # server name to source repository
    min_grade="A",
    on_block=lambda name, reason: print("blocked", name, reason),
)
```

`safe_servers` works with the connection mappings that LangChain, LlamaIndex, CrewAI and other MCP clients accept. A server without a source repository is dropped, because it was never checked.

### OpenAI Agents SDK

```python
from agents import Agent
from agents.mcp import MCPServerStdio
from litmiq_guard import arequire_grade

await arequire_grade("modelcontextprotocol/servers", "B")
async with MCPServerStdio(params={"command": "npx", "args": ["-y", "@modelcontextprotocol/server-everything"]}) as server:
    agent = Agent(name="Assistant", mcp_servers=[server])
```

## As a tool for your agent

```python
from litmiq_guard.langchain import litmiq_grade_tool      # LangChain and LangGraph: tools=[litmiq_grade_tool()]
from litmiq_guard.llamaindex import litmiq_grade_tool     # LlamaIndex: tools=[litmiq_grade_tool()]
from litmiq_guard.crewai import LitmiqGradeTool           # CrewAI: tools=[LitmiqGradeTool()]
from litmiq_guard.openai_agents import litmiq_grade       # OpenAI Agents SDK: tools=[litmiq_grade]
```

The tool answers in plain text:

```text
github/github-mcp-server: Litmiq grade A, 90/100.
Findings: 0 critical, 1 high, 0 medium, 0 low.
- high: Go exec.Command runs a shell or a non-literal program (EXEC-010)
Scorecard: https://litmiq.com/score/github/github-mcp-server/
Static review signals, not proof that a server is safe or exploitable.
```

A tool only informs the model. To enforce a minimum, call `require_grade` in your code before you connect. The answer never includes text from the scanned repository, so it cannot carry a prompt injection from there.

## Command line

```bash
litmiq-guard --repo modelcontextprotocol/servers --min-grade B -- npx -y @modelcontextprotocol/server-everything
```

```text
litmiq-guard: allowed. modelcontextprotocol/servers has grade B (83/100). https://litmiq.com/score/modelcontextprotocol/servers/
```

Exit codes: 2 the policy is not met, 3 no grade could be read, 64 wrong options.

Litmiq grades are static review signals from public source code. They describe the default branch of a repository, not a specific package version, and they are not proof that a server is safe or exploitable. Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
