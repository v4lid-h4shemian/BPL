#!/usr/bin/env python3
"""
Beatport Playlist Downloader (FLAC mit Streaming-Abo)
======================================================
Lädt Tracks von Beatport-Playlists im FLAC-Format herunter.
Benötigt ein aktives Beatport Streaming Professional/Professional+ Abo.

Verwendung:
    python beatport_downloader.py <link_oder_datei>

Beispiele:
    python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456
    python beatport_downloader.py playlists.txt

Die Datei playlists.txt enthält einen Link pro Zeile.

Authentifizierung:
    Das Programm benötigt Beatport-Login-Daten (E-Mail und Passwort).
    Diese können über Umgebungsvariablen oder interaktiv eingegeben werden:
    
    export BEATPORT_USERNAME="deine@email.de"
    export BEATPORT_PASSWORD="dein_passwort"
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


class BeatportAuth:
    """Handhabt die OAuth2-Authentifizierung bei Beatport."""
    
    BASE_URL = "https://api.beatport.com/v4"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
        })
        self.access_token = None
        self.refresh_token = None
        self.client_id = None
        self.token_expiry = 0
    
    def get_client_id(self) -> str:
        """Extrahiert die Client-ID aus den Beatport Developer Docs."""
        if self.client_id:
            return self.client_id
        
        print("[*] Rufe Client-ID ab...")
        try:
            response = self.session.get("https://api.beatport.com/v4/docs/")
            response.raise_for_status()
            
            js_files = re.findall(r'/static/btprt/[^"]+\.js', response.text)
            
            for js_file in js_files:
                js_url = f"https://api.beatport.com{js_file}"
                js_response = self.session.get(js_url)
                if js_response.status_code == 200:
                    match = re.search(r"API_CLIENT_ID:\s*['\"]([^'\"]+)['\"]", js_response.text)
                    if match:
                        self.client_id = match.group(1)
                        print(f"[+] Client-ID gefunden: {self.client_id[:8]}...")
                        return self.client_id
            
            raise Exception("Client-ID konnte nicht extrahiert werden")
        except Exception as e:
            raise Exception(f"Fehler beim Abrufen der Client-ID: {e}")
    
    def login(self, username: str, password: str) -> bool:
        """Führt den Login-Flow durch und holt Access/Refresh Tokens."""
        try:
            client_id = self.get_client_id()
            
            print("[*] Logge ein bei Beatport...")
            login_response = self.session.post(
                f"{self.BASE_URL}/auth/login/",
                json={"username": username, "password": password},
                headers={"Content-Type": "application/json"}
            )
            
            if login_response.status_code == 403:
                raise Exception("Ungültige Login-Daten. Bitte überprüfe Username und Passwort.")
            login_response.raise_for_status()
            
            print("[*] Autorisiere OAuth2...")
            redirect_uri = "https://api.beatport.com/v4/auth/o/post-message/"
            auth_url = (
                f"{self.BASE_URL}/auth/o/authorize/"
                f"?client_id={client_id}"
                f"&response_type=code"
                f"&redirect_uri={redirect_uri}"
            )
            
            auth_response = self.session.get(
                auth_url,
                allow_redirects=False
            )
            
            if auth_response.status_code in (301, 302):
                location = auth_response.headers.get("Location", "")
                code_match = re.search(r'[?&]code=([^&]+)', location)
                if code_match:
                    code = code_match.group(1)
                else:
                    raise Exception(f"Auth-Code nicht gefunden in Location: {location}")
            else:
                raise Exception(f"Unerwarteter Status bei Autorisierung: {auth_response.status_code}")
            
            print("[*] Tausche Code gegen Tokens...")
            token_response = self.session.post(
                f"{self.BASE_URL}/auth/o/token/",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "client_id": client_id,
                    "redirect_uri": redirect_uri,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            token_response.raise_for_status()
            
            token_data = token_response.json()
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token")
            self.token_expiry = time.time() + token_data.get("expires_in", 600) - 30
            
            print("[+] Erfolgreich authentifiziert!")
            return True
            
        except Exception as e:
            print(f"[-] Authentifizierung fehlgeschlagen: {e}")
            return False
    
    def refresh(self) -> bool:
        """Erneuert das Access Token mit dem Refresh Token."""
        if not self.refresh_token:
            return False
        
        try:
            client_id = self.get_client_id()
            response = self.session.post(
                f"{self.BASE_URL}/auth/o/token/",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token,
                    "client_id": client_id,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token", self.refresh_token)
            self.token_expiry = time.time() + token_data.get("expires_in", 600) - 30
            
            return True
        except Exception as e:
            print(f"[-] Token-Refresh fehlgeschlagen: {e}")
            return False
    
    def ensure_valid_token(self) -> bool:
        """Stellt sicher, dass ein gültiges Token vorhanden ist."""
        if not self.access_token:
            return False
        
        if time.time() >= self.token_expiry:
            return self.refresh()
        
        return True
    
    def get_headers(self) -> dict:
        """Gibt die Auth-Header zurück."""
        if not self.access_token:
            raise Exception("Nicht authentifiziert. Bitte zuerst login() aufrufen.")
        
        self.ensure_valid_token()
        
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
        }


class BeatportPlaylist:
    """Repräsentiert eine Beatport-Playlist und lädt Tracks herunter."""
    
    BASE_URL = "https://api.beatport.com/v4"
    
    def __init__(self, auth: BeatportAuth):
        self.auth = auth
        self.session = requests.Session()
    
    def extract_playlist_id(self, url: str) -> str:
        """Extrahiert die Playlist-ID aus einer Beatport-URL."""
        parsed = urlparse(url)
        path_parts = [p for p in parsed.path.split('/') if p]
        
        if 'playlist' in path_parts:
            idx = path_parts.index('playlist')
            if idx + 1 < len(path_parts):
                potential_id = path_parts[-1]
                if potential_id.isdigit():
                    return potential_id
                if len(path_parts) > idx + 1:
                    for part in reversed(path_parts[idx+1:]):
                        if part.isdigit():
                            return part
        
        match = re.search(r'/(\d+)(?:\?|$)', url)
        if match:
            return match.group(1)
        
        raise ValueError(f"Konnte keine Playlist-ID aus URL extrahieren: {url}")
    
    def get_playlist_info(self, playlist_id: str) -> dict:
        """Ruft die Playlist-Informationen ab."""
        url = f"{self.BASE_URL}/catalog/playlists/{playlist_id}/"
        response = self.session.get(url, headers=self.auth.get_headers())
        response.raise_for_status()
        return response.json()
    
    def get_playlist_tracks(self, playlist_id: str, per_page: int = 100) -> list:
        """Ruft alle Tracks einer Playlist ab (mit Pagination)."""
        tracks = []
        page = 1
        
        while True:
            url = f"{self.BASE_URL}/catalog/playlists/{playlist_id}/tracks/"
            params = {"page": page, "per_page": per_page}
            
            response = self.session.get(url, headers=self.auth.get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            results = data.get("results", [])
            tracks.extend(results)
            
            print(f"  [+] Seite {page}: {len(results)} Tracks geladen (Gesamt: {len(tracks)})")
            
            if not data.get("next"):
                break
            
            page += 1
            time.sleep(0.5)
        
        return tracks
    
    def download_track_flac(self, track_id: str, filepath: Path) -> bool:
        """Lädt einen Track im FLAC-Format über den Download-Endpunkt herunter."""
        # Verwende den /download/ Endpunkt der die rohe Datei streamt
        url = f"{self.BASE_URL}/catalog/tracks/{track_id}/download/"
        
        try:
            response = self.session.get(
                url,
                headers=self.auth.get_headers(),
                stream=True
            )
            
            if response.status_code == 403:
                print(f"  [!] Zugriff verweigert (403). Möglicherweise kein aktives Streaming-Abo?")
                return False
            
            response.raise_for_status()
            
            # Prüfe Content-Type
            content_type = response.headers.get("Content-Type", "")
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            file_size = filepath.stat().st_size
            if file_size < 1000:  # Zu klein, wahrscheinlich kein echter Track
                print(f"  [!] Datei zu klein ({file_size} Bytes), wahrscheinlich kein gültiger Track")
                filepath.unlink()
                return False
            
            return True
            
        except Exception as e:
            print(f"  [-] Fehler beim Download: {e}")
            if filepath.exists():
                filepath.unlink()
            return False
    
    def download_track(self, track: dict, output_dir: Path, index: int = 0) -> bool:
        """Lädt einen einzelnen Track herunter."""
        track_id = str(track.get("id", ""))
        track_name = track.get("name", "Unknown")
        mix_name = track.get("mix_name", "")
        
        artists = track.get("artists", [])
        artist_names = ", ".join([a.get("name", "") for a in artists if a.get("name")])
        if not artist_names:
            artist_names = "Unknown Artist"
        
        if mix_name:
            filename = f"{index:03d} - {artist_names} - {track_name} ({mix_name}).flac"
        else:
            filename = f"{index:03d} - {artist_names} - {track_name}.flac"
        
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filepath = output_dir / filename
        
        if filepath.exists():
            print(f"  [~] Übersprungen (bereits vorhanden): {filename}")
            return True
        
        print(f"  [↓] Lade FLAC herunter: {filename}")
        
        if self.download_track_flac(track_id, filepath):
            file_size = filepath.stat().st_size
            print(f"  [✓] Gespeichert: {filename} ({file_size / 1024 / 1024:.1f} MB)")
            return True
        else:
            return False
    
    def process_playlist(self, url: str, output_base: Path = None) -> dict:
        """Verarbeitet eine komplette Playlist."""
        if output_base is None:
            output_base = Path(".")
        
        playlist_id = self.extract_playlist_id(url)
        print(f"\n{'='*60}")
        print(f"Playlist-ID: {playlist_id}")
        print(f"URL: {url}")
        print(f"{'='*60}")
        
        print("[*] Rufe Playlist-Informationen ab...")
        try:
            playlist_info = self.get_playlist_info(playlist_id)
        except Exception as e:
            print(f"[-] Fehler beim Abrufen der Playlist: {e}")
            return {"success": False, "error": str(e)}
        
        playlist_name = playlist_info.get("name", f"playlist_{playlist_id}")
        safe_name = re.sub(r'[<>:"/\\|?*]', '_', playlist_name)
        
        print(f"[+] Playlist: {playlist_name}")
        
        output_dir = output_base / safe_name
        output_dir.mkdir(parents=True, exist_ok=True)
        print(f"[+] Ausgabeordner: {output_dir}")
        
        print("[*] Rufe Tracks ab...")
        try:
            tracks = self.get_playlist_tracks(playlist_id)
        except Exception as e:
            print(f"[-] Fehler beim Abrufen der Tracks: {e}")
            return {"success": False, "error": str(e)}
        
        print(f"[+] {len(tracks)} Tracks gefunden")
        
        metadata_file = output_dir / "_playlist_metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump({
                "playlist_name": playlist_name,
                "playlist_id": playlist_id,
                "url": url,
                "tracks": tracks,
            }, f, indent=2, ensure_ascii=False)
        print(f"[+] Metadaten gespeichert: {metadata_file}")
        
        print(f"\n[*] Starte Download von {len(tracks)} Tracks im FLAC-Format...")
        successful = 0
        failed = 0
        failed_tracks = []
        
        for i, track in enumerate(tracks, 1):
            track_name = track.get("name", "Unknown")
            artists = track.get("artists", [])
            artist_names = ", ".join([a.get("name", "") for a in artists if a.get("name")])
            
            print(f"\n[{i}/{len(tracks)}] {artist_names} - {track_name}")
            
            if self.download_track(track, output_dir, i):
                successful += 1
            else:
                failed += 1
                failed_tracks.append({
                    "id": track.get("id"),
                    "name": track_name,
                    "artists": artist_names,
                    "url": track.get("url", "")
                })
            
            time.sleep(1)
        
        print(f"\n{'='*60}")
        print(f"ZUSAMMENFASSUNG")
        print(f"{'='*60}")
        print(f"Playlist: {playlist_name}")
        print(f"Tracks gesamt: {len(tracks)}")
        print(f"Erfolgreich: {successful}")
        print(f"Fehlgeschlagen: {failed}")
        
        if failed_tracks:
            print(f"\nFehlgeschlagene Tracks:")
            for ft in failed_tracks:
                print(f"  - {ft['artists']} - {ft['name']} (ID: {ft['id']})")
            
            failed_file = output_dir / "_failed_downloads.json"
            with open(failed_file, 'w', encoding='utf-8') as f:
                json.dump(failed_tracks, f, indent=2, ensure_ascii=False)
            print(f"\nListe gespeichert: {failed_file}")
        
        return {
            "success": True,
            "playlist_name": playlist_name,
            "total": len(tracks),
            "successful": successful,
            "failed": failed,
            "output_dir": str(output_dir),
        }


def read_links(input_arg: str) -> list:
    """Liest Links aus einer Datei oder gibt den einzelnen Link zurück."""
    if os.path.isfile(input_arg):
        with open(input_arg, 'r', encoding='utf-8') as f:
            links = []
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    links.append(line)
        return links
    
    if input_arg.startswith("http://") or input_arg.startswith("https://"):
        return [input_arg]
    
    raise ValueError(f"Ungültige Eingabe: {input_arg}. Erwartet eine URL oder Dateipfad.")


def main():
    parser = argparse.ArgumentParser(
        description="Beatport Playlist Downloader (FLAC) - Lädt Tracks von Beatport-Playlists im FLAC-Format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele:
  %(prog)s https://www.beatport.com/playlist/my-playlist/123456
  %(prog)s playlists.txt
  %(prog)s --output ./music playlists.txt
  
Umgebungsvariablen:
  BEATPORT_USERNAME  Beatport E-Mail-Adresse
  BEATPORT_PASSWORD  Beatport Passwort
  
Voraussetzungen:
  - Beatport Streaming Professional oder Professional+ Abo
  - Gültige Login-Daten
  
Das Programm lädt die Tracks über die Beatport API im FLAC-Format
(44.1 kHz verlustfrei) herunter, die in deinem Streaming-Abo enthalten sind.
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
        "--username", "-u",
        default=os.environ.get("BEATPORT_USERNAME"),
        help="Beatport Username/E-Mail (oder BEATPORT_USERNAME Umgebungsvariable)"
    )
    parser.add_argument(
        "--password", "-p",
        default=os.environ.get("BEATPORT_PASSWORD"),
        help="Beatport Passwort (oder BEATPORT_PASSWORD Umgebungsvariable)"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Verzögerung zwischen Downloads in Sekunden (Standard: 1.0)"
    )
    
    args = parser.parse_args()
    
    try:
        links = read_links(args.input)
    except ValueError as e:
        print(f"[-] Fehler: {e}")
        sys.exit(1)
    
    print(f"[+] {len(links)} Playlist-Link(s) gefunden")
    
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    auth = BeatportAuth()
    
    username = args.username
    password = args.password
    
    if not username or not password:
        print("\n[!] Beatport Login-Daten benötigt.")
        print("    Setze BEATPORT_USERNAME und BEATPORT_PASSWORD Umgebungsvariablen")
        print("    oder verwende --username und --password Parameter.")
        print()
        username = input("Beatport E-Mail: ").strip()
        password = input("Beatport Passwort: ").strip()
    
    if username and password:
        authenticated = auth.login(username, password)
        if not authenticated:
            print("[-] Authentifizierung fehlgeschlagen!")
            sys.exit(1)
    else:
        print("[-] Keine Login-Daten angegeben!")
        sys.exit(1)
    
    playlist = BeatportPlaylist(auth)
    results = []
    
    for i, link in enumerate(links, 1):
        print(f"\n{'#'*60}")
        print(f"# Playlist {i}/{len(links)}")
        print(f"{'#'*60}")
        
        try:
            result = playlist.process_playlist(link, output_dir)
            results.append({"url": link, **result})
        except Exception as e:
            print(f"[-] Fehler: {e}")
            results.append({
                "url": link,
                "error": str(e),
                "status": "failed"
            })
        
        if i < len(links):
            time.sleep(args.delay * 2)
    
    print(f"\n{'='*60}")
    print(f"GESAMTERGEBNIS")
    print(f"{'='*60}")
    
    for r in results:
        if r.get("success"):
            print(f"  [✓] {r.get('playlist_name', 'Unknown')} - {r.get('successful', 0)}/{r.get('total', 0)} Tracks (FLAC)")
        else:
            print(f"  [-] {r.get('url', '')} - Fehler: {r.get('error', 'Unbekannt')}")
    
    print(f"\n[+] Fertig! Ausgabe in: {output_dir.absolute()}")


if __name__ == "__main__":
    main()
