module "mcp_grades" {
  source    = "github.com/litmiq/integrations//terraform?ref=v1.0.0"
  repos     = ["github/github-mcp-server"]
  min_grade = "B"
}

# Anything that depends on the module is created only when every grade passes.
resource "terraform_data" "deploy_mcp_server" {
  input      = "replace this with your real deployment"
  depends_on = [module.mcp_grades]
}
