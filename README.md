# moonvoice

**Talk to your code. It talks back.**

[English](#english) · [Deutsch](#deutsch)

## English

moonvoice is a voice mode for Claude Code on Windows. Hold a key, speak, let go, and Claude answers in its own voice. Speech recognition and the voice run entirely on your PC, no recording ever leaves it.

### Requirements

- Windows 10 or 11
- Claude Code 2.1.275 or newer
- A microphone and speakers, or a headset

With an NVIDIA graphics card with about 8 GB of video memory or more, you get the cloned high-quality voice. That needs around 16 GB of disk space. Without an NVIDIA card, moonvoice runs in processor mode with fast standard voices and needs about 1.5 GB.

### Installation

In Claude Code:

```
/plugin marketplace add eclipzemedia/moonvoice
/plugin install moonvoice@eclipzemedia
```

Then type `/moonvoice`. Claude asks for your activation code, which you'll find on the confirmation page after your purchase. It works on all your PCs, but voice mode runs on one of them at a time. If you've lost it, go to moonvoice.eclipze.io/code, or right-click the tray icon and choose "Show activation code".

On first start, moonvoice sets itself up. Claude asks which folder to install into, downloads Python and the models, and lets you know when everything is ready. Then reconnect the server once (`/mcp`, select `plugin:moonvoice:voice`, then "Reconnect") and run `/moonvoice` again. Claude then gives you a short spoken introduction and asks whether the talk key suits you.

### Usage

`/moonvoice` starts voice mode, saying "voice mode off" ends it.

The default talk key is **F9**. Every keyboard has it, laptops included, whatever the layout. Hold it while you speak and let go when you're done. On some laptops the top row controls volume and brightness by default, so you hold Fn with it. If you'd rather use another key, just tell Claude or pick one in the tray menu under "Change key". In the menu you can also switch to "Toggle" (press once to start, again to stop) or to "Voice activation", where you just start talking. While Claude is speaking you can interrupt at any time, with the key or simply by talking.

With "Wake up with push-to-talk" switched on (the default), the key also wakes Claude after the conversation has ended.

#### The tray icon

The crescent moon in the bottom right shows what moonvoice is doing:

| Colour | Meaning |
|---|---|
| grey | voice mode off |
| moonlight | asleep |
| yellow | Claude is working |
| blue | listening |
| violet | speaking |
| green | recording |

Right-click it for all settings: talk key, microphone, speakers, voice, language, volume, sounds and performance mode. You can also just tell Claude what to change, for example "switch to the male voice" or "performance mode on".

moonvoice starts in your Windows language and falls back to English if that language isn't supported. The menu language can be set separately: English, German, French, Spanish, Italian, Portuguese, Dutch, Polish, Japanese and Chinese.

#### Approvals by voice

What you say reaches Claude as a tool result, not as a typed message, so Claude Code doesn't count it as your approval for sensitive steps such as `git push`. If you want to approve a specific command by voice, allow it once via `/permissions`, as narrowly as possible, for example `Bash(git push origin main)`. A broad rule like `Bash(git push:*)` would also allow `--force`.

#### Reporting a problem

Right-click the icon and choose "Report a problem …" to put a zip file on your desktop. It contains the log, your settings and some system information, but no recordings and no licence data. You can send it to us through the contact page at moonvoice.eclipze.io. moonvoice itself never sends anything.

### Uninstalling

```
/moonvoice:uninstall
/plugin uninstall moonvoice@eclipzemedia
```

### Privacy

Your speech is processed only on your PC. Settings and the log are kept in the plugin's data folder (`~/.claude/plugins/data/moonvoice-eclipzemedia/`). Only the recognised text goes to Claude, just like anything you type.

### Licence

moonvoice is commercial software, see [LICENSE](LICENSE) for the terms. One code covers all your PCs, with voice mode running on one at a time. Third-party components and their licences are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Deutsch

moonvoice ist ein Sprachmodus für Claude Code unter Windows. Du hältst eine Taste gedrückt, sprichst und lässt los, und Claude antwortet mit eigener Stimme. Spracherkennung und Stimme laufen komplett auf deinem PC, es geht keine Aufnahme ins Internet.

### Voraussetzungen

- Windows 10 oder 11
- Claude Code 2.1.275 oder neuer
- Mikrofon und Lautsprecher oder ein Headset

Mit einer NVIDIA-Grafikkarte ab etwa 8 GB Grafikspeicher bekommst du die geklonte Stimme in hoher Qualität. Dafür brauchst du rund 16 GB Platz auf der Festplatte. Ohne NVIDIA-Karte läuft moonvoice im Prozessor-Modus mit schnellen Standardstimmen und braucht etwa 1,5 GB.

### Installation

In Claude Code:

```
/plugin marketplace add eclipzemedia/moonvoice
/plugin install moonvoice@eclipzemedia
```

Danach gibst du `/moonvoice` ein. Claude fragt dich nach deinem Freischaltcode, den du nach dem Kauf auf der Bestätigungsseite findest. Er gilt für alle deine PCs, der Sprachmodus läuft aber immer nur auf einem gleichzeitig. Falls du ihn nicht mehr hast, findest du ihn unter moonvoice.eclipze.io/code oder per Rechtsklick auf das Symbol in der Taskleiste unter „Freischaltcode anzeigen“.

Beim ersten Start richtet sich moonvoice selbst ein. Claude fragt, in welchen Ordner installiert werden soll, lädt Python und die Modelle herunter und meldet sich, wenn alles fertig ist. Danach verbindest du den Server einmal neu (`/mcp`, dort `plugin:moonvoice:voice` und „Reconnect“) und rufst `/moonvoice` noch einmal auf. Claude stellt sich dann kurz vor und fragt, ob die Sprechtaste für dich passt.

### Benutzung

Mit `/moonvoice` startest du den Sprachmodus, mit „Sprachmodus aus“ beendest du ihn.

Die Sprechtaste ist standardmäßig **F9**. Die gibt es auf jeder Tastatur, auch auf Laptops, unabhängig vom Layout. Du hältst sie beim Sprechen gedrückt und lässt los, wenn du fertig bist. Auf manchen Laptops steuert die obere Tastenreihe zuerst Lautstärke und Helligkeit, dann hältst du die Fn-Taste dazu. Möchtest du lieber eine andere Taste, sag es Claude oder wähl sie im Menü unter „Taste ändern“. Dort kannst du auch auf „Umschalten“ wechseln (einmal drücken zum Starten, noch einmal zum Beenden) oder auf „Sprachaktivierung“, dann redest du einfach los. Wenn Claude gerade spricht, kannst du jederzeit unterbrechen, mit der Taste oder indem du einfach anfängst zu reden.

Mit „Aufwecken per Sprechtaste“ (standardmäßig an) weckt die Taste Claude auch nach dem Gespräch wieder auf.

#### Das Symbol in der Taskleiste

Die Mondsichel unten rechts zeigt, was moonvoice gerade macht:

| Farbe | Bedeutung |
|---|---|
| grau | Sprachmodus aus |
| mondhell | schläft |
| gelb | Claude arbeitet |
| blau | hört zu |
| violett | spricht |
| grün | nimmt auf |

Per Rechtsklick erreichst du alle Einstellungen: Sprechtaste, Mikrofon, Lautsprecher, Stimme, Sprache, Lautstärke, Töne und den Performance-Modus. Du kannst Claude auch einfach sagen, was du ändern willst, zum Beispiel „Stell auf die männliche Stimme um“ oder „Performance-Modus an“.

moonvoice startet in der Sprache deines Windows. Wird diese Sprache nicht unterstützt, nimmt es Englisch. Die Sprache des Menüs lässt sich unabhängig davon einstellen. Zur Auswahl stehen Deutsch, Englisch, Französisch, Spanisch, Italienisch, Portugiesisch, Niederländisch, Polnisch, Japanisch und Chinesisch.

#### Freigaben per Sprache

Was du sagst, kommt bei Claude als Ergebnis eines Werkzeugs an und nicht als getippte Nachricht. Claude Code zählt es deshalb nicht als deine Zustimmung zu heiklen Schritten wie `git push`. Wenn du einen bestimmten Befehl trotzdem per Sprache freigeben willst, erlaubst du ihn einmal über `/permissions`, und zwar möglichst genau, etwa `Bash(git push origin main)`. Eine breite Regel wie `Bash(git push:*)` würde auch `--force` erlauben.

#### Fehler melden

Rechtsklick auf das Symbol und „Fehler melden …“ legt eine Zip-Datei auf deinen Desktop. Darin sind Protokoll, Einstellungen und ein paar Systemdaten, aber keine Aufnahmen und keine Lizenzdaten. Die Datei kannst du uns über die Kontaktseite auf moonvoice.eclipze.io schicken. moonvoice selbst sendet nichts.

### Deinstallation

```
/moonvoice:uninstall
/plugin uninstall moonvoice@eclipzemedia
```

### Datenschutz

Deine Sprache wird nur auf deinem PC verarbeitet. Einstellungen und Protokoll liegen im Datenordner des Plugins (`~/.claude/plugins/data/moonvoice-eclipzemedia/`). An Claude geht nur der erkannte Text, genau wie bei einer getippten Eingabe.

### Lizenz

moonvoice ist kommerzielle Software, die Bedingungen stehen in [LICENSE](LICENSE). Ein Code gilt für alle deine PCs, der Sprachmodus läuft auf einem gleichzeitig. Welche fremden Bausteine enthalten sind und unter welcher Lizenz sie stehen, findest du in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
