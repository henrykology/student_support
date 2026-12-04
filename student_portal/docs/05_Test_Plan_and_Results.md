# Student Support Case Management System

## Test Plan, Security Verification and Results

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Verification date:** 4 December 2026  
**Implementation baseline:** a50129d9a8c4064267a35a3feb26b7cac1f30166 (merged functional baseline; final comment-only verification followed on feature/final-quality-assurance)

## 1. Testing objectives

The testing strategy evaluates functional correctness, security control effectiveness, database integrity, regression resistance and reproducibility.

Testing aims to establish that:

- Authorised users can complete intended business operations.
- Unauthorised operations are rejected.
- Invalid inputs do not compromise application state.
- Confidential case information is appropriately restricted.
- Security-relevant events are recorded.
- Database relationships and business invariants are preserved.
- Application changes do not introduce identified regressions.

The strategy combines unit tests, integration tests, manual end-to-end testing, static analysis and software composition analysis.

## 2. Testing environment

| Component                   | Local environment     |
| --------------------------- | --------------------- |
| Operating system            | Windows               |
| Python                      | 3.14.3                |
| pytest                      | 9.2.0                 |
| pytest-cov                  | 7.1.0                 |
| Bandit                      | 1.9.4                 |
| pip-audit                   | 2.10.1                |
| Test database               | In-memory SQLite      |
| Development database        | Local SQLite          |
| Browser application address | http://127.0.0.1:5004 |
| Remote CI environment       | Ubuntu 24.04          |

Automated testing uses isolated application fixtures and synthetic test records.

The test environment enables CSRF protection rather than bypassing it for convenience.

## 3. Test isolation

The automated test fixtures establish a separate application configuration with an in-memory SQLite database and a generated test secret key.

Database tables are created for testing and removed during fixture teardown.

This prevents automated tests from modifying the development database.

Tests exercise application behaviour through Flask's test client, including authentication, form submission, CSRF validation and protected route access.

Database snapshots are used in selected tests to verify that rejected requests do not modify protected records.

## 4. Testing methodology

### 4.1 Unit testing

Unit tests verify focused model and utility behaviour, including password hashing, password verification, account activity and audit event validation.

### 4.2 Integration testing

Integration tests exercise interactions between Flask routes, authentication, authorisation, forms, database models and templates.

These tests include both successful and unsuccessful requests.

### 4.3 Negative security testing

Negative tests verify rejection of unauthorised access, manipulated input, missing CSRF tokens, invalid identifiers and unsupported state transitions.

### 4.4 Boundary value testing

Boundary tests evaluate minimum and maximum input lengths, invalid database identifier ranges, oversized requests and pagination limits.

### 4.5 Regression testing

The complete automated suite is executed following significant implementation changes.

### 4.6 End-to-end acceptance testing

Manual browser testing verifies the complete business workflow across student, administrator and staff roles.

### 4.7 Static and dependency analysis

Bandit identifies recognised insecure Python coding patterns.

pip-audit identifies known vulnerabilities associated with project dependencies.

These analysis techniques complement behavioural testing but do not replace it.

## 5. Test acceptance criteria

| ID    | Acceptance criterion                   | Required outcome                             |
| ----- | -------------------------------------- | -------------------------------------------- |
| AC-01 | Automated regression suite             | All tests pass                               |
| AC-02 | Combined statement and branch coverage | At least 90%                                 |
| AC-03 | Role-based access restrictions         | Unauthorised operations rejected             |
| AC-04 | Object-level case access               | Unauthorised records inaccessible            |
| AC-05 | Database integrity                     | Invalid references and states rejected       |
| AC-06 | CSRF protection                        | Missing-token requests rejected              |
| AC-07 | Case lifecycle                         | Only permitted transitions accepted          |
| AC-08 | Audit logging                          | Expected events recorded                     |
| AC-09 | Static security analysis               | No unresolved reported findings              |
| AC-10 | Dependency vulnerability analysis      | No unresolved known vulnerabilities reported |
| AC-11 | Manual browser workflow                | All planned checks pass                      |
| AC-12 | Remote continuous integration          | Successful workflow conclusion               |

## 6. Automated test inventory

