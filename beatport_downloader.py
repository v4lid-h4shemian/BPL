#!/usr/bin/env python3
"""
Beatport Playlist Downloader - Automatische beatportdl Integration
Lädt beatportdl automatisch herunter und verwendet es für Downloads
"""

import os
import sys
import json
import time
import requests
import subprocess
import platform
from pathlib import Path

class BeatportDownloader:
    def __init__(self):
        self.system = platform.system().lower()
        self.arch = platform.machine().lower()
        self.beatportdl_path = None
        self.config_dir = Path.home() / ".beatport_downloader"
        self.config_dir.mkdir(exist_ok=True)
    
    def get_beatportdl_url(self):
        """Gibt die Download-URL für beatportdl basierend auf dem System zurück"""
        base_url = "https://github.com/unspok3n/beatportdl/releases/latest/download"
        
        if self.system == "windows":
            if "arm" in self.arch:
                return f"{base_url}/beatportdl-windows-arm64.exe"
            return f"{base_url}/beatportdl-windows-amd64.exe"
        elif self.system == "darwin":  # macOS
            if "arm" in self.arch:
                return f"{base_url}/beatportdl-darwin-arm64"
            return f"{base_url}/beatportdl-darwin-amd64"
        elif self.system == "linux":
            if "arm" in self.arch:
                return f"{base_url}/beatportdl-linux-arm64"
            return f"{base_url}/beatportdl-linux-amd64"
        else:
            raise Exception(f"Nicht unterstütztes System: {self.system}")
    
    def download_beatportdl(self):
        """Lädt beatportdl herunter"""
        url = self.get_beatportdl_url()
        
        if self.system == "windows":
            filename = "beatportdl.exe"
        else:
            filename = "beatportdl"
        
        self.beatportdl_path = self.config_dir / filename
        
        if self.beatportdl_path.exists():
            print(f"[+] beatportdl bereits vorhanden: {self.beatportdl_path}")
            return True
        
        print(f"[*] Lade beatportdl herunter...")
        print(f"    URL: {url}")
        
        try:
            response = requests.get(url, stream=True, timeout=120)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(self.beatportdl_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        print(f"\r    Fortschritt: {percent:.1f}%", end='', flush=True)
            
            print()  # Neue Zeile
            
            # Ausführbar machen (Linux/macOS)
            if self.system != "windows":
                os.chmod(self.beatportdl_path, 0o755)
            
            print(f"[+] beatportdl heruntergeladen: {self.beatportdl_path}")
            return True
            
        except Exception as e:
            print(f"\n[-] Download fehlgeschlagen: {e}")
            return False
    
    def create_config(self, username, password, output_dir):
        """Erstellt die beatportdl Konfigurationsdatei"""
        config = {
            "username": username,
            "password": password,
            "quality": "lossless",
            "show_progress": True,
            "write_error_log": True,
            "max_download_workers": 5,
            "max_global_workers": 5,
            "downloads_directory": str(output_dir),
            "sort_by_context": True,
            "sort_by_label": False,
            "force_release_directories": False,
            "track_exists": "skip",
            "track_number_padding": 2,
            "cover_size": "1400x1400",
            "keep_cover": True,
            "fix_tags": True,
            "tag_mappings": {
                "flac": {
                    "track_name": "TITLE",
                    "track_artists": "ARTIST",
                    "track_number": "TRACKNUMBER",
                    "track_subgenre_or_genre": "GENRE",
                    "track_key": "KEY",
                    "track_bpm": "BPM",
                    "track_isrc": "ISRC",
                    "release_name": "ALBUM",
                    "release_artists": "ALBUMARTIST",
                    "release_date": "DATE",
                    "release_track_count": "TOTALTRACKS",
                    "release_catalog_number": "CATALOGNUMBER",
                    "release_label": "LABEL"
                }
            },
            "track_file_template": "{number}. {artists} - {name} ({mix_name})",
            "playlist_directory_template": "{name}",
            "artists_limit": 3,
            "artists_short_form": "VA",
            "key_system": "standard-short"
        }
        
        config_path = self.config_dir / "beatportdl-config.yml"
        
        # YAML Format (einfache Implementierung)
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(self.dict_to_yaml(config))
        
        print(f"[+] Konfiguration erstellt: {config_path}")
        return config_path
    
    def dict_to_yaml(self, data, indent=0):
        """Konvertiert dict zu YAML"""
        yaml_str = ""
        for key, value in data.items():
            yaml_str += "  " * indent + f"{key}: "
            
            if isinstance(value, dict):
                yaml_str += "\n"
                yaml_str += self.dict_to_yaml(value, indent + 1)
            elif isinstance(value, bool):
                yaml_str += "true\n" if value else "false\n"
            elif isinstance(value, str):
                yaml_str += f'"{value}"\n'
            else:
                yaml_str += f"{value}\n"
        
        return yaml_str
    
    def download_playlist(self, url, username, password, output_dir):
        """Lädt eine Playlist herunter"""
        # beatportdl herunterladen wenn nötig
        if not self.download_beatportdl():
            return False
        
        # Konfiguration erstellen
        config_path = self.create_config(username, password, output_dir)
        
        # beatportdl ausführen
        print(f"\n[*] Starte Download...")
        print(f"    Playlist: {url}")
        print(f"    Ausgabe: {output_dir}")
        
        try:
            # beatportdl mit URL als Argument
            cmd = [
                str(self.beatportdl_path),
                "-config", str(config_path),
                url
            ]
            
            print(f"\n[*] Befehl: {' '.join(cmd)}\n")
            
            # Prozess starten
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Output in Echtzeit anzeigen
            for line in process.stdout:
                print(line, end='')
            
            process.wait()
            
            if process.returncode == 0:
                print(f"\n[+] Download erfolgreich!")
                return True
            else:
                print(f"\n[-] Download fehlgeschlagen (Exit Code: {process.returncode})")
                return False
                
        except Exception as e:
            print(f"\n[-] Fehler beim Ausführen: {e}")
            return False

def main():
    print("="*60)
    print("Beatport Playlist Downloader")
    print("="*60)
    
    if len(sys.argv) < 2:
        print("\nVerwendung:")
        print("  python beatport_downloader.py <playlist_url>")
        print("\nBeispiel:")
        print("  python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456")
        sys.exit(1)
    
    url = sys.argv[1]
    
    # Login-Daten
    print("\n" + "="*60)
    print("Login-Daten")
    print("="*60)
    
    username = os.environ.get("BEATPORT_USERNAME")
    password = os.environ.get("BEATPORT_PASSWORD")
    
    if not username:
        username = input("\nBeatport E-Mail: ").strip()
    
    if not password:
        password = input("Beatport Passwort: ").strip()
    
    if not username or not password:
        print("[-] Login-Daten fehlen!")
        sys.exit(1)
    
    # Ausgabe-Verzeichnis
    output_dir = Path.cwd() / "downloads"
    output_dir.mkdir(exist_ok=True)
    
    print(f"\n[+] Ausgabe-Verzeichnis: {output_dir}")
    
    # Downloader starten
    downloader = BeatportDownloader()
    
    success = downloader.download_playlist(url, username, password, output_dir)
    
    if success:
        print(f"\n{'='*60}")
        print("[+] Fertig!")
        print(f"{'='*60}")
        print(f"\nDownloads befinden sich in: {output_dir}")
    else:
        print(f"\n{'='*60}")
        print("[-] Download fehlgeschlagen")
        print(f"{'='*60}")
        sys.exit(1)

if __name__ == "__main__":
    main()
