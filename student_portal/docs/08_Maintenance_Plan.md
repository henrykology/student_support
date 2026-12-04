# Student Support Case Management System

## Security Maintenance and Continuous Improvement Plan

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Date:** 4 December 2026

## 1. Purpose

This maintenance plan defines recommended activities for preserving application security, reliability, maintainability and operational accountability following initial development.

The activities represent proposed future operational practices. They are not claims that a live maintenance service has already been established.

## 2. Maintenance objectives

- Prevent avoidable security regressions.
- Identify newly disclosed dependency vulnerabilities.
- Maintain appropriate user permissions.
- Protect confidential information throughout its lifecycle.
- Preserve reliable backup and recovery arrangements.
- Review security controls as threats and requirements evolve.
- Maintain accurate technical documentation.

## 3. Maintenance responsibilities

| Role                          | Proposed responsibility                             |
| ----------------------------- | --------------------------------------------------- |
| Application maintainer        | Source code, dependencies, testing and deployment   |
| System administrator          | Infrastructure, secrets, permissions and backups    |
| Support service administrator | Account approval and operational oversight          |
| Security personnel            | Vulnerability management and incident investigation |
| Data protection stakeholders  | Retention, lawful processing and privacy governance |

These responsibilities would require formal organisational allocation before production deployment.

## 4. Recommended maintenance schedule

| Frequency                       | Activity                                                       |
| ------------------------------- | -------------------------------------------------------------- |
| Every code change               | Automated tests, coverage verification and security scans      |
| Daily in production             | Service health and security event monitoring                   |
| Weekly                          | Review dependency vulnerabilities and relevant security alerts |
| Monthly                         | Review privileged accounts and application configuration       |
| Monthly                         | Review backup integrity and storage capacity                   |
| Quarterly                       | Perform backup restoration exercises                           |
| Quarterly                       | Review threat models and residual risks                        |
| Quarterly                       | Review data retention and access permissions                   |
| Annually                        | Independent security and accessibility assessment              |
| Following significant incidents | Root cause analysis and security control review                |

The proposed frequencies should be adjusted according to organisational risk and operational requirements.

## 5. Dependency management

Production and development dependencies are maintained through requirements files.

The recommended update process is:

1. Identify available updates and relevant vulnerabilities.
2. Evaluate security impact and compatibility.
3. Create a dedicated maintenance branch.
4. Update the relevant dependency versions.
5. Execute automated regression tests.
6. Execute Bandit and pip-audit.
7. Review the changes.
8. Merge only after successful verification.
9. Update documentation where necessary.

Example dependency audit commands:

```powershell
python -m pip_audit -r requirements.txt
python -m pip_audit -r requirements-dev.txt
```

A clean audit result is time-dependent and must not be treated as permanent assurance.

## 6. Version control and change management

Future development should adopt short-lived branches with descriptive names.

Example:

```powershell
git switch -c security/dependency-update
```

Changes should be reviewed through pull requests before merging into main.

Recommended repository controls include:

- Protected main branch.
- Required CI checks.
- Restricted administrative permissions.
- Independent code review where available.
- Secret scanning.
- Dependency monitoring.
- Immutable references for trusted CI actions.

The original development primarily used main. These controls represent improvements to the existing process.

## 7. Regression testing

Every application change should preserve existing verified behaviour.

The minimum automated quality gate is:

```powershell
python -m pytest tests/ -v --cov=app --cov-branch --cov-report=term-missing --cov-report=xml --cov-fail-under=90 -W always::ResourceWarning
```

Additional tests should accompany new functionality and corrected defects.

Coverage thresholds must not be reduced merely to permit failing changes to pass CI.

Security-critical failures should prevent release until investigated and resolved.

## 8. Vulnerability management

| Severity | Proposed response target                                                      |
| -------- | ----------------------------------------------------------------------------- |
| Critical | Immediate assessment and containment; remediation prioritised within 24 hours |
| High     | Prioritised assessment and remediation within 7 days                          |
| Medium   | Planned remediation within 30 days                                            |
| Low      | Review and remediation within 90 days where appropriate                       |

These are proposed operational targets rather than existing service-level agreements.

Actual response times should reflect exploitability, exposure, business impact and available mitigations.

