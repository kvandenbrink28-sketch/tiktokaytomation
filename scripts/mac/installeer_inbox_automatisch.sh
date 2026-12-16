#!/bin/bash
# Laat de TikTok-inbox automatisch verwerken: direct als er iets in komt, en elke 5 minuten als vangnet.
# Uitzetten: launchctl bootout gui/$(id -u)/nl.tiktok.inbox && rm ~/Library/LaunchAgents/nl.tiktok.inbox.plist
set -e
SCRIPTS="$HOME/Documents/tiktok-scripts"
PLIST="$HOME/Library/LaunchAgents/nl.tiktok.inbox.plist"
mkdir -p "$HOME/Downloads/TikTok/inbox" "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>nl.tiktok.inbox</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/python3</string><string>$SCRIPTS/inbox.py</string><string>--auto</string>
  </array>
  <key>WatchPaths</key><array><string>$HOME/Downloads/TikTok/inbox</string></array>
  <key>StartInterval</key><integer>300</integer>
  <key>StandardOutPath</key><string>$HOME/Downloads/TikTok/inbox/_log.txt</string>
  <key>StandardErrorPath</key><string>$HOME/Downloads/TikTok/inbox/_log.txt</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/nl.tiktok.inbox" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Inbox-automatisering staat aan."
