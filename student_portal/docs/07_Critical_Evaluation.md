# Student Support Case Management System

## Critical Evaluation and Security Risk Justification

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Date:** 4 December 2026

## 1. Evaluation purpose

This evaluation assesses the extent to which the implemented Student Support Case Management System addresses the university support scenario, derived business requirements and identified security threats.

The evaluation considers technical effectiveness, usability, maintainability, scalability, ethical responsibilities and residual security risks.

It distinguishes demonstrated prototype capabilities from unverified production requirements.

## 2. Achievement of business objectives

The application replaces the core email-and-spreadsheet support workflow with centralised case submission, administrative approval, staff assignment and controlled case processing.

Students can monitor their own requests without requiring unrestricted access to other records.

Administrators can manage account approvals and allocate cases, while support staff can access assigned cases.

Structured audit logging improves visibility of significant actions.

These capabilities address the principal objectives of confidentiality, workflow consistency and accountability.

However, the application does not implement every example attribute and operation described in the scenario. Structured support categories, course information, staff-only notes, awaiting-student status, and archival remain gaps.

Consequently, the implemented workflow is functional but narrower than a comprehensive university support management platform.

## 3. Evaluation of authentication

Password hashing provides an important improvement over storing recoverable plaintext credentials.

Werkzeug's scrypt-based implementation avoids the risks associated with developing custom password hashing algorithms.

The account approval workflow reduces the possibility of immediate unauthorised access following public registration.

Nevertheless, administrative approval does not independently verify university membership or the identity of an applicant.

Password length restrictions improve basic credential handling but do not prevent password reuse, phishing or credential stuffing.

The absence of authentication rate limiting also leaves the application exposed to repeated login attempts.

A stronger production approach would integrate university identity services using established federated authentication mechanisms and multi-factor authentication.

Such integration would reduce local credential management but introduce external service dependencies and identity-provider configuration requirements.

## 4. Evaluation of authorisation

The combination of role-based access control and object-level access restrictions is one of the strongest aspects of the implementation.

Role checks distinguish students, staff and administrators. Ownership and assignment checks further restrict access between users with the same role.

Automated negative tests demonstrate rejection of unauthorised role access and attempts to retrieve inaccessible case identifiers.

This is more effective than relying on interface visibility alone.

Returning HTTP 404 for inaccessible student and staff case records also reduces direct disclosure of record existence.

However, the administrator role retains broad access to all cases.

A production environment may require more granular permissions, departmental restrictions, separation of duties and periodic access reviews.

The current implementation does not demonstrate resistance to malicious administrators or compromised privileged accounts.

## 5. Evaluation of input and request security

Server-side validation, explicit attribute assignment, CSRF protection and parameterised ORM operations provide complementary controls against malformed input and unauthorised modification.

The rejection of manipulated role, ownership and status fields demonstrates that security-sensitive attributes are not delegated to client-side input.

Jinja escaping and restrictive Content Security Policy provide layered protection against script injection.

The application also bounds request sizes and database identifiers.

These controls reduce several common web application risks but do not constitute comprehensive penetration testing.

The automated XSS tests verify escaped response content rather than actual browser exploitation resistance.

Similarly, ORM usage supports SQL injection mitigation, but a dedicated injection test campaign would provide stronger empirical evidence.

## 6. Evaluation of session security

HttpOnly and SameSite cookie attributes reduce selected browser-based session risks.

The configured 30-minute session lifetime limits prolonged session exposure.

Rejecting inactive accounts during user loading improves access revocation behaviour.

However, the configured lifetime is not a separately enforced inactivity timer, and actual expiry has not been tested using elapsed time.

Flask's client-side session mechanism also does not provide comprehensive centralised session revocation.

The Secure cookie attribute and HSTS depend on correct HTTPS configuration.

Because the application was verified using local HTTP, production transport confidentiality remains unverified.

A production solution should combine TLS, managed session policies, appropriate session revocation and monitoring.

## 7. Evaluation of database design

SQLite provides a suitable low-complexity relational database for an educational prototype.

Foreign keys, unique constraints, status constraints and transactions support data integrity.

SQLAlchemy improves maintainability and reduces dependence on manually constructed SQL statements.

The explicit activation of SQLite foreign key enforcement was particularly important because the initial implementation did not automatically provide the intended referential protection.

Testing identified this issue and supported corrective action.

However, SQLite introduces limitations concerning concurrent writes, operational scalability and independent database access control.

The application stores account, case and audit information in separate logical tables within one physical database.

This does not provide the isolation of separate database services.

Sensitive support information and database backups are not encrypted at rest by the application.

For a production university service, PostgreSQL or an equivalent managed relational database could provide stronger operational controls, service-account permissions, backup management and concurrent transaction handling.

