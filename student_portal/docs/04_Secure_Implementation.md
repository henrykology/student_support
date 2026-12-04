# Student Support Case Management System

## Secure Implementation Documentation

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Date:** 4 December 2026  
**Implementation baseline:** a50129d9a8c4064267a35a3feb26b7cac1f30166 (merged functional baseline; final comment-only verification followed on feature/final-quality-assurance)

## 1. Introduction

The Student Support Case Management System implements a modular Flask application designed to protect confidential student information while supporting account approval, case submission, administrative assignment and staff case processing.

Security controls were integrated iteratively throughout development and verified using automated tests, manual browser testing, static analysis and dependency vulnerability scanning.

This document explains the implemented controls, their relationship to identified threats, their technical justification and their limitations.

## 2. Secure development principles

The implementation applies the following principles:

- Least privilege.
- Defence in depth.
- Secure defaults.
- Server-side validation.
- Fail-secure initialisation.
- Separation of responsibilities.
- Data minimisation.
- Accountability.
- Controlled state transitions.

These principles reduce reliance on individual security mechanisms and support a layered security architecture.

## 3. Technology and framework integration

| Technology     | Implementation purpose     | Security contribution                                |
| -------------- | -------------------------- | ---------------------------------------------------- |
| Flask          | Web application framework  | Modular routing and centralised configuration        |
| Flask-Login    | Authentication integration | Protected routes and authenticated user management   |
| Flask-WTF      | Form handling              | CSRF protection and server-side validation           |
| WTForms        | Input validation           | Required fields and input length restrictions        |
| Werkzeug       | Password handling          | Salted password hashing and verification             |
| SQLAlchemy     | Database interaction       | Parameterised ORM queries and transaction management |
| SQLite         | Persistent storage         | Relational constraints and transaction support       |
| Jinja          | HTML rendering             | Automatic HTML escaping                              |
| python-dotenv  | Environment configuration  | Separation of local secrets from source code         |
| pytest         | Automated verification     | Repeatable functional and security tests             |
| Bandit         | Static analysis            | Detection of recognised insecure Python patterns     |
| pip-audit      | Dependency analysis        | Identification of known dependency vulnerabilities   |
| GitHub Actions | Continuous integration     | Automated security and quality verification          |

Established third-party libraries were selected instead of developing custom authentication, cryptographic and CSRF mechanisms.

This reduces implementation complexity but introduces dependency management and configuration responsibilities.

## 4. Authentication and password security

**Requirements:** SR-01, SR-02, SR-03, SR-04  
**Threats:** T-S01, T-S02  
**Implementation:** app/models.py, app/routes/auth.py, app/__init__.py

### 4.1 Password hashing

Passwords are processed using Werkzeug password hashing functions.

The User model provides dedicated methods for setting and verifying passwords. The database stores password hashes rather than plaintext credentials.

The implementation uses scrypt-based password hashing, as observed during staff account provisioning.

Scrypt introduces computational and memory costs that increase the difficulty of offline password guessing.

Automated verification demonstrates that:

- Stored passwords differ from their plaintext values.
- Correct passwords are accepted.
- Incorrect passwords are rejected.
- Identical passwords generate different salted hashes.

Password hashing protects stored credentials but does not encrypt support case information.

### 4.2 Password validation

Registration and privileged account provisioning enforce passwords between 12 and 128 characters.

The minimum length discourages very short passwords. The maximum length bounds excessive password input and associated processing costs.

Password confirmation reduces accidental credential entry errors.

These controls do not establish password strength independently of user behaviour. Compromised-password screening, rate limiting and multi-factor authentication remain future improvements.

### 4.3 Account approval

Public registration creates student accounts with pending status.

The role and account status are assigned by server-side logic rather than accepted from submitted form fields.

Pending, rejected and inactive accounts are prevented from authenticating successfully.

Administrative approval activates eligible student accounts and records approval metadata.

This workflow reduces unauthorised access but does not independently establish that an applicant is a genuine university student.

## 5. Role-based access control

**Requirements:** SR-04, SR-05, SR-13, SR-15  
**Threats:** T-E01, T-E02, T-E03  
**Implementation:** app/security.py and protected route modules

