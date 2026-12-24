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
Patch0:         libuv-multicast-test-diagnostics.patch
BuildRequires:  build-essential
BuildRequires:  coreutils
%if 0%{?with_check}
BuildRequires:  iproute
BuildRequires:  shadow-utils
BuildRequires:  sudo
BuildRequires:  tcpdump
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
%patch -P 0 -p1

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

sudo -u test sh -c '
    echo "[multicast] runner kernel and network namespace"
    uname -sr
    readlink /proc/self/ns/net || echo "[multicast] network namespace unavailable"
    ip -br link || echo "[multicast] link listing unavailable"
    ip -br address || echo "[multicast] address listing unavailable"
    echo "[multicast] IPv4 route to 239.255.0.1"
    ip -4 route get 239.255.0.1 || echo "[multicast] IPv4 route lookup failed"
    echo "[multicast] IPv6 route to ff02::1"
    ip -6 route get ff02::1 || echo "[multicast] IPv6 route lookup failed"
    ip maddr show || echo "[multicast] baseline memberships unavailable"
' || echo "[multicast] runner network diagnostics failed"

(
    if capture_log=$(mktemp); then
        tcpdump -p -nn -l -s 96 -c 32 -i any \
            'udp dst port 9123 and (dst host 239.255.0.1 or dst host ff02::1)' \
            > "$capture_log" 2>&1 &
        capture_pid=$!
        finish_capture() {
            # The capture may already have exited (e.g. no CAP_NET_RAW).
            if jobs -pr | grep -qx "$capture_pid"; then
                kill -TERM "$capture_pid" 2>/dev/null || :
            fi
            wait "$capture_pid" || echo "[multicast] capture failed or stopped early"
            echo "[multicast] packet capture:"
            cat "$capture_log"
            rm -f "$capture_log"
        }
        trap finish_capture EXIT
    else
        echo "[multicast] could not create packet capture log"
    fi
    sudo -u test env UV_TEST_TIMEOUT_MULTIPLIER=4 make -k check
)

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
* Wed Oct 14 2026 Kshitiz Godara <kgodara@micrsoft.com> - 1.48.0-2
- Addressing ptest failure for libuv
- Log UDP multicast test progress, route selection, and packet capture in package checks.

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
