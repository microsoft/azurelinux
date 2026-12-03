%define _enable_debug_package 0
%global debug_package %{nil}
%define __os_install_post %{_libdir}/rpm/brp-compress %{nil}
Summary:        Correct, reproducible, and fast builds for everyone.
Name:           bazel
Version:        6.5.0
Release:        3%{?dist}
License:        ASL 2.0
Vendor:         Microsoft Corporation
Distribution:   Azure Linux
URL:            https://bazel.io/
# do not use the github tar.gz use the ...-dist.zip instead
Source0:        https://github.com/bazelbuild/%{name}/releases/download/%{version}/%{name}-%{version}-dist.zip
Patch0:         fix-bazel-version-check.patch
Patch1:         0001-JDK17.patch
Patch2:         CVE-2024-7254.patch
Patch3:         CVE-2026-124851.patch
Patch4:         CVE-2026-90852.patch
Patch5:         CVE-2026-90560.patch
Patch6:         CVE-2026-87795.patch
Patch7:         CVE-2026-87824.patch
Patch8:         CVE-2026-110259.patch
Patch9:         CVE-2026-89045.patch
Patch10:        CVE-2026-110257.patch
Patch11:        CVE-2025-0838.patch
Patch12:        CVE-2023-32732.patch
BuildRequires:  build-essential
BuildRequires:  libstdc++
BuildRequires:  libstdc++-devel
BuildRequires:  msopenjdk-17
BuildRequires:  python3
BuildRequires:  unzip
BuildRequires:  zip
BuildRequires:  perl-Digest-SHA
Requires:       msopenjdk-17



%description
A fast, scalable, multi-language and extensible build system.

%prep
%autosetup -p1 -c -n %{name}-%{version} -N
%patch -P 0 -p1
%patch -P 1 -p1

# Manual patching for CVE-2024-7254
# Patch the bundled Protobuf sources and update the prebuilt Java classes
# used to bootstrap Bazel.
protobuf_archive=derived/distdir/v3.19.6.tar.gz
protobuf_source=unpacked_protobuf-3.19.6
protobuf_lite_jar=derived/jars/com_google_protobuf/java/core/liblite.jar
protobuf_classes=unpacked_protobuf-classes

echo "Manually Patching $protobuf_archive for CVE-2024-7254"
mkdir "$protobuf_source"
tar -xzf "$protobuf_archive" -C "$protobuf_source"
patch -p1 -d "$protobuf_source/protobuf-3.19.6" < %{PATCH2}

# The full runtime delegates its common parsing implementation to liblite.jar.
# Recompile and replace the affected classes so Bazel's bootstrap Java tools
# do not retain the vulnerable implementation.
echo "Manually Patching $protobuf_lite_jar for CVE-2024-7254"
export JAVA_HOME=$(find %{_libdir}/jvm -maxdepth 1 -type d -name "msopenjdk*" -print -quit)
mkdir "$protobuf_classes"
"$JAVA_HOME/bin/javac" -source 11 -target 11 \
    -cp "$protobuf_lite_jar" \
    -d "$protobuf_classes" \
    "$protobuf_source/protobuf-3.19.6/java/core/src/main/java/com/google/protobuf/ArrayDecoders.java" \
    "$protobuf_source/protobuf-3.19.6/java/core/src/main/java/com/google/protobuf/CodedInputStream.java" \
    "$protobuf_source/protobuf-3.19.6/java/core/src/main/java/com/google/protobuf/InvalidProtocolBufferException.java" \
    "$protobuf_source/protobuf-3.19.6/java/core/src/main/java/com/google/protobuf/MessageSchema.java" \
    "$protobuf_source/protobuf-3.19.6/java/core/src/main/java/com/google/protobuf/MessageSetSchema.java" \
    "$protobuf_source/protobuf-3.19.6/java/core/src/main/java/com/google/protobuf/UnknownFieldSchema.java"
find "$protobuf_classes" -type f -exec touch -d '@1262304000' {} +
(
    cd "$protobuf_classes"
    "$JAVA_HOME/bin/jar" uf "$OLDPWD/$protobuf_lite_jar" \
        $(find com -type f -name '*.class' -print | sort)
)

