# CrownOS

CrownOS is an open-source, agent-native desktop operating system based on Arch
Linux. It uses the CachyOS kernel, a Wayland compositor written in Rust, and the
CrownUI toolkit for its desktop apps. Coding agents can work on their own
workspaces with separate cursors and windows while you keep using your desktop.

[Website](https://crownos.org/) · [Download the latest ISO](https://github.com/Crown-OS/crownos-iso/releases/latest) · [Discussions](https://github.com/orgs/Crown-OS/discussions)

## CrownOS 0.5.0

The public alpha is available as a signed x86_64 installation image. The
[0.5.0 release notes](https://github.com/Crown-OS/crownos-iso/releases/tag/v0.5.0)
include the download, checksum and signature verification instructions. If
CrownOS is already installed, open **Settings → System Updates**.

- **Desktop.** Open the launcher with **Super+Space** or the full-screen
  Launchpad with **Super+A**. Right-click Home to add widgets. Plugins can add
  search results, widgets and live activities in the status bar.
- **Agent workspaces.** Watch an agent from Space Control or the bar. You can
  take over its workspace at any time. The agent waits until you hand it back.
- **AI options.** The installer lets you choose which AI tools to install.
  Minimal includes voice dictation and voice enhancement. Advanced adds screen
  memory, computer use for coding agents, the secrets manager, and the local
  Suja voice assistant on supported NVIDIA hardware.
- **Device pairing and screen sharing.** Pair an Android phone with CrownLink
  in Settings. The CrownOS desktop portal lets apps share a screen, window or
  workspace.

## Source code

| Area | Repositories |
| --- | --- |
| Development and releases | [Source workspace](https://github.com/Crown-OS/crownos), [ISO](https://github.com/Crown-OS/crownos-iso), [Installer](https://github.com/Crown-OS/crownos-installer), [System Updates](https://github.com/Crown-OS/crownos-update) |
| Desktop | [Crownpositor](https://github.com/Crown-OS/crownpositor), [CrownBar](https://github.com/Crown-OS/crownbar), [CrownDock](https://github.com/Crown-OS/crowndock), [Notifications](https://github.com/Crown-OS/crownotify), [Launcher and Launchpad](https://github.com/Crown-OS/crownlauncher), [Home](https://github.com/Crown-OS/crownos-home) |
| System apps and extensions | [Settings](https://github.com/Crown-OS/crownos-settings), [Files](https://github.com/Crown-OS/crownos-files), [App Store](https://github.com/Crown-OS/crownos-appstore), [Desktop portal](https://github.com/Crown-OS/xdg-desktop-portal-crownos), [Plugins and themes](https://github.com/Crown-OS/crownos-plugins) |
| Frameworks and libraries | [CrownUI](https://github.com/Crown-OS/crownui), [Configuration](https://github.com/Crown-OS/crownos-config), [IPC](https://github.com/Crown-OS/crownos-ipc), [Wayland protocols](https://github.com/Crown-OS/crownos-protocols) |
| Agents and voice | [Computer use](https://github.com/Crown-OS/crownos-computer-use), [Visual context engine](https://github.com/Crown-OS/crownos-visual-context-engine), [Secrets manager](https://github.com/Crown-OS/crownos-secrets-manager), [Suja](https://github.com/Crown-OS/suja), [Dictation](https://github.com/Crown-OS/crowndictator), [Voice enhancement](https://github.com/Crown-OS/crownos-voice) |
| CrownLink | [Linux client](https://github.com/Crown-OS/crownlink-linux), [Android app](https://github.com/Crown-OS/crownlink-android), [Streaming protocol](https://github.com/Crown-OS/lls-protocol), [File sharing](https://github.com/Crown-OS/fileshare-linux) |

See [all CrownOS repositories](https://github.com/orgs/Crown-OS/repositories),
the [contribution guide](https://github.com/Crown-OS/.github/blob/main/CONTRIBUTING.md)
and the [open issues](https://github.com/search?q=org%3ACrown-OS+is%3Aissue+is%3Aopen&type=issues).
Report security issues through the
[security policy](https://github.com/Crown-OS/.github/blob/main/SECURITY.md).
