package main

import rego.v1

index := [{"full_name": "Acme/Good", "grade": "A"}, {"full_name": "acme/bad", "grade": "F"}]

deploy(annotations, labels) := {"kind": "Deployment", "metadata": {"name": "x"}, "spec": {"template": {"metadata": {"labels": labels, "annotations": annotations}}}}

mcp := {"litmiq.com/mcp-server": "true"}

test_good if count(deny) == 0 with input as deploy({"litmiq.com/repo": "acme/good"}, mcp) with data.repos as index

test_bad if count(deny) == 1 with input as deploy({"litmiq.com/repo": "acme/bad"}, mcp) with data.repos as index

test_unknown if count(deny) == 1 with input as deploy({"litmiq.com/repo": "acme/new"}, mcp) with data.repos as index

test_missing if count(deny) == 1 with input as deploy({}, mcp) with data.repos as index

test_other_workloads if count(deny) == 0 with input as deploy({}, {}) with data.repos as index
