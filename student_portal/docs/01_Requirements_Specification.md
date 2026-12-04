# Student Support Case Management System

## Business and Security Requirements Specification

| Document information    | Details                                                                                                                                            |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Institution             | Leeds Trinity University                                                                                                                           |
| Module                  | COM7033 – Secure Software Development                                                                                                              |
| Assessment              | Assessment 1 – Software Artefact                                                                                                                   |
| Document version        | 1.0                                                                                                                                                |
| Date                    | 4 December 2026                                                                                                                                    |
| Development methodology | Secure Software Development Lifecycle (SSDLC)                                                                                                      |
| Implementation baseline | a50129d9a8c4064267a35a3feb26b7cac1f30166 (merged functional baseline; final comment-only verification followed on feature/final-quality-assurance) |

## 1. Introduction

### 1.1 Business background

The university Student Support Service manages requests relating to academic support, wellbeing, financial concerns, disability support and accommodation. The existing reliance on email and spreadsheets creates challenges concerning confidentiality, accountability, information consistency and case management efficiency.

The Student Support Case Management System (SSCMS) provides a centralised web-based platform through which students can submit and monitor support requests, administrators can manage account approvals and case allocation, and authorised support staff can process assigned cases.

Security is treated as an integral business requirement throughout the Secure Software Development Lifecycle rather than an additional control introduced after implementation.

### 1.2 Business problem

The existing approach introduces several potential organisational risks:

- Unauthorised access to confidential student information.
- Inconsistent management of support requests.
- Limited visibility of case progress.
- Insufficient accountability for administrative decisions.
- Accidental modification or disclosure of sensitive records.
- Difficulty reconstructing historical support activities.

The proposed system addresses these risks through centralised data management, role-based access control, controlled case lifecycle transitions and structured security audit logging.

## 2. Business objectives

| ID    | Business objective     | Success indicator                   |
-------------------------------------------------------------------------
| BO-01 | Centralise student support requests      | Requests are stored and retrieved through the application.          |
| BO-02 | Protect confidential student information | Users cannot access records outside their authorised scope.         |
| BO-03 | Improve support case management          | Cases can be assigned, processed and resolved.                      |
| BO-04 | Strengthen accountability                | Relevant security and business events are recorded.                 |
| BO-05 | Prevent unauthorised account access      | Student accounts require administrative approval.                   |
| BO-06 | Improve operational consistency          | Case status changes follow an enforced lifecycle.                   |
| BO-07 | Support maintainability                  | Modular code, automated testing and version control are maintained. |
| BO-08 | Reduce security-related operational risk | Security controls are implemented and systematically verified.      |

## 3. Stakeholder analysis

### 3.1 Students

Students require a straightforward mechanism for requesting support and monitoring the progress of their own cases.

Their primary needs include:

- Secure account registration and authentication.
- Confidential submission of support requests.
- Access to their own case records.
- Visibility of case progress.
- Protection against unauthorised disclosure.

### 3.2 Support staff

Support staff require controlled access to the cases for which they are responsible.

Their primary needs include:

- Secure authentication.
- Access to assigned support cases.
- Access to information necessary for processing those cases.
- Controlled modification of case status.
- Protection against unauthorised access to other staff members' assigned cases.

### 3.3 Administrators

Administrators require oversight of account approval, case allocation and security-related activities.

Their primary needs include:

- Reviewing pending student registrations.
- Approving eligible student accounts.
- Reviewing submitted support cases.
- Assigning and reassigning unresolved cases.
- Managing case status where necessary.
- Reviewing security audit records.

### 3.4 Technical maintainers

Technical maintainers require a reproducible and maintainable application environment.

Their responsibilities include:

- Secure application configuration.
- Trusted provisioning of privileged accounts.
- Dependency management.
- Database maintenance and backup.
- Security testing and vulnerability monitoring.
- Controlled deployment and version management.

### 3.5 University management and data protection stakeholders

University management and data protection stakeholders require appropriate protection of personal information, operational accountability and responsible management of information throughout its lifecycle.

The application supports these objectives through access restrictions, data minimisation and audit logging. However, organisational compliance requires additional policies and operational controls beyond the implemented software.

## 4. Functional requirements

