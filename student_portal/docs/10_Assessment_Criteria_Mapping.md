# Student Support Case Management System

## Assessment Criteria Mapping

**Module:** COM7033 – Secure Software Development  
**Assessment:** Software Artefact  
**Weighting:** 70%  
**Submission deadline:** 7 December 2026  
**Version:** 1.0

## 1. Purpose

This document maps the application and supporting evidence against the published assessment criteria.

The assessment uses cumulative marking bands. Evidence supporting higher-band criteria does not automatically compensate for missing lower-band requirements.

This mapping is a self-assessment of available evidence rather than a prediction of the awarded mark.

## 2. Pass criteria — 50%

| Criterion                                             | Supporting evidence                            | Current position |
| ----------------------------------------------------- | ---------------------------------------------- | ---------------- |
| Business objectives and basic functional requirements | Requirements specification                     | Supported        |
| At least one security concern and control             | STRIDE model and implemented security controls | Supported        |
| Basic Flask application with functional interface     | Application and browser verification           | Supported        |
| Database storage and retrieval                        | SQLite and SQLAlchemy models                   | Supported        |
| At least one GitHub commit                            | Implementation history                         | Supported        |
| Description of business goal achievement              | Requirements and critical evaluation           | Supported        |

## 3. Merit criteria — 60%

| Criterion                                                                          | Supporting evidence                                | Current position                                  |
| ---------------------------------------------------------------------------------- | -------------------------------------------------- | ------------------------------------------------- |
| Structured business analysis distinguishing student, staff and administrator needs | Requirements specification                         | Supported                                         |
| Derived security requirements and at least two security techniques                 | Requirements, threat model and implementation      | Supported                                         |
| Fully functional application with user-friendly interface                          | Browser acceptance checks                          | Core workflow verified; usability review required |
| Appropriate database solution                                                      | Database design and integrity tests                | Supported                                         |
| Secure create, update and delete operations                                        | Creation, assignment, lifecycle and deletion tests | Supported by deletion tests                       |
| At least three meaningful GitHub commits                                           | Git history                                        | Supported                                         |
| Partial code commenting and at least one unit test                                 | Source code and automated tests                    | Supported                                         |

Secure resolved-case deletion is implemented and supported by 24 automated executions and 14 developer-confirmed manual checks.

## 4. Distinction criteria — 70%

| Criterion                                                             | Supporting evidence                                                          | Current position                                                |
| --------------------------------------------------------------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Defined trust boundaries and justified controls                       | Six trust boundaries and STRIDE documentation                                | Supported                                                       |
| Professionally designed, customised and polished interface            | Responsive purple-and-blue shared templates and local CSS                    | Supported; formal accessibility unverified                      |
| Secure and scalable data storage design and justification             | SQLite design and alternative database evaluation                            | Partially supported                                             |
| More than two secure programming techniques justified against threats | Authentication, RBAC, CSRF, validation, output encoding and session controls | Supported                                                       |
| At least eight detailed GitHub commits                                | 32 commits at implementation baseline                                        | Supported                                                       |
| Comprehensive commenting and multiple unit tests across features      | Source code and 226 automated test executions                                | Security-critical comments improved; full source review limited |
| Clear README or user guide                                            | Deployment and user guide                                                    | Supported                                                       |

The cumulative Merit requirements must also be satisfied.

## 5. Exceptional Distinction criteria — 80%+

| Criterion                                                                                | Supporting evidence                                                        | Current position                                               |
| ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- | -------------------------------------------------------------- |
| Comprehensive traceability from scenario to business needs, threats and mitigations      | Requirements specification, STRIDE model and traceability matrix           | Supported subject to consistency review                        |
| Critical evaluation of residual risks and usability, performance and security trade-offs | Critical evaluation and risk assessment                                    | Supported subject to personal review and references            |
| Advanced or third-party security solutions with rationale                                | Flask-Login, Flask-WTF, Werkzeug and SQLAlchemy                            | Supported                                                      |
| Efficient, modular and scalable professional code                                        | Modular route structure, shared security utilities and conditional updates | Partially supported; scalability not empirically verified      |
| Active, structured repository with branching strategy and frequent commits               | Git history and automated CI                                               | Two merged feature pull requests; branch protection unverified |
| Comprehensive unit, integration and end-to-end testing                                   | 226 automated executions and 56 developer-confirmed manual checks          | Strong supporting evidence                                     |

The cumulative Pass, Merit and Distinction requirements must also be satisfied.

## 6. Learning outcomes

| Learning outcome                                                        | Evidence                                                                 |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| Understanding secure programming concepts and techniques                | Security requirements, STRIDE and implemented controls                   |
| Programming skills for data manipulation using libraries and frameworks | Flask, SQLAlchemy and relational data operations                         |
| Ethical, secure and professional development                            | Risk assessment, data minimisation, audit logging and ethical evaluation |
| Technical solutions for complex problems                                | Integrated student, administrator and staff workflows                    |

## 7. Quantitative implementation evidence

| Metric                                    | Verified baseline |
| ----------------------------------------- | ----------------: |
| Automated test executions                 |               226 |
| Automated test failures                   |                 0 |
| Combined code coverage                    |            92.40% |
| Manual browser checks passed              |                56 |
| Bandit findings                           |                 0 |
| Known dependency vulnerabilities reported |                 0 |
| Git commits at implementation baseline    |                32 |

Implementation baseline:

a50129d9a8c4064267a35a3feb26b7cac1f30166 (merged functional baseline; final comment-only verification followed on feature/final-quality-assurance)

## 8. Priority assessment improvements

| Priority | Improvement                   | Required evidence                                                                               |
| -------- | ----------------------------- | ----------------------------------------------------------------------------------------------- |
| 1        | Secure case deletion          | Role enforcement, CSRF protection, business-state validation, audit logging and automated tests |
| 2        | Professional interface polish | Consistent styling, navigation, responsive layout and browser verification                      |
| 3        | Branching strategy            | Genuine feature branches, reviewed changes and merge history                                    |
| 4        | Code commenting review        | Meaningful comments explaining security-sensitive decisions                                     |
| 5        | Documentation consistency     | Updated requirements, threat model, test results and evaluation                                 |
| 6        | Final submission evidence     | Repository access, ZIP archive, references and AI disclosure                                    |

## 9. Submission deliverables

### Deliverable 1: GitHub repository

- Application source code.
- Supporting documentation.
- Meaningful development history.
- Testing and security analysis evidence.
- AI use statement.

### Deliverable 2: ZIP archive

- Complete application artefact.
- Required supporting project files.
- Documentation and appropriate evidence.


## 10. Academic integrity

Generative AI assistance has been used extensively during development, debugging, testing, documentation drafting and assessment planning.


## 11. Conclusion

The project demonstrates substantial evidence across the secure software development lifecycle.

### Final assessment position

The first four historical priority improvements (deletion, interface, branching, comments) have been addressed to the extent described above. Documentation review, references, AI disclosure, clean installation and submission remain pending. No grade is guaranteed.

*AI-assisted reconciliation draft: review and validate before submission.*
