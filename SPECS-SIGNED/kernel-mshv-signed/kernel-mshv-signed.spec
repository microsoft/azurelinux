%global debug_package %{nil}
%global sha512hmac bash %{_sourcedir}/sha512hmac-openssl.sh
%ifarch x86_64
%global buildarch x86_64
%endif
%ifarch aarch64
%global buildarch aarch64
%endif
%define uname_r %{version}-%{release}
Summary:        Signed MSHV-enabled Linux Kernel for %{buildarch} systems
Name:           kernel-mshv-signed-%{buildarch}
<<<<<<< HEAD
Version:        6.18.58.mshv6
Release:        3%{?dist}
=======
Version:        6.18.58.mshv7
Release:        1%{?dist}
>>>>>>> 79dc5ff360 ([AUTOPATCHER-kernel-mshv] kernel-mshv upgrade to version 6.18.58.mshv7 - branch fasttrack/3.0 (#21342))
License:        GPLv2
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          System Environment/Kernel
URL:            https://github.com/microsoft/CBL-Mariner-Linux-Kernel
# This spec purpose is to take an input kernel rpm and input secure-boot-signed
# kernel binary from the same build and generate a new "kernel" rpm with the
# signed kernel binary + all of the other original kernel files, triggers,
# scriptlets, requires, provides, etc.
#
# We need to ensure the kernel modules and kernel binary used are from the exact
# same build because at build time the kernel modules are signed with an
# ephemeral key that the kernel enrolls in its keyring. We enforce kernel
# module signature checking when we enable security features like kernel
# lockdown so our kernel can only load those specific kernel modules at runtime.
#
# Additionally, to complete the UEFI Secure Boot chain, we must PE-sign the
# kernel binary. Ideally we would enable secure-boot signing tools like pesign
# or sbsign to be callable from inside the rpmbuild environment, that way we can
# secure-boot sign the kernel binary during the kernel's rpmbuild. It is best
# practice to sign as soon as possible. However there are issues getting that
# secure boot signing infrastructure in place today. Hence we sign the
# resulting kernel binary and "repackage" the kernel RPM (something rpm itself
# actively tries to make sure you never do...generally for good reasons).
#
# To achive this repackaging, this spec creates a new subpackage named
# "kernel-mshv". To retain all of the initial kernel-mshv package behaviors, we make sure
# the subpackage has the same requires, provides, triggers, post steps, and
# files as the original kernel package.
#
# This specific repackaging implementation leaves room for us to enable the
# more ideal secure-boot signing flow in the future without introducing any
# sort of breaking change or new packaging. Users still install a "kernel-mshv"
# package like they normally would.
#
# Maintenance Notes:
# - This spec's "version" and "release" must reflect the unsigned version that
# was signed. An important consequence is that when making a change to this
# spec or the normal kernel spec, the other spec's version version/release must
# be increased to keep the two versions consistent.
#
# - Make sure the kernel subpackage's Requires, Provides, triggers, post/postun
# scriptlets, and files match the normal kernel-mshv spec's. The kernel subpackage
# should contain the same content as the input kernel package but replace the
# kernel binary with our signed kernel binary. Since all the requires, provides,
# etc are the same, this new kernel package can be a direct replacement for the
# normal kernel package and RPM will resolve packages with kernel dependencies
# correctly.
#
# To populate the input sources:
#   1. Build the unsigned packages as normal
#   2. Sign the desired binary
#   3. Place the unsigned package and signed binary in this spec's folder
#   4. Build this spec
Source0:        kernel-mshv-%{version}-%{release}.%{buildarch}.rpm
Source1:        vmlinuz-%{uname_r}
Source2:        sha512hmac-openssl.sh
BuildRequires:  cpio
BuildRequires:  openssl
BuildRequires:  sed

%description
This package contains the MSHV-enabled Linux kernel package with kernel-mshv signed with the production key

%package -n     kernel-mshv
Summary:        MSHV-enabled Linux Kernel
Group:          System Environment/Kernel
Requires:       filesystem
Requires:       kmod
Requires(post): coreutils
Requires(postun): coreutils
%{?grub2_configuration_requires}

%description -n kernel-mshv
The kernel package contains the signed MSHV-enabled Linux kernel.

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

%triggerin -n kernel-mshv -- initramfs
mkdir -p %{_localstatedir}/lib/rpm-state/initramfs/pending
touch %{_localstatedir}/lib/rpm-state/initramfs/pending/%{uname_r}
echo "initrd generation of kernel %{uname_r} will be triggered later" >&2

%triggerun -n kernel-mshv -- initramfs
rm -rf %{_localstatedir}/lib/rpm-state/initramfs/pending/%{uname_r}
rm -rf /boot/efi/initrd.img-%{uname_r}
echo "initrd of kernel %{uname_r} removed" >&2

%postun -n kernel-mshv
%grub2_postun

%post -n kernel-mshv
/sbin/depmod -a %{uname_r}
%grub2_post

%files -n kernel-mshv
%defattr(-,root,root)
%license COPYING
%exclude %dir /usr/lib/debug
/boot/System.map-%{uname_r}
/boot/config-%{uname_r}
/boot/vmlinuz-%{uname_r}
/boot/.vmlinuz-%{uname_r}.hmac
%ifarch x86_64
/boot/efi/vmlinuz-%{uname_r}
%endif
%config(noreplace) %{_sysconfdir}/default/grub.d/50_mariner_mshv.cfg
%config %{_sysconfdir}/grub.d/50_mariner_mshv_menuentry
%defattr(0644,root,root)
/lib/modules/%{uname_r}/*
/lib/modules/%{uname_r}/.vmlinuz.hmac
%exclude /lib/modules/%{uname_r}/build

%changelog
<<<<<<< HEAD
* Fri Dec 18 2026 Siddharth Chintamaneni <siddharthc@microsoft.com> - 6.18.58.mshv6-3
- Bump release to match kernel-mshv

* Fri Dec 18 2026 Saul Paredes <saulparedes@microsoft.com> - 6.18.58.mshv6-2
- Bump release to match kernel-mshv
- Recalculate the vmlinuz hmac files for FIPS on the signed kernel binary
=======
* Thu Dec 24 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.58.mshv7-1
- Auto-upgrade to 6.18.58.mshv7
>>>>>>> 79dc5ff360 ([AUTOPATCHER-kernel-mshv] kernel-mshv upgrade to version 6.18.58.mshv7 - branch fasttrack/3.0 (#21342))

* Fri Dec 18 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.58.mshv6-1
- Auto-upgrade to 6.18.58.mshv6

* Tue Dec 15 2026 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 6.18.58.mshv5-1
- Auto-upgrade to 6.18.58.mshv5

* Tue Nov 24 2026 Rachel Menge <rachelmenge@microsoft.com> - 6.18.58.mshv2-3
- Bump release to match kernel-mshv

* Wed Nov 04 2026 Jocelyn Berrendonner <jocelynb@microsoft.com> - 6.18.58.mshv2-2
- Bump release to match kernel-mshv

* Tue Nov 03 2026 Saul Paredes <saulparedes@microsoft.com> - 6.18.58.mshv2-1
- Upgrade to 6.18.58.mshv2, which blocks vPCI IRQ affinity changes on the nested root
  partition (as in production until migration is validated)
- Drop the memcg writeback reclaim throttle patch, now included in the release

* Tue Oct 27 2026 Saul Paredes <saulparedes@microsoft.com> - 6.18.58.mshv1-1
- Upgrade to 6.18.58.mshv1, using its Microsoft/configs mshv_defconfig
- Drop vPCI interrupt patch, replaced by the nested root IRQ re-target fix in this release
- Refresh configs with olddefconfig for new 6.18.58 Kconfig symbols
- Re-enable legacy xtables (CONFIG_NETFILTER_XTABLES_LEGACY) and the iptables, ip6tables,
  arptables and ebtables legacy tables dropped in the 6.18 upgrade (fixes iptables-legacy)
- Enable CONFIG_IFB on x86_64 so tc mirred redirects clear the receive timestamp (fixes fq
  dropping traffic redirected into Kata taps)
- Re-enable FIPS mode support (CONFIG_CRYPTO_SELFTESTS, CONFIG_CRYPTO_FIPS) dropped in the
  6.18 upgrade, with jitterentropy OSR 3 as in the kernel package
- Re-enable the LIO TCMU (CONFIG_TCM_USER2) and loopback (CONFIG_LOOPBACK_TARGET) SCSI
  targets on x86_64, dropped in the 6.18 upgrade (needed by overlaybd/tcmu-runner)
- Re-enable CONFIG_LWTUNNEL, CONFIG_LWTUNNEL_BPF and CONFIG_NET_CLS_FLOWER on x86_64, dropped in
  the 6.18 upgrade
- Re-enable the function tracer (CONFIG_FUNCTION_TRACER, dynamic ftrace) and ftrace hist,
  synthetic and user events on x86_64, dropped in the 6.18 upgrade
- Re-enable the overlayfs redirect_dir, index and metacopy defaults
  (CONFIG_OVERLAY_FS_REDIRECT_DIR/INDEX/METACOPY), dropped in the 6.18 upgrade
- Online hot-added memory by default again (CONFIG_MHP_DEFAULT_ONLINE_TYPE_ONLINE_AUTO), as
  in 6.6; the 6.18 upgrade switched the default to offline
- Re-enable the iptables NOTRACK and TRACE targets on aarch64 (=m), dropped in the
  6.18 upgrade
- Re-enable the tcrypt test module (CONFIG_CRYPTO_BENCHMARK=m, CONFIG_CRYPTO_TEST in 6.6),
  dropped in the 6.18 upgrade
- Carry "mm: vmscan: throttle memcg reclaim on writeback" from rolling-lts/kata/6.18.34.mshv3,
  dropped in 6.18.58.mshv1 (fixes memcg OOM kills of cloud-hypervisor in Kata pods)

* Wed Oct 07 2026 Saul Paredes <saulparedes@microsoft.com> - 6.18.34.mshv3-1
- Upgrade to 6.18.34.mshv3
- Enable CONFIG_CHECKPOINT_RESTORE, CONFIG_INET_RAW_DIAG and CONFIG_MSHV_GICV3_MSI

* Mon Jun 13 2026 Cameron Baird <cameronbaird@microsoft.com> - 6.6.137.mshv2-2
- Enable CONFIG_EROFS_FS and related features
- for confidentiality and snapshot/restore scenarios

* Mon Jun 08 2026 Saul Paredes <saulparedes@microsoft.com> - 6.6.137.mshv2-1
- Upgrade to 6.6.137.mshv2

* Wed May 13 2026 Saul Paredes <saulparedes@microsoft.com> - 6.6.137.mshv1-2
- Enable missing configs per customer request

* Tue May 05 2026 Saul Paredes <saulparedes@microsoft.com> - 6.6.137.mshv1-1
- Upgrade to 6.6.137.mshv1

* Mon Apr 27 2026 Saul Paredes <saulparedes@microsoft.com> - 6.6.135.mshv2-1
- Upgrade to 6.6.135.mshv2

* Mon Mar 30 2026 Cameron Baird <cameronbaird@microsoft.com> - 6.6.121.mshv1-2
- Enable CONFIG_WIREGUARD in kernel config

* Thu Feb 26 2026 Saul Paredes <saulparedes@microsoft.com> - 6.6.121.mshv1-1
- Upgrade to 6.6.121.mshv1

* Thu Feb 19 2026 Roaa Sakr <romoh@microsoft.com> - 6.6.100.mshv1-4
- Enable additional tracing in kernel config

* Mon Jan 06 2026 Roaa Sakr <romoh@microsoft.com> - 6.6.100.mshv1-3
- Enable ftrace syscalls tracing support in kernel config

* Wed Oct 22 2025 Saul Paredes <saulparedes@microsoft.com> - 6.6.100.mshv1-2
- Enable build on aarch64

* Tue Sep 09 2025 Saul Paredes <saulparedes@microsoft.com> - 6.6.100.mshv1-1
- Upgrade to 6.6.100.mshv1

* Tue May 06 2025 Manuel Huber <mahuber@microsoft.com> - 6.6.57.mshv4-1
- Upgrade to 6.6.57.mshv4

* Fri Jan 24 2025 Cameron Baird <cameronbaird@microsoft.com> - 5.15.157.mshv1-3
- Original version for Azure Linux.
- license: MIT
- License verified
