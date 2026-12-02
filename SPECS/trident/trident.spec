# This spec file is used for both the Trident repo builds and as the
# basis for the azurelinux build. For the Trident repo builds, `rpm_ver`
# is defined, dictating the build version. If `rpm_ver` is undefined,
# the spec defines the azurelinux distro build (using source and vendor
# tarballs, etc)

%global selinuxtype targeted

Summary:        Declarative, security-first OS lifecycle agent designed primarily for Azure Linux
Name:           trident
# Use hard-coded versions for distro build
Version:        0.30.0
Release:        2%{?dist}
License:        MIT
Vendor:         Microsoft Corporation
Group:          Applications/System
Distribution:   Azure Linux

%if %{undefined rpm_ver}
# Use source and vendor tarballs for distro build
URL:            https://github.com/microsoft/trident/
Source0:        https://github.com/microsoft/trident/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# Note: the %%{name}-%%{version}-cargo.tar.gz file contains a cache created by capturing the contents downloaded into $CARGO_HOME.
# To update the cache and config.toml run:
#   tar -xf %%{name}-%%{version}.tar.gz
#   cd %%{name}-%%{version}
#   cargo vendor > config.toml
#   tar -czf %%{name}-%%{version}-cargo.tar.gz vendor/
#
Source1:        %{name}-%{version}-cargo.tar.gz
Patch0:         CVE-2026-124851.patch
%endif

BuildRequires:  openssl-devel
BuildRequires:  protobuf-compiler
BuildRequires:  protobuf-devel
BuildRequires:  systemd-units
BuildRequires:  rust
BuildRequires:  bzip2

%if %{undefined rpm_ver}
# For distro build, require cargo to build and osmodifier
BuildRequires:  cargo
%endif

Requires:       e2fsprogs
Requires:       util-linux
Requires:       dosfstools
Requires:       efibootmgr
Requires:       lsof
Requires:       openssl
Requires:       shadow-utils
Requires:       systemd >= 255
Requires:       systemd-udev
Requires:       (%{name}-selinux = %{version}-%{release} if selinux-policy-%{selinuxtype})

# Optional dependencies for various optional features

# For network configuration (os.network, managementOs.network)
Suggests:       netplan
# For RAID support (storage.raid)
Suggests:       mdadm
# For encryption support (storage.encryption)
Suggests:       tpm2-tools
Suggests:       cryptsetup
# For integrity support (storage.verity)
Suggests:       veritysetup
# For mounting NTFS filesystems
Suggests:       ntfs-3g
# For creating NTFS filesystems
Suggests:       ntfsprogs
# For GRUB boot configuration (os.kernelCommandLine, boot config)
Suggests:       grub2-tools


%description
Trident. This package provides the Trident tool
and its dependencies for managing the lifecycle of Azure Linux hosts.

%files
%license LICENSE NOTICE
%{_bindir}/%{name}
%dir /etc/%{name}
%{_unitdir}/%{name}d.service
%{_unitdir}/%{name}d.socket

%post
%systemd_post %{name}d.socket

%preun
%systemd_preun %{name}d.socket

%postun
%systemd_postun %{name}d.socket

# ------------------------------------------------------------------------------

%package provisioning
Summary:        Trident files for the provisioning OS
Requires:       %{name} = %{version}-%{release}

%description provisioning
Trident files for the provisioning OS

%files provisioning
%license LICENSE
%{_unitdir}/%{name}-network.service

%post provisioning
%systemd_post %{name}-network.service

%preun provisioning
%systemd_preun %{name}-network.service

%postun provisioning
%systemd_postun_with_restart %{name}-network.service

# ------------------------------------------------------------------------------

%package service
Summary:        Trident files for SystemD update and commit services
Requires:       %{name} = %{version}-%{release}
Conflicts:      %{name}-install-service

%description service
Trident files for SystemD commit services

%files service
%license LICENSE
%{_unitdir}/%{name}.service

%post service
%systemd_post %{name}.service

%preun service
%systemd_preun %{name}.service

%postun service
%systemd_postun_with_restart %{name}.service

# ------------------------------------------------------------------------------

%package install-service
Summary:        Trident files for SystemD install service
Requires:       %{name} = %{version}-%{release}
Conflicts:      %{name}-service

%description install-service
Trident files for SystemD install service

