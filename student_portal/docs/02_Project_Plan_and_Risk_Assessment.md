# Student Support Case Management System

## Project Plan and Risk Assessment

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Date:** 4 December 2026  
**Methodology:** Secure Software Development Lifecycle (SSDLC)

## 1. Project overview

The project addresses the security and operational limitations of a university Student Support Service that relies on email and spreadsheets to manage confidential support requests.

The objective is to develop a secure, maintainable web application supporting student registration, administrative approval, case submission, staff assignment, controlled case processing and security audit logging.

This document retrospectively consolidates project planning, development milestones, risk management decisions and observed implementation outcomes. It does not represent an unchanged project plan produced before implementation.

## 2. Project objectives

- Deliver the core student support business workflow.
- Protect confidential information through layered security controls.
- Apply the SSDLC throughout development.
- Maintain traceability between business requirements, threats, controls and verification.
- Demonstrate iterative development through GitHub.
- Establish reproducible automated testing and security analysis.
- Evaluate residual risks and implementation limitations transparently.

## 3. Development methodology

The project adopts an iterative SSDLC approach. Security requirements influence architectural decisions, implementation practices, testing and evaluation.

| SSDLC stage           | Activities                                                         | Evidence                         |
| --------------------- | ------------------------------------------------------------------ | -------------------------------- |
| Requirements analysis | Stakeholder analysis and functional and security requirements      | Requirements specification       |
| Planning              | Prioritisation, milestone definition and risk identification       | Project plan and risk register   |
| Design                | Architecture, access control, database design and threat modelling | System and security design       |
| Implementation        | Flask development and security control integration                 | Source code and Git commits      |
| Testing               | Unit, integration, regression and browser testing                  | Test suite and results           |
| Deployment            | Configuration, dependency management and reproducibility           | Deployment guide and CI workflow |
| Evaluation            | Assessment of effectiveness and residual risks                     | Critical evaluation              |
| Maintenance           | Future improvements and vulnerability management                   | Maintenance plan                 |

Security verification is iterative rather than restricted to the final testing stage.

## 4. Resources and technology selection

| Resource                   | Purpose                                | Justification                                              |
| -------------------------- | -------------------------------------- | ---------------------------------------------------------- |
| Python 3.14.3              | Application development                | Supports modular development and automated testing         |
| Flask                      | Web application framework              | Lightweight architecture and extensibility                 |
| SQLite                     | Persistent data storage                | Low deployment complexity for an educational prototype     |
| SQLAlchemy                 | Database interaction                   | ORM-based parameterised operations and model relationships |
| Flask-Login                | Authentication and session integration | Reduces reliance on custom authentication mechanisms       |
| Flask-WTF                  | Form validation and CSRF protection    | Established server-side validation and request protection  |
| Werkzeug                   | Password hashing                       | Established password hashing implementation                |
| Jinja                      | HTML rendering                         | Automatic escaping in HTML templates                       |
| pytest                     | Automated testing                      | Repeatable functional and security verification            |
| pytest-cov and coverage.py | Coverage measurement                   | Quantitative assessment of exercised application code      |
| Bandit                     | Static security analysis               | Identification of recognised insecure Python patterns      |
| pip-audit                  | Dependency vulnerability analysis      | Identification of known dependency vulnerabilities         |
| Git and GitHub             | Version control                        | Traceable implementation history                           |
| GitHub Actions             | Continuous integration                 | Repeatable automated quality and security checks           |
| Visual Studio Code         | Development environment                | Integrated editing and terminal facilities                 |

The use of established security libraries reduces the risks associated with implementing cryptographic and authentication mechanisms from scratch. However, third-party components introduce dependency and configuration risks requiring continued monitoring.

## 5. Project milestones

| Milestone                                     | Completion evidence                               | Status      |
| --------------------------------------------- | ------------------------------------------------- | ----------- |
| Application foundation                        | Flask project and database configuration          | Complete    |
| Authentication and registration               | Secure password handling and account registration | Complete    |
| Administrator approval                        | Role-restricted account approval                  | Complete    |
| Automated testing foundation                  | Isolated test database and regression suite       | Complete    |
| Continuous integration                        | GitHub Actions security workflow                  | Complete    |
| Support case data model                       | Commit 8b4305a                                    | Complete    |
| Student case creation                         | Commit 5e79448                                    | Complete    |
| Student case viewing                          | Commit 0a269a7                                    | Complete    |
| Administrator assignment and staff processing | Commit 648b4db                                    | Complete    |
| Audit logging and security hardening          | Commit 648b4db                                    | Complete    |
| Final automated verification                  | 226 passing tests and 92.40% local coverage       | Complete    |
| Browser acceptance testing                    | 22 checks reported passed                         | Complete    |
| Remote CI verification                        | Successful run reported by developer              | Complete    |
| Documentation and evaluation                  | Supporting SSDLC documentation                    | In progress |
| Final submission preparation                  | Repository URL and ZIP archive                    | Pending     |