The application defines three principal roles:

- Student.
- Staff.
- Administrator.

A reusable role_required decorator combines authenticated access with server-side role verification.

Authenticated users attempting operations outside their permitted roles receive an HTTP 403 response.

Role-denied operations also generate structured security audit events.

The user interface presents role-appropriate navigation, but hidden links are not treated as security controls. Authorisation is enforced independently within protected routes.

This approach supports least privilege and reduces duplication of access control logic.

## 6. Object-level authorisation

**Requirements:** SR-06, SR-07  
**Threats:** T-I01, T-I02  
**Implementation:** app/routes/cases.py

Role-based authorisation alone is insufficient because users sharing the same role may have different permissions over individual records.

Student case queries are restricted by the authenticated student's identifier.

Staff case queries are restricted by the authenticated staff member's assignment identifier.

Consequently, changing a case identifier in a URL does not automatically grant access to another user's record.

Unauthorised and nonexistent case identifiers produce HTTP 404 responses in the relevant object-scoped routes.

Automated tests compare these responses and verify that unauthorised operations do not modify stored records.

This mitigates insecure direct object reference risks and supports confidentiality between users.

## 7. Cross-site request forgery protection

**Requirements:** SR-08, SR-20  
**Threat:** T-T03  
**Implementation:** Flask-WTF and state-changing HTML forms

CSRFProtect is initialised centrally within the Flask application.

State-changing forms include CSRF tokens that are validated before protected operations proceed.

Operations protected by CSRF include:

- Registration.
- Login.
- Logout.
- Student approval.
- Case creation.
- Case assignment.
- Case status modification.

State-changing operations use POST requests rather than GET requests.

Automated tests confirm rejection of requests containing missing CSRF tokens and unsupported HTTP methods.

The configured CSRF token lifetime is 3,600 seconds. Actual time-based token expiry has not been independently verified.

## 8. Input validation and mass-assignment protection

**Requirements:** SR-09, SR-13, SR-23  
**Threats:** T-T02, T-D01, T-E02

Server-side validation is applied to registration, authentication, support case creation and administrative operations.

| Input                | Implemented restriction                                              |
| -------------------- | -------------------------------------------------------------------- |
| Full name            | Required and maximum 150 characters for student registration         |
| Email                | Required, validated and bounded to 150 characters                    |
| Password             | Registration length between 12 and 128 characters                    |
| Login password       | Required and maximum 128 characters                                  |
| Case title           | Between 5 and 150 characters                                         |
| Case description     | Between 10 and 5,000 characters                                      |
| Database identifiers | Positive integers within the signed 64-bit database identifier range |
| Staff assignment     | Existing active staff account                                        |
| Case status          | Permitted lifecycle values and transitions                           |

Case titles and descriptions are normalised by removing surrounding whitespace.

Sensitive attributes such as role, account status, student ownership and initial case assignment are established by server-side logic.

Tests demonstrate that manipulated form fields cannot override these values.

The application also bounds request content to 64 KiB, form memory to 64 KiB and form parts to 100.

These limits reduce certain malformed-input and resource-abuse risks but do not provide comprehensive denial-of-service protection.

## 9. SQL injection mitigation and database integrity

**Requirements:** SR-11, SR-12  
**Threats:** T-T01, T-T05  
**Implementation:** app/models.py and SQLAlchemy queries

Database operations use SQLAlchemy ORM queries rather than constructing SQL statements through direct concatenation of untrusted input.

This separates query structure from supplied parameter values.

Database integrity is supported through:

- Primary keys.
- Unique email addresses.
- Non-null constraints.
- Foreign key relationships.
- Support case status constraints.
- Audit outcome constraints.
- Restricted deletion of referenced users.

SQLite foreign key enforcement is enabled explicitly through a database connection event listener.

Tests confirm that invalid foreign key references and unsupported case statuses are rejected.

The database design protects relational integrity but does not independently enforce every business-level validation rule. SQLite string length declarations, for example, do not automatically enforce application field length restrictions.

## 10. Cross-site scripting mitigation

