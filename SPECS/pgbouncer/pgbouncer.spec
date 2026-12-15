Summary:	Connection pooler for PostgreSQL.
Name:		pgbouncer
Version:	1.26.2
Release:	1%{?dist}
License:	ISC License
URL:		https://www.pgbouncer.org/
Source0:	https://%{name}.github.io/downloads/files/%{version}/%{name}-%{version}.tar.gz
Source1:        pgbouncer.service
Group:		Application/Databases.
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
BuildRequires:  libevent-devel
BuildRequires:  openssl-devel
BuildRequires:  systemd
BuildRequires:  pkg-config
Requires:		libevent
Requires:		openssl
Requires(pre):  /usr/sbin/useradd /usr/sbin/groupadd
Requires(postun):/usr/sbin/userdel /usr/sbin/groupdel
%description
Pgbouncer is a light-weight, robust connection pooler for PostgreSQL.

%prep
%setup
#Prevent the installation of manpages since it depends on the pandoc package
sed -i 's|dist_man_MANS = doc/pgbouncer.1 doc/pgbouncer.5|dist_man_MANS =|' Makefile


%build
%configure --datadir=%{_datadir}
make %{?_smp_mflags} V=1

%install
[ %{buildroot} != "/"] && rm -rf %{buildroot}/*
make DESTDIR=%{buildroot} install
install -vdm 744 %{buildroot}/var/log/pgbouncer
install -vdm 755 %{buildroot}/var/run/pgbouncer
install -p -d %{buildroot}%{_sysconfdir}/
install -p -d %{buildroot}%{_sysconfdir}/sysconfig
install -p -m 644 etc/pgbouncer.ini %{buildroot}%{_sysconfdir}/
mkdir -p %{buildroot}/etc/systemd/system/
install -m 0644 %{SOURCE1} %{buildroot}/etc/systemd/system/%{name}.service

%check
pushd test
make all
popd

%pre
if ! getent group %{name} >/dev/null; then
    /sbin/groupadd -r %{name}
fi
if ! getent passwd %{name} >/dev/null; then
    /sbin/useradd -g %{name} %{name}
fi

%post
if [ $1 -eq 1 ] ; then
    chown %{name}:%{name} /var/log/%{name}
    chown %{name}:%{name} /var/run/%{name}
fi

%postun
if [ $1 -eq 0 ] ; then
    if getent passwd %{name} >/dev/null; then
        /sbin/userdel %{name}
    fi
    if getent group %{name} >/dev/null; then
        /sbin/groupdel %{name}
    fi
    rm -rf /var/log/%{name}
    rm -rf /var/run/%{name}
fi

%files
%defattr(-,root,root,-)
%license COPYRIGHT
%{_bindir}/*
/etc/systemd/system/%{name}.service
%config(noreplace) %{_sysconfdir}/%{name}.ini
/usr/share/doc/pgbouncer/*

%changelog
* Tue Dec 15 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.26.2-1
- Auto-upgrade to 1.26.2 - for CVE-2026-145678,CVE-2025-2291,CVE-2026-145679,CVE-2026-145680,CVE-2026-145681,CVE-2026-145682,CVE-2026-145683,CVE-2026-145684,CVE-2026-145685,CVE-2026-6665,CVE-2026-145686,CVE-2026-145687

* Wed Oct 14 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.26.1-1
- Auto-upgrade to 1.26.1 - for CVE-2026-107350, CVE-2026-107349, CVE-2026-107348

* Wed Sep 23 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.26.0-1
- Auto-upgrade to 1.26.0 - for CVE-2026-19888, CVE-2026-6668, CVE-2026-6669

* Fri May 08 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.25.2-1
- Auto-upgrade to 1.25.2 - for CVE-2026-6664, CVE-2026-6665, CVE-2026-6666, CVE-2026-6667

* Thu Dec 04 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.25.1-1
- Auto-upgrade to 1.25.1 - for CVE-2025-12819

* Tue Apr 22 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.24.1-1
- Auto-upgrade to 1.24.1 - bump version to fix CVE-2025-2291

* Fri Oct 27 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.20.1-1
- Auto-upgrade to 1.20.1 - Azure Linux 3.0 - package upgrades

* Sun Nov 28 2021 Muhammad Falak <mwani@microsoft.com> - 1.16.1-1
- Bump version to fix CVE-2021-3935

* Sat May 09 2020 Nick Samson <nisamson@microsoft.com> - 1.11.0-2
- Added %%license line automatically

* Fri Mar 13 2020 Paul Monson <paulmon@microsoft.com> 1.11.0-1
- Update to version 1.11.0. License verified.

* Tue Sep 03 2019 Mateusz Malisz <mamalisz@microsoft.com> 1.9.0-2
- Initial CBL-Mariner import from Photon (license: Apache2).

* Fri Sep 21 2018 Dweep Advani <dadvani@vmware.com> 1.9.0-1
- Updated to version 1.9.0

* Mon Sep 18 2017 Alexey Makhalov <amakhalov@vmware.com> 1.7.2-7
- Remove shadow from requires and use explicit tools for post actions

* Mon Jul 24 2017 Dheeraj Shetty <dheerajs@vmware.com> 1.7.2-6
- Seperate the service file from the spec file

* Wed May 31 2017 Rongrong Qiu <rqiu@vmware.com> 1.7.2-5
- Add RuntimeDirectory and Type=forking

* Thu Apr 13 2017 Harish Udaiya Kumar <hudaiyakumar@vmware.com> 1.7.2-4
- Fixed the requires.

* Tue May 24 2016 Priyesh Padmavilasom <ppadmavilasom@vmware.com> 1.7.2-3
- GA - Bump release of all rpms

* Wed May 04 2016 Anish Swaminathan <anishs@vmware.com> 1.7.2-2
- Edit scriptlets.

* Thu Apr 28 2016 Kumar Kaushik <kaushikk@vmware.com> 1.7.2-1
- Initial Version.
