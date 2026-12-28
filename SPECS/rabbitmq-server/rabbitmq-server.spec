%define  debug_package %{nil}
Summary:        rabbitmq-server
Name:           rabbitmq-server
Version:        3.13.7
Release:        14%{?dist}
License:        Apache-2.0 and MPL 2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Development/Languages
URL:            https://rabbitmq.com
Source0:        https://github.com/rabbitmq/%{name}/releases/download/v%{version}/%{name}-%{version}.tar.xz
Patch0:			CVE-2025-30219.patch
Patch1:			CVE-2025-50200.patch
Patch2:			CVE-2026-8466.patch
Patch3:			CVE-2026-43968.patch
Patch4:			CVE-2026-7790.patch
Patch5:			CVE-2026-43973.patch
Patch6:			CVE-2026-57211.patch
Patch7:			CVE-2026-57212.patch
Patch8:			CVE-2026-57213.patch
Patch9:			CVE-2026-57214.patch
Patch10:		CVE-2026-57215.patch
Patch11:		CVE-2026-57217.patch
Patch12:		CVE-2026-57218.patch
Patch13:		CVE-2026-57219.patch
Patch14:		CVE-2026-57220.patch
Patch15:		CVE-2026-57221.patch
Patch16:		CVE-2026-57216.patch
Patch17:		CVE-2026-43966.patch
Patch18:		CVE-2026-44839.patch
Patch19:		CVE-2026-59248.patch
Patch20:		CVE-2026-65624.patch
Patch21:		CVE-2026-43971.patch
Patch22:		CVE-2026-43969.patch
Patch23:		CVE-2026-66071.patch
Patch24:		CVE-2026-67223.patch
Patch25:		CVE-2026-67224.patch
Patch26:		CVE-2026-67230.patch
Patch27:		CVE-2026-67231.patch
Patch28:		CVE-2026-67411.patch
Patch29:		CVE-2026-67412.patch
Patch30:		CVE-2026-67419.patch
Patch31:		CVE-2026-67420.patch
Patch32:		CVE-2026-67421.patch
Patch33:		CVE-2026-66067.patch
Patch34:		CVE-2026-66068.patch
Patch35:		CVE-2026-66070.patch
Patch36:		CVE-2026-66072.patch
Patch37:		CVE-2026-66074.patch
Patch38:		CVE-2026-66075.patch
Patch39:		CVE-2026-66079.patch
Patch40:		CVE-2026-67219.patch
Patch41:		CVE-2026-67221.patch
Patch42:		CVE-2026-67222.patch
Patch43:		CVE-2026-67225.patch
Patch44:		CVE-2026-67226.patch
Patch45:		CVE-2026-67228.patch
Patch46:		CVE-2026-67229.patch
Patch47:		CVE-2026-67232.patch
Patch48:		CVE-2026-67235.patch
Patch49:		CVE-2026-67239.patch
Patch50:		CVE-2026-67227.patch
Patch51:		CVE-2026-66073.patch
Patch52:		CVE-2026-67413.patch
Patch53:		CVE-2026-66076.patch
Patch54:		CVE-2026-67404.patch
Patch55:		CVE-2026-67409.patch
Patch56:		CVE-2026-67418.patch
Patch57:		CVE-2026-65631.patch
Patch58:		CVE-2026-65632.patch
Patch59:		CVE-2026-66077.patch
Patch60:		CVE-2026-67220.patch
Patch61:		CVE-2026-113431.patch
Patch62:		CVE-2026-144234.patch
Patch63:		CVE-2026-144235.patch
Patch64:		CVE-2026-144237.patch
Patch65:		CVE-2026-144239.patch
Patch66:		CVE-2026-144240.patch
Patch67:		CVE-2026-144247.patch
Patch68:		CVE-2026-144248.patch
Patch69:		CVE-2026-144249.patch
Patch70:		CVE-2026-144250.patch
Patch71:		CVE-2026-144251.patch
Patch72:		CVE-2026-144252.patch
Patch73:		CVE-2026-144253.patch
Patch74:		CVE-2026-144255.patch
Patch75:		CVE-2026-144254.patch
Patch76:		CVE-2026-144236.patch
Patch77:		CVE-2026-145663.patch
Patch78:		CVE-2026-136252.patch
Patch79:		CVE-2026-144238.patch
Patch80:		CVE-2026-144242.patch
Patch81:		CVE-2026-160623.patch
Patch82:		CVE-2026-160624.patch

BuildRequires:  elixir
BuildRequires:  erlang
BuildRequires:  glibc-lang
BuildRequires:  libxslt
BuildRequires:  python
BuildRequires:  python%{python3_pkgversion}-simplejson
BuildRequires:  rsync
BuildRequires:  unzip
BuildRequires:  xmlto
BuildRequires:  zip

Requires:       elixir
Requires:       erlang
Requires:       glibc-lang
Requires:       libxslt
Requires:       python
Requires:       python%{python3_pkgversion}-simplejson
Requires:       rsync
Requires:       unzip
Requires:       xmlto
Requires:       zip

