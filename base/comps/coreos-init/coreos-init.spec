Name:           coreos-init
Version:        0.0.1
Release:        %autorelease
Summary:        Init scripts for Flatcar (systemd units, scripts, configs)
License:        BSD-3-Clause
URL:            https://github.com/flatcar/init
BuildArch:      noarch

%global commit 8bd8a82fb22bc46ea2cf7da94d58655e102ca26d
%global shortcommit %(echo %{commit} | cut -c1-7)

Source0:        https://github.com/flatcar/init/archive/%{commit}/init-%{commit}.tar.gz#/%{name}-%{version}-%{shortcommit}.tar.gz
Source1:        test_autologin_generator.py
Source2:        test_reset.py
Patch0:         support-UKI-mode-by-restoring-firstboot-addon.patch
Patch1:         Add-noop-sysupdate-transfer-config.patch
Patch2:         autologin-use-provisioned-user.patch

%bcond_without tests

BuildRequires:  azurelinux-rpm-config
BuildRequires:  make
BuildRequires:  openssh
BuildRequires:  rpcbind
BuildRequires:  systemd-rpm-macros
Requires:       btrfs-progs
Requires:       coreos-cloudinit
Requires:       gdisk
Requires:       jq
Requires:       logrotate
Requires:       lvm2
Requires:       parted
Requires:       rsync
Requires:       systemd >= 207

%if %{with tests}
BuildRequires:  python3
%endif

%description
System initialization content for Flatcar-style images: systemd unit files,
helper scripts, and configuration files used during early boot and provisioning.

%prep
%autosetup -p1 -n init-%{commit}

%install
%{__make} DESTDIR=%{buildroot} install

install -d %{buildroot}%{_sysconfdir}/systemd/system/rpcbind.target.wants
ln -sf %{_unitdir}/rpcbind.service %{buildroot}%{_sysconfdir}/systemd/system/rpcbind.target.wants/rpcbind.service

# These files are supplied by ignition and openssh, or generated at boot.
rm %{buildroot}%{_unitdir}/ignition-delete-config.service
rm %{buildroot}%{_unitdir}/sshd-keygen.service
rm -f %{buildroot}%{_unitdir}/multi-user.target.wants/sshd-keygen.service
rm %{buildroot}%{_sysconfdir}/issue
rm -f %{buildroot}%{_unitdir}/sysinit.target.wants/ignition-delete-config.service

find %{buildroot} -type f -o -type l \
  | sed "s|^%{buildroot}||" \
  | sort -u > %{name}.files

%check
%if %{with tests}
%{__make} test
python3 %{SOURCE1} systemd/system-generators/flatcar-autologin-generator
python3 %{SOURCE2} bin/flatcar-reset
%endif

%files -f %{name}.files
%license LICENSE NOTICE
%doc README.md

%changelog
%autochangelog
