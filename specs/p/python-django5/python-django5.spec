## START: Set by rpmautospec
## (rpmautospec version 0.8.3)
## RPMAUTOSPEC: autorelease, autochangelog
%define autorelease(e:s:pb:n) %{?-p:0.}%{lua:
    release_number = 1;
    base_release_number = tonumber(rpm.expand("%{?-b*}%{!?-b:1}"));
    print(release_number + base_release_number - 1);
}%{?-e:.%{-e*}}%{?-s:.%{-s*}}%{!?-n:%{?dist}}
## END: Set by rpmautospec

# This spec file has been modified by azldev to include build configuration overlays.
# Do not edit manually; changes may be overwritten.

# Main Django, i.e. whether this is the main Django version in the distribution
# that owns /usr/bin/django-admin and other unique paths
# based on Python packaging, see e.g. python3.13
%if 0%{?fedora} >= 42 && 0%{?fedora} < 44
%bcond main_django 1
%else
%bcond main_django 0
%endif

# This allows to build the package without tests, e.g. when bootstrapping new Python version
%bcond tests    1

%if 0%{?python3_version_nodots} >= 315
# some tests currently fail
%bcond all_tests 0
%else
%bcond all_tests 1
%endif

%if %{defined fedora} && 0%{?fedora} <= 44
%bcond old_setuptools 1
%else
%bcond old_setuptools 0
%endif

Version: 5.2.20
%global major_ver %(echo %{version} | cut -d. -f1)
Name:           python-django%{major_ver}

Release:        %autorelease
Summary:        A high-level Python Web framework

# Django: BSD-3-Clause
# Bundled Python code: PSF-2.0
# Font Awesome font: OFL-1.1
# Font Awesome icons: MIT
# jquery, select2, xregexp: MIT
# gis/gdal: BSD-3-Clause
# gis/geos: BSD-3-Clause
License:        BSD-3-Clause AND PSF-2.0 AND MIT AND OFL-1.1
URL:            https://www.djangoproject.com/
Source:         %{pypi_source django}
Source:         %{name}.rpmlintrc

# conditional patches: >= 1000
# revert setuptools requirement back to 77.0.3 for F43/F44 compatibility
Patch1001:      django-allow-setuptools-ge-77.diff

BuildArch:      noarch

