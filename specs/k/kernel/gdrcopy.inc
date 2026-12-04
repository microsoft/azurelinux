# gdrcopy.inc — GDRCopy userspace and prebuilt gdrdrv kernel module
#
# The kmod RPM NVR encodes GDRCopy and kernel versions:
# kmod-gdrcopy-<gdrcopy>-<kernel-version>.<kernel-release>
# Userspace releases also include the kernel version/release to keep RPMs
# unique across kernel builds in Koji.

# =========================================================================
# Phase: package — userspace and per-kernel subpackage declarations
# =========================================================================
%if "%{_kmod_phase}" == "package" && %{with_up_base}

%ifarch x86_64 aarch64
%global _azl_kver %{version}
%global _azl_krel %{release}

%package -n gdrcopy
Summary:        Low-latency GPU memory copy library
License:        MIT
Version:        %{gdrcopy_version}
Release:        %{_azl_kver}.%{_azl_krel}
%global version %{_azl_kver}
%global release %{_azl_krel}
Requires:       nvidia-driver-cuda-libs%{?_isa} = %{nvidia_open_version}

%description -n gdrcopy
GDRCopy provides low-overhead userspace mappings of NVIDIA GPU memory for
CPU-driven copies using GPUDirect RDMA facilities.

%package -n gdrcopy-devel
Summary:        Development files for GDRCopy
License:        MIT
Version:        %{gdrcopy_version}
Release:        %{_azl_kver}.%{_azl_krel}
%global version %{_azl_kver}
%global release %{_azl_krel}
Requires:       gdrcopy%{?_isa} = %{gdrcopy_version}-%{_azl_kver}.%{_azl_krel}

%description -n gdrcopy-devel
Headers and linker files for applications that use the GDRCopy API.

%package -n kmod-gdrcopy
Summary:        GDRCopy kernel module for NVIDIA driver %{nvidia_open_version} and kernel %{KVERREL}
License:        MIT OR GPL-2.0-only
Version:        %{gdrcopy_version}
Release:        %{_azl_kver}.%{_azl_krel}
%global version %{_azl_kver}
%global release %{_azl_krel}
AutoReq:        no
Provides:       gdrcopy-kmod = %{gdrcopy_version}
Provides:       kmod-gdrcopy-uname-r = %{KVERREL}
Requires:       %{name}-core-uname-r = %{KVERREL}
Requires:       kmod-nvidia-open = %{nvidia_open_version}-%{_azl_kver}.%{_azl_krel}
Requires:       nvidia-kmod-common = %{nvidia_open_version}
Requires(post): kmod
Requires(preun): systemd
Requires(postun): kmod
Requires(postun): systemd

%description -n kmod-gdrcopy
The GDRCopy gdrdrv kernel module built for NVIDIA open driver
%{nvidia_open_version} and kernel %{KVERREL}.
%endif

%endif

# =========================================================================
# Phase: prep — extract GDRCopy source
# =========================================================================
%if "%{_kmod_phase}" == "prep" && %{with_up_base}

%ifarch x86_64 aarch64
pushd %{_builddir}
tar -xf %{SOURCE6010}
popd
%endif

%endif

# =========================================================================
# Phase: build — build libgdrapi and gdrdrv
# =========================================================================
%if "%{_kmod_phase}" == "build" && %{with_up_base}

%ifarch x86_64 aarch64
%{log_msg "Building GDRCopy %{gdrcopy_version} for NVIDIA %{nvidia_open_version} and kernel %{KVERREL}"}
pushd %{_builddir}/gdrcopy-%{gdrcopy_version}
# AZL: only build libgdrapi + the kernel module; the upstream tests/ tree
# (gdrcopy_sanity) requires proprietary CUDA driver/runtime headers and is
# intentionally not built here.
# The gdrdrv Makefile's feature probes cannot see this in-tree kernel, so the
# results are forced below; Linux 6.18's class_create() takes no owner argument,
# hence HAVE_CLASS_CREATE_WITH_MODULE is left empty.
%{__make} %{?_smp_mflags} lib
pushd src/gdrdrv
%{__make} %{?_smp_mflags} \
    KVER="%{KVERREL}" \
    KDIR="%{_builddir}/kernel-%{tarfile_release}/linux-%{KVERREL}" \
    NVIDIA_SRC_DIR="%{_builddir}/open-gpu-kernel-modules-%{nvidia_open_version}/kernel-open/nvidia" \
    NVIDIA_IS_OPENSOURCE=y \
    HAVE_VM_FLAGS_SET=y \
    HAVE_PROC_OPS=y \
    HAVE_CLASS_CREATE_WITH_MODULE= \
    MAKE_PARAMS="CONFIG_OBJTOOL_WERROR="
