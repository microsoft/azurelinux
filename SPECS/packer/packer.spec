%global debug_package %{nil}
%define our_gopath %{_topdir}/.gopath

Summary:        Tool for creating identical machine images for multiple platforms from a single source configuration.
Name:           packer
Version:        1.9.5
Release:        27%{?dist}
License:        MPLv2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Applications/Tools
URL:            https://github.com/hashicorp/packer
Source0:        https://github.com/hashicorp/packer/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# We're using pre-populated Go modules from this tarball, since network is disabled during build time.
# How to re-build this file:
#   1. wget https://github.com/hashicorp/packer/archive/v%%{version}.tar.gz -O %%{name}-%%{version}.tar.gz
#   2. tar -xf %%{name}-%%{version}.tar.gz
#   3. cd %%{name}-%%{version}
#   4. Apply all patches affecting "go.mod" and "go.sum" files. Example: CVE-2026-45571.patch.
#   5. go mod vendor
#   6. tar  --sort=name \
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
Source1:        %{name}-%{version}-vendor-v6.tar.gz
# Fixed issue in pTest through below patch
Patch0:         update-format-function-checks-in-panic-go.patch
Patch1:         CVE-2022-3064.patch
Patch2:         CVE-2024-6104.patch
Patch3:         CVE-2024-28180.patch
Patch4:         CVE-2025-27144.patch
Patch5:         CVE-2025-30204.patch
Patch6:         CVE-2024-51744.patch
Patch7:         CVE-2025-58058.patch
Patch8:         CVE-2025-11065.patch
Patch9:         CVE-2026-45571.patch
Patch10:        CVE-2026-71556.patch
Patch11:        CVE-2026-71557.patch
Patch12:        CVE-2026-19589.patch
Patch13:        CVE-2026-56855.patch
Patch14:        CVE-2026-78662.patch
Patch15:        CVE-2026-84304.patch
Patch16:        CVE-2026-107324.patch
Patch17:        CVE-2026-107325.patch
Patch18:        CVE-2026-19585.patch
Patch19:        CVE-2026-78659.patch
Patch20:        CVE-2026-78660.patch
Patch21:        CVE-2026-78669.patch
Patch22:        CVE-2026-97032.patch
Patch23:        CVE-2026-88922.patch
Patch24:        CVE-2026-97045.patch
Patch25:        CVE-2026-116585.patch
Patch26:        CVE-2026-116586.patch
Patch27:        CVE-2026-116591.patch
Patch28:        CVE-2026-116587.patch
<<<<<<< HEAD
Patch29:        CVE-2026-128085.patch
=======
Patch29:        CVE-2026-97044.patch
Patch30:        CVE-2026-97047.patch
>>>>>>> 9adaa69cad ([AutoPR- Security] Patch packer for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21015))

BuildRequires:  golang
BuildRequires:  kernel-headers
BuildRequires:  glibc-devel

%description
Packer is a tool for building identical machine images for multiple platforms from a single source configuration.

%prep
%autosetup -p1 -a1

%build
export GOPATH=%{our_gopath}
LD_FLAGS="-X github.com/hashicorp/packer/version.Version=%{version} -X github.com/hashicorp/packer/version.VersionPrerelease="
go build -mod=vendor -v -a -o packer -ldflags="$LD_FLAGS"

%install
install -m 755 -d %{buildroot}%{_bindir}
install -p -m 755 -t %{buildroot}%{_bindir} ./packer/packer

%check
go test -mod=vendor
./packer/packer -help

%files
%defattr(-,root,root)
%license LICENSE
%doc README.md CHANGELOG.md
%{_bindir}/packer

%changelog
<<<<<<< HEAD
* Fri Nov 27 2026 Sushil Sati <v-Sushil.sati@microsoft.com> - 1.9.5-27
- Patch for CVE-2026-128085 and CVE-2026-128086
=======
* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-27
- Patch for CVE-2026-97047, CVE-2026-97044
>>>>>>> 9adaa69cad ([AutoPR- Security] Patch packer for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21015))

* Tue Nov 24 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 1.9.5-26
- Remove 'BuildRequires: golang >= 1.25' pin; the default Go toolchain satisfies it.

* Tue Nov 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-25
- Patch for CVE-2026-97045, CVE-2026-116591, CVE-2026-116586, CVE-2026-116585, CVE-2026-116587

* Wed Oct 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-24
- Patch for CVE-2026-88922

* Tue Oct 13 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-23
- Patch for CVE-2026-97032, CVE-2026-78669, CVE-2026-78660, CVE-2026-78659, CVE-2026-19585, CVE-2026-107325, CVE-2026-107324

* Thu Sep 17 2026 Sumit Jena <v-sumitjena@microsoft.com> - 1.9.5-22
- Patch for CVE-2026-84304
- Removed patches CVE-2025-22868, CVE-2026-56852

* Tue Sep 08 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-21
- Patch for CVE-2026-78662, CVE-2026-56855
* Wed Aug 19 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-20
- Patch for CVE-2026-19589

