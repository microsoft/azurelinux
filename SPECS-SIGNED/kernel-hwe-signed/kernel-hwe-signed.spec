%global debug_package %{nil}
%global sha512hmac bash %{_sourcedir}/sha512hmac-openssl.sh
%ifarch x86_64
%global buildarch x86_64
%endif
%ifarch aarch64
%global buildarch aarch64
%endif
%define uname_r %{version}-%{release}
Summary:        Signed Linux Kernel for %{buildarch} systems
Name:           kernel-hwe-signed-%{buildarch}
Version:        6.18.71.2
Release:        2%{?dist}
License:        GPLv2
Vendor:         Microsoft Corporation
Distribution:   Azure Linux

Group:          System Environment/Kernel
URL:            https://github.com/microsoft/CBL-Mariner-Linux-Kernel
# This package's "version" and "release" must reflect the unsigned version that
# was signed.
# An important consequence is that when making a change to this package, the
# unsigned version/release must be increased to keep the two versions consistent.
# Ideally though, this spec will not change much or at all, so the version will
# just track the unsigned package's version/release.
#
# To populate these sources:
#   1. Build the unsigned packages as normal
#   2. Sign the desired binary
#   3. Place the unsigned package and signed binary in this spec's folder
#   4. Build this spec
Source0:        kernel-hwe-%{version}-%{release}.%{buildarch}.rpm
Source1:        vmlinuz-%{uname_r}
Source2:        sha512hmac-openssl.sh
BuildRequires:  cpio
BuildRequires:  grub2-rpm-macros
BuildRequires:  openssl
BuildRequires:  sed
%{?grub2_configuration_requires}

%description
This package contains the Linux kernel package with kernel signed with the production key

%package -n     kernel-hwe
Summary:        Linux Kernel
Group:          System Environment/Kernel
Requires:       filesystem
Requires:       kmod
Requires(post): coreutils
Requires(postun): coreutils

%description -n kernel-hwe
The kernel package contains the signed Linux kernel.

%prep

%build
mkdir rpm_contents
pushd rpm_contents

# This spec's whole purpose is to inject the signed kernel binary
rpm2cpio %{SOURCE0} | cpio -idmv
cp %{SOURCE1} ./boot/vmlinuz-%{uname_r}

popd

%install
pushd rpm_contents

# Don't use * wildcard. It does not copy over hidden files in the root folder...
cp -rp ./. %{buildroot}/

popd

# Recalculate sha512hmac for FIPS
%{sha512hmac} %{buildroot}/boot/vmlinuz-%{uname_r} | sed -e "s,$RPM_BUILD_ROOT,," > %{buildroot}/boot/.vmlinuz-%{uname_r}.hmac
cp %{buildroot}/boot/.vmlinuz-%{uname_r}.hmac %{buildroot}/lib/modules/%{uname_r}/.vmlinuz.hmac

%triggerin -n kernel-hwe -- initramfs
mkdir -p %{_localstatedir}/lib/rpm-state/initramfs/pending
touch %{_localstatedir}/lib/rpm-state/initramfs/pending/%{uname_r}
echo "initrd generation of kernel %{uname_r} will be triggered later" >&2

%triggerun -n kernel-hwe -- initramfs
rm -rf %{_localstatedir}/lib/rpm-state/initramfs/pending/%{uname_r}
rm -rf /boot/initramfs-%{uname_r}.img
echo "initrd of kernel %{uname_r} removed" >&2

%postun -n kernel-hwe
%grub2_postun

%post -n kernel-hwe
/sbin/depmod -a %{uname_r}
%grub2_post