| Test module             | Test executions | Passed | Failed |
| ----------------------- | --------------: | -----: | -----: |
| test_admin.py           |              12 |     12 |      0 |
| test_auth.py            |              13 |     13 |      0 |
| test_case_assignment.py |              26 |     26 |      0 |
| test_case_creation.py   |              23 |     23 |      0 |
| test_case_deletion.py | 24 | 24 | 0 |
| test_case_viewing.py    |              19 |     19 |      0 |
| test_cases.py           |              13 |     13 |      0 |
| test_config.py          |               2 |      2 |      0 |
| test_final_security.py  |              50 |     50 |      0 |
| test_models.py          |               6 |      6 |      0 |
| test_registration.py    |              12 |     12 |      0 |
| test_staff_cases.py     |              26 |     26 |      0 |
| Total                   |             226 |    226 |      0 |

The totals represent collected pytest executions, including parameterised test cases, rather than 226 entirely distinct test functions.

## 7. Functional verification

| Test area                | Verification focus                                             | Result |
| ------------------------ | -------------------------------------------------------------- | ------ |
| Registration             | Valid registration, pending status and input validation        | Pass   |
| Authentication           | Valid and invalid credentials, account restrictions and logout | Pass   |
| Administrator approval   | Eligible approval and approval metadata                        | Pass   |
| Student case creation    | Valid submission, ownership and initial state                  | Pass   |
| Student case viewing     | Owned case listing and detail access                           | Pass   |
| Administrator assignment | Initial assignment, reassignment and eligibility               | Pass   |
| Staff processing         | Assigned case access and lifecycle transitions                 | Pass   |
| Audit viewing            | Administrator-only access and pagination                       | Pass   |
| Privileged provisioning  | Staff creation, duplicate prevention and password handling     | Pass   |

## 8. Security test matrix

| Security requirement | Test scenario                                    | Expected result                          | Observed result           |
| -------------------- | ------------------------------------------------ | ---------------------------------------- | ------------------------- |
| SR-01                | Inspect stored password hash                     | Plaintext password not stored            | Pass                      |
| SR-01                | Hash identical passwords                         | Different salted hashes                  | Pass                      |
| SR-03                | Authenticate pending account                     | Access denied                            | Pass                      |
| SR-04                | Access protected route anonymously               | Redirect to login                        | Pass                      |
| SR-05                | Student accesses administrator route             | HTTP 403                                 | Pass                      |
| SR-06                | Student requests another student's case          | HTTP 404                                 | Pass                      |
| SR-07                | Staff requests unassigned case                   | HTTP 404                                 | Pass                      |
| SR-08                | Submit state-changing request without CSRF token | HTTP 400                                 | Pass                      |
| SR-09                | Submit invalid case field lengths                | Validation rejection                     | Pass                      |
| SR-10                | Render submitted HTML payload                    | Escaped HTML output                      | Pass                      |
| SR-12                | Insert invalid foreign key reference             | Database rejection                       | Pass                      |
| SR-12                | Insert unsupported case status                   | Database rejection                       | Pass                      |
| SR-13                | Manipulate registration role                     | Student role retained                    | Pass                      |
| SR-13                | Manipulate case ownership                        | Authenticated student ownership retained | Pass                      |
| SR-14                | Skip case lifecycle stage                        | HTTP 409                                 | Pass                      |
| SR-14                | Reopen resolved case                             | HTTP 409                                 | Pass                      |
| SR-15                | Assign case to inactive staff                    | HTTP 409                                 | Pass                      |
| SR-16                | Approve student account                          | Approval audit event recorded            | Pass                      |
| SR-16                | Assign or reassign case                          | Appropriate audit event recorded         | Pass                      |
| SR-16                | Update case status                               | Status audit event recorded              | Pass                      |
| SR-17                | Student or staff accesses audit viewer           | HTTP 403                                 | Pass                      |
| SR-18                | Inspect tested audit events                      | Credentials and case content excluded    | Pass                      |
| SR-19                | Initialise application without secret key        | Initialisation rejected                  | Pass                      |
| SR-20                | Inspect authenticated session cookie             | HttpOnly and SameSite attributes present | Pass                      |
| SR-21                | Inspect session lifetime configuration           | 30-minute lifetime configured            | Pass                      |
| SR-22                | Inspect application response headers             | Expected security headers present        | Pass                      |
| SR-23                | Submit oversized request                         | HTTP 413                                 | Pass                      |
| SR-23                | Request out-of-range case identifier             | HTTP 404                                 | Pass                      |
| SR-24                | Inspect default debug configuration              | Debug disabled                           | Pass                      |
| SR-27                | Inspect authenticated response cache headers     | No-store policy present                  | Pass                      |
| SR-28                | Enable HTTPS-related configuration in test       | Secure cookie and HSTS behaviour         | Pass – configuration only |

