# Student Support Case Management System

## System Design and STRIDE Threat Model

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Date:** 4 December 2026

## 1. Architectural objectives

The system architecture supports confidentiality, integrity, accountability, maintainability and controlled access to student support information.

The design uses a modular Flask application with separate authentication, administration and support case route modules. Shared security and audit utilities centralise recurring security responsibilities.

The architecture is appropriate for a limited educational prototype. Production scalability and operational security require additional infrastructure.

## 2. Application architecture

The system consists of the following logical layers:

1. Presentation layer: browser-based HTML forms and Jinja templates.
2. Authentication layer: Flask-Login and Werkzeug password verification.
3. Request protection layer: Flask-WTF, CSRF protection and input validation.
4. Authorisation layer: server-side role, ownership and assignment checks.
5. Business logic layer: account approval, case creation, assignment and lifecycle management.
6. Data access layer: SQLAlchemy models and parameterised ORM operations.
7. Persistence layer: SQLite database.
8. Accountability layer: structured audit events and administrator-only audit viewing.

### 2.1 Logical architecture diagram

```mermaid
flowchart TD
    S[Student] --> B[Web browser]
    F[Support staff] --> B
    A[Administrator] --> B

    B -->|HTTP requests and session cookies| W[Flask application]

    subgraph APP[Application trust domain]
        W --> AU[Authentication and CSRF]
        AU --> RB[Role and object authorisation]
        RB --> BL[Business logic]
        BL --> ORM[SQLAlchemy data access]
        BL --> LOG[Audit utility]
        LOG --> ORM
    end

    ORM --> DB[(SQLite database)]
    M[Trusted maintainer] --> CLI[Privileged CLI commands]
    CLI --> ORM
    W -->|Escaped HTML and security headers| B
```

The current application is accessed through local HTTP. Production deployment requires HTTPS and appropriate server configuration.

## 3. Modular implementation design

| Component           | Responsibility                                                         |
| ------------------- | ---------------------------------------------------------------------- |
| app/__init__.py     | Application factory, extensions, security headers and CLI provisioning |
| app/models.py       | User, SupportCase and AuditLog database models                         |
| app/routes/auth.py  | Registration, authentication and logout                                |
| app/routes/admin.py | Account approval, case assignment and audit viewing                    |
| app/routes/cases.py | Student and staff case workflows                                       |
| app/security.py     | Reusable role enforcement and identifier validation                    |
| app/audit.py        | Structured audit event creation and validation                         |
| app/templates/      | Server-rendered user interface                                         |
| config.py           | Security and application configuration                                 |
| run.py              | Application initialisation and local execution                         |
| tests/              | Automated functional and security verification                         |

Separating responsibilities reduces duplicated security logic and improves maintainability. However, some business logic remains within route functions and could be extracted into service modules as the application grows.

## 4. Trust boundaries

A trust boundary identifies a point at which data or control moves between components with different security assumptions.

| ID    | Boundary                                            | Security concern                                        | Implemented or proposed controls                                                   |
| ----- | --------------------------------------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| TB-01 | Browser to Flask application                        | Untrusted requests, forged requests and malicious input | CSRF, server-side validation, request limits; production HTTPS required            |
| TB-02 | Authenticated user to protected business operations | Privilege escalation and object-level access violations | Authentication, RBAC, ownership and assignment checks                              |
| TB-03 | Application to database                             | Injection, corruption and unauthorised storage access   | ORM parameterisation, constraints and transactions; storage encryption outstanding |
| TB-04 | Maintainer to privileged CLI                        | Unauthorised privileged account creation                | Trusted operating system access, hidden password entry and role assignment         |
| TB-05 | Local development to GitHub                         | Secret disclosure and unauthorised source changes       | Git exclusions, explicit staging and CI                                            |
| TB-06 | CI environment to dependency sources                | Supply-chain compromise                                 | Pinned dependencies and vulnerability auditing                                     |

TB-02 is a logical authorisation boundary within the application rather than a separate physical network boundary.

## 5. Data flow diagram

