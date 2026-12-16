%global debug_package %{nil}
%define upstream_name containerd-cc
%define upstream_repo confidential-containers-containerd
%define commit_hash e55e17bb9c75834c863d422bc38b54b0056e467a

Summary: Industry-standard container runtime for confidential containers
Name: moby-%{upstream_name}
Version: 1.7.7
Release: 21%{?dist}
License: ASL 2.0
Group: Tools/Container
URL: https://www.containerd.io
Vendor: Microsoft Corporation
Distribution: Azure Linux

Source0:  https://github.com/microsoft/confidential-containers-containerd/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# We're using pre-populated Go modules from this tarball, since network is disabled during build time.
# How to re-build this file:
#   1. wget https://github.com/microsoft/confidential-containers-containerd/archive/refs/tags/%%{version}.tar.gz -O %%{name}-%%{version}.tar.gz
#   2. tar -xf %%{name}-%%{version}.tar.gz
#   3. cd confidential-containers-containerd-%%{version}
#   4. go mod edit -require=google.golang.org/grpc@v1.83.2 \
#                  -require=go.opentelemetry.io/contrib/instrumentation/google.golang.org/grpc/otelgrpc@v0.69.0 \
#                  -require=go.opentelemetry.io/otel/exporters/otlp/otlptrace@v1.44.0 \
#                  -require=go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc@v1.44.0 \
#                  -require=go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp@v1.44.0 \
#                  -require=github.com/klauspost/cpuid/v2@v2.1.0 \
#                  -require=go.opentelemetry.io/otel@v1.47.0 \
#                  -require=go.opentelemetry.io/otel/sdk@v1.47.0
#   5. go mod tidy
#   6. go mod vendor
#   7. tar  --sort=name \
#           --mtime="2021-04-26 00:00Z" \
#           --owner=0 --group=0 --numeric-owner \
#           --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime \
#           -czf %%{name}-%%{version}-govendor-v3.tar.gz vendor
#
#   NOTES:
#       - You require GNU tar version 1.28+.
#       - The tarball holds only "vendor"; the matching go.mod/go.sum edits are carried by
#         CVE-2026-84304.patch and CVE-2026-128085.patch.
#       - Steps 2-7 are also automated by generate_source_tarball.sh:
#           ./generate_source_tarball.sh --srcTarball %%{name}-%%{version}.tar.gz \
#               --outFolder /tmp --pkgVersion %%{version} --vendorVersion 3
Source1: %{name}-%{version}-govendor-v3.tar.gz
Source2: containerd.service
Source3: containerd.toml
Patch0: fix_cc_tests_for_golang1.21.patch
Patch1: CVE-2024-28180.patch
Patch2: CVE-2023-44487.patch
Patch3: CVE-2025-27144.patch
Patch4: CVE-2024-40635.patch
Patch5: CVE-2024-25621.patch
Patch6: CVE-2025-64329.patch
Patch7: CVE-2026-35469.patch
Patch8: CVE-2026-46680.patch
Patch9: CVE-2026-53488.patch
Patch10:CVE-2026-84304.patch
Patch11:fix-non-constant-format-string.patch
Patch12:CVE-2026-53493.patch
Patch13:CVE-2026-78659.patch
Patch14:CVE-2026-78660.patch
Patch15:CVE-2026-78663.patch
Patch16:CVE-2026-78669.patch
Patch17:CVE-2026-81870.patch
Patch18:CVE-2026-97032.patch
Patch19:CVE-2026-95838.patch
Patch20:CVE-2026-47262.patch
Patch21:CVE-2026-53495.patch
Patch22:CVE-2026-116585.patch
Patch23:CVE-2026-116586.patch
Patch24:CVE-2026-116587.patch
Patch25:CVE-2026-116591.patch
<<<<<<< HEAD
Patch26:CVE-2026-128085.patch
Patch27:fix-printf-wrong-type-arg.patch
=======
Patch26:CVE-2026-97044.patch
Patch27:CVE-2026-97047.patch
>>>>>>> 6f4e391c79 ([AutoPR- Security] Patch moby-containerd-cc for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21027))

