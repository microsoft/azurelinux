Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Name:           openvmm
Version:        0.6.0
Release:        3%{?dist}
Summary:        Modular, cross-platform virtual machine monitor
Group:          Applications/System
License:        MIT
URL:            https://github.com/microsoft/openvmm
# Upstream tags releases as "openvmm-v<version>". The generated archive unpacks
# into "openvmm-openvmm-v<version>".
Source0:        https://github.com/microsoft/openvmm/archive/refs/tags/openvmm-v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Note: the %%{name}-%%{version}-vendor.tar.gz file is published by upstream and
# contains the vendored sources in vendor/ plus the source replacement config
# 'cargo_config' written by cargo vendor.
Source1:        https://github.com/microsoft/openvmm/releases/download/openvmm-v%{version}/%{name}-%{version}-vendor.tar.gz
Patch0:         0001-vmservice-use-low-ECAM-for-isolated-guests.patch
# Drop once the source release includes https://github.com/microsoft/openvmm/pull/5399.
Patch1:         0002-virt_mshv-reject-isolated-vp-state-access.patch
# Drop once the source release includes https://github.com/microsoft/openvmm/pull/5537.
Patch2:         0003-virt_mshv-handle-snp-extended-guest-requests.patch

ExclusiveArch:  x86_64 aarch64

# Cargo enforces the workspace's rust-version.
BuildRequires:  rust >= 1.97.0
BuildRequires:  cargo >= 1.97.0
BuildRequires:  binutils
BuildRequires:  gcc
BuildRequires:  glibc-devel
BuildRequires:  kernel-headers
BuildRequires:  openssl-devel
BuildRequires:  pkgconf-pkg-config
BuildRequires:  protobuf
# protoc resolves the well-known .proto imports from /usr/include.
BuildRequires:  protobuf-devel

%description
OpenVMM is a modular, cross-platform, general-purpose virtual machine monitor
written in Rust. This package provides the OpenVMM host binary, which runs
virtual machines on Linux via KVM or Microsoft Hypervisor.

%ifarch x86_64
%global rust_target x86_64-unknown-linux-gnu
%endif
%ifarch aarch64
%global rust_target aarch64-unknown-linux-gnu
%endif

# A representative subset of the openvmm binary's dependency closure whose unit
# tests need no live VM. Not exhaustive; more crates can be added over time.
%global test_crates -p acpi -p consomme -p crypto -p loader -p mesh_protobuf -p openvmm_core -p openvmm_entry -p pal -p pci_core -p vhdx -p virt_mshv -p vm_topology -p vmcore -p vmm_core

%prep
%autosetup -n %{name}-openvmm-v%{version} -N
tar -xf %{SOURCE1}
%autopatch -p1
# Append the source replacement, keeping the rustflags upstream ships.
printf '\n' >> .cargo/config.toml
cat cargo_config >> .cargo/config.toml

%build
# Override the PROTOC path set for repository development builds.
export PROTOC="$(command -v protoc)"
# Link against the distribution OpenSSL.
export OPENSSL_NO_VENDOR=1

cargo build --release --locked --offline -p openvmm --target %{rust_target}

%install
install -D -p -m 0755 target/%{rust_target}/release/openvmm %{buildroot}%{_bindir}/openvmm

%check
export PROTOC="$(command -v protoc)"
export OPENSSL_NO_VENDOR=1
cargo test --release --locked --offline --lib --target %{rust_target} %{test_crates}
./target/%{rust_target}/release/openvmm --version

%files
%license LICENSE
%doc README.md
%{_bindir}/openvmm

%changelog
* Wed Dec 16 2026 Nikola Bojanic <nbojanic@microsoft.com> - 0.6.0-3
- Backport extended SNP guest requests for configfs-TSM attestation on MSHV

* Tue Dec 15 2026 Ben Hillis <benhill@microsoft.com> - 0.6.0-2
- Backport OpenVMM #5399 to reject encrypted VP state access on isolated partitions

* Thu Dec 03 2026 Ben Hillis <benhill@microsoft.com> - 0.6.0-1
- Update to version 0.6.0
- Require Rust and Cargo 1.97 or newer

* Wed Oct 28 2026 Ben Hillis <benhill@microsoft.com> - 0.4.0-1
- Update to version 0.4.0

* Sat Oct 10 2026 Roaa Sakr <romoh@microsoft.com> - 0.2.0-2
- Place PCI ECAM below 4 GiB for confidential guests

* Thu Oct 01 2026 Ben Hillis <benhill@microsoft.com> - 0.2.0-1
- Update to version 0.2.0

* Thu Aug 13 2026 Ben Hillis <benhill@microsoft.com> - 0.1.0-1
- Original version for Azure Linux
- License verified