```mermaid
flowchart LR
    S[Student]
    F[Support staff]
    A[Administrator]
    M[Trusted maintainer]

    P1[1.0 Authentication]
    P2[2.0 Student case management]
    P3[3.0 Administrative management]
    P4[4.0 Staff case processing]
    P5[5.0 Security audit]
    P6[6.0 Privileged provisioning]

    D1[(Users)]
    D2[(Support cases)]
    D3[(Audit logs)]

    S -->|Registration and credentials| P1
    F -->|Credentials| P1
    A -->|Credentials| P1
    P1 <-->|Account data| D1

    S <-->|Own support requests| P2
    P2 <-->|Owned case records| D2

    A <-->|Approval and assignment| P3
    P3 <-->|Account information| D1
    P3 <-->|Case information| D2

    F <-->|Assigned cases and status| P4
    P4 <-->|Assigned case records| D2

    P1 --> P5
    P2 --> P5
    P3 --> P5
    P4 --> P5
    P5 --> D3
    D3 -->|Read-only audit view| A

    M --> P6
    P6 --> D1
    P6 --> P5
```

The three data stores represent logical tables within the same SQLite database, not separate physical databases.

## 6. Database design

The database contains three principal entities.

### 6.1 User

Stores account identity, password hash, role, status, creation timestamp and administrative approval metadata.

Passwords are represented by salted hashes rather than plaintext credentials.

### 6.2 SupportCase

Stores the case identifier, student ownership, optional staff assignment, title, description, lifecycle status and timestamps.

Foreign keys associate each case with its student and optional assigned staff member.

A database check constraint restricts the permitted status values.

### 6.3 AuditLog

Stores event identifiers, actor identifiers, action names, target references, outcomes, bounded event details and creation timestamps.

Audit target references are logical identifiers and are not foreign keys to every possible target entity.

### 6.4 Entity relationship diagram

```mermaid
erDiagram
    USER ||--o{ SUPPORT_CASE : owns
    USER o|--o{ SUPPORT_CASE : assigned_to
    USER o|--o{ AUDIT_LOG : performs
    USER o|--o{ USER : approves

    USER {
        integer id PK
        string full_name
        string email UK
        string password_hash
        string role
        string status
        datetime created_at
        integer approved_by FK
        datetime approved_at
    }

    SUPPORT_CASE {
        integer id PK
        integer student_id FK
        integer assigned_to FK
        string title
        text description
        string status
        datetime created_at
        datetime updated_at
    }

    AUDIT_LOG {
        integer id PK
        integer actor_id FK
        string action
        string target_type
        integer target_id
        string outcome
        string details
        datetime created_at
    }
```

### 6.5 Database security justification

SQLite was selected because it provides relational integrity, transaction support and a straightforward local deployment model without requiring a separate database server.

SQLAlchemy provides an abstraction over database interaction and supports parameterised queries.

SQLite foreign key enforcement is explicitly enabled. Support case relationships restrict deletion of referenced users to protect referential integrity.

The limitations include:

- Limited concurrent write scalability.
- No independent database user privilege model comparable to server-based database systems.
- No implemented encryption at rest.
- Application-level validation is required for some field length and role constraints.
- No implemented schema migration framework.
- No physical separation between account, case and audit data.

A production system could use PostgreSQL, managed encryption, restricted database service accounts and separate protected audit storage.

## 7. Case lifecycle design

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> InProgress : Authorised status update
    InProgress --> Resolved : Authorised status update
    Resolved --> [*]
```

The lifecycle restricts transitions to the defined sequence.

Staff must be assigned to the case before changing its status. Administrators can manage case status through their authorised access.

Invalid, repeated and skipped transitions are rejected.

The final state does not automatically archive or delete the underlying record.

## 8. STRIDE

### Final deletion and presentation design

POST `/admin/cases/<int:case_id>/delete` requires administrator role, valid CSRF, resolved status and exact `DELETE` confirmation. Conditional deletion and CASE_DELETED audit insertion commit together; exceptions roll back. Audit target IDs remain after deletion. `next_case_id()` uses the maximum current case and historical audited case ID plus one; concurrent allocation can collide and retention of audit history is required. Shared `base.html` and local `app/static/css/style.css` implement the purple-and-blue interface without external assets or JavaScript. Navigation visibility is not an authorisation boundary.

*AI-assisted reconciliation draft: review and validate before submission.*
