# Userland implementations in VM base images

The first-party VM base images (`1p-vm-base-*`) select the following implementations for common system roles. The names in parentheses are binary RPMs, not necessarily source component names.

| Role | Implementation (selected RPMs) |
|---|---|
| C library | GNU C Library (`glibc`) |
| Core command-line utilities | GNU coreutils (`coreutils`) |
| Shell | Bash (`bash`) |
| Init, services, and networking | systemd (`systemd`, `systemd-networkd`, `systemd-resolved`) |
| Package management | DNF 5 (`dnf5`) over the RPM package format |
| Privilege delegation | sudo (`sudo`) |
| Time synchronization | chrony (`chrony`) |
| Job scheduling | cronie (`cronie`) |
| DNS command-line tools | BIND utilities (`bind-utils`) |

These selections come from the `VmBaseCore` profile in [vm-base.xml](teams/cloud/vm-base.xml) and the `SystemCore` and `CloudCore` profiles in [common.xml](components/common.xml), which the 1P VM base leaves select. The Marketplace profile also explicitly selects `cronie` in [marketplace.xml](teams/cloud/marketplace.xml) so Azure VM extensions can create jobs under `/etc/cron.d`. To check the listed RPMs against those definitions, run this from the repository root:

```bash
grep -E 'name="(glibc|coreutils|bash|systemd|systemd-networkd|systemd-resolved|dnf5|sudo|chrony|cronie|bind-utils)"' \
  base/images/components/common.xml base/images/teams/cloud/vm-base.xml base/images/teams/cloud/marketplace.xml
```

This is a summary of implementation choices, not a complete package manifest. Container, distroless, minimal OS, WSL, Marketplace, and installer images can select different packages. [images.toml](images.toml) maps each image to its definition and profile; follow those definitions for the current selections. Update this summary when changing one of the choices above.

## OEM image systemd update state

For OEM images, KIWI automatically runs executable [`disk.sh`](disk.sh) from
the image description after synchronizing the root tree to the assembled disk,
with the disk as its chroot. RPM triggers generate sysusers, hwdb, the journal
catalog, and the linker cache while packages are installed. The hook stamps
`/etc/.updated` and `/var/.updated` to match the final `/usr` for every OEM
image built from the shared definition so first boot does not repeat that work.

Fedora stamps the same markers in `config.sh`; Azure Linux uses the
assembled-disk hook because KIWI can still change `/usr` after `config.sh`.

The static image test verifies that the update markers match `/usr` and the
generated databases are present and current for every machine-bootable image.
