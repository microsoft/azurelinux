Summary:        Define and run multi-container applications with Docker
Name:           docker-compose
Version:        2.27.0
Release:        20%{?dist}
License:        ASL 2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Tools/Container
URL:            https://github.com/docker/compose
Source0:        https://github.com/docker/compose/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Leverage the `generate_source_tarball.sh` to create the vendor sources
# Vendor archive revisions must be bumped for CVE updates to avoid overwriting existing blobs.
# Generate with Go >= 1.26; the archive contains unpatched modules and %prep applies the patches.
Source1:        %{name}-%{version}-govendor-v3.tar.gz
Patch0:         CVE-2024-10846.patch
Patch1:         CVE-2025-11065.patch
Patch2:         CVE-2026-39882.patch
Patch3:         CVE-2026-35469.patch
Patch4:         CVE-2026-37236.patch
Patch5:         CVE-2026-56855.patch
Patch6:         CVE-2026-78662.patch
Patch7:         CVE-2026-84304.patch
Patch8:         CVE-2026-61801.patch
Patch9:         CVE-2026-78659.patch
Patch10:        CVE-2026-78660.patch
Patch11:        CVE-2026-78669.patch
Patch12:        CVE-2026-81870.patch
Patch13:        CVE-2026-92543.patch
Patch14:        CVE-2026-97032.patch
Patch15:        CVE-2026-116591.patch
Patch16:        CVE-2026-78661.patch
Patch17:        CVE-2026-97045.patch
Patch18:        CVE-2026-121520.patch
Patch19:        CVE-2026-97044.patch
Patch20:        CVE-2026-97047.patch
Patch21:        CVE-2026-128085.patch

BuildRequires:  golang >= 1.26
Requires:       docker-cli
Obsoletes:      moby-compose < %{version}-%{release}
Provides:       moby-compose = %{version}-%{release}


%description
Compose is a tool for defining and running multi-container Docker applications.
With Compose, you use a YAML file to configure your application’s services.
Then, with a single command, you create and start all the services from your
configuration.

%prep
%autosetup -p1 -n compose-%{version} -a 1

%build
go build \
	   -mod=vendor \
	   -trimpath \
	   -tags e2e \
	   -ldflags "-w -X github.com/docker/compose/v2/internal.Version=%{version}" \
	   -o ./bin/build/docker-compose ./cmd

%install
mkdir -p "%{buildroot}/%{_libexecdir}/docker/cli-plugins"
install -D -m0755 bin/build/docker-compose %{buildroot}/%{_libexecdir}/docker/cli-plugins

%files
%license LICENSE
%{_libexecdir}/docker/cli-plugins/docker-compose

%changelog
* Wed Dec 16 2026 Durga Jagadeesh Palli <v-dpalli@microsoft.com> - 2.27.0-20
- Upgrade OpenTelemetry modules to 1.47.0 for CVE-2026-128085 and CVE-2026-128086
- Regenerate vendored sources and require Go 1.26
- Preserve exporter backports and remove superseded SDK hunks from CVE-2026-81870

* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-19
- Patch for CVE-2026-97047, CVE-2026-97044

* Wed Nov 11 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-18
- Patch for CVE-2026-121520

* Tue Nov 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-17
- Patch for CVE-2026-97045, CVE-2026-78661, CVE-2026-116591

* Mon Oct 12 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-16


* Tue Nov 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-17
- Patch for CVE-2026-97045, CVE-2026-78661, CVE-2026-116591

* Mon Oct 12 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-16
- Patch for CVE-2026-97032, CVE-2026-92543, CVE-2026-81870, CVE-2026-78669, CVE-2026-78660, CVE-2026-78659, CVE-2026-61801

* Fri Sep 18 2026 Swapnil Sahu <v-swapsahu@microsoft.com> - 2.27.0-15
- Patch for CVE-2026-84304 and CVE-2026-84445
- Upgrade vendored google.golang.org/grpc to v1.83.2
- Removed patches for CVE-2024-45337, CVE-2024-45338, CVE-2025-22869, CVE-2025-22872, CVE-2025-47911, CVE-2025-47913, CVE-2025-58190, CVE-2026-25680, CVE-2026-25681, CVE-2026-27136, CVE-2026-39821, CVE-2026-39827, CVE-2026-39829, CVE-2026-39830, CVE-2026-39832, CVE-2026-39834, CVE-2026-39835, CVE-2026-42502, CVE-2026-42506, CVE-2026-46597, CVE-2026-46598, CVE-2026-56852

* Tue Sep 08 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-14
- Patch for CVE-2026-78662, CVE-2026-56855, CVE-2026-37236

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-13
- Patch for CVE-2026-56852

* Mon Jun 01 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-12
- Patch for CVE-2026-46598, CVE-2026-42502, CVE-2026-39835, CVE-2026-39827, CVE-2026-25681, CVE-2026-25680

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-11
- Patch for CVE-2026-46597, CVE-2026-42506, CVE-2026-39834, CVE-2026-39832, CVE-2026-39830, CVE-2026-39829, CVE-2026-39821, CVE-2026-27136

* Wed May 06 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-10
- Patch for CVE-2026-35469

* Mon Apr 20 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-9
- Patch for CVE-2026-39882

* Thu Feb 19 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-8
- Patch for CVE-2025-58190, CVE-2025-47911

* Tue Feb 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-7
- Patch for CVE-2025-11065

* Tue Nov 18 2025 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.27.0-6
- Patch for CVE-2025-47913

* Wed Apr 23 2025 Jyoti Kanase <v-jykanase@microsoft.com> - 2.27.0-5
- Patch CVE-2025-22872

* Mon Mar 03 2025 Kanishk Bansal <kanbansal@microsoft.com> - 2.27.0-4
- Fix CVE-2025-22869, CVE-2024-10846 with an upstream patch

* Thu Jan 09 2025 Rohit Rawat <rohitrawat@microsoft.com> - 2.27.0-3
- Add patch for CVE-2024-45338

* Wed Jan 08 2025 Muhammad Falak <mwani@microsoft.com> - 2.27.0-2
- Patch CVE-2024-45337

* Thu May 02 2024 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.27.0-1
- Auto-upgrade to 2.27.0 - address CVE-2024-23653

* Wed Mar 20 2024 Henry Beberman <henry.beberman@microsoft.com> - 2.24.6-2
- Correct license to ASL 2.0

* Mon Feb 26 2024 Henry Beberman <henry.beberman@microsoft.com> - 2.24.6-1
- Rename spec from moby-compose to docker-compose
- Bump version to 2.24.6

* Mon Oct 16 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.17.2-6
- Bump release to rebuild with go 1.20.10

* Tue Oct 10 2023 Dan Streetman <ddstreet@ieee.org> - 2.17.2-5
- Bump release to rebuild with updated version of Go.

* Mon Aug 07 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.17.2-4
- Bump release to rebuild with go 1.19.12

* Thu Jul 13 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.17.2-3
- Bump release to rebuild with go 1.19.11

* Thu Jun 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.17.2-2
- Bump release to rebuild with go 1.19.10

* Tue Mar 14 2023 Muhammad Falak R Wani <mwani@microsoft.com> - 2.17.2-1
- Original version for CBL-Mariner
- License Verified
