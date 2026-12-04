# Authentication Lockout Enhancement

**Project:** Student Support Case Management System  
**Module:** COM7033 Secure Software Development  
**Implementation date:** 4 December 2026  
**Development branch:** `feature/login-attempt-lockout`  
**Authorship disclosure:** AI-assisted implementation and documentation, reviewed and tested by me.

## 1. Business and security justification

The previous authentication implementation provided secure password hashing, account approval restrictions and role-based access control but did not restrict repeated incorrect password attempts.

This enhancement introduces persistent failed-login monitoring to reduce opportunities for repeated password guessing while providing users with clear feedback about remaining authentication attempts.

## 2. Implemented security policy

- Maximum of five consecutive incorrect credential attempts.
- Progressive on-screen warnings.
- Temporary lockout lasting 900 seconds (15 minutes).
- Rejection of correct credentials during an active lockout.
- Automatic recovery following lockout expiry.
- Counter reset following successful credential verification.
- Consistent failed-credential warnings for registered and unknown identifiers.
- Application to student, staff and administrator accounts.
- Preservation of existing account approval and activation restrictions.
- Security audit events for lockout activation and blocked authentication.

## 3. Security architecture

The implementation introduces a separate `login_attempts` database table and a modular authentication security service in `app/login_security.py`.

The table stores an HMAC-SHA256 identifier, a failed-attempt counter and a lockout expiry timestamp. Raw submitted email addresses and passwords are not stored in this table.

SQLite conflict-safe insertion is used before reading and modifying the attempt counter to reduce concurrent modification risks.

The authentication route integrates the service with existing password verification, account restrictions, session creation and audit logging.

The existing responsive interface displays the configured security policy and remaining-attempt warnings using category-based flash notifications.

## 4. Requirements traceability

| Requirement | Implementation                                      | Verification                            |
| ----------- | --------------------------------------------------- | --------------------------------------- |
| LOCK-SEC001 | Persistent failure tracking                         | LOCK002, LOCK003                        |
| LOCK-SEC002 | Progressive warning messages                        | LOCK001, LOCK002                        |
| LOCK-SEC003 | Five-attempt threshold                              | LOCK003                                 |
| LOCK-SEC004 | Active lockout enforcement                          | LOCK004, LOCK005                        |
| LOCK-SEC005 | Automatic expiry                                    | LOCK007, LOCK008                        |
| LOCK-SEC006 | Counter reset                                       | LOCK006                                 |
| LOCK-SEC007 | Database persistence                                | LOCK009 and manual restart verification |
| LOCK-SEC008 | Security audit events                               | LOCK015                                 |
| LOCK-SEC009 | Equivalent warnings and dummy password verification | LOCK010, LOCK011, LOCK016               |
| LOCK-SEC010 | Preservation of account restrictions                | LOCK012, LOCK013                        |

Additional tests verify CSRF protection and independent identifier counters.

## 5. STRIDE threat analysis

| Threat                              | Mitigation                                | Residual limitation                                       |
| ----------------------------------- | ----------------------------------------- | --------------------------------------------------------- |
| Spoofing through password guessing  | Five-attempt lockout                      | Distributed password spraying remains possible            |
| Tampering with authentication state | Server-controlled persistent counters     | Database administrators retain modification capability    |
| Repudiation                         | Structured authentication audit events    | Audit storage is not tamper-resistant                     |
| Information disclosure              | Equivalent warnings and keyed identifiers | Complete timing resistance is unverified                  |
| Denial of service                   | Automatic lockout expiry                  | Deliberate lockout and storage exhaustion remain possible |
| Elevation of privilege              | Policy applies to privileged accounts     | MFA is not implemented                                    |

## 6. Database evolution

A database backup was created before implementation:

`student_support_pre_lockout_20261204_181547.db`

The backup integrity check returned `ok`.

The new table was created without altering the existing users, support cases or audit log tables.

Post-initialisation verification recorded:

- Four database tables.
- Six existing users.
- Two existing support cases.
- Database integrity check: `ok`.
- Foreign key violations: zero.

The backup remains excluded from version control. Restoration has not been independently tested.

## 7. Verification results

| Metric                                       |                    Result |
| -------------------------------------------- | ------------------------: |
| Existing authentication regression tests     |                 13 passed |
| New lockout test executions                  |                 24 passed |
| Complete automated regression suite          |                250 passed |
| Failed automated tests                       |                         0 |
| Combined statement and branch coverage       |                    93.16% |
| Coverage threshold                           |                       90% |
| Regression execution time                    |            125.20 seconds |
| Authentication route coverage                |                      100% |
| Lockout service coverage                     |                       98% |
| Bandit lines scanned                         |                     1,212 |
| Bandit findings                              |                         0 |
| Known production dependency vulnerabilities  |                0 reported |
| Known development dependency vulnerabilities |                0 reported |
| Manual lockout verification                  | 12 checks reported passed |

The previous baseline of 226 passing executions and 92.40% coverage is retained as historical development evidence.

## 8. Evidence locations

- `tests/test_login_lockout.py`
- `docs/evidence/lockout-coverage.xml`
- `bandit-lockout-report.json`
- `sca-lockout-production.json`
- `sca-lockout-development.json`
- Manual lockout screenshots, where captured.
- Feature branch commits and pull request verification.

## 9. Critical evaluation

The enhancement improves authentication abuse resistance and user awareness without permanently disabling legitimate accounts. A temporary lockout was selected to balance security and service availability.

However, an attacker could intentionally trigger lockouts against known accounts. Tracking unknown identifiers also introduces potential database growth, while serialised SQLite writes during authentication may affect concurrent request performance.

The implementation does not terminate existing authenticated sessions, provide comprehensive IP-based throttling, implement MFA or guarantee resistance to timing-based account enumeration.

Secret-key rotation changes the derived identifier keys. Expired identifier records also require an appropriate retention and cleanup policy.

Further development should introduce broader rate limiting, monitoring, bounded record retention, concurrent authentication testing and stronger privileged-account authentication.

The reported security scan results represent point-in-time verification rather than proof that the application is vulnerability-free.

## 10. Conclusion

The authentication lockout enhancement addresses a previously identified security limitation and provides additional evidence of iterative secure software development, requirements traceability, security testing and risk-based design.

The feature remains subject to final GitHub CI integration and submission verification.