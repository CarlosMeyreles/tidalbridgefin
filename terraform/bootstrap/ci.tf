resource "google_service_account" "ci_deployer" {
  project      = local.project_id
  account_id   = "tbf-ci-deployer"
  display_name = "TidalBridgeFin CI deployer"
  description  = "Used by GitHub Actions through Workload Identity Federation. No keys."

  depends_on = [google_project_service.required]
}

output "ci_deployer_email" {
  value = google_service_account.ci_deployer.email
}