%files -n kernel-hwe
%defattr(-,root,root)
%license COPYING
/boot/System.map-%{uname_r}
/boot/config-%{uname_r}
/boot/vmlinuz-%{uname_r}
/boot/.vmlinuz-%{uname_r}.hmac
%defattr(0644,root,root)
/lib/modules/%{uname_r}/*
/lib/modules/%{uname_r}/.vmlinuz.hmac
%exclude /lib/modules/%{uname_r}/build
%exclude /lib/modules/%{uname_r}/kernel/drivers/gpu
%exclude /lib/modules/%{uname_r}/kernel/sound
%exclude /module_info.ld

%changelog
* Fri Dec 25 2026 Mitch Zhu <mitchzhu@microsoft.com> - 6.18.71.2-2
- Bump release to match kernel-hwe.

* Thu Dec 24 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.71.2-1
- Auto-upgrade to 6.18.71.2

* Thu Dec 17 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.68.1-1
- Auto-upgrade to 6.18.68.1

* Thu Dec 10 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.66.2-1
- Auto-upgrade to 6.18.66.2

* Sat Oct 17 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.57.1-1
- Auto-upgrade to 6.18.57.1

* Wed Sep 30 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.54.1-1
- Auto-upgrade to 6.18.54.1

* Tue Sep 22 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.48.1-1
- Auto-upgrade to 6.18.48.1


* Sun Dec 06 2026 Suresh Thelkar <sthelkar@microsoft.com> - 6.18.66.1-2
- Bump release to match kernel-hwe.

* Sat Dec 05 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.66.1-1
- Auto-upgrade to 6.18.66.1

* Sat Nov 21 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.64.1-1
- Auto-upgrade to 6.18.64.1

* Sat Oct 17 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.57.1-1
- Auto-upgrade to 6.18.57.1

* Wed Sep 30 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.54.1-1
- Auto-upgrade to 6.18.54.1

* Tue Sep 22 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.48.1-1
- Auto-upgrade to 6.18.48.1

* Tue Aug 25 2026 Henry Li <lihl@microsoft.com> - 6.18.43.1-2
- Bump release to match kernel-hwe.

* Mon Aug 10 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.43.1-1
- Auto-upgrade to 6.18.43.1

* Thu Jul 30 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.38.2-1
- Auto-upgrade to 6.18.38.2

* Fri Jul 10 2026 Rachel Menge <rachelmenge@microsoft.com> - 6.18.38.1-2
- Bump release to match kernel-hwe

* Tue Jul 07 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.38.1-1
- Auto-upgrade to 6.18.38.1

* Tue Jun 23 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.36.1-1
- Auto-upgrade to 6.18.36.1

* Fri May 22 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.31.1-1
- Auto-upgrade to 6.18.31.1

* Fri May 15 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.89.1-1
- Auto-upgrade to 6.12.89.1

* Fri May 08 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.87.1-1
- Auto-upgrade to 6.12.87.1

* Thu Apr 30 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.85.1-1
- Auto-upgrade to 6.12.85.1

* Thu Apr 23 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.83.1-1
- Auto-upgrade to 6.12.83.1

* Fri Mar 27 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.12.78.2-1
- Auto-upgrade to 6.12.78.2

* Fri Mar 06 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-6
- Bump to match kernel-hwe.

* Tue Feb 24 2026 Rachel Menge <rachelmenge@microsoft.com> - 6.12.57.1-5
- Bump release to match kernel-hwe

* Fri Feb 06 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-4
- Bump to match kernel-hwe.

* Mon Feb 02 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-3
- HMAC calc the kernel HWE for FIPS.

* Mon Jan 19 2026 Suresh Babu Chalamalasetty <schalam@microsoft.com> - 6.12.57.1-2
- Bump to match kernel-hwe.

* Wed Nov 05 2025 Siddharth Chintamaneni <sidchintamaneni@gmail.com> - 6.12.57.1-1
- Bump to match kernel-hwe

* Fri Oct 06 2025 Siddharth Chintamaneni <sidchintamaneni@gmail.com> - 6.12.50.2-1
- Bump to match kernel-hwe
- Adds support to x86_64

* Fri Sep 12 2025 Rachel Menge <rachelmenge@microsoft.com> - 6.12.40.1-2
- Bump to match kernel-hwe

* Fri Aug 15 2025 Siddharth Chintamaneni <sidchintamaneni@gmail.com> - 6.12.40.1-1
- Original version for Azure Linux
- License verified