Priority classification follows the MoSCoW approach: Must have, Should have, Could have and Won't have in the current release.

| ID    | Functional requirement                                                                   | Priority | Status                                                          |
| ----- | ---------------------------------------------------------------------------------------- | -------- | --------------------------------------------------------------- |
| FR-01 | Students shall register an account.                                                      | Must     | Implemented                                                     |
| FR-02 | New student accounts shall remain pending until approved.                                | Must     | Implemented                                                     |
| FR-03 | Administrators shall review pending student accounts.                                    | Must     | Implemented                                                     |
| FR-04 | Administrators shall approve eligible student accounts.                                  | Must     | Implemented                                                     |
| FR-05 | Active users shall authenticate securely.                                                | Must     | Implemented                                                     |
| FR-06 | Authenticated users shall be able to log out.                                            | Must     | Implemented                                                     |
| FR-07 | Students shall submit support requests.                                                  | Must     | Implemented                                                     |
| FR-08 | Students shall view their own support cases.                                             | Must     | Implemented                                                     |
| FR-09 | Administrators shall review all submitted support cases.                                 | Must     | Implemented                                                     |
| FR-10 | Administrators shall assign cases to eligible staff.                                     | Must     | Implemented                                                     |
| FR-11 | Administrators shall reassign unresolved cases.                                          | Should   | Implemented                                                     |
| FR-12 | Staff shall view only cases assigned to them.                                            | Must     | Implemented                                                     |
| FR-13 | Staff shall update the status of their assigned cases.                                   | Must     | Implemented                                                     |
| FR-14 | Case status changes shall follow an authorised lifecycle.                                | Must     | Implemented                                                     |
| FR-15 | Students shall monitor case progress.                                                    | Must     | Implemented                                                     |
| FR-16 | Trusted maintainers shall provision administrator and staff accounts.                    | Must     | Implemented                                                     |
| FR-17 | Relevant security and business events shall be recorded.                                 | Must     | Implemented                                                     |
| FR-18 | Administrators shall review security audit records.                                      | Must     | Implemented                                                     |
| FR-19 | Audit records shall be presented using pagination.                                       | Should   | Implemented                                                     |
| FR-20 | The system should support controlled archival of completed cases.                        | Should   | Not implemented                                                 |
| FR-21 | The system should support structured support categories.                                 | Should   | Not implemented                                                 |
| FR-22 | The system should support confidential staff-only case notes.                            | Should   | Not implemented                                                 |
| FR-23 | The system should support controlled deletion according to an approved retention policy. | Should   | Partial: resolved-case deletion implemented; policy outstanding |
| FR-24 | The system should support an awaiting-student case status.                               | Should   | Not implemented                                                 |

The current implementation concentrates on the core support workflow. Structured categories, staff-only notes and archival remain functional gaps requiring further development.

The MoSCoW classifications represent project prioritisation decisions and do not override the university's assessment requirements.

## 5. Role-based access control requirements

| Operation                     | Student | Staff                      | Administrator              | Trusted maintainer                         |
| ----------------------------- | ------- | -------------------------- | -------------------------- | ------------------------------------------ |
| Public student registration   | Yes     | No privileged registration | No privileged registration | No privileged registration                 |
| Submit support case           | Yes     | No                         | No                         | No                                         |
| View own student cases        | Yes     | No                         | No through student routes  | No                                         |
| View assigned staff cases     | No      | Assigned only              | No through staff routes    | No                                         |
| View all cases                | No      | No                         | Yes                        | No application permission                  |
| Approve student accounts      | No      | No                         | Yes                        | No application permission                  |
| Assign or reassign cases      | No      | No                         | Yes                        | No application permission                  |
| Update case status            | No      | Assigned only              | Yes                        | No application permission                  |
| View audit records            | No      | No                         | Yes                        | No application permission                  |
| Provision privileged accounts | No      | No                         | No through web interface   | Trusted CLI                                |
| Delete support cases          | No      | No                         | No                         | Resolved cases only; explicit confirmation |
| Modify audit records          | No      | No                         | No                         | Resolved cases only; explicit confirmation |

Technical maintainers with direct operating system or database access possess capabilities outside the application permission model. Such access must be restricted through operational security controls.