%files install-service
%license LICENSE
%{_unitdir}/%{name}-install.service

%post install-service
%systemd_post %{name}-install.service

%preun install-service
%systemd_preun %{name}-install.service

%postun install-service
%systemd_postun_with_restart %{name}-install.service

# ------------------------------------------------------------------------------

%package selinux
Summary:             Trident SELinux policy
BuildArch:           noarch
Requires:            selinux-policy-%{selinuxtype}
Requires(post):      selinux-policy-%{selinuxtype}
BuildRequires:       selinux-policy-devel
# Explicit scriptlet-time deps for %%selinux_modules_install/%%selinux_modules_uninstall
# (semodule, selinuxenabled, load_policy) used below. Deliberately NOT using the
# %%{?selinux_requires} macro: on Azure Linux it also adds
# Requires(post): policycoreutils-python-utils, which transitively pulls in the
# full audit daemon package via audit-libs-python3/python3-audit. That package set
# is unrelated to loading a compiled SELinux policy module and is not needed here.
Requires(post):      libselinux-utils
Requires(post):      policycoreutils
Requires(postun):    libselinux-utils
Requires(postun):    policycoreutils

%description selinux
Custom SELinux policy module

%files selinux
%license LICENSE
%{_datadir}/selinux/packages/%{selinuxtype}/%{name}.pp.bz2
%{_datadir}/selinux/devel/include/distributed/%{name}.if
%ghost %verify(not md5 size mode mtime) %{_sharedstatedir}/selinux/%{selinuxtype}/active/modules/200/%{name}

# SELinux contexts are saved so that only affected files can be
# relabeled after the policy module installation
%pre selinux
%selinux_relabel_pre -s %{selinuxtype}

%post selinux
%selinux_modules_install -s %{selinuxtype} %{_datadir}/selinux/packages/%{selinuxtype}/%{name}.pp.bz2

%postun selinux
if [ $1 -eq 0 ]; then
    %selinux_modules_uninstall -s %{selinuxtype} %{name}
fi

%posttrans selinux
%selinux_relabel_post -s %{selinuxtype}

# ------------------------------------------------------------------------------

%package static-pcrlock-files
Summary:        Statically defined .pcrlock files
Requires:       %{name} = %{version}-%{release}

%description static-pcrlock-files
Statically defined .pcrlock files for PCR-based encryption. This is a workaround needed because AZL
3.0 fails to provide these files inside the same package as the systemd-pcrlock binary; this should
be removed once the fix is merged in AZL 4.0.

%files static-pcrlock-files
%license LICENSE
%{_sharedstatedir}/pcrlock.d

# ------------------------------------------------------------------------------

%package acl
Summary:        Trident ACL Components
Requires:       %{name} = %{version}-%{release}
Requires:       %{name}-static-pcrlock-files = %{version}-%{release}

%description acl
The Trident ACL components required to orchestrate servicing of ACL images.

%files acl
%license LICENSE NOTICE
%{_bindir}/%{name}-acl-agent
%{_unitdir}/%{name}-acl-agent.service

%post acl
%systemd_post %{name}-acl-agent.service

%preun acl
%systemd_preun %{name}-acl-agent.service

%postun acl
%systemd_postun_with_restart %{name}-acl-agent.service

# ------------------------------------------------------------------------------

%if %{undefined rpm_ver}
# Use cargo with source and vendor tarballs for distro build
%prep
%autosetup -N -n %{name}-%{version}

# Do vendor expansion here manually by
# calling `tar x` and setting up
# .cargo/config to use it.
tar fx %{SOURCE1}

# Preserve Cargo checksum validation after patching the vendored source.
zstd_source=vendor/zstd-sys/zstd/lib/decompress/zstd_decompress_block.c
old_checksum=$(sha256sum "$zstd_source" | cut -d ' ' -f 1)

%autopatch -p1

new_checksum=$(sha256sum "$zstd_source" | cut -d ' ' -f 1)
sed -i "s/$old_checksum/$new_checksum/" vendor/zstd-sys/.cargo-checksum.json

mkdir -p .cargo

cat >.cargo/config << EOF
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
EOF
%endif

%build
%if %{undefined rpm_ver}
# Use %{version}-%{release} for TRIDENT_VERSION in distro build
export TRIDENT_VERSION="%{version}-%{release}"
%else
# Use %{trident_version} for Trident repo build
export TRIDENT_VERSION="%{trident_version}"
%endif
cargo build --release -p trident -p trident-acl-agent