The additional infrastructure would increase deployment complexity and maintenance requirements.

## 8. Evaluation of case lifecycle and integrity

The enforced Open → In Progress → Resolved lifecycle protects against invalid state changes.

Tests demonstrate rejection of skipped, repeated and reversed transitions.

Assignment eligibility checks reduce incorrect allocation to inactive or unauthorised accounts.

Conditional database updates provide additional protection against selected stale-state changes.

Nevertheless, concurrent requests have not been empirically tested, and SQLite locking behaviour may affect simultaneous operations.

The simplified lifecycle also reduces flexibility for cases requiring further student information or reopening.

A production workflow should support additional states, explicit transition permissions and concurrency testing.

## 9. Evaluation of audit logging

Structured audit events improve accountability by associating significant operations with actor identifiers, target references, outcomes and timestamps.

Recording successful business changes and their associated audit events within the same transaction reduces inconsistencies between operational records and audit history.

The administrator-only viewer and pagination improve controlled access and usability.

The use of fixed event metadata also reduces the risk of unnecessarily duplicating confidential case information.

However, the audit records are not immutable or cryptographically tamper-evident.

A user with direct database access could potentially modify or remove them.

Not every unsuccessful request is recorded. Anonymous requests, some CSRF failures and object-level access denials remain outside comprehensive audit coverage.

Audit storage growth, retention and monitoring also require further consideration.

A production system should use restricted append-oriented logging, independent audit storage, integrity monitoring and appropriate retention policies.

These improvements would strengthen accountability while increasing infrastructure and operational complexity.

## 10. Evaluation of testing effectiveness

The final implementation achieved:

| Metric | Result |
|---|---:|
| Automated test executions | 226 |
| Successful automated executions | 226 |
| Local combined coverage | 92.40% |
| Minimum coverage threshold | 90% |
| Manual browser checks | 22 passed |
| Bandit findings | 0 |
| Known dependency vulnerabilities reported | 0 |
| Remote CI verification | Successful, developer confirmed |

The combination of positive tests, negative tests, boundary tests, integration tests and manual acceptance testing provides stronger evidence than relying on successful functional demonstrations alone.

Database snapshots in selected tests demonstrate that rejected operations do not alter protected records.

The discovery and resolution of database, registration, CSRF and CI compatibility defects demonstrate the value of iterative verification.

However, code coverage does not measure the completeness of security assurance.

A covered statement may still contain a design flaw, and untested input combinations may produce unexpected behaviour.

The initialisation module achieved approximately 80% coverage, identifying a useful target for future testing.

Bandit and pip-audit provide complementary assurance within their respective scopes but cannot establish that the application is vulnerability-free.

## 11. Evaluation of secure development practices

The implementation baseline contained 23 Git commits, demonstrating iterative development and documented refinement.

Automated CI supports reproducibility by executing tests and security analysis in a separate environment.

The use of explicit staging and Git ignore rules reduces the risk of accidental secret disclosure.

Early development primarily used main; later secure deletion and interface changes used feature branches and merged pull requests #1 and #2.

The absence of independently reviewed changes and demonstrated branch protection limits the strength of the version-control assurance.

A professional team environment should introduce protected branches, peer review, required CI checks and controlled merging.

The CI workflow also uses version-tagged third-party actions rather than immutable commit references. Pinning trusted action revisions could reduce supply-chain risk.

## 12. Usability, performance and security trade-offs

| Design decision | Security or operational benefit | Trade-off |
|---|---|---|
| Administrative approval | Restricts immediate account access | Delays student access and increases administrative workload |
| Password hashing | Protects stored credentials | Introduces authentication processing costs |
| Strict role restrictions | Reduces unauthorised access | Requires careful management of legitimate permissions |
| Ownership and assignment filtering | Protects case confidentiality | Limits cross-team collaboration |
| CSRF protection | Prevents selected forged requests | Requires token handling and form refresh |
| Short session lifetime | Limits prolonged exposure | May interrupt legitimate work |
| Restrictive CSP | Reduces script execution risks | Restricts interactive interface features |
| Structured audit logging | Improves accountability | Adds database writes and storage overhead |
| SQLite | Simplifies local deployment | Limits concurrent write scalability |
| Retaining case records | Preserves support history | Increases retention and privacy obligations |
| Request size limits | Bounds selected resource-abuse risks | Restricts exceptionally large legitimate submissions |

These decisions reflect the needs of a limited educational prototype.

No representative load testing or formal user study has been conducted. Performance and usability trade-offs are therefore reasoned evaluations rather than experimentally measured conclusions.

## 13. Ethical and legal evaluation

Student support information may reveal sensitive personal circumstances, including health, disability and financial concerns.

