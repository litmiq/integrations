# Kubernetes policies

Label MCP server pods and name their source:

```yaml
metadata:
  labels:
    litmiq.com/mcp-server: "true"
  annotations:
    litmiq.com/repo: github/github-mcp-server
```

## Kyverno

Uses the CEL based ValidatingPolicy. Tested with Kyverno 1.20.

```bash
base=https://raw.githubusercontent.com/litmiq/integrations/v1.0.0/kubernetes/kyverno
kubectl apply -f $base/litmiq-grades.yaml -f $base/require-litmiq-grade.yaml
```

The first file keeps the public index in memory and refreshes it every hour. The second reports pods whose repository has no grade of B or better. It starts in Audit. Change `validationActions` to `[Deny]` to block them:

```text
admission webhook "vpol.validate.kyverno.svc-fail" denied the request: Policy require-litmiq-grade failed:
MCP server source "litmiq-example/not-in-the-index" has no passing Litmiq grade
```

## OPA and Conftest

```bash
curl -fsSLo litmiq-index.json https://litmiq.com/api/v1/index.json
conftest test deployment.yaml --policy opa/litmiq.rego --data litmiq-index.json
```

The policy answers with one line for each problem, here for a pod named mcp:

```text
mcp: acme/unknown is not in the Litmiq index. Scan it at https://litmiq.com/
```

Both cover repositories in the public Litmiq index. The annotation is a statement by whoever deploys the workload. Litmiq does not check that an image was built from that repository.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
