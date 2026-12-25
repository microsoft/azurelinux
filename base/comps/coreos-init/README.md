# ACL initialization packages

`coreos-init` and its `coreos-cloudinit` runtime dependency are ported from
Azure Linux 3.0 using pinned upstream archives verified by SHA-256, with
standard `sources` manifests in the rendered output. Both components route
to the Base publication channels; this does not add them to standard Azure
Linux images. The existing RPM names are
retained for compatibility with ACL package mappings and dependencies.

The TOML download entries remain necessary for the pinned azldev: these
archives are not available in Fedora's lookaside cache, and a `sources`
manifest alone does not provide an upstream-download fallback.

`coreos-init` retains the UKI firstboot-addon reset support, no-op sysupdate
configuration, and provisioned-user autologin selection. UKI reset requires
the image to provide `/boot/acl/uki-addons/firstboot.addon.efi` and a matching
`/boot/EFI/Linux/vmlinuz-<kernel-version>.efi.extra.d` directory. The addon
must be restored successfully before new reset markers are staged.
In UKI mode, `--ignition-url` and `--keep-machine-id` are rejected before
backup or provisioning state is changed because those options currently
set GRUB-only parameters. Their behavior on GRUB systems is unchanged.
The package requires `rsync` for reset backup and restore operations.

Its `%check` runs upstream tests and isolated autologin and reset regression
tests without modifying host boot state. `coreos-cloudinit` retains the
permission-failure test for unprivileged builds, skipping it only for root,
and retains the VMware test workaround from 3.0.
Its lifecycle tests verify that final package removal stops cloudinit path
instances before their services, while upgrades leave running units alone.

Build both components from the repository root:

```bash
azldev comp build -p coreos-cloudinit -p coreos-init
```
