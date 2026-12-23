Summary:        Package to create the cloud-provider-kubevirt binary.
Name:           cloud-provider-kubevirt
Version:        0.5.1
Release:        14%{?dist}
License:        ASL 2.0
URL:            https://github.com/kubevirt/cloud-provider-kubevirt/
Group:          System/Management
# The Group has been set to System/Management to mimic SPEC file of Kubevirt
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Source0:        https://github.com/kubevirt/cloud-provider-kubevirt/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
# Below is a manually created tarball, no download link.
# We're using pre-populated Go modules from this tarball, since network is disabled during build time.
# We can use the generate-source-tarball.sh script in the given folder along with the package version to build the tarball automatically.
# In case we need to re-build this file manually:
#   1. wget https://github.com/kubevirt/cloud-provider-kubevirt/archive/refs/tags/v%%{version}.tar.gz#/%%{name}-%%{version}.tar.gz -O %%{name}-%%{version}.tar.gz
#   2. tar -xf %%{name}-%%{version}.tar.gz
#   3. cd %%{name}-%%{version}
#   4. Apply golang-version-upgrade.patch
#   5. go mod edit -require=google.golang.org/grpc@v1.83.2 \
#                  -require=github.com/google/cel-go@v0.31.0 \
#                  -require=go.opentelemetry.io/otel@v1.47.0 \
#                  -require=go.opentelemetry.io/otel/sdk@v1.47.0
#   6. go mod tidy
#   7. go mod vendor
#   8. tar  --sort=name \
#           --mtime="2021-04-26 00:00Z" \
#           --owner=0 --group=0 --numeric-owner \
#           --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime \
#           -czf %%{name}-%%{version}-vendor-v4.tar.gz vendor
#
Source1:        %{name}-%{version}-vendor-v4.tar.gz
Patch0:         initialization-and-configuration-handling.patch
Patch1:         single-ip-address-for-node.patch
Patch2:         golang-version-upgrade.patch
Patch3:         instanceexists-watches-vms-instead-of-vmis.patch
Patch4:         CVE-2026-73500.patch
Patch5:         CVE-2026-37236.patch
Patch6:         CVE-2026-84445.patch
Patch7:         CVE-2026-78659.patch
Patch8:         CVE-2026-78660.patch
Patch9:         CVE-2026-78663.patch
Patch10:        CVE-2026-78669.patch
Patch11:        CVE-2026-97032.patch
Patch12:        CVE-2026-78661.patch
Patch13:        CVE-2026-97045.patch
Patch14:        CVE-2026-97044.patch
Patch15:        CVE-2026-97047.patch
<<<<<<< HEAD
Patch16:        CVE-2026-128085.patch
=======
Patch16:        CVE-2026-103657.patch
Patch17:        CVE-2026-126533.patch
>>>>>>> c26a252831 ([AutoPR- Security] Patch cloud-provider-kubevirt for CVE-2026-103657, CVE-2026-126533 [HIGH] (#20650))
%global debug_package %{nil}
BuildRequires:  golang

%define our_gopath %{_topdir}/.gopath

%description
The KubeVirt cloud-provider allows a Kubernetes cluster running 
in KubeVirt VMs (tenant cluster) to interact with KubeVirt and 
Kubernetes (infrastructure cluster) to provision, manage and 
clean up resources. For example, the cloud-provider ensures that 
zone and region labels of nodes in the tenant cluster are set 
based on the zone and region of the KubeVirt VMs in the 
infrastructure cluster. The cloud-provider also ensures 
tenant cluster services of type LoadBalancer are properly 
exposed through services in the UnderKube.

%prep
%autosetup -N
rm -rf vendor
tar -xf %{SOURCE1} --no-same-owner
%autopatch -p1

%build
export GOPATH=%{our_gopath}
export GOFLAGS="-mod=vendor"
make build

%install
mkdir -p %{buildroot}%{_bindir}

install -p -m 0755 bin/kubevirt-cloud-controller-manager %{buildroot}%{_bindir}/

%check
make test

%files
%defattr(-,root,root)
%{_bindir}/kubevirt-cloud-controller-manager

%changelog
<<<<<<< HEAD
* Mon Dec 14 2026 Akarsh Chaudhary <v-akarshc@microsoft.com> - 0.5.1-14
- Patch for CVE-2026-128085 and CVE-2026-128086
=======
* Fri Dec 18 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-14
- Patch for CVE-2026-103657, CVE-2026-126533
>>>>>>> c26a252831 ([AutoPR- Security] Patch cloud-provider-kubevirt for CVE-2026-103657, CVE-2026-126533 [HIGH] (#20650))

* Mon Dec 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-13
- Patch for CVE-2026-97047, CVE-2026-97044

* Tue Nov 24 2026 Muhammad Falak R Wani <mwani@microsoft.com> - 0.5.1-12
- Remove 'BuildRequires: golang >= 1.25' pin; the default Go toolchain satisfies it.

* Tue Nov 03 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-11
- Patch for CVE-2026-97045, CVE-2026-78661

* Tue Oct 13 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-10
- Patch for CVE-2026-97032, CVE-2026-78669, CVE-2026-78663, CVE-2026-78660, CVE-2026-78659

* Wed Sep 16 2026 Aditya Singh <v-aditysing@microsoft.com> - 0.5.1-9
- Patch for CVE-2026-83530, CVE-2026-84445, CVE-2026-84304
- Removed patch for CVE-2025-47911, CVE-2025-58190, CVE-2026-27136, CVE-2026-39821, CVE-2026-42506,
  CVE-2026-25680, CVE-2026-25681, CVE-2026-42502, CVE-2026-56852, CVE-2026-83530 

* Tue Sep 08 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-8
- Patch for CVE-2026-37236

* Fri Aug 14 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-7
- Patch for CVE-2026-73500

* Mon Jul 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-6
- Patch for CVE-2026-56852

* Mon Jun 01 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-5
- Patch for CVE-2026-42502, CVE-2026-25681, CVE-2026-25680

* Wed May 27 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-4
- Patch for CVE-2026-42506, CVE-2026-39821, CVE-2026-27136

* Wed Feb 18 2026 Azure Linux Security Servicing Account <azurelinux-security@microsoft.com> - 0.5.1-3
- Patch for CVE-2025-58190, CVE-2025-47911

* Sun Aug 31 2025 Andrew Phelps <anphel@microsoft.com> - 0.5.1-2
- Set BR for golang to < 1.25

* Tue Feb 04 2025 Sharath Srikanth Chellappa <sharathsr@microsoft.com> 0.5.1-1
- Original version for Azure Linux.
- License verified.
