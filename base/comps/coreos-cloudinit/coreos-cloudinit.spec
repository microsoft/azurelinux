Name:           coreos-cloudinit
Version:        1.14.0
Release:        %autorelease
Summary:        Simple configuration tool for Flatcar Container Linux
License:        Apache-2.0
URL:            https://github.com/flatcar/coreos-cloudinit

%global commit 1c1d7f4ae6b933350d7fd36e882dda170123cccc
%global shortcommit %(echo %{commit} | cut -c1-7)

Source0:        https://github.com/flatcar/coreos-cloudinit/archive/%{commit}.tar.gz#/%{name}-%{version}-%{shortcommit}.tar.gz
Source1:        test_systemd_scriptlets.py
Patch0:         0001-skipped-TestWriteEnvFilePermFailure-test.patch
BuildRequires:  azurelinux-rpm-config
BuildRequires:  golang
BuildRequires:  python3
BuildRequires:  systemd-rpm-macros
Requires:       shadow-utils >= 4.1.5.1

%description
coreos-cloudinit enables a user to customize Flatcar Container Linux machines
by providing either a cloud-config document or an executable script through
user-data.

%prep
%autosetup -p1 -n %{name}-%{commit}

%build
export GO111MODULE=on
export GOFLAGS="-mod=vendor"
go build -ldflags "-X main.version=%{version}" -v -o %{name} .

%check
export GO111MODULE=on
export GOFLAGS="-mod=vendor"
# The upstream VMware datasource tests are only supported on amd64.
sed -i '/package vmware/i\/\/go:build amd64\n' datasource/vmware/vmware_test.go
go test ./...
rpmspec -P %{_specdir}/%{name}.spec > %{name}.expanded.spec
python3 %{SOURCE1} %{name}.expanded.spec %{buildroot}%{_unitdir}

%install
install -D -m 0755 %{name} %{buildroot}%{_bindir}/%{name}

if [ -d units ]; then
    install -d %{buildroot}%{_udevrulesdir}
    for f in units/*.rules; do
        [ -f "$f" ] && install -m 0644 "$f" %{buildroot}%{_udevrulesdir}/
    done

    install -d %{buildroot}%{_unitdir}
    for ext in mount path service target; do
        for f in units/*.${ext}; do
            [ -f "$f" ] && install -m 0644 "$f" %{buildroot}%{_unitdir}/
        done
    done

    install -d %{buildroot}%{_unitdir}/multi-user.target.wants
    ln -sf ../user-config.target %{buildroot}%{_unitdir}/multi-user.target.wants/user-config.target
fi

%post
%systemd_post system-config.target user-config.target

%preun
if [ "$1" -eq 0 ] && [ -d /run/systemd/system ]; then
    # Stop watchers before their services so they cannot reactivate a removed binary.
    systemctl stop 'user-cloudinit@*.path' || :
    systemctl stop 'user-cloudinit@*.service' 'system-cloudinit@*.service' \
        user-cloudinit-proc-cmdline.service user-config-ovfenv.service \
        user-configdrive.service user-configvirtfs.service || :
fi
%systemd_preun system-config.target user-config.target

%postun
%systemd_postun system-config.target user-config.target

%files
%license LICENSE NOTICE
%doc README.md
%{_bindir}/coreos-cloudinit
%{_udevrulesdir}/90-configdrive.rules
%{_udevrulesdir}/90-ovfenv.rules
%{_unitdir}/media-configdrive.mount
%{_unitdir}/media-configvirtfs.mount
%{_unitdir}/media-ovfenv.mount
%{_unitdir}/system-cloudinit@.service
%{_unitdir}/system-config.target
%{_unitdir}/user-cloudinit-proc-cmdline.service
%{_unitdir}/user-cloudinit@.path
%{_unitdir}/user-cloudinit@.service
%{_unitdir}/user-config-ovfenv.service
%{_unitdir}/user-config.target
%{_unitdir}/user-configdrive.service
%{_unitdir}/user-configvirtfs.service
%{_unitdir}/multi-user.target.wants/user-config.target

%changelog
%autochangelog
