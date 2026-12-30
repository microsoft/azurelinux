## START: Set by rpmautospec
## (rpmautospec version 0.8.3)
## RPMAUTOSPEC: autorelease, autochangelog
%define autorelease(e:s:pb:n) %{?-p:0.}%{lua:
    release_number = 1;
    base_release_number = tonumber(rpm.expand("%{?-b*}%{!?-b:1}"));
    print(release_number + base_release_number - 1);
}%{?-e:.%{-e*}}%{?-s:.%{-s*}}%{!?-n:%{?dist}}
## END: Set by rpmautospec

# This spec file has been modified by azldev to include build configuration overlays.
# Do not edit manually; changes may be overwritten.

%bcond_without check

%global goarch %{_arch}
%ifarch x86_64
%global goarch amd64
%endif
%ifarch aarch64
%global goarch arm64
%endif

%define with_cross 0
%define with_validate 0
%define with_grub 0

# https://github.com/coreos/ignition
%global goipath github.com/coreos/ignition
%global gomodulesmode GO111MODULE=on
Version: 2.22.0

%global golicenses LICENSE
%global godocs README.md docs/

Name: ignition-flatcar
Release: %autorelease
Summary: First boot installer and configuration tool with Flatcar compatibility
License: Apache-2.0
URL: https://github.com/coreos/ignition
Source0: https://github.com/coreos/ignition/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Patch0: 0001-sed-s-coreos-flatcar.patch
Patch1: 0002-config-add-ignition-translation.patch
Patch2: 0003-mod-add-flatcar-ignition-0.36.2.patch
Patch3: 0004-sum-go-mod-tidy.patch
Patch4: 0005-vendor-go-mod-vendor.patch
Patch5: 0006-config-v3_6-convert-ignition-2.x-to-3.x.patch
Patch6: 0007-internal-prv-cmdline-backport-flatcar-patch.patch
Patch7: 0008-provider-qemu-apply-fw_cfg-patch.patch
Patch8: 0009-config-3_6-test-add-ignition-2.x-test-cases.patch
Patch9: 0010-internal-disk-fs-ignore-fs-format-mismatches-for-the.patch
Patch10: 0011-VMware-Fix-guestinfo.-.config.data-and-.config.url-v.patch
Patch11: 0012-config-version-handle-configuration-version-1.patch
Patch12: 0013-config-util-add-cloud-init-detection-to-initial-pars.patch
Patch13: 0014-Revert-drop-OEM-URI-support.patch
Patch14: 0015-internal-resource-url-support-btrfs-as-OEM-partition.patch
Patch15: 0016-translation-support-OEM-and-oem.patch
Patch16: 0017-revert-internal-oem-drop-noop-OEMs.patch
Patch17: 0018-docs-Add-re-added-platforms-to-docs-to-pass-tests.patch
Patch18: 0019-usr-share-oem-oem.patch
Patch19: 0020-internal-exec-stages-mount-Mount-oem.patch
Patch20: CVE-2026-27141.patch
Patch21: CVE-2026-39821.patch
Patch22: CVE-2026-29181.patch
Patch23: CVE-2026-33814.patch
Patch24: CVE-2026-56852.patch
Patch25: CVE-2026-78660.patch
Patch26: CVE-2026-78669.patch

BuildRequires: libblkid-devel
BuildRequires: systemd-rpm-macros
BuildRequires: golang >= 1.24.1

ExcludeArch: %{ix86}

%if 0%{?fedora}
Recommends: btrfs-progs
%endif
Requires: dosfstools
Requires: gdisk
Requires: dracut

%description
Ignition manipulates disks during initramfs execution and configures a system
on first boot. This build includes Flatcar's OEM and legacy Ignition config
compatibility patches required by Azure Container Linux.

%if 0%{?with_validate}
%package validate
Summary: Validation tool for Ignition configs
License: Apache-2.0

%description validate
This package contains a tool for validating Ignition configurations.
%endif

%if 0%{?with_grub}
%package grub
Summary: Enablement glue for bootupd's grub2 config
License: Apache-2.0
Obsoletes: ignition-ignition-grub < 2.13.0-4