## 6. Final completion schedule

| Date            | Planned activity                                                              |
| --------------- | ----------------------------------------------------------------------------- |
| 4 December 2026 | Final verification, requirements, planning and design documentation           |
| 5 December 2026 | Implementation documentation, testing evidence, deployment and evaluation     |
| 6 December 2026 | Marking criteria review, references, AI disclosure and submission preparation |
| 7 December 2026 | Final verification, submission and contingency                                |

The schedule prioritises essential assessment requirements and allows contingency before the submission deadline.

## 7. Risk assessment methodology

Risks are evaluated using qualitative likelihood and impact scores ranging from 1 to 5.

Likelihood:

1. Rare
2. Unlikely
3. Possible
4. Likely
5. Almost certain

Impact:

1. Negligible
2. Minor
3. Moderate
4. Major
5. Severe

Risk score = Likelihood × Impact.

| Score | Classification |
| ----- | -------------- |
| 1–4   | Low            |
| 5–9   | Moderate       |
| 10–16 | High           |
| 17–25 | Critical       |

Initial risk represents the estimated exposure before mitigation. Residual risk represents estimated exposure after considering implemented controls.

These scores are qualitative engineering judgements, not statistically measured probabilities.

## 8. Security risk register

| ID   | Risk                                  | Initial L×I | Mitigation                                                               | Residual L×I | Residual level                 |
| ---- | ------------------------------------- | ----------- | ------------------------------------------------------------------------ | ------------ | ------------------------------ |
| R-01 | Credential compromise                 | 4×5=20      | Salted password hashing, validation and account approval                 | 3×5=15       | High                           |
| R-02 | Unauthorised student case access      | 4×5=20      | Authentication, RBAC and ownership filtering                             | 1×5=5        | Moderate                       |
| R-03 | Unauthorised staff case access        | 4×5=20      | Assignment-based authorisation                                           | 1×5=5        | Moderate                       |
| R-04 | Privilege escalation                  | 4×5=20      | Server-side role enforcement and trusted CLI provisioning                | 2×5=10       | High                           |
| R-05 | SQL injection                         | 4×5=20      | ORM parameterisation and input validation                                | 1×5=5        | Moderate                       |
| R-06 | Cross-site scripting                  | 4×4=16      | HTML escaping and Content Security Policy                                | 1×4=4        | Low                            |
| R-07 | Cross-site request forgery            | 4×4=16      | CSRF tokens and SameSite cookies                                         | 1×4=4        | Low                            |
| R-08 | Unauthorised case modification        | 4×4=16      | Controlled transitions and server-side validation                        | 2×4=8        | Moderate                       |
| R-09 | Repudiation of administrative actions | 4×4=16      | Structured security audit records                                        | 2×4=8        | Moderate                       |
| R-10 | Audit record tampering                | 3×5=15      | Restricted application access and no modification routes                 | 3×5=15       | High                           |
| R-11 | Database or backup theft              | 3×5=15      | Exclusion from Git and restricted local deployment                       | 3×5=15       | High                           |
| R-12 | Network interception                  | 4×5=20      | HTTPS-dependent security configuration                                   | 4×5=20       | Critical until TLS is deployed |
| R-13 | Session compromise                    | 4×5=20      | HttpOnly, SameSite, session lifetime and conditional Secure cookies      | 3×5=15       | High                           |
| R-14 | Resource exhaustion                   | 4×4=16      | Request limits and audit pagination                                      | 3×4=12       | High                           |
| R-15 | Vulnerable dependencies               | 4×4=16      | Pinned dependencies, pip-audit and CI                                    | 2×4=8        | Moderate                       |
| R-16 | Secret exposure                       | 4×5=20      | Environment configuration, Git exclusions and fail-secure initialisation | 2×5=10       | High                           |
| R-17 | Concurrent modification               | 3×4=12      | Conditional database updates                                             | 2×4=8        | Moderate                       |
| R-18 | Database loss                         | 3×5=15      | Local backups and integrity checks                                       | 3×5=15       | High                           |
| R-19 | Excessive personal data retention     | 4×4=16      | Data minimisation and restricted access                                  | 4×4=16       | High                           |
| R-20 | Software regression                   | 4×4=16      | Automated tests, coverage threshold and CI                               | 2×4=8        | Moderate                       |

Network interception risk assumes deployment over an untrusted network. The current local loopback development environment has a different exposure profile.

Residual risks remain particularly significant where encryption, rate limiting, tamper-resistant audit storage, retention controls and verified recovery procedures have not been implemented.

## 9. Project delivery risk register

| ID  | Delivery risk | Response | Current position |
| --- | ------------- | -------- |

### Final iteration and residual risk

PR #1 added deletion and PR #2 added the interface. R19 remains material because retention scheduling and backup disposal are absent. R17 remains material because max-ID allocation is not concurrency-safe. Existing risk scores are retained as qualitative estimates, not newly measured probabilities.

*AI-assisted reconciliation draft: review and validate before submission.*
