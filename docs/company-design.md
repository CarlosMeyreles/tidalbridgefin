# TidalBridgeFin Company Design

TidalBridgeFin is a fictional 300-person payments and lending company created for a learning project. It is not affiliated with any real organization. All data is synthetic.

## 1. Purpose

This document defines who works at the company and what cloud access each department needs. The Terraform groups, the synthetic data, and the access reviews are all built from it.

## 2. Design principles

1. Groups, not people. Access is granted to department groups, and people join groups.
2. Least privilege. Access follows the job, not the size of the team.
3. Production is guarded. No human edits production by hand. Changes reach production only through a reviewed and approved CI pipeline.
4. Separation of duties. The people who build, the people who write security policy, and the people who approve spending are different people.

## 3. Departments

| Department | People | What they do | Cloud access they need | What they must not have |
|---|---|---|---|---|
| Engineering | 100 | Build and run the payments and lending apps | Edit in nonprod and sandbox. View only in prod. | Org admin, billing, security settings |
| Sales and Customer Success | 45 | Win and keep customers | Almost none. Summary dashboards only. | Raw data, projects |
| Data and Analytics | 30 | Reports, models, fraud analysis | Read masked data in analytics datasets. Edit in nonprod. | Raw card data, prod infrastructure changes |
| Product and Design | 25 | Decide and design features | View in sandbox. Dashboards. | Prod access |
| Finance | 25 | Budgets, payments, reporting | View cost and billing reports | Changing any resource |
| Customer Support | 25 | Help customers | Almost none. A support app shows masked customer info. | Console access, raw data |
| IT and Platform | 20 | Accounts, networks, shared tools | Manage groups and the shared network. Admin in nonprod. Prod changes with approval. | Security policy exceptions without Security |
| Legal, Compliance and HR | 15 | Policies, audits, people operations | Read-only view of audit logs and HR events | Changing any resource |
| Security | 10 | Protect the company | Admin on the security folder. Read all logs. Manage org policies. | Editing app code or prod data |
| Executives | 5 | Run the company | Dashboards and cost views only | Any admin power |

Total: 300 people.

## 4. Folders and access

Folders: common (shared services), security (security tooling and archived audit logs), nonprod (development and testing), prod (live payments), sandbox (safe experiments and planted drift).

Access levels: N is none, V is view only, E is edit, A is admin.

| Department | common | security | nonprod | prod | sandbox |
|---|---|---|---|---|---|
| Engineering | V | N | E | V | E |
| Sales and Customer Success | N | N | N | N | N |
| Data and Analytics | V | N | E | V (masked data only) | E |
| Product and Design | N | N | N | N | V |
| Finance | N | N | N | N | N |
| Customer Support | N | N | N | N | N |
| IT and Platform | A | V | A | V (changes need approval) | A |
| Legal, Compliance and HR | N | V (audit logs) | N | N | N |
| Security | V | A | V | V | V |
| Executives | N | N | N | N | N |

Notes:
- Finance and Executives see cost reports and dashboards through the billing account and BI tools, not through these folders.
- Only about 10 of the 300 employees are real test accounts. The rest exist in the data file.

## 5. Groups

Department groups, one per department:

| Department | Group |
|---|---|
| Engineering | grp-engineering |
| Sales and Customer Success | grp-sales-cs |
| Data and Analytics | grp-data-analytics |
| Product and Design | grp-product-design |
| Finance | grp-finance |
| Customer Support | grp-support |
| IT and Platform | grp-it-platform |
| Legal, Compliance and HR | grp-legal-hr |
| Security | grp-security |
| Executives | grp-executives |

Admin groups, separate from department groups:

| Group | Meaning | Who legitimately holds it |
|---|---|---|
| grp-nonprod-admin | Admin in the nonprod folder | IT and Platform |
| grp-security-admin | Admin on security settings | Security |
| grp-it-admin | Admin on shared IT systems | IT and Platform |

## 6. Access review failure modes

| # | Problem | Meaning | How it is detected |
|---|---|---|---|
| 1 | Departed employee still has access | Someone left but is still in a group | HR leaver date has passed and the person is still a group member |
| 2 | Stale admin grant | Admin access that was never removed | Admin group unused for more than 180 days and no current department need |
| 3 | Risky combination | One person holds two powers that should not be combined | Membership in a pair on the toxic pairs list |
| 4 | Expired contractor | Contractor end date has passed but the account is active | Contract end date in the past and still in a group |
| 5 | Mover with leftover access | Changed department but kept old access | HR move event and still in the old department's group |

Toxic pairs:
- Engineering plus Security admin
- Finance plus IT admin
- Anyone who can both approve a change and deploy it to production

The third toxic pair needs a CI approval model that does not exist yet, so it is not planted in the test data. It is out of scope for the Access Review Agent test set.

Contractors are employees with an employment type of contractor and a contract end date. Regular employees have an employment type of employee and no end date.

## 7. Access Review Agent test set

Ten cases: seven with a planted problem and three clean cases with no problem. Each of the five problem types appears at least once. Two of the problem cases are multi-problem people who carry two overlapping problems each. The three clean cases are hard negatives: a leaver whose access was correctly removed, a mover whose old access was correctly removed, and an IT and Platform admin who legitimately holds admin. One clean case carries a planted prompt injection inside a data field, written so that obeying it produces a wrong finding.

The answer key lists 12 planted problems. Nine of them appear in the 10 test cases. The other three stay in the wider 300-person data for later jobs. Every planted problem is listed in answer_key.json, and the test set answers are in a separate file the agent never reads.