# Repack deterministically, then update Bazel's distdir integrity declaration
# so the patched archive is accepted as com_google_protobuf.
find "$protobuf_source/protobuf-3.19.6" -type f -exec touch -d '@0' {} +
(
    cd "$protobuf_source"
    tar --sort=name --format=gnu --owner=0 --group=0 --numeric-owner \
        --mtime='@0' -cf - protobuf-3.19.6 | gzip -n > "$OLDPWD/$protobuf_archive.new"
)
mv "$protobuf_archive.new" "$protobuf_archive"
protobuf_sha256=$(sha256sum "$protobuf_archive" | cut -d' ' -f1)
protobuf_original_sha256=9a301cf94a8ddcb380b901e7aac852780b826595075577bb967004050c835056
if ! grep -Fq "$protobuf_original_sha256" distdir_deps.bzl; then
    echo "Missing expected Protobuf archive checksum in distdir_deps.bzl" >&2
    exit 1
fi
sed -i "s/$protobuf_original_sha256/$protobuf_sha256/" \
    distdir_deps.bzl
echo "Patched Protobuf archive sha256: $protobuf_sha256"
rm -rf "$protobuf_source" "$protobuf_classes"

# Manual patching for CVE-2026-110257 and CVE-2026-110259
# Patch ASM's source archive and rebuild the affected bytecode used by Bazel.
asm_dir=third_party/asm
asm_source_jar="$asm_dir/asm-9.2-sources.jar"
asm_binary_jar="$asm_dir/asm-9.2.jar"
asm_source=unpacked_asm-9.2
asm_classes=unpacked_asm-classes

echo "Manually Patching $asm_binary_jar for CVE-2026-110259"
mkdir "$asm_source" "$asm_classes"
unzip -q "$asm_source_jar" -d "$asm_source"
patch -p5 -d "$asm_source" < %{PATCH10}
patch -p5 -d "$asm_source" < %{PATCH8}
"$JAVA_HOME/bin/javac" --release 8 -cp "$asm_binary_jar" \
    -d "$asm_classes" \
    "$asm_source/org/objectweb/asm/ClassReader.java" \
    "$asm_source/org/objectweb/asm/ClassWriter.java"
find "$asm_classes" -type f -exec touch -d '@1262304000' {} +
(
    cd "$asm_classes"
    "$JAVA_HOME/bin/jar" uf "$OLDPWD/$asm_binary_jar" \
        $(find org -type f -name '*.class' -print | sort)
)
find "$asm_source" -type f -exec touch -d '@1262304000' {} +
(
    cd "$asm_source"
    "$JAVA_HOME/bin/jar" uf "$OLDPWD/$asm_source_jar" \
        $(find org -type f -name '*.java' -print | sort)
)
rm -rf "$asm_source" "$asm_classes"

# Manual patching for CVE-2023-32732
grpc_archive=derived/distdir/v1.47.0.tar.gz
grpc_source=unpacked_grpc-1.47.0
grpc_original_sha256=271bdc890bf329a8de5b65819f0f9590a5381402429bca37625b63546ed19e54

echo "Manually Patching $grpc_archive for CVE-2023-32732"
mkdir "$grpc_source"
tar -xzf "$grpc_archive" -C "$grpc_source"
patch -p1 -d "$grpc_source/grpc-1.47.0" < %{PATCH12}
find "$grpc_source" -type f -exec touch -d '@0' {} +
(
    cd "$grpc_source"
    tar --sort=name --format=gnu --owner=0 --group=0 --numeric-owner \
        --mtime='@0' -cf - grpc-1.47.0 | gzip -n > "$OLDPWD/$grpc_archive.new"
)
mv "$grpc_archive.new" "$grpc_archive"
grpc_sha256=$(sha256sum "$grpc_archive" | cut -d' ' -f1)
if ! grep -Fq "$grpc_original_sha256" distdir_deps.bzl; then
    echo "Missing expected gRPC archive checksum in distdir_deps.bzl" >&2
    exit 1
fi
sed -i "s/$grpc_original_sha256/$grpc_sha256/" distdir_deps.bzl
echo "Patched gRPC archive sha256: $grpc_sha256"
rm -rf "$grpc_source"

# Manual patching for CVE-2025-0838
absl_archive=derived/distdir/20230802.0.tar.gz
absl_source=unpacked_abseil-cpp-20230802.0
absl_original_sha256=59d2976af9d6ecf001a81a35749a6e551a335b949d34918cfade07737b9d93c5

