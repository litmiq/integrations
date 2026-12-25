# n8n-nodes-litmiq

n8n community node that reads the [Litmiq](https://litmiq.com/) security grade of an MCP server or AI agent repository.

**Operation:** Get Grade. Input: a public GitHub repository as owner/repo. Output: grade, score, severity counts, findings and scorecard address. No credentials needed. Can be used as a tool by an AI agent node.

Litmiq grades are static review signals from public source code. They describe the default branch of a repository, not a specific package version, and they are not proof that a server is safe or exploitable. Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
