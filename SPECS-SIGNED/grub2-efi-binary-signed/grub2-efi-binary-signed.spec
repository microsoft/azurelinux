%global debug_package %{nil}
%global efidir BOOT
%ifarch x86_64
%global buildarch x86_64
%global grubefiname grubx64.efi
%global grubpxeefiname grubx64-noprefix.efi
%endif
%ifarch aarch64
%global buildarch aarch64
%global grubefiname grubaa64.efi
%global grubpxeefiname grubaa64-noprefix.efi
%endif
Summary:        Signed GRand Unified Bootloader for %{buildarch} systems
Name:           grub2-efi-binary-signed-%{buildarch}
Version:        2.06
Release:        29%{?dist}
License:        GPLv3+
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
URL:            https://www.gnu.org/software/grub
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
Source0:        grub2-efi-binary-%{version}-%{release}.%{buildarch}.rpm
Source1:        grub2-efi-binary-noprefix-%{version}-%{release}.%{buildarch}.rpm
Source2:        %{grubefiname}
Source3:        %{grubpxeefiname}

%description
This package contains the GRUB EFI image signed for secure boot. The package is
specifically created for installing on %{buildarch} systems

%package -n     grub2-efi-binary
Summary:        GRand Unified Bootloader
Group:          Applications/System
Requires:       grub2-tools-minimal = %{version}-%{release}
Recommends:     shim >= 15.8-3
Conflicts:      shim < 15.8-3

# Some distros split 'grub2' into more subpackages. For now we're bundling it all together
# inside the default package and adding these 'Provides' to make installation more user-friendly
# for people used to other distributions.
%ifarch x86_64
Provides:       grub2-efi-x64 = %{version}-%{release}
%endif

%description -n grub2-efi-binary
This package contains the GRUB EFI image signed for secure boot. The package is
specifically created for installing on %{buildarch} systems

%package -n     grub2-efi-binary-noprefix
Summary:        GRand Unified Bootloader
Group:          Applications/System
Requires:       grub2-tools-minimal = %{version}-%{release}
Recommends:     shim >= 15.8-3
Conflicts:      shim < 15.8-3

%description -n grub2-efi-binary-noprefix
This package contains the GRUB EFI image with no prefix directory set and is signed for secure boot. The package is
specifically created for installing on %{buildarch} systems

%prep

%build

%install
mkdir -p %{buildroot}/boot/efi/EFI/%{efidir}
cp %{SOURCE2} %{buildroot}/boot/efi/EFI/%{efidir}/%{grubefiname}
cp %{SOURCE3} %{buildroot}/boot/efi/EFI/%{efidir}/%{grubpxeefiname}

%files -n grub2-efi-binary
/boot/efi/EFI/%{efidir}/%{grubefiname}

%files -n grub2-efi-binary-noprefix
/boot/efi/EFI/%{efidir}/%{grubpxeefiname}

%changelog
* Wed Dec 09 2026 Lynsey Rydberg <lyrydber@microsoft.com> - 2.06-29
- Bump release number to match grub release

* Tue Sep 29 2026 Lynsey Rydberg <lyrydber@microsoft.com> - 2.06-28
- Bump release number to match grub release

* Wed Mar 04 2026 Lynsey Rydberg <lyrydber@microsoft.com> - 2.06-27
- Bump release number to match grub release

* Mon Nov 24 2025 Akhila Guruju <v-guakhila@microsoft.com> - 2.06-26
- Bump release number to match grub release

* Tue Jun 17 2025 Kshitiz Godara <kgodara@microsoft.com> - 2.06-25
- Bump release number to match grub release

* Mon Jun 02 2025 Jyoti Kanase <v-jykanase@microsoft.com> - 2.06-24
- Bump release number to match grub release

* Thu Apr 17 2025 Kavya Sree Kaitepalli <kkaitepalli@microsoft.com> - 2.06-23
- Bump release number to match grb release

* Sun Nov 10 2024 Chris Co <chrco@microsoft.com> - 2.06-22
- Set efidir location to BOOT for eventual use in changing to "azurelinux"

* Mon Oct 28 2024 Chris Co <chrco@microsoft.com> - 2.06-21
- Bump release number to match grub release

* Tue Aug 13 2024 Daniel McIlvaney <damcilva@microsoft.com> - 2.06-20
- Move grub2-rpm-macros to the azurelinux-rpm-macros package

* Wed Jun 12 2024 George Mileka <gmileka@microsoft.com> - 2.06-19
- disable code optimization for ip checksum calculation

