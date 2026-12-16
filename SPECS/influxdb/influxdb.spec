#
# spec file for package influxdb
#
# Copyright (c) 2021 SUSE LLC
#
# All modifications and additions to the file contributed by third parties
# remain the property of their copyright owners, unless otherwise agreed
# upon. The license for this file, and modifications and additions to the
# file, is the same license as for the pristine package itself (unless the
# license for the pristine package is not an Open Source License, in which
# case the license is the MIT License). An "Open Source License" is a
# license that conforms to the Open Source Definition (Version 1.9)
# published by the Open Source Initiative.

# Please submit bugfixes or comments via https://bugs.opensuse.org/
#

Summary:        Scalable datastore for metrics, events, and real-time analytics
Name:           influxdb
Version:        2.7.5
Release:        26%{?dist}
License:        MIT
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Productivity/Databases/Servers
URL:            https://github.com/influxdata/influxdb
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# We're using pre-populated Go modules from this tarball, since network is disabled during build time.
# Use generate_source_tarball.sh to get this generated from a source code file.
# How to re-build this file:
#   1. wget https://github.com/influxdata/influxdb/archive/refs/tags/v%%{version}.tar.gz -O %%{name}-%%{version}.tar.gz
#   2. tar -xf %%{name}-%%{version}.tar.gz
#   3. cd %%{name}-%%{version}
#   4. go mod edit -modfile=go.mod -require=google.golang.org/grpc@v1.83.2 \
#                  -require=go.opentelemetry.io/otel@v1.47.0 \
#                  -require=go.opentelemetry.io/otel/sdk@v1.47.0
#   5. go mod tidy
#   6. go mod vendor
#   7. tar  --sort=name \
#           --mtime="2021-04-26 00:00Z" \
#           --owner=0 --group=0 --numeric-owner \
#           --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime \
#           -czf %%{name}-%%{version}-vendor-v3.tar.gz vendor
#
#   NOTES:
#       - Step 5 is required: bumping a module pulls in transitive dependencies that are
#         otherwise missing from "go.sum", and "go mod vendor" fails without it. It also
#         raises the "go" directive to 1.26.0, which otel v1.47.0 requires.
#       - The script also regenerates the static assets tarball (Source2). Those assets are
#         not bit-reproducible and are unaffected by Go module changes, so keep publishing
#         the existing %%{name}-%%{version}-static-data.tar.gz and discard the new one.
#       - Steps 2-7 are also automated by generate_source_tarball.sh:
#           ./generate_source_tarball.sh --srcTarball %%{name}-%%{version}.tar.gz \
#               --outFolder /tmp --pkgVersion %%{version} --vendorVersion 3
Source1:        %{name}-%{version}-vendor-v3.tar.gz
# Below is a manually created tarball, no download link.
# predownloaded assets include ui assets and swager json. Used to replace fetch-assets and fetch-swagger script.
# Use generate_source_tarbbal.sh to get this generated from a source code file.
# How to rebuild this file:
#   1. wget https://github.com/influxdata/influxdb/archive/refs/tags/v%%{version}.tar.gz -O %%{name}-%%{version}.tar.gz
#   2. tar -xf %%{name}-%%{version}.tar.gz
#   3. cd %%{name}-%%{version}
#   4. make generate-web-assets
#   5. cd static
#   6. tar -cvf %%{name}-%%{version}-static-data.tar.gz data/
Source2:        %{name}-%{version}-static-data.tar.gz
Source3:        influxdb.service
Source4:        influxdb.tmpfiles
Source5:        config.yaml
Source6:        influxdb-user.conf
Patch0:         CVE-2021-4238.patch
Patch1:         CVE-2019-0205.patch
Patch2:         CVE-2024-6104.patch
Patch3:         CVE-2024-28180.patch
Patch4:         CVE-2025-27144.patch
Patch5:         CVE-2024-51744.patch
Patch6:         CVE-2025-10543.patch
Patch7:         CVE-2025-11065.patch
Patch8:         CVE-2025-30204.patch
Patch9:         CVE-2026-43871.patch
Patch10:        CVE-2026-55969.patch
Patch11:        CVE-2026-84304.patch
Patch12:        fix-non-constant-format-strings.patch
Patch13:        fix-proto-equality-in-tests.patch
Patch14:        CVE-2026-78659.patch
Patch15:        CVE-2026-78663.patch
Patch16:        CVE-2026-78669.patch
Patch17:        CVE-2026-97032.patch
Patch18:        remove-emudhra-ca-roots.patch
<<<<<<< HEAD
Patch19:        CVE-2026-116585.patch
Patch20:        CVE-2026-116586.patch
Patch21:        CVE-2026-116587.patch
Patch22:        CVE-2026-116591.patch
Patch23:        CVE-2026-78661.patch
Patch24:        CVE-2026-97045.patch
Patch25:        CVE-2026-114456.patch
Patch26:        CVE-2026-128085.patch
Patch27:        fix-format-verbs-for-go-1.26.patch
=======
Patch19:        CVE-2026-97044.patch
Patch20:        CVE-2026-97047.patch
>>>>>>> 24f44019d0 ([AutoPR- Security] Patch influxdb for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21032))
BuildRequires:  clang
BuildRequires:  golang
BuildRequires:  kernel-headers
BuildRequires:  protobuf-devel
BuildRequires:  rust < 1.85.0
BuildRequires:  systemd-rpm-macros
BuildRequires:  tzdata
# IMPORTANT:  when upgrading this, make sure the flux version matches what is required by go.mod file in the soure code of influxdb.
BuildRequires:  pkgconfig(flux) >= 0.194.5
Requires:       tzdata
Requires(post): systemd
Conflicts:      influxdb
%{?systemd_requires}

