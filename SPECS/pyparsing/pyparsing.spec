Summary:        Python package with an object-oriented approach to text processing
Name:           pyparsing
Version:        3.1.1
Release:        3%{?dist}
License:        MIT
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
Group:          Development/Languages/Python
URL:            https://github.com/pyparsing/pyparsing
Source0:        https://github.com/pyparsing/pyparsing/releases/download/%{version}/%{name}-%{version}.tar.gz
BuildRequires:  python3-devel
BuildRequires:  python3-flit-core
BuildRequires:  python3-pip
BuildRequires:  python3-wheel
BuildRequires:  pyproject-rpm-macros
BuildArch:      noarch

%description
pyparsing is a module that can be used to easily and directly configure syntax
definitions for any number of text parsing applications.

%package -n     python3-pyparsing
Summary:        Python package with an object-oriented approach to text processing
Requires:       python3

%description -n python3-pyparsing
pyparsing is a module that can be used to easily and directly configure syntax
definitions for any number of text parsing applications.

%prep
%autosetup -n pyparsing-%{version}

%build
%{pyproject_wheel}

%install
%{pyproject_install}

%check
# Pin packaging to the RPM-installed version so pip does not try to
# upgrade it for virtualenv >= 21.14.6 (requires packaging >= 26.3); the
# rpm-installed copy has no RECORD file, so pip aborts with
# uninstall-no-record-file and the test tooling is never installed.
pip3 install packaging==23.2 -r tests/requirements.txt
printf 'pytest==8.4.2\nrailroad-diagrams==3.0.1\n' > test-constraints.txt
sed -i '/^\[testenv\]$/a setenv =\n    PIP_CONSTRAINT = {toxinidir}/test-constraints.txt' tox.ini
tox -e py%{python3_version_nodots}

%files -n python3-pyparsing
%defattr(-,root,root,-)
%license LICENSE
%{python3_sitelib}/*

%changelog
* Mon Dec 21 2026 Kshitiz Godara <kgodara@microsoft.com> - 3.1.1-3
- Pin pytest and railroad-diagrams test dependencies to prevent upstream API drift.

* Mon Oct 12 2026 Kanishk Bansal <kanbansal@microsoft.com> - 3.1.1-2
- Pin packaging==23.2 when pip-installing test tooling in %%check to fix
  ptest failure (uninstall-no-record-file) caused by virtualenv 21.14.6.

* Tue Feb 06 2024 Mitch Zhu <mitchzhu@microsoft.com> - 3.1.1-1
- Upgrade to 3.1.1

* Fri Feb 04 2022 Thomas Crain <thcrain@microsoft.com> - 3.0.7-1
- Upgrade to latest upstream version
- Add tests

* Wed Oct 20 2021 Thomas Crain <thcrain@microsoft.com> - 2.2.0-8
- Add license to python3 package
- Remove python2 package
- Lint spec

* Tue May 26 2020 Pawel Winogrodzki <pawelwi@microsoft.com> - 2.2.0-7
- Adding the "%%license" macro.

* Fri Apr 17 2020 Nicolas Ontiveros <niontive@microsoft.com> - 2.2.0-6
- Rename python-pyparsing to pyparsing.
- Update description.
- Update summary.

* Tue Apr 07 2020 Joe Schmitt <joschmit@microsoft.com> - 2.2.0-5
- Update URL.
- Update Source0 with valid URL.
- Remove sha1 macro.
- License verified.

* Tue Sep 03 2019 Mateusz Malisz <mamalisz@microsoft.com> - 2.2.0-4
- Initial CBL-Mariner import from Photon (license: Apache2).

* Fri Jul 21 2017 Divya Thaluru <dthaluru@vmware.com> - 2.2.0-3
- Disabled check section as tests are not available

* Tue Jun 20 2017 Dheeraj Shetty <dheerajs@vmware.com> - 2.2.0-2
- Add build dependency with python-setuptools to handle 1.0 update

* Wed Apr 05 2017 Sarah Choi <sarahc@vmware.com> - 2.2.0-1
- Update to 2.2.0 and remove build dependency with python-setuptools

* Mon Mar 13 2017 Xiaolin Li <xiaolinl@vmware.com> - 2.1.10-1
- Initial packaging for Photon