The matrix summarises selected verified behaviours. Detailed test implementations remain available in the tests directory.

SQL injection mitigation is supported by ORM-based implementation review, but a dedicated comprehensive SQL injection test campaign has not been performed.

## 9. Final automated regression results

The final local regression suite was executed using:

```powershell
python -m pytest tests/ -v --cov=app --cov-branch --cov-report=term-missing --cov-report=xml --cov-fail-under=90 -W always::ResourceWarning
```

| Metric                     |                 Result |
| -------------------------- | ---------------------: |
| Collected test executions  |                    226 |
| Successful executions      |                    226 |
| Failed executions          |                      0 |
| Pass rate                  |                   100% |
| Execution time             |          109.97 seconds |
| Required coverage          |                    90% |
| Achieved combined coverage |                 92.40% |
| Margin above threshold     | 2.40 percentage points |

The coverage threshold was achieved without reducing the configured requirement.

## 10. Code coverage analysis

| Module              | Statements | Missed statements | Branches | Partial branches | Reported coverage |
| ------------------- | ---------: | ----------------: | -------: | ---------------: | ----------------: |
| app/__init__.py     |        122 |                20 |       24 |                5 |               80% |
| app/audit.py        |         18 |                 0 |       10 |                0 |              100% |
| app/models.py       |         54 |                 1 |        0 |                0 |               98% |
| app/routes/admin.py | 104 | 6 | 30 | 4 | 93% |
| app/routes/auth.py  |         71 |                 0 |       14 |                0 |              100% |
| app/routes/cases.py | 81 | 2 | 12 | 1 | 97% |
| app/security.py     |         22 |                 0 |        4 |                0 |              100% |
| Total | 472 | 29 | 94 | 10 | 92.40% |

Individual module percentages are rounded as displayed in the coverage report.

The application initialisation module has the lowest measured coverage.

Authentication, audit and shared security modules achieved 100% measured coverage.

However, complete measured coverage does not demonstrate exhaustive input combinations, correct security design or absence of vulnerabilities.

Future testing should prioritise uncovered privileged provisioning paths, exceptional database update outcomes and defensive error handling.

## 11. Static application security testing

Bandit was executed using:

```powershell
python -m bandit -r app config.py run.py
```

The machine-readable report was generated using:

```powershell
python -m bandit -r app config.py run.py -f json -o bandit-submission-report.json
```

| Metric                      |    Final result |
| --------------------------- | --------------: |
| Scan date                   | 4 December 2026 |
| Lines scanned               |           1,062 |
| High severity findings      |               0 |
| Medium severity findings    |               0 |
| Low severity findings       |               0 |
| Undefined severity findings |               0 |
| Suppressed lines            |               0 |
| Skipped tests reported      |               0 |
| Total findings              |               0 |

The generated JSON report was parsed successfully and contained zero results.

Bandit identifies recognised Python security patterns. It does not comprehensively evaluate business logic, object-level authorisation or deployment configuration.

## 12. Software composition analysis

Production and development dependency audits were executed using:

```powershell
python -m pip_audit -r requirements.txt -f json -o sca-submission-production.json
python -m pip_audit -r requirements-dev.txt -f json -o sca-submission-development.json
```

| Dependency scope           | Reported outcome               |
| -------------------------- | ------------------------------ |
| Production dependencies    | No known vulnerabilities found |
| Development dependency set | No known vulnerabilities found |

The results reflect vulnerability information available to the scanning tool at the time of execution.

They do not establish that dependencies are free from undisclosed vulnerabilities, malicious behaviour or future security issues.

## 13. Manual end-to-end acceptance testing

The following checks were completed using synthetic accounts and case information.

