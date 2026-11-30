terraform {
  backend "gcs" {
    bucket = "tbf-bootstrap-5316-tfstate"
    prefix = "bootstrap"
  }
}