%{?systemd_requires}

BuildRequires: git
BuildRequires: golang >= 1.26
BuildRequires: go-md2man
BuildRequires: make
BuildRequires: systemd-rpm-macros

Requires: moby-runc >= 1.1.0

Conflicts: moby-containerd
Conflicts: moby-engine <= 3.0.10

%description
This is the containerd runtime meant for use with confidential containers

%prep
%autosetup -n %{upstream_repo}-%{version} -N
rm -rf vendor
tar -xf %{SOURCE1}
%autopatch -p1

%build
export BUILDTAGS="-mod=vendor"
make VERSION="%{version}" REVISION="%{commit_hash}" binaries man

%check
export BUILDTAGS="-mod=vendor"
make VERSION="%{version}" REVISION="%{commit_hash}" test

%install
make VERSION="%{version}" REVISION="%{commit_hash}" DESTDIR="%{buildroot}" PREFIX="/usr" install install-man

mkdir -p %{buildroot}/%{_unitdir}
install -D -p -m 0644 %{SOURCE2} %{buildroot}%{_unitdir}/containerd.service
install -D -p -m 0644 %{SOURCE3} %{buildroot}%{_sysconfdir}/containerd/config.toml

%post
%systemd_post containerd.service

if [ $1 -eq 1 ]; then # Package install
	systemctl enable containerd.service > /dev/null 2>&1 || :
	systemctl start containerd.service > /dev/null 2>&1 || :
fi

%preun
%systemd_preun containerd.service

%postun
%systemd_postun_with_restart containerd.service