| ID     | Browser verification check                            | Reported result |
| ------ | ----------------------------------------------------- | --------------- |
| E2E-01 | Register synthetic student account                    | Pass            |
| E2E-02 | Attempt login before approval                         | Pass            |
| E2E-03 | Administrator approves student                        | Pass            |
| E2E-04 | Approved student authenticates                        | Pass            |
| E2E-05 | Student submits support case                          | Pass            |
| E2E-06 | Student views submitted case                          | Pass            |
| E2E-07 | Initial case status is Open                           | Pass            |
| E2E-08 | Student denied administrator case access              | Pass            |
| E2E-09 | Administrator authenticates                           | Pass            |
| E2E-10 | Administrator opens case management                   | Pass            |
| E2E-11 | Administrator locates submitted case                  | Pass            |
| E2E-12 | Administrator assigns case to staff                   | Pass            |
| E2E-13 | Staff authenticates                                   | Pass            |
| E2E-14 | Staff opens assigned case listing                     | Pass            |
| E2E-15 | Staff opens assigned case                             | Pass            |
| E2E-16 | Staff changes status to In Progress                   | Pass            |
| E2E-17 | Staff changes status to Resolved                      | Pass            |
| E2E-18 | Further status transition unavailable                 | Pass            |
| E2E-19 | Student views resolved case                           | Pass            |
| E2E-20 | Administrator opens security audit logs               | Pass            |
| E2E-21 | Relevant workflow audit events verified               | Pass            |
| E2E-22 | Protected access requires authentication after logout | Pass            |

Total manual checks: 22.

All checks were reported successful by the developer on 4 December 2026.

These are manual acceptance checks rather than automated browser test executions.

## 14. Defect management

Testing identified several defects during iterative development.

| Defect ID    | Description                                                    | Corrective action                                | Verification status |
| ------------ | -------------------------------------------------------------- | ------------------------------------------------ | ------------------- |
| DEF-001      | Missing approval feedback                                      | Added successful approval feedback               | Resolved            |
| DEF-CI001    | CI runner and Python compatibility issue                       | Pinned Ubuntu 24.04 and updated workflow actions | Resolved            |
| DEF-DB001    | SQLite foreign keys not initially enforced                     | Added database connection enforcement            | Resolved            |
| DEF-DB002    | ORM relationship behaviour interfered with restricted deletion | Configured passive deletion behaviour            | Resolved            |
| DEF-CSRF-001 | Incompatible CSRF time-limit configuration                     | Configured integer lifetime of 3,600 seconds     | Resolved            |
| DEF-REG-002  | Incorrect registration validator placement                     | Corrected registration field validators          | Resolved            |
| EVID-001     | Concatenated Bandit command produced empty JSON evidence       | Removed accidental file and regenerated report   | Resolved            |

EVID-001 was an evidence-generation issue rather than an application security defect.

### 14.1 Regression defect case study

During final security hardening, an incompatible CSRF lifetime configuration caused widespread regression failures.

The first affected regression execution produced 74 failures and 26 successful tests.

Correcting the configuration reduced the remaining failures to eight registration tests.

Inspection identified incorrect validator placement in the registration form.

After correcting the validators and updating the expected password validation message, all 12 targeted registration tests passed.

The original 100-test regression suite subsequently passed before additional tests expanded the final suite to 226 executions.

This demonstrates the importance of regression testing after configuration and security-related changes.

## 15. Iterative verification history

| Development stage                 | Passing test executions | Combined coverage |
| --------------------------------- | ----------------------: | ----------------: |
| Authentication testing            |                      20 | Approximately 74% |
| Registration testing              |                      32 | Approximately 83% |
| Administrator testing             |                      44 | Approximately 90% |
| Fail-secure configuration testing |                      45 |            90.78% |
| Support case model                |                      58 |            91.56% |
| Student case creation             |                      81 |            92.45% |
| Student case viewing              |                     100 |            92.73% |
| Core implementation (historical) | 202 | 92.29% |
| Deletion and interface (historical) | 226 | 92.42% |
| Final quality verification | 226 | 92.40% |

The final coverage percentage is slightly lower than the preceding 100-test baseline because additional functionality expanded the executable codebase.

The increase in test count and functional scope should be considered alongside the coverage percentage.

## 16. Continuous integration verification