Unresolved vulnerabilities should be documented with an owner, justification, review date and residual risk assessment.

## 9. Backup and recovery

The current SQLite database and associated backups must be treated as restricted information.

Recommended backup controls include:

- Consistent database backup procedures.
- Encryption of backup files.
- Restricted access permissions.
- Separate protected backup storage.
- Defined retention periods.
- Integrity verification.
- Periodic restoration testing.

The project has demonstrated database backup creation and integrity checks.

Successful restoration has not yet been verified.

Recovery objectives should be established with business stakeholders before production deployment.

## 10. Account and access management

Privileged accounts should be provisioned only through trusted processes.

Periodic reviews should identify:

- Inactive student accounts.
- Staff members who have changed responsibilities.
- Unnecessary administrator accounts.
- Incorrect case assignments.
- Accounts requiring deactivation.

Production access management should support timely revocation, stronger authentication and documented approval procedures.

## 11. Audit monitoring

Audit records should be reviewed for unusual security-related behaviour, including:

- Repeated authentication failures.
- Unexpected role-based access denials.
- Unusual privileged account provisioning.
- Unexpected account approvals.
- Abnormal case reassignment patterns.
- Unexpected case lifecycle changes.

The current application provides an administrator-only audit viewer but does not implement automated alerting.

Future maintenance should introduce protected external audit storage, monitoring, retention controls and integrity verification.

## 12. Incident response

A suspected security incident should trigger the following proposed process:

1. Identify and document the suspected incident.
2. Assess affected systems, information and users.
3. Contain the exposure.
4. Preserve relevant evidence securely.
5. Investigate the underlying cause.
6. Correct the vulnerability or configuration issue.
7. Execute regression and security verification.
8. Restore normal operation.
9. Review lessons learned and update the threat model.

Incidents involving personal information should be escalated to appropriate university security and data protection personnel.

Any legal notification obligations must be assessed by authorised organisational stakeholders.

## 13. Data retention and disposal

The application implements controlled resolved-case deletion, but not automated retention or archival.

A production retention policy should define:

- The legitimate purpose of each data category.
- Appropriate retention periods.
- Authorised archival procedures.
- Secure deletion processes.
- Backup expiry arrangements.
- Audit retention requirements.
- Legal hold and investigation exceptions.

Retention decisions must balance confidentiality, accountability, operational need and applicable legal obligations.

## 14. Security improvement roadmap

| Improvement                           | Priority | Proposed verification                          |
| ------------------------------------- | -------- | ---------------------------------------------- |
| Controlled case deletion and archival | High     | Authorisation, CSRF, integrity and audit tests |
| Production TLS                        | Critical | Live certificate and transport verification    |
| Encryption at rest                    | High     | Storage and recovery security testing          |
| Authentication rate limiting          | High     | Repeated-attempt and availability tests        |
| Multi-factor authentication           | High     | Authentication integration tests               |
| Protected audit storage               | High     | Tamper-resistance and access tests             |
| Backup restoration                    | High     | Successful recovery exercise                   |
| Database migration framework          | Medium   | Migration and rollback testing                 |
| Concurrent transaction handling       | Medium   | Simultaneous request testing                   |
| Formal accessibility review           | Medium   | Accessibility evaluation                       |
| Performance and load testing          | Medium   | Representative workload measurements           |
| Additional case categories and notes  | Medium   | Functional and confidentiality tests           |

## 15. Documentation maintenance

The following documents should be updated whenever requirements, architecture, security controls or verification results change:

- Requirements specification.
- Project risk assessment.
- System design and STRIDE threat model.
- Secure implementation documentation.
- Test plan and results.
- Deployment and user guide.
- Critical evaluation.
- Requirements traceability matrix.
- Maintenance plan.

Documentation changes should identify the relevant implementation baseline.

Historical evidence should be preserved rather than overwritten to imply that later controls existed in earlier versions.

## 16. Conclusion

Security maintenance is a continuous process rather than a final development activity.

The existing automated testing and CI infrastructure provides a foundation for repeatable maintenance verification.

Production readiness would require additional operational controls, assigned responsibilities, approved risk management procedures and continuous security monitoring.

*AI-assisted reconciliation draft: review and validate before submission.*
