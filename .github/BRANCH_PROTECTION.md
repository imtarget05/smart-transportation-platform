# Suggested branch protection

For the GitHub repository, protect `main` and require a pull request, at least one approval when collaborators are available, and the `acceptance` CI job before merge. Dismiss stale approvals, require the branch to be current, and block force pushes/deletion. Keep `development` as the integration branch. These settings are recommendations only; they are not configured because repository access was not confirmed.
