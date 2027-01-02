%define sourcever 3440000
Summary:        A portable, high level programming interface to various calling conventions
Name:           sqlite
Version:        3.44.0
Release:        7%{?dist}
License:        Public Domain
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          System Environment/GeneralLibraries
URL:            https://www.sqlite.org
Source0:        https://www.sqlite.org/2023/%{name}-autoconf-%{sourcever}.tar.gz
# CVE-2015-3717 applies to versions shipped in iOS and OS X
Patch0:         CVE-2015-3717.nopatch
Patch1:         CVE-2025-6965.patch
Patch2:         CVE-2025-70873.patch
Patch3:         CVE-2026-11822.patch
Patch4:         CVE-2026-119374.patch
Patch5:         CVE-2026-119375.patch
Patch6:         CVE-2026-119376.patch
Patch7:         CVE-2026-119377.patch
Patch8:         CVE-2026-119378.patch
Patch9:         CVE-2026-119591.patch
Patch10:        CVE-2026-119371.patch
Patch11:        CVE-2026-119372.patch
Patch12:        CVE-2026-119373.patch
Patch13:        CVE-2026-152923.patch
Patch14:        CVE-2026-145577.patch
Patch15:        CVE-2026-154739.patch
Patch16:        CVE-2026-154740.patch
Patch17:        CVE-2026-154741.patch
Patch18:        CVE-2026-156328.patch
Patch19:        CVE-2026-156329.patch
Patch20:        CVE-2026-156330.patch
Patch21:        CVE-2026-156333.patch
Patch22:        CVE-2026-156334.patch
Patch23:        CVE-2026-145576.patch
Patch24:        CVE-2026-156335.patch
Patch25:        CVE-2026-159445.patch
Patch26:        CVE-2026-159447.patch
Patch27:        CVE-2026-159448.patch
Patch28:        CVE-2026-159451.patch
Patch29:        CVE-2026-159452.patch
Patch30:        CVE-2026-159453.patch
Patch31:        CVE-2026-159454.patch
Patch32:        CVE-2026-159455.patch
Patch33:        CVE-2026-159458.patch
Patch34:        CVE-2026-159459.patch
Patch35:        CVE-2026-159502.patch
Patch36:        CVE-2026-159504.patch
Patch37:        CVE-2026-161338.patch
Patch38:        CVE-2026-161339.patch
Patch39:        CVE-2026-162306.patch
Patch40:        CVE-2026-162305.patch
Patch41:        CVE-2026-162307.patch
Patch42:        CVE-2026-162672.patch
Patch43:        CVE-2026-162442.patch
Requires:       sqlite-libs = %{version}-%{release}
Provides:       sqlite3

%description
This package contains most of the static files that comprise the
www.sqlite.org website including all of the SQL Syntax and the
C/C++ interface specs and other miscellaneous documentation.

%package devel
Summary:        sqlite3 link library & header files
Group:          Development/Libraries
# Requires:       %%{name} = %%{version}-%%{release}
%description    devel
The sqlite devel package include the needed library link and
header files for development.

%package libs
Summary:        sqlite3 library
Group:          Libraries

%description libs
The sqlite3 library.

%prep
%autosetup -p1 -n %{name}-autoconf-%{sourcever}

%build
%configure \
    CFLAGS="%{optflags}"                \
    CXXFLAGS="%{optflags}               \
    -DSQLITE_ENABLE_FTS3=1              \
    -DSQLITE_ENABLE_COLUMN_METADATA=1   \
    -DSQLITE_ENABLE_UNLOCK_NOTIFY=1     \
    -DSQLITE_SECURE_DELETE=1"           \
    --disable-static
make

