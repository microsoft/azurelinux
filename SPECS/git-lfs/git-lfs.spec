%global debug_package %{nil}
Summary:       Git extension for versioning large files
Name:          git-lfs
Version:       3.6.1
Release:       9%{?dist}
Group:         System Environment/Programming
Vendor:        Microsoft Corporation
Distribution:   Azure Linux
License:       MIT
URL:           https://github.com/git-lfs/git-lfs
Source0:       https://github.com/git-lfs/git-lfs/archive/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# We're using pre-populated Go modules from this tarball, since network is disabled during build time.
# How to re-build this file:
#   1. wget https://github.com/git-lfs/git-lfs/archive/v%{version}.tar.gz -O git-lfs-%%{version}.tar.gz
#   2. tar -xf git-lfs-%%{version}.tar.gz
#   3. cd git-lfs-%%{version}
#   4. go mod vendor
#   5. tar  --sort=name \
#           --mtime="2021-04-26 00:00Z" \
#           --owner=0 --group=0 --numeric-owner \
#           --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime \
#           -cf %%{name}-%%{version}-vendor.tar.gz vendor
#
#   NOTES:
#       - You require GNU tar version 1.28+.
#       - The additional options enable generation of a tarball with the same hash every time regardless of the environment.
#         See: https://reproducible-builds.org/docs/archives/
#       - For the value of "--mtime" use the date "2021-04-26 00:00Z" to simplify future updates.
Source1:       %{name}-%{version}-vendor.tar.gz
Patch0:        CVE-2025-22870.patch
Patch1:        CVE-2026-39821.patch
Patch2:        CVE-2026-56852.patch
Patch3:        CVE-2026-78659.patch
Patch4:        CVE-2026-78660.patch
Patch5:        CVE-2026-78669.patch
Patch6:        CVE-2026-97032.patch
Patch7:        CVE-2026-105802.patch
Patch8:        CVE-2026-105803.patch
Patch9:        CVE-2026-69260.patch
Patch10:       CVE-2026-69261.patch
Patch11:       CVE-2026-97044.patch
Patch12:       CVE-2026-97047.patch

BuildRequires: golang
BuildRequires: which
BuildRequires: tar
BuildRequires: git
BuildRequires: rubygem-asciidoctor
Requires:      git
%define our_gopath %{_topdir}/.gopath

%description
Git LFS is a command line extension and specification for managing large files with Git

%prep
%autosetup -p1 -a1

%build
export GOPATH=%{our_gopath}
export GOFLAGS="-buildmode=pie -trimpath -mod=vendor -modcacherw -ldflags=-linkmode=external"
go generate ./commands
go build .
export PATH=$PATH:%{gem_dir}/bin
make man GIT_LFS_SHA=unused VERSION=unused PREFIX=unused

%install
rm -rf %{buildroot}
install -D git-lfs %{buildroot}%{_bindir}/git-lfs
mkdir -p %{buildroot}%{_mandir}/man1
mkdir -p %{buildroot}%{_mandir}/man5
install -D man/man1/*.1 %{buildroot}%{_mandir}/man1
install -D man/man5/*.5 %{buildroot}%{_mandir}/man5

%check
go test -mod=vendor ./...

%post
git lfs install --system

%preun
git lfs uninstall

%files
%defattr(-,root,root,-)
%license LICENSE.md
%doc README.md
%{_bindir}/git-lfs
%{_mandir}/man1/*
%{_mandir}/man5/*

%changelog
* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.6.1-9
- Patch for CVE-2026-97047, CVE-2026-97044

* Mon Nov 23 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.6.1-8
- Patch for CVE-2026-69261, CVE-2026-69260, CVE-2026-105803, CVE-2026-105802

* Mon Oct 12 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.6.1-7
- Patch for CVE-2026-97032, CVE-2026-78669, CVE-2026-78660, CVE-2026-78659

* Wed Sep 02 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 3.6.1-6
- Drop 'GOEXPERIMENT=ms_nocgo_opensslcrypto', removed in Go 1.27. Systemcrypto is
  now selected automatically and supports CGO_ENABLED=0 on Linux.

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.6.1-5
- Patch for CVE-2026-56852

* Mon Jun 01 2026 Sumit Jena <sumitjena@microsoft.com> - 3.6.1-4
- Fix ptests failures.

* Mon Jun 01 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.6.1-3
- Patch for CVE-2026-39821

* Tue Apr 08 2025 Rohit Rawat <rohitrawat@microsoft.com> - 3.6.1-2
- Patch CVE-2025-22870

* Thu Jan 23 2025 Rohit Rawat <rohitrawat@microsoft.com> - 3.6.1-1
- Bump version to 3.6.1 to fix CVE-2024-53263

* Fri Jan 05 2024 Muhammad Falak <mwani@microsoft.com> - 3.4.1-1
- Bump version to 3.4.1
- Add BR on asciidoctor & drop un-needed BR

* Mon Oct 16 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-15
- Bump release to rebuild with go 1.20.10

* Tue Oct 10 2023 Dan Streetman <ddstreet@ieee.org> - 3.1.4-14
- Bump release to rebuild with updated version of Go.

* Mon Aug 07 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-13
- Bump release to rebuild with go 1.19.12

* Thu Jul 13 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-12
- Bump release to rebuild with go 1.19.11

* Thu Jun 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-11
- Bump release to rebuild with go 1.19.10

* Wed Apr 05 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-10
- Bump release to rebuild with go 1.19.8

* Tue Mar 28 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-9
- Bump release to rebuild with go 1.19.7

* Wed Mar 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-8
- Bump release to rebuild with go 1.19.6

* Fri Feb 03 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-7
- Bump release to rebuild with go 1.19.5

* Wed Jan 18 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 3.1.4-6
- Bump release to rebuild with go 1.19.4

*   Fri Dec 16 2022 Daniel McIlvaney <damcilva@microsoft.com> - 3.1.4-5
-   Bump release to rebuild with go 1.18.8 with patch for CVE-2022-41717.

*   Tue Nov 01 2022 Olivia Crain <oliviacrain@microsoft.com> - 3.1.4-4
-   Bump release to rebuild with go 1.18.8

*   Wed Sep 28 2022 Suresh Babu Chalamalasetty <schalam@microsoft.com> 3.1.4-3
-   Initial CBL-Mariner import from Photon (license: Apache2)
-   License verified
-   Add git-lfs vendor cache check setion and update build section commands as needed.

*   Fri Jun 17 2022 Piyush Gupta <gpiyush@vmware.com> 3.1.4-2
-   Bump up version to compile with new go

*   Mon Apr 18 2022 Gerrit Photon <photon-checkins@vmware.com> 3.1.4-1
-   Automatic Version Bump

*   Fri Jun 11 2021 Piyush Gupta <gpiyush@vmware.com> 2.13.3-2
-   Bump up version to compile with new go

*   Thu Apr 29 2021 Gerrit Photon <photon-checkins@vmware.com> 2.13.3-1
-   Automatic Version Bump

*   Fri Feb 05 2021 Harinadh D <hdommaraju@vmware.com> 2.12.0-3
-   Bump up version to compile with new go

*   Fri Jan 15 2021 Piyush Gupta<gpiyush@vmware.com> 2.12.0-2
-   Bump up version to compile with new go

*   Fri Sep 18 2020 Him Kalyan Bordoloi <bordoloih@vmware.com>  2.12.0-1
-   Initial release.