## 6. Support case lifecycle

The implemented lifecycle consists of three states:

1. Open: the support request has been submitted.
2. In Progress: an authorised staff member or administrator has initiated processing.
3. Resolved: the support request has reached its final implemented state.

Permitted transitions:

- Open to In Progress.
- In Progress to Resolved.

The application rejects attempts to skip lifecycle stages, repeat completed transitions or reopen resolved cases.

The simplified lifecycle reduces invalid state transitions and supports consistent processing. However, it does not implement the scenario's full example lifecycle, particularly the Awaiting Student state.

## 7. Data classification

| Data asset                     | Classification | Security concern                                                     |
| ------------------------------ | -------------- | -------------------------------------------------------------------- |
| Student full name              | Confidential   | Personal identification                                              |
| Student email address          | Confidential   | Personal identification and account targeting                        |
| Password hash                  | Restricted     | Credential compromise                                                |
| Account role and status        | Confidential   | Privilege manipulation                                               |
| Support case title             | Confidential   | Possible disclosure of personal circumstances                        |
| Support case description       | Restricted     | Potentially sensitive wellbeing, financial or disability information |
| Case ownership                 | Confidential   | Unauthorised record access                                           |
| Case assignment                | Confidential   | Disclosure of operational responsibilities                           |
| Case status                    | Confidential   | Disclosure of support activities                                     |
| Security audit records         | Restricted     | Exposure of security and operational information                     |
| Application secret key         | Restricted     | Session and token integrity                                          |
| Database backups               | Restricted     | Concentrated exposure of stored information                          |
| Public application information | Public         | Integrity and availability                                           |

Support case descriptions may contain health-related or disability-related information. Depending on their content, such information may constitute special category personal data under UK data protection legislation.

Consequently, production deployment would require appropriate lawful processing arrangements, access restrictions, retention policies and organisational safeguards.

## 8. Security requirements

| ID    | Security requirement                                                               | Associated threat                    | Status                                                     |
| ----- | ---------------------------------------------------------------------------------- | ------------------------------------ | ---------------------------------------------------------- |
| SR-01 | Passwords shall be stored using secure salted hashing.                             | Credential disclosure                | Implemented                                                |
| SR-02 | Password length shall be validated.                                                | Weak credentials and excessive input | Implemented                                                |
| SR-03 | Authentication shall reject inactive and unapproved accounts.                      | Spoofing                             | Implemented                                                |
| SR-04 | Protected routes shall require authentication.                                     | Unauthorised access                  | Implemented                                                |
| SR-05 | Server-side role-based authorisation shall be enforced.                            | Elevation of privilege               | Implemented                                                |
| SR-06 | Student case access shall be restricted by ownership.                              | Information disclosure and IDOR      | Implemented                                                |
| SR-07 | Staff case access shall be restricted by assignment.                               | Information disclosure and IDOR      | Implemented                                                |
| SR-08 | State-changing web requests shall require CSRF protection.                         | Cross-site request forgery           | Implemented                                                |
| SR-09 | User input shall be validated on the server.                                       | Tampering and malformed input        | Implemented                                                |
| SR-10 | Untrusted content shall be escaped during HTML rendering.                          | Cross-site scripting                 | Implemented                                                |
| SR-11 | Database operations shall use parameterised ORM queries.                           | SQL injection                        | Implemented                                                |
| SR-12 | Database constraints shall protect referential integrity.                          | Data corruption                      | Implemented                                                |
| SR-13 | Ownership and privilege attributes shall be controlled by the server.              | Mass assignment                      | Implemented                                                |
| SR-14 | Case status transitions shall be validated.                                        | Unauthorised state modification      | Implemented                                                |
| SR-15 | Assignment shall be restricted to active staff accounts.                           | Incorrect or unauthorised allocation | Implemented                                                |
| SR-16 | Relevant security events shall be recorded.                                        | Repudiation                          | Implemented                                                |
| SR-17 | Audit viewing shall be restricted to administrators.                               | Information disclosure               | Implemented                                                |
| SR-18 | Audit details shall exclude credentials and confidential case content.             | Sensitive information leakage        | Implemented for tested events                              |
| SR-19 | Application secrets shall be excluded from version control.                        | Secret exposure                      | Implemented                                                |
| SR-20 | Session cookies shall use appropriate security attributes.                         | Session compromise                   | Implemented                                                |
| SR-21 | Session lifetime shall be restricted.                                              | Prolonged session exposure           | Configured                                                 |
| SR-22 | Security response headers shall be applied.                                        | Browser-based attacks                | Implemented                                                |
| SR-23 | Request size and database identifiers shall be bounded.                            | Resource abuse and malformed input   | Implemented                                                |
| SR-24 | Application debug mode shall be disabled by default.                               | Information disclosure               | Implemented                                                |
| SR-25 | Dependencies shall undergo vulnerability analysis.                                 | Vulnerable software components       | Verified                                                   |
| SR-26 | Source code shall undergo static security analysis.                                | Insecure programming patterns        | Verified                                                   |
| SR-27 | Sensitive authenticated responses shall discourage caching.                        | Residual information disclosure      | Implemented                                                |
| SR-28 | Production communications shall be protected using HTTPS.                          | Network interception                 | Configuration supported; deployment unverified             |
| SR-29 | Sensitive stored data and backups shall receive appropriate encryption protection. | Database theft                       | Not implemented                                            |
| SR-30 | Concurrent modifications shall preserve business invariants.                       | Race conditions                      | Partially mitigated                                        |
| SR-31 | Audit records shall receive tamper-resistant protection.                           | Repudiation and audit manipulation   | Not fully implemented                                      |
| SR-32 | Authentication attempts shall receive rate-limiting protection.                    | Brute force and denial of service    | Not implemented                                            |
| SR-33 | Data retention and deletion shall follow approved policies.                        | Excessive retention                  | Partial: controlled deletion; retention policy outstanding |
| SR-34 | Backup restoration shall be periodically verified.                                 | Data loss and service disruption     | Restoration unverified                                     |