**Requirements:** SR-10, SR-22  
**Threat:** T-I03

Untrusted content is rendered using Jinja HTML templates with automatic escaping.

The application does not deliberately render submitted case descriptions as trusted HTML.

A restrictive Content Security Policy further limits browser script execution.

Automated tests verify that potentially executable HTML submitted through support case fields is escaped in rendered responses.

These tests establish output-encoding behaviour. They do not constitute a comprehensive browser-based XSS penetration assessment.

## 11. Secure case assignment and lifecycle

**Requirements:** SR-07, SR-14, SR-15, SR-30  
**Threats:** T-T04, T-T05, T-E03

Administrators may assign unresolved cases to active staff accounts.

Assignment requests are rejected when:

- The case does not exist.
- The case has been resolved.
- The supplied staff identifier is invalid.
- The selected account does not exist.
- The selected account is not active staff.

Duplicate assignments are handled without changing the case.

Staff members can update only cases assigned to them.

The implemented lifecycle permits:

Open → In Progress → Resolved.

Invalid, repeated and skipped transitions are rejected.

Conditional database updates are used in account approval, case assignment and status modification to reduce the possibility of stale-state changes.

The application verifies the number of affected records before committing these operations.

This provides protection against some conflicting modifications, but simultaneous database operations have not been independently tested under concurrent workloads.

## 12. Security audit logging

**Requirements:** SR-16, SR-17, SR-18, SR-31  
**Threats:** T-R01, T-R02, T-I04  
**Implementation:** app/audit.py and AuditLog model

The application implements structured security audit events.

Supported actions include:

| Audit action        | Purpose                                                             |
| ------------------- | ------------------------------------------------------------------- |
| LOGIN_SUCCESS       | Record successful credential verification and account authorisation |
| LOGIN_FAILURE       | Record failed or denied authentication                              |
| LOGOUT              | Record user-initiated logout                                        |
| STUDENT_REGISTERED  | Record student account registration                                 |
| STUDENT_APPROVED    | Record administrative approval                                      |
| ADMIN_CREATED       | Record trusted administrator provisioning                           |
| STAFF_CREATED       | Record trusted staff provisioning                                   |
| CASE_CREATED        | Record support case creation                                        |
| CASE_ASSIGNED       | Record initial case assignment                                      |
| CASE_REASSIGNED     | Record case reassignment                                            |
| CASE_STATUS_UPDATED | Record authorised status modification                               |
| ACCESS_DENIED       | Record role-based access denial                                     |

Audit events contain an action, outcome, timestamp, optional actor identifier, optional target reference and bounded event details.

The audit utility validates supported action names, outcomes, target types and maximum detail length.

Successful business operations and their associated audit records are committed within the same database transaction.

Audit details use controlled metadata rather than recording passwords, session tokens or complete case descriptions.

The administrator audit viewer is protected by role-based access control and uses pagination.

### 12.1 Audit limitations

The application does not provide cryptographically tamper-evident or immutable audit storage.

Direct database access could permit audit manipulation.

Anonymous access attempts, all CSRF failures and every object-level denial are not comprehensively recorded.

Audit retention, external log monitoring and storage growth controls remain outstanding.

Authentication and logout events describe application decisions; they do not independently prove that a session cookie was successfully delivered to the browser.

## 13. Session security

**Requirements:** SR-19, SR-20, SR-21, SR-27, SR-28

The application uses Flask session handling with Flask-Login integration.

| Configuration                | Implemented value          |
| ---------------------------- | -------------------------- |
| SESSION_COOKIE_HTTPONLY      | True                       |
| SESSION_COOKIE_SAMESITE      | Lax                        |
| SESSION_COOKIE_SECURE        | Dependent on HTTPS_ENABLED |
| PERMANENT_SESSION_LIFETIME   | 30 minutes                 |
| SESSION_REFRESH_EACH_REQUEST | False                      |
| WTF_CSRF_TIME_LIMIT          | 3,600 seconds              |

Successful login establishes a permanent Flask session.

The user loader validates stored identifiers and rejects inactive accounts.

This reduces continued access after account deactivation.

