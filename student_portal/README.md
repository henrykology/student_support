# Student Support Case Management System

By EKWEONU HENRY CHINEDU (2210374)
COM7033 Secure Software Development — Leeds Trinity University. Educational Flask/SQLite prototype for student support requests, account approval, assignment, lifecycle management and security auditing.

## Setup (Windows PowerShell)

Clone the repository with authorised access, then enter `student_portal`.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -c "import secrets; print(secrets.token_hex(32))"
```

Create a local `.env` containing `SECRET_KEY=` followed by the generated secret. Never commit it. Run:

```powershell
python -m flask --app run.py create-admin
python -m flask --app run.py create-staff
python -m flask --app run.py run --port 5004
```

Open http://127.0.0.1:5004. Use synthetic records only. Students register and await approval; administrators approve and assign; staff process assigned cases; administrators can delete resolved cases with explicit confirmation. Audit history remains.

## Verification

```powershell
python -m pytest tests/ -v --cov=app --cov-branch --cov-report=term-missing --cov-report=xml --cov-fail-under=90 -W always::ResourceWarning
python -m bandit -r app config.py run.py
python -m pip_audit -r requirements.txt
python -m pip_audit -r requirements-dev.txt
```

4 December 2026: 226 passed, 92.40% combined coverage, zero Bandit findings across 1,062 lines, no known dependency vulnerabilities reported. Developer confirmed 56 manual checks. Reports are point-in-time evidence, not proof of security. Two feature PRs merged; 32 commits at merged functional baseline. Final quality branch CI and clean installation remain to be verified.

## Documentation
- [01 Requirements Specification](docs/01_Requirements_Specification.md)
- [02 Project Plan and Risk Assessment](docs/02_Project_Plan_and_Risk_Assessment.md)
- [03 System and Security Design](docs/03_System_and_Security_Design.md)
- [04 Secure Implementation](docs/04_Secure_Implementation.md)
- [05 Test Plan and Results](docs/05_Test_Plan_and_Results.md)
- [06 Deployment and User Guide](docs/06_Deployment_and_User_Guide.md)
- [07 Critical Evaluation](docs/07_Critical_Evaluation.md)
- [08 Maintenance Plan](docs/08_Maintenance_Plan.md)
- [09 Requirements Traceability Matrix](docs/09_Requirements_Traceability_Matrix.md)
- [10 Assessment Criteria Mapping](docs/10_Assessment_Criteria_Mapping.md)
- [Architecture](docs/diagrams/Architecture.md)

## Limitations

Not production-ready: no verified production TLS, encryption at rest, rate limiting, MFA, tamper-resistant audit storage, approved retention policy, concurrent ID allocation guarantee or tested backup restoration. Formal accessibility and performance testing remain outstanding. The local HTTP server is for development only.

## AI assistance

Documentation and implementation were developed with generative AI assistance. This README is also an AI-assisted draft.