%global _description %{expand:
Django is a high-level Python Web framework that encourages rapid
development and a clean, pragmatic design. It focuses on automating as
much as possible and adhering to the DRY (Don't Repeat Yourself)
principle.}

%description %_description


%if %{with main_django}
%global pkgname python3-django
%else
%global pkgname python3-django%{major_ver}
%endif

%package -n %{pkgname}-bash-completion
Summary:        Bash completion files for Django
BuildRequires:  bash-completion
Requires:       bash-completion

# Make sure this replaces any other Django bash-completion package
Provides:       python-django-bash-completion-impl
Conflicts:      python-django-bash-completion-impl

%description -n %{pkgname}-bash-completion
This package contains the Bash completion files form Django high-level
Python Web framework.


%package -n %{pkgname}-doc
Summary:        Documentation for Django
# Font Awesome: CC-BY-4.0, OFL-1.1, MIT
License:        BSD-3-Clause AND CC-BY-4.0 AND OFL-1.1 AND MIT
Suggests:       %{pkgname} = %{version}-%{release}
BuildRequires:  make

# Make sure this replaces any other Django doc package
Provides:       python-django-doc-impl
Conflicts:      python-django-doc-impl

%description -n %{pkgname}-doc
This package contains the documentation for the Django high-level
Python Web framework.


%package -n %{pkgname}
Summary:        A high-level Python Web framework

Recommends:     (%{pkgname}-bash-completion = %{version}-%{release} if bash-completion)

BuildRequires:  python3-devel
BuildRequires:  python3-asgiref

# see django/contrib/admin/static/admin/js/vendor/
Provides:       bundled(jquery) = 3.7.1
Provides:       bundled(select2) = 4.0.13
Provides:       bundled(xregexp) = 5.1.1

# Make sure this replaces any other Django package
Provides:       python-django-impl
Conflicts:      python-django-impl

%description -n %{pkgname} %_description

%prep
%autosetup -N -n django-%{version}
#autopatch -p1 -M 999
%if %{with old_setuptools}
%autopatch -p1 1001
%endif

# hard-code python3 in django-admin
pushd django
for file in conf/project_template/manage.py-tpl ; do
    sed -i "s/\/env python/\/python3/" $file ;
done
popd

# Use non optimised psycopg for tests
# Not available in Fedora
sed -i 's/psycopg\[binary\]>=3\.1\.8/psycopg>=3.1.8/' tests/requirements/postgres.txt

# Remove unnecessary test BRs
sed -i '/^pywatchman\b/d' tests/requirements/py3.txt
sed -i '/^tzdata$/d' tests/requirements/py3.txt

# Remove deps on code checkers/linters
sed -i '/^black\b/d' tests/requirements/py3.txt
sed -i '/^black\b/d' docs/requirements.txt
sed -i '/^blacken-docs\b/d' docs/requirements.txt

%generate_buildrequires
%pyproject_buildrequires -r %{?with_tests:tests/requirements/{py3,postgres,mysql,oracle}.txt} docs/requirements.txt

%build
%pyproject_wheel


%install
%pyproject_install
%pyproject_save_files django

# build documentation
(cd docs && mkdir djangohtml && mkdir -p _build/{doctrees,html} && make html)
mkdir -p %{buildroot}%{_docdir}/python3-django-doc
cp -ar docs/_build/html/* %{buildroot}%{_docdir}/python3-django-doc/

# install man pages (for the main executable only)
mkdir -p %{buildroot}%{_mandir}/man1/
cp -p docs/man/* %{buildroot}%{_mandir}/man1/

# install bash completion script
mkdir -p %{buildroot}%{bash_completions_dir}
install -m 0644 -p extras/django_bash_completion \
  %{buildroot}%{bash_completions_dir}/django-admin

for file in manage.py ; do
   ln -s django-admin.py %{buildroot}%{bash_completions_dir}/$file
done

# remove .po files
find %{buildroot} -name "*.po" | xargs rm -f
sed -i '/.po$/d' %{pyproject_files}

%check
# many contrib modules assume a configured app, "Requested setting INSTALLED_APPS..."
# the rest needs optional dependencies
%{pyproject_check_import \
    -e 'django.contrib.*' \
    -e 'django.core.serializers.pyyaml' \
    -e 'django.db.backends.mysql*' \
    -e 'django.db.backends.oracle*' \
    -e 'django.db.backends.postgresql*'}

%if %{with tests}
cd %{_builddir}/django-%{version}
export PYTHONPATH=$(pwd)
cd tests

%if %{with all_tests}
%{python3} runtests.py --settings=test_sqlite --verbosity=2
%else
%{python3} runtests.py --settings=test_sqlite --verbosity=2 -k "%{shrink:
    not admin_scripts.tests.CommandDBOptionChoiceTests.test_invalid_choice_db_option
    and not admin_views.test_templatetags.AdminTemplateTagsTest.test_inclusion_admin_node_deferred_annotation
    and not template_tests.test_library.InclusionTagRegistrationTests.test_inclusion_tag_deferred_annotation
    and not template_tests.test_library.SimpleBlockTagRegistrationTests.test_simple_block_tag_deferred_annotation
    and not template_tests.test_library.SimpleTagRegistrationTests.test_tag_deferred_annotation
    and not template_tests.test_parser.ParserTests.test_filter_deferred_annotation
    and not utils_tests.test_html.TestUtilsHtml.test_strip_tags
}"
%endif
%endif

%files -n %{pkgname}-bash-completion
%{bash_completions_dir}/*

%files -n %{pkgname}-doc
%doc %{_docdir}/python3-django-doc/*
%license LICENSE
%license %{_docdir}/python3-django-doc/_static/fontawesome/LICENSE.txt

%files -n %{pkgname} -f %{pyproject_files}
%doc AUTHORS README.rst
%doc %{python3_sitelib}/django/contrib/admin/static/admin/img/README.txt
%license %{python3_sitelib}/django/contrib/admin/static/admin/css/vendor/select2/LICENSE-SELECT2.md
%license %{python3_sitelib}/django/contrib/admin/static/admin/img/LICENSE
%license %{python3_sitelib}/django/contrib/admin/static/admin/js/vendor/jquery/LICENSE.txt
%license %{python3_sitelib}/django/contrib/admin/static/admin/js/vendor/select2/LICENSE.md
%license %{python3_sitelib}/django/contrib/admin/static/admin/js/vendor/xregexp/LICENSE.txt
%license %{python3_sitelib}/django/contrib/gis/gdal/LICENSE
%license %{python3_sitelib}/django/contrib/gis/geos/LICENSE
%{_bindir}/django-admin
%{_mandir}/man1/django-admin.1*


%changelog
## START: Generated by rpmautospec
* Tue Dec 08 2026 Kanishk Bansal <kbkanishk975@gmail.com> - 5.2.20-1
- fix(python-django5): upgrade to 5.2.20 to address CVE-2026-115868,
  CVE-2026-119642, CVE-2026-124827, CVE-2026-125673, CVE-2026-127929,
  CVE-2026-132092, CVE-2026-132809

* Fri Nov 13 2026 Kanishk Bansal <kanbansal@microsoft.com> - 5.2.18-3
- fix(python-django5): upgrade to 5.2.19 to address CVEs

* Fri Nov 06 2026 Kanishk Bansal <kanbansal@microsoft.com> - 5.2.18-2
- fix(python-django5): upgrade to 5.2.18 to address CVEs

* Thu Oct 08 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.18-1
- Update to version 5.2.18; Resolves: rhbz#2546600
- Fixes CVE-2026-77050 [low]: Potential denial-of-service vulnerability in
  get_supported_language_variant()
- Fixes CVE-2026-84429 [moderate]: Potential denial-of-service
  vulnerability in HTTP header parsing
- Fixes CVE-2026-87890 [moderate]: Potential request forgery via spatial
  lookup byte values
- Fixes CVE-2026-87975 [moderate]: Privilege abuse in model formsets with
  editable primary keys

* Mon Oct 05 2026 Dan Streetman <ddstreet@ieee.org> - 5.2.17-3
- chore: update 'lock' files and render changed components

* Wed Sep 09 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.17-2
- Rebase setuptools patch and retarget to F43 and F44

* Wed Sep 09 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.17-1
- Update to version 5.2.17; Resolves: rhbz#2511083
- Fixes CVE-2026-15307 [high]: Server-side file-write and request forgery
  via spatial lookups
- Fixes CVE-2026-15337 [low]: Potential denial-of-service vulnerability in
  check_for_language()
- Fixes CVE-2026-15830 [moderate]: Potential denial-of-service
  vulnerability via nested geometry collections
- Fixes CVE-2026-15920 [moderate]: Potential cross-site scripting via
  URLField values in the admin

* Thu Jul 16 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.16-1
- Update to version 5.2.16; Resolves RHBZ#2497734
- Fixes three low-severity CVEs
- CVE-2026-48588: Potential exposure of private data via cached Set-Cookie
  response
- CVE-2026-53877: Heap buffer over-read in GDALRaster
- CVE-2026-53878: Header injection possibility since DomainNameValidator
  accepted newlines in input

* Thu Jul 16 2026 Fedora Release Engineering <releng@fedoraproject.org> - 5.2.15-6
- Rebuilt for https://fedoraproject.org/wiki/Fedora_45_Mass_Rebuild

* Fri Jun 19 2026 Miro Hrončok <miro@hroncok.cz> - 5.2.15-5
- Heavily reduce the list of skipped tests

* Sat Jun 06 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.15-4
- Remove dump of disabled tests from the end of the spec

* Sat Jun 06 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.15-3
- Disable failing tests on Python 3.15

* Fri Jun 05 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.15-2
- Rebuilt for Python 3.15

* Fri Jun 05 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.15-1
- Update to version 5.2.15; Resolves RHBZ#2484354
- Fixes five low-severity CVEs
- CVE-2026-6873: Signed cookie salt namespace collision
- CVE-2026-7666: Potential unencrypted email transmission via STARTTLS in
  the SMTP backend
- CVE-2026-8404: Potential exposure of private data via case-sensitive
  Cache-Control directives
- CVE-2026-35193: Potential exposure of private data via missing Vary:
  Authorization
- CVE-2026-48587: Potential exposure of private data via whitespace padding
  in Vary header

* Fri Jun 05 2026 Python Maint <python-maint@redhat.com> - 5.2.14-3
- Rebuilt for Python 3.15

* Thu Jun 04 2026 Python Maint <python-maint@redhat.com> - 5.2.14-2
- Bootstrap for Python 3.15

* Tue May 12 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.14-1
- Update to version 5.2.14; Resolves RHBZ#2444117
- Fixes CVE-2026-5766: Potential denial-of-service vulnerability in ASGI
  requests via file upload limit bypass
- Fixes CVE-2026-35192: Session fixation via public cached pages and
  SESSION_SAVE_EVERY_REQUEST
- Fixes CVE-2026-6907: Potential exposure of private data due to incorrect
  handling of Vary: * in UpdateCacheMiddleware
- Fixes CVE-2026-3902: ASGI header spoofing via underscore/hyphen
  conflation
- Fixes CVE-2026-4277: Privilege abuse in GenericInlineModelAdmin
- Fixes CVE-2026-4292: Privilege abuse in ModelAdmin.list_editable
- Fixes CVE-2026-33033: Potential denial-of-service vulnerability in
  MultiPartParser via base64-encoded file upload
- Fixes CVE-2026-33034: Potential denial-of-service vulnerability in ASGI
  requests via memory upload limit bypass
- Fixes CVE-2026-25674: Potential incorrect permissions on newly created
  file system objects

* Wed Aug 19 2026 reuben olinsky <reubeno@users.noreply.github.com> - 5.2.11-4
- build: mass rebuild auto-bumpable components

* Wed Aug 19 2026 reuben olinsky <reubeno@users.noreply.github.com> - 5.2.11-3
- build: mass rebuild auto-bumpable components

* Thu Apr 30 2026 Daniel McIlvaney <damcilva@microsoft.com> - 5.2.11-2
- feat: introduce deterministic commit resolution via Azure Linux lock file

* Thu Feb 19 2026 Michel Lind <salimma@fedoraproject.org> - 5.2.11-1
- Update to version 5.2.11; Resolves: RHBZ#2427483
- `python-django5` is now the alternate `python3-django5` on Fedora 44+,
  `python3-django` is now Django 6.x
- Fixes CVE-2025-13473: Username enumeration through timing difference in
  mod_wsgi authentication handler
- Fixes CVE-2025-14550: Potential denial-of-service vulnerability via
  repeated headers when using ASGI
- Fixes CVE-2026-1207: Potential SQL injection via raster lookups on
  PostGIS
- Fixes CVE-2026-1285: Potential denial-of-service vulnerability in
  django.utils.text.Truncator HTML methods
- Fixes CVE-2026-1287: Potential SQL injection in column aliases via
  control characters
- Fixes CVE-2026-1312: Potential SQL injection via QuerySet.order_by and
  FilteredRelation
- Fixed a bug in Django 5.2 where data exceeding max_length was silently
  truncated by QuerySet.bulk_create() on PostgreSQL
- Fixed a bug where management command colorized help (introduced in Python
  3.14) ignored the --no-color option and the DJANGO_COLORS setting

* Sat Jan 17 2026 Fedora Release Engineering <releng@fedoraproject.org> - 5.2.9-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_44_Mass_Rebuild

* Mon Dec 08 2025 Michel Lind <salimma@fedoraproject.org> - 5.2.9-1
- Update to version 5.2.9
- Fixes CVE-2025-13372: Potential SQL injection in FilteredRelation column
  aliases on PostgreSQL
- Fixes CVE-2025-64460: Potential denial-of-service vulnerability in XML
  Deserializer
- Fixes CVE-2025-64459: Potential SQL injection via _connector keyword
  argument (5.2.8)
- Fixes CVE-2025-59681: Potential SQL injection in QuerySet.annotate(),
  alias(), aggregate(), and extra() on MySQL and MariaDB (5.2.7)
- Fixes CVE-2025-59682: Potential partial directory-traversal via
  archive.extract() (5.2.7)
- Fixes CVE-2025-57833: Potential SQL injection in FilteredRelation column
  aliases (5.2.6)

* Fri Sep 19 2025 Python Maint <python-maint@redhat.com> - 5.2.4-4
- Rebuilt for Python 3.14.0rc3 bytecode

* Fri Aug 15 2025 Python Maint <python-maint@redhat.com> - 5.2.4-3
- Rebuilt for Python 3.14.0rc2 bytecode

* Fri Jul 25 2025 Fedora Release Engineering <releng@fedoraproject.org> - 5.2.4-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_43_Mass_Rebuild

* Mon Jul 21 2025 Michel Lind <salimma@fedoraproject.org> - 5.2.4-1
- Update to version 5.2.4
- Skip test_strip_tags and test_parsing_errors on Python 3.14; Fixes:
  RHBZ#2374042

* Mon Jul 21 2025 Python Maint <python-maint@redhat.com> - 5.2.2-3
- Unbootstrap for Python 3.14

* Wed Jun 18 2025 Python Maint <python-maint@redhat.com> - 5.2.2-2
- Bootstrap for Python 3.14.0b3 bytecode

* Mon Jun 09 2025 Michel Lind <salimma@fedoraproject.org> - 5.2.2-1
- Update to 5.2.2
- Fixes CVE-2025-32873: Denial-of-service possibility in strip_tags()
- Fixes CVE-2025-48432: Potential log injection via unescaped request path

* Tue Jun 03 2025 Python Maint <python-maint@redhat.com> - 5.1.8-4
- Bootstrap for Python 3.14

* Mon May 26 2025 Karolina Surma <ksurma@redhat.com> - 5.1.8-3
- Enable compatibility with Python 3.14+

* Wed May 14 2025 Lumir Balhar <lbalhar@redhat.com> - 5.1.8-2
- Remove upper limit from setuptools version

* Fri Apr 04 2025 Michel Lind <salimma@fedoraproject.org> - 5.1.8-1
- Update to 5.1.8
- On Windows, this fixes CVE-2025-27556. Mentioning for compleness
- Fixes a regression in Django 5.1.7 affecting
  LogEntryManager.log_actions() - #36234
- Remove legacy symlinks

* Wed Mar 19 2025 Tomáš Hrnčiar <thrnciar@redhat.com> - 5.1.7-2
- Adjust patch to allow setuptools <77

* Sat Mar 08 2025 Michel Lind <salimma@fedoraproject.org> - 5.1.7-1
- Update to version 5.1.7; Fixes: RHBZ#2350881
- Fix for CVE-2025-26699: Potential denial-of-service vulnerability in
  django.utils.text.wrap()

* Sat Feb 15 2025 Michel Lind <salimma@fedoraproject.org> - 5.1.6-1
- Initial package; Resolves: RHBZ#2345877
## END: Generated by rpmautospec