%description
InfluxDB is an distributed time series database with no external dependencies.
It's useful for recording metrics, events, and performing analytics.

%package        devel
Summary:        InfluxDB development files
Group:          Development/Languages/Golang
Requires:       go
Requires:       tzdata
Conflicts:      influxdb

%description devel
Go sources and other development files for InfluxDB

%prep
%autosetup -p1 -a 1

mkdir -pv static
tar -xf %{SOURCE2} -C static/ --no-same-owner

%build
export GOPATH=$HOME/go
export GOBIN=$GOPATH/bin
export PATH=$PATH:$GOPATH:$GOBIN
export GO111MODULE=on

# Build influxdb
export TAGS='sqlite_foreign_keys,sqlite_json,assets'
go generate -mod vendor -tags $TAGS ./static
go build -mod vendor -tags $TAGS -ldflags "-X main.version=%{version}" -o bin/influxd ./cmd/influxd
go build -mod vendor -tags $TAGS -ldflags "-X main.version=%{version}" -o bin/telemetryd ./cmd/telemetryd

%install
mkdir -p %{buildroot}%{_bindir}
install -D -m 0755 bin/influxd %{buildroot}%{_bindir}/
install -D -m 0755 bin/telemetryd %{buildroot}%{_bindir}/
mkdir -p %{buildroot}%{_sbindir}
install -D -m 0644 %{SOURCE3} %{buildroot}%{_unitdir}/influxdb.service
ln -s %{_sbindir}/service %{buildroot}%{_sbindir}/rcinfluxdb
install -D -m 0644 %{SOURCE4} %{buildroot}%{_tmpfilesdir}/influxdb.conf
install -D -m 0644 %{SOURCE6} %{buildroot}%{_sysusersdir}/influxdb-user.conf
install -D -m 0644 %{SOURCE5} %{buildroot}%{_sysconfdir}/influxdb/config.yaml

%check
export GOTRACEBACK=all
export GO111MODULE=on
go test ./...

%pre
%sysusers_create_package %{name} %{SOURCE6}

%preun
%systemd_preun influxdb.service

%post
%tmpfiles_create %{_tmpfilesdir}/influxdb.conf
%systemd_post influxdb.service

%postun
%systemd_postun_with_restart influxdb.service

%files
%license LICENSE
%doc README.md CHANGELOG.md
%dir %{_sysconfdir}/influxdb
%config(noreplace) %{_sysconfdir}/influxdb/config.yaml
%{_bindir}/influxd
%{_bindir}/telemetryd
%{_sbindir}/rcinfluxdb
%{_unitdir}/influxdb.service
%{_sysusersdir}/influxdb-user.conf
%dir %{_tmpfilesdir}
%{_tmpfilesdir}/influxdb.conf

%changelog
<<<<<<< HEAD
* Wed Nov 25 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-26
- Patch for CVE-2026-97045, CVE-2026-78661, CVE-2026-116591, CVE-2026-116587, CVE-2026-116586,
  CVE-2026-116585, CVE-2026-114456, CVE-2026-128085 and CVE-2026-128086
