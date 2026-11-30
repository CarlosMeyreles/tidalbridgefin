# TidalBridgeFin

TidalBridgeFin is a fictional company created for a learning project. It is not affiliated with any real organization.

This repository is a portfolio project that builds a secure Google Cloud environment for a fictional 300-person fintech. It aims to show cloud security fundamentals, automation, and scale. All data is synthetic.

## Status

Work in progress. Finished so far:

- Synthetic scenario pack: employees, group memberships, planted access-review problems with an answer key, a 10 case test set, 100,000 transactions, and 20,000 audit log events.
- Terraform bootstrap: a remote state bucket, a CI service account with no keys, and Workload Identity Federation limited to this repository and the main branch.
- A test workflow that signs in to Google Cloud with no stored keys.

## Layout

- `scenario/` Python scripts that generate the synthetic data. Each script has a fixed seed, so the same run gives the same data.
- `scenario/data/` small generated files and answer keys.
- `terraform/bootstrap/` the first Terraform configuration.
- `.github/workflows/` CI workflows.
- `docs/` documentation and images.

## Rebuild the synthetic data

The two largest files are not stored in git. Rebuild everything from the `scenario/` folder with Python 3 and Faker:

1. `employees.py`
2. `entitlements.py`
3. `hr_events.py`
4. `contractors.py`
5. `movers.py`
6. `stale_admin.py`
7. `risky_combos.py`
8. `multi_problems.py`
9. `build_test_set.py`
10. `transactions.py`
11. `audit_logs.py`

Run them in that order. Later scripts read files written by earlier ones.

## Security notes

- No service account keys are used anywhere.
- GitHub Actions signs in through Workload Identity Federation.
- Terraform state lives in a private, versioned bucket and never in git.