* Tue Aug 11 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-19
- Patch for CVE-2026-71557, CVE-2026-71556

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-18
- Patch for CVE-2026-56852

* Wed Jul 01 2026 Aditya Singh <v-aditysing@microsoft.com> - 1.9.5-17
- Upgraded vendor packages to patch CVE-2026-45570 and CVE-2026-45571 and fixed issue in pTest

* Mon Jun 08 2026 BinduSri Adabala <v-badabala@microsoft.com> - 1.9.5-16
- Fix patch for CVE-2026-39832
- Patch for CVE-2026-39833

* Fri May 29 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-15
- Patch for CVE-2026-33814

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-14
- Patch for CVE-2026-46597, CVE-2026-42508, CVE-2026-42506, CVE-2026-39834, CVE-2026-39832, CVE-2026-39830, CVE-2026-39829, CVE-2026-39821, CVE-2026-27136, CVE-2026-46598, CVE-2026-42502, CVE-2026-39835, CVE-2026-39828, CVE-2026-39827, CVE-2026-25681, CVE-2026-25680

* Thu Feb 19 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-13
- Patch for CVE-2025-58190, CVE-2025-47911

* Tue Feb 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-12
- Patch for CVE-2025-11065

* Tue Nov 18 2025 Archana Shettigar <v-shettigara@microsoft.com> - 1.9.5-11
- Patch CVE-2025-47913

* Wed Sep 03 2025 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.5-10
- Patch for CVE-2025-58058

* Tue Apr 22 2025 Archana Shettigar <v-shettigara@microsoft.com> - 1.9.5-9
- Patch CVE-2025-22872

* Tue Apr 15 2025 Sreeniavsulu Malavathula <v-smalavathu@microsoft.com> - 1.9.5-8
- Fix CVE-2025-22870, CVE-2024-51744 with upstream patches

* Sat Mar 29 2025 Kanishk Bansal <kanbansal@microsoft.com> - 1.9.5-7
- Patch CVE-2025-30204

* Fri Feb 28 2025 Kanishk Bansal <kanbansal@microsoft.com> - 1.9.5-6
- Fix CVE-2024-28180, CVE-2025-27144, CVE-2025-22869, CVE-2025-22868 with an upstream patch

* Thu Jan 09 2025 Sudipta Pandit <sudpandit@microsoft.com> - 1.9.5-5
- Add patch for CVE-2025-21613 and CVE-2025-21614
- Remove patch for CVE-2023-45288, CVE-2023-49569, CVE-2024-45337

* Fri Dec 20 2024 Aurelien Bombo <abombo@microsoft.com> - 1.9.5-4
- Add patch for CVE-2024-45337

* Mon Nov 25 2024 Bala <balakumaran.kannan@microsoft.com> - 1.9.5-3
- Patched CVE-2024-24786

* Mon Aug 05 2024 Bala <balakumaran.kannan@microsoft.com> - 1.9.5-2
- Patched CVE-2024-6104.

* Mon Jul 01 2024 Pawel Winogrodzki <pawelwi@microsoft.com> - 1.9.5-1
- Bump to version 1.9.5.
- Patched CVE-2022-3064.
- Ported patches from 2.0: CVE-2023-45288 and CVE-2023-49569.

* Fri Oct 27 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.9.4-1
- Auto-upgrade to 1.9.4 - Azure Linux 3.0 - package upgrades

* Mon Oct 16 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-15
- Bump release to rebuild with go 1.20.10

* Tue Oct 10 2023 Dan Streetman <ddstreet@ieee.org> - 1.8.1-14
- Bump release to rebuild with updated version of Go.

* Mon Aug 07 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-13
- Bump release to rebuild with go 1.19.12

* Thu Jul 13 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-12
- Bump release to rebuild with go 1.19.11

* Thu Jun 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-11
- Bump release to rebuild with go 1.19.10

* Wed Apr 05 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-10
- Bump release to rebuild with go 1.19.8

* Tue Mar 28 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-9
- Bump release to rebuild with go 1.19.7

* Wed Mar 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-8
- Bump release to rebuild with go 1.19.6

* Fri Feb 03 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-7
- Bump release to rebuild with go 1.19.5

* Wed Jan 18 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.8.1-6
- Bump release to rebuild with go 1.19.4

* Fri Dec 16 2022 Daniel McIlvaney <damcilva@microsoft.com> - 1.8.1-5
- Bump release to rebuild with go 1.18.8 with patch for CVE-2022-41717

* Tue Nov 01 2022 Olivia Crain <oliviacrain@microsoft.com> - 1.8.1-4
- Bump release to rebuild with go 1.18.8

* Mon Aug 22 2022 Olivia Crain <oliviacrain@microsoft.com> - 1.8.1-3
- Bump release to rebuild against Go 1.18.5

* Tue Jun 14 2022 Muhammad Falak <mwani@microsoft.com> - 1.8.1-2
- Bump release to rebuild with golang 1.18.3

* Tue Jun 07 2022 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 1.8.1-1
- Original version for CBL-Mariner.
- License verified.
