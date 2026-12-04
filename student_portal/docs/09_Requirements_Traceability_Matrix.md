# Student Support Case Management System

## Requirements Traceability Matrix

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Date:** 4 December 2026  
**Implementation baseline:** a50129d9a8c4064267a35a3feb26b7cac1f30166 (merged functional baseline; final comment-only verification followed on feature/final-quality-assurance)

## 1. Purpose

This requirements traceability matrix establishes relationships between the original business scenario, identified security threats, implemented controls and verification evidence.

It supports assessment of requirement completeness and identifies outstanding implementation and verification gaps.

## 2. Status definitions

- Verified: implemented and supported by relevant testing evidence.
- Partial: implemented or addressed to a limited extent.
- Outstanding: not implemented or insufficiently verified.

Verification applies to the tested prototype and does not imply complete production security.

## 3. Business requirements traceability

| Business need                     | Implementation                                     | Verification evidence   | Status      |
| --------------------------------- | -------------------------------------------------- | ----------------------- | ----------- |
| Student account registration      | Public registration with pending status            | test_registration.py    | Verified    |
| Secure student authentication     | Password verification and account restrictions     | test_auth.py            | Verified    |
| Administrative account approval   | Role-restricted approval workflow                  | test_admin.py           | Verified    |
| Student support submission        | Validated case creation form                       | test_case_creation.py   | Verified    |
| Student case monitoring           | Ownership-scoped listing and detail routes         | test_case_viewing.py    | Verified    |
| Administrative case oversight     | Administrator listing and detail routes            | test_case_assignment.py | Verified    |
| Staff assignment                  | Active staff eligibility and controlled assignment | test_case_assignment.py | Verified    |
| Staff case access                 | Assignment-scoped queries                          | test_staff_cases.py     | Verified    |
| Case status management            | Controlled lifecycle transitions                   | test_staff_cases.py     | Verified    |
| Security accountability           | Structured audit events                            | test_final_security.py  | Verified    |
| Administrative audit review       | Restricted paginated audit viewer                  | test_final_security.py  | Verified    |
| Secure privileged provisioning    | Trusted CLI commands                               | test_final_security.py  | Partial     |
| Structured support categories     | Free-text case information only                    | Implementation review   | Outstanding |
| Course information                | No dedicated course attribute                      | Implementation review   | Outstanding |
| Confidential internal staff notes | No dedicated staff-only notes                      | Implementation review   | Outstanding |
| Extended case lifecycle           | Simplified three-state lifecycle                   | test_staff_cases.py     | Partial     |
| Case archival                     | No dedicated archival workflow                     | Implementation review   | Outstanding |
| Controlled deletion               | Administrator-only resolved-case deletion                  | test_case_deletion.py | Verified for resolved cases |

## 4. Security requirements traceability

| Requirement | Security objective                    | Related threat | Implementation                               | Verification                                 | Status                         |
| ----------- | ------------------------------------- | -------------- | -------------------------------------------- | -------------------------------------------- | ------------------------------ |
| SR-01       | Secure password hashing               | T-S01          | Werkzeug password hashing                    | test_models.py                               | Verified                       |
| SR-02       | Password validation                   | T-S01          | WTForms and CLI validation                   | test_registration.py, test_final_security.py | Verified                       |
| SR-03       | Account approval restrictions         | T-S02          | Authentication status checks                 | test_auth.py                                 | Verified                       |
| SR-04       | Authenticated access                  | T-S02, T-I01   | Flask-Login                                  | Protected route tests                        | Verified                       |
| SR-05       | Role-based authorisation              | T-E01, T-E02   | role_required decorator                      | test_admin.py, test_auth.py                  | Verified                       |
| SR-06       | Student ownership enforcement         | T-I01          | Ownership-scoped queries                     | test_case_viewing.py                         | Verified                       |
| SR-07       | Staff assignment enforcement          | T-I02          | Assignment-scoped queries                    | test_staff_cases.py                          | Verified                       |
| SR-08       | CSRF protection                       | T-T03          | Flask-WTF CSRFProtect                        | State-changing route tests                   | Verified                       |
| SR-09       | Server-side input validation          | T-T01          | WTForms and explicit validation              | Registration and case tests                  | Verified                       |
| SR-10       | HTML output encoding                  | T-I03          | Jinja escaping                               | Case creation and viewing tests              | Verified                       |
| SR-11       | SQL injection mitigation              | T-T01          | SQLAlchemy ORM                               | Implementation review                        | Partial                        |
| SR-12       | Database integrity                    | T-T05          | Foreign keys, constraints and transactions   | test_cases.py                                | Verified                       |
| SR-13       | Mass-assignment prevention            | T-T02, T-E02   | Server-controlled attributes                 | Registration and case tests                  | Verified                       |
| SR-14       | Controlled lifecycle                  | T-T04          | Allowlisted status transitions               | test_staff_cases.py                          | Verified                       |
| SR-15       | Assignment eligibility                | T-E03          | Active staff validation                      | test_case_assignment.py                      | Verified                       |
| SR-16       | Security audit generation             | T-R01          | Structured audit utility                     | test_final_security.py                       | Verified                       |
| SR-17       | Restricted audit access               | T-I04          | Administrator-only audit viewer              | test_final_security.py                       | Verified                       |
| SR-18       | Audit data minimisation               | T-I04          | Controlled event metadata                    | test_final_security.py                       | Verified                       |
| SR-19       | Secret management                     | T-S03, T-I06   | Environment configuration and Git exclusions | test_config.py                               | Partial                        |
| SR-20       | Secure cookie attributes              | T-S03, T-T03   | HttpOnly, SameSite and conditional Secure    | test_final_security.py                       | Verified in test configuration |
| SR-21       | Session lifetime                      | T-S03          | 30-minute permanent session lifetime         | Configuration tests                          | Partial                        |
| SR-22       | Browser security headers              | T-I03          | Central response handler                     | test_final_security.py                       | Verified                       |
| SR-23       | Resource and input limits             | T-D01          | Request limits and identifier validation     | test_final_security.py                       | Verified                       |
| SR-24       | Secure application defaults           | T-I06          | Debug disabled and fail-secure configuration | Configuration tests                          | Verified                       |
| SR-25       | Dependency vulnerability analysis     | T-E05          | pip-audit                                    | Final SCA reports                            | Verified at scan date          |
| SR-26       | Static security analysis              | T-E05          | Bandit                                       | Final Bandit report                          | Verified within tool scope     |
| SR-27       | Sensitive response cache restrictions | T-S03          | No-store cache policy                        | test_final_security.py                       | Verified                       |
| SR-28       | Transport security                    | T-I07          | Conditional Secure cookies and HSTS          | Configuration tests                          | Partial                        |
| SR-29       | Secure stored information             | T-I05          | Local storage and Git exclusions             | Implementation review                        | Partial                        |
| SR-30       | Concurrent modification protection    | T-T05          | Conditional database updates                 | Sequential behavioural tests                 | Partial                        |
| SR-31       | Audit integrity                       | T-R02          | Restricted viewer and no modification routes | Audit access tests                           | Partial                        |
| SR-32       | Authentication abuse protection       | T-D02          | No dedicated rate limiting                   | Implementation review                        | Outstanding                    |
| SR-33 | Retention and deletion | T-T04, T-R01 | Resolved-only POST deletion with CSRF, confirmation and transactional audit | test_case_deletion.py | Partial: retention policy outstanding |
| SR-34       | Backup and recovery                   | T-D03          | Backup creation and integrity checks         | Local integrity checks                       | Partial                        |

