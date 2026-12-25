# n8n

## Watch grades every day

Import [watch-mcp-grades.json](watch-mcp-grades.json) in n8n (Workflows, Import from URL). Edit the repository list in the node "Your servers", replace the last node with Slack, email or a ticket, then activate it. It uses built in nodes only. A manual run shows the current grades. An active workflow passes on a message only when a grade changes, and then previous_grade is filled in. One item from a manual run:

```json
{
  "repo": "modelcontextprotocol/servers",
  "grade": "B",
  "score": 83,
  "previous_grade": null,
  "scorecard_url": "https://litmiq.com/score/modelcontextprotocol/servers/",
  "message": "modelcontextprotocol/servers: Litmiq grade B (83/100). 0 critical, 1 high findings. https://litmiq.com/score/modelcontextprotocol/servers/"
}
```

## Litmiq node

[node](node) is a community node with one operation, Get Grade. It also works as a tool for n8n agents. It is not on npm yet. To try it on a self hosted instance, build it with `npm install && npm run build` and follow the n8n guide for private nodes.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
