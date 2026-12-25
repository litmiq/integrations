terraform {
  required_version = ">= 1.5"
  required_providers {
    http = {
      source  = "hashicorp/http"
      version = ">= 3.4"
    }
  }
}

variable "repos" {
  type        = set(string)
  description = "Public GitHub repositories of the MCP servers you deploy, as owner/repo."
  validation {
    condition     = alltrue([for r in var.repos : can(regex("^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$", r))])
    error_message = "Each repository must be written as owner/repo."
  }
}

variable "min_grade" {
  type        = string
  default     = "B"
  description = "Lowest grade that passes: A+, A, B, C, D or F."
  validation {
    condition     = contains(["A+", "A", "B", "C", "D", "F"], var.min_grade)
    error_message = "min_grade must be A+, A, B, C, D or F."
  }
}

variable "allow_critical" {
  type        = bool
  default     = false
  description = "Set to true to accept a passing grade even with critical findings."
}

locals {
  order = ["A+", "A", "B", "C", "D", "F"]
}

data "http" "grade" {
  for_each           = var.repos
  url                = "https://litmiq.com/api/scan?repo=${urlencode(each.value)}"
  request_headers    = { Accept = "application/json", User-Agent = "litmiq-terraform/1.0" }
  request_timeout_ms = 60000

  retry {
    attempts     = 2
    min_delay_ms = 1000
  }

  # Terraform stops the plan when a postcondition fails, so nothing is created.
  lifecycle {
    postcondition {
      condition     = self.status_code == 200
      error_message = "Litmiq has no grade for ${each.value} (HTTP ${self.status_code})."
    }
    postcondition {
      condition     = self.status_code != 200 || try(index(local.order, jsondecode(self.response_body).grade) <= index(local.order, var.min_grade), false)
      error_message = "${each.value} has Litmiq grade ${try(jsondecode(self.response_body).grade, "unknown")}, below the required ${var.min_grade}. See https://litmiq.com/score/${each.value}/"
    }
    postcondition {
      condition     = self.status_code != 200 || var.allow_critical || try(jsondecode(self.response_body).severity_counts.critical == 0, false)
      error_message = "${each.value} has critical findings. See https://litmiq.com/score/${each.value}/"
    }
  }
}

output "grades" {
  description = "Grade, score and scorecard address of each repository."
  value = { for r, d in data.http.grade : r => {
    grade         = jsondecode(d.response_body).grade
    score         = jsondecode(d.response_body).score
    scorecard_url = jsondecode(d.response_body).scorecard_url
  } }
}