%install
[ %{buildroot} != "/"] && rm -rf %{buildroot}/*
make DESTDIR=%{buildroot} install
install -D -m644 sqlite3.1 %{buildroot}/%{_mandir}/man1/sqlite3.1
find %{buildroot} -type f -name "*.la" -delete -print
rm -rf %{buildroot}/%{_infodir}
%{_fixperms} %{buildroot}/*

%check
make %{?_smp_mflags} check

%postun devel -p /sbin/ldconfig
%post libs -p /sbin/ldconfig
%postun libs -p /sbin/ldconfig

%files
%defattr(-,root,root)
%license tea/license.terms
%{_bindir}/*
%{_mandir}/man1/*

%files devel
%defattr(-,root,root)
%{_libdir}/libsqlite3.so
%{_libdir}/libsqlite3.so.0
%{_libdir}/pkgconfig/*
%{_includedir}/*

%files libs
%defattr(-,root,root)
%{_libdir}/libsqlite3.so.0.8.6

%changelog
* Sat Jan 02 2027 Kanishk Bansal <kanbansal@microsoft.com> - 3.44.0-7
- Patch for CVE-2026-161338, CVE-2026-161339, CVE-2026-162305, CVE-2026-162306, CVE-2026-162307, CVE-2026-162672, CVE-2026-162442

* Thu Dec 17 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.44.0-6
- Patch for CVE-2026-152923, CVE-2026-154741, CVE-2026-154740, CVE-2026-154739, CVE-2026-145577, CVE-2026-156334, CVE-2026-159504, CVE-2026-159502, CVE-2026-159459, CVE-2026-159458, CVE-2026-159455, CVE-2026-159454, CVE-2026-159453, CVE-2026-159452, CVE-2026-159451, CVE-2026-159448, CVE-2026-159447, CVE-2026-159445,
  CVE-2026-156333, CVE-2026-156330, CVE-2026-156329, CVE-2026-156328, CVE-2026-145576, CVE-2026-156335

* Mon Nov 02 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.44.0-5
- Patch for CVE-2026-119591, CVE-2026-119378, CVE-2026-119377, CVE-2026-119376, CVE-2026-119375, CVE-2026-119374, CVE-2026-119373, CVE-2026-119372, CVE-2026-119371

* Thu Jun 11 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.44.0-4
- Patch for CVE-2026-11822

* Fri Apr 17 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.44.0-3
- Patch for CVE-2025-70873

* Thu Jul 24 2025 Madhur Aggarwal <madaggarwal@microsoft.com> - 3.44.0-2
- Patch CVE-2025-6965
- remove unused patch file from SPEC folder.

* Fri Nov 10 2023 Andrew Phelps <anphel@microsoft.com> - 3.44.0-1
- Upgrade to version 3.44.0

* Tue Dec 13 2022 Daniel McIlvaney <damcilva@microsoft.com> - 3.39.2-2
- Address CVE-2022-46908

* Tue Aug 16 2022 Muhammad Falak <mwani@microsoft.com> - 3.39.2-1
- Bump version to address CVE-2022-35737

* Wed Apr 20 2022 Chris Co <chrco@microsoft.com> - 3.36.0-3
- Address CVE-2021-36690

* Tue Feb 08 2022 Thomas Crain <thcrain@microsoft.com> - 3.36.0-2
- Remove manual pkgconfig(*) provides in toolchain specs

* Wed Jan 26 2022 Neha Agarwal <nehaagarwal@microsoft.com> - 3.36.0-1
- Update to version 3.36.0.

* Thu Dec 16 2021 Pawel Winogrodzki <pawelwi@microsoft.com> - 3.34.1-2
- Removing the explicit %%clean stage.
- License verified.

* Tue Apr 20 2021 Thomas Crain <thcrain@microsoft.com> - 3.34.1-1
- Update to 3.34.1 to fix CVE-2021-20227
- Remove Obsoletes tags

* Thu Oct 22 2020 Ruying Chen <v-ruyche@microsoft.com> - 3.32.3-2
- Nopatch CVE-2015-3717. Applies to versions shipped in iOS and OS X.

* Tue Jul 07 2020 Joe Schmitt <joschmit@microsoft.com> - 3.32.3-1
- Update to version 3.32.3 to fix CVE-2020-15358.
- Update URL to use https.

* Thu May 28 2020 Andrew Phelps <anphel@microsoft.com> - 3.32.1-1
- Update to version 3.32.1 to fix CVEs.

* Sat May 09 2020 Nick Samson <nisamson@microsoft.com> - 3.26.0-5
- Added %%license line automatically

* Tue Apr 21 2020 Nicolas Ontiveros <niontive@microsoft.com> - 3.26.0-4
- Fix CVE-2019-8457.
- Remove sha1 macro.

* Wed Jan 22 2020 Pawel Winogrodzki <pawelwi@microsoft.com> - 3.26.0-3
- Adding 'ldconfig' call in 'sqlite-devel' %postun.

* Tue Sep 03 2019 Mateusz Malisz <mamalisz@microsoft.com> - 3.26.0-2
- Initial CBL-Mariner import from Photon (license: Apache2).

* Sun Feb 3 2019 Michelle Wang <michellew@vmware.com> - 3.26.0-1
- Upgrade to 3.26.0 for a critical Vulnerability named 'Magallan'.

* Fri Sep 21 2018 Srinidhi Rao <srinidhir@vmware.com> - 3.25.1-1
- Upgrade to version 3.25.1

* Tue Feb 20 2018 Xiaolin Li <xiaolinl@vmware.com> - 3.22.0-1
- Upgrade to version 3.22.0

* Fri Nov 10 2017 Xiaolin Li <xiaolinl@vmware.com> - 3.21.0-1
- Upgrade to version 3.21.0

* Fri Jul 14 2017 Dheeraj Shetty <dheerajs@vmware.com> - 3.19.3-1
- Upgrading to version 3.19.0 and adding patch for CVE-2017-10989

* Thu Jun 29 2017 Divya Thaluru <dthaluru@vmware.com> - 3.18.0-2
- Added obseletes for deprecated sqlite-autoconf package

* Fri Apr 7 2017 Alexey Makhalov <amakhalov@vmware.com> - 3.18.0-1
- Version update
- Package rename: sqlite-autoconf -> sqlite

* Wed Nov 16 2016 Alexey Makhalov <amakhalov@vmware.com> - 3.11.0-4
- Added -devel and -libs subpackages

* Tue Oct 04 2016 ChangLee <changlee@vmware.com> - 3.11.0-3
- Modified %check

* Tue May 24 2016 Priyesh Padmavilasom <ppadmavilasom@vmware.com> - 3.11.0-2
- GA - Bump release of all rpms

* Tue Feb 23 2016 Xiaolin Li <xiaolinl@vmware.com> - 3.11.0-1
- Updated to version 3.11.0

* Wed Feb 03 2016 Anish Swaminathan <anishs@vmware.com> - 3.8.3.1-2
- Fix versioning

* Tue Oct 7 2014 Divya Thaluru <dthaluru@vmware.com> - 3080301-1
- Initial build. First version
