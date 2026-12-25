# This package doesn't contain any binaries, thus no debuginfo package is needed.
%global debug_package %{nil}

Summary:        Linux API header files
Name:           kernel-hwe-headers
<<<<<<< HEAD
Version:        6.18.66.2
Release:        2%{?dist}
=======
Version:        6.18.71.2
Release:        1%{?dist}
>>>>>>> f059e7e994 ([AUTOPATCHER-kernel-hwe] kernel-hwe upgrade to version 6.18.71.2 - branch fasttrack/3.0 (#21341))
License:        GPLv2
Vendor:         Microsoft Corporation
Distribution:   Azure Linux

Group:          System Environment/Kernel
URL:            https://github.com/microsoft/CBL-Mariner-Linux-Kernel
Source0:        https://github.com/microsoft/CBL-Mariner-Linux-Kernel/archive/rolling-lts/azl3-hwe/%{version}.tar.gz#/kernel-hwe-%{version}.tar.gz
BuildArch:	    noarch

%description
The Linux API Headers expose the kernel's API for use by downstream builds.

%prep
%setup -q -n CBL-Mariner-Linux-Kernel-rolling-lts-azl3-hwe-%{version}

%build
make mrproper
make headers

%install
find usr/include* \( -name ".*" -o -name "Makefile" \) -delete

mkdir -p /%{buildroot}%{_includedir}
cp -rv usr/include/* /%{buildroot}%{_includedir}

%files
%defattr(-,root,root)
%license COPYING
%{_includedir}/*

%changelog
<<<<<<< HEAD
* Mon Dec 14 2026 Mitch Zhu <mitchzhu@microsoft.com> - 6.18.66.2-2
- Bump release to match kernel-hwe.
=======
* Thu Dec 24 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.71.2-1
- Auto-upgrade to 6.18.71.2

* Thu Dec 17 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.68.1-1
- Auto-upgrade to 6.18.68.1
>>>>>>> f059e7e994 ([AUTOPATCHER-kernel-hwe] kernel-hwe upgrade to version 6.18.71.2 - branch fasttrack/3.0 (#21341))

* Thu Dec 10 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.66.2-1
- Auto-upgrade to 6.18.66.2

* Sun Dec 06 2026 Suresh Thelkar <sthelkar@microsoft.com> - 6.18.66.1-2
- Bump release to match kernel-hwe.

* Sat Dec 05 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.66.1-1
- Auto-upgrade to 6.18.66.1

* Sat Nov 21 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.64.1-1
- Auto-upgrade to 6.18.64.1

* Sat Oct 17 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.57.1-1
- Auto-upgrade to 6.18.57.1

* Wed Sep 30 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.54.1-1
- Auto-upgrade to 6.18.54.1

* Tue Sep 22 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.48.1-1
- Auto-upgrade to 6.18.48.1

* Tue Aug 25 2026 Henry Li <lihl@microsoft.com> - 6.18.43.1-2
- Bump release to match kernel-hwe.

* Mon Aug 10 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.43.1-1
- Auto-upgrade to 6.18.43.1

* Thu Jul 30 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.38.2-1
- Auto-upgrade to 6.18.38.2

* Fri Jul 10 2026 Rachel Menge <rachelmenge@microsoft.com> - 6.18.38.1-2
- Enable vmxnet3

* Tue Jul 07 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.38.1-1
- Auto-upgrade to 6.18.38.1

* Tue Jun 23 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.36.1-1
- Auto-upgrade to 6.18.36.1

* Fri May 22 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.31.1-1
- Auto-upgrade to 6.18.31.1

* Fri May 15 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.89.1-1
- Auto-upgrade to 6.12.89.1

* Fri May 08 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.87.1-1
- Auto-upgrade to 6.12.87.1

* Thu Apr 30 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.85.1-1
- Auto-upgrade to 6.12.85.1

* Thu Apr 23 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.83.1-1
- Auto-upgrade to 6.12.83.1

* Fri Mar 27 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.78.2-1
- Auto-upgrade to 6.12.78.2

* Fri Mar 06 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-6
- Bump to match kernel-hwe.

* Tue Feb 24 2026 Rachel Menge <rachelmenge@microsoft.com> - 6.12.57.1-5
- Bump release to match kernel-hwe

* Fri Feb 06 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-4
- Bump to match kernel-hwe.

* Mon Feb 02 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-3
- Bump to match kernel-hwe.

* Mon Jan 19 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-2
- Bump to match kernel-hwe.

* Wed Nov 05 2025 Siddharth Chintamaneni <sidchintamaneni@gmail.com> - 6.12.57.1-1
- Bump to match kernel-hwe

* Fri Oct 06 2025 Siddharth Chintamaneni <sidchintamaneni@gmail.com> - 6.12.50.2-1
- Bump to match kernel-hwe
- Add build noarch to the spec file

* Fri Sep 12 2025 Rachel Menge <rachelmenge@microsoft.com> - 6.12.40.1-2
- Bump to match kernel-hwe

* Fri Aug 15 2025 Siddharth Chintamaneni <sidchintamaneni@gmail.com> - 6.12.40.1-1
- Initial CBL-Mariner import from Photon (license: Apache2)
- License verified
