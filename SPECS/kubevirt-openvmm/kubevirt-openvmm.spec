#
# spec file for package kubevirt-openvmm
#
# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
#

%define _missing_build_ids_terminate_build 0

%global srctag v1.9.0-1
%global sha 0238166fefcc8e22c0a66a67a317f556c34c283d
%global msvm_version 26.0.37

Summary:        Container native virtualization
Name:           kubevirt-openvmm
Version:        1.9.0
Release:        6%{?dist}
License:        ASL 2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          System/Management
URL:            https://github.com/microsoft/kubevirt
Source0:        https://github.com/microsoft/kubevirt/archive/refs/tags/openvmm-%{srctag}.tar.gz#/%{name}-%{srctag}.tar.gz
Patch0:         CVE-2026-13622.patch
Patch1:         CVE-2026-33814.patch
Patch2:         CVE-2026-39821.patch
Patch3:         CVE-2026-56852.patch
Patch4:         CVE-2026-78659.patch
Patch5:         CVE-2026-78660.patch
Patch6:         CVE-2026-78663.patch
Patch7:         CVE-2026-97032.patch
Patch8:         CVE-2026-78669.patch
Patch9:         CVE-2026-83530.patch
Patch10:        CVE-2026-123876.patch
Patch11:        CVE-2026-13318.patch
Patch12:        CVE-2026-84304.patch
Patch13:        CVE-2026-97044.patch
Patch14:        CVE-2026-97047.patch
Patch15:        CVE-2026-85280.patch
%ifarch x86_64
Source1:        https://github.com/microsoft/mu_msvm/releases/download/v%{msvm_version}/firmware-RELEASE-X64-VS2022.tar.gz
Source2:        x64.json
Source3:        x64-confidential.json
%endif

%global debug_package %{nil}
BuildRequires:  swtpm-tools
BuildRequires:  glibc-devel
BuildRequires:  glibc-static >= 2.38-22%{?dist}
BuildRequires:  golang >= 1.26
BuildRequires:  golang-packaging
BuildRequires:  pkgconfig
BuildRequires:  rsync
BuildRequires:  sed
BuildRequires:  pkgconfig(libnbd)
BuildRequires:  pkgconfig(libvirt)
ExclusiveArch:  x86_64 aarch64

%description
Kubevirt is a virtual machine management add-on for Kubernetes

%package        virtctl
Summary:        Client for managing kubevirt
Group:          System/Packages

%description    virtctl
The virtctl client is a command-line utility for managing container native virtualization resources

%package        virt-api
Summary:        Kubevirt API server
Group:          System/Packages

%description    virt-api
The virt-api package provides the kubernetes API extension for kubevirt

%package        container-disk
Summary:        Container disk for kubevirt
Group:          System/Packages

%description    container-disk
The containter-disk package provides a container disk functionality for kubevirt

%package        virt-controller
Summary:        Controller for kubevirt
Group:          System/Packages

%description    virt-controller
The virt-controller package provides a controller for kubevirt

%package        virt-exportproxy
Summary:        Export proxy for kubevirt
Group:          System/Packages

%description    virt-exportproxy
The virt-exportproxy package provides a proxy for kubevirt to pass
requests to virt-exportserver

%package        virt-exportserver
Summary:        Export server for kubevirt
Group:          System/Packages

%description    virt-exportserver
The virt-exportserver package provides an http server for kubevirt to
serve the data of VirtualMachineExport resource in different formats

%package        virt-handler
Summary:        Handler component for kubevirt
Group:          System/Packages

%description    virt-handler
The virt-handler package provides a handler for kubevirt

%package        virt-launcher
Summary:        Launcher component for kubevirt
Group:          System/Packages
# Starting from v1.1.0, KubeVirt ships /usr/bin/virt-tail which conflicts with
# the respective guestfs tool.
Conflicts:      guestfs-tools

%description    virt-launcher
The virt-launcher package provides a launcher for kubevirt

