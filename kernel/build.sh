#!/usr/bin/env bash
# Run inside a disposable native Ubuntu build container matching the target.
set -euo pipefail
suite=${1:?Ubuntu suite required}
root=$(cd "$(dirname "$0")/.." && pwd)
. /etc/os-release
test "$VERSION_CODENAME" = "$suite"
test "$(dpkg --print-architecture)" = amd64
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl gnupg xz-utils zstd git \
  python3 build-essential bc bison flex gawk libssl-dev libelf-dev libdw-dev kmod \
  cpio rsync fakeroot dpkg-dev debhelper pahole pkg-config clang llvm libclang-dev \
  lz4 zlib1g-dev libzstd-dev openssl
command -v gawk >/dev/null
# Kbuild assigns tool defaults itself. Use PATH so recursive make and
# dpkg-buildpackage see the same binaries as the initial rustavailable probe.
if [ "$suite" = noble ]; then
  apt-get install -y --no-install-recommends bindgen-0.71
  ln -s "$(command -v bindgen-0.71)" /usr/local/bin/bindgen
else
  apt-get install -y --no-install-recommends bindgen
fi
export PATH="/opt/kernel-rust/bin:$PATH"
test "$(rustc --print sysroot)" = /opt/kernel-rust
export RUST_LIB_SRC=/opt/kernel-rust/lib/rustlib/src/rust/library
test -s "$RUST_LIB_SRC/core/src/lib.rs"
rustc --version --verbose
test "$(rustc --version | cut -d' ' -f2)" = "${KERNEL_RUST_VERSION:?missing Rust version}"
rustfmt --version
bindgen --version

info=$(python3 "$root/kernel/policy.py" info "$suite")
value() { python3 -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1" <<<"$info"; }
upstream=$(value upstream)
release=$(value release)
version=$(value version)
work=$(mktemp -d "$root/.kernel-build.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
export GNUPGHOME="$work/gnupg"
install -d -m 700 "$GNUPGHOME"
curl --fail --location --retry 3 --proto '=https' --proto-redir '=https' -o source.tar.xz "$(value source)"
curl --fail --location --retry 3 --proto '=https' --proto-redir '=https' -o source.tar.sign "$(value pgp)"
# Only known kernel.org release-signing primary fingerprints are accepted.
keys=(647F28654894E3BD457199BE38DBBDC86092693E E27E5D8A3403A2EF66873BBCDEA66FF797772CDC
      ABAF11C65A2970B130ABE3C479BE3E4300411886 AC2B29BD34A6AFDDB3F68F35E7BFC8EC95861109)
for key in "${keys[@]}"; do
  timeout 45s gpg --batch --keyserver hkps://keyserver.ubuntu.com --recv-keys "$key" || true
done
xz -dc source.tar.xz | gpg --batch --status-fd=1 --verify source.tar.sign - > signature-status
python3 - signature-status "${keys[@]}" <<'PY'
import sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
if any(line.startswith(('[GNUPG:] REVKEYSIG ', '[GNUPG:] EXPKEYSIG ', '[GNUPG:] BADSIG ')) for line in lines):
    raise SystemExit('Rejected revoked, expired or bad release signature')
valid=[line.split() for line in lines if line.startswith('[GNUPG:] VALIDSIG ')]
allowed=set(sys.argv[2:])
if not any(row[2] in allowed or row[-1] in allowed for row in valid):
    raise SystemExit('Kernel source not signed by an approved kernel.org release key')
PY
tar -xJf source.tar.xz
rm source.tar.xz source.tar.sign
cd "linux-$upstream"
cp "$root/kernel/elementary-amd64.config" .config
scripts/kconfig/merge_config.sh -m .config "$root/kernel/desktop.config"
# Canonical's private packaging paths are absent in vanilla kernel.org tarballs.
# Preserve module signing, but use Kbuild's generated build-local key.
scripts/config --set-str SYSTEM_TRUSTED_KEYS '' --set-str SYSTEM_REVOCATION_KEYS '' \
  --set-str MODULE_SIG_KEY 'certs/signing_key.pem' --set-str LOCALVERSION "${release#"$upstream"}" \
  --disable LOCALVERSION_AUTO --disable DEBUG_INFO_COMPRESSED_NONE --enable DEBUG_INFO_COMPRESSED_ZLIB
export LOCALVERSION=''
export KBUILD_BUILD_USER=soltros KBUILD_BUILD_HOST=github-actions DEBFULLNAME=Soltros DEBEMAIL=packages@soltros.info
export KDEB_PKGVERSION="$version" KDEB_CHANGELOG_DIST="$suite" KDEB_SOURCENAME=linux-upstream
# Retain BTF/debug information in the kernel while avoiding enormous separate dbg DEBs.
export DEB_BUILD_PROFILES=pkg.linux-upstream.nokerneldbg
export DEB_BUILD_OPTIONS="parallel=$(nproc)"
make rustavailable
make olddefconfig
python3 "$root/kernel/policy.py" check-profile .config
make -s syncconfig
test "$(make -s kernelrelease)" = "$release"
# Fail instead of silently losing core baseline hardware, boot or toolchain options.
for config in CONFIG_X86_64=y CONFIG_MODULES=y CONFIG_BLK_DEV_INITRD=y CONFIG_EFI_STUB=y \
  CONFIG_EXT4_FS=y CONFIG_DRM_AMDGPU=m CONFIG_DRM_I915=m CONFIG_CIFS=m \
  CONFIG_BTRFS_FS=m CONFIG_RUST=y CONFIG_DEBUG_INFO_BTF=y CONFIG_MODULE_SIG=y; do
  grep -Fx "$config" .config
done
make -j"$(nproc)" bindeb-pkg
mkdir -p "$root/dist-kernel"
# Never publish linux-libc-dev or debug-symbol packages, which could replace system headers.
for name in "linux-image-$release" "linux-headers-$release"; do
  found=()
  for deb in "$work/"*.deb; do
    if [ "$(dpkg-deb -f "$deb" Package)" = "$name" ]; then found+=("$deb"); fi
  done
  test "${#found[@]}" -eq 1
  cp "${found[0]}" "$root/dist-kernel/"
done
meta="$work/meta"
mkdir -p "$meta/DEBIAN"
cat > "$meta/DEBIAN/control" <<EOF
Package: linux-soltros-stable
Version: $version
Architecture: amd64
Maintainer: Soltros <packages@soltros.info>
Section: kernel
Priority: optional
Depends: $(value depends)
Description: Soltros stable Linux kernel and headers
 Tracks the kernel.org stable release built with the elementary OS baseline.
EOF
dpkg-deb --root-owner-group --build "$meta" "$root/dist-kernel/linux-soltros-stable_${version}_amd64.deb"
python3 "$root/kernel/policy.py" validate "$root/dist-kernel" "$suite"
apt-get --simulate --no-install-recommends install "$root/dist-kernel/"*.deb
# Record the resolved config for inspection; not an APT package.
cp .config "$root/dist-kernel/config-$release"