%description
RabbitMQ is a reliable and mature messaging and streaming broker, which is easy to deploy on cloud environments, on-premises, and on your local machine.

%prep
%autosetup -p1

%build
export LANG="en_US.UTF-8"
# Running with -j1 to solve a race condition during build with a patch added to erlang to resolve
# an arm64 build error related to heap allocation
%make_build -j1

%install
export LANG="en_US.UTF-8"
# Install rabbitmq-server
%make_install PREFIX=%{_prefix} RMQ_ROOTDIR=%{_prefix}/lib/rabbitmq

install -p -D -m 0755 ./scripts/rabbitmq-script-wrapper %{_sbindir}/rabbitmqctl
install -p -D -m 0755 ./scripts/rabbitmq-script-wrapper %{_sbindir}/rabbitmq-server
install -p -D -m 0755 ./scripts/rabbitmq-script-wrapper %{_sbindir}/rabbitmq-plugins
install -p -D -m 0755 ./scripts/rabbitmq-script-wrapper %{_sbindir}/rabbitmq-diagnostics

# Make necessary symlinks
mkdir -p %{_prefix}/lib/rabbitmq/bin
for app in rabbitmq-defaults rabbitmq-env rabbitmq-plugins rabbitmq-diagnostics rabbitmq-server rabbitmqctl ; do
	ln -s %{_prefix}/lib/rabbitmq/lib/rabbitmq_server-%{version}/sbin/${app} %{_prefix}/lib/rabbitmq/bin/${app}
done

%files
%license LICENSE LICENSE-*
%{_libdir}/rabbitmq/lib/rabbitmq_server-%{version}/*

%changelog
* Mon Dec 21 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-14
- Patch for CVE-2026-136252, CVE-2026-160624, CVE-2026-160623, CVE-2026-144242, CVE-2026-144238

* Fri Dec 04 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-13
- Patch for CVE-2026-144255, CVE-2026-144253, CVE-2026-144252, CVE-2026-144251, CVE-2026-144250, CVE-2026-144249,
  CVE-2026-144248, CVE-2026-144247, CVE-2026-144240, CVE-2026-144239, CVE-2026-144237, CVE-2026-144235,
  CVE-2026-144234, CVE-2026-144254, CVE-2026-144236, CVE-2026-145663

* Mon Nov 02 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-12
- Patch for CVE-2026-66077, CVE-2026-65632, CVE-2026-65631, CVE-2026-67220, CVE-2026-113431

* Tue Oct 20 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-11
- Patch for CVE-2026-67418, CVE-2026-67409, CVE-2026-67404, CVE-2026-66076

* Fri Oct 02 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-10
- Patch for CVE-2026-67421, CVE-2026-67420, CVE-2026-67419, CVE-2026-67412, CVE-2026-67411, CVE-2026-67231, CVE-2026-67227,
  CVE-2026-67230, CVE-2026-67224, CVE-2026-67223, CVE-2026-66071, CVE-2026-43969, CVE-2026-67239, CVE-2026-67235,
  CVE-2026-67232, CVE-2026-67229, CVE-2026-67228, CVE-2026-67226, CVE-2026-67225, CVE-2026-67222,
  CVE-2026-67221, CVE-2026-67219, CVE-2026-66079, CVE-2026-66075, CVE-2026-66074, CVE-2026-66072, CVE-2026-66070,
  CVE-2026-66068, CVE-2026-66067, CVE-2026-66073, CVE-2026-67413, CVE-2026-67233

* Fri Jul 31 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-9
- Patch for CVE-2026-65624, CVE-2026-59248, CVE-2026-43971

* Thu Jul 23 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-8
- Patch for CVE-2026-43966, CVE-2026-44839

* Wed Jul 15 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-7
- Patch for CVE-2026-57221, CVE-2026-57220, CVE-2026-57219, CVE-2026-57218, CVE-2026-57217, CVE-2026-57215, CVE-2026-57214, CVE-2026-57213, CVE-2026-57212, CVE-2026-57211, CVE-2026-57216

* Wed Jun 17 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-6
- Patch for CVE-2026-43973

* Sat May 30 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-5
- Patch for CVE-2026-7790, CVE-2026-43968

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-4
- Patch for CVE-2026-8466

* Wed Oct 29 2025 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 3.13.7-3
- Patch for CVE-2025-50200

* Mon Mar 31 2025 Ankita Pareek <ankitapareek@microsoft.com> - 3.13.7-2
- Address CVE-2025-30219 with a patch

* Tue Sep 17 2024 Archana Choudhary <archana1@microsoft.com> - 3.13.7-1
- Upgrade rabbitmq-server to version 3.13.7
- deps/jose is updated to 1.11.10
- Fixes CVE-2023-50966

* Thu Mar 28 2024 Sam Meluch <sammeluch@microsoft.com> - 3.13.0-1
- Upgrade rabbitmq-server to version 3.13.0 for Azure Linux 3.0
- Remove now unused vendor tarballs

* Tue Mar 14 2023 Sam Meluch <sammeluch@microsoft.com> - 3.11.11-1
- Original version for CBL-Mariner
- License Verified
