#!/usr/bin/env python3
"""
Beatport Playlist Downloader (FLAC mit Streaming-Abo)
======================================================
Lädt Tracks von Beatport-Playlists im FLAC-Format herunter.
Benötigt ein aktives Beatport Streaming Professional/Professional+ Abo.

Verwendung:
    python beatport_downloader.py <link_oder_datei>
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
    # Client-ID von beatportdl - für Streaming-Access
    CLIENT_ID = "ryZ8LuyQVPqbK2mBX2Hwt4qSMtnWuTYSqBPO92yQ"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            "Accept": "application/json",
        })
        self.access_token = None
        self.refresh_token = None
        self.token_expiry = 0
        self.issued_at = 0
    
    def login(self, username: str, password: str) -> bool:
        """Führt den Login-Flow durch."""
        try:
            # Schritt 1: Login mit Username/Passwort
            print("[*] Logge ein bei Beatport...")
            login_response = self.session.post(
                f"{self.BASE_URL}/auth/login/",
                json={"username": username, "password": password},
                headers={"Content-Type": "application/json"}
            )
            
            if login_response.status_code == 403:
                raise Exception("Ungültige Login-Daten.")
            login_response.raise_for_status()
            
            # Session-Cookie extrahieren
            session_id = None
            for cookie in login_response.cookies:
                if cookie.name == "sessionid":
                    session_id = cookie.value
                    break
            
            if not session_id:
                raise Exception("Kein Session-Cookie erhalten")
            
            # Schritt 2: Autorisierung mit Session-Cookie
            print("[*] Autorisiere OAuth2...")
            auth_url = f"{self.BASE_URL}/auth/o/authorize/?client_id={self.CLIENT_ID}&response_type=code"
            
            auth_response = self.session.get(
                auth_url,
                cookies={"sessionid": session_id},
                allow_redirects=False
            )
            
            if auth_response.status_code in (301, 302):
                location = auth_response.headers.get("Location", "")
                code_match = re.search(r'[?&]code=([^&]+)', location)
                if code_match:
                    code = code_match.group(1)
                else:
                    raise Exception("Auth-Code nicht gefunden")
            else:
                raise Exception(f"Unerwarteter Status: {auth_response.status_code}")
            
            # Schritt 3: Token erhalten
            print("[*] Hole Access Token...")
            token_response = self.session.post(
                f"{self.BASE_URL}/auth/o/token/",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "client_id": self.CLIENT_ID,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            token_response.raise_for_status()
            
            token_data = token_response.json()
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token")
            self.issued_at = int(time.time())
            self.token_expiry = self.issued_at + token_data.get("expires_in", 600)
            
            print(f"[+] Erfolgreich authentifiziert!")
            print(f"[+] Token gültig bis: {time.ctime(self.token_expiry)}")
            return True
            
        except Exception as e:
            print(f"[-] Authentifizierung fehlgeschlagen: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def refresh(self) -> bool:
        """Erneuert das Access Token."""
        if not self.refresh_token:
            return False
        
        try:
            response = self.session.post(
                f"{self.BASE_URL}/auth/o/token/",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token,
                    "client_id": self.CLIENT_ID,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token", self.refresh_token)
            self.issued_at = int(time.time())
            self.token_expiry = self.issued_at + token_data.get("expires_in", 600)
            
            return True
        except Exception as e:
            print(f"[-] Token-Refresh fehlgeschlagen: {e}")
            return False
    
    def ensure_valid_token(self) -> bool:
        """Stellt sicher, dass ein gültiges Token vorhanden ist."""
        if not self.access_token:
            return False
        
        # 5 Minuten Puffer
        if time.time() + 300 >= self.token_expiry:
            return self.refresh()
        
        return True
    
    def get_headers(self) -> dict:
        """Gibt die Auth-Header zurück."""
        if not self.access_token:
            raise Exception("Nicht authentifiziert.")
        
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
            for part in reversed(path_parts[idx+1:]):
                if part.isdigit():
                    return part
        
        match = re.search(r'/(\d+)(?:\?|$)', url)
        if match:
            return match.group(1)
        
        raise ValueError(f"Konnte keine Playlist-ID extrahieren: {url}")
    
    def get_playlist_info(self, playlist_id: str) -> dict:
        """Ruft die Playlist-Informationen ab."""
        url = f"{self.BASE_URL}/catalog/playlists/{playlist_id}/"
        response = self.session.get(url, headers=self.auth.get_headers())
        response.raise_for_status()
        return response.json()
    
    def get_playlist_tracks(self, playlist_id: str, per_page: int = 100) -> list:
        """Ruft alle Tracks einer Playlist ab."""
        tracks = []
        page = 1
        
        while True:
            url = f"{self.BASE_URL}/catalog/playlists/{playlist_id}/tracks/"
            params = {"page": page, "per_page": per_page}
            
            response = self.session.get(url, headers=self.auth.get_headers(), params=params)
            response.raise_for_status()
            
            data = response.json()
            results = data.get("results", [])
            
            # Track-Daten aus PlaylistItem extrahieren
            for item in results:
                if isinstance(item, dict) and "track" in item:
                    tracks.append(item["track"])
                elif isinstance(item, dict):
                    tracks.append(item)
            
            print(f"  [+] Seite {page}: {len(results)} Tracks geladen (Gesamt: {len(tracks)})")
            
            if not data.get("next"):
                break
            
            page += 1
            time.sleep(0.5)
        
        return tracks
    
    def get_stream_url(self, track_id: str) -> str:
        """Ruft die Stream-URL für einen Track ab."""
        url = f"{self.BASE_URL}/catalog/tracks/{track_id}/stream/"
        
        print(f"  [DEBUG] Request: GET {url}")
        response = self.session.get(url, headers=self.auth.get_headers())
        
        print(f"  [DEBUG] Status: {response.status_code}")
        print(f"  [DEBUG] Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        print(f"  [DEBUG] Content-Length: {response.headers.get('Content-Length', 'N/A')}")
        
        if response.status_code == 403:
            print(f"  [!] Stream: Zugriff verweigert (403)")
            try:
                print(f"  [DEBUG] Response: {response.text[:500]}")
            except:
                pass
            return None
        
        if response.status_code == 401:
            print(f"  [!] Stream: Nicht autorisiert (401)")
            return None
        
        if response.status_code != 200:
            print(f"  [!] Stream: Fehler {response.status_code}")
            try:
                print(f"  [DEBUG] Response: {response.text[:500]}")
            except:
                pass
            return None
        
        # Prüfe ob es JSON ist
        content_type = response.headers.get('Content-Type', '')
        if 'application/json' in content_type:
            data = response.json()
            print(f"  [DEBUG] JSON Response: {json.dumps(data, indent=2)[:500]}")
            
            stream_url = data.get("stream_url")
            
            if not stream_url:
                print(f"  [!] Keine Stream-URL gefunden")
                return None
            
            return stream_url
        else:
            # Es ist keine JSON-Antwort, vielleicht direkt die Datei?
            print(f"  [DEBUG] Keine JSON-Antwort, vielleicht direkter Stream?")
            print(f"  [DEBUG] Response Preview: {response.text[:200]}")
            return None
    
    def download_file(self, url: str, filepath: Path) -> bool:
        """Lädt eine Datei von einer URL herunter."""
        try:
            response = self.session.get(url, stream=True)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            file_size = filepath.stat().st_size
            if file_size < 1000:
                print(f"  [!] Datei zu klein ({file_size} Bytes)")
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
        
        # Lösche existierende Datei um sie neu zu laden
        if filepath.exists():
            filepath.unlink()
        
        print(f"  [↓] Lade FLAC: {filename}")
        
        # Stream-URL abrufen
        stream_url = self.get_stream_url(track_id)
        
        if not stream_url:
            return False
        
        print(f"  [DEBUG] Stream URL: {stream_url}")
        
        # Datei herunterladen
        if self.download_file(stream_url, filepath):
            file_size = filepath.stat().st_size
            print(f"  [✓] Gespeichert: {filename} ({file_size / 1024 / 1024:.2f} MB)")
            
            # Prüfe ob die Datei wirklich eine FLAC-Datei ist
            if file_size < 100000:  # Weniger als 100 KB
                print(f"  [!] WARNUNG: Datei ist sehr klein ({file_size} Bytes)")
                print(f"  [!] Datei-Inhalt (erste 200 Bytes):")
                with open(filepath, 'rb') as f:
                    content = f.read(200)
                    print(f"      {content[:200]}")
                return False
            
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
            print(f"[-] Fehler: {e}")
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
            print(f"[-] Fehler: {e}")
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
        
        print(f"\n[*] Starte Download von {len(tracks)} Tracks (FLAC)...")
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
    
    raise ValueError(f"Ungültige Eingabe: {input_arg}")


def main():
    parser = argparse.ArgumentParser(
        description="Beatport Playlist Downloader (FLAC)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele:
  %(prog)s https://www.beatport.com/playlist/my-playlist/123456
  %(prog)s playlists.txt
  
Voraussetzungen:
  - Beatport Streaming Professional oder Professional+ Abo
  - Gültige Login-Daten
        """
    )
    
    parser.add_argument("input", help="Beatport-Playlist-URL oder Textdatei mit Links")
    parser.add_argument("--output", "-o", default=".", help="Ausgabeverzeichnis")
    parser.add_argument("--username", "-u", default=os.environ.get("BEATPORT_USERNAME"), help="Beatport E-Mail")
    parser.add_argument("--password", "-p", default=os.environ.get("BEATPORT_PASSWORD"), help="Beatport Passwort")
    parser.add_argument("--delay", type=float, default=1.0, help="Verzögerung zwischen Downloads")
    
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
        username = input("Beatport E-Mail: ").strip()
        password = input("Beatport Passwort: ").strip()
    
    if username and password:
        authenticated = auth.login(username, password)
        if not authenticated:
            print("[-] Authentifizierung fehlgeschlagen!")
            sys.exit(1)
    else:
        print("[-] Keine Login-Daten!")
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
            import traceback
            traceback.print_exc()
            results.append({"url": link, "error": str(e), "status": "failed"})
        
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