The configured session lifetime is not equivalent to a separately implemented strict inactivity timer. Session modification may affect cookie expiry.

Secure cookies are disabled in the local HTTP development environment and enabled when HTTPS_ENABLED is configured as true.

Production TLS termination must be established separately


## 14. HTTP security headers

Requirements: SR-22, SR-27

Security headers are applied centrally through an application response handler.

Header

Security purpose

X-Content-Type-Options: nosniff

Discourage MIME-type interpretation changes

X-Frame-Options: DENY

Reduce clickjacking exposure

Referrer-Policy: no-referrer

Restrict referrer information disclosure

Content-Security-Policy

Restrict resource loading and script execution

Permissions-Policy

Disable unnecessary camera, microphone and geolocation access

Cache-Control

Discourage storage of sensitive responses

Pragma: no-cache

Provide additional cache-related compatibility

Strict-Transport-Security

Enforce HTTPS in supporting browsers when correctly deployed

The Content Security Policy prohibits script execution and external resource loading by default, while allowing inline styles required by the current interface.

HSTS is applied conditionally when HTTPS_ENABLED is true.

Automated tests verify header presence and selected configuration behaviour.

The tests do not independently establish production transport security.

## 15. Secret and configuration management

Requirements: SR-19, SR-24

The application obtains its secret key through environment configuration.

Initialisation fails if a secret key is missing.

The local .env file, database files, backups, virtual environment and generated caches are excluded from version control through ignore rules.

Debug mode is disabled by default, and local execution binds to the loopback interface.

Explicit Git staging reduces accidental inclusion of unrelated or sensitive files.

These practices reduce secret exposure but do not replace production secret management, key rotation or repository history scanning.

## 16. Trusted privileged account provisioning

Administrator and staff accounts are created through trusted Flask CLI commands rather than public registration.

The provisioning workflow uses hidden password entry and password confirmation.

Duplicate account email addresses are rejected.

Staff provisioning includes additional name and email validation.

Privileged roles and active status are assigned by trusted application logic.

This design separates public account registration from privileged account creation.

Its security depends on restricting operating system access to the provisioning environment.

## 17. Continuous security verification

The GitHub Actions workflow executes automated tests, coverage measurement, Bandit analysis and production and development dependency audits.

The workflow uses Ubuntu 24.04 and Python 3.14.3.

The minimum combined coverage requirement is 90%.

Final local verification produced:

226 successful automated test executions.

92.40% combined statement and branch coverage.

Zero Bandit findings across 1,062 scanned lines.

Zero known vulnerabilities reported by both dependency audits.

Remote CI verification was subsequently reported successful.

The pipeline provides repeatable verification but cannot establish that every security vulnerability has been identified.

## 18. Implementation limitations

The following controls remain incomplete or outside the current prototype scope:

Encryption of stored case information and backups.

Production TLS deployment.

Authentication rate limiting and MFA.

Automated retention and archival; controlled resolved-case deletion is implemented.

Comprehensive audit event coverage.

Tamper-resistant audit storage.

Concurrent transaction verification.

Verified backup restoration.

Formal accessibility and performance testing.

Production database migration and operational monitoring.

The application must not be represented as ready to process real sensitive student information without addressing these limitations.

## 19. Conclusion

The implementation demonstrates multiple complementary secure programming techniques and established third-party security frameworks.

The controls address identified authentication, authorisation, injection, request forgery, data integrity and accountability risks.

Automated and manual verification support the effectiveness of the tested controls, while documented limitations identify the work required for a production-grade deployment.

### Final deletion and presentation design

POST `/admin/cases/<int:case_id>/delete` requires administrator role, valid CSRF, resolved status and exact `DELETE` confirmation. Conditional deletion and CASE_DELETED audit insertion commit together; exceptions roll back. Audit target IDs remain after deletion. `next_case_id()` uses the maximum current case and historical audited case ID plus one; concurrent allocation can collide and retention of audit history is required. Shared `base.html` and local `app/static/css/style.css` implement the purple-and-blue interface without external assets or JavaScript. Navigation visibility is not an authorisation boundary.

*AI-assisted reconciliation draft: review and validate before submission.*
