Name:           openvmm
Version:        0.6.0
Release:        %autorelease
Summary:        Modular, cross-platform virtual machine monitor

License:        MIT AND Apache-2.0 AND BSD-3-Clause AND NCSA AND Unicode-3.0 AND 0BSD AND (Apache-2.0 WITH LLVM-exception) AND BSL-1.0 AND MPL-2.0 AND Zlib AND blessing
URL:            https://github.com/microsoft/openvmm
Source0:        %{url}/archive/refs/tags/openvmm-v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Published with the release; contains the vendor tree and the cargo_config that
# maps the workspace's git dependencies into it.
Source1:        %{url}/releases/download/openvmm-v%{version}/%{name}-%{version}-vendor.tar.gz

# Unit tests must not require /etc/resolv.conf in offline buildroots.
Patch0:         0001-consomme-isolate-unit-tests-from-host-DNS.patch

ExclusiveArch:  x86_64 aarch64
Provides:       bundled(sqlite) = 3.50.2

BuildRequires:  cargo-rpm-macros >= 25
BuildRequires:  rust >= 1.97.0
BuildRequires:  cargo >= 1.97.0
BuildRequires:  gcc
BuildRequires:  openssl-devel
BuildRequires:  pkgconf-pkg-config
BuildRequires:  protobuf-compiler
# protoc resolves the well-known .proto imports from /usr/include.
BuildRequires:  protobuf-devel

%description
OpenVMM is a modular, cross-platform virtual machine monitor written in Rust.
This package provides the host binary, which runs virtual machines on Linux
via KVM or the Microsoft Hypervisor.

# A representative subset of the openvmm binary's dependency closure whose unit
# tests need no live VM. Not exhaustive; more crates can be added over time.
%global test_crates -p acpi -p consomme -p crypto -p loader -p mesh_protobuf -p openvmm_core -p openvmm_entry -p pal -p pci_core -p vhdx -p vm_topology -p vmcore -p vmm_core

%ifarch aarch64
# RPM's RUSTFLAGS override OpenVMM's Cargo config. trycopy uses LSE atomics.
%global build_rustflags %{build_rustflags} -Ctarget-feature=+lse,+neon
%endif

%prep
%autosetup -p1 -n %{name}-openvmm-v%{version}
tar -xf %{SOURCE1}
# -N writes the build configuration without setting up a registry: the source
# replacements come from the cargo_config generated alongside the vendor tree,
# which also maps the git dependencies.
%cargo_prep -N
printf '\n' >> .cargo/config.toml
cat cargo_config >> .cargo/config.toml

%build
export PROTOC="$(command -v protoc)"
# Link against the system OpenSSL rather than building a bundled copy.
export OPENSSL_NO_VENDOR=1
%cargo_build -- --locked -p %{name}
%cargo_license_summary
%{cargo_license} > LICENSE.dependencies
# Equivalent to %%cargo_vendor_manifest, minus "--no-dedupe". That flag expands
# every shared dependency at each point it is reached, which on a workspace this
# size grows without bound (over 10^8 lines and still growing after ten minutes).
# cargo2rpm collapses the output into a set, so suppressing the duplicates cannot
# change the result. The remaining transformations match write-vendor-manifest:
# drop the "(proc-macro)" annotation and the workspace's own crates, then sort.
# The subshell keeps %%cargo_vendor_manifest's "set -euo pipefail", so a failing
# "cargo tree" is not masked by the exit status of the trailing "sort".
(
set -euo pipefail
%{__cargo} tree --workspace --offline --edges=normal,build,dev --target=all \
    --all-features --prefix=none --format '{p}' \
  | sed -e 's/ (proc-macro)//' -e 's/ (\*)$//' -e '/^$/d' \
  | grep -vF "$PWD" | sort -u > cargo-vendor.txt
)

%install
install -D -p -m 0755 target/rpm/%{name} %{buildroot}%{_bindir}/%{name}

%check
export PROTOC="$(command -v protoc)"
export OPENSSL_NO_VENDOR=1
%cargo_test -- --locked --lib %{test_crates}
target/rpm/%{name} --version

%files
%license LICENSE
%license LICENSE.dependencies
%license cargo-vendor.txt
%doc README.md
%{_bindir}/%{name}

%changelog
%autochangelog