%description grub
This package contains the grub2 configuration for bootupd.
%endif

%prep
%autosetup -p1 -n ignition-%{version}

%build
export LDFLAGS="-X github.com/flatcar/ignition/v2/internal/version.Raw=%{version} -X github.com/flatcar/ignition/v2/internal/distro.selinuxRelabel=false"
export GOFLAGS="-mod=vendor"

go build -ldflags "${LDFLAGS:-}" -o ./ignition internal/main.go

%if 0%{?with_validate}
go build -ldflags "${LDFLAGS:-}" -o ./ignition-validate validate/main.go
%global gocrossbuild go build -ldflags "${LDFLAGS:-}" -B 0x$(cat /dev/urandom | tr -d -c '0-9a-f' | head -c16) -a -v -x
%endif

%if 0%{?with_cross}
GOEXPERIMENT= CGO_ENABLED=0 GOARCH=%{goarch} GOOS=linux %gocrossbuild -o ./ignition-validate-%{_target_cpu}-unknown-linux-gnu-static validate/main.go
GOEXPERIMENT= CGO_ENABLED=0 GOARCH=s390x GOOS=linux %gocrossbuild -o ./ignition-validate-s390x-unknown-linux-gnu-static validate/main.go
GOEXPERIMENT= CGO_ENABLED=0 GOARCH=ppc64le GOOS=linux %gocrossbuild -o ./ignition-validate-ppc64le-unknown-linux-gnu-static validate/main.go
GOEXPERIMENT= GOARCH=%{goarch} GOOS=darwin %gocrossbuild -o ./ignition-validate-%{_target_cpu}-apple-darwin validate/main.go
%ifarch x86_64
GOEXPERIMENT= GOARCH=amd64 GOOS=windows %gocrossbuild -o ./ignition-validate-%{_target_cpu}-pc-windows-gnu.exe validate/main.go
%endif
%endif

%install
install -m 0755 -d %{buildroot}/%{_libexecdir}

%if 0%{?with_grub}
install -d -p %{buildroot}%{_prefix}/lib/bootupd/grub2-static/configs.d
install -p -m 0644 grub2/05_ignition.cfg %{buildroot}%{_prefix}/lib/bootupd/grub2-static/configs.d/
%endif

install -d -p %{buildroot}%{_bindir}
install -p -m 0755 ./ignition %{buildroot}%{_bindir}
%if 0%{?with_validate}
install -p -m 0755 ./ignition-validate %{buildroot}%{_bindir}
%endif

ln -rsf %{buildroot}%{_bindir}/ignition %{buildroot}%{_libexecdir}/ignition-rmcfg

%if 0%{?with_cross}
install -d -p %{buildroot}%{_datadir}/ignition
install -p -m 0644 ./ignition-validate-* %{buildroot}%{_datadir}/ignition
%endif

%if %{with check}
%check
sed -i '34d' ./test
sed -i '/Checking gofmt/,+5d' ./test
sed -i '/Checking gofix.../,/Checking [a-zA-Z0-9_-]\+\.\.\./{ /Checking gofix.../d; /Checking [a-zA-Z0-9_-]\+\.\.\./!d }' ./test
VERSION=%{version} GOARCH=%{goarch} ./test
%endif

%files
%license %{golicenses}
%doc %{godocs}
%{_libexecdir}/ignition-rmcfg
%{_bindir}/ignition

%if 0%{?with_validate}
%files validate
%doc README.md
%license %{golicenses}
%{_bindir}/ignition-validate
%if 0%{?with_cross}
%dir %{_datadir}/ignition
%{_datadir}/ignition/ignition-validate-*
%endif
%endif

%if 0%{?with_grub}
%files grub
%doc README.md
%license %{golicenses}
%{_prefix}/lib/bootupd/grub2-static/configs.d/05_ignition.cfg
%endif

%changelog
## START: Generated by rpmautospec
* Wed Dec 16 2026 John Doe <packager@example.com> - 2.22.0-1
- Uncommitted changes
## END: Generated by rpmautospec
