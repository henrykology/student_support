# Verification evidence index

AI-assisted index based on recorded project results. Verify files exist in the final repository.

| Evidence | File or location | Recorded result |
|---|---|---|
| Final coverage | submission-coverage.xml | 226 passed; 92.40% combined coverage, 4 Dec 2026 |
| Earlier coverage | final-coverage.xml | 202 passed; 92.29% |
| Deletion coverage | deletion-coverage.xml | 226 passed; 92.42% |
| Interface coverage | interface-coverage.xml | 226 passed; 92.42% |
| Final SAST | ../../bandit-submission-report.json | Zero findings, 1062 lines scanned in console run |
| Production SCA | ../../sca-submission-production.json | No known vulnerabilities reported |
| Development SCA | ../../sca-submission-development.json | No known vulnerabilities reported |
| Git integration | GitHub pull requests #1 and #2 | Secure deletion and interface merged |
| Manual verification | Add actual screenshot filenames | 22 end-to-end, 14 deletion, 20 interface checks reported passed by student |

Scans are point-in-time evidence, not proof of absence of vulnerabilities. Add actual dated screenshots and final CI run reference after integration. Do not claim screenshots are present until verified.
