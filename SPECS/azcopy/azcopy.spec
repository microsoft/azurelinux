Summary:        The new Azure Storage data transfer utility - AzCopy v10
Name:           azcopy
Version:        10.25.1
Release:        13%{?dist}
License:        MIT
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Applications/Tools
URL:            https://github.com/Azure/azure-storage-azcopy
Source0:        https://github.com/Azure/azure-storage-azcopy/archive/refs/tags/v%{version}.tar.gz#/azure-storage-%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# We're using pre-populated Go modules from this tarball, since network is disabled during build time.
# How to re-build this file:
#   1. wget https://github.com/Azure/azure-storage-azcopy/archive/refs/tags/v%%{version}.tar.gz -O azure-storage-%%{name}-%%{version}.tar.gz
#   2. tar -xf azure-storage-%%{name}-%%{version}.tar.gz
#   3. cd azure-storage-%%{name}-%%{version}
#   4. go mod vendor
#   5. tar  --sort=name \
#           --mtime="2021-04-26 00:00Z" \
#           --owner=0 --group=0 --numeric-owner \
#           --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime \
#           -cf azure-storage-%%{name}-%%{version}-vendor-v2.tar.gz vendor
#
#   NOTES:
#       - You require GNU tar version 1.28+.
#       - The additional options enable generation of a tarball with the same hash every time regardless of the environment.
#         See: https://reproducible-builds.org/docs/archives/
#       - For the value of "--mtime" use the date "2021-04-26 00:00Z" to simplify future updates.
Source1:        azure-storage-%{name}-%{version}-vendor-v3.tar.gz
Patch0:         CVE-2025-30204.patch
Patch1:         CVE-2024-51744.patch
Patch2:         CVE-2026-84445.patch
Patch3:         CVE-2026-78660.patch
Patch4:         CVE-2026-78669.patch
Patch5:         CVE-2026-116585.patch
Patch6:         CVE-2026-116586.patch
Patch7:         CVE-2026-116587.patch
<<<<<<< HEAD
Patch8:         CVE-2026-128085.patch
=======
Patch8:         CVE-2026-97044.patch
Patch9:         CVE-2026-97047.patch
>>>>>>> 9df26762de ([AutoPR- Security] Patch azcopy for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21013))

BuildRequires: golang
BuildRequires:  git
%global debug_package %{nil}
%define our_gopath %{_topdir}/.gopath

%description
AzCopy v10 is a command-line utility that you can use to copy data to
and from containers and file shares in Azure Storage accounts.
AzCopy V10 presents easy-to-use commands that are optimized for high
performance and throughput.

%prep
%setup -q -n azure-storage-%{name}-%{version}
# Apply vendor before patching
tar --no-same-owner -xf %{SOURCE1}
%autopatch -p1

%build
export GOPATH=%{our_gopath}
go build -buildmode=pie -mod=vendor

%install
install -D -m 0755 ./azure-storage-azcopy %{buildroot}%{_bindir}/azcopy

%check
go test -mod=vendor
./azure-storage-azcopy --version

%files
%defattr(-,root,root)
%license LICENSE NOTICE.txt
%doc README.md
%{_bindir}/azcopy

%changelog
<<<<<<< HEAD
* Fri Nov 27 2026 Ratiranjan Behera <v-ratbehera@microsoft.com> - 10.25.1-13
- Patch for CVE-2026-128085 and CVE-2026-128086
=======
* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 10.25.1-13
- Patch for CVE-2026-97047, CVE-2026-97044
>>>>>>> 9df26762de ([AutoPR- Security] Patch azcopy for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21013))

* Tue Nov 24 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 10.25.1-12
- Remove 'BuildRequires: golang >= 1.25' pin; the default Go toolchain satisfies it.

* Tue Nov 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 10.25.1-11
- Patch for CVE-2026-116587, CVE-2026-116586, CVE-2026-116585

* Mon Oct 12 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 10.25.1-10
- Patch for CVE-2026-78669, CVE-2026-78660

* Thu Sep 17 2026 Sushil Sati <v-sushilsati@microsoft.com> - 10.25.1-9
- Add patch for CVE-2026-84445, CVE-2026-84304
- Remove patches for CVE-2025-22868, CVE-2025-22870, CVE-2026-39821,
  and CVE-2026-56852

* Wed Sep 02 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 10.25.1-8
- Drop 'GOEXPERIMENT=ms_nocgo_opensslcrypto', removed in Go 1.27. Systemcrypto is
  now selected automatically and supports CGO_ENABLED=0 on Linux.

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 10.25.1-7
- Patch for CVE-2026-56852

* Fri May 29 2026 Sumit Jena <sumitjena@microsoft.com> - 10.25.1-6
- Fix ptests failures.

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 10.25.1-5
- Patch for CVE-2026-39821

* Fri Apr 11 2025 Sreeniavsulu Malavathula <v-smalavathu@microsoft.com> - 10.25.1-4
- Patch CVE-2025-22870, CVE-2024-51744

* Fri Mar 28 2025 Kanishk Bansal <kanbansal@microsoft.com> - 10.25.1-3
- Patch CVE-2025-30204

* Tue Mar 04 2025 Kanishk Bansal <kanbansal@microsoft.com> - 10.25.1-2
- Fix CVE-2025-22868 with an upstream patch

* Tue Aug 06 2024 Archana Choudhary <archana1@microsoft.com> - 10.25.1-1
- Upgrade azcopy to latest 10.25.1 to fix multiple security issues  

* Thu May 23 2024 Sudipta Pandit <sudpandit@microsoft.com> - 10.24.0-1
- Upgrade azcopy to latest 10.24.0 to fix multiple security issues

* Thu Jan 04 2024 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.22.1-1
- Auto-upgrade to 10.22.1 - 3.0 upgrade

* Mon Oct 16 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-14
- Bump release to rebuild with go 1.20.10

* Tue Oct 10 2023 Dan Streetman <ddstreet@ieee.org> - 10.15.0-13
- Bump release to rebuild with updated version of Go.

* Mon Aug 07 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-12
- Bump release to rebuild with go 1.19.12

* Thu Jul 13 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-11
- Bump release to rebuild with go 1.19.11

* Thu Jun 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-10
- Bump release to rebuild with go 1.19.10

* Wed Apr 05 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-9
- Bump release to rebuild with go 1.19.8

* Tue Mar 28 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-8
- Bump release to rebuild with go 1.19.7

* Wed Mar 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-7
- Bump release to rebuild with go 1.19.6

* Fri Feb 03 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-6
- Bump release to rebuild with go 1.19.5

* Wed Jan 18 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 10.15.0-5
- Bump release to rebuild with go 1.19.4

* Fri Dec 16 2022 Daniel McIlvaney <damcilva@microsoft.com> - 10.15.0-4
- Bump release to rebuild with go 1.18.8 with patch for CVE-2022-41717

* Tue Nov 01 2022 Olivia Crain <oliviacrain@microsoft.com> - 10.15.0-3
- Bump release to rebuild with go 1.18.8

* Mon Aug 22 2022 Olivia Crain <oliviacrain@microsoft.com> - 10.15.0-2
- Bump release to rebuild against Go 1.18.5

* Fri Jul 01 2022 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 10.15.0-1
- Original version for CBL-Mariner.
- License verified.
