#!/usr/bin/env bash
# LLVM 21 is the existing XEMU compiler; Noble's stock archive stops at LLVM 20.
# Use LLVM's signed versioned repository in the disposable build container only.
set -euo pipefail
. /etc/os-release
if [ "${VERSION_CODENAME:-}" != noble ]; then
    echo "This helper is only for Ubuntu Noble." >&2
    exit 1
fi
available=true
for package in clang-21 lld-21 llvm-21; do
    if ! apt-cache policy "$package" | grep -q 'Candidate: [^ (]'; then
        available=false
    fi
done
if [ "$available" = true ]; then
    exit 0
fi
apt-get install -y --no-install-recommends gnupg
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl --fail --silent --show-error --location https://apt.llvm.org/llvm-snapshot.gpg.key -o "$key"
fingerprints=$(gpg --batch --show-keys --with-colons "$key" | awk -F: '$1=="pub"{primary=1;next} primary && $1=="fpr"{print $10;primary=0}')
test "$fingerprints" = 6084F3CF814B57C1CF12EFD515CF4D18AF4F7421
install -d -m 755 /etc/apt/keyrings
install -m 644 "$key" /etc/apt/keyrings/soltros-llvm.asc
printf '%s\n' 'deb [signed-by=/etc/apt/keyrings/soltros-llvm.asc] https://apt.llvm.org/noble/ llvm-toolchain-noble-21 main' > /etc/apt/sources.list.d/soltros-llvm.list
apt-get update
