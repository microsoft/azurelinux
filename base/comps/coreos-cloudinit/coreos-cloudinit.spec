Name:           coreos-cloudinit
Version:        1.14.0
Release:        %autorelease
Summary:        Simple configuration tool for Flatcar Container Linux
License:        Apache-2.0
URL:            https://github.com/flatcar/coreos-cloudinit

%global commit 1c1d7f4ae6b933350d7fd36e882dda170123cccc
%global shortcommit %(echo %{commit} | cut -c1-7)

Source0:        https://github.com/flatcar/coreos-cloudinit/archive/%{commit}.tar.gz#/%{name}-%{version}-%{shortcommit}.tar.gz
Patch0:         0001-skipped-TestWriteEnvFilePermFailure-test.patch
BuildRequires:  azurelinux-rpm-config
BuildRequires:  golang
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
    for u in system-config.service user-config.target; do
        if [ -f "%{buildroot}%{_unitdir}/$u" ]; then
            ln -sf ../$u %{buildroot}%{_unitdir}/multi-user.target.wants/$u
        fi
    done
fi

%post
%systemd_post system-config.service

%preun
%systemd_preun system-config.service

%postun
%systemd_postun system-config.service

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
