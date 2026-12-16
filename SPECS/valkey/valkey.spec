Summary:        advanced key-value store
Name:           valkey
Version:        8.0.14
Release:        1%{?dist}
License:        BSD
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Applications/Databases
URL:            https://valkey.io/
Source0:        https://github.com/valkey-io/valkey/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz
Patch0:         disable-mem-defrag-tests.patch

BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  openssl-devel
BuildRequires:  systemd
BuildRequires:  tcl
BuildRequires:  tcl-devel
BuildRequires:  which
Requires:       systemd
Requires(pre):  %{_sbindir}/groupadd
Requires(pre):  %{_sbindir}/useradd

%description
A flexible distributed key-value datastore that supports both caching and beyond caching workloads.

%prep
%autosetup -p1

%build
make BUILD_TLS=yes %{?_smp_mflags}

%install
install -vdm 755 %{buildroot}
make PREFIX=%{buildroot}%{_prefix} install
install -D -m 0640 %{name}.conf %{buildroot}%{_sysconfdir}/%{name}.conf
mkdir -p %{buildroot}%{_sharedstatedir}/valkey
mkdir -p %{buildroot}%{_var}/log
mkdir -p %{buildroot}%{_var}/opt/%{name}/log
ln -sfv %{_var}/opt/%{name}/log %{buildroot}%{_var}/log/%{name}
mkdir -p %{buildroot}/usr/lib/systemd/system
cat << EOF >>  %{buildroot}/usr/lib/systemd/system/valkey.service
[Unit]
Description=Valkey in-memory key-value datastore
After=network.target

[Service]
ExecStart=%{_bindir}/valkey-server %{_sysconfdir}/valkey.conf --daemonize no
ExecStop=%{_bindir}/valkey-cli shutdown
User=valkey
Group=valkey

[Install]
WantedBy=multi-user.target
EOF

%check
make check

%pre
getent group %{name} &> /dev/null || \
groupadd -r %{name} &> /dev/null
getent passwd %{name} &> /dev/null || \
useradd -r -g %{name} -d %{_sharedstatedir}/valkey -s /sbin/nologin \
-c 'Valkey Datastore Server' %{name} &> /dev/null
exit 0

%post
/sbin/ldconfig
%systemd_post  valkey.service

%postun
/sbin/ldconfig
%systemd_postun_with_restart valkey.service

%files
%defattr(-,root,root)
%license COPYING
%dir %attr(0750, valkey, valkey) %{_sharedstatedir}/valkey
%dir %attr(0750, valkey, valkey) %{_var}/opt/%{name}/log
%attr(0750, valkey, valkey) %{_var}/log/%{name}
%{_bindir}/*
%{_libdir}/systemd/*
%config(noreplace) %attr(0640, %{name}, %{name}) %{_sysconfdir}/valkey.conf

%changelog
* Wed Dec 09 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.14-1
- Auto-upgrade to 8.0.14 - for CVE-2026-125939, CVE-2026-125944, CVE-2026-125945

* Thu Nov 19 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.13-1
- Auto-upgrade to 8.0.13 - for CVE-2026-130822

* Tue Oct 27 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.12-1
- Auto-upgrade to 8.0.12 - for GHSA-f4q9-j22m-xqq9

* Tue Sep 01 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.11-1
- Auto-upgrade to 8.0.11 - for GHSA-jcj7-v34w-v9vv

* Wed Jul 22 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.10-1
- Auto-upgrade to 8.0.10 - for CVE-2026-56684 CVE-2026-63639

* Wed May 06 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.9-1
- Auto-upgrade to 8.0.9 - for CVE-2026-23479, CVE-2026-25243, CVE-2026-23631

* Wed Feb 25 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.7-1
- Auto-upgrade to 8.0.7 - for CVE-2026-21863, CVE-2025-67733

* Wed Oct 08 2025 Kanishk Bansal <kanbansal@microsoft.com> - 8.0.6-1
- Upgrade to 8.0.6 for CVE-2025-49844 CVE-2025-46817 CVE-2025-46818 CVE-2025-46819
- Remove older patches of CVE-2025-27151  CVE-2025-49112

* Tue Jul 22 2025 Kevin Lockwood <v-klockwood@microsoft.com> - 8.0.4-1
- Upgrade to 8.0.4 to fix CVE-2025-32023, CVE-2025-48367

* Wed Jun 18 2025 Sumit Jena <v-sumitjena@microsoft.com> - 8.0.3-3
- Fix CVE-2025-27151

* Thu Jun 12 2025 Sumit Jena <v-sumitjena@microsoft.com> - 8.0.3-2
- Fix CVE-2025-49112

* Mon Apr 28 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.3-1
- Auto-upgrade to 8.0.3 - for CVE-2025-21605

* Mon Jan 13 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 8.0.2-1
- Auto-upgrade to 8.0.2 - Upgrade valkey to fix CVE-2024-51741 and CVE-2024-46981

* Mon Nov 04 2024 Sean Dougherty <sdougherty@microsoft.com> - 8.0.1-1
- Version bump to address CVE-2024-31449 CVE-2024-31228 and CVE-2024-31227.

* Tue Oct 29 2024 Rohit Rawat <rohitrawat@microsoft.com> - 8.0.0-2
- Add patch to remove flaky mem defrag test.

* Mon Sep 30 2024 Rohit Rawat <rohitrawat@microsoft.com> - 8.0.0-1
- Original version for CBL-Mariner.
- License Verified.