mkdir selinux
cp -p packaging/selinux-policy-trident/trident.fc selinux/
cp -p packaging/selinux-policy-trident/trident.if selinux/
cp -p packaging/selinux-policy-trident/trident.te selinux/

make -f %{_datadir}/selinux/devel/Makefile %{name}.pp
bzip2 -9 %{name}.pp

%check
# Test the trident variable for the appropiate version
%if %{undefined rpm_ver}
# Use %{version}-%{release} for TRIDENT_VERSION in distro build
test "$(./target/release/trident --version)" = "trident %{version}-%{release}"
%else
# Use %{trident_version} for Trident repo build
test "$(./target/release/trident --version)" = "trident %{trident_version}"
%endif

%if %{undefined rpm_ver}
%ifarch x86_64
# Run unit tests as part of check for distro build, skip 3 tests that do not work
# in RPM chroot environment
cargo test --all --no-fail-fast -- --skip test_run_systemd_check --skip test_prepare_mount_directory --skip test_read
%endif
%endif

%install
install -D -m 755 target/release/%{name} %{buildroot}/%{_bindir}/%{name}
install -D -m 755 target/release/%{name}-acl-agent %{buildroot}/%{_bindir}/%{name}-acl-agent
install -D -m 644 packaging/systemd/%{name}-acl-agent.service %{buildroot}%{_unitdir}/%{name}-acl-agent.service

# Copy Trident SELinux policy module to /usr/share/selinux/packages
install -D -m 0644 %{name}.pp.bz2 %{buildroot}%{_datadir}/selinux/packages/%{selinuxtype}/%{name}.pp.bz2
install -D -p -m 0644 selinux/%{name}.if %{buildroot}%{_datadir}/selinux/devel/include/distributed/%{name}.if

mkdir -p %{buildroot}%{_unitdir}
install -D -m 644 packaging/systemd/%{name}.service %{buildroot}%{_unitdir}/%{name}.service
install -D -m 644 packaging/systemd/%{name}-install.service %{buildroot}%{_unitdir}/%{name}-install.service
# Network configuration service for provisioning OS
install -D -m 644 packaging/systemd/%{name}-network.service %{buildroot}%{_unitdir}/%{name}-network.service
# Daemon socket and service
install -D -m 644 packaging/systemd/%{name}d.socket %{buildroot}%{_unitdir}/%{name}d.socket
install -D -m 644 packaging/systemd/%{name}d.service %{buildroot}%{_unitdir}/%{name}d.service

mkdir -p %{buildroot}/etc/%{name}

# Copy statically defined .pcrlock files into /var/lib/pcrlock.d
pcrlockroot="%{buildroot}%{_sharedstatedir}/pcrlock.d"
mkdir -p "$pcrlockroot"
(
  cd packaging/static-pcrlock-files
  find . -type f -print0 | while IFS= read -r -d '' f; do
      mkdir -p "$pcrlockroot/$(dirname "$f")"
      install -m 644 "$f" "$pcrlockroot/$f"
  done
)

%changelog
* Mon Nov 30 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.30.0-2
- Patch for CVE-2026-124851

* Wed Oct 28 2026 Brian Fjeldstad <bfjelds@microsoft.com> - 0.30.0-1
- Update to version 0.30.0

* Wed Sep 02 2026 Brian Fjeldstad <bfjelds@microsoft.com> - 0.28.0-1
- Update to version 0.28.0

* Wed Aug 19 2026 Kavya Sree Kaitepalli <kkaitepalli@microsoft.com> - 0.26.0-2
- Bump release to rebuild with rust

* Wed Jul 29 2026 Brian Fjeldstad <bfjelds@microsoft.com> - 0.26.0-1
- Update to version 0.26.0

* Thu Jun 18 2026 Brian Fjeldstad <bfjelds@microsoft.com> 0.24.0-1
- Update to version 0.24.0

* Thu Mar 26 2026 Brian Fjeldstad <bfjelds@microsoft.com> 0.22.0-1
- Upgrade to version 0.22.0

* Mon Mar 2 2026 Brian Fjeldstad <bfjelds@microsoft.com> 0.21.0-1
- Original version for Azure Linux (license: MIT).
- License verified.
