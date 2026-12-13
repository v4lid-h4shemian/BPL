#!/usr/bin/env python3
"""
Beatport Playlist Downloader - Debug Version
"""

import os
import re
import sys
import json
import time
import requests
from pathlib import Path
from urllib.parse import urlparse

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
    
    def login(self):
        print("[*] Login...")
        
        # Login
        resp = self.session.post(
            f"{self.base_url}/auth/login/",
            json={"username": self.username, "password": self.password}
        )
        
        if resp.status_code != 200:
            print(f"[-] Login fehlgeschlagen: {resp.status_code}")
            print(f"    Response: {resp.text[:500]}")
            return False
        
        # Session ID aus Cookies
        session_id = None
        for cookie in resp.cookies:
            if cookie.name == "sessionid":
                session_id = cookie.value
                break
        
        if not session_id:
            print("[-] Kein Session-Cookie erhalten")
            return False
        
        print(f"[+] Session ID erhalten")
        
        # Auth Code
        auth_url = f"{self.base_url}/auth/o/authorize/?client_id={self.client_id}&response_type=code"
        resp = self.session.get(auth_url, cookies={"sessionid": session_id}, allow_redirects=False)
        
        if resp.status_code not in [301, 302]:
            print(f"[-] Auth fehlgeschlagen: {resp.status_code}")
            return False
        
        location = resp.headers.get("Location", "")
        code_match = re.search(r'[?&]code=([^&]+)', location)
        if not code_match:
            print("[-] Kein Auth-Code gefunden")
            return False
        
        code = code_match.group(1)
        print(f"[+] Auth-Code erhalten")
        
        # Token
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
        print(f"[+] Token erhalten")
        
        return True
    
    def get_headers(self):
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
        }
    
    def get_playlist_tracks(self, playlist_id):
        """Holt alle Tracks einer Playlist"""
        url = f"{self.base_url}/catalog/playlists/{playlist_id}/tracks/"
        tracks = []
        page = 1
        
        while True:
            resp = self.session.get(url, headers=self.get_headers(), params={"page": page, "per_page": 100})
            if resp.status_code != 200:
                print(f"[-] Fehler beim Laden der Tracks: {resp.status_code}")
                break
            
            data = resp.json()
            results = data.get("results", [])
            
            for item in results:
                if "track" in item:
                    tracks.append(item["track"])
            
            print(f"  Seite {page}: {len(results)} Tracks")
            
            if not data.get("next"):
                break
            page += 1
        
        return tracks
    
    def download_track(self, track_id, output_path):
        """Lädt einen Track herunter mit detailliertem Debugging"""
        
        # Versuche /stream/ Endpunkt
        stream_url = f"{self.base_url}/catalog/tracks/{track_id}/stream/"
        print(f"\n  [DEBUG] Request: GET {stream_url}")
        
        resp = self.session.get(stream_url, headers=self.get_headers())
        
        print(f"  [DEBUG] Status: {resp.status_code}")
        print(f"  [DEBUG] Headers: {dict(resp.headers)}")
        
        # Zeige die komplette Antwort
        print(f"  [DEBUG] Response (erste 1000 Zeichen):")
        print(f"  {resp.text[:1000]}")
        
        if resp.status_code == 200:
            # Prüfe ob es JSON ist
            try:
                data = resp.json()
                print(f"  [DEBUG] JSON Response: {json.dumps(data, indent=2)[:500]}")
                
                # Wenn es eine stream_url enthält
                if "stream_url" in data:
                    actual_url = data["stream_url"]
                    print(f"  [DEBUG] Actual stream URL: {actual_url}")
                    
                    # Lade von der actual URL
                    resp2 = self.session.get(actual_url, stream=True)
                    print(f"  [DEBUG] Download Status: {resp2.status_code}")
                    print(f"  [DEBUG] Download Headers: {dict(resp2.headers)}")
                    
                    if resp2.status_code == 200:
                        with open(output_path, 'wb') as f:
                            for chunk in resp2.iter_content(chunk_size=8192):
                                f.write(chunk)
                        
                        file_size = os.path.getsize(output_path)
                        print(f"  [DEBUG] File size: {file_size} bytes ({file_size/1024/1024:.2f} MB)")
                        
                        if file_size < 10000:
                            print(f"  [!] Datei zu klein, zeige Inhalt:")
                            with open(output_path, 'rb') as f:
                                content = f.read(500)
                                print(f"      {content}")
                            return False
                        
                        return True
            except:
                # Keine JSON-Antwort, vielleicht direkter Stream?
                print(f"  [DEBUG] Keine JSON-Antwort, speichere direkt")
                with open(output_path, 'wb') as f:
                    f.write(resp.content)
                
                file_size = os.path.getsize(output_path)
                print(f"  [DEBUG] File size: {file_size} bytes")
                return file_size > 10000
        
        return False
    
    def process_playlist(self, url, output_dir):
        """Verarbeitet eine Playlist"""
        # Playlist ID extrahieren
        match = re.search(r'/(\d+)(?:\?|$)', url)
        if not match:
            print(f"[-] Keine Playlist-ID gefunden in {url}")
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
            print(f"[-] Playlist nicht gefunden: {resp.status_code}")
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
        print(f"\n[*] Starte Download...")
        success = 0
        failed = 0
        
        for i, track in enumerate(tracks, 1):
            track_id = track.get("id")
            track_name = track.get("name", "Unknown")
            artists = track.get("artists", [])
            artist_names = ", ".join([a.get("name", "") for a in artists])
            
            print(f"\n[{i}/{len(tracks)}] {artist_names} - {track_name}")
            
            if not track_id:
                print(f"  [!] Keine Track-ID")
                failed += 1
                continue
            
            # Dateiname
            if track.get("mix_name"):
                filename = f"{i:03d} - {artist_names} - {track_name} ({track['mix_name']}).flac"
            else:
                filename = f"{i:03d} - {artist_names} - {track_name}.flac"
            
            filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
            filepath = output_path / filename
            
            if filepath.exists() and filepath.stat().st_size > 10000:
                print(f"  [~] Übersprungen (existiert bereits)")
                success += 1
                continue
            
            if self.download_track(track_id, filepath):
                print(f"  [✓] Erfolgreich")
                success += 1
            else:
                print(f"  [-] Fehlgeschlagen")
                failed += 1
            
            time.sleep(1)
        
        print(f"\n{'='*60}")
        print(f"Erfolgreich: {success}/{len(tracks)}")
        print(f"Fehlgeschlagen: {failed}/{len(tracks)}")
        print(f"{'='*60}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python beatport_downloader.py <playlist_url>")
        sys.exit(1)
    
    url = sys.argv[1]
    
    # Login-Daten
    username = os.environ.get("BEATPORT_USERNAME") or input("Username: ")
    password = os.environ.get("BEATPORT_PASSWORD") or input("Password: ")
    
    downloader = BeatportDownloader(username, password)
    
    if not downloader.login():
        print("[-] Login fehlgeschlagen")
        sys.exit(1)
    
    downloader.process_playlist(url, ".")

if __name__ == "__main__":
    main()