## 9. Non-functional requirements

| ID     | Requirement         | Acceptance criterion                                          | Current position                        |
| ------ | ------------------- | ------------------------------------------------------------- | --------------------------------------- |
| NFR-01 | Maintainability     | Modular application structure and documented responsibilities | Implemented                             |
| NFR-02 | Testability         | Automated unit and integration testing                        | Verified                                |
| NFR-03 | Code coverage       | Minimum 90% combined statement and branch coverage            | 92.40% achieved                         |
| NFR-04 | Reliability         | All planned automated tests pass                              | 226/226 passed                          |
| NFR-05 | Usability           | Core workflows can be completed through a browser             | 22/22 manual checks reported passed     |
| NFR-06 | Reproducibility     | Automated CI executes testing and security scans              | CI success reported                     |
| NFR-07 | Security quality    | No unresolved findings from final Bandit scan                 | Zero findings                           |
| NFR-08 | Dependency security | No known vulnerabilities reported by final pip-audit scans    | Zero known vulnerabilities              |
| NFR-09 | Scalability         | Storage and application design support future migration       | Partially addressed                     |
| NFR-10 | Availability        | Operational backup, recovery and availability procedures      | Partially addressed                     |
| NFR-11 | Accessibility       | Interface supports accessible interaction                     | Formal accessibility assessment pending |
| NFR-12 | Performance         | Acceptable response times under representative workloads      | Load testing not performed              |

## 10. Ethical and professional requirements

The system must support responsible management of sensitive student information.

The principal ethical requirements are:

- Collect only information necessary to provide student support.
- Restrict access according to legitimate operational responsibilities.
- Prevent unauthorised disclosure of confidential circumstances.
- Maintain accountability for significant security and business activities.
- Avoid using real student information during development and testing.
- Communicate security limitations transparently.
- Establish appropriate data retention and disposal procedures before production use.
- Ensure that automated tools support rather than replace professional judgement.

Relevant legal and professional considerations include the UK GDPR, the Data Protection Act 2018 and established secure software engineering practices.

The implemented controls contribute towards these objectives but do not independently demonstrate full legal or regulatory compliance.

## 11. Acceptance criteria and verification summary

