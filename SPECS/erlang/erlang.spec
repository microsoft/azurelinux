%define  debug_package %{nil}
Summary:        erlang
Name:           erlang
Version:        26.2.5.21
Release:        11%{?dist}
License:        Apache-2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Development/Languages
URL:            https://erlang.org
Source0:        https://github.com/erlang/otp/archive/OTP-%{version}/otp-OTP-%{version}.tar.gz#/%{name}-%{version}.tar.gz
Patch0:         CVE-2026-48855.patch
Patch1:         CVE-2026-48856.patch
Patch2:         CVE-2026-48858.patch
Patch3:         CVE-2026-48860.patch
Patch4:         CVE-2026-49759.patch
Patch5:         CVE-2026-49760.patch
Patch6:         CVE-2026-42792.patch
Patch7:         CVE-2026-55737.patch
Patch8:         CVE-2026-55953.patch
Patch9:         CVE-2026-58227.patch
Patch10:        CVE-2026-59251.patch
Patch11:        CVE-2026-54886.patch
Patch12:        CVE-2026-53422.patch
Patch13:        CVE-2026-54887.patch
Patch14:        CVE-2026-55950.patch
Patch15:        CVE-2026-59250.patch
Patch16:        CVE-2026-55951.patch
Patch17:        CVE-2026-66357.patch
Patch18:        CVE-2026-69664.patch
Patch19:        CVE-2026-70399.patch
Patch20:        CVE-2026-73270.patch
Patch21:        CVE-2026-73276.patch
Patch22:        CVE-2026-73812.patch
Patch23:        CVE-2026-74835.patch
Patch24:        CVE-2026-74994.patch
Patch25:        CVE-2026-75538.patch
# Applied last: rebased on top of the other inets fixes it shares context with.
Patch26:        CVE-2026-71380.patch
Patch27:        CVE-2026-65634.patch
Patch28:        CVE-2026-68956.patch
Patch29:        CVE-2026-89422.patch
Patch30:        CVE-2026-105236.patch
Patch31:        CVE-2026-94200.patch
Patch32:        CVE-2026-116225.patch
Patch33:        CVE-2026-116293.patch
Patch34:        CVE-2026-116295.patch
Patch35:        CVE-2026-116382.patch
Patch36:        CVE-2026-117642.patch
Patch37:        CVE-2026-119443.patch
Patch38:        CVE-2026-120961.patch
Patch39:        CVE-2026-124286.patch
Patch40:        CVE-2026-116963.patch
Patch41:        CVE-2026-128875.patch
Patch42:        CVE-2026-129343.patch
Patch43:        CVE-2026-133565.patch
Patch44:        CVE-2026-125415.patch
Patch45:        CVE-2026-130425.patch
Patch46:        CVE-2026-133560.patch
BuildRequires:  ncurses-devel
BuildRequires:  openssl-devel
BuildRequires:  unixODBC-devel
BuildRequires:  unzip

%if 0%{?with_check}
BuildRequires:  clang-tools-extra
%endif

%description
Erlang is a programming language and runtime system for building massively scalable soft real-time systems with requirements on high availability.

%prep
%autosetup -n otp-OTP-%{version} -p1

%build
export ERL_TOP=`pwd`
%configure
%make_build

%install
%make_install

%check
export ERL_TOP=`pwd`
./otp_build check --no-docs --no-format-check

%post

