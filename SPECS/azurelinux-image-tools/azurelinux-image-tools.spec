%define our_gopath %{_topdir}/.gopath

Summary:        Azure Linux Image Tools
Name:           azurelinux-image-tools
Version:        1.7.0
Release:        5%{?dist}
License:        MIT
URL:            https://github.com/microsoft/azure-linux-image-tools/
Group:          Applications/System
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Source0:        https://github.com/microsoft/azure-linux-image-tools/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# We're using pre-populated Go modules from this tarball, since network is disabled during build time.
# Use generate_source_tarball.sh script with the package version to build this tarball.
#
Source1:        %{name}-%{version}-vendor-v3.tar.gz
Patch0:         CVE-2026-116591.patch
Patch1:         CVE-2026-128085.patch
Patch2:         CVE-2026-97044.patch
BuildRequires: golang
BuildRequires: e2fsprogs
BuildRequires: systemd-udev
Requires: %{name}-imagecustomizer = %{version}-%{release}

%description
Azure Linux Image Tools. This package provides the Azure Linux Image Customizer tool
and its dependencies for customizing Azure Linux images.

%package imagecustomizer
Summary: Image Customizer
Requires: qemu-img
Requires: rpm
Requires: coreutils
Requires: util-linux
Requires: systemd
Requires: openssl
Requires: sed
Requires: createrepo_c
Requires: squashfs-tools
Requires: cdrkit
Requires: parted
Requires: e2fsprogs
Requires: dosfstools
Requires: xfsprogs
Requires: btrfs-progs
Requires: zstd
Requires: veritysetup
Requires: grub2
Requires: binutils
Requires: lsof
Requires: python3
Requires: python3-pip
Requires: jq
Requires: systemd-ukify
%ifarch x86_64
Requires: grub2-pc
%endif

%description imagecustomizer
The Azure Linux Image Customizer is a tool that can take an
existing generic Azure Linux image and modify it to be suited for a particular
scenario. By providing an Azure Linux base image, users can also supply a config
file specifying how they want the image to be customized. For example, this
could include the installation of certain RPMs, updating the SELinux mode, and
enabling DM-Verity.

%package osmodifier
Summary: OS Modifier

%description osmodifier
The Azure Linux OS Modifier is a tool that can modify an OS.

%prep
%autosetup -a1 -p1 -n azure-linux-image-tools-%{version}

%build
export GOPATH=%{our_gopath}
export GOFLAGS="-mod=vendor"
make -C toolkit go-imagecustomizer REBUILD_TOOLS=y SKIP_LICENSE_SCAN=y IMAGE_CUSTOMIZER_VERSION_PREVIEW=
make -C toolkit go-osmodifier REBUILD_TOOLS=y SKIP_LICENSE_SCAN=y

%install
mkdir -p %{buildroot}%{_bindir}
install -p -m 0755 toolkit/out/tools/imagecustomizer %{buildroot}%{_bindir}/imagecustomizer
install -p -m 0755 toolkit/out/tools/osmodifier %{buildroot}%{_bindir}/osmodifier

# Install container support files for imagecustomizer subpackage
# These files are used when building the imagecustomizer container
mkdir -p %{buildroot}%{_bindir}
mkdir -p %{buildroot}%{_libdir}/imagecustomizer

# Copy container scripts to component-specific lib directory (internal binaries)
install -p -m 0755 toolkit/tools/imagecustomizer/container/entrypoint.sh %{buildroot}%{_libdir}/imagecustomizer/entrypoint.sh
install -p -m 0755 toolkit/scripts/telemetry_hopper/telemetry_hopper.py %{buildroot}%{_libdir}/imagecustomizer/telemetry_hopper.py
install -p -m 0644 toolkit/scripts/telemetry_hopper/requirements.txt %{buildroot}%{_libdir}/imagecustomizer/telemetry-requirements.txt

%check
go test -C toolkit/tools ./...

%files

