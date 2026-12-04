# Application Architecture and Trust Boundaries

```mermaid
flowchart TD
    subgraph EXT[External users]
        S[Student]
        F[Support staff]
        A[Administrator]
    end

    S --> B[Web browser]
    F --> B
    A --> B

    B -->|TB-01: Untrusted HTTP requests| AU[Authentication and CSRF]

    subgraph APP[Flask application]
        AU -->|TB-02: Authorisation boundary| RB[RBAC and object access checks]
        RB --> ST[Student workflows]
        RB --> AD[Administrator workflows]
        RB --> SF[Staff workflows]
        ST --> ORM[SQLAlchemy]
        AD --> ORM
        SF --> ORM
        ST --> LOG[Audit utility]
        AD --> LOG
        SF --> LOG
        AU --> LOG
        LOG --> ORM
    end

    ORM -->|TB-03: Data storage boundary| DB[(SQLite)]

    M[Trusted maintainer] -->|TB-04: Privileged access| CLI[Account provisioning CLI]
    CLI --> ORM
    CLI --> LOG

    subgraph DATA[Logical database tables]
        U[Users]
        C[Support cases]
        L[Audit logs]
    end

    DB --- U
    DB --- C
    DB --- L

    DEV[Local development] -->|TB-05: Version control| GH[GitHub repository]
    GH --> CI[GitHub Actions]
    CI -->|TB-06: Supply chain| DEP[Dependency sources]
    CI --> TEST[pytest and coverage]
    CI --> SAST[Bandit]
    CI --> SCA[pip-audit]

    classDef external fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef security fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef storage fill:#fef3c7,stroke:#d97706,color:#78350f

    class S,F,A,M external
    class AU,RB,LOG,TEST,SAST,SCA security
    class DB,U,C,L storage
```

**Figure 1:** Logical application architecture, security controls, data stores and trust boundaries.

The application currently uses local HTTP and one physical SQLite database. Production TLS and storage encryption are outstanding deployment requirements.

This diagram was prepared retrospectively with generative AI assistance.

```mermaid
flowchart LR
 A[Administrator] --> C[CSRF and role check]
 C --> R[Resolved state and exact confirmation]
 R --> T[Transaction]
 T --> D[Delete case]
 T --> L[Append CASE_DELETED audit]
 D --> K[Commit or rollback]
 L --> K
```

Shared Jinja base and local CSS render role-specific views; server-side checks remain authoritative.

*AI-assisted reconciliation draft: review and validate before submission.*
