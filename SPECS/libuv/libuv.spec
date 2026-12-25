Summary:        Cross-platform asynchronous I/O
Name:           libuv
Version:        1.48.0
Release:        2%{?dist}
License:        MIT AND CC-BY
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Applications/System
URL:            https://libuv.org/
Source0:        https://dist.libuv.org/dist/v%{version}/%{name}-v%{version}.tar.gz
BuildRequires:  build-essential
BuildRequires:  coreutils
%if 0%{?with_check}
BuildRequires:  iproute
BuildRequires:  shadow-utils
BuildRequires:  sudo
BuildRequires:  util-linux
%endif

%description
libuv is a multi-platform support library with a focus on asynchronous I/O.
It was primarily developed for use by Node.js, but it's also used by Luvit, Julia, pyuv, and others.

%package devel
Summary:        %{name} development libraries
Group:          Development/Libraries
Requires:       %{name} = %{version}-%{release}

%description devel
%{summary}.

%package static
Summary:        %{name} static files
Group:          Development/Libraries

%description static
%{summary}.

%prep
%setup -q -n %{name}-v%{version}

%build
./autogen.sh
%configure
%make_build

%install
%make_install
find %{buildroot} -type f -name "*.la" -delete -print

%check
# The libuv test suite cannot be run as root
chmod g+w . -R
useradd test -G root -m
# skip known failing tests
sed -i '/tty/d' test/test-list.h
sed -i '/queue_foreach_delete/d' test/test-list.h

# Azure runners share their network namespace with a bonded NIC, which can
# transmit multicast without delivering it back locally. Isolate the tests.
unshare --net sh -c '
    set -e
    dns_backup=$(mktemp)
    cp /etc/resolv.conf "$dns_backup"
    restore_dns() {
        cp "$dns_backup" /etc/resolv.conf
        rm -f "$dns_backup"
    }
    trap restore_dns EXIT
    # These tests expect an invalid name to fail; localhost refuses DNS immediately.
    printf "nameserver 127.0.0.1\n" > /etc/resolv.conf
    ip link set lo up
    ip link add uvtest type dummy
    ip link set uvtest multicast on
    ip link set uvtest up
    ip -4 addr add 192.0.2.1/24 dev uvtest
    ip -6 addr add fe80::1/64 dev uvtest
    ip -4 route add 224.0.0.0/4 dev uvtest
    ip -4 route add default via 192.0.2.2 dev uvtest
    ip -6 route add ff02::/16 dev uvtest
    sudo -u test make -k check
'

%files
%doc AUTHORS
%doc CONTRIBUTING.md
%doc MAINTAINERS.md
%doc README.md
%doc SUPPORTED_PLATFORMS.md
%license LICENSE
%license LICENSE-docs
%{_libdir}/%{name}.so.*

%files devel
%{_includedir}/uv.h
%{_includedir}/uv/
%{_libdir}/pkgconfig/%{name}.pc
%{_libdir}/%{name}.so

%files static
%{_libdir}/%{name}.a

%changelog
* Thu Dec 24 2026 Kshitiz Godara <kgodara@microsoft.com> - 1.48.0-2
- Run all tests in an isolated network namespace with a multicast-capable dummy interface.

* Mon May 20 2024 Neha Agarwal <nehaagarwal@micrsoft.com> - 1.48.0-1
- Upgrade to version 1.48.0 to fix CVE-2024-24806

* Fri Oct 27 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 1.46.0-1
- Auto-upgrade to 1.46.0 - Azure Linux 3.0 - package upgrades

* Tue Jan 25 2022 Henry Li <lihl@microsoft.com> - 1.43.0-1
- Upgrade to version 1.43.0
- License Verified

* Fri Dec 04 2020 Andrew Phelps <anphel@microsoft.com> - 1.38.0-2
- Fix check tests.

* Wed May 27 2020 Daniel McIlvaney <damcilva@microsoft.com> - 1.38.0-1
- Original version for CBL-Mariner