- Backport upstream fix for format verbs that go vet rejects at go 1.26
=======
* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-26
- Patch for CVE-2026-97047, CVE-2026-97044
>>>>>>> 24f44019d0 ([AutoPR- Security] Patch influxdb for CVE-2026-97047, CVE-2026-97044 [HIGH] (#21032))

* Tue Nov 24 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 2.7.5-25
- Remove 'BuildRequires: golang >= 1.25' pin; the default Go toolchain satisfies it.

* Tue Nov 10 2026 Jon Slobodzian <joslobo@microsoft.com> - 2.7.5-24
- Remove additional emSign G1, C1 and ECC C3 roots from the Snowflake CA bundle.

* Sun Oct 25 2026 Jon Slobodzian <joslobo@microsoft.com> - 2.7.5-23
- Remove AAA and emSign ECC G3 from the vendored Snowflake CA bundle.
- Preserve SSL.com trust with its independent TLS ECC Root CA 2022.

* Mon Oct 12 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-22
- Patch for CVE-2026-97032, CVE-2026-78669, CVE-2026-78663, CVE-2026-78659

* Wed Sep 16 2026 Sumit Jena <v-sumitjena@microsoft.com> - 2.7.5-21
- Patch for CVE-2026-84304
- Removed patches CVE-2023-45288, CVE-2024-24786, CVE-2024-45338, CVE-2025-22868, CVE-2025-22870,
  CVE-2025-22872, CVE-2025-47911, CVE-2025-58190, CVE-2025-65637, CVE-2026-25680, CVE-2026-25681,
  CVE-2026-27136, CVE-2026-39821, CVE-2026-41602, CVE-2026-42502, CVE-2026-42506, CVE-2026-48586,
  CVE-2026-56852

* Mon Aug 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-20
- Patch for CVE-2026-55969, CVE-2026-48586, CVE-2026-43871

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-19
- Patch for CVE-2026-56852

* Fri Jun 05 2026 BinduSri Adabala <v-badabala@microsoft.com> - 2.7.5-18
- Bump release to rebuild with rust

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-17
- Patch for CVE-2026-42506, CVE-2026-39821, CVE-2026-27136, CVE-2026-42502, CVE-2026-25681, CVE-2026-25680

* Mon May 04 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-16
- Patch for CVE-2026-41602

* Tue Apr 07 2026 BinduSri Adabala <v-badabala@microsoft.com> - 2.7.5-15
- Bump release to rebuild with rust

* Mon Feb 23 2026 BinduSri Adabala <v-badabala@microsoft.com> - 2.7.5-14
- Bump release to rebuild with rust

* Thu Feb 19 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-13
- Patch for CVE-2025-58190, CVE-2025-47911, CVE-2025-30204

* Wed Feb 04 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-12
- Patch for CVE-2025-11065

* Mon Feb 02 2026 Archana Shettigar <v-shettigara@microsoft.com> - 2.7.5-11
- Bump release to rebuild with rust

* Wed Dec 17 2025 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-10
- Patch for CVE-2025-10543

* Mon Dec 08 2025 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 2.7.5-9
- Patch for CVE-2025-65637

* Mon Jul 21 2025 Jyoti Kanase <v-jykanase@microsoft.com> - 2.7.5-8
- Bump release to rebuild with rust

* Tue Jun 10 2025 Kavya Sree Kaitepalli <kkaitepalli@microsoft.com> - 2.7.5-7
- Bump release to rebuild with rust

* Wed May 28 2025 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.7.5-6
- Updated config.yaml file to include boltpath, engine path and nats port

* Fri Apr 25 2025 Sreeniavsulu Malavathula <v-smalavathu@microsoft.com> - 2.7.5-5
- Patch CVE-2025-22872

* Mon Apr 21 2025 Kavya Sree Kaitepalli <kkaitepalli@microsoft.com> - 2.7.5-4
- Pin rust version

* Mon Mar 24 2025 Sreeniavsulu Malavathula <v-smalavathu@microsoft.com> - 2.7.5-3
- Patch CVE-2025-22870, CVE-2024-51744

* Mon Mar 03 2025 Kanishk Bansal <kanbansal@microsoft.com> - 2.7.5-2
- Fix CVE-2025-22868, CVE-2025-27144 with an upstream patch

* Mon Feb 10 2025 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.7.5-1
- Auto-upgrade to 2.7.5 - Upgrade influxdb to fix CVE-2023-44487

* Mon Jan 27 2025 Kavya Sree Kaitepalli <kkaitepalli@microsoft.com> - 2.7.3-9
- Fix CVE-2024-28180

* Tue Dec 31 2024 Rohit Rawat <rohitrawat@microsoft.com> - 2.7.3-8
- Add patch for CVE-2024-45338

- Mon Nov 25 2024 Bala <balakumaran.kannan@microsoft.com> - 2.7.3-7
- Fix CVE-2024-24786

* Thu Oct 10 2024 Sumedh Sharma <sumsharma@microsoft.com> - 2.7.3-6
- Add patch to resolve CVE-2023-45288.

* Thu Aug 01 2024 Bala <balakumaran.kannan@microsoft.com> - 2.7.3-5
- Patched CVE-2024-6104

* Wed Jul 10 2024 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.7.3-4
- Patched CVE-2019-0205

* Wed Jun 19 2024 Nicolas Guibourge <nicolasg@microsoft.com> - 2.7.3-3
- Address CVE-2021-4238

* Thu Mar 07 2024 Andrew Phelps <anphel@microsoft.com> - 2.7.3-2
- Remove restriction on golang BR version

* Thu Feb 01 2024 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.7.3-1
- Upgrade to version 2.7.3

* Mon Oct 16 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.6.1-12
- Bump release to rebuild with go 1.20.10

* Tue Oct 10 2023 Dan Streetman <ddstreet@ieee.org> - 2.6.1-11
- Bump release to rebuild with updated version of Go.

* Thu Sep 07 2023 Daniel McIlvaney <damcilva@microsoft.com> - 2.6.1-10
- Bump package to rebuild with rust 1.72.0

* Mon Aug 07 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.6.1-9
- Bump release to rebuild with go 1.19.12

* Thu Jul 13 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.6.1-8
- Bump release to rebuild with go 1.19.11

* Thu Jun 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.6.1-7
- Bump release to rebuild with go 1.19.10

* Tue Apr 11 2023 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.6.1-6
- Fixed uninstallation step not working

* Wed Apr 05 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.6.1-5
- Bump release to rebuild with go 1.19.8

* Tue Mar 28 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.6.1-4
- Bump release to rebuild with go 1.19.7

* Wed Mar 15 2023 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 2.6.1-3
- Bump release to rebuild with go 1.19.6

* Wed Feb 1 2023 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.6.1-2
- Fixed build issue by requring to use golang 1.18.8. Does not work on 1.19 yet.

* Mon Jan 30 2023 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.6.1-1
- Upgrade to version 2.6.1

* Fri Jan 13 2023 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.4.0-1
- Initial CBL-Mariner import from openSUSE Tumbleweed (license: same as "License" tag).
- License verified
- Upgrade to version 2.4.0

* Tue Oct  4 2022 Matwey Kornilov <matwey.kornilov@gmail.com>
- Update to version 2.3.0, see
  * https://github.com/influxdata/influxdb/releases/tag/v2.3.0
  Drop 0001-fix-executor-do-not-assume-ints-are-64bits-4652.patch:
  upstreamed

* Thu Jun  9 2022 Matwey Kornilov <matwey.kornilov@gmail.com>
- Update to version 2.2.0, see
  * https://github.com/influxdata/influxdb/releases/tag/v2.2.0
  Add 0001-fix-executor-do-not-assume-ints-are-64bits-4652.patch:
  fix build on 32-bit architectures

* Tue Nov 16 2021 Matwey Kornilov <matwey.kornilov@gmail.com>
- Update to version 2.1.1, see
  * https://github.com/influxdata/influxdb/releases/tag/v2.1.1
- influx binary has been deleted upstream:
  * https://github.com/influxdata/influxdb/issues/21773

* Tue Oct 26 2021 Matwey Kornilov <matwey.kornilov@gmail.com>
- Update to version 2.0.9, see
  * https://github.com/influxdata/influxdb/releases/tag/v2.0.9

* Fri Sep 24 2021 Matwey Kornilov <matwey.kornilov@gmail.com>
- Update to version 2.0.8, see
  * https://github.com/influxdata/influxdb/releases/tag/v2.0.8

* Thu Jun 10 2021 Michal Hrusecky <michal.hrusecky@opensuse.org>
- Reintroduce configuration file in etc and provide example configuration:
  * no tracking by default
  * conservative memory limits to prevent OOM
  * description how to obtain list of possible values
  * example how to move stored data into different directory

* Thu Jun 10 2021 Michal Hrusecky <michal.hrusecky@opensuse.org>
- Update to version 2.0.7, see
  * https://github.com/influxdata/influxdb/releases/tag/v2.0.7

* Thu May 27 2021 Michal Hrusecky <michal.hrusecky@opensuse.org>
- Include prebuild UI assets
- Drop the last mention of config file in service file

* Wed May 19 2021 Michal Hrusecky <michal.hrusecky@opensuse.org>
- Update to version 2.0.6, see
  * https://github.com/influxdata/influxdb/releases/tag/v2.0.6
  * https://github.com/influxdata/influxdb/releases/tag/v2.0.5

* Mon May 17 2021 Michal Hrusecky <michal.hrusecky@opensuse.org>
- Update service file not to use invalid options
- Dropping config file as upstream does and dropping unused directories

* Thu Mar 18 08:12:08 UTC 2021 - Matwey Kornilov <matwey.kornilov@gmail.com>
- Install lost influxdb-user.conf

* Tue Mar 16 13:33:34 UTC 2021 - Matwey Kornilov <matwey.kornilov@gmail.com>
- Drop unused BuildRequirements
- use sysusers.d

* Sun Mar  7 08:54:12 UTC 2021 - Matwey Kornilov <matwey.kornilov@gmail.com>
- Initial version
