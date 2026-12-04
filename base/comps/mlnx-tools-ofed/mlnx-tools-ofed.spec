#
# Copyright (c) 2017 Mellanox Technologies. All rights reserved.
#
# This Software is licensed under one of the following licenses:
#
# 1) under the terms of the "Common Public License 1.0" a copy of which is
#    available from the Open Source Initiative, see
#    http://www.opensource.org/licenses/cpl.php.
#
# 2) under the terms of the "The BSD License" a copy of which is
#    available from the Open Source Initiative, see
#    http://www.opensource.org/licenses/bsd-license.php.
#
# 3) under the terms of the "GNU General Public License (GPL) Version 2" a
#    copy of which is available from the Open Source Initiative, see
#    http://www.opensource.org/licenses/gpl-license.php.
#
# Licensee has the right to choose one of the above licenses.
#
# Redistributions of source code must retain the above copyright
# notice and one of the license notices.
#
# Redistributions in binary form must reproduce both the above copyright
# notice, one of the license notices in the documentation
# and/or other materials provided with the distribution.
#
#

%global upstream_name mlnx-tools
%global python_dir %{_datadir}/%{upstream_name}/python
%global ofa_bundle_dir MLNX_OFED_SRC-3.6.0-070000

Summary:        Mellanox userland tools and scripts
Name:           mlnx-tools-ofed
Version:        2610.0.1
Release:        %autorelease
License:        GPL-2.0-only OR BSD-2-Clause
URL:            https://github.com/Mellanox/mlnx-tools
Source6000:     %{ofa_bundle_dir}.tgz
BuildArch:      noarch
BuildRequires:  make

%description
Source package for the Azure Linux OFED Mellanox userland tools.

%package -n mlnx-tools
Summary:        Mellanox userland tools and scripts
Requires:       ethtool
Requires:       iproute
Requires:       pciutils
Obsoletes:      mlnx-tools-ofed < %{version}-%{release}
Obsoletes:      mlnx-ofa_kernel < 5.4, mlnx_en-utils < 5.4

%description -n mlnx-tools
Mellanox userland tools and scripts

%prep
tar -xf %{SOURCE6000}
_mlnx_tools_srpm=$(find %{ofa_bundle_dir} -name 'mlnx-tools-%{version}-1.src.rpm' -print -quit)
if [ -z "$_mlnx_tools_srpm" ]; then
    echo "ERROR: mlnx-tools source RPM not found inside %{SOURCE6000}" >&2
    exit 1
fi
rpm2cpio "$_mlnx_tools_srpm" | cpio -idm './mlnx-tools-%{version}.tar.gz'
rm -rf %{ofa_bundle_dir}
tar -xf mlnx-tools-%{version}.tar.gz
%setup -T -D -n %{upstream_name}-%{version}

%install
export PKG_VERSION="%{version}"
# AZL: sbin is merged into bin; install everything under %%{_sbindir} (/usr/bin).
%make_install SBIN_DIR=%{_sbindir} SBIN_TDIR=%{_sbindir}
install -d %{buildroot}/etc/mellanox/hugepages.d

%files -n mlnx-tools
%defattr(-,root,root,-)
%license LICENSE COPYING
%doc doc/*
%{_sbindir}/sysctl_perf_tuning
%{_sbindir}/mlnx_bf_configure
%{_sbindir}/mlnx-sf
%{_sbindir}/doca-hugepages
%{_bindir}/mlnx_dump_parser
%{_bindir}/mlnx_perf
%{_bindir}/mlnx_qos
%{_bindir}/mlx_fs_dump
%{_bindir}/tc_wrap.py
%{_sbindir}/cma_roce_mode
%{_sbindir}/cma_roce_tos
%{_sbindir}/common_irq_affinity.sh
%{_sbindir}/compat_gid_gen
%{_sbindir}/mlnx_affinity
%{_sbindir}/mlnxofedctl
%{_sbindir}/set_irq_affinity_bynode.sh
%{_sbindir}/set_irq_affinity_cpulist.sh
%{_sbindir}/set_irq_affinity.sh
%{_sbindir}/show_counters
%{_sbindir}/show_gids
%{_sbindir}/show_irq_affinity_hints.sh
%{_sbindir}/show_irq_affinity.sh
%{_sbindir}/ib2ib_setup
%{_sbindir}/mlnx_tune
%{_mandir}/man8/*.8*
%{python_dir}/dcbnetlink.py*
%{python_dir}/netlink.py*
/lib/udev/mlnx_bf_udev
/etc/mellanox/hugepages.d

%changelog
%autochangelog
