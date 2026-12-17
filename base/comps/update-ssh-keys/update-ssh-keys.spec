%bcond check 1

# prevent library files from being installed
%global cargo_install_lib 0

Name:           update-ssh-keys
Version:        0.7.0
Release:        %autorelease
Summary:        Utility for managing OpenSSH authorized public keys

SourceLicense:  Apache-2.0
# Apache-2.0
# Apache-2.0 OR MIT
# Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT
# MIT
# MIT OR Apache-2.0
# Unlicense OR MIT
License:        Apache-2.0 AND MIT AND (Apache-2.0 OR MIT) AND (Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT) AND (Unlicense OR MIT)
# LICENSE.dependencies contains a full license breakdown

URL:            https://github.com/flatcar/update-ssh-keys
Source:         %{url}/archive/v%{version}/%{name}-%{version}.tar.gz

BuildRequires:  cargo-rpm-macros >= 26

%description
update-ssh-keys manages the OpenSSH authorized public keys of a user. It
keeps named sets of keys under ~/.ssh/authorized_keys.d, can add, delete and
disable them, and writes the result to ~/.ssh/authorized_keys.

%prep
%autosetup -p1
%cargo_prep

%generate_buildrequires
%cargo_generate_buildrequires

%build
%cargo_build
%{cargo_license_summary}
%{cargo_license} > LICENSE.dependencies

%install
%cargo_install

%if %{with check}
%check
%cargo_test
%endif

%files
%license LICENSE
%license NOTICE
%license LICENSE.dependencies
%doc README.md
%{_bindir}/update-ssh-keys

%changelog
%autochangelog