* Mon Apr 15 2024 Dan Streetman <ddstreet@microsoft.com> - 2.06-18
- update grub to sbat 4

* Wed Mar 20 2024 Cameron Baird <cameronbaird@microsoft.com> - 2.06-17
- Bump release number to match grub release number

* Wed Mar 07 2024 Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com> - 2.06-16
- Bumping release version to match with `grub2` release version

* Tue Mar 05 2024 Cameron Baird <cameronbaird@microsoft.com> - 2.06-15
- Bump release number to match grub release number

* Thu Jan 25 10:55:03 EST 2024 Dan Streetman <ddstreet@ieee.org> - 2.06-14
- match grub2 version

* Mon Nov 27 2023 Cameron Baird <cameronbaird@microsoft.com> - 2.06-13
- Bump release number to match grub release number

* Wed Oct 18 2023 Gary Swalling <gaswal@microsoft.com> - 2.06-12
- Bump release number to match grub release number

* Tue Aug 29 2023 Cameron Baird <cameronbaird@microsoft.com> - 2.06-11
- Bump release number to match grub release number

* Thu Jun 08 2023 Daniel McIlvaney <damcilva@microsoft.com> - 2.06-10
- CVE-2022-3775

* Wed Apr 05 2023 Andy Zaugg <azaugg@linkedin.com> - 2.06-9
- Adding XFS support to GRUB

* Thu Dec 29 2022 Mykhailo Bykhovtsev <mbykhovtsev@microsoft@microsoft.com> - 2.06-8
- Fix CVE-2022-2601 (Mykhailo Bykhovtsev <mbykhovtsev@microsoft.com>).

* Thu Sep 08 2022 Zhichun Wan <zhichunwan@microsoft.com> - 2.06-7
- Bump release number to match grub release number

* Thu Jul 28 2022 Minghe Ren <mingheren@microsoft.com> - 2.06-6
- Bump release number to match grub release number

* Tue Jul 19 2022 Henry Li <lihl@microsoft.com> - 2.06-5
- Bump release number to match grub release number

* Fri Jul 08 2022 Henry Li <lihl@microsoft.com> - 2.06-4
- Bump release number to match grub release number
- Add grub2-efi-binary-noprefix subpackage for the additional efi binary with no prefix directory set

* Mon Feb 28 2022 Henry Li <lihl@microsoft.com> - 2.06-3
- Bump release number to match grub release number

* Thu Feb 17 2022 Andrew Phelps <anphel@microsoft.com> - 2.06-2
- Bump release number to match grub release number

* Wed Feb 09 2022 Chris Co <chrco@microsoft.com> - 2.06-1
- Update to 2.06

* Tue Feb 08 2022 Chris Co <chrco@microsoft.com> - 2.06~rc1-8
- Bump release number to match grub release number
- License verified

* Tue Sep 14 2021 Andrew Phelps <anphel@microsoft.com> - 2.06~rc1-7
- Update release to be aligned with unsigned version.

* Tue Jul 20 2021 Pawel Winogrodzki <pawelwi@microsoft.com> - 2.06~rc1-6
- Update release to be aligned with unsigned version.
- Adding 'Provides' for 'grub2-efi-x64'.

* Tue May 25 2021 Thomas Crain <thcrain@microsoft.com> - 2.06~rc1-5
- Update release to be aligned with unsigned version

* Fri Apr 16 2021 Chris Co <chrco@microsoft.com> - 2.06~rc1-4
- Commonize to one spec instead of having a spec per arch
- Define a new grub2-efi-binary subpackage which contains the signed collateral

* Fri Apr 02 2021 Rachel Menge <rachelmenge@microsoft.com> - 2.06~rc1-3
- Update release to be aligned with unsigned version

* Fri Mar 26 2021 Chris Co <chrco@microsoft.com> - 2.06~rc1-2
- Update release to be aligned with unsigned version

* Wed Mar 10 2021 Chris Co <chrco@microsoft.com> - 2.06~rc1-1
- Update to 2.06-rc1
- Incorporate SBAT data

* Wed Dec 23 2020 Pawel Winogrodzki <pawelwi@microsoft.com> - 2.02-26
- Updating release to be aligned with the unsigned bits.

* Tue Nov 03 2020 Pawel Winogrodzki <pawelwi@microsoft.com> - 2.02-25
- Updating release to be aligned with the unsigned bits.

* Thu Aug 13 2020 Chris Co <chrco@microsoft.com> 2.02-24
- Original version for CBL-Mariner.
