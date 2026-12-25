# Terraform and OpenTofu

Stops a plan when an MCP server you deploy has no grade, a grade that is too low or a critical finding. Uses only the official `hashicorp/http` provider.

```hcl
module "mcp_grades" {
  source    = "github.com/litmiq/integrations//terraform?ref=v1.0.0"
  repos     = ["github/github-mcp-server"]
  min_grade = "B"
}

resource "terraform_data" "deploy_mcp_server" {
  input      = "replace this with your real deployment"
  depends_on = [module.mcp_grades]
}
```

```text
Error: Resource postcondition failed
acme/mcp has Litmiq grade D, below the required B. See https://litmiq.com/score/acme/mcp/
```

Output `grades` holds the grade, score and scorecard address of each repository. A repository outside the index is scanned live, so the first plan can take a few seconds longer.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
