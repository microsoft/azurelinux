Summary:        Nmap Network Mapper
Name:           nmap
Version:        7.95
Release:        8%{?dist}
License:        Nmap
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Applications/System
URL:            https://nmap.org/
Source0:        https://nmap.org/dist/%{name}-%{version}.tar.bz2
BuildRequires:  binutils
BuildRequires:  gcc
BuildRequires:  kernel-headers
BuildRequires:  libpcap-devel
BuildRequires:  libssh2-devel
BuildRequires:  lua-devel
BuildRequires:  make
BuildRequires:  openssl-devel
BuildRequires:  zlib-devel

Patch0:		remove_openssl_macro.patch
Patch1:		CVE-2024-8006.patch
Patch2:		CVE-2023-7256.patch
Patch3:		CVE-2025-11961.patch
Patch4:		CVE-2026-58058.patch
Patch5:		CVE-2026-72712.patch
Patch6:		CVE-2026-89157.patch
Patch7:		CVE-2026-89160.patch
Patch8:		CVE-2026-81405.patch
Patch9:		CVE-2026-81406.patch
Patch10:	CVE-2026-81407.patch
Patch11:	CVE-2026-81408.patch
Patch12:	CVE-2026-81409.patch
Patch13:	CVE-2026-81411.patch
Patch14:	CVE-2026-81413.patch
Patch15:	CVE-2026-81414.patch
Patch16:	CVE-2026-81415.patch
Patch17:	CVE-2026-81416.patch
Patch18:	CVE-2026-81417.patch
Patch19:	CVE-2026-81418.patch
Patch20:	CVE-2026-81419.patch
Patch21:	CVE-2026-137979.patch
Patch22:	CVE-2026-81410.patch
Patch23:	CVE-2026-81412.patch

%description
Nmap ("Network Mapper") is a free and open source utility for network discovery and security auditing.

%package ncat
Summary:        Nmap replacement for ncat
Provides:       nc

%description ncat
Nmap implementation of the ncat tool

%prep
%autosetup -p1

# Remove bundled copies of several libraries. Leave pcre since we dont have a static version.
rm -rf libpcap macosx mswin32 libssh2 libz

%build
# Remove zenmap as it's a GUI-based tool
%configure --without-zenmap
%make_build

%install
%make_install

rm -rf %{buildroot}%{_datadir}/ncat
ln -s ncat %{buildroot}%{_bindir}/nc

%files
%license LICENSE
%exclude %{_mandir}
%{_bindir}/ndiff
%{_bindir}/nmap
%{_bindir}/nping
%{_bindir}/uninstall_ndiff
%{_datadir}/nmap
%{python3_sitelib}/*

%files ncat
%license LICENSE
%{_bindir}/ncat
%{_bindir}/nc

%changelog
* Mon Nov 30 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 7.95-8
- Patch for CVE-2026-81412, CVE-2026-81410, CVE-2026-137979

* Thu Nov 26 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 7.95-7
- Patch for CVE-2026-81419, CVE-2026-81418, CVE-2026-81417, CVE-2026-81416, CVE-2026-81415,
  CVE-2026-81414, CVE-2026-81413, CVE-2026-81411, CVE-2026-81409, CVE-2026-81408, CVE-2026-81407,
  CVE-2026-81406, CVE-2026-81405

* Thu Sep 17 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 7.95-6
- Patch for CVE-2026-89160, CVE-2026-89157

* Wed Aug 12 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 7.95-5
- Patch for CVE-2026-72712

* Tue Jun 30 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 7.95-4
- Patch for CVE-2026-58058

* Mon Jan 05 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 7.95-3
- Patch for CVE-2025-11961

* Mon Nov 18 2024 Kavya Sree Kaitepalli <kkaitepalli@microsoft.com> - 7.95-2
- Backport to fix CVE-2024-8006
- Fix CVE-2023-7256.patch

* Fri Jul 05 2024 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 7.95-1
- Auto-upgrade to 7.95 to fix CVE-2022-33099

* Mon Jan 29 2024 Mitch Zhu <mitchzhu@microsoft.com> - 7.94-1
- Upgrading to latest version for 3.0 release.
- Remove zenmap as it's a GUI-based tool.

* Mon Apr 17 2023 Saul Paredes <saulparedes@microsoft.com> - 7.93-1
- Upgrading to latest version to fix CVE-2018-25032

* Wed Feb 16 2022 Max Brodeur-Urbas <maxbr@microsoft.com> - 7.92-1
- Upgrading to latest version.

* Tue Aug 10 2021 Jon Slobodzian <joslobo@microsoft.com> 7.90-3
- Bumped version for merge.

* Mon May 17 2021 Suresh Babu Chalamalasetty <schalam@microsoft.com> 7.90-2 (merge from 1.0 branch)
- nmap-unix_crash.patch fix for crash with unix sockets.

* Mon May 03 2021 Thomas Crain <thcrain@microsoft.com> - 7.90-2
- Remove zenmap/ndiff from configuration 

* Tue Feb 02 2021 Henry Beberman <henry.beberman@microsoft.com> - 7.90-1
- Add nmap spec
- License verified
- Original version for CBL-Mariner