%files imagecustomizer
%license LICENSE
%{_bindir}/imagecustomizer
# Container support files - internal binaries stored in component lib directory
%{_libdir}/imagecustomizer/entrypoint.sh
%{_libdir}/imagecustomizer/telemetry_hopper.py
%{_libdir}/imagecustomizer/telemetry-requirements.txt

%files osmodifier
%license LICENSE
%{_bindir}/osmodifier

%changelog
* Wed Dec 09 2026 Ratiranjan Behera <v-ratbehera@microsoft.com> - 1.7.0-5
- Patch for CVE-2026-128085, CVE-2026-128086, CVE-2026-97044, CVE-2026-97047
- Upgrade golang.org/x/net from v0.58.0 to v0.65.0 and golang.org/x/text from v0.41.0 to v0.45.0.
- Removed patch for CVE-2026-78659, CVE-2026-78660, CVE-2026-78669, CVE-2026-97032, which are superseded by the x/net upgrade.

* Tue Nov 24 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 1.7.0-4
- Remove 'BuildRequires: golang >= 1.25' pin; the default Go toolchain satisfies it.

* Tue Nov 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.0-3
- Patch for CVE-2026-116591

* Tue Oct 13 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.7.0-2
- Patch for CVE-2026-97032, CVE-2026-78669, CVE-2026-78660, CVE-2026-78659

* Thu Oct 01 2026 Chris Gunn <chrisgun@microsoft.com> - 1.7.0-1
- Upgrade to version 1.7.0
- Fixes CVE-2026-81870, CVE-2026-81871, CVE-2026-81872

* Thu Sep 17 2026 Sushil Sati <v-sushilsati@microsoft.com> - 1.6.0-3
- Add patch for CVE-2026-84445, CVE-2026-84304
- Removed patch for CVE-2026-56852

* Wed Sep 02 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 1.6.0-2
- Drop 'GOEXPERIMENT=ms_nocgo_opensslcrypto', removed in Go 1.27. Systemcrypto is
  now selected automatically and supports CGO_ENABLED=0 on Linux.

* Mon Aug 3 2026 Chris Gunn <chrisgunn>@microsoft.com> - 1.6.0-1
- Upgrade to version 1.6.0
- Enable systemd-ukify for arm64

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.5.0-2
- Patch for CVE-2026-56852

* Mon Jun 01 2026 Chris Gunn <chrisgunn>@microsoft.com> - 1.5.0-1
- Upgrade to version 1.5.0

* Sat May 30 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.4.0-2
- Patch for CVE-2026-33814

* Fri May 29 2026 Vince Perri <viperri@microsoft.com> - 1.4.0-1
- Upgrade to version 1.4.0

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.3.0-2
- Patch for CVE-2026-39821

* Tue Apr 28 2026 Aditya Singh <v-aditysing@microsoft.com> - 1.3.0-1
- Upgrade to version 1.3.0 which includes fixes for CVE-2026-27141, CVE-2026-29181 and CVE-2026-39882

* Thu Mar 05 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.2.0-2
- Patch for CVE-2026-27141

* Fri Feb 27 2026 Brian Fjeldstad <bfjelds@microsoft.com> 1.2.0-1
- Add osmodifier subpackage
- Upgrade to version 1.2.0

* Mon Dec 8 2025 Chris Gunn <chrisgun@microsoft.com> 1.1.0-1
- Upgrade to version 1.1.0

* Wed Sep 24 2025 Lanze Liu <lanzeliu@microsoft.com> 1.0.0-1
- Upgrade to GA version 1.0.0-1

* Wed Sep 3 2025 Lanze Liu <lanzeliu@microsoft.com> 0.19.0-1
- Upgrade the version.
- Fixed imagecustomizer container files location to comply with RPM packaging guidelines
- Moved container dependency files from /etc to /usr/lib/imagecustomizer/

* Sun Aug 31 2025 Andrew Phelps <anphel@microsoft.com> - 0.18.0-2
- Set BR for golang to < 1.25

* Wed Aug 20 2025 Lanze Liu <lanzeliu@microsoft.com> 0.18.0-1
- Original version for Azure Linux (license: MIT).
- License verified.
