Summary:        A library that provides compression and decompression of file formats used by Microsoft
Name:           libmspack
Version:        0.11alpha
Release:        3%{?dist}
License:        LGPLv2+
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Applications/System
URL:            https://www.cabextract.org.uk/libmspack/
Source0:        http://www.cabextract.org.uk/libmspack/%{name}-%{version}.tar.gz
Patch0:         CVE-2026-110602.patch
Patch1:         CVE-2026-119602.patch

%description
A library that provides compression and decompression of file formats used by Microsoft

%package        devel
Summary:        Header and development files for libmspack
Requires:       %{name} = %{version}-%{release}

%description    devel
It contains the libraries and header files to create applications.

%prep
%autosetup -p1

# Generate upstream regression fixtures.
head -c 14 /dev/zero > test/test_files/kwajd/blank.kwj
: > test/test_files/kwajd/empty.kwj

%build
%configure
#Package does not support parallel make
make

%install
make DESTDIR=%{buildroot} install
find %{buildroot} -type f -name "*.la" -delete -print

%check
make -k check

%post   -p /sbin/ldconfig
%postun -p /sbin/ldconfig

%files
%defattr(-,root,root)
%doc README TODO ChangeLog AUTHORS
%license COPYING.LIB
%{_libdir}/*.so.*

%files devel
%{_libdir}/pkgconfig/*.pc
%{_includedir}/*
%{_libdir}/*.a
%{_libdir}/*.so

%changelog
* Fri Dec 11 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.11alpha-3
- Patch for CVE-2026-119602

* Wed Oct 21 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.11alpha-2
- Patch for CVE-2026-110602

* Wed Feb 28 2024 Himaja Kesari <himajakesari@microsoft.com> - 0.11alpha-1
- Upgrade to version 0.11alpha

* Thu Feb 10 2022 Muhammad Falak <mwani@microsfot.com> - 0.10.1alpha-2
- Use `make -k check` to enable ptest

* Tue Jan 11 2022 Henry Li <lihl@microsoft.com> - 0.10.1alpha-1
- Upgrade to version 0.10.1alpha
- Remove binaries under /usr/bin
- Add README, TODO, ChangeLog, AUTHORS to the main package
- License Verified
- Remove the sha1 macro
- Fix URL field

* Fri Sep 10 2021 Thomas Crain <thcrain@microsoft.com> - 0.7.1alpha-4
- Remove libtool archive files from final packaging

* Sat May 09 2020 Nick Samson <nisamson@microsoft.com> - 0.7.1alpha-3
- Added %%license line automatically

*   Tue Sep 03 2019 Mateusz Malisz <mamalisz@microsoft.com> 0.7.1alpha-2
-   Initial CBL-Mariner import from Photon (license: Apache2).

*   Mon Sep 10 2018 Bo Gan <ganb@vmware.com> 0.7.1alpha-1
-   Update to 0.7.1alpha

*   Fri Jun 23 2017 Xiaolin Li <xiaolinl@vmware.com> 0.5alpha-3
-   Add devel package.

*   Tue May 24 2016 Priyesh Padmavilasom <ppadmavilasom@vmware.com> 0.5alpha-2
-   GA - Bump release of all rpms

*   Fri Jan 22 2016 Xiaolin Li <xiaolinl@vmware.com> 0.5-1
-   Updated to version 0.5

*   Thu Nov 06 2014 Sharath George <sharathg@vmware.com> 0.4-1
    Initial version
