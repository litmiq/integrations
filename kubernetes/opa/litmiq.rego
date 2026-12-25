# Checks Kubernetes manifests in CI with OPA or Conftest, against a downloaded copy of the public Litmiq index.
#   curl -fsSLo litmiq-index.json https://litmiq.com/api/v1/index.json
#   conftest test deployment.yaml --policy litmiq.rego --data litmiq-index.json
package main

import rego.v1

passing_grades := {"A+", "A", "B"}

grade[lower(r.full_name)] := r.grade if some r in data.repos

pod := input.spec.template if input.kind in {"Deployment", "StatefulSet", "DaemonSet", "ReplicaSet", "Job"}

pod := input if input.kind == "Pod"

pod := input.spec.jobTemplate.spec.template if input.kind == "CronJob"

is_mcp if pod.metadata.labels["litmiq.com/mcp-server"] == "true"

repo := lower(object.get(pod.metadata, ["annotations", "litmiq.com/repo"], ""))

deny contains msg if {
	is_mcp
	repo == ""
	msg := sprintf("%s: add the annotation litmiq.com/repo with the source repository of this MCP server", [input.metadata.name])
}

deny contains msg if {
	is_mcp
	repo != ""
	not grade[repo]
	msg := sprintf("%s: %s is not in the Litmiq index. Scan it at https://litmiq.com/", [input.metadata.name, repo])
}

deny contains msg if {
	is_mcp
	g := grade[repo]
	not g in passing_grades
	msg := sprintf("%s: %s has Litmiq grade %s. See https://litmiq.com/score/%s/", [input.metadata.name, repo, g, repo])
}
