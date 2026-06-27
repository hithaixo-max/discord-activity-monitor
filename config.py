# ─────────────────────────────────────────────────────────────────────────────
# config.py  —  Edit these values before running!
# ─────────────────────────────────────────────────────────────────────────────

# 1. Create a free Discord Application at https://discord.com/developers/applications
#    Copy the "Application ID" from the General Information page and paste it here.
DISCORD_CLIENT_ID = "YOUR_DISCORD_CLIENT_ID"

# How often (seconds) to send a keepalive update to Discord.
# Discord rate-limits to ~1 update per 15 seconds — never go below 16.
UPDATE_INTERVAL = 16

# Seconds of no keyboard/mouse input before showing "Away" in Discord.
# Set to 0 to disable idle detection entirely.
IDLE_TIMEOUT = 300   # 5 minutes

# Global hotkey to pause / resume status updates (requires the 'keyboard' package).
# Examples: "windows+shift+p", "ctrl+alt+p"
PAUSE_HOTKEY = "windows+shift+p"

# ─────────────────────────────────────────────────────────────────────────────
# Activity labels — customise the text shown in Discord
# ─────────────────────────────────────────────────────────────────────────────

LABELS = {
    "desktop":   "On Desktop",
    "browser":   "Browsing the Web",
    "explorer":  "Looking at",       # appended with folder name
    "steam":     "Using Steam",
    "vscode":    "Writing Code",
    "music":     "Listening to Music",
    "video":     "Watching a Video",
    "terminal":  "In the Terminal",
    "game":      "Playing",          # appended with game name
    "office":    "Working in",       # appended with app name
    "unknown":   "Doing Something",
}

# ─────────────────────────────────────────────────────────────────────────────
# Process → activity-type mappings
# Keys are lowercase process names (.exe on Windows, binary name on Linux/macOS).
# ─────────────────────────────────────────────────────────────────────────────

BROWSERS = {
    "chrome.exe", "firefox.exe", "msedge.exe", "brave.exe",
    "opera.exe", "operagx.exe", "vivaldi.exe", "arc.exe",
}

TERMINALS = {
    "cmd.exe", "powershell.exe", "windowsterminal.exe", "pwsh.exe",
    "wt.exe", "conhost.exe",
    # Linux / macOS
    "bash", "zsh", "fish", "sh", "gnome-terminal", "konsole",
    "xterm", "alacritty", "kitty", "iterm2",
}

CODE_EDITORS = {
    "code.exe",          # VS Code
    "devenv.exe",        # Visual Studio
    "pycharm64.exe",     # PyCharm
    "idea64.exe",        # IntelliJ
    "webstorm64.exe",    # WebStorm
    "sublime_text.exe",  # Sublime Text
    "notepad++.exe",
    "atom.exe",
    "cursor.exe",
    # Linux / macOS
    "code", "cursor",
}

MUSIC_PLAYERS = {
    "spotify.exe", "musicbee.exe", "foobar2000.exe",
    "itunes.exe", "groove.exe",
    # Linux / macOS
    "spotify",
}

VIDEO_PLAYERS = {
    "vlc.exe", "mpv.exe", "mpc-hc64.exe", "mpc-be64.exe",
    "potplayermini64.exe", "wmplayer.exe",
    # Linux / macOS
    "vlc", "mpv",
}

OFFICE_APPS = {
    "winword.exe":   "Microsoft Word",
    "excel.exe":     "Microsoft Excel",
    "powerpnt.exe":  "Microsoft PowerPoint",
    "onenote.exe":   "Microsoft OneNote",
    "outlook.exe":   "Microsoft Outlook",
    "acrobat.exe":   "Adobe Acrobat",
    "acrord32.exe":  "Adobe Acrobat Reader",
    "soffice.exe":   "LibreOffice",
    # Linux / macOS
    "soffice":       "LibreOffice",
}

STEAM_PROCESSES = {
    "steam.exe", "steamwebhelper.exe",
    "steam",
}

DISCORD_PROCESSES = {
    "discord.exe", "discordptb.exe", "discordcanary.exe",
    "discord",
}

