# OWASP Dependency-Track and DefectDojo

`litmiq_upload.py` is one file with no dependencies.

## Dependency-Track

```bash
export DTRACK_URL=https://dtrack.example.com DTRACK_API_KEY=...   # permissions BOM_UPLOAD and PROJECT_CREATION_UPLOAD
python3 litmiq_upload.py dependency-track --repo github/github-mcp-server     # SBOM from the Litmiq index
python3 litmiq_upload.py dependency-track --bom bom.json --name my-agent      # or any CycloneDX file
```

```text
Dependency-Track accepted the SBOM for github/github-mcp-server main. Token: f7e3d3ad-...
```

The Litmiq SBOM lists direct dependencies declared in the manifests that were checked. It does not include transitive dependencies.

## DefectDojo

```bash
export DEFECTDOJO_URL=https://defectdojo.example.com DEFECTDOJO_TOKEN=...
python3 litmiq_upload.py defectdojo --sarif litmiq-results/litmiq-results.sarif --product "Agents" --engagement "MCP servers"
```

Uses the reimport endpoint with the built in SARIF parser. The product and engagement are created the first time. Later runs update the same test, so fixed findings close. Every [CI template](../ci) in this repository writes the SARIF file.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
