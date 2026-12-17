Vendor:         Microsoft Corporation
Distribution:   Azure Linux

Name: catatonit
Version: 0.1.7
Release: 30%{?dist}
Summary: A signal-forwarding process manager for containers
License: GPLv3+
URL: https://github.com/openSUSE/catatonit
Source0: %{url}/archive/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires: autoconf
BuildRequires: automake
BuildRequires: file
BuildRequires: gcc
BuildRequires: git
BuildRequires: glibc-static >= 2.38-22%{?dist}
BuildRequires: libtool
BuildRequires: make

Provides: podman-%{name} = %{version}-%{release}

%description
Catatonit is a /sbin/init program for use within containers. It
forwards (almost) all signals to the spawned child, tears down
the container when the spawned child exits, and otherwise
cleans up other exited processes (zombies).

This is a reimplementation of other container init programs (such as
"tini" or "dumb-init"), but uses modern Linux facilities (such as
signalfd(2)) and has no additional features.

%prep
%autosetup -Sgit
sed -i '$d' configure.ac

%build
autoreconf -fi
%configure
%{__make} %{?_smp_mflags}

# Make sure we *always* build a static binary. Otherwise we'll break containers
# that don't have the necessary shared libs.
file ./%{name} | grep 'statically linked'
if [ $? != 0 ]; then
   echo "ERROR: %{name} binary must be statically linked!"
   exit 1
fi

%install
install -dp %{buildroot}%{_libexecdir}/%{name}
install -p %{name} %{buildroot}%{_libexecdir}/%{name}
install -dp %{buildroot}%{_libexecdir}/podman
ln -s %{_libexecdir}/%{name}/%{name} %{buildroot}%{_libexecdir}/podman/%{name}

%files
%license COPYING
%doc README.md
%dir %{_libexecdir}/%{name}
%{_libexecdir}/%{name}/%{name}
%dir %{_libexecdir}/podman
%{_libexecdir}/podman/%{name}

%changelog
* Thu Dec 17 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.1.7-30
- Bump to rebuild with updated glibc

* Wed Aug 12 2026 Kshitiz Godara <kgodara@microsoft.com> - 0.1.7-29
- Bump to rebuild with updated glibc

* Thu May 07 2026 Aditya Singh <v-aditysing@microsoft.com> - 0.1.7-28
- Bump to rebuild with updated glibc

* Wed Mar 25 2026 Aditya Singh <v-aditysing@microsoft.com> - 0.1.7-27
- Bump to rebuild with updated glibc

* Thu Jan 22 2026 Kanishk Bansal <kanbansal@microsoft.com> - 0.1.7-26
- Bump to rebuild with updated glibc

* Mon Jan 19 2026 Kanishk Bansal <kanbansal@microsoft.com> - 0.1.7-25
- Bump to rebuild with updated glibc

* Mon Nov 10 2025 Andrew Phelps <anphel@microsoft.com> - 0.1.7-24
- Bump to rebuild with updated glibc

* Thu Oct 23 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.1.7-23
- Bump to rebuild with updated glibc

* Wed Oct 08 2025 Andrew Phelps <anphel@microsoft.com> - 0.1.7-22
- Bump to rebuild with updated glibc

* Thu Aug 28 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.1.7-21
- Bump to rebuild with updated glibc

* Mon Aug 25 2025 Andrew Phelps <anphel@microsoft.com> - 0.1.7-20
- Bump to rebuild with updated glibc

* Thu May 22 2025 Kanishk Bansal <kanbansal@microsoft.com> - 0.1.7-19
- Bump to rebuild with updated glibc

* Mon May 12 2025 Andrew Phelps <anphel@microsoft.com> - 0.1.7-18
- Bump to rebuild with updated glibc

* Tue Feb 25 2025 Chris Co <chrco@microsoft.com> - 0.1.7-17
- Bump to rebuild with updated glibc

* Mon Aug 26 2024 Rachel Menge <rachelmenge@microsoft.com> - 0.1.7-16
- Update to build dep latest glibc-static version

* Wed Aug 21 2024 Chris Co <chrco@microsoft.com> - 0.1.7-15
- Bump to rebuild with updated glibc

* Wed May 22 2024 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 0.1.7-14
- update to build dep latest glibc-static version

* Mon May 13 2024 Chris Co <chrco@microsoft.com> - 0.1.7-13
- Update to build dep latest glibc-static version

* Mon Mar 11 2024 Dan Streetman <ddstreet@microsoft.com> - 0.1.7-12
- update to build dep latest glibc-static version

* Tue Feb 27 2024 Dan Streetman <ddstreet@microsoft.com> - 0.1.7-11
- updated glibc-static buildrequires release

* Tue Nov 07 2023 Andrew Phelps <anphel@microsoft.com> - 0.1.7-10
- Bump release to rebuild against glibc 2.38-1

* Wed Oct 04 2023 Minghe Ren <mingheren@microsoft.com> - 0.1.7-9
- Bump release to rebuild against glibc 2.35-6

* Tue Oct 03 2023 Mandeep Plaha <mandeepplaha@microsoft.com> - 0.1.7-8
- Bump release to rebuild against glibc 2.35-5

* Wed Jul 05 2023 Andrew Phelps <anphel@microsoft.com> - 0.1.7-7
- Bump release to rebuild against glibc 2.35-4

* Tue Sep 13 2022 Andy Caldwell <andycaldwell@microsoft.com> - 0.1.7-6
- Rebuilt for glibc-static 2.35-3

* Fri Mar 18 2022 Pawel Winogrodzki <pawelwi@microsoft.com> - 0.1.7-1
- Updating to 0.1.7 using Fedora 35 spec (license: MIT) for guidance.
- License verified.

* Fri Oct 15 2021 Pawel Winogrodzki <pawelwi@microsoft.com> - 0.1.5-4
- Initial CBL-Mariner import from Fedora 32 (license: MIT).

* Mon Sep 14 2020 Lokesh Mandvekar <lsm5@fedoraproject.org> - 0.1.5-3
- bump release - bot messed up earlier

* Wed Sep  2 2020 RH Container Bot <rhcontainerbot@fedoraproject.org> - 0.1.5-1
- autobuilt v0.1.5

* Wed Apr 29 2020 Lokesh Mandvekar <lsm5@fedoraproject.org> - 0.1.5-2
- complain if not statically linked, patch from Jindrich Novy <jnovy@redhat.com>

* Wed Apr 29 2020 Lokesh Mandvekar <lsm5@fedoraproject.org> - 0.1.5-1
- bump to v0.1.5
- static binary to not break containers that don't have necessary shared libs

* Wed Feb 19 2020 Lokesh Mandvekar <lsm5@fedoraproject.org> - 0.1.4-1
- first build for review
- source copied from openSUSE @ https://build.opensuse.org/package/show/openSUSE:Factory/catatonit