The potential consequences of unauthorised disclosure extend beyond technical inconvenience and may include distress, discrimination and loss of trust.

The application supports confidentiality through role restrictions, ownership checks and data minimisation.

Synthetic data was used for development and testing to avoid unnecessary exposure of real student information.

Controlled resolved-case deletion is implemented, but an approved retention schedule, backup disposal and forensic erasure remain outstanding.

The UK GDPR principles of data minimisation, storage limitation, integrity and confidentiality are relevant to the intended system.

Technical controls alone do not establish compliance.

A production university deployment would require documented lawful processing arrangements, appropriate handling of special category data, privacy information, access governance and consideration of a data protection impact assessment.

## 14. Residual risk evaluation

| Residual risk | Priority | Recommended response |
|---|---|---|
| Unencrypted network traffic in an exposed deployment | Critical | Configure and verify production TLS |
| Database and backup exposure | High | Introduce encryption and restricted storage |
| Credential guessing and reuse | High | Rate limiting, compromised-password screening and MFA |
| Privileged account compromise | High | Strong authentication and granular permissions |
| Audit tampering | High | Independent protected audit storage |
| Excessive data retention | High | Implement approved retention and deletion procedures |
| Database loss | High | Verify encrypted backup restoration |
| Resource exhaustion | High | Rate limiting, monitoring and load testing |
| Concurrent modification | Moderate | Concurrent transaction testing and stronger transaction handling |
| Dependency vulnerabilities | Moderate | Continuous vulnerability monitoring |
| Incomplete audit coverage | Moderate | Expand security event recording |

These priorities reflect the potential consequences of processing confidential university support information.

The risk classifications are qualitative and should be validated with appropriate stakeholders.

## 15. Assessment-specific limitations

The assessment requires cumulative achievement of marking criteria.

The application demonstrates secure create, read, update and administrator-only resolved-case deletion.

The deletion tests provide supporting evidence for the cumulative CRUD criterion; the marker determines achievement.

The responsive purple-and-blue interface passed 20 developer-confirmed manual checks; formal accessibility and cross-browser compliance remain unverified.

The repository has 32 verified commits at the merged functional baseline and two merged feature pull requests; independent peer review and branch protection are unverified.

These limitations must be addressed honestly in the final assessment mapping rather than concealed by strong testing results.

## 16. Prioritised improvements

### Priority 1: Assessment completeness

- Review the secure deletion requirement.
- Verify interface quality and accessibility.
- Complete documentation and traceability.
- Reconcile all assessment evidence.

### Priority 2: Production security

- Configure production TLS.
- Encrypt sensitive stored information and backups.
- Implement rate limiting and stronger authentication.
- Establish retention and secure deletion procedures.
- Protect audit records against tampering.

### Priority 3: Operational resilience

- Verify backup restoration.
- Introduce database migration management.
- Conduct concurrent transaction and load testing.
- Establish monitoring and incident response procedures.

### Priority 4: Functional expansion

- Structured support categories.
- Confidential staff-only notes.
- Additional lifecycle states.
- Controlled archival.
- More granular permissions.

## 17. Overall evaluation

The Student Support Case Management System demonstrates the practical integration of multiple secure programming techniques within a functional Flask application.

The strongest evidence concerns role-based access, object-level confidentiality, controlled business operations, structured audit logging and repeatable security verification.

The iterative resolution of defects demonstrates that secure development requires continuous testing and refinement rather than reliance on initial design assumptions.

Nevertheless, significant production risks remain, particularly concerning encryption, authentication abuse, audit integrity, retention and operational resilience.

The artefact is therefore best characterised as a security-focused educational prototype with a verified core workflow, rather than a fully production-ready university support platform.

## 18. Reflective learning

The development process demonstrates several important secure software engineering lessons:

- Authentication does not replace authorisation.
- Role-based controls must be supplemented by object-level access checks.
- Database security features require correct configuration.
- Security hardening can introduce functional regressions.
- Automated tests must include unsuccessful and unauthorised operations.
- Security scanning results require interpretation within tool limitations.
- Accountability depends on both audit generation and audit integrity.
- Professional security evaluation must disclose residual risks.

The developer should supplement this section with personal reflections on specific implementation decisions, debugging experiences and lessons learned.

## 19. Conclusion

The project provides evidence of secure software development across requirements, design, implementation, testing and evaluation.

The implemented controls substantially improve the core support workflow compared with an unmanaged email-and-spreadsheet approach.

However, further functional development and operational safeguards are required before real sensitive student information can be processed responsibly.

The final evaluation should inform both assessment judgement and future maintenance priorities.

*AI-assisted reconciliation draft: review and validate before submission.*