The GitHub Actions workflow performs:

1. Repository checkout.
2. Python environment configuration.
3. Dependency installation.
4. Automated regression testing.
5. Minimum coverage enforcement.
6. Bandit static analysis.
7. Production dependency auditing.
8. Development dependency auditing.

The final workflow associated with the implementation baseline was reported successful.

All eight planned CI verification checks were confirmed by the developer.

The exact remote execution duration, run identifier and remote coverage percentage should be recorded from the GitHub Actions results before final submission.

## 17. Evidence inventory

| Evidence item                   | Location or identifier                          |
| ------------------------------- | ----------------------------------------------- |
| Automated tests                 | tests/                                          |
| Coverage report                 | coverage.xml – local evidence                   |
| Final static analysis           | bandit-submission-report.json                        |
| Production dependency analysis  | sca-submission-production.json                |
| Development dependency analysis | sca-submission-development.json               |
| Continuous integration          | GitHub Actions security workflow                |
| Final implementation            | Commit a50129d9a8c4064267a35a3feb26b7cac1f30166 (merged functional baseline; final comment-only verification followed on feature/final-quality-assurance) |
| Manual acceptance evidence      | Browser screenshots and verification checklist  |
| Development history             | Git commit history                              |

Final local report sizes:

| Report                            |         Size |
| --------------------------------- | -----------: |
| coverage.xml                      | 20,398 bytes |
| bandit-submission-report.json          |  3,437 bytes |
| sca-submission-production.json  |    996 bytes |
| sca-submission-development.json |  2,955 bytes |

The screenshot inventory must be reconciled with the actual saved evidence files before submission.

## 18. Testing limitations

The testing programme does not establish complete security.

Outstanding verification areas include:

- Actual session and CSRF token expiry.
- Concurrent database transactions.
- Live production TLS.
- Database and backup encryption.
- Backup restoration.
- Comprehensive SQL injection penetration testing.
- Browser-based XSS exploitation testing.
- Authentication rate limiting.
- Audit tamper resistance.
- Load and performance testing.
- Formal accessibility testing.
- Automated retention and archival operations; concurrent deletion testing.

The in-memory test database also differs from a persistent production database in its operational characteristics.

## 19. Final acceptance evaluation

| Acceptance criterion       | Outcome                       |
| -------------------------- | ----------------------------- |
| AC-01: Automated tests     | Passed                        |
| AC-02: Coverage threshold  | Passed                        |
| AC-03: Role-based access   | Passed for tested operations  |
| AC-04: Object-level access | Passed for tested operations  |
| AC-05: Database integrity  | Passed for tested constraints |
| AC-06: CSRF protection     | Passed for tested requests    |
| AC-07: Case lifecycle      | Passed                        |
| AC-08: Audit logging       | Passed for tested events      |
| AC-09: Static analysis     | Passed within tool scope      |
| AC-10: Dependency analysis | Passed within tool scope      |
| AC-11: Browser acceptance  | Passed – developer confirmed  |
| AC-12: Remote CI           | Passed – developer confirmed  |

The planned verification criteria for the implemented prototype have been satisfied.

This does not establish that every original assessment requirement or production security requirement has been implemented.

## 20. Conclusion

The testing strategy provides evidence of unit-level behaviour, integrated security controls, regression resistance and complete manual verification of the implemented core business workflow.

The final implementation achieved 226 passing automated test executions, 92.40% combined coverage, 56 developer-confirmed manual checks (22 workflow, 14 deletion, 20 interface) and clean static and dependency analysis results within the tools' respective scopes.

Documented defects and corrective actions demonstrate iterative refinement throughout the SSDLC.

Residual verification gaps must inform future development and the final critical evaluation.

### Final additional verification

24 deletion executions cover role restrictions, CSRF, confirmation, lifecycle, invalid IDs, audit preservation, rollback and sequential ID non-reuse. Developer confirmed 14 deletion checks and 20 interface checks in addition to the original 22 workflow checks. Final run: 226 passed in 109.97 seconds; 92.40% combined coverage. Bandit scanned 1,062 lines with zero findings or skipped files. Both dependency audits reported no known vulnerabilities. Final branch CI remains to be confirmed.

*AI-assisted reconciliation draft: review and validate before submission.*
