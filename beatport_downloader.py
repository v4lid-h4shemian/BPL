#!/usr/bin/env python3
"""
Beatport Playlist Downloader - beatportdl Integration
"""

import os
import sys
import shutil
import requests
import subprocess
import platform
from pathlib import Path

class BeatportDownloader:
    def __init__(self):
        self.system = platform.system().lower()
        self.work_dir = Path.cwd() / ".beatport_work"
        self.work_dir.mkdir(exist_ok=True)
        
        if self.system == "windows":
            self.beatportdl_path = self.work_dir / "beatportdl.exe"
        else:
            self.beatportdl_path = self.work_dir / "beatportdl"
    
    def download_beatportdl(self):
        """Lädt beatportdl herunter"""
        if self.beatportdl_path.exists():
            print(f"[+] beatportdl bereits vorhanden")
            return True
        
        base_url = "https://github.com/unspok3n/beatportdl/releases/latest/download"
        if self.system == "windows":
            url = f"{base_url}/beatportdl-windows-amd64.exe"
        elif self.system == "darwin":
            arch = platform.machine()
            url = f"{base_url}/beatportdl-darwin-{'arm64' if 'arm' in arch else 'amd64'}"
        else:
            arch = platform.machine()
            url = f"{base_url}/beatportdl-linux-{'arm64' if 'arm' in arch else 'amd64'}"
        
        print(f"[*] Lade beatportdl herunter...")
        try:
            response = requests.get(url, stream=True, timeout=120)
            response.raise_for_status()
            
            with open(self.beatportdl_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            if self.system != "windows":
                os.chmod(self.beatportdl_path, 0o755)
            
            print(f"[+] Download erfolgreich")
            return True
            
        except Exception as e:
            print(f"[-] Download fehlgeschlagen: {e}")
            return False
    
    def create_config(self, username, password, output_dir):
        """Erstellt die beatportdl Konfigurationsdatei im Arbeitsverzeichnis"""
        config_path = self.work_dir / "beatportdl-config.yml"
        
        # Windows-Pfade: Backslashes zu Forward Slashes konvertieren
        output_dir_yaml = output_dir.replace('\\', '/')
        
        # YAML mit korrekter Formatierung
        # WICHTIG: Pfade mit Forward Slashes, keine Backslashes!
        config_lines = [
            f'username: "{username}"',
            f'password: "{password}"',
            f'quality: "lossless"',
            f'show_progress: true',
            f'write_error_log: true',
            f'max_download_workers: 5',
            f'max_global_workers: 5',
            f'downloads_directory: "{output_dir_yaml}"',
            f'sort_by_context: true',
            f'sort_by_label: false',
            f'force_release_directories: false',
            f'track_exists: "skip"',
            f'track_number_padding: 2',
            f'cover_size: "1400x1400"',
            f'keep_cover: true',
            f'fix_tags: true',
            f'track_file_template: "{{number}}. {{artists}} - {{name}} ({{mix_name}})"',
            f'playlist_directory_template: "{{name}}"',
            f'artists_limit: 3',
            f'artists_short_form: "VA"',
            f'key_system: "standard-short"',
        ]
        
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(config_lines) + '\n')
        
        print(f"[+] Konfiguration erstellt: {config_path}")
        print(f"[DEBUG] Config-Inhalt:")
        with open(config_path, 'r', encoding='utf-8') as f:
            print(f.read())
        
        return config_path
    
    def download_playlist(self, url, username, password, output_dir):
        """Lädt eine Playlist herunter"""
        if not self.download_beatportdl():
            return False
        
        config_path = self.create_config(username, password, output_dir)
        
        print(f"\n[*] Starte Download...")
        print(f"    Playlist: {url}")
        print(f"    Ausgabe: {output_dir}\n")
        
        try:
            # beatportdl sucht die Config automatisch im Arbeitsverzeichnis
            # Also müssen wir von dort aus starten
            cmd = [str(self.beatportdl_path), url]
            
            print(f"[*] Befehl: {' '.join(cmd)}")
            print(f"[*] Arbeitsverzeichnis: {self.work_dir}\n")
            
            # Prozess im Arbeitsverzeichnis starten (wo die Config liegt)
            process = subprocess.Popen(
                cmd,
                cwd=str(self.work_dir),  # Wichtig: Config wird hier gesucht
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
            print(f"\n[-] Fehler: {e}")
            import traceback
            traceback.print_exc()
            return False

def main():
    print("="*60)
    print("Beatport Playlist Downloader")
    print("="*60)
    
    if len(sys.argv) < 2:
        print("\nVerwendung:")
        print("  python beatport_downloader.py <playlist_url>")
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
    
    success = downloader.download_playlist(url, username, password, str(output_dir))
    
    if success:
        print(f"\n{'='*60}")
        print("[+] Fertig!")
        print(f"{'='*60}")
        print(f"\nDownloads: {output_dir}")
    else:
        print(f"\n{'='*60}")
        print("[-] Fehlgeschlagen")
        print(f"{'='*60}")
        sys.exit(1)

if __name__ == "__main__":
    main()
