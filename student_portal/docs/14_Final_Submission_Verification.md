# Final Submission Verification

**Project:** Student Support Case Management System  
**Module:** COM7033 Secure Software Development  
**Assessment:** Assessment 1 — Software Artefact  
**Verification date:** 4 December 2026  
**Authorship:** AI-assisted documentation based on recorded verification results, reviewed by the student.

## 1. Reproducibility verification

The application was extracted from a corrected Git-generated submission archive into an isolated temporary directory. A fresh Python virtual environment was created and all required dependencies were installed successfully.

The verification environment used Windows and Python 3.14.3.

## 2. Acceptance results

| Verification                           | Result                 |
| -------------------------------------- | ---------------------- |
| Candidate archive integrity            | Passed                 |
| GitHub CI workflow included            | Passed                 |
| Candidate archive entries              | 99                     |
| Isolated installation directory        | Passed                 |
| Fresh virtual environment              | Passed                 |
| Dependency compatibility               | No broken requirements |
| Configuration tests                    | 2 passed               |
| Missing secret rejection               | Passed                 |
| Fresh database tables                  | 4                      |
| Initial users                          | 0                      |
| Initial support cases                  | 0                      |
| SQLite integrity                       | ok                     |
| Foreign key violations                 | 0                      |
| Complete automated regression          | 250 passed             |
| Failed automated tests                 | 0                      |
| Combined statement and branch coverage | 93.16%                 |
| Coverage acceptance threshold          | 90%                    |
| Regression execution time              | 149.64 seconds         |
| Bandit lines scanned                   | 1,212                  |
| Bandit findings                        | 0                      |
| Production dependency vulnerabilities  | 0 reported             |
| Development dependency vulnerabilities | 0 reported             |
| Clean-installation browser checks      | 16 reported passed     |

The two configuration tests were also included in the complete regression suite and are not additional to the 250 test executions.

## 3. Development and verification evidence

The project demonstrates iterative secure software development through requirements engineering, STRIDE threat modelling, secure implementation, automated testing, manual verification, GitHub version control and continuous integration.

A total of 84 manual verification checks were reported completed across the final functional, deletion, interface, authentication lockout and clean-installation verification stages. These represent verification executions rather than necessarily unique test scenarios.

The clean-installation coverage report is preserved at:

`docs/evidence/clean-installation-coverage.xml`

Earlier reports remain available as historical development evidence.

## 4. Packaging defect and corrective action

The initial candidate archive was generated from the application subdirectory, excluding the repository-level GitHub workflow. A subsequent directory navigation failure caused installation commands to execute in the original development environment.

The defect was corrected by generating the archive from the repository root, validating its structure and introducing explicit directory safety checks.

The corrected archive was successfully installed and tested independently.

## 5. Residual risks

Successful regression tests and security scans do not establish that the application is vulnerability-free.

Remaining limitations include production HTTPS deployment verification, database encryption at rest, audit tamper resistance, comprehensive rate limiting, backup restoration, accessibility assessment and concurrent workload performance.

These limitations are documented as opportunities for future development rather than implemented capabilities.

## 6. Conclusion

The tested software artefact satisfies the project's automated regression and coverage acceptance thresholds and demonstrates successful clean installation.

The final submission consists of the GitHub repository and a ZIP archive generated from the final committed repository revision. Local credentials, development databases, database backups and virtual environments are excluded.

The verification results support reproducibility and assessment review but do not constitute production security certification.