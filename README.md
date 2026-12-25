# NX Bridge — Build and install Nintendo Switch games on iPhone from your Mac

**Turn a supported Nintendo Switch game dump into a standalone iPhone app.** NX Bridge is a macOS app that automates [NxNative](https://github.com/seedds/nxnative) builds. Once installed, the game runs locally on your iPhone. You can disconnect your Mac and play from the Home Screen.

[**Set up NX Bridge →**](#setup) · [Check game compatibility](https://github.com/seedds/nxnative/blob/dc7bcb6d6acd4a015e1b044ed262fe6dfe7f75db/dm/games/README.md) · [See screenshots](#screenshots)

| 1 · Drop a game folder | 2 · Build on Mac | 3 · Play on iPhone |
| --- | --- | --- |
| Add your extracted ExeFS and RomFS files. Choose a graphics preset. | NX Bridge compiles shaders, builds the iOS app and signs it with Xcode. | Install over USB or Wi-Fi, then tap the game’s own Home Screen icon. |

**Before you start** — This experimental source release requires an Apple silicon Mac, Xcode, a compatible signing team and an A17 Pro or newer iPhone. Compatibility varies by game and update. Bring your own extracted game files. No games or keys are included.

[Game folder examples](#prepare-a-game) · [First installation](#first-installation) · [Graphics settings](#settings) · [Troubleshooting](#troubleshooting)

## Screenshots

### NX Bridge on macOS

Drop game folders into the queue, choose installation defaults and manage prepared builds.

<img src="docs/screenshots/mac.png" width="750" alt="NX Bridge on macOS showing the drop area, preset buttons, full resolution switch and build workers">

### Game launcher on iPhone

Choose a frame rate and adjust Full resolution before playing. Available options depend on the game.

![iOS launcher preview with Full resolution enabled and 60 fps selected](docs/screenshots/ios.png)

*Simulator preview using Ori’s launcher settings and the NxNative SwiftUI views. The preview omits the account row and game runtime. The simulator reports zero available game memory.*

## What runs where

- **Mac** — NX Bridge queues jobs and prepares an Xcode project per title. NxNative processes the game's ARM64 executable, translates graphics workloads for Metal and supplies the runtime. Xcode builds and signs each iPhone app using your team.
- **iPhone** — each game has its own Home Screen app, launcher settings and data container. The Mac transfers game data separately after installing the app. Play takes place on the phone.
- **Compatibility** depends on the exact title, update and device. A working Mac profile or successful build does not guarantee iPhone gameplay. First launch can take time while the phone prepares GPU pipelines.

The repository contains the front end, build scripts and a small patch against a pinned upstream revision. It includes no games, keys, saves, commercial artwork, signing identities or precompiled game shaders. Supply extracted files you are authorized to use. NX Bridge does not download games or decrypt packages.

## Setup

### Requirements

| Component | Requirement |
| --- | --- |
| Mac | Apple silicon, macOS 26.6 or later |
| Development tools | Xcode 27.0 or later with iOS platform and Metal toolchain. Upstream recommends 27.2 |
| Python | Native arm64 Python 3.12 or newer. The setup test used 3.14 |
| Phone | A17 Pro or newer, iOS 26 or later, paired with Xcode, Developer Mode enabled |
| Signing | Apple account in Xcode with a team capable of provisioning the app and its required entitlements |
| Storage | Room for the dump, packed game image, shader cache and Xcode products, plus the installed game on your phone |

These targets follow the [pinned upstream requirements](https://github.com/seedds/nxnative/blob/dc7bcb6d6acd4a015e1b044ed262fe6dfe7f75db/README.md). Provisioning limits vary by account. A free team may lack required capabilities.

1. Install Xcode, open it, complete initial setup and sign in under **Settings → Accounts**. Select your full Xcode installation under **Locations → Command Line Tools**. Install the iOS platform under Components.
2. Connect your unlocked iPhone by USB, trust the Mac and pair in **Window → Devices and Simulators**. Enable Developer Mode on the phone. For wireless installs, verify the device appears over Wi-Fi before disconnecting USB.
3. Install [Homebrew](https://brew.sh) and run the following in Terminal.

```sh
brew install python@3.14 xcodegen zstd glslang
export PATH="$(brew --prefix python@3.14)/libexec/bin:$PATH"
xcodebuild -downloadComponent MetalToolchain
xcrun devicectl list devices
git clone https://github.com/Dix01/NXBridge.git
cd NXBridge
```

4. Replace both placeholders below. Use the ten-character **Team ID** from your Apple developer account and the physical phone **UDID** from Xcode's Devices and Simulators window. Avoid the simulator identifier and CoreDevice UUID.

```sh
NX_TEAM="YOURTEAMID" NX_DEVICE="YOUR-PHONE-UDID" bash setup.sh
```

Setup fetches the pinned runtime, applies the patch, creates a Python virtual environment, installs dependencies and builds an ad hoc signed Mac app. It writes the team and phone IDs to a private local configuration file. Signing credentials stay with Xcode. Run setup again to change phones or teams.

**Keep NX Bridge.app inside the checkout.** The app finds its scripts and tools relative to its location. Drag it to the Dock for easy access. This source build is not notarized or self-contained.

## Prepare a game

Use one folder per title. The simplest layout is:

```text
My Game/
  exefs/
    main
    main.npdm
    rtld
    sdk
    subsdk0
  romfs/
    ...game data...
  icon.jpg             optional
```

Include all modules from your dump. Their names and number vary. A combined folder with main, main.npdm and game data at the top level also works. Keep unrelated files out of combined folders because they may be packed as game data. A root icon.png or icon.jpg can supply missing artwork.

For a versioned dump, use upstream's [folder layout](https://github.com/seedds/nxnative/blob/dc7bcb6d6acd4a015e1b044ed262fe6dfe7f75db/scripts/pack_dump.py), for example `updates/196608/exefs/` and `updates/196608/romfs/`. Supply the complete updated filesystem. A raw update patch alone is insufficient. For simple layouts, NX Bridge matches the executable build ID against the title profile and otherwise treats the dump as a base version.

### Automatic game thumbnails

NX Bridge checks for local artwork during each full build. If none is available, it reuses a cached image or matches the title ID against [TitleDB](https://github.com/blawar/titledb) and downloads the matching Nintendo eShop image. The thumbnail appears in Prepared games and serves as a fallback Home Screen icon. The first online lookup fetches the US catalog (about 90 MB before compression). Later lookups use a compact local index, refreshed on a miss after seven days. Regional titles may be missing. If lookup fails, the build continues.

## First installation

1. Choose a preset or adjust individual controls. Leave **Build only** off.
2. Drop folders onto the app or choose **Choose games**. Jobs run sequentially. **Clear waiting** removes pending jobs.
3. Keep NX Bridge open and the Mac awake. Leave source folders in place. Progress and estimates come from the build tools. Some phases have no percentage.
4. Unlock the paired phone and close other NxNative games when prompted. USB is usually faster for large transfers. Wait for the game-data step to finish before launching.
5. Start the installed game and review its launcher settings.

**Build only** produces a signed app locally. Install using the normal folder workflow afterward so that game data is included. **Prepared games → Apply settings** rebuilds the existing Xcode project and updates the app without rerunning shader compilation or transferring the game data. Use it only with the same installed title, version and signing team. For new game files, run a normal build.

## Settings

| Preset | Full resolution | FPS request | HDR | Mac workers |
| --- | --- | --- | --- | --- |
| Battery | Off | 30 | Off | 3 |
| Balanced | On | 30 | Off | 6 |
| Quality | On | 60 | On | 6 |

- **Full resolution** defaults on. It requests Docked mode, MetalFX spatial upscaling and, where supported, a fixed render scale targeting about 1440 vertical pixels within the profile's limits. It also requests a higher TV resolution where available. Many titles only support upscaling. Internal rendering may remain below screen resolution. Higher settings can increase heat and battery use.
- **Manual controls** return when you disable Full resolution in the iPhone launcher. Your saved manual values are preserved. Restart the game after changing startup settings. The Battery preset alone does not force Handheld mode.
- **FPS** changes defaults only where a compatible selector exists. Auto retains the generated profile setting on a fresh build. Ori and the Will of the Wisps has a dedicated 30/60 option. A cap cannot guarantee sustained performance.
- **HDR and FPS counter** set launcher defaults where supported. Previously saved iPhone choices can override new defaults.
- **Workers** sets Mac build parallelism from 1 to 8. Reduce it if memory pressure rises. It has no effect on iPhone play speed.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Waiting for phone | Unlock it, reconnect USB, confirm pairing and check the UDID with Xcode. Close running NxNative games. |
| Signing failed | Check the Xcode account, team ID, device registration and entitlement support. Review the first signing error in View log. |
| Missing files | Select the parent folder containing both exefs and romfs. Check that main and main.npdm are present. |
| Long shader compilation | First builds can contain tens of thousands of shaders. Check progress, disk space and the log before restarting. |
| Missing game data | Repeat the normal install with the matching dump. Apply settings skips the data transfer. |
| Blurry graphics | Check Full resolution and the game's supported modes. MetalFX cannot recover every detail lost to low internal resolution. |
| App cannot find tools | Keep the checkout intact, reopen the app from its original location and rerun setup if necessary. |
| Previous save missing | A different bundle ID or signing team can create a separate app container. Back up saves before migrating. Avoid uninstalling the old app. |

## Local files and privacy

The checkout holds `local.json` (device and team), `Builds/<title ID>/` (generated assets and signed products), `Launchpad/latest.log` and previous run logs. The queue and status history are session-only. Build folders can grow large. Removing them loses reusable build artifacts. The desktop app stores preferences in macOS user defaults.

Setup uses GitHub and Python package servers. Xcode may contact Apple for provisioning. Artwork matching runs locally. GitHub serves the catalog and Nintendo receives the request for the selected image. Game files are never sent for artwork lookup. Cached images and the index live in `Launchpad/Icons/`. To disable online artwork requests, launch the app executable from Terminal with `NX_ARTWORK_OFFLINE=1 "./NX Bridge.app/Contents/MacOS/Bridge"`. Review logs before sharing them. They may reveal personal paths, device identifiers and signing information.

## Development and testing

- `Launchpad/App.swift` — desktop UI, queue, device polling and progress.
- `Launchpad/install.py` — dump preparation, build, signing, installation and transfer.
- `Launchpad/quality.py`, `ori_fps.py` and `renderer.patch` — launcher configuration and runtime changes.
- `Launchpad/artwork.py` — optional icon fallback.

After setup, run the synthetic dump tests and rebuild the UI with:

```sh
venv/bin/python Launchpad/test.py
NX_NO_OPEN=1 bash Launchpad/build.sh
```

The public configuration was tested for local setup, macOS compilation and synthetic dump packing. End-to-end signing and gameplay depend on your device and account. The public build delegates GPU pipeline preparation to the device to avoid assuming a particular iPhone GPU.

For bug reports, include macOS, Xcode and iOS versions, device model, game version, failed stage and a short redacted log excerpt. Never attach game data, credentials or signing material.

## Credits

NX Bridge is an independent front end built around [seedds/NxNative](https://github.com/seedds/nxnative). The runtime and upstream icon generator are credited to their contributors. The included [upstream MIT notice](UPSTREAM-LICENSE) covers upstream material. No affiliation with Nintendo, Apple or individual game publishers is implied.