Requirement identifiers must be reconciled against the authoritative requirements specification. Any omitted or changed identifiers must be corrected before submission.

## 5. STRIDE coverage

| STRIDE category        | Implemented mitigation                                | Residual exposure                                    |
| ---------------------- | ----------------------------------------------------- | ---------------------------------------------------- |
| Spoofing               | Password hashing, authentication and approval         | Credential stuffing, phishing and absence of MFA     |
| Tampering              | Validation, CSRF, ORM and database constraints        | Direct storage modification and untested concurrency |
| Repudiation            | Structured audit events                               | Audit tampering and incomplete event coverage        |
| Information disclosure | RBAC, object-level access and output encoding         | Unencrypted storage and unverified production TLS    |
| Denial of service      | Request limits and pagination                         | Repeated login attempts and workload exhaustion      |
| Elevation of privilege | Server-side role enforcement and trusted provisioning | Privileged account compromise and supply-chain risks |

## 6. SSDLC deliverable traceability

| SSDLC stage                  | Evidence                                                |
| ---------------------------- | ------------------------------------------------------- |
| Requirements analysis        | 01_Requirements_Specification.md                        |
| Planning and risk assessment | 02_Project_Plan_and_Risk_Assessment.md                  |
| System and security design   | 03_System_and_Security_Design.md                        |
| Implementation               | Application source code and 04_Secure_Implementation.md |
| Testing                      | Automated tests and 05_Test_Plan_and_Results.md         |
| Deployment                   | 06_Deployment_and_User_Guide.md                         |
| Evaluation                   | 07_Critical_Evaluation.md                               |
| Maintenance                  | 08_Maintenance_Plan.md                                  |
| Traceability                 | 09_Requirements_Traceability_Matrix.md                  |
| Assessment review            | 10_Assessment_Criteria_Mapping.md                       |

## 7. Verification baseline

The implementation baseline achieved:

- 226 successful automated test executions.
- 92.40% combined statement and branch coverage.
- 56 developer-confirmed manual checks (22 workflow, 14 deletion, 20 interface), confirmed by the developer.
- Zero Bandit findings across 1,062 scanned lines.
- Zero known vulnerabilities reported by production and development dependency audits.
- Successful remote CI verification, confirmed by the developer.

These results apply to the implementation baseline identified in this document.

Any subsequent functional changes require updated verification evidence.

## 8. Outstanding requirements

Deletion, interface styling and feature branching now have supporting evidence. Remaining assessment tasks include personal review, references, AI disclosure and clean installation.

Production security gaps include encryption at rest, verified TLS, authentication rate limiting, audit integrity, retention management and tested recovery procedures.

## 9. Conclusion

The matrix demonstrates traceability across business needs, threats, security controls and verification activities.

It also identifies incomplete requirements to support transparent evaluation and prioritised improvement.

### Business objective and functional identifier mapping

| Business objectives | Functional requirements | Controls and verification |
| --- | --- | --- |
| BO-01, BO-03 | FR-07–15 | Case creation, viewing, assignment and staff tests; SR-06–15 |
| BO-02, BO-05 | FR-01–06, FR-16 | Authentication, registration, approval and CLI tests; SR-01–05 |
| BO-04 | FR-17–19 | Audit tests; SR-16–18 |
| BO-06 | FR-20–24 | FR-23 partial, deletion tests; archival, categories, notes and extended lifecycle outstanding |
| BO-07, BO-08 | Cross-cutting | CI, SAST, SCA, configuration and regression evidence |

*AI-assisted reconciliation draft: review and validate before submission.*
