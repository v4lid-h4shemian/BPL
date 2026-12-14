#!/usr/bin/env python3
"""
Beatport Playlist Downloader - Einfache beatportdl Integration
"""

import os
import sys
import requests
import subprocess
import platform
from pathlib import Path

class BeatportDownloader:
    def __init__(self):
        self.system = platform.system().lower()
        self.config_dir = Path.home() / ".beatport_downloader"
        self.config_dir.mkdir(exist_ok=True)
        self.beatportdl_path = self.config_dir / ("beatportdl.exe" if self.system == "windows" else "beatportdl")
    
    def download_beatportdl(self):
        """Lädt beatportdl herunter"""
        if self.beatportdl_path.exists():
            print(f"[+] beatportdl bereits vorhanden")
            return True
        
        # Download URL basierend auf System
        base_url = "https://github.com/unspok3n/beatportdl/releases/latest/download"
        if self.system == "windows":
            url = f"{base_url}/beatportdl-windows-amd64.exe"
        elif self.system == "darwin":
            arch = platform.machine()
            url = f"{base_url}/beatportdl-darwin-{'arm64' if 'arm' in arch else 'amd64'}"
        else:  # linux
            arch = platform.machine()
            url = f"{base_url}/beatportdl-linux-{'arm64' if 'arm' in arch else 'amd64'}"
        
        print(f"[*] Lade beatportdl herunter...")
        try:
            response = requests.get(url, stream=True, timeout=120)
            response.raise_for_status()
            
            with open(self.beatportdl_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Ausführbar machen (Linux/macOS)
            if self.system != "windows":
                os.chmod(self.beatportdl_path, 0o755)
            
            print(f"[+] Download erfolgreich")
            return True
            
        except Exception as e:
            print(f"[-] Download fehlgeschlagen: {e}")
            return False
    
    def create_config(self, username, password, output_dir):
        """Erstellt die beatportdl Konfigurationsdatei"""
        config_path = self.config_dir / "beatportdl-config.yml"
        
        # YAML mit korrekter Formatierung
        config_content = f"""username: {username}
password: {password}
quality: lossless
show_progress: true
write_error_log: true
max_download_workers: 5
max_global_workers: 5
downloads_directory: {output_dir}
sort_by_context: true
sort_by_label: false
force_release_directories: false
track_exists: skip
track_number_padding: 2
cover_size: 1400x1400
keep_cover: true
fix_tags: true
track_file_template: "{{number}}. {{artists}} - {{name}} ({{mix_name}})"
playlist_directory_template: "{{name}}"
artists_limit: 3
artists_short_form: VA
key_system: standard-short
"""
        
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(config_content)
        
        print(f"[+] Konfiguration erstellt")
        return config_path
    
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
        print(f"    Ausgabe: {output_dir}\n")
        
        try:
            # beatportdl mit URL als Argument
            cmd = [str(self.beatportdl_path), "-config", str(config_path), url]
            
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
            print(f"\n[-] Fehler: {e}")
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
        print(f"\nDownloads: {output_dir}")
    else:
        print(f"\n{'='*60}")
        print("[-] Fehlgeschlagen")
        print(f"{'='*60}")
        sys.exit(1)

if __name__ == "__main__":
    main()
