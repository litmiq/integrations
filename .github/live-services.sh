#!/bin/bash
# Sends a real result to real services in throwaway containers and reads it back. All passwords here are for these containers only.
set -euo pipefail
up() { for _ in $(seq 90); do curl -fsSk -o /dev/null "$@" 2>/dev/null && return; sleep 3; done; echo "not ready: $*"; docker ps -a; return 1; }
send() { python3 notify/litmiq_notify.py --repo github/github-mcp-server --to "$1"; }

docker run -d --name loki -p 3100:3100 grafana/loki:3.5.0
docker run -d --name grafana -p 3000:3000 grafana/grafana-oss:12.0.0
docker run -d --name es -p 9200:9200 -e discovery.type=single-node -e xpack.security.http.ssl.enabled=false -e ELASTIC_PASSWORD=litmiq-ci -e ES_JAVA_OPTS="-Xms512m -Xmx512m" docker.elastic.co/elasticsearch/elasticsearch:9.0.0
docker run -d --name dtrack -p 8081:8080 -e LOGGING_LEVEL=WARN dependencytrack/apiserver:4.14.8

up http://localhost:3100/ready
LOKI_URL=http://localhost:3100 send loki; sleep 3
curl -fsSG http://localhost:3100/loki/api/v1/query_range --data-urlencode 'query={app="litmiq"}' | grep -q github-mcp-server && echo "loki: ok"

up http://localhost:3000/api/health
sa=$(curl -fsS -u admin:admin -H 'Content-Type: application/json' -d '{"name":"litmiq","role":"Editor"}' http://localhost:3000/api/serviceaccounts | jq .id)
tok=$(curl -fsS -u admin:admin -H 'Content-Type: application/json' -d '{"name":"t"}' "http://localhost:3000/api/serviceaccounts/$sa/tokens" | jq -r .key)
GRAFANA_URL=http://localhost:3000 GRAFANA_TOKEN=$tok send grafana
curl -fsS -u admin:admin 'http://localhost:3000/api/annotations?tags=litmiq' | grep -q github-mcp-server && echo "grafana: ok"

up -u elastic:litmiq-ci http://localhost:9200/_cluster/health
key=$(curl -fsS -u elastic:litmiq-ci -H 'Content-Type: application/json' -d '{"name":"litmiq"}' http://localhost:9200/_security/api_key | jq -r .encoded)
ELASTIC_URL=http://localhost:9200 ELASTIC_API_KEY=$key send elastic
curl -fsS -u elastic:litmiq-ci 'http://localhost:9200/litmiq-findings/_search?q=type:litmiq.scan&size=1' >/dev/null
curl -fsS -u elastic:litmiq-ci -X POST http://localhost:9200/litmiq-findings/_refresh >/dev/null
curl -fsS -u elastic:litmiq-ci http://localhost:9200/litmiq-findings/_count | jq -e '.count >= 1' && echo "elastic: ok"

D=http://localhost:8081
up $D/api/version
curl -fsS -d 'username=admin&password=admin&newPassword=litmiq-ci-1&confirmPassword=litmiq-ci-1' $D/api/v1/user/forceChangePassword >/dev/null
jwt=$(curl -fsS -d 'username=admin&password=litmiq-ci-1' $D/api/v1/user/login)
team=$(curl -fsS -X PUT -H "Authorization: Bearer $jwt" -H 'Content-Type: application/json' -d '{"name":"litmiq"}' $D/api/v1/team | jq -r .uuid)
for p in BOM_UPLOAD PROJECT_CREATION_UPLOAD VIEW_PORTFOLIO; do curl -fsS -o /dev/null -X POST -H "Authorization: Bearer $jwt" -H 'Content-Type: application/json' "$D/api/v1/permission/$p/team/$team"; done
dkey=$(curl -fsS -X PUT -H "Authorization: Bearer $jwt" "$D/api/v1/team/$team/key" | jq -r .key)
cat > bom.json <<'E'
{"bomFormat":"CycloneDX","specVersion":"1.6","version":1,"components":[{"type":"library","name":"zod","version":"4.0.0","purl":"pkg:npm/zod@4.0.0"}]}
E
export DTRACK_URL=$D DTRACK_API_KEY=$dkey
python3 security/litmiq_upload.py dependency-track --bom bom.json --name litmiq-ci
for _ in $(seq 20); do p=$(curl -fsS -H "X-Api-Key: $dkey" "$D/api/v1/project/lookup?name=litmiq-ci&version=main" | jq -r .uuid); n=$(curl -fsS -H "X-Api-Key: $dkey" "$D/api/v1/component/project/$p" | jq length); [ "$n" -ge 1 ] && break; sleep 3; done
test "$n" -ge 1; echo "dependency-track: ok"
if curl -fsS -o /dev/null https://litmiq.com/api/sbom/github/github-mcp-server.cdx.json; then python3 security/litmiq_upload.py dependency-track --repo github/github-mcp-server; fi
