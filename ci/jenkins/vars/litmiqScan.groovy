/**
 * Jenkins shared library step: litmiqScan(threshold: 80, path: '.', allowCritical: false)
 * The agent needs python3. Fails the build when the threshold is not met.
 */
def call(Map args = [:]) {
    def settings = [
        "LITMIQ_PATH=${args.path ?: '.'}",
        "LITMIQ_THRESHOLD=${args.threshold == null ? 70 : args.threshold as int}",
        "LITMIQ_ALLOW_CRITICAL=${args.allowCritical ? 'true' : 'false'}",
        "LITMIQ_OUT=litmiq-results"
    ]
    writeFile file: '.litmiq_run.py', text: libraryResource('litmiq_run.py')
    try {
        withEnv(settings) {
            if (isUnix()) {
                sh label: 'Litmiq security scan', script: 'python3 .litmiq_run.py'
            } else {
                bat label: 'Litmiq security scan', script: 'python .litmiq_run.py'
            }
        }
    } finally {
        archiveArtifacts artifacts: 'litmiq-results/*', allowEmptyArchive: true
    }
}
