# The upstream release profile strips the binary (NVRC runs as PID 1, so size
# matters), which leaves no debug information to package.
%global debug_package %{nil}
# Upstream releases static musl binaries. Azure Linux has no musl Rust target,
# so NVRC is built for glibc, which the Azure Linux GPU UVM ships.
%ifarch x86_64
%global rust_target x86_64-unknown-linux-gnu
%endif
%ifarch aarch64
%global rust_target aarch64-unknown-linux-gnu
%endif
Summary:        NVIDIA runtime init for the GPU utility VMs of Kata Containers
Name:           kata-nvrc
Version:        0.1.9
Release:        1%{?dist}
License:        Apache-2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          System Environment/Base
URL:            https://github.com/NVIDIA/nvrc
Source0:        https://github.com/NVIDIA/nvrc/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# It contains the vendored Rust crates of Source0. Create it with:
#   ./generate_source_tarball.sh --srcTarball %%{name}-%%{version}.tar.gz --pkgVersion %%{version}
Source1:        %{name}-%{version}-vendor.tar.gz
ExclusiveArch:  x86_64 aarch64
# The Rust version upstream pins in rust-toolchain.toml.
BuildRequires:  cargo >= 1.98.1
BuildRequires:  rust >= 1.98.1
BuildRequires:  gcc
BuildRequires:  glibc-devel

%description
NVRC is the init process (PID 1) of the NVIDIA GPU utility VMs (UVMs) of Kata
Containers. It loads the NVIDIA kernel modules, configures the GPUs, starts the
NVIDIA management daemons (persistenced, fabric manager, IMEX, DCGM, ...),
generates the CDI specification of the GPUs, and then hands off to the Kata
agent.

%prep
%autosetup -n nvrc-%{version} -a 1
cat >> .cargo/config.toml << 'EOF'

[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
EOF

%build
cargo build --release --locked --offline --target %{rust_target}

%install
install -D -p -m 0755 target/%{rust_target}/release/NVRC %{buildroot}%{_bindir}/NVRC

%check
# Skip the tests that need a privileged root (mounts, sysctl writes, network
# configuration, module loading), which the build environment does not provide.
# test_expose_persistenced_run_dir_panics_without_mount_point expects mount(2)
# to fail with ENOENT, but without CAP_SYS_ADMIN it fails with EPERM first.
cargo test --release --locked --offline --target %{rust_target} -- \
    --skip gpu_extension::tests::test_bind_firmware_binds_when_src_present \
    --skip gpu_extension::tests::test_bind_over_makes_source_visible \
    --skip gpu_extension::tests::test_expose_persistenced_run_dir_binds_onto_mount_point \
    --skip gpu_extension::tests::test_expose_persistenced_run_dir_panics_without_mount_point \
    --skip kata_agent::tests::test_agent_setup \
    --skip kernel_params::tests::test_nvrc_log_debug \
    --skip kernel_params::tests::test_process_kernel_params_nvrc_log_ \
    --skip kmsg::tests::test_kernlog_setup \
    --skip modprobe::tests::test_load_loop \
    --skip mount::tests::test_mount_optional_success \
    --skip mount::tests::test_setup_at_with_temp_root \
    --skip net::tests::test_loopback_up

%files
%license LICENSE
%doc README.md
%{_bindir}/NVRC

%changelog
* Tue Dec 08 2026 Jocelyn Berrendonner <jocelynb@microsoft.com> - 0.1.9-1
- Original version for Azure Linux
- License verified