%package        virt-operator
Summary:        Operator component for kubevirt
Group:          System/Packages

%description    virt-operator
The virt-opertor package provides an operator for kubevirt CRD

%package        pr-helper-conf
Summary:        Configuration files for persistent reservation helper
Group:          System/Packages

%description    pr-helper-conf
The pr-helper-conf package provides configuration files for persistent
reservation helper

%package        sidecar-shim
Summary:        Sidecar shim for kubevirt hook sidecars
Group:          System/Packages

%description    sidecar-shim
The sidecar-shim package provides the sidecar shim binary for kubevirt.
It handles gRPC communication between hook sidecars and the main
virt-launcher container, allowing custom modifications to VM definitions.

%package        tests
Summary:        Kubevirt functional tests
Group:          System/Packages

%description    tests
The package provides Kubevirt end-to-end tests.

%prep
%autosetup -p1 -n kubevirt-openvmm-%{srctag}

%build
mkdir -p go/src/kubevirt.io go/pkg
ln -s ../../../ go/src/kubevirt.io/kubevirt
export GOPATH=${PWD}/go
export GOFLAGS="-buildmode=pie"
cd ${GOPATH}/src/kubevirt.io/kubevirt
env \
KUBEVIRT_GO_BASE_PKGDIR="${GOPATH}/pkg" \
KUBEVIRT_VERSION=%{version} \
KUBEVIRT_SOURCE_DATE_EPOCH="$(date -r LICENSE +%s)" \
KUBEVIRT_GIT_COMMIT='%{sha}' \
KUBEVIRT_GIT_VERSION='v%{version}' \
KUBEVIRT_GIT_TREE_STATE="clean" \
build_tests="true" \
./hack/build-go.sh install \
    cmd/virt-api \
    cmd/virt-chroot \
    cmd/virt-controller \
    cmd/virt-exportproxy \
    cmd/virt-exportserver \
    cmd/virt-freezer \
    cmd/virt-handler \
    cmd/virt-launcher \
    cmd/virt-launcher-monitor \
    cmd/virt-operator \
    cmd/virt-probe \
    cmd/virt-tail \
    cmd/virtctl \
    cmd/sidecars \
    %{nil}

env DOCKER_PREFIX=$reg_path DOCKER_TAG=%{version}-%{release} KUBEVIRT_NO_BAZEL=true ./hack/build-manifests.sh

%install
mkdir -p %{buildroot}%{_bindir}

install -p -m 0755 _out/cmd/container-disk-v2alpha/container-disk %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virtctl/virtctl %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-api/virt-api %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-controller/virt-controller %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-chroot/virt-chroot %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-exportproxy/virt-exportproxy %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-exportserver/virt-exportserver %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-handler/virt-handler %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-launcher/virt-launcher %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-launcher-monitor/virt-launcher-monitor %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-freezer/virt-freezer %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-probe/virt-probe %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-tail/virt-tail %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/virt-operator/virt-operator %{buildroot}%{_bindir}/
install -p -m 0755 _out/tests/tests.test %{buildroot}%{_bindir}/virt-tests
install -p -m 0755 cmd/virt-launcher/node-labeller/node-labeller.sh %{buildroot}%{_bindir}/
install -p -m 0755 _out/cmd/sidecars/sidecars %{buildroot}%{_bindir}/sidecar-shim

# Install network stuff
mkdir -p %{buildroot}%{_datadir}/kube-virt/virt-handler
install -p -m 0644 cmd/virt-handler/nsswitch.conf %{buildroot}%{_datadir}/kube-virt/virt-handler/

# Persistent reservation helper configuration files
mkdir -p %{buildroot}%{_datadir}/kube-virt/pr-helper
install -p -m 0644 cmd/pr-helper/multipath.conf %{buildroot}%{_datadir}/kube-virt/pr-helper/