%files
%defattr(-,root,root)
%license LICENSE.txt
%{_bindir}/ct_run
%{_bindir}/dialyzer
%{_bindir}/epmd
%{_bindir}/erl
%{_bindir}/erlc
%{_bindir}/escript
%{_bindir}/run_erl
%{_bindir}/to_erl
%{_bindir}/typer
%{_libdir}/erlang/*

%changelog
* Thu Dec 10 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-11
- Patch for CVE-2026-133565, CVE-2026-129343, CVE-2026-128875, CVE-2026-116963, CVE-2026-125415, CVE-2026-133560, CVE-2026-130425

* Thu Nov 26 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-10
- Patch for CVE-2026-124286, CVE-2026-120961, CVE-2026-119443, CVE-2026-117642, CVE-2026-116382, CVE-2026-116295, CVE-2026-116293, CVE-2026-116225

* Mon Nov 09 2026 Akhila Guruju <v-guakhila@microsoft.com> - 26.2.5.21-9
- Fix CVE-2026-42792.patch to preserve errno during epmd error logging

* Fri Oct 16 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-8
- Patch for CVE-2026-94200, CVE-2026-105236

* Wed Sep 23 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-7
- Patch for CVE-2026-89422, CVE-2026-68956, CVE-2026-65634

* Fri Sep 04 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-6
- Patch for CVE-2026-75538, CVE-2026-74994, CVE-2026-74835, CVE-2026-73812, CVE-2026-73276, CVE-2026-73270, CVE-2026-71380, CVE-2026-70399, CVE-2026-69664, CVE-2026-66357, CVE-2026-55951
- Also covers CVE-2026-71562, CVE-2026-70409, CVE-2026-70405, CVE-2026-66835, CVE-2026-59696, which share upstream fixes with the patches above


* Tue Aug 11 2026 Aditya Singh <v-aditysing@microsoft.com> - 26.2.5.21-5
- Patch for CVE-2026-53422, CVE-2026-54887, CVE-2026-55950, CVE-2026-59250

* Sat Aug 01 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-4
- Patch for CVE-2026-54886

* Fri Jul 31 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-3
- Patch for CVE-2026-59251, CVE-2026-58227, CVE-2026-55953, CVE-2026-55737, CVE-2026-42792

* Tue Jun 16 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 26.2.5.21-2
- Patch for CVE-2026-49760, CVE-2026-49759, CVE-2026-48860, CVE-2026-48858, CVE-2026-48856, CVE-2026-48855

* Mon Jun 01 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.21-1
- Auto-upgrade to 26.2.5.21 - for CVE-2026-42789, CVE-2026-42790

* Sun Apr 26 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.20-1
- Auto-upgrade to 26.2.5.20 - for CVE-2026-32147

* Wed Apr 22 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.19-1
- Auto-upgrade to 26.2.5.19 - for CVE-2026-28808

* Mon Mar 16 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.18-1
- Auto-upgrade to 26.2.5.18 - for CVE-2026-23941, CVE-2026-23942, CVE-2026-23943

* Wed Feb 25 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.17-1
- Auto-upgrade to 26.2.5.17 - for CVE-2026-21620

* Fri Sep 12 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.15-1
- Auto-upgrade to 26.2.5.15 - for CVE-2025-48038, CVE-2025-48039, CVE-2025-48040, CVE-2025-48041

* Tue Jun 24 2025 Kevin Lockwood <v-klockwood@microsoft.com> - 26.2.5.13-1
- Upgrade to 26.2.5.13 to fix CVE-2025-4748

* Wed Jun 04 2025 Muhammad Falak <mwani@microsoft.com> - 26.2.5.12-2
- Skip format-check in tests

* Wed May 14 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.12-1
- Auto-upgrade to 26.2.5.12 - for CVE-2025-46712

* Thu Apr 17 2025 Kshitiz Godara <kgodara@microsoft.com> - 26.2.5.11-1
- Upgrade to 26.2.5.11 - fix cve CVE-2025-32433.

* Thu Apr 03 2025 Sandeep Karambelkar <skarambelkar@microsoft.com> - 26.2.5.10-1
- Upgrade to 26.2.5.10 - fix cve CVE-2025-30211.

* Tue Feb 25 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 26.2.5.9-1
- Auto-upgrade to 26.2.5.9 - for CVE-2025-26618

* Fri Dec 13 2024 Ahmed Badawi <ahmedbadawi@microsoft.com> - 26.2.5.6-1
- Upgrade to 26.2.5.6 - fix cve CVE-2024-53846. Removed previous patch below as vulnerability is addressed in new version

* Mon Apr 01 2024 Sam Meluch <sammeluch@microsoft.com> - 26.2.3-2
- Add patch to fix issue when running with compiled code from OTP-24 on aarch64

* Thu Mar 21 2024 Sam Meluch <sammeluch@microsoft.com> - 26.2.3-1
- Update to version 26.2.3

* Tue Feb 14 2023 Sam Meluch <sammeluch@microsoft.com> - 25.2-1
- Update to version 25.2

* Wed Jan 19 2022 Cameron Baird <cameronbaird@microsoft.com> - 24.2-1
- Update to version 24.2

* Sat May 09 2020 Nick Samson <nisamson@microsoft.com> - 22.0.7-2
- Added %%license line automatically

* Thu Mar 19 2020 Henry Beberman <henry.beberman@microsoft.com> 22.0.7-1
- Update to 22.0.7. Fix URL. Fix Source0 URL. License verified.

* Tue Sep 03 2019 Mateusz Malisz <mamalisz@microsoft.com> 19.3-4
- Initial CBL-Mariner import from Photon (license: Apache2).

* Thu Jan 31 2019 Siju Maliakkal <smaliakkal@vmware.com> 19.3-3
- Revert to old version to fix rabbitmq-server startup failure

* Fri Dec 07 2018 Ashwin H <ashwinh@vmware.com> 21.1.4-1
- Update to version 21.1.4

* Mon Sep 24 2018 Dweep Advani <dadvani@vmware.com> 21.0-1
- Update to version 21.0

* Fri Oct 13 2017 Alexey Makhalov <amakhalov@vmware.com> 19.3-2
- Remove BuildArch

* Thu Apr 06 2017 Chang Lee <changlee@vmware.com> 19.3-1
- Updated Version

* Mon Dec 12 2016 Priyesh Padmavilasom <ppadmavilasom@vmware.com> 19.1-1
- Initial.
