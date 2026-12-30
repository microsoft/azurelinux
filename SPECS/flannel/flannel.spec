%global debug_package %{nil}
%define our_gopath %{_topdir}/.gopath
Summary:        Simple and easy way to configure a layer 3 network fabric designed for Kubernetes
Name:           flannel
Version:        0.24.2
<<<<<<< HEAD
Release:        36%{?dist}
=======
Release:        37%{?dist}
>>>>>>> e33c373e95 ([AutoPR- Security] Patch glibc for CVE-2026-89092, CVE-2026-86805, CVE-2026-8674, CVE-2026-84243, CVE-2026-80489, CVE-2026-77117, CVE-2026-6368, CVE-2026-6238, CVE-2026-5928, CVE-2026-5450, CVE-2026-5435, CVE-2026-19542, CVE-2026-19499, CVE-2026-18374, CVE-2026-146838, CVE-2026-136270, CVE-2026-124024, CVE-2026-121758, CVE-2026-121757, CVE-2026-115819, CVE-2026-100290 [HIGH] (#21156))
License:        ASL 2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          System Environment/Libraries
URL:            https://github.com/flannel-io/flannel
Source0:        https://github.com/flannel-io/%{name}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Generate with Go >= 1.26; bump vendor revisions to avoid overwriting existing blobs.
# The archive contains unpatched modules; %prep applies the patches.
Source1:        %{name}-%{version}-vendor-v3.tar.gz
Patch0:         CVE-2023-44487.patch
Patch1:         CVE-2025-30204.patch
Patch2:         CVE-2024-51744.patch
Patch3:         CVE-2025-65637.patch
Patch4:         CVE-2026-32241.patch
Patch5:         CVE-2026-73500.patch
Patch6:         CVE-2026-37236.patch
Patch7:         CVE-2026-84445.patch
Patch8:         CVE-2026-78659.patch
Patch9:         CVE-2026-78660.patch
Patch10:        CVE-2026-78669.patch
Patch11:        CVE-2026-81870.patch
Patch12:        CVE-2026-97032.patch
Patch13:        CVE-2026-97044.patch
Patch14:        CVE-2026-97047.patch
Patch15:        CVE-2026-128085.patch
BuildRequires:  gcc
BuildRequires:  glibc-devel
<<<<<<< HEAD
BuildRequires:  glibc-static >= 2.38-21%{?dist}
BuildRequires:  golang >= 1.26
=======
BuildRequires:  glibc-static >= 2.38-22%{?dist}
BuildRequires:  golang >= 1.25
>>>>>>> e33c373e95 ([AutoPR- Security] Patch glibc for CVE-2026-89092, CVE-2026-86805, CVE-2026-8674, CVE-2026-84243, CVE-2026-80489, CVE-2026-77117, CVE-2026-6368, CVE-2026-6238, CVE-2026-5928, CVE-2026-5450, CVE-2026-5435, CVE-2026-19542, CVE-2026-19499, CVE-2026-18374, CVE-2026-146838, CVE-2026-136270, CVE-2026-124024, CVE-2026-121758, CVE-2026-121757, CVE-2026-115819, CVE-2026-100290 [HIGH] (#21156))
BuildRequires:  kernel-headers

%description
Flannel is a simple and easy way to configure a layer 3 network fabric designed for Kubernetes.

%prep
%autosetup -p1 -a 1

%build
export GOPATH=%{our_gopath}
export TAG=v%{version}
%ifarch x86_64
export ARCH=amd64
%endif
%ifarch aarch64
export ARCH=arm64
%endif
export CGO_ENABLED=1

make dist/flanneld

%install
install -m 755 -d %{buildroot}%{_bindir}
install -p -m 755 -t %{buildroot}%{_bindir} ./dist/flanneld

%files
%defattr(-,root,root)
%doc README.md CONTRIBUTING.md DCO
%license LICENSE
%{_bindir}/flanneld

%changelog
<<<<<<< HEAD
* Mon Dec 14 2026 Durga Jagadeesh Palli <v-dpalli@microsoft.com> - 0.24.2-36
- Upgrade OpenTelemetry modules to 1.47.0 for CVE-2026-128085 and CVE-2026-128086
- Regenerate vendored sources and require Go 1.26
- Preserve the exporter backport and remove superseded SDK hunks from CVE-2026-81870
- Backport the replacement-rune truncation fix to auto/sdk
- Complete CVE-2026-81870 redaction for direct gRPC-client logging
=======
* Thu Dec 24 2026 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-37
- Bump to rebuild with updated glibc
>>>>>>> e33c373e95 ([AutoPR- Security] Patch glibc for CVE-2026-89092, CVE-2026-86805, CVE-2026-8674, CVE-2026-84243, CVE-2026-80489, CVE-2026-77117, CVE-2026-6368, CVE-2026-6238, CVE-2026-5928, CVE-2026-5450, CVE-2026-5435, CVE-2026-19542, CVE-2026-19499, CVE-2026-18374, CVE-2026-146838, CVE-2026-136270, CVE-2026-124024, CVE-2026-121758, CVE-2026-121757, CVE-2026-115819, CVE-2026-100290 [HIGH] (#21156))

* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-35
- Patch for CVE-2026-97047, CVE-2026-97044

* Mon Oct 12 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-34
- Patch for CVE-2026-97032, CVE-2026-81870, CVE-2026-78669, CVE-2026-78660, CVE-2026-78659

* Wed Sep 16 2026 Swapnil Sahu <v-swapsahu@microsoft.com> - 0.24.2-33
- Patch for CVE-2026-84304, CVE-2026-84445
- Upgrade vendored google.golang.org/grpc to v1.83.2
- Removed patch for CVE-2024-24786, CVE-2023-45288, CVE-2026-39821, CVE-2026-56852

* Tue Sep 08 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-32
- Patch for CVE-2026-37236

* Wed Aug 19 2026 Kshitiz Godara <kgodara@microsoft.com> - 0.24.2-31
- Bump to rebuild with updated glibc

* Fri Aug 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-30
- Patch for CVE-2026-73500

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-29
- Patch for CVE-2026-56852

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-28
- Patch for CVE-2026-39821

* Thu May 07 2026 Aditya Singh <v-aditysing@microsoft.com> - 0.24.2-27
- Bump to rebuild with updated glibc

* Mon Mar 30 2026 Aditya Singh <v-aditysing@microsoft.com> - 0.24.2-26
- Bump to rebuild with updated glibc
* Mon Mar 30 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-25
- Patch for CVE-2026-32241
* Thu Jan 22 2026 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-24
- Bump to rebuild with updated glibc

* Mon Jan 19 2026 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-23
- Bump to rebuild with updated glibc

* Mon Dec 08 2025 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.24.2-22
- Patch for CVE-2025-65637

* Mon Nov 10 2025 Andrew Phelps <anphel@microsoft.com> - 0.24.2-21
- Bump to rebuild with updated glibc

* Thu Oct 23 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-20
- Bump to rebuild with updated glibc

* Wed Oct 08 2025 Andrew Phelps <anphel@microsoft.com> - 0.24.2-19
- Bump to rebuild with updated glibc

* Fri Sep 17 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-18
- Bump to rebuild with updated glibc

* Fri Sep 05 2025 Andrew Phelps <anphel@microsoft.com> - 0.24.2-17
- Bump to rebuild with updated glibc

* Sun Aug 31 2025 Andrew Phelps <anphel@microsoft.com> - 0.24.2-16
- Set BR for golang to < 1.25

* Thu May 22 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-15
- Bump to rebuild with updated glibc

* Mon May 12 2025 Andrew Phelps <anphel@microsoft.com> - 0.24.2-14
- Bump to rebuild with updated glibc

* Wed Mar 31 2025 Jyoti Kanase <v-jykanase@microsoft.com> - 0.24.2-13
- patch for CVE-2024-51744

* Sun Mar 30 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-12
- Patch CVE-2025-30204

* Tue Feb 25 2025 Chris Co <chrco@microsoft.com> - 0.24.2-11
- Bump to rebuild with updated glibc

* Fri Feb 14 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.24.2-10
- Patch CVE-2023-45288

* Wed Feb 05 2025 corvus-callidus <108946721+corvus-callidus@users.noreply.github.com> - 0.24.2-9
- Patch CVE-2023-44487

* Fri Dec 06 2024 sthelkar <sthelkar@microsoft.com> - 0.24.2-8
- Patch CVE-2024-24786

* Mon Aug 26 2024 Rachel Menge <rachelmenge@microsoft.com> - 0.24.2-7
- Update to build dep latest glibc-static version

* Wed Aug 21 2024 Chris Co <chrco@microsoft.com> - 0.24.2-6
- Bump to rebuild with updated glibc

* Wed May 22 2024 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 0.24.2-5
- update to build dep latest glibc-static version

* Mon May 13 2024 Chris Co <chrco@microsoft.com> - 0.24.2-4
- Update to build dep latest glibc-static version

* Mon Mar 11 2024 Dan Streetman <ddstreet@microsoft.com> - 0.24.2-3
- update to build dep latest glibc-static version

* Tue Feb 27 2024 Dan Streetman <ddstreet@microsoft.com> - 0.24.2-2
- updated glibc-static buildrequires release

* Tue Feb 20 2024 Sumedh Sharma <sumsharma@microsoft.com> - 0.24.2-1
- Upgrade to version 0.24.2

* Tue Nov 07 2023 Andrew Phelps <anphel@microsoft.com> - 0.14.0-21
- Bump release to rebuild against glibc 2.38-1

* Wed Oct 18 2023 Minghe Ren <mingheren@microsoft.com> - 0.14.0-20
- Bump release to rebuild against glibc 2.35-6

* Mon Oct 16 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-19
- Bump release to rebuild with go 1.20.10

* Tue Oct 10 2023 Dan Streetman <ddstreet@ieee.org> - 0.14.0-18
- Bump release to rebuild with updated version of Go.

* Tue Oct 03 2023 Mandeep Plaha <mandeepplaha@microsoft.com> - 0.14.0-17
- Bump release to rebuild against glibc 2.35-5

* Mon Aug 07 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-16
- Bump release to rebuild with go 1.19.12

* Fri Jul 14 2023 Andrew Phelps <anphel@microsoft.com> - 0.14.0-15
- Bump release to rebuild against glibc 2.35-4

* Thu Jul 13 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-14
- Bump release to rebuild with go 1.19.11

* Thu Jun 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-13
- Bump release to rebuild with go 1.19.10

* Wed Apr 05 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-12
- Bump release to rebuild with go 1.19.8

* Tue Mar 28 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-11
- Bump release to rebuild with go 1.19.7

* Wed Mar 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-10
- Bump release to rebuild with go 1.19.6

* Fri Feb 03 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-9
- Bump release to rebuild with go 1.19.5

* Wed Jan 18 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 0.14.0-8
- Bump release to rebuild with go 1.19.4

* Fri Dec 16 2022 Daniel McIlvaney <damcilva@microsoft.com> - 0.14.0-7
- Bump release to rebuild with go 1.18.8 with patch for CVE-2022-41717

* Tue Nov 01 2022 Olivia Crain <oliviacrain@microsoft.com> - 0.14.0-6
- Bump release to rebuild with go 1.18.8

* Wed Oct 05 2022 Andy Caldwell <andycaldwell@microsoft.com> - 0.14.0-5
- Bump release to rebuild against glibc 2.35-3

* Mon Aug 22 2022 Olivia Crain <oliviacrain@microsoft.com> - 0.14.0-4
- Bump release to rebuild against Go 1.18.5

* Tue Jun 14 2022 Muhammad Falak <mwani@microsoft.com> - 0.14.0-3
- Bump release to rebuild with golang 1.18.3

* Thu Dec 16 2021 Pawel Winogrodzki <pawelwi@microsoft.com> - 0.14.0-2
- Removing the explicit %%clean stage.
- License verified.

* Thu Sep 16 2021 Andrew Phelps <anphel@microsoft.com> 0.14.0-1
- Update to version 0.14.0
* Tue Jun 08 2021 Henry Beberman <henry.beberman@microsoft.com> 0.12.0-3
- Increment release to force republishing using golang 1.15.13.
* Mon Apr 26 2021 Nicolas Guibourge <nicolasg@microsoft.com> 0.12.0-2
- Increment release to force republishing using golang 1.15.11.
* Wed Jan 20 2021 Nicolas Guibourge <nicolasg@microsoft.com> - 0.12.0-1
- Original version for CBL-Mariner.