# Configuration files for libvirt
mkdir -p %{buildroot}%{_datadir}/kube-virt/virt-launcher
install -p -m 0644 cmd/virt-launcher/virtqemud.conf %{buildroot}%{_datadir}/kube-virt/virt-launcher
install -p -m 0644 cmd/virt-launcher/qemu.conf %{buildroot}%{_datadir}/kube-virt/virt-launcher

# Temporary OpenVMM firmware and UEFI templates until their long-term
# packaging design is implemented.
%ifarch x86_64
mkdir -p %{buildroot}/openvmm
tar -xOf %{SOURCE1} ./FV/MSVM.fd > %{buildroot}/openvmm/MSVM.fd
chmod 0644 %{buildroot}/openvmm/MSVM.fd
install -D -p -m 0644 %{SOURCE2} %{buildroot}/openvmm/uefi-templates/x64.json
install -D -p -m 0644 %{SOURCE3} %{buildroot}/openvmm/uefi-templates/x64-confidential.json
%endif

%files virtctl
%license LICENSE
%doc README.md
%{_bindir}/virtctl

%files virt-api
%license LICENSE
%doc README.md
%{_bindir}/virt-api

%files container-disk
%license LICENSE
%doc README.md
%{_bindir}/container-disk

%files virt-controller
%license LICENSE
%doc README.md
%{_bindir}/virt-controller

%files virt-exportproxy
%license LICENSE
%doc README.md
%{_bindir}/virt-exportproxy

%files virt-exportserver
%license LICENSE
%doc README.md
%{_bindir}/virt-exportserver

%files virt-handler
%license LICENSE
%doc README.md
%dir %{_datadir}/kube-virt
%{_datadir}/kube-virt/virt-handler
%{_bindir}/virt-handler
%{_bindir}/virt-chroot

%files virt-launcher
%license LICENSE
%doc README.md
%dir %{_datadir}/kube-virt
%dir %{_datadir}/kube-virt/virt-launcher
%{_bindir}/virt-launcher
%{_bindir}/virt-launcher-monitor
%{_bindir}/virt-freezer
%{_bindir}/virt-probe
%{_bindir}/virt-tail
%{_bindir}/node-labeller.sh
%{_datadir}/kube-virt/virt-launcher
%ifarch x86_64
%dir /openvmm
/openvmm/MSVM.fd
%dir /openvmm/uefi-templates
/openvmm/uefi-templates/x64.json
/openvmm/uefi-templates/x64-confidential.json
%endif

%files virt-operator
%license LICENSE
%doc README.md
%{_bindir}/virt-operator

%files pr-helper-conf
%license LICENSE
%doc README.md
%dir %{_datadir}/kube-virt
%dir %{_datadir}/kube-virt/pr-helper
%{_datadir}/kube-virt/pr-helper/multipath.conf

%files sidecar-shim
%license LICENSE
%doc README.md
%{_bindir}/sidecar-shim

%files tests
%license LICENSE
%doc README.md
%dir %{_datadir}/kube-virt
%{_bindir}/virt-tests

%changelog
* Thu Dec 24 2026 Kanishk Bansal <kanbansal@microsoft.com> - 1.9.0-6
- Bump to rebuild with updated glibc

* Fri Dec 18 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.0-5
- Patch for CVE-2026-85280

* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.0-4
- Patch for CVE-2026-97047, CVE-2026-97044

* Fri Nov 20 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.0-3
- Patch for CVE-2026-84304, CVE-2026-13318, CVE-2026-123876

* Sat Nov 07 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 1.9.0-2
- Patch for CVE-2026-97032, CVE-2026-78663, CVE-2026-78660, CVE-2026-78659, CVE-2026-56852, CVE-2026-39821, CVE-2026-33814, CVE-2026-13622, CVE-2026-83530, CVE-2026-78669

* Mon Oct 26 2026 Harshit Gupta <guptaharshit@microsoft.com> - 1.9.0-1
- License verified
- Add temporary x86 OpenVMM firmware and UEFI templates
- Original version for Azure Linux
