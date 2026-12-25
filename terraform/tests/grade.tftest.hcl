# terraform test (or tofu test). Reads public grades from litmiq.com.
run "passes" {
  command = plan
  variables {
    repos          = ["github/github-mcp-server"]
    min_grade      = "F"
    allow_critical = true
  }
  assert {
    condition     = output.grades["github/github-mcp-server"].score > 0
    error_message = "No score was read."
  }
}

run "blocks_low_grade" {
  command = plan
  variables {
    repos     = ["github/github-mcp-server", "modelcontextprotocol/servers"]
    min_grade = "A+"
  }
  expect_failures = [data.http.grade]
}

run "rejects_bad_input" {
  command = plan
  variables {
    repos     = ["https://example.com/x"]
    min_grade = "Z"
  }
  expect_failures = [var.repos, var.min_grade]
}
