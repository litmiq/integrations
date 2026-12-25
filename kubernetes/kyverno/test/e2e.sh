#!/bin/bash
# Runs against a real cluster that has Kyverno. Used in CI with kind.
set -euo pipefail
cd "$(dirname "$0")"
kubectl apply -f ../litmiq-grades.yaml
kubectl wait --for='jsonpath={.status.lastRefreshTime}' globalcontextentry/litmiq-grades --timeout=120s || {
  kubectl get globalcontextentry litmiq-grades -o yaml; kubectl -n kyverno logs deploy/kyverno-admission-controller --tail=60; exit 1; }
sed 's/validationActions: \[Audit\]/validationActions: [Deny]/' ../require-litmiq-grade.yaml | kubectl apply -f -
policy=validatingpolicies.policies.kyverno.io/require-litmiq-grade
kubectl wait --for='jsonpath={.status.conditionStatus.ready}'=true "$policy" --timeout=120s || { kubectl get "$policy" -o yaml; exit 1; }
sleep 10
out="$(kubectl apply -f pods.yaml 2>&1 || true)"; echo "$out"
grep -q 'pod/good created' <<< "$out"; grep -q 'pod/other created' <<< "$out"
if grep -Eq 'pod/(bad|none) created' <<< "$out"; then echo "a pod was not blocked"; exit 1; fi
test "$(grep -c 'no passing Litmiq grade' <<< "$out")" -ge 2
echo "kyverno: ok"
