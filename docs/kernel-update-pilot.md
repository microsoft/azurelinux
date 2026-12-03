# Azure Linux 4.0 kernel update pilot

Once the pilot is merged and approved for use on Azure Linux `4.0`, run:

```bash
gh workflow run kernel-update-pilot.lock.yml -R microsoft/azurelinux --ref 4.0
```

If a newer eligible tag exists, the workflow prepares one paired update and
builds `kernel` and `kernel-headers` on native x86_64 and Arm64 with the same
[build script](../scripts/ci/components/build-component.sh). The workflow can
open a draft against `4.0` only if all four builds pass.
It never publishes RPMs or boot-tests them. No eligible tag means no builds or
draft.

Review the source pin and checksum and the four build outcomes.
The [earlier hosted run](https://github.com/rlmenge/CBL-Mariner/actions/runs/46739240328)
and [its draft](https://github.com/rlmenge/CBL-Mariner/pull/64) show the expected
handoff on the fork, not validation of the upstream workflow.

Edit [the workflow source](../.github/workflows/kernel-update-pilot.md) and run
`gh aw compile kernel-update-pilot` to regenerate the workflow lock.