%files
%license LICENSE NOTICE
%{_bindir}/*
%{_mandir}/*
%config(noreplace) %{_unitdir}/containerd.service
%config(noreplace) %{_sysconfdir}/containerd/config.toml

%changelog
<<<<<<< HEAD
* Mon Nov 23 2026 Akarsh Chaudhary <v-akarshc@microsoft.com> - 1.7.7-21
- Patch for CVE-2026-128085 and CVE-2026-128086 by upgrading vendored go.opentelemetry.io/otel to v1.47.0
- Drop the otel/sdk hunks from CVE-2026-81870.patch, already fixed in otel/sdk v1.47.0
- Fix printf wrong-type vet error surfaced by the go 1.26 directive
=======
* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-21
- Patch for CVE-2026-97047, CVE-2026-97044
>>>>>>> 6f4e391c79 ([AutoPR- Security] Patch moby-containerd-cc for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21027))

* Tue Nov 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-20
- Patch for CVE-2026-116591, CVE-2026-116587, CVE-2026-116586, CVE-2026-116585

* Tue Oct 13 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-19
- Patch for CVE-2026-97032, CVE-2026-81870, CVE-2026-78669, CVE-2026-78663, CVE-2026-78660, CVE-2026-78659,
  CVE-2026-47262, CVE-2026-95838 and CVE-2026-53495.

* Fri Sep 18 2026 jykanase <v-jykanase@microsoft.com> - 1.7.7-18
- Patch for CVE-2026-84304
- Patch for CVE-2026-53493
- Remove patches which are fixed in new generated vendor tarball: CVE-2023-45288, CVE-2023-47108,
  CVE-2024-24786, CVE-2026-39821, CVE-2026-39882, CVE-2026-56852, CVE-2023-39325, CVE-2026-37236.
- Fix non-constant format string vet errors surfaced by the go 1.25 directive

* Tue Sep 08 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-17
- Patch for CVE-2026-37236

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-16
- Patch for CVE-2026-56852

* Wed Jul 08 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-15
- Patch for CVE-2026-46680

* Mon Jul 06 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-14
- Patch for CVE-2026-53488

* Thu May 28 2026 Akhila Guruju <v-guakhila@microsoft.com> - 1.7.7-13
- Patch CVE-2026-39821

* Wed May 06 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-12
- Patch for CVE-2026-35469

* Mon Apr 20 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-11
- Patch for CVE-2026-39882

* Mon Nov 10 2025 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.7-10
- Patch for CVE-2025-64329, CVE-2024-25621

* Wed Apr 16 2025 Manuel Huber <mahuber@microsoft.com> - 1.7.7-9
- Fix CVE-2024-40635

* Tue Apr 08 2025 Manuel Huber <mahuber@microsoft.com> - 1.7.7-8
- Fix CVE-2025-27144 with an upstream patch

* Wed Mar 05 2025 corvus-callidus <108946721+corvus-callidus@users.noreply.github.com - 1.7.7-7
- Rename patch file that addresses CVE-2023-39325
- Address CVE-2023-44487
- Fix rpmbuild warnings for changelog dates

* Fri Jan 31 2025 Kanishk Bansal <kanbansal@microsoft.com> - 1.7.7-6
- Address CVE-2024-28180, CVE-2023-45288

* Mon Nov 25 2024 Bala <balakumaran.kannan@microsoft.com> - 1.7.7-5
- Fix CVE-2024-24786 by patching

* Tue Oct 15 2024 Muhammad Falak <mwani@microsoft.com> - 1.7.7-4
- Pin golang version to <= 1.22

* Mon Apr 08 2024 Mitch Zhu <mitchzhu@microsoft.com> - 1.7.7-3
- Drop obsolete btrfs-progs-devel build dependency

* Mon Apr 01 2024 Henry Beberman <henry.beberman@microsoft.com> - 1.7.1-9
- Remove Obsoletes containerd as it was causing dnf to pick moby-containerd-cc over containerd.

* Fri Mar 08 2024 Henry Beberman <henry.beberman@microsoft.com> - 1.7.1-8
- Add OOMScoreAdjust -999 to containerd.service

* Wed Feb 21 2024 Henry Beberman <henry.beberman@microsoft.com> - 1.7.7-2
- Backport upstream patch for no-inlining seccomp and apparmor functions to fix tests.

* Tue Feb 20 2024 Mitch Zhu <mitchzhu@microsoft.com> - 1.7.7-1
- Upgrade to upstream containerd v1.7.7.

* Fri Feb 02 2024 Daniel McIlvaney <damcilva@microsoft.com> - 1.7.2-4
- Address CVE-2023-44487 by patching vendored golang.org/x/net

* Wed Dec 20 2023 Manuel Huber <mahuber@microsoft.com> - 1.7.2-3
- Set oom_score_adj of containerd to -999

* Wed Nov 22 2023 Bala <balakumaran.kannan@gmail.com> - 1.7.2-2
- Fix CVE-2023-47108 by backporting the fix made for otel-grpc-0.40.0

* Fri Nov 10 2023 Saul Paredes <saulparedes@microsoft.com> - 1.7.2-1
- Always add TargetLayerDigestLabel label to snapshots

* Mon Oct 16 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.7.1-6
- Bump release to rebuild with go 1.20.10

* Tue Oct 10 2023 Dan Streetman <ddstreet@ieee.org> - 1.7.1-5
- Bump release to rebuild with updated version of Go.

* Mon Aug 07 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.7.1-4
- Bump release to rebuild with go 1.19.12

* Thu Jul 13 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.7.1-3
- Bump release to rebuild with go 1.19.11

* Thu Jun 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.7.1-2
- Bump release to rebuild with go 1.19.10

* Mon May 22 2023 Dallas Delaney <dadelan@microsoft.com> - 1.7.1-1
- Fix unit test arguments for TestSnapshotterFromPodSandboxConfig

* Wed May 17 2023 Dallas Delaney <dadelan@microsoft.com> - 1.7.0-2
- Add build version dependency on golang

* Tue Apr 25 2023 Dallas Delaney <dadelan@microsoft.com> - 1.7.0-1
- Add initial spec
- License verified.
- Original version for CBL-Mariner