| Acceptance criterion                     | Evidence                                     | Result                     |
| ---------------------------------------- | -------------------------------------------- | -------------------------- |
| Secure account registration and approval | Registration and administrator tests         | Pass                       |
| Authentication and password protection   | Authentication and model tests               | Pass                       |
| Student case confidentiality             | Case viewing tests                           | Pass                       |
| Secure administrator case assignment     | Case assignment tests                        | Pass                       |
| Staff case confidentiality and lifecycle | Staff case tests                             | Pass                       |
| Security audit logging                   | Final security tests                         | Pass                       |
| Application security hardening           | Final security tests                         | Pass                       |
| Complete automated regression suite      | 226 test executions                          | Pass                       |
| Minimum coverage threshold               | Coverage report                              | Pass – 92.40%              |
| Static security analysis                 | Bandit final report                          | Zero findings              |
| Dependency vulnerability analysis        | Production and development pip-audit reports | Zero known vulnerabilities |
| End-to-end browser workflow              | 22 manual verification checks                | Pass – developer confirmed |
| Continuous integration                   | GitHub Actions                               | Pass – developer confirmed |

These results relate to the tested implementation baseline and do not constitute a guarantee that the application is free from vulnerabilities.

## 12. Requirements traceability example

| Business objective           | Functional requirement      | Threat                 | Security requirement    | Verification                   |
| ---------------------------- | --------------------------- | ---------------------- | ----------------------- | ------------------------------ |
| BO-02: Confidentiality       | FR-08: View own cases       | Information disclosure | SR-06: Ownership checks | Student case viewing tests     |
| BO-03: Case management       | FR-10: Assign cases         | Elevation of privilege | SR-05 and SR-15         | Administrator assignment tests |
| BO-04: Accountability        | FR-17: Record events        | Repudiation            | SR-16 and SR-18         | Audit logging tests            |
| BO-05: Account protection    | FR-02: Pending registration | Spoofing               | SR-03                   | Authentication tests           |
| BO-06: Consistent processing | FR-14: Controlled lifecycle | Tampering              | SR-14                   | Staff lifecycle tests          |
| BO-07: Maintainability       | NFR-02: Automated testing   | Regression risk        | SR-25 and SR-26         | CI and security scan reports   |

A more comprehensive requirements traceability matrix will accompany the system design and testing documentation.

## 13. Scope limitations and future requirements

The current artefact is an educational prototype rather than a production-ready university information system.

The following limitations require further consideration:

- Automated retention and archival; controlled resolved-case deletion is implemented.
- Structured support categories and staff-only notes.
- Additional case lifecycle states.
- Encryption of stored case information and backups.
- Production HTTPS deployment.
- Authentication rate limiting and multi-factor authentication.
- Tamper-resistant external audit storage.
- Concurrent transaction testing.
- Formal accessibility and performance testing.
- Database scalability and disaster recovery verification.

These limitations should be prioritised according to business impact, threat likelihood, regulatory expectations and available development resources.

## 14. Conclusion

The requirements specification establishes a traceable relationship between the university support scenario, stakeholder needs, functional requirements, security threats and implemented controls.

The application demonstrates the core student support workflow with role-based access control, controlled case processing and security audit logging. Automated and manual verification provide evidence of the effectiveness of the tested controls.

Remaining functional and security gaps are explicitly identified to support transparent evaluation and future development.

## 15. Source documents

- Leeds Trinity University. (2026). COM7033 Assessment 1 Brief 2026–27 [Module assessment brief].
- Leeds Trinity University. (2026). COM7033 Assessment 1 Scenario 2026–27: Student Support Case Management System [Assessment scenario].
- Student Support Case Management System source code, automated tests and security analysis reports, implementation commit a50129d9a8c4064267a35a3feb26b7cac1f30166 (merged functional baseline; final comment-only verification followed on feature/final-quality-assurance).

External technical and legislative references will be verified and consolidated during the final documentation review. Generative AI assistance must be acknowledged in the accompanying AI use statement.

### Final interface and deletion requirements

UI-001–012: consistent identity, responsive layout, role navigation, readable authentication forms, status indicators, tables/details, feedback, destructive-action styling, keyboard focus, security preservation, local assets and reusable templates. FR-23 is partially satisfied: administrators may delete resolved cases only; approved retention policy remains outstanding.