popd
popd
%endif

%endif

# =========================================================================
# Phase: install — install userspace and the unsigned module into buildroot
# =========================================================================
%if "%{_kmod_phase}" == "install" && %{with_up_base}

%ifarch x86_64 aarch64
pushd %{_builddir}/gdrcopy-%{gdrcopy_version}
%{__make} lib_install \
    DESTDIR=%{buildroot} \
    prefix=%{_prefix} \
    libdir=%{_libdir}
install -D -m 0644 src/gdrdrv/gdrdrv.ko \
    %{buildroot}/lib/modules/%{KVERREL}/extra/gdrcopy/gdrdrv.ko
install -D -m 0644 LICENSE \
    %{buildroot}%{_datadir}/licenses/gdrcopy/LICENSE
install -D -m 0644 LICENSE \
    %{buildroot}%{_datadir}/licenses/kmod-gdrcopy-%{KVERREL}/LICENSE
# gdrdrv is autoloaded by modules-load.d; udev and the modprobe.d install
# hook create /dev/gdrdrv.
install -D -m 0644 packages/modules-load.d/gdrdrv.conf \
    %{buildroot}/usr/lib/modules-load.d/gdrdrv.conf
install -D -m 0644 packages/udev/rules.d/70-gdrdrv.rules \
    %{buildroot}/usr/lib/udev/rules.d/70-gdrdrv.rules
install -D -m 0644 packages/modprobe.d/gdrdrv.conf \
    %{buildroot}/usr/lib/modprobe.d/gdrdrv.conf
install -D -m 0755 scripts/gdrdrv_devnode.sh \
    %{buildroot}%{_libexecdir}/gdrcopy/gdrdrv_devnode.sh
popd
%endif

%endif

# =========================================================================
# Phase: files — scriptlets and file lists
# =========================================================================
%if "%{_kmod_phase}" == "files" && %{with_up_base}

%ifarch x86_64 aarch64
%post -n kmod-gdrcopy
%{_sbindir}/depmod -a %{KVERREL} &> /dev/null || :
# Remove the legacy service when upgrading from an older package.
if [ -e /usr/bin/systemctl ]; then
    /usr/bin/systemctl disable --now gdrcopy >/dev/null 2>&1 || :
fi
%{_sbindir}/modprobe -rq gdrdrv >/dev/null 2>&1 || :
%{_sbindir}/modprobe gdrdrv || :

%preun -n kmod-gdrcopy
# Upstream unloads unconditionally; on upgrade that unloads the module the new %post just loaded.
if [ "$1" -eq 0 ]; then
    %{_sbindir}/modprobe -rq gdrdrv || :
    if [ -e /usr/bin/systemctl ]; then
        /usr/bin/systemctl disable --now gdrcopy >/dev/null 2>&1 || :
    fi
fi

%postun -n kmod-gdrcopy
%{_sbindir}/depmod -a %{KVERREL} || :
/usr/bin/systemctl daemon-reload >/dev/null 2>&1 || :

%files -n gdrcopy
%license %{_datadir}/licenses/gdrcopy/LICENSE
%{_libdir}/libgdrapi.so.*

%files -n gdrcopy-devel
%{_includedir}/gdrapi.h
%{_includedir}/gdrconfig.h
%{_libdir}/libgdrapi.so

%files -n kmod-gdrcopy
%license %{_datadir}/licenses/kmod-gdrcopy-%{KVERREL}/LICENSE
/lib/modules/%{KVERREL}/extra/gdrcopy/gdrdrv.ko.%{compext}
/usr/lib/modules-load.d/gdrdrv.conf
/usr/lib/udev/rules.d/70-gdrdrv.rules
/usr/lib/modprobe.d/gdrdrv.conf
%{_libexecdir}/gdrcopy/gdrdrv_devnode.sh
%endif

%endif
