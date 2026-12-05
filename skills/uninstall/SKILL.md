---
name: moonvoice-uninstall
description: Entfernt moonvoice vollständig (Modelle, Python, Einstellungen), auch einen bei der Einrichtung gewählten eigenen Ordner.
disable-model-invocation: true
---

# moonvoice entfernen

1. Läuft der Sprachmodus, zuerst `mcp__plugin_moonvoice_voice__voice_mode(active=false)`.
2. Frag den User einmal, ob wirklich alles gelöscht werden soll (Modelle, Python, Einstellungen, eigene Stimmen).
3. Ja: mit dem Bash-Tool `powershell -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}/scripts/setup.ps1" -Data "${CLAUDE_PLUGIN_DATA}" -Uninstall` (löscht einen eigenen Ordner außerhalb des Plugin-Datenordners).
4. Dann dem User sagen: `/plugin uninstall moonvoice@eclipzemedia` entfernt das Plugin und seinen Datenordner, danach Claude Code neu starten.
