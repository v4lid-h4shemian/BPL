#!/usr/bin/env python3
"""
Beatport Playlist Downloader - HLS Stream Version
Benötigt: ffmpeg (https://ffmpeg.org/download.html)
"""

import os
import re
import sys
import json
import time
import requests
import subprocess
from pathlib import Path
from urllib.parse import urlparse, urljoin

class BeatportDownloader:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        })
        self.client_id = "ryZ8LuyQVPqbK2mBX2Hwt4qSMtnWuTYSqBPO92yQ"
        self.access_token = None
        self.base_url = "https://api.beatport.com/v4"
    
    def check_ffmpeg(self):
        """Prüft ob ffmpeg installiert ist"""
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
            if result.returncode == 0:
                return True
        except:
            pass
        return False
    
    def login(self):
        print("[*] Login...")
        
        resp = self.session.post(
            f"{self.base_url}/auth/login/",
            json={"username": self.username, "password": self.password}
        )
        
        if resp.status_code != 200:
            print(f"[-] Login fehlgeschlagen: {resp.status_code}")
            return False
        
        session_id = None
        for cookie in resp.cookies:
            if cookie.name == "sessionid":
                session_id = cookie.value
                break
        
        if not session_id:
            print("[-] Kein Session-Cookie")
            return False
        
        auth_url = f"{self.base_url}/auth/o/authorize/?client_id={self.client_id}&response_type=code"
        resp = self.session.get(auth_url, cookies={"sessionid": session_id}, allow_redirects=False)
        
        if resp.status_code not in [301, 302]:
            print(f"[-] Auth fehlgeschlagen: {resp.status_code}")
            return False
        
        location = resp.headers.get("Location", "")
        code_match = re.search(r'[?&]code=([^&]+)', location)
        if not code_match:
            print("[-] Kein Auth-Code")
            return False
        
        code = code_match.group(1)
        
        resp = self.session.post(
            f"{self.base_url}/auth/o/token/",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": self.client_id,
            }
        )
        
        if resp.status_code != 200:
            print(f"[-] Token fehlgeschlagen: {resp.status_code}")
            return False
        
        token_data = resp.json()
        self.access_token = token_data["access_token"]
        print("[+] Login erfolgreich")
        return True
    
    def get_headers(self):
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
        }
    
    def get_playlist_tracks(self, playlist_id):
        url = f"{self.base_url}/catalog/playlists/{playlist_id}/tracks/"
        tracks = []
        page = 1
        
        while True:
            resp = self.session.get(url, headers=self.get_headers(), params={"page": page, "per_page": 100})
            if resp.status_code != 200:
                break
            
            data = resp.json()
            results = data.get("results", [])
            
            for item in results:
                if "track" in item:
                    tracks.append(item["track"])
            
            if not data.get("next"):
                break
            page += 1
        
        return tracks
    
    def download_hls_stream(self, m3u8_url, output_path):
        """Lädt einen HLS-Stream mit ffmpeg herunter"""
        try:
            # ffmpeg Befehl zum Download und Konvertieren
            cmd = [
                'ffmpeg',
                '-i', m3u8_url,           # Input M3U8 URL
                '-c', 'copy',             # Copy streams ohne Re-encoding
                '-bsf:a', 'aac_adtstoasc', # Convert AAC ADTS to ASC
                '-y',                      # Überschreiben
                str(output_path)
            ]
            
            # ffmpeg ausführen
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 Minuten Timeout
            )
            
            if result.returncode != 0:
                print(f"  [!] ffmpeg Fehler: {result.stderr[:200]}")
                return False
            
            # Prüfe Dateigröße
            if not output_path.exists() or output_path.stat().st_size < 100000:
                print(f"  [!] Datei zu klein")
                return False
            
            return True
            
        except subprocess.TimeoutExpired:
            print(f"  [!] Timeout")
            return False
        except Exception as e:
            print(f"  [!] Fehler: {e}")
            return False
    
    def download_track(self, track_id, output_path):
        """Lädt einen Track herunter"""
        # Stream-URL holen
        stream_url = f"{self.base_url}/catalog/tracks/{track_id}/stream/"
        resp = self.session.get(stream_url, headers=self.get_headers())
        
        if resp.status_code != 200:
            print(f"  [!] Stream-Endpunkt Fehler: {resp.status_code}")
            return False
        
        data = resp.json()
        m3u8_url = data.get("stream_url")
        
        if not m3u8_url:
            print(f"  [!] Keine Stream-URL")
            return False
        
        # HLS Stream mit ffmpeg herunterladen
        return self.download_hls_stream(m3u8_url, output_path)
    
    def process_playlist(self, url, output_dir):
        # Playlist ID extrahieren
        match = re.search(r'/(\d+)(?:\?|$)', url)
        if not match:
            print(f"[-] Keine Playlist-ID in {url}")
            return
        
        playlist_id = match.group(1)
        print(f"\n{'='*60}")
        print(f"Playlist ID: {playlist_id}")
        print(f"{'='*60}")
        
        # Playlist Info
        resp = self.session.get(
            f"{self.base_url}/catalog/playlists/{playlist_id}/",
            headers=self.get_headers()
        )
        
        if resp.status_code != 200:
            print(f"[-] Playlist nicht gefunden")
            return
        
        playlist_info = resp.json()
        playlist_name = playlist_info.get("name", "Unknown")
        print(f"[+] Playlist: {playlist_name}")
        
        # Output Ordner
        safe_name = re.sub(r'[<>:"/\\|?*]', '_', playlist_name)
        output_path = Path(output_dir) / safe_name
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Tracks laden
        print("\n[*] Lade Tracks...")
        tracks = self.get_playlist_tracks(playlist_id)
        print(f"[+] {len(tracks)} Tracks gefunden")
        
        # Tracks herunterladen
        print(f"\n[*] Starte Download (HLS → M4A)...")
        success = 0
        failed = 0
        
        for i, track in enumerate(tracks, 1):
            track_id = track.get("id")
            track_name = track.get("name", "Unknown")
            artists = track.get("artists", [])
            artist_names = ", ".join([a.get("name", "") for a in artists])
            
            print(f"\n[{i}/{len(tracks)}] {artist_names} - {track_name}")
            
            if not track_id:
                failed += 1
                continue
            
            # Dateiname (M4A statt FLAC da es AAC ist)
            if track.get("mix_name"):
                filename = f"{i:03d} - {artist_names} - {track_name} ({track['mix_name']}).m4a"
            else:
                filename = f"{i:03d} - {artist_names} - {track_name}.m4a"
            
            filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
            filepath = output_path / filename
            
            if filepath.exists() and filepath.stat().st_size > 100000:
                print(f"  [~] Übersprungen")
                success += 1
                continue
            
            if self.download_track(track_id, filepath):
                file_size = filepath.stat().st_size / 1024 / 1024
                print(f"  [✓] Erfolgreich ({file_size:.1f} MB)")
                success += 1
            else:
                print(f"  [-] Fehlgeschlagen")
                failed += 1
            
            time.sleep(0.5)
        
        print(f"\n{'='*60}")
        print(f"Erfolgreich: {success}/{len(tracks)}")
        print(f"Fehlgeschlagen: {failed}/{len(tracks)}")
        print(f"{'='*60}")
        print(f"\n[!] Hinweis: Beatport Streaming liefert nur 128k AAC, nicht FLAC!")
        print(f"[!] Für FLAC brauchst du ein Kauf-Abo oder beatportdl")

def main():
    if len(sys.argv) < 2:
        print("Usage: python beatport_downloader.py <playlist_url>")
        sys.exit(1)
    
    url = sys.argv[1]
    
    # Login-Daten
    username = os.environ.get("BEATPORT_USERNAME") or input("Username: ")
    password = os.environ.get("BEATPORT_PASSWORD") or input("Password: ")
    
    downloader = BeatportDownloader(username, password)
    
    # Prüfe ffmpeg
    if not downloader.check_ffmpeg():
        print("[-] ffmpeg nicht gefunden!")
        print("[!] Bitte installiere ffmpeg: https://ffmpeg.org/download.html")
        sys.exit(1)
    
    print("[+] ffmpeg gefunden")
    
    if not downloader.login():
        print("[-] Login fehlgeschlagen")
        sys.exit(1)
    
    downloader.process_playlist(url, ".")

if __name__ == "__main__":
    main()
