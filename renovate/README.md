# Renovate

Adds a Litmiq column to pull requests that update packages with `mcp` or `modelcontextprotocol` in the name and a public GitHub source.

```json
{ "extends": ["config:recommended", "github>litmiq/integrations//renovate/litmiq#v1.0.0"] }
```

Renovate adds this to the row of each matching package:

```markdown
[![Litmiq grade](https://litmiq.com/badge/modelcontextprotocol/typescript-sdk.svg)](https://litmiq.com/score/modelcontextprotocol/typescript-sdk/)
```

The badge shows a question mark for repositories that are not in the index. The grade describes the default branch, not the version in the pull request.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
