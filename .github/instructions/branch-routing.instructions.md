---
applyTo: "**"
excludeAgent: "cloud-agent"
---

# Release-specific branch routing

- Determine the Azure Linux release from the PR's base (target) branch, not the
  component's upstream version or the PR's source branch name.
- Only Azure Linux 3.0 has a fasttrack branch concept. Apply fasttrack routing
  checks only to PRs targeting that release.
- Azure Linux 4.0 has no fasttrack branch. Do not flag PRs targeting `4.0` for
  missing fasttrack routing or request retargeting to a fasttrack branch,
  regardless of CVE severity.
- Continue applying other technical review and maintainer-approval requirements.
