# Student Support Case Management System

## Deployment and User Guide

**Module:** COM7033 – Secure Software Development  
**Version:** 1.0  
**Date:** 4 December 2026

## 1. Purpose

This guide describes the installation, configuration, execution, testing and operation of the Student Support Case Management System.

The current application is an educational prototype intended for local demonstration using synthetic data. Production deployment requires additional security and operational safeguards.

## 2. System requirements

| Component        | Requirement                                                     |
| ---------------- | --------------------------------------------------------------- |
| Python           | 3.14.3 recommended for reproducibility                          |
| Git              | Installed                                                       |
| Operating system | Windows development environment or compatible Linux environment |
| Database         | SQLite                                                          |
| Browser          | Modern web browser                                              |
| Network          | Internet access for dependency installation                     |
| Editor           | Visual Studio Code recommended                                  |

## 3. Obtain the application

Clone the repository:

```powershell
git clone https://github.com/henrykology/student_support.git
cd student_support/student_portal
```

Access to the private repository requires appropriate GitHub permissions.

Alternatively, extract the submitted ZIP archive and navigate to the student_portal directory.

## 4. Create an isolated Python environment

On Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, temporarily permit locally created scripts within the current terminal process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1
```

On Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

## 5. Install dependencies

Install production dependencies:

```powershell
python -m pip install -r requirements.txt
```

For development and security testing, install:

```powershell
python -m pip install -r requirements-dev.txt
```

Pinned dependency versions support reproducibility.

Dependency versions should be reviewed before production deployment rather than assumed permanently secure.

## 6. Configure the application secret

Generate a cryptographically random secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Create a local file named .env within the student_portal directory.

Add the following configuration, replacing the placeholder with the generated value:

```dotenv
SECRET_KEY=REPLACE_WITH_GENERATED_SECRET
HTTPS_ENABLED=false
```

Never commit the generated secret or the .env file to GitHub.

The application intentionally refuses to initialise when the secret key is missing.

The HTTPS_ENABLED setting must remain false for the local HTTP demonstration.

Setting it to true does not independently configure TLS.

## 7. Initialise the database

Execute:

```powershell
python -c "from run import app; print('Application initialised successfully')"
```

The application initialisation process creates missing database tables.

The default database location is:

```text
instance/student_support.db
```

The database contains users, support cases and audit logs.

Existing databases must be backed up before schema changes. The create_all mechanism does not provide comprehensive database migration support.

## 8. Provision privileged accounts

### 8.1 Create an administrator

```powershell
python -m flask --app run.py create-admin
```

Enter the requested administrator name, email address and password.

### 8.2 Create a staff account

```powershell
python -m flask --app run.py create-staff
```

Enter the requested staff name, email address and password.

Passwords must contain between 12 and 128 characters.

Password entry is hidden and confirmation is required.

Privileged accounts must be provisioned only by trusted maintainers with authorised access to the execution environment.

Do not include demonstration passwords in the repository or assessment screenshots.

## 9. Start the application

```powershell
python -m flask --app run.py run --host 127.0.0.1 --port 5004
```

Open:

http://127.0.0.1:5004

The application should display its home page.

To stop the server, press Ctrl+C in the terminal.

The Flask development server must not be used as a public production server.

## 10. Student user guide

### 10.1 Register an account

1. Open the application home page.
2. Select Register.
3. Enter a full name, email address and password.
4. Confirm the password.
5. Submit the registration form.

New accounts remain pending until approved by an administrator.

### 10.2 Authenticate

After administrative approval:

1. Open the login page.
2. Enter the registered email address and password.
3. Submit the login form.

Successful authentication displays the role-appropriate home page.

### 10.3 Submit a support case

1. Select the support case creation option.
2. Enter a case title between 5 and 150 characters.
3. Enter a description between 10 and 5,000 characters.
4. Submit the request.

The application assigns ownership to the authenticated student and creates the case with Open status.

Users should avoid entering passwords, unnecessary personal information or unrelated confidential information.

### 10.4 Monitor support cases

Select My Support Cases to view submitted requests.

Open an individual case to review its details and current status.

Students cannot view another student's cases or directly modify case status.

## 11. Administrator user guide

### 11.1 Approve student accounts

1. Authenticate using an administrator account.
2. Open Manage Student Accounts.
3. Review pending student registrations.
4. Approve the appropriate account.

Approval activates the account and records the administrator identifier and approval timestamp.

### 11.2 Assign support cases

1. Open Manage Support Cases.
2. Select a submitted case.
3. Review the case details.
4. Select an eligible active staff member.
5. Submit the assignment.

Unresolved cases may be reassigned.

Resolved cases cannot be reassigned through the implemented workflow.

### 11.3 Manage case status

Administrators can perform authorised status transitions:

Open → In Progress → Resolved.

The application rejects invalid transitions.

### 11.4 Review security audit logs

Open View Security Audit Logs.

The audit viewer displays recorded actions, actor identifiers, target references, outcomes, timestamps and bounded event details.

Audit records are presented using pagination.

The application does not provide audit modification or deletion operations.

## 12. Staff user guide

1. Authenticate using a provisioned staff account.
2. Open My Assigned Support Cases.
3. Select an assigned case.
4. Review its details.
5. Select Mark as In Progress when processing begins.
6. Select Mark as Resolved when processing is complete.

Staff cannot access cases assigned to other staff members.

Resolved cases have no further implemented status transition.

## 13. Secure logout

All authenticated users should use the provided Logout operation when finished.

Logout is implemented as a CSRF-protected POST operation.

Users should avoid leaving authenticated sessions unattended on shared computers.

## 14. Execute automated tests

From the activated virtual environment:

```powershell
python -m pytest tests/ -v --cov=app --cov-branch --cov-report=term-missing --cov-report=xml --cov-fail-under=90 -W always::ResourceWarning
```

The verified implementation baseline produced 226 successful test executions and 92.40% combined coverage.

The tests use an isolated in-memory SQLite database.

## 15. Execute security analysis

Static analysis:

```powershell
python -m bandit -r app config.py run.py
```

Production dependency analysis:

```powershell
python -m pip_audit -r requirements.txt
```

Development dependency analysis:

```powershell
python -m pip_audit -r requirements-dev.txt
```

The final baseline produced zero Bandit findings and zero known vulnerabilities reported by the dependency audits.

Future results may differ as vulnerability databases and software versions change.

## 16. Troubleshooting

| Problem                           | Possible cause                    | Recommended action                                        |
| --------------------------------- | --------------------------------- | --------------------------------------------------------- |
| Application refuses to initialise | Missing SECRET_KEY                | Configure the local environment file                      |
| Flask module unavailable          | Dependencies not installed        | Activate the virtual environment and install requirements |
| PowerShell blocks activation      | Execution policy                  | Use a process-scoped execution policy                     |
| Student login rejected            | Account pending or inactive       | Verify administrative approval                            |
| HTTP 403                          | Insufficient role permissions     | Use the appropriate authorised account                    |
| HTTP 404                          | Missing or inaccessible record    | Verify the record and access scope                        |
| HTTP 400                          | Invalid request or CSRF failure   | Reload the form and submit valid input                    |
| HTTP 409                          | Invalid business state            | Review assignment eligibility or case status              |
| HTTP 413                          | Request exceeds configured limits | Reduce the submitted content                              |
| Port unavailable                  | Another process uses the port     | Stop the existing server or select another local port     |

## 17. Production deployment requirements

The following are required recommendations rather than verified deployment achievements:

- Use a supported production WSGI server.
- Configure a reverse proxy and valid TLS certificates.
- Enable HTTPS-related cookie and HSTS settings after TLS is established.
- Restrict operating system and database permissions.
- Introduce managed secret storage and key rotation.
- Encrypt sensitive stored information and backups.
- Implement authentication rate limiting and MFA.
- Establish protected audit storage and monitoring.
- Define retention and secure deletion procedures.
- Implement tested backup and recovery arrangements.
- Perform independent security and performance assessments.

A production deployment must not process real sensitive student information until appropriate security and organisational approval has been obtained.

## 18. Conclusion

The application can be reproduced using the supplied source code, pinned dependencies, environment configuration and trusted account provisioning commands.

The guide supports local assessment demonstration while distinguishing verified prototype behaviour from outstanding production deployment requirements.

### Delete a resolved case

Sign in as administrator, open Manage Support Cases, select a resolved synthetic case, type `DELETE` in the confirmation field and select Permanently Delete Case. The case disappears from the application; audit records remain. Do not use real student records in the prototype. The interface adapts to narrow screens; wide tables may require horizontal scrolling.

*AI-assisted reconciliation draft: review and validate before submission.*
