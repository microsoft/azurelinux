Summary: External DNF5 publication-time snapshot filter
Name: dnf5-plugin-repo-snapshot
Version: 0.2.0
Release: %autorelease
License: MIT
URL: https://github.com/microsoft/dnf5-plugin-repo-snapshot
Source0: %{url}/releases/download/v%{version}/%{name}-%{version}.tar.gz

BuildRequires: cmake
BuildRequires: gcc-c++
BuildRequires: pkgconfig(libdnf5)
BuildRequires: libdnf5(package-filetime)
Requires: dnf5%{?_isa} >= 5.2.18.0
Requires: libdnf5%{?_isa} >= 5.2.18.0
Requires: libdnf5(package-filetime)%{?_isa}

%description
An opt-in libdnf5 plugin which excludes available RPMs published
after a selected timestamp. Configure the cutoff and repository exemptions
through native DNF variables or the plugin configuration.

%prep
%autosetup

%build
%cmake -DCMAKE_INSTALL_SYSCONFDIR=%{_sysconfdir}
%cmake_build

%check
%ctest

%install
%cmake_install

%files
%license LICENSE
%doc README.md
%{_libdir}/libdnf5/plugins/repo_snapshot.so
%config(noreplace) %{_sysconfdir}/dnf/libdnf5-plugins/repo_snapshot.conf

%changelog
%autochangelog
