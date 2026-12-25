# CI systems

Each template runs the open source [Litmiq scanner](https://github.com/litmiq/mcp-security-scanner) inside your own job, at a fixed commit whose checksums are verified first. Your code is not uploaded. The build fails below the threshold (default 70 of 100) or on a critical finding. Results are saved as JSON, Markdown and SARIF.

| System | File | How to use it |
| --- | --- | --- |
| CircleCI | [circleci](circleci) | Allow the URL orb once in your organization settings, then use `litmiq/scan` |
| Bitbucket Pipelines | [bitbucket](bitbucket) | Copy the step |
| Azure Pipelines | [azure-devops](azure-devops) | Use the steps template from this repository or copy it |
| Jenkins | [jenkins](jenkins) | Add the shared library with library path `ci/jenkins/`, then call `litmiqScan threshold: 80` |
| Buildkite | [litmiq-buildkite-plugin](litmiq-buildkite-plugin) | Add the plugin URL to a step. It also annotates the build |
| Woodpecker, Drone | [woodpecker](woodpecker), [drone](drone) | Copy the step |
| Argo Workflows, Tekton | [argo-workflows](argo-workflows), [tekton](tekton) | Apply the template to your cluster |

Settings: `LITMIQ_PATH`, `LITMIQ_THRESHOLD`, `LITMIQ_ALLOW_CRITICAL` and `LITMIQ_OUT`. The job needs Python 3.8 or later and access to raw.githubusercontent.com.

Example output:

```text
Litmiq score 84/100  grade B  critical=0 high=1 medium=1 low=2  files=1
  [high    ] EXEC-004 server.py:2  subprocess called with shell=True
  [medium  ] EXEC-005 server.py:1  Imports subprocess (command execution surface)
  [low     ] GOV-001  repository  No SECURITY.md vulnerability disclosure policy
  [low     ] GOV-002  repository  No license detected
PASS
```

The runner and the Buildkite hook are run in our tests. The other files are checked against each vendor's configuration schema where one is published.

Product names and logos belong to their owners. Litmiq is independent, and these integrations are not endorsed by or made in partnership with any of the products named here.
