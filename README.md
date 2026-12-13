# Beatport Playlist Downloader

Lädt Tracks von Beatport-Playlists im FLAC-Format herunter.

## Installation

```bash
pip install -r requirements.txt
```

## Verwendung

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

### Mit Ausgabeordner

```bash
python beatport_downloader.py playlists.txt --output ./meine_musik
```

### Nur Metadaten (ohne Login)

```bash
python beatport_downloader.py playlists.txt --metadata-only
```

## Authentifizierung

Für den Download von FLAC-Dateien werden Beatport-Login-Daten benötigt.

### Über Umgebungsvariablen (empfohlen)

```bash
export BEATPORT_USERNAME="deine@email.de"
export BEATPORT_PASSWORD="dein_passwort"
python beatport_downloader.py playlists.txt
```

### Über Kommandozeilen-Parameter

```bash
python beatport_downloader.py playlists.txt --username "deine@email.de" --password "dein_passwort"
```

### Interaktiv

Ohne gesetzte Variablen fragt das Programm nach den Login-Daten.

## Optionen

| Option | Kurz | Beschreibung |
|--------|------|-------------|
| `--output` | `-o` | Ausgabeverzeichnis (Standard: `.`) |
| `--username` | `-u` | Beatport E-Mail |
| `--password` | `-p` | Beatport Passwort |
| `--metadata-only` | | Nur Metadaten abrufen |
| `--delay` | | Verzögerung zwischen Downloads (Sekunden) |

## Ausgabe

Für jede Playlist wird ein Ordner mit dem Playlist-Namen erstellt:

```
./meine_musik/
├── Summer Vibes/
│   ├── 001 - Artist - Track Name (Mix).flac
│   ├── 002 - Artist - Track Name.flac
│   ├── ...
│   ├── _playlist_metadata.json
│   └── _failed_downloads.json  (falls vorhanden)
└── Techno Hits/
    ├── 001 - ...
    └── ...
```

## Hinweise

- Das Programm benötigt ein Beatport-Konto mit Download-Berechtigung (gekaufte Tracks oder Streaming-Abo)
- Rate-Limiting ist eingebaut (1 Sekunde zwischen Downloads)
- Bereits vorhandene Dateien werden übersprungen
- Fehlgeschlagene Downloads werden in `_failed_downloads.json` protokolliert

## Voraussetzungen

- Python 3.8+
- `requests` Bibliothek
- Beatport-Konto (für FLAC-Downloads)