# ─────────────────────────────────────────────────────────────────────────────
# Human-readable display names (shown as the bold Discord header)
# ─────────────────────────────────────────────────────────────────────────────

PROCESS_NAMES: dict[str, str] = {
    "chrome.exe":           "Google Chrome",
    "firefox.exe":          "Mozilla Firefox",
    "msedge.exe":           "Microsoft Edge",
    "brave.exe":            "Brave Browser",
    "opera.exe":            "Opera",
    "operagx.exe":          "Opera GX",
    "vivaldi.exe":          "Vivaldi",
    "arc.exe":              "Arc",
    "code.exe":             "Visual Studio Code",
    "code":                 "Visual Studio Code",
    "devenv.exe":           "Visual Studio",
    "cursor.exe":           "Cursor",
    "cursor":               "Cursor",
    "pycharm64.exe":        "PyCharm",
    "idea64.exe":           "IntelliJ IDEA",
    "webstorm64.exe":       "WebStorm",
    "sublime_text.exe":     "Sublime Text",
    "notepad++.exe":        "Notepad++",
    "cmd.exe":              "Command Prompt",
    "powershell.exe":       "PowerShell",
    "windowsterminal.exe":  "Windows Terminal",
    "wt.exe":               "Windows Terminal",
    "pwsh.exe":             "PowerShell",
    "spotify.exe":          "Spotify",
    "spotify":              "Spotify",
    "musicbee.exe":         "MusicBee",
    "foobar2000.exe":       "foobar2000",
    "itunes.exe":           "iTunes",
    "vlc.exe":              "VLC Media Player",
    "vlc":                  "VLC Media Player",
    "mpv.exe":              "mpv",
    "mpv":                  "mpv",
    "potplayermini64.exe":  "PotPlayer",
    "wmplayer.exe":         "Windows Media Player",
    "steam.exe":            "Steam",
    "steamwebhelper.exe":   "Steam",
    "steam":                "Steam",
    "discord.exe":          "Discord",
    "discordptb.exe":       "Discord PTB",
    "discordcanary.exe":    "Discord Canary",
    "discord":              "Discord",
    "winword.exe":          "Microsoft Word",
    "excel.exe":            "Microsoft Excel",
    "powerpnt.exe":         "Microsoft PowerPoint",
    "onenote.exe":          "Microsoft OneNote",
    "outlook.exe":          "Microsoft Outlook",
    "acrobat.exe":          "Adobe Acrobat",
    "acrord32.exe":         "Adobe Acrobat Reader",
    "soffice.exe":          "LibreOffice",
    "soffice":              "LibreOffice",
}

# ─────────────────────────────────────────────────────────────────────────────
# Icon URLs — used as fallback / platform icons
# All non-exe icons (platform, site) are downloaded from Clearbit and
# re-hosted on catbox.moe at runtime so Discord's CDN can load them.
# ─────────────────────────────────────────────────────────────────────────────

# OS logo shown on the desktop / idle status
PLATFORM_ICONS: dict[str, str] = {
    "Windows": "https://logo.clearbit.com/microsoft.com",
    "Linux":   "https://logo.clearbit.com/kernel.org",
    "Darwin":  "https://logo.clearbit.com/apple.com",
}

# Small corner badge shown when a specific site is detected in the browser
SITE_ICONS: dict[str, str] = {
    "YouTube":        "https://logo.clearbit.com/youtube.com",
    "Netflix":        "https://logo.clearbit.com/netflix.com",
    "Twitch":         "https://logo.clearbit.com/twitch.tv",
    "Disney+":        "https://logo.clearbit.com/disneyplus.com",
    "Spotify Web":    "https://logo.clearbit.com/spotify.com",
    "Amazon Prime":   "https://logo.clearbit.com/primevideo.com",
    "Hulu":           "https://logo.clearbit.com/hulu.com",
    "GitHub":         "https://logo.clearbit.com/github.com",
    "Reddit":         "https://logo.clearbit.com/reddit.com",
    "Twitter":        "https://logo.clearbit.com/twitter.com",
    "Stack Overflow": "https://logo.clearbit.com/stackoverflow.com",
}
