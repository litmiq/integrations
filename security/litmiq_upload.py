#!/usr/bin/env python3
"""Sends Litmiq results to OWASP Dependency-Track or DefectDojo. Standard library only, Python 3.8+.

  litmiq_upload.py dependency-track --repo owner/repo            CycloneDX SBOM from the Litmiq API
  litmiq_upload.py dependency-track --bom bom.json --name app    any CycloneDX file you already have
  litmiq_upload.py defectdojo --sarif litmiq-results.sarif --product "Agents" --engagement "MCP servers"

Secrets are read from the environment only:
  DTRACK_URL, DTRACK_API_KEY (permissions BOM_UPLOAD and PROJECT_CREATION_UPLOAD)
  DEFECTDOJO_URL, DEFECTDOJO_TOKEN"""
import argparse, base64, json, os, sys, urllib.error, urllib.parse, urllib.request, uuid

LIMIT = 50_000_000


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):  # an API key must never follow a redirect to another host
        return None


def base_url(name):
    v = os.environ.get(name, "").rstrip("/")
    u = urllib.parse.urlparse(v)
    if u.scheme != "https" and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1")):
        sys.exit(name + " must be an https URL (http is accepted for localhost only)")
    return v


def need(name):
    return os.environ.get(name) or sys.exit("Set " + name)


def send(req, what):
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=120) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit("%s answered HTTP %d: %s" % (what, e.code, e.read(400).decode("utf-8", "replace")))
    except (OSError, ValueError) as e:
        sys.exit("%s could not be reached: %s" % (what, type(e).__name__))


def dependency_track(a):
    url, key = base_url("DTRACK_URL"), need("DTRACK_API_KEY")
    if a.bom:
        with open(a.bom, "rb") as f:
            raw = f.read(LIMIT)
    else:
        api = os.environ.get("LITMIQ_API", "https://litmiq.com") + "/api/sbom/" + urllib.parse.quote(a.repo) + ".cdx.json"
        try:
            with urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": "litmiq-upload/1.0"}), timeout=60) as r:
                raw = r.read(LIMIT)
        except urllib.error.HTTPError as e:
            sys.exit("Litmiq has no SBOM for %s (HTTP %d). Only indexed repositories have one. Create one with another tool and pass --bom." % (a.repo, e.code))
    if not raw.lstrip().startswith(b"<"):
        try:
            if json.loads(raw).get("bomFormat") != "CycloneDX":
                raise ValueError
        except (ValueError, AttributeError):
            sys.exit("That file is not a CycloneDX SBOM")
    name = a.name or a.repo or sys.exit("Give --name with --bom")
    body = {"projectName": name, "projectVersion": a.version, "autoCreate": True, "bom": base64.b64encode(raw).decode()}
    d = send(urllib.request.Request(url + "/api/v1/bom", method="PUT", data=json.dumps(body).encode(), headers={"X-Api-Key": key, "Content-Type": "application/json"}), "Dependency-Track")
    print("Dependency-Track accepted the SBOM for %s %s. Token: %s" % (name, a.version, d.get("token", "none")))


def defectdojo(a):
    url, token = base_url("DEFECTDOJO_URL"), need("DEFECTDOJO_TOKEN")
    with open(a.sarif, "rb") as f:
        sarif = f.read(LIMIT)
    fields = {"scan_type": "SARIF", "product_type_name": a.product_type, "product_name": a.product, "engagement_name": a.engagement,
              "auto_create_context": "true", "close_old_findings": "true", "minimum_severity": a.minimum_severity, "active": "true", "verified": "false"}
    if a.test_title:
        fields["test_title"] = a.test_title
    b = "litmiq" + uuid.uuid4().hex
    for k, v in fields.items():
        if any(c in v for c in "\r\n"):
            sys.exit("Line breaks are not allowed in " + k)
    data = b"".join(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (b, k, v)).encode() for k, v in fields.items())
    data += ('--%s\r\nContent-Disposition: form-data; name="file"; filename="litmiq-results.sarif"\r\nContent-Type: application/json\r\n\r\n' % b).encode() + sarif + ("\r\n--%s--\r\n" % b).encode()
    # reimport-scan creates the test the first time, then updates it, so old findings close instead of piling up
    d = send(urllib.request.Request(url + "/api/v2/reimport-scan/", method="POST", data=data, headers={"Authorization": "Token " + token, "Content-Type": "multipart/form-data; boundary=" + b}), "DefectDojo")
    print("DefectDojo imported the scan into %s, %s. Test: %s" % (a.product, a.engagement, d.get("test_id") or d.get("test")))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="to", required=True)
    d = s.add_parser("dependency-track")
    g = d.add_mutually_exclusive_group(required=True)
    g.add_argument("--repo", help="public GitHub repository in the Litmiq index, as owner/repo"); g.add_argument("--bom", help="CycloneDX JSON or XML file")
    d.add_argument("--name", help="project name, default owner/repo"); d.add_argument("--version", default="main")
    j = s.add_parser("defectdojo")
    j.add_argument("--sarif", required=True); j.add_argument("--product", required=True); j.add_argument("--engagement", default="Litmiq")
    j.add_argument("--product-type", default="Research and Development"); j.add_argument("--test-title", default="")
    j.add_argument("--minimum-severity", default="Info", choices=["Info", "Low", "Medium", "High", "Critical"])
    a = p.parse_args()
    (dependency_track if a.to == "dependency-track" else defectdojo)(a)


if __name__ == "__main__":
    main()
