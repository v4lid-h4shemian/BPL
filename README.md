# Beatport Playlist Downloader v1.2

Lädt Tracks von Beatport-Playlists im **FLAC-Format** (44.1 kHz verlustfrei) herunter.

**Voraussetzung:** Aktives Beatport Streaming Professional oder Professional+ Abo (€29.99/€34.99 pro Monat).

## Features

✅ **Batch-Verarbeitung** - Mehrere Playlists aus einer Datei  
✅ **Progress Bar** - Zeigt den Fortschritt an  
✅ **Credentials-Datei** - Login-Daten werden automatisch gelesen  
✅ **Stabil** - Retry-Logik und Error-Handling  
✅ **Graceful Shutdown** - Sauberes Beenden mit Ctrl+C  
✅ **FLAC-Qualität** - Verlustfreies Audio mit deinem Abo

## Installation

```bash
pip install requests
```

## Verwendung

### Login-Daten konfigurieren

Erstelle eine `credentials` Datei im Projektverzeichnis:

```
username: deine@email.de
password: dein_passwort
```

Alternativ werden auch diese Formate unterstützt:
- `username=deine@email.de`
- `password=dein_passwort`
- Oder einfach zwei Zeilen (erste = username, zweite = password)

Die Datei wird automatisch an folgenden Orten gesucht:
1. `./credentials` (aktuelles Verzeichnis)
2. `./credentials.txt` (aktuelles Verzeichnis)
3. `~/.beatport_credentials` (Home-Verzeichnis)

Falls keine Datei gefunden wird, fragt das Programm interaktiv nach den Login-Daten.

### Einzelne Playlist herunterladen

```bash
python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456
```

### Mehrere Playlists aus einer Datei

Erstelle eine Textdatei `playlists.txt` mit einem Link pro Zeile:

```
https://www.beatport.com/playlist/summer-vibes/123456
https://www.beatport.com/playlist/techno-hits/789012
# Kommentare beginnen mit #
https://www.beatport.com/playlist/deep-house/345678
```

Dann:

```bash
python beatport_downloader.py playlists.txt
```

### Mit Login-Daten

```bash
# Über Umgebungsvariablen (empfohlen)
export BEATPORT_USERNAME="deine@email.de"
export BEATPORT_PASSWORD="dein_passwort"
python beatport_downloader.py playlists.txt

# Oder über Parameter
python beatport_downloader.py playlists.txt \
  --username "deine@email.de" \
  --password "dein_passwort"
```

### Custom Output-Verzeichnis

```bash
python beatport_downloader.py playlists.txt --output ./meine_musik
```

## Optionen

| Option | Kurz | Beschreibung |
|--------|------|-------------|
| `--output` | `-o` | Ausgabeverzeichnis (Standard: `.`) |
| `--username` | `-u` | Beatport E-Mail |
| `--password` | `-p` | Beatport Passwort |
| `--delay` | | Verzögerung zwischen Downloads (Sekunden) |

## Ausgabe

Für jede Playlist wird ein Ordner mit dem Playlist-Namen erstellt:

```
./downloads/
├── Summer Vibes/
│   ├── 001 - Artist - Track Name (Extended Mix).flac
│   ├── 002 - Artist - Track Name.flac
│   ├── ...
│   ├── _playlist_metadata.json
│   └── _failed_downloads.json  (falls vorhanden)
└── Techno Hits/
    ├── 001 - ...
    └── ...
```

## Wie es funktioniert

1. **Authentifizierung:** OAuth2-Login über die Beatport API v4
2. **Playlist parsen:** Alle Tracks werden über `/catalog/playlists/{id}/tracks/` abgerufen
3. **FLAC Download:** Jeder Track wird über `/catalog/tracks/{id}/download/` im FLAC-Format gestreamt
4. **Organisation:** Dateien werden im Playlist-Ordner mit fortlaufender Nummerierung gespeichert

## API-Endpunkte

| Endpunkt | Zweck |
|----------|-------|
| `/auth/login/` | Session-Cookies holen |
| `/auth/o/authorize/` | OAuth2 Code holen |
| `/auth/o/token/` | Access/Refresh Token |
| `/catalog/playlists/{id}/` | Playlist-Info |
| `/catalog/playlists/{id}/tracks/` | Alle Tracks |
| `/catalog/tracks/{id}/download/` | FLAC-Stream |

## Voraussetzungen

- Python 3.8+
- `requests` Bibliothek
- **Beatport Streaming Professional Abo** (€29.99/Monat) oder **Professional+** (€34.99/Monat)
- Nur mit diesen Abos ist FLAC-Streaming (44.1 kHz verlustfrei) verfügbar

## Hinweise

- Rate-Limiting ist eingebaut (1 Sekunde zwischen Downloads)
- Bereits vorhandene Dateien werden übersprungen
- Fehlgeschlagene Downloads werden in `_failed_downloads.json` protokolliert
- Token werden automatisch alle 10 Minuten erneuert
- Die heruntergeladenen FLAC-Dateien sind für den persönlichen Gebrauch im Rahmen deines Streaming-Abos

## Bekannte Probleme

- Bei 403-Fehlern: Prüfe ob dein Streaming-Abo aktiv ist
- Token-Expiry: Das Programm handled das automatisch
- Große Playlists: Bei 100+ Tracks kann es länger dauern
