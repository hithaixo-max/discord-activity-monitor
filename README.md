# Discord Activity Monitor

> Show what you're doing on your PC as a Discord Rich Presence status —
> visible to **all** vanilla Discord users, no mods or plugins needed on their end.

Made by **Vexontra** with ❤️

---

## What It Does

Discord Activity Monitor runs silently in the background and updates your Discord
status in real time based on whatever app you have focused:

| Discord slot | Example |
|---|---|
| **Header** | Google Chrome / Spotify / Steam |
| **Line 1** | Watching: Lo-Fi Beats / In-game / editing main.py |
| **Line 2** | YouTube / Playing on Steam / by Artist |

**Large icon** — your app's real icon (extracted from the .exe on Windows), or
your OS logo when on the desktop.

**Small corner badge** — site logo for YouTube, Netflix, Twitch, and more.

### Supported sites (auto-detected in browsers)
YouTube · Netflix · Disney+ · Twitch · Spotify Web · Amazon Prime · Hulu ·
GitHub · Reddit · Twitter / X · Stack Overflow

### Privacy built-in
- Discord DMs always show **"Texting on Discord"** — contacts are never revealed
- Terminal windows are **never** shown as your status

---

## Requirements

- **Python 3.10+** — https://python.org/downloads
- **Discord desktop app** running on the same machine
- A free **Discord Application** (you create one — instructions below)

### Platform extras

| Platform | Extra requirement |
|---|---|
| Windows | `pywin32` (installed via pip) |
| Linux | `sudo apt install xdotool xprintidle` |
| macOS | Nothing — `osascript` and `ioreg` are built-in |

---

## Quick Start

### 1. Create a Discord Application

1. Go to https://discord.com/developers/applications
2. Click **New Application** → give it any name → **Create**
3. Copy the **Application ID** from the General Information page
4. Open `config.py` and paste it:
   ```python
   DISCORD_CLIENT_ID = "YOUR_APPLICATION_ID_HERE"
   ```

### 2. Install Python packages

**Windows:**
```bash
pip install pypresence psutil Pillow requests pystray keyboard pywin32
```

**Linux:**
```bash
sudo apt install xdotool xprintidle
pip install pypresence psutil Pillow requests pystray keyboard
```

**macOS:**
```bash
pip install pypresence psutil Pillow requests pystray keyboard
```

### 3. Run

```bash
python main.py
```

**Windows — run silently (no terminal window):**
```bash
pythonw main.py
```

On first launch you will be shown the Terms of Service and asked to type `I AGREE`.
This is a one-time step.

---

## Controls

| Action | How |
|---|---|
| Pause / Resume | Right-click tray icon, or press **Win+Shift+P** |
| Auto-start on login | Right-click tray icon → toggle |
| Quit | Right-click tray icon → Quit |

---

## Configuration

All settings are in `config.py`:

| Setting | Default | Notes |
|---|---|---|
| `DISCORD_CLIENT_ID` | *(empty)* | **Required** — your Application ID |
| `IDLE_TIMEOUT` | `300` | Seconds before showing "Away". `0` = disabled |
| `PAUSE_HOTKEY` | `windows+shift+p` | Global pause/resume hotkey |
| `UPDATE_INTERVAL` | `16` | Keepalive interval — **never go below 16** |

To add an app, site, or process name, edit the relevant dict/set in `config.py`
and add a detection block in `activity_detector.py`.

---

## Project Structure

```
main.py               Entry point — main loop, hotkey, logging
activity_detector.py  Classifies the active window into an Activity
platform_utils.py     Cross-platform: foreground window + idle time
rpc_manager.py        Sends Rich Presence to Discord via IPC
icon_extractor.py     Background icon upload pipeline (non-blocking)
catbox_uploader.py    Uploads PNG bytes to catbox.moe (anonymous)
tray.py               System tray icon + cross-platform auto-start
idle_tracker.py       Compatibility shim (delegates to platform_utils)
config.py             All constants and app lists
```

---

## How It Works

Discord Rich Presence is sent via a local IPC pipe that Discord listens on.
The `name` field (bold header) is cached by Discord from the very first
`SET_ACTIVITY` of each connection. To change it when you switch apps, the app
disconnects and reconnects — giving Discord a fresh session with the new name.

App icons are extracted from `.exe` files on Windows using the Win32 API,
then uploaded to [catbox.moe](https://catbox.moe) (anonymous, no account needed).
Site logos are downloaded from Clearbit's logo CDN and also re-uploaded to catbox,
because Discord's CDN cannot reliably load Clearbit URLs directly.

All uploads run in background daemon threads — the main loop never waits on a
network request.

---

## Terms of Service

Please read [TERMS_OF_SERVICE.md](TERMS_OF_SERVICE.md) before using this software.

**The author(s) are not liable for any Discord account action** (ban, suspension,
etc.) resulting from use of this software. Use at your own risk.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). All contributions must be malware-free,
scanned before submission, and must not add unauthorised external scripts or
dependencies.

---

## License

[MIT](LICENSE) — free to use, modify, and distribute.

---

*Discord Activity Monitor is an independent, community-made project and is not
affiliated with, endorsed by, or sponsored by Discord Inc.*
