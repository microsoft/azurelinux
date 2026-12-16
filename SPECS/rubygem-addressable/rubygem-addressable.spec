%global debug_package %{nil}
%global gem_name addressable
Summary:        an alternative implementation to the URI implementation that is part of Ruby's standard library
Name:           rubygem-%{gem_name}
Version:        2.10.0
Release:        1%{?dist}
License:        Apache 2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Development/Languages
URL:            https://github.com/sporkmonger/addressable
Source0:        https://github.com/sporkmonger/addressable/archive/refs/tags/addressable-%{version}.tar.gz#/%{gem_name}-%{gem_name}-%{version}.tar.gz
BuildRequires:  ruby
Requires:       rubygem-public_suffix < 6.0
Provides:       rubygem(%{gem_name}) = %{version}-%{release}

%description
Addressable is an alternative implementation to the URI implementation that is
part of Ruby's standard library. It offers heuristic parsing, and additionally 
provides extensive support for IRIs and URI templates.

%prep
%setup -q -n %{gem_name}-%{gem_name}-%{version}

%build
gem build %{gem_name}

%install
gem install -V --local --force --install-dir %{buildroot}/%{gemdir} %{gem_name}-%{version}.gem

%files
%defattr(-,root,root,-)
%license %{gemdir}/gems/%{gem_name}-%{version}/LICENSE.txt
%{gemdir}

%changelog
* Fri Dec 04 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.10.0-1
- Auto-upgrade to 2.10.0 - for CVE-2026-141524, CVE-2026-141529, CVE-2026-141530, CVE-2026-141531, CVE-2026-141532, CVE-2026-141535, CVE-2026-141536, CVE-2026-141537, CVE-2026-141538, CVE-2026-141539

* Sat Nov 14 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.9.2-1
- Auto-upgrade to 2.9.2 - for CVE-2026-126351

* Fri Apr 10 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.9.0-1
- Auto-upgrade to 2.9.0 - for CVE-2026-35611

* Wed Apr 17 2024 Andrew Phelps <anphel@microsoft.com> - 2.8.5-2
- Update runtime rubygem required version

* Thu Nov 02 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.8.5-1
- Auto-upgrade to 2.8.5 - Azure Linux 3.0 - package upgrades

* Wed Jun 22 2022 Neha Agarwal <nehaagarwal@microsoft.com> - 2.8.0-2
- Build from .tar.gz source.

* Thu Aug 04 2021 Nicolas Guibourge <nicolasg@microsoft.com> - 2.8.0-1
- Move to 2.8.0 to fix CVE-2021-32740

* Mon Jan 04 2021 Henry Li <lihl@microsoft.com> - 2.7.0-1
- License verified
- Original version for CBL-Mariner
