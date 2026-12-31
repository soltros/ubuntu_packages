# Soltros Ubuntu

Personal Ubuntu packages, built and distributed entirely through GitHub. Install an app with APT and get future packaged updates through your normal Ubuntu updates. GitHub hosts the packages and repository indexes.

Source recipes, pinned downloads, build checks, update reports, and signed APT publishing live here.

> **Repository status:** Signed APT releases are published through [Releases](https://github.com/soltros/ubuntu_packages/releases). A newly added package appears there only after its complete build passes. Check the [build runs](https://github.com/soltros/ubuntu_packages/actions/workflows/build.yml) for pending packages.

## Plasma Media Center

On Kubuntu 26.10 amd64 with this APT repository enabled, run
`sudo apt install plasma-mediacenter`. In a Plasma 6 session, open **Add Widgets**
and select **Plasma Media Center**. For the optional TV desktop, choose
**Plasma Media Center Desktop** in Desktop Settings, then run
`plasma-mediacenter-setup` as your desktop user. This adds the widget and tray
to each desktop in the current activity. Installation leaves your layout unchanged.

Configure the Live TV and Jellyfin commands in the widget to match your installed
clients. Defaults are `supraviolet-desktop` and `jellyfin-desktop`. The YouTube tile runs `yt-tv`. If you saved a different
command, change it in the widget settings. Music uses the optional Aonsoku Flatpak.

### Supraviolet Desktop

Install with `sudo apt install supraviolet-desktop`. Open **Supraviolet Desktop**
from the application menu or choose **Live TV** in Plasma Media Center.
The Ubuntu 26.10 amd64 build includes the Rust client and pulls in MPV, VLC
libraries and FFmpeg through APT. Configure your server inside the app.

The client is compiled and launch-tested in its private repository. Only the
DEB is imported here. For updates, use a new Debian version, pin the tested
binary by commit and SHA-256 in `packages.json`, then regenerate the catalogue.

### YT TV

Install with `sudo apt install yt-tv`. Launch **YT TV** from the menu or run
`yt-tv --windowed` for a window. The full-screen default opens youtube.com/tv
with a Samsung Smart TV user agent. Brave is preferred, followed by
Google Chrome and Chromium. Each browser uses a separate persistent profile. Use
the arrow keys, Enter and Escape to navigate and Alt+F4 to exit.
Move the pointer to any edge of the YT TV window to show the floating
fullscreen button. Click to switch modes without reloading the video. Move
away to hide it. The control uses X11 or XWayland and only appears while
YT TV is active. On a Wayland-only session without XWayland, use F11.
Click **SponsorBlock** in the edge overlay or press **S** on the TV page
to change settings. Arrow keys and Enter work in the panel. Sponsorships,
self-promotions and subscription reminders are skipped by default. Intros,
outros and non-music sections are optional. Click **Undo** or press **U**
within 6.5 seconds to replay a skip. Preferences are saved in the TV profile.

The app communicates with its own browser via a local pipe without a listening
port. It requests community timestamps from [SponsorBlock](https://sponsor.ajay.app/)
using the first four hex characters of the video's SHA-256 ID hash. The service
sees your IP address. Disable automatic skipping to stop new requests.
If unavailable, videos play normally. Brave Shields settings are unchanged.
This unofficial client depends on YouTube's TV site for sign-in, linking,
playback formats and feature availability.

## Packages

<!-- BEGIN GENERATED PACKAGE LIST -->

**25 standard definitions in [packages.json](packages.json), plus the independently built `xemu-perf` definition.**

Targets: Ubuntu/Kubuntu 24.04 (`noble`), Ubuntu/Kubuntu 26.04 (`resolute`), Ubuntu/Kubuntu 26.10 (`stonking`). Each release must pass its own CI checks before publication.

| Install name | Description | Pinned version | Architectures | Packaging | Update tracking | Definition |
|---|---|---|---|---|---|---|
| `addwater` | Addwater | 1.3 | amd64 | Meson source build | Upstream tag; daily assigned issue | [packages.json](packages.json) |
| `bitwarden` | Bitwarden password manager | 2026.10.4 | amd64 | Upstream native DEB | Upstream release_asset; daily assigned issue | [packages.json](packages.json) |
| `brave-browser` | Brave | 1.101.68 | amd64, arm64 | Upstream native DEB; adapted for existing package identity/repository | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `chatgpt` | Chatgpt | 26.1218.102019 | amd64, arm64 | Upstream native DEB | Upstream chatgpt; daily assigned issue | [packages.json](packages.json) |
| `codex` | Codex | 0.180.0 | amd64, arm64 | Upstream native binary archive | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `discord` | Discord desktop client | 1.0.177 | amd64 | Upstream native DEB | Upstream discord; daily assigned issue | [packages.json](packages.json) |
| `fresh-editor` | Fresh terminal editor | 0.5.13-1 | amd64 | Upstream native DEB | Upstream release_asset; daily assigned issue | [packages.json](packages.json) |
| `hellonzb` | HelloNzb Java Swing Usenet NZB downloader | 1.5.1 | amd64 | Pinned Java application with desktop launcher | Locally maintained source | [packages.json](packages.json) |
| `hideout` | Hideout | 0.9.14 | amd64 | D source build | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `lichii` | Lichii native Switch emulator | 861 | amd64, arm64 | AppImage unpacked in CI; native files in DEB | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `pantheon-studio` | Pantheon Studio | 0.2.0 | amd64, arm64 | Meson source build | Locally maintained source | [packages.json](packages.json) |
| `plasma-mediacenter` | Plasma Media Center widget and TV desktop layout for KDE Plasma 6 | 0.1.1+git20261022184635.e500e79 | amd64 | Plasma 6 QML and compiled layout helper; stonking only | Upstream commit; daily assigned issue | [packages.json](packages.json) |
| `quick-settings-tray` | Quick Settings Tray | 1+git20261224055802.e7531c6 | amd64 | GNOME Shell extension; resolute, stonking only | Upstream commit; daily assigned issue | [packages.json](packages.json) |
| `recomplauncher` | RecompLauncher native desktop application | 0.95.0-beta.3 | amd64 | Upstream native DEB; adapted for existing package identity/repository | Upstream prerelease; daily assigned issue | [packages.json](packages.json) |
| `sharpemu` | Sharpemu | 0.0.10-release.2 | amd64 | Upstream native binary archive | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `silo` | Silo browser picker with browser profile support | 1.4.1 | amd64 | Upstream native binary archive | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `supraviolet-desktop` | Supraviolet Desktop live TV, IPTV and VOD client | 0.1.0-1soltros1~stonking | amd64 | Upstream native DEB; stonking only | Locally maintained source | [packages.json](packages.json) |
| `termsmith` | Termsmith | 0.2.0 | amd64, arm64 | Meson source build | Locally maintained source | [packages.json](packages.json) |
| `vacuumtube` | VacuumTube YouTube TV desktop client | 2.1.1 | amd64, arm64 | Upstream native DEB | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `vpn-manager` | Vpn Manager | 0.2.0 | amd64, arm64 | Bundled Python app | Locally maintained source | [packages.json](packages.json) |
| `waterfox` | Waterfox | 6.7.11 | amd64, arm64 | Upstream native binary archive | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `xemu` | Native original Xbox emulator | 0.8.141 | amd64, arm64 | Native source build with upstream Debian rules | Upstream release; daily assigned issue | [packages.json](packages.json) |
| `xenia` | Xenia | 0~git95a5c3e | amd64 | Native Linux source build | Upstream commit; daily assigned issue | [packages.json](packages.json) |
| `yt-tv` | YouTube for TV with Brave, Chrome or Chromium and built-in SponsorBlock | 1.2.0 | amd64 | Native Chrome app launcher; stonking only | Locally maintained source | [packages.json](packages.json) |
| `zettlr` | Zettlr Markdown editor | 4.11.1 | amd64 | Upstream native DEB | Upstream release_asset; daily assigned issue | [packages.json](packages.json) |
| `xemu-perf` | XEMU (Optimizations) | 0.8.141-1soltrosperf1 (+ target suite) | amd64 | Native source build with pinned Vulkan cache patch | Dedicated daily source/patch checks and assigned issue | [package.json](experiments/xemu/package.json) |

Versions above are definition pins, not a claim that every build has been published. Check the matching [signed release](https://github.com/soltros/ubuntu_packages/releases) for availability.

The [`sources/`](sources/) directory holds locally maintained applications. Download hashes, build dependencies, and upstream tracking are recorded in the linked definitions.

<!-- END GENERATED PACKAGE LIST -->

### Native emulator and launcher packages

Lichii is unpacked from its checksum-pinned upstream AppImage during CI and repackaged as ordinary application files and private libraries. It does not compile from source or extract anything at launch. xemu compiles from pinned source inside each target Ubuntu release. Debian tooling computes runtime library dependencies. RecompLauncher uses upstream's native DEB, adapted to the existing package identity.

No AppImage is shipped or extracted at launch. Both build CI and the signed publisher run `scripts/verify-native.py`: it rejects AppImage filenames, AppImage ELF signatures (including renamed files), and extraction wrappers. xemu and RecompLauncher provide ELF executables under `/usr/bin`; Lichii uses a fixed launcher for its verified private ELF. This also stops an older in-flight wrapper build from being republished after the native transition.

### Vendor Debian applications

Fresh, Bitwarden, Zettlr and Discord are maintained here rather than downloaded by the post-installer. Their amd64 downloads are versioned and checksum-pinned; CI verifies each DEB's actual package name, version and architecture, then checks dependency resolution independently in Ubuntu 24.04, 26.04 and 26.10. Successful builds enter the existing signed APT publication. Install/update them normally:

```bash
sudo apt update
sudo apt install fresh-editor bitwarden zettlr discord
sudo apt upgrade
```

Fresh's package version includes a Debian revision (`0.5.8-1`).

The update scan runs daily and when tracking configuration changes, and maintains the existing update issue assigned to `soltros`. Once all upstream pins are current, the issue remains open until the matching package versions are present in the signed APT release; a successful publisher triggers a final scan and closure. It scans stable DEB assets for Fresh, Bitwarden and Zettlr, excludes unrelated Bitwarden CLI releases and Fresh's Debian-testing build, and uses Discord's official Linux update endpoint. New downloads and upstream SHA256 digests (when supplied) are included in the issue for review. Network failures or missing assets remain explicit errors. No new signing secret or separate publishing setup is needed.

## Supported targets

The package targets are **Ubuntu/Kubuntu 24.04 LTS (noble), 26.04 (resolute) and 26.10 (stonking), amd64**. CI builds and validates each target in its own container. Kubuntu uses the same Ubuntu package archive. Ubuntu-based elementary OS installations use the matching Ubuntu suite (for an Ubuntu 24.04 base, `noble`). Individual packages are published only after their target-specific build and dependency checks pass; Noble uses its own artifacts, not DEBs copied from newer Ubuntu releases. Quick Settings Tray currently supports GNOME Shell 50/51 only, so it is excluded from the Noble (GNOME 46) build and publication checks until a compatible version exists. Stable and optimized XEMU need LLVM 21, so their Noble build containers use the signed, version-specific LLVM archive (see `scripts/setup-xemu-toolchain.sh`); end users do not need to add that build-time archive.

Pinned arm64 downloads are retained for Brave, ChatGPT, Codex and Waterfox. Lichii has a pinned arm64 AppImage for extraction, and xemu supports source builds on arm64. Termsmith, Pantheon Studio, and VPN Manager also have arm64 recipes. They can be built on an arm64 host, but arm64 is not yet published by the CI.

Pantheon Studio is packaged as a standalone application. Its optional launcher and panel integrations are not included; installing it does not replace your desktop environment.

## Add the APT repository

Run these commands **after a signed release is published**. The commands choose the correct Ubuntu release and use a dedicated keyring. No `trusted=yes` or disabled signature checking is needed.

```bash
sudo apt update
sudo apt install ca-certificates curl gnupg

. /etc/os-release
ubuntu_suite="${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}"
case "$ubuntu_suite" in
  noble|resolute|stonking) suite="$ubuntu_suite" ;;
  *) echo "This Ubuntu release is not supported yet"; exit 1 ;;
esac

base="https://github.com/soltros/ubuntu_packages/releases/download/apt-$suite"
curl -fL "$base/soltros-archive-keyring.asc" -o /tmp/soltros-archive-keyring.asc
gpg --show-keys --with-fingerprint /tmp/soltros-archive-keyring.asc
# Compare the fingerprint with the maintainer's independently shared fingerprint.
sudo install -Dm644 /tmp/soltros-archive-keyring.asc /etc/apt/keyrings/soltros.asc

printf 'deb [arch=amd64 signed-by=/etc/apt/keyrings/soltros.asc] %s ./\n' "$base" |
  sudo tee /etc/apt/sources.list.d/soltros.list
sudo apt update
sudo apt install codex waterfox vpn-manager
```

The flat APT layout is hosted as assets of the matching `apt-noble`, `apt-resolute` or `apt-stonking` GitHub Release. Packages use relative filenames in the signed index and can exceed Git's file-size limit. GitHub Pages and an external server are unnecessary.

For a single application, download its `.deb` from the matching release and run:

```bash
sudo apt install ./package_version_amd64.deb
```

APT resolves dependencies for you. Plain `dpkg -i` does not.

### VPN Manager

WireGuard management uses NetworkManager and polkit. Tailscale is optional and is recommended rather than a mandatory dependency because it is not in Ubuntu's default repositories. Install Tailscale from its official repository if you want that integration. The app never bundles a Tailscale daemon.

### GNOME extension

After installing `quick-settings-tray`, log out and back in, then enable it:

```bash
gnome-extensions enable quick-settings-tray@soltros
```

GNOME Shell compatibility is constrained by the extension's upstream `metadata.json`. A successful package build does not imply compatibility with every GNOME Shell version.

## Maintainer setup (once)

Install GitHub CLI and GnuPG, authenticate `gh` to an account with repository administration access, then run:

```bash
git clone https://github.com/soltros/ubuntu_packages.git
cd ubuntu_packages
bash scripts/setup-signing.sh
```

The script generates a dedicated RSA4096 signing key, saves its private half as the **`APT_SIGNING_KEY` Actions secret**, saves the fingerprint as the **`APT_SIGNING_KEY_ID` repository variable**, writes a local private backup, and starts a package build. It never commits the private key. Keep the backup somewhere secure and share the public fingerprint with clients. Do not rerun the script to fix a build failure: that would replace your repository's trust key. Rotate keys deliberately.

The existing GitHub connection used to prepare this repository cannot create repository secrets. Until this step is complete, the publisher fails with an explicit setup message instead of publishing unsigned packages.

## Unattended package updates

The [automatic package updater](.github/workflows/auto-update.yml) runs daily at **11:31 UTC**, or on demand through **Actions → Automatically update upstream packages → Run workflow**. It first runs the existing upstream scanner, then updates version pins, download URLs and SHA-256 checksums for supported prebuilt applications. The updater verifies that every declared architecture has an upstream download; for assets without a published SHA-256, it downloads and hashes the actual file, and validates Debian package metadata where applicable.

When an update is found, the bot regenerates this package catalogue, runs the unit tests, commits updated recipes to `main` and explicitly dispatches the Ubuntu package build (GitHub's default token does not trigger a second push workflow). The existing build pipeline checks Ubuntu 24.04, 26.04 and 26.10, and the signed APT publisher recovers individually successful, current-recipe artifacts from trusted builds. Installed packages then receive updates through normal APT upgrades.

The bot also advances tracked source revisions. The optimized xemu base follows stable xemu while retaining its reviewed patch; CI rejects incompatible patches. Failed or ambiguous upstream checks retain the last pin and raise an assigned failure issue. Each daily run checks all published indexes, including optimized XEMU and retries missing versions even when no new upstream updates exist. No new signing key or personal access token is needed if the repository allows GitHub Actions to write contents and dispatch workflows.

## How automation works

- **Build Ubuntu packages:** runs on package-related pushes, pull requests, or manual dispatch. Each app gets an isolated Ubuntu build for each supported release. Downloads are SHA256 checked. Source builds use pinned upstream revisions. Debian metadata, archive contents, and dependency resolution are checked. Build artifacts are kept for 14 days.
- **Check upstream updates:** checks upstream releases, stable tags and branches daily, with stable-only tracking for stable apps and prereleases for RecompLauncher. It maintains one update issue assigned to `soltros` and saves JSON/Markdown reports. Network/API failures are shown as errors, never as “up to date.” Bundled apps are reported separately as local source.
- **Publish signed APT repository:** publishes individually successful, current-recipe package artifacts from trusted main-branch builds. New suites wait for the full standard package set. Refreshes retain working versions when individual jobs fail and only upload new or replaced DEBs. PR artifacts cannot trigger a trusted publication. A weekly refresh renews signed metadata for the last working package set. Metadata expires after 14 days, so a stalled publisher is visible to APT.

Upstream scanning reports updates for review; it does not blindly replace versions or checksums. To update a binary package, change its version, versioned URL, and SHA256 in `packages.json`. Update all supported architecture pins together. For source packages, update the pinned `rev` and Debian version. Commit to `main`; successful checks trigger publishing.

Each successful signed APT publication now removes obsolete versioned `.deb` assets from that Ubuntu suite's GitHub Release. Cleanup is driven by the newly published `Packages` index and runs only after `InRelease` is uploaded and both remote index files match. The publisher refuses to prune if any indexed package asset is missing and never deletes signing keys, APT metadata, or other non-DEB assets. Ubuntu 24.04, 26.04 and 26.10 are handled separately. Previously published versions are not retained as downloadable release assets after a successful cleanup.\n\nPublishing uses a single concurrency group. GitHub Release uploads are not an atomic transaction: clients can briefly see an index mismatch during an update and should retry `apt update`. A failed package build leaves that package's previously published version available without blocking unrelated verified updates. Automation failures open assigned GitHub issues, updated until recovery.

## Build and test locally

Use a clean host/container matching the target Ubuntu release. Install the common tools and the package-specific `build_depends` listed in `packages.json`:

```bash
sudo apt install python3 git ca-certificates dpkg-dev debhelper fakeroot build-essential
python3 scripts/build.py vpn-manager --suite stonking
python3 -m unittest discover -s tests -v
```

For example, Termsmith also needs Meson, Ninja, pkg-config, Vala, GTK4, Granite 7, and Gee development packages. D, Electron, and Xenia build dependencies are fetched in their isolated build jobs. Do not run builds from an untrusted checkout as root on your workstation.

`dist/` contains the generated `.deb` files. `scripts/repository.py` generates `Packages`, `Packages.gz`, `Release`, `InRelease`, `Release.gpg`, the public key, and checksums from a set of built packages.

## Remove the repository

```bash
sudo rm /etc/apt/sources.list.d/soltros.list /etc/apt/keyrings/soltros.asc
sudo apt update
```

Already installed packages remain installed. Remove individual applications with `sudo apt remove package-name`.

## Licensing

Repository packaging additions use GPL-3.0 as provided in [LICENSE](LICENSE). Applications retain their respective upstream licenses and trademarks; packaging does not relicense them. ChatGPT’s upstream Debian package is preserved byte-for-byte. Brave’s payload is repackaged to remove its upstream repository/keyring bootstrap and use this repository’s signing setup. Bundled VPN Manager retains its own MIT license. See each application's source and license notices.

## Independent optimized xemu

`XEMU (Optimizations)` is provided by optional package `xemu-perf`, installed alongside stable `xemu`. Its dedicated workflow builds only that package and merges it into the signed APT repository. See [the experiment notes](experiments/xemu/README.md) for the Vulkan cache patch, isolated settings, audio comparison options, and limits.

Manifest-only package changes (including supporting code in the same commit) select changed recipes rather than rebuilding the entire matrix. Shared build changes without recipe changes rebuild the matrix. Publication overlays the successful package set and retains unrelated packages.

### Silo browser picker

Install with `sudo apt install silo`, then launch **Silo**. Choose whether to register it as your default browser from inside the application; package installation does not change your current browser. The native amd64 release is checksum-pinned, checked on each supported Ubuntu release, and tracked by the normal daily update issue assigned to `soltros`. Only Silo builds when its recipe changes.

The package includes its HTTP/HTTPS desktop entry, icon, MIT licence, and Firefox native-messaging host. Use `sudo apt remove silo` to uninstall the packaged application; upstream's built-in uninstall is intended for a user-local installation. Existing browser defaults and user configuration are not modified by DEB maintainer scripts.

## Ubuntu 24.04, 26.04 and 26.10

All three Ubuntu/Kubuntu releases have independent container builds and dependency checks:

| Release | Codename | Signed release |
|---|---|---|
| 24.04 LTS | noble | `apt-noble` |
| 26.04 LTS | resolute | `apt-resolute` |
| 26.10 | stonking | `apt-stonking` |

The optimized xemu workflow also builds all three versions. Source-built DEBs carry the target suite in their version. Vendor DEBs are independently checked against each Ubuntu release. Artifact recovery only accepts jobs for the matching suite; publishing never copies another Ubuntu release's build into your index. The update checker tracks one set of upstream pins and checks that all three signed releases contain those versions.

Use the matching suite in the APT setup commands below (run only after the matching signed release has been published):

```bash
. /etc/os-release
ubuntu_suite="${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}"
case "$ubuntu_suite" in noble|resolute|stonking) suite="$ubuntu_suite" ;; *) echo 'Unsupported Ubuntu release'; exit 1 ;; esac
base="https://github.com/soltros/ubuntu_packages/releases/download/apt-$suite"
curl -fsSL "$base/soltros-archive-keyring.asc" | gpg --dearmor | sudo tee /etc/apt/keyrings/soltros.gpg >/dev/null
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/soltros.gpg] $base ./" | sudo tee /etc/apt/sources.list.d/soltros.list
sudo apt update
```

This extends the package repository; the separate desktop post-installer still targets Kubuntu 26.10.

## Soltros stable Linux kernel (elementary OS configuration)

The independent [stable kernel build](.github/workflows/kernel-build.yml) produces native amd64 DEBs for every suite listed in `scripts/suites.json`, including elementary OS installations based on Ubuntu Noble. It tracks the active **stable** channel from [kernel.org](https://www.kernel.org/releases.json), not mainline, release candidates, linux-next or longterm-only releases. The [daily updater](.github/workflows/kernel-update.yml) advances the upstream pin and retries missing builds automatically; the existing signed APT publisher accepts only complete, validated bundles from trusted main-branch builds.

After the matching signed APT repository has published the kernel, install the tracking metapackage:

```bash
sudo apt update
sudo apt install linux-soltros-stable
```

This installs the versioned kernel image (including modules) and matching headers. Future `sudo apt upgrade` operations install subsequent stable releases through the metapackage. Reboot when convenient and check `uname -r` (for example, `7.3.11-soltros-noble-r2`). The release repositories retain the current and previous complete Soltros kernel generations. Keep your installed elementary OS/Ubuntu stock kernel as a recovery option, and keep your distro's firmware packages current.

**Secure Boot:** APT signatures authenticate the DEBs, not the kernel image's UEFI boot signature. This is a custom, upstream kernel, not a Canonical-signed Ubuntu kernel; it is not guaranteed to boot under Secure Boot without manually signing the image and enrolling your own appropriate key. The workflow does not change Secure Boot, bootloader settings, or remove the distro's kernel. DKMS and other out-of-tree modules may need adaptation for a newer upstream kernel. Be sure you can boot the stock kernel before trying the custom one.

### Shared desktop and laptop settings

The original elementary OS config stays pinned. Kbuild merges [desktop.config](kernel/desktop.config) before resolving defaults. The profile adopts selected settings from Ubuntu Noble HWE 7.0.0-56 and Ubuntu 26.10 generic 7.3.0-23. It keeps the 1000 Hz timer, AMD and Intel power management, AMDGPU, i915, Xe, CIFS, NTSYNC and controller support. The default is lazy preemption. Dynamic preemption allows a one-boot comparison with `preempt=full` without rebuilding.

The profile also enables linked-list integrity checks, keeps AppArmor, adds BPF to the LSM order and turns off legacy BSD PTYs and unprivileged automatic TTY line-discipline loading. Hyper-V and Android Binder use built-in settings because upstream 7.3 does not accept Ubuntu's module values for these switches.

Every selected setting must survive `olddefconfig`. If one changes, review the upstream symbol before updating the profile, its SHA-256 and the packaging revision in `kernel/recipe.json`. Revision 2 adds `-r2` to the kernel release so its image, headers and modules can coexist with the first build of the same upstream version.

Each build begins with the [exact supplied elementary OS amd64 configuration](kernel/elementary-amd64.config) (SHA-256 pinned in `kernel/recipe.json`) and runs Kconfig's `olddefconfig` against the new kernel. Upstream may add/remove symbols. Necessary build-specific differences are an isolated Soltros suite suffix, clearing Canonical-only certificate paths, Kbuild-generated module signing keys, and compressed DWARF debug information to reduce build disk use. Rust, BTF, module signing and core hardware/storage configuration are checked rather than silently disabled. The resolved config is also provided in the CI artifact and installed under `/boot`. The build downloads a kernel.org release tarball, verifies its detached OpenPGP signature against allowed kernel.org release-key fingerprints, and deliberately does not publish `linux-libc-dev`, which would replace the distro's userspace headers, or standalone debug-symbol DEBs.

These kernels use **upstream Linux source**, not Canonical/elementary OS downstream security or hardware patches. Actual package availability depends on each suite's build and publication passing; this is not a claim of hardware boot testing.

## Keeping the package catalogue current

The package list above is generated from `packages.json`, the optimized xemu definition, and `scripts/suites.json`. After adding/removing a package or changing its pin, architecture, packaging kind or update tracking, run:

```bash
python3 docs/package-list.py
python3 docs/package-list.py --check
```

The dedicated documentation workflow checks pull requests and automatically synchronizes the README on main. It does not start package builds for documentation-only updates.


### HelloNzb desktop downloader

Install with `sudo apt install hellonzb` and launch **HelloNzb** from the desktop menu or run `hellonzb` in a terminal. The package installs the upstream HelloNzb **1.5.1** Java Swing JAR under `/usr/share/hellonzb/`, a shell launcher under `/usr/bin/`, an icon and an NZB file association. Java is an APT dependency rather than a bundled JVM. On Wayland desktops Swing runs through XWayland. Preferences and downloads remain user-specific.

The release is pinned to SourceForge's 1.5.1 JAR with SHA-256 `c12cd91cbf991e85ae3930c4a4d31522a0b31b3ab8a42c98525387e1be2197ed` (also verified against the uploaded JAR). The Ubuntu 24.04, 26.04 and 26.10 builds validate the package and smoke-test its Swing window under Xvfb. The `Architecture: all` package is Java bytecode, currently built in the amd64 CI matrix. The optional `par2` utility can support archive repairs; extraction tools may need separate installation.