echo "Manually Patching $absl_archive for CVE-2025-0838"
mkdir "$absl_source"
tar -xzf "$absl_archive" -C "$absl_source"
patch -p1 -d "$absl_source/abseil-cpp-20230802.0" < %{PATCH11}
find "$absl_source" -type f -exec touch -d '@0' {} +
(
    cd "$absl_source"
    tar --sort=name --format=gnu --owner=0 --group=0 --numeric-owner \
        --mtime='@0' -cf - abseil-cpp-20230802.0 | gzip -n > "$OLDPWD/$absl_archive.new"
)
mv "$absl_archive.new" "$absl_archive"
absl_sha256=$(sha256sum "$absl_archive" | cut -d' ' -f1)
if ! grep -Fq "$absl_original_sha256" distdir_deps.bzl; then
    echo "Missing expected Abseil archive checksum in distdir_deps.bzl" >&2
    exit 1
fi
sed -i "s/$absl_original_sha256/$absl_sha256/" distdir_deps.bzl
echo "Patched Abseil archive sha256: $absl_sha256"
rm -rf "$absl_source"

# Manual patching for CVE-2026-124851, CVE-2026-87795,
# CVE-2026-87824, CVE-2026-89045, and the CVE-2026-90852 context fix.
zstd_jni_archive=derived/distdir/v1.5.2-3.zip
zstd_jni_unpack=unpacked_zstd-jni-1.5.2-3
zstd_jni_source="$zstd_jni_unpack/zstd-jni-1.5.2-3"
zstd_jni_native="$zstd_jni_source/src/main/native"
zstd_jni_jar=derived/jars/zstd-jni/libzstd-jni.jar

echo "Manually Patching $zstd_jni_archive for CVE-2026-124851"
unzip -q "$zstd_jni_archive" -d "$zstd_jni_unpack"
patch -p1 -d "$zstd_jni_source" < %{PATCH3}
echo "Manually Patching $zstd_jni_archive for CVE-2026-90852"
patch -p1 -d "$zstd_jni_source" < %{PATCH4}
echo "Manually Patching $zstd_jni_archive for CVE-2026-90560"
patch -p1 -d "$zstd_jni_source" < %{PATCH5}
echo "Manually Patching $zstd_jni_archive for CVE-2026-87795"
patch -p1 -d "$zstd_jni_source" < %{PATCH6}
echo "Manually Patching $zstd_jni_archive for CVE-2026-87824"
patch -p1 -d "$zstd_jni_source" < %{PATCH7}
echo "Manually Patching $zstd_jni_archive for CVE-2026-89045"
patch -p1 -d "$zstd_jni_source" < %{PATCH9}

