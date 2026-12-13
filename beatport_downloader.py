#!/usr/bin/env python3
"""
Beatport Playlist Downloader (No-Login Version)
================================================
Lädt Preview-Tracks von Beatport-Playlists herunter und erstellt Tracklisten.

Ohne Login möglich:
- Preview-Dateien (MP3, ~90 Sekunden) herunterladen
- Kostenlose Tracks erkennen und herunterladen
- Tracklisten mit Kauf-Links erstellen
- Metadaten als JSON speichern

Verwendung:
    python beatport_downloader.py <link_oder_datei>

Beispiele:
    python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456
    python beatport_downloader.py playlists.txt
"""

import os
import re
import sys
import json
import time
import argparse
import requests
from pathlib import Path
from urllib.parse import urlparse


class BeatportScraper:
    """Scrapt Beatport-Daten ohne Login."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/html, */*",
            "Accept-Language": "en-US,en;q=0.5",
        })
    
    def extract_playlist_id(self, url: str) -> str:
        """Extrahiert die Playlist-ID aus einer Beatport-URL."""
        parsed = urlparse(url)
        path_parts = [p for p in parsed.path.split('/') if p]
        
        if 'playlist' in path_parts:
            idx = path_parts.index('playlist')
            for part in reversed(path_parts[idx+1:]):
                if part.isdigit():
                    return part
        
        match = re.search(r'/(\d+)(?:\?|$)', url)
        if match:
            return match.group(1)
        
        raise ValueError(f"Konnte keine Playlist-ID aus URL extrahieren: {url}")
    
    def get_playlist_data_from_web(self, url: str) -> dict:
        """Ruft Playlist-Daten über die Website ab (Next.js __NEXT_DATA__)."""
        print(f"[*] Lade Playlist-Seite: {url}")
        response = self.session.get(url)
        response.raise_for_status()
        
        # Suche nach __NEXT_DATA__
        match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', response.text)
        if match:
            data = json.loads(match.group(1))
            return data
        
        return None
    
    def extract_tracks_from_next_data(self, data: dict) -> tuple:
        """Extrahiert Track-Daten aus Next.js __NEXT_DATA__."""
        if not 
            raise Exception("Keine Daten gefunden")
        
        props = data.get("props", {}).get("pageProps", {})
        dehydrated = props.get("dehydratedState", {})
        queries = dehydrated.get("queries", [])
        
        tracks = []
        playlist_name = "Unknown Playlist"
        
        for query in queries:
            query_data = query.get("state", {}).get("data", {})
            
            # Playlist-Name finden
            if isinstance(query_data, dict) and query_data.get("name"):
                playlist_name = query_data["name"]
            
            # Tracks finden
            if isinstance(query_data, dict) and "results" in query_
                for item in query_data["results"]:
                    if isinstance(item, dict):
                        # Track kann direkt oder in "track" Feld sein
                        track = item.get("track", item)
                        if isinstance(track, dict) and track.get("id") and track.get("name"):
                            tracks.append(track)
        
        return playlist_name, tracks
    
    def get_playlist_tracks(self, url: str) -> tuple:
        """Ruft alle Tracks einer Playlist ab."""
        playlist_id = self.extract_playlist_id(url)
        print(f"[+] Playlist-ID: {playlist_id}")
        
        # Versuche über Website
        data = self.get_playlist_data_from_web(url)
        playlist_name, tracks = self.extract_tracks_from_next_data(data)
        
        if not tracks:
            # Fallback: Versuche über API (ohne Auth für öffentliche Playlists)
            print("[*] Versuche API-Fallback...")
            try:
                api_url = f"https://api.beatport.com/v4/catalog/playlists/{playlist_id}/tracks/"
                response = self.session.get(api_url, params={"per_page": 100})
                
                if response.status_code == 200:
                    data = response.json()
                    tracks = data.get("results", [])
                    
                    # Playlist-Name holen
                    info_url = f"https://api.beatport.com/v4/catalog/playlists/{playlist_id}/"
                    info_response = self.session.get(info_url)
                    if info_response.status_code == 200:
                        playlist_name = info_response.json().get("name", playlist_name)
            except Exception as e:
                print(f"[!] API-Fallback fehlgeschlagen: {e}")
        
        return playlist_name, tracks
    
    def download_preview(self, track: dict, output_dir: Path, index: int = 0) -> bool:
        """Lädt die Preview-Datei eines Tracks herunter."""
        track_id = str(track.get("id", ""))
        track_name = track.get("name", "Unknown")
        mix_name = track.get("mix_name", "")
        
        # Künstler-Namen extrahieren
        artists = track.get("artists", [])
        artist_names = ", ".join([a.get("name", "") for a in artists if a.get("name")])
        if not artist_names:
            artist_names = "Unknown Artist"
        
        # Preview-URL aus sample_url oder construct
        sample_url = track.get("sample_url")
        if not sample_url:
            # Construct preview URL (LOFI MP3)
            # Format: https://geo-samples.beatport.com/track/{uuid}.LOFI.mp3
            # Wir brauchen die UUID, die nicht immer verfügbar ist
            # Fallback: Versuche über Track-ID
            print(f"  [!] Keine Preview-URL für: {artist_names} - {track_name}")
            return False
        
        # Dateinamen erstellen
        if mix_name:
            filename = f"{index:03d} - {artist_names} - {track_name} ({mix_name}) [PREVIEW].mp3"
        else:
            filename = f"{index:03d} - {artist_names} - {track_name} [PREVIEW].mp3"
        
        # Ungültige Zeichen entfernen
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filepath = output_dir / filename
        
        # Überspringen wenn bereits vorhanden
        if filepath.exists():
            print(f"  [~] Übersprungen (bereits vorhanden): {filename}")
            return True
        
        # Preview herunterladen
        try:
            print(f"  [↓] Lade Preview: {filename}")
            
            response = self.session.get(sample_url, stream=True)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            file_size = filepath.stat().st_size
            print(f"  [✓] Gespeichert: {filename} ({file_size / 1024:.1f} KB)")
            return True
            
        except Exception as e:
            print(f"  [-] Fehler beim Download: {filename}: {e}")
            if filepath.exists():
                filepath.unlink()
            return False
    
    def process_playlist(self, url: str, output_base: Path = None, download_previews: bool = True) -> dict:
        """Verarbeitet eine komplette Playlist."""
        if output_base is None:
            output_base = Path(".")
        
        # Playlist-ID extrahieren
        playlist_id = self.extract_playlist_id(url)
        print(f"\n{'='*60}")
        print(f"Playlist-ID: {playlist_id}")
        print(f"URL: {url}")
        print(f"{'='*60}")
        
        # Tracks abrufen
        print("[*] Rufe Tracks ab...")
        try:
            playlist_name, tracks = self.get_playlist_tracks(url)
        except Exception as e:
            print(f"[-] Fehler beim Abrufen der Tracks: {e}")
            return {"success": False, "error": str(e)}
        
        if not tracks:
            print("[-] Keine Tracks gefunden")
            return {"success": False, "error": "Keine Tracks gefunden"}
        
        print(f"[+] Playlist: {playlist_name}")
        print(f"[+] {len(tracks)} Tracks gefunden")
        
        # Output-Verzeichnis erstellen
        safe_name = re.sub(r'[<>:"/\\|?*]', '_', playlist_name)
        output_dir = output_base / safe_name
        output_dir.mkdir(parents=True, exist_ok=True)
        print(f"[+] Ausgabeordner: {output_dir}")
        
        # Track-Metadaten speichern
        metadata_file = output_dir / "_playlist_metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump({
                "playlist_name": playlist_name,
                "playlist_id": playlist_id,
                "url": url,
                "tracks": tracks,
            }, f, indent=2, ensure_ascii=False)
        print(f"[+] Metadaten gespeichert: {metadata_file}")
        
        # Tracklist erstellen
        tracklist_file = output_dir / "_tracklist.txt"
        with open(tracklist_file, 'w', encoding='utf-8') as f:
            f.write(f"# {playlist_name}\n")
            f.write(f"# {url}\n")
            f.write(f"# {len(tracks)} Tracks\n\n")
            
            for i, track in enumerate(tracks, 1):
                artists = track.get("artists", [])
                artist_names = ", ".join([a.get("name", "") for a in artists if a.get("name")])
                name = track.get("name", "Unknown")
                mix = track.get("mix_name", "")
                label = track.get("release", {}).get("label", {}).get("name", "")
                track_url = track.get("url", "")
                
                if mix:
                    f.write(f"{i:03d}. {artist_names} - {name} ({mix})")
                else:
                    f.write(f"{i:03d}. {artist_names} - {name}")
                
                if label:
                    f.write(f" [{label}]")
                
                f.write("\n")
                
                if track_url:
                    f.write(f"     {track_url}\n")
                
                f.write("\n")
        
        print(f"[+] Tracklist gespeichert: {tracklist_file}")
        
        # Previews herunterladen
        successful = 0
        failed = 0
        failed_tracks = []
        
        if download_previews:
            print(f"\n[*] Lade {len(tracks)} Previews herunter...")
            
            for i, track in enumerate(tracks, 1):
                track_name = track.get("name", "Unknown")
                artists = track.get("artists", [])
                artist_names = ", ".join([a.get("name", "") for a in artists if a.get("name")])
                
                print(f"\n[{i}/{len(tracks)}] {artist_names} - {track_name}")
                
                if self.download_preview(track, output_dir, i):
                    successful += 1
                else:
                    failed += 1
                    failed_tracks.append({
                        "id": track.get("id"),
                        "name": track_name,
                        "artists": artist_names,
                        "url": track.get("url", "")
                    })
                
                # Rate-Limiting
                time.sleep(0.5)
        else:
            successful = len(tracks)
        
        # Zusammenfassung
        print(f"\n{'='*60}")
        print(f"ZUSAMMENFASSUNG")
        print(f"{'='*60}")
        print(f"Playlist: {playlist_name}")
        print(f"Tracks gesamt: {len(tracks)}")
        
        if download_previews:
            print(f"Previews heruntergeladen: {successful}")
            print(f"Previews fehlgeschlagen: {failed}")
            
            if failed_tracks:
                print(f"\nFehlgeschlagene Previews:")
                for ft in failed_tracks:
                    print(f"  - {ft['artists']} - {ft['name']}")
                
                failed_file = output_dir / "_failed_previews.json"
                with open(failed_file, 'w', encoding='utf-8') as f:
                    json.dump(failed_tracks, f, indent=2, ensure_ascii=False)
                print(f"\nListe gespeichert: {failed_file}")
        
        # Kauf-Links erstellen
        purchase_file = output_dir / "_purchase_links.txt"
        with open(purchase_file, 'w', encoding='utf-8') as f:
            f.write(f"# {playlist_name} - Kauf-Links\n")
            f.write(f"# Kaufe diese Tracks legal auf Beatport:\n")
            f.write(f"# {url}\n\n")
            
            for i, track in enumerate(tracks, 1):
                artists = track.get("artists", [])
                artist_names = ", ".join([a.get("name", "") for a in artists if a.get("name")])
                name = track.get("name", "Unknown")
                mix = track.get("mix_name", "")
                track_url = track.get("url", "")
                
                if mix:
                    f.write(f"{i:03d}. {artist_names} - {name} ({mix})\n")
                else:
                    f.write(f"{i:03d}. {artist_names} - {name}\n")
                
                if track_url:
                    f.write(f"     {track_url}\n")
                
                f.write("\n")
        
        print(f"[+] Kauf-Links gespeichert: {purchase_file}")
        
        return {
            "success": True,
            "playlist_name": playlist_name,
            "total": len(tracks),
            "previews_downloaded": successful if download_previews else 0,
            "previews_failed": failed if download_previews else 0,
            "output_dir": str(output_dir),
        }


def read_links(input_arg: str) -> list:
    """Liest Links aus einer Datei oder gibt den einzelnen Link zurück."""
    # Prüfe ob es eine Datei ist
    if os.path.isfile(input_arg):
        with open(input_arg, 'r', encoding='utf-8') as f:
            links = []
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    links.append(line)
        return links
    
    # Prüfe ob es eine gültige URL ist
    if input_arg.startswith("http://") or input_arg.startswith("https://"):
        return [input_arg]
    
    raise ValueError(f"Ungültige Eingabe: {input_arg}. Erwartet eine URL oder Dateipfad.")


def main():
    parser = argparse.ArgumentParser(
        description="Beatport Playlist Downloader (No-Login) - Lädt Previews und erstellt Tracklisten",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele:
  %(prog)s https://www.beatport.com/playlist/my-playlist/123456
  %(prog)s playlists.txt
  %(prog)s --output ./music playlists.txt
  %(prog)s --no-previews playlists.txt  # Nur Metadaten, keine Previews
  
Was ohne Login möglich ist:
  ✓ Preview-Dateien (~90 Sek. MP3) herunterladen
  ✓ Tracklisten mit Kauf-Links erstellen
  ✓ Metadaten als JSON speichern
  ✓ Kostenlose Tracks erkennen
  
Hinweis:
  Die vollständigen FLAC-Dateien sind kostenpflichtig und erfordern
  einen Kauf auf Beatport. Dieses Tool lädt nur die kostenlosen Previews.
        """
    )
    
    parser.add_argument(
        "input",
        help="Beatport-Playlist-URL oder Pfad zu einer Textdatei mit Links (ein Link pro Zeile)"
    )
    parser.add_argument(
        "--output", "-o",
        default=".",
        help="Ausgabeverzeichnis (Standard: aktuelles Verzeichnis)"
    )
    parser.add_argument(
        "--no-previews",
        action="store_true",
        help="Keine Previews herunterladen, nur Metadaten und Tracklisten"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Verzögerung zwischen Downloads in Sekunden (Standard: 0.5)"
    )
    
    args = parser.parse_args()
    
    # Links lesen
    try:
        links = read_links(args.input)
    except ValueError as e:
        print(f"[-] Fehler: {e}")
        sys.exit(1)
    
    print(f"[+] {len(links)} Playlist-Link(s) gefunden")
    print(f"[+] Modus: {'Nur Metadaten' if args.no_previews else 'Previews + Metadaten'}")
    
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Scraper initialisieren
    scraper = BeatportScraper()
    
    # Playlists verarbeiten
    results = []
    
    for i, link in enumerate(links, 1):
        print(f"\n{'#'*60}")
        print(f"# Playlist {i}/{len(links)}")
        print(f"{'#'*60}")
        
        try:
            result = scraper.process_playlist(
                link, 
                output_dir, 
                download_previews=not args.no_previews
            )
            results.append({"url": link, **result})
        except Exception as e:
            print(f"[-] Fehler: {e}")
            results.append({
                "url": link,
                "error": str(e),
                "status": "failed"
            })
        
        # Pause zwischen Playlists
        if i < len(links):
            time.sleep(args.delay * 2)
    
    # Gesamtergebnis
    print(f"\n{'='*60}")
    print(f"GESAMTERGEBNIS")
    print(f"{'='*60}")
    
    total_tracks = 0
    total_previews = 0
    
    for r in results:
        if r.get("success"):
            playlist_name = r.get("playlist_name", "Unknown")
            total = r.get("total", 0)
            previews = r.get("previews_downloaded", 0)
            total_tracks += total
            total_previews += previews
            
            if args.no_previews:
                print(f"  [✓] {playlist_name} - {total} Tracks (Metadaten)")
            else:
                print(f"  [✓] {playlist_name} - {previews}/{total} Previews heruntergeladen")
        else:
            print(f"  [-] {r.get('url', '')} - Fehler: {r.get('error', 'Unbekannt')}")
    
    print(f"\n[+] Gesamt: {total_tracks} Tracks, {total_previews} Previews")
    print(f"[+] Fertig! Ausgabe in: {output_dir.absolute()}")
    
    if not args.no_previews:
        print(f"\n[ℹ] Hinweis: Previews sind ~90 Sekunden MP3-Dateien.")
        print(f"    Die vollständigen FLAC-Dateien kannst du auf Beatport kaufen:")
        print(f"    https://www.beatport.com")


if __name__ == "__main__":
    main()