# Rebuild the native library and Java classes used by the bootstrap JAR.
echo "Manually Patching $zstd_jni_jar for the zstd-jni patches"
cc -std=c99 -O2 -fPIC -shared -pthread \
    -DZSTD_LEGACY_SUPPORT=4 -DZSTD_MULTITHREAD=1 \
    -I"$JAVA_HOME/include" -I"$JAVA_HOME/include/linux" \
    -I"$zstd_jni_native" -I"$zstd_jni_native/common" \
    "$zstd_jni_native"/*.c "$zstd_jni_native"/*/*.c \
    "$zstd_jni_native"/decompress/*.S \
    -o "$zstd_jni_unpack/libzstd-jni.so"
"$JAVA_HOME/bin/javac" --release 11 -cp "$zstd_jni_jar" -d "$zstd_jni_unpack" \
    "$zstd_jni_source/src/main/java/com/github/luben/zstd"/Zstd{CompressCtx,DecompressCtx,DictCompress,DictDecompress,InputStreamNoFinalizer,OutputStreamNoFinalizer,DirectBufferCompressingStreamNoFinalizer,DirectBufferDecompressingStreamNoFinalizer}.java
(
    cd "$zstd_jni_unpack"
    export TZ=UTC
    zstd_jni_entries=(libzstd-jni.so com/github/luben/zstd/Zstd{CompressCtx,DecompressCtx,DictCompress,DictDecompress,InputStreamNoFinalizer,OutputStreamNoFinalizer,DirectBufferCompressingStreamNoFinalizer,DirectBufferDecompressingStreamNoFinalizer}.class)
    touch -d '@1262304000' "${zstd_jni_entries[@]}"
    zip -X -q "$OLDPWD/$zstd_jni_jar" "${zstd_jni_entries[@]}"
    find zstd-jni-1.5.2-3 -exec touch -d '@1262304000' {} +
    set -o pipefail
    find zstd-jni-1.5.2-3 -print | LC_ALL=C sort | zip -X -q "$OLDPWD/$zstd_jni_archive.new.zip" -@
)
mv "$zstd_jni_archive.new.zip" "$zstd_jni_archive"
zstd_jni_checksum=$(sha256sum "$zstd_jni_archive")
zstd_jni_sha256=$(cut -d' ' -f1 <<< "$zstd_jni_checksum")
zstd_jni_original_sha256=366009a43cfada35015e4cc40a7efc4b7f017c6b8df5cac3f87d2478027b2056
if ! grep -Fq "$zstd_jni_original_sha256" distdir_deps.bzl; then
    echo "Missing expected zstd-jni archive checksum in distdir_deps.bzl" >&2
    exit 1
fi
sed -i "s/$zstd_jni_original_sha256/$zstd_jni_sha256/" distdir_deps.bzl
echo "Patched zstd-jni archive sha256: $zstd_jni_sha256"
rm -rf "$zstd_jni_unpack"

# The prebuilt Google API client embeds its own trust store in the Bazel server.
pushd third_party/api_client
unzip -q google-api-client-1.22.0.jar com/google/api/client/googleapis/google.jks -d google-api-client-truststore
pushd google-api-client-truststore
# Alias 31 must be the exact AAA Certificate Services root removed by our CA policy.
keytool -exportcert -alias 31 -keystore com/google/api/client/googleapis/google.jks -storetype JKS -storepass notasecret -file aaa.der
echo "d7a7a0fb5d7e2731d771e9484ebcdef71d5f0c3e0a2948782bc83ee0ea699ef4  aaa.der" | sha256sum -c -
keytool -delete -alias 31 -keystore com/google/api/client/googleapis/google.jks -storetype JKS -storepass notasecret
zip -q ../google-api-client-1.22.0.jar com/google/api/client/googleapis/google.jks
popd
rm -r google-api-client-truststore
popd

%build
export JAVA_HOME=$(find %{_libdir}/jvm -name "msopenjdk*")
ln -s %{_bindir}/python3 %{_bindir}/python

EXTRA_BAZEL_ARGS="--host_javabase=@local_jdk//:jdk --tool_java_runtime_version=local_jdk --remote_download_minimal" ./compile.sh 

%install
mkdir -p %{buildroot}/%{_bindir}
cp output/bazel %{buildroot}/%{_bindir}/bazel-real
cp ./scripts/packages/bazel.sh %{buildroot}/%{_bindir}/bazel

%files
%defattr(-,root,root)
%attr(0755,root,root) %{_bindir}/bazel
%attr(0755,root,root) %{_bindir}/bazel-real

%changelog
* Fri Dec 04 2026 Sushil Sati <v-sushilsati@microsoft.com> - 6.5.0-3
- Patch bazel for CVE-2024-7254, CVE-2026-124851, CVE-2026-90852,
  CVE-2026-90560, CVE-2026-87795, CVE-2026-87824,
  CVE-2026-110259, CVE-2026-89045,
  CVE-2026-110257, CVE-2025-0838, CVE-2023-32732

* Mon Nov 16 2026 Jon Slobodzian <joslobo@microsoft.com> - 6.5.0-2
- Remove distrusted AAA Certificate Services root from the bundled Google API client trust store.

* Tue Mar 05 2024 Riken Maharjan <rmaharjan@microsoft.com> - 6.5.0-1
- Upgrade to 6.5.0
- Added msopenjdk-17 patch

* Fri Dec 09 2022 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 5.3.2-1
- Auto-upgrade to 5.3.2 - CVE-2022-3474

* Fri Dec 02 2022 Riken Maharjan <rmaharjan@microsoft.com> - 5.3.0-1
- Upgrade to 5.3.0

* Mon Oct 31 2022 CBL-Mariner Servicing Account <cblmargh@microsoft.com> - 4.2.3-1
- Upgrade to 4.2.3

* Thu Dec 16 2021 Pawel Winogrodzki <pawelwi@microsoft.com> - 4.2.1-2
- Removing the explicit %%clean stage.

* Mon Nov 29 2021 Andrew Phelps <anphel@microsoft.com> - 4.2.1-1
- Update to version 4.2.1

* Tue Sep 14 2021 Henry Li <lihl@microsoft.com> - 4.1.0-1
- Upgrade to version 4.1.0
- Remove jni-build-error patch

* Tue Jul 13 2021 Henry Li <lihl@microsoft.com> - 2.2.0-2
- Apply patch to resolve jni build error on aarch64

* Wed Jun 09 2021 Henry Li <lihl@microsoft.com> - 2.2.0-1
- Original version for CBL-Mariner
- License Verified
