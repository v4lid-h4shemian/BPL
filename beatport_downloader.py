#!/usr/bin/env python3
"""
Beatport Playlist Downloader v1.1 - Stable Version
Mit verbessertem Error-Handling und Retry-Logik
"""

import os
import sys
import time
import signal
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
        
        self.process = None
        self.running = True
        
        # Signal Handler für graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handler für Ctrl+C"""
        print("\n\n[!] Unterbrechung erkannt...")
        self.running = False
        if self.process:
            print("[*] Beende Download-Prozess...")
            self.process.terminate()
            time.sleep(1)
        sys.exit(0)
    
    def download_beatportdl(self, max_retries=3):
        """Lädt beatportdl herunter mit Retry-Logik"""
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
        
        for attempt in range(1, max_retries + 1):
            print(f"[*] Lade beatportdl herunter... (Versuch {attempt}/{max_retries})")
            try:
                response = requests.get(url, stream=True, timeout=120)
                response.raise_for_status()
                
                with open(self.beatportdl_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if not self.running:
                            return False
                        f.write(chunk)
                
                if self.system != "windows":
                    os.chmod(self.beatportdl_path, 0o755)
                
                print(f"[+] Download erfolgreich")
                return True
                
            except Exception as e:
                print(f"[-] Versuch {attempt} fehlgeschlagen: {e}")
                if attempt < max_retries:
                    print(f"[*] Warte 5 Sekunden vor nächstem Versuch...")
                    time.sleep(5)
                else:
                    print(f"[-] Alle Versuche fehlgeschlagen")
                    return False
        
        return False
    
    def create_config(self, username, password, output_dir):
        """Erstellt die beatportdl Konfigurationsdatei"""
        config_path = self.work_dir / "beatportdl-config.yml"
        
        # Windows-Pfade: Backslashes zu Forward Slashes konvertieren
        output_dir_yaml = output_dir.replace('\\', '/')
        
        # YAML Config
        config_lines = [
            f'username: "{username}"',
            f'password: "{password}"',
            f'quality: "lossless"',
            f'show_progress: true',
            f'write_error_log: true',
            f'max_download_workers: 3',  # Reduziert für mehr Stabilität
            f'max_global_workers: 3',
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
        
        print(f"[+] Konfiguration erstellt")
        return config_path
    
    def download_playlist(self, url, username, password, output_dir, max_retries=2):
        """Lädt eine Playlist herunter mit Retry-Logik"""
        if not self.download_beatportdl():
            return False
        
        config_path = self.create_config(username, password, output_dir)
        
        for attempt in range(1, max_retries + 1):
            if not self.running:
                return False
            
            print(f"\n[*] Starte Download... (Versuch {attempt}/{max_retries})")
            print(f"    Playlist: {url}")
            print(f"    Ausgabe: {output_dir}\n")
            
            try:
                cmd = [str(self.beatportdl_path), url]
                
                # Prozess im Arbeitsverzeichnis starten
                self.process = subprocess.Popen(
                    cmd,
                    cwd=str(self.work_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )
                
                # Output in Echtzeit anzeigen
                output_lines = []
                for line in self.process.stdout:
                    if not self.running:
                        self.process.terminate()
                        return False
                    
                    print(line, end='')
                    output_lines.append(line)
                
                self.process.wait(timeout=3600)  # 1 Stunde Timeout
                
                if self.process.returncode == 0:
                    print(f"\n[+] Download erfolgreich!")
                    return True
                else:
                    print(f"\n[-] Versuch {attempt} fehlgeschlagen (Exit Code: {self.process.returncode})")
                    
                    # Error-Log speichern
                    error_log = self.work_dir / f"error_attempt_{attempt}.log"
                    with open(error_log, 'w', encoding='utf-8') as f:
                        f.writelines(output_lines)
                    print(f"[*] Error-Log gespeichert: {error_log}")
                    
                    if attempt < max_retries:
                        print(f"[*] Warte 10 Sekunden vor nächstem Versuch...")
                        time.sleep(10)
                
            except subprocess.TimeoutExpired:
                print(f"\n[-] Timeout nach 1 Stunde")
                self.process.terminate()
                if attempt < max_retries:
                    print(f"[*] Versuche es erneut...")
                    time.sleep(10)
            
            except Exception as e:
                print(f"\n[-] Fehler: {e}")
                import traceback
                traceback.print_exc()
                
                if attempt < max_retries:
                    print(f"[*] Versuche es erneut...")
                    time.sleep(10)
        
        print(f"\n[-] Alle {max_retries} Versuche fehlgeschlagen")
        return False

def read_urls_from_file(file_path):
    """Liest URLs aus einer Textdatei (eine pro Zeile)"""
    urls = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                # Ignoriere leere Zeilen und Kommentare
                if line and not line.startswith('#'):
                    # Prüfe ob es eine URL ist
                    if line.startswith('http://') or line.startswith('https://'):
                        urls.append(line)
                    else:
                        print(f"[!] Zeile {line_num}: Ungültige URL ignoriert: {line}")
        
        return urls
    except Exception as e:
        print(f"[-] Fehler beim Lesen der Datei: {e}")
        return []

def read_credentials():
    """Liest Login-Daten aus credentials Datei, Umgebungsvariablen oder interaktiv"""
    username = None
    password = None
    
    # 1. Versuche credentials Datei zu lesen
    credentials_paths = [
        Path.cwd() / "credentials",
        Path.cwd() / "credentials.txt",
        Path.home() / ".beatport_credentials",
    ]
    
    for cred_path in credentials_paths:
        if cred_path.exists():
            print(f"[*] Lese Login-Daten aus: {cred_path}")
            try:
                with open(cred_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                    # Format 1: key=value oder key: value
                    for line in lines:
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue
                        
                        # Prüfe auf username/password Pattern
                        if ':' in line or '=' in line:
                            separator = ':' if ':' in line else '='
                            key, value = line.split(separator, 1)
                            key = key.strip().lower()
                            value = value.strip().strip('"').strip("'")
                            
                            if key == 'username':
                                username = value
                            elif key == 'password':
                                password = value
                        # Format 2: Einfach zwei Zeilen (erste = username, zweite = password)
                        elif username is None:
                            username = line
                        elif password is None:
                            password = line
                    
                    if username and password:
                        print(f"[+] Login-Daten geladen (Username: {username})")
                        return username, password
                    else:
                        print(f"[!] Unvollständige credentials Datei")
                        
            except Exception as e:
                print(f"[!] Fehler beim Lesen der credentials Datei: {e}")
            break
    
    # 2. Fallback: Umgebungsvariablen
    username = os.environ.get("BEATPORT_USERNAME")
    password = os.environ.get("BEATPORT_PASSWORD")
    
    if username and password:
        print(f"[+] Login-Daten aus Umgebungsvariablen geladen")
        return username, password
    
    # 3. Fallback: Interaktive Eingabe
    print("\n[*] Keine credentials Datei gefunden")
    print("[*] Erstelle credentials Datei mit:")
    print("    username: deine@email.de")
    print("    password: dein_passwort")
    
    username = input("\nBeatport E-Mail: ").strip()
    password = input("Beatport Passwort: ").strip()
    
    return username, password

def main():
    print("="*60)
    print("Beatport Playlist Downloader v1.1 - Stable")
    print("="*60)
    
    if len(sys.argv) < 2:
        print("\nVerwendung:")
        print("  python beatport_downloader.py <playlist_url_oder_datei>")
        print("\nBeispiele:")
        print("  python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456")
        print("  python beatport_downloader.py playlists.txt")
        print("\nDatei-Format (playlists.txt):")
        print("  https://www.beatport.com/playlist/playlist1/123")
        print("  https://www.beatport.com/playlist/playlist2/456")
        print("  # Kommentare mit # sind erlaubt")
        sys.exit(1)
    
    input_arg = sys.argv[1]
    
    # Prüfe ob es eine Datei ist
    urls = []
    if os.path.isfile(input_arg):
        print(f"\n[*] Lese URLs aus Datei: {input_arg}")
        urls = read_urls_from_file(input_arg)
        
        if not urls:
            print("[-] Keine gültigen URLs in der Datei gefunden!")
            sys.exit(1)
        
        print(f"[+] {len(urls)} Playlist(s) gefunden")
    else:
        # Einzelne URL
        urls = [input_arg]
    
    # Login-Daten
    print("\n" + "="*60)
    print("Login-Daten")
    print("="*60)
    
    username, password = read_credentials()
    
    if not username or not password:
        print("[-] Login-Daten fehlen!")
        sys.exit(1)
    
    # Ausgabe-Verzeichnis
    output_dir = Path.cwd() / "downloads"
    output_dir.mkdir(exist_ok=True)
    
    print(f"\n[+] Ausgabe-Verzeichnis: {output_dir}")
    
    # Downloader starten
    downloader = BeatportDownloader()
    
    # Alle Playlists verarbeiten
    total = len(urls)
    successful = 0
    failed = 0
    failed_urls = []
    
    try:
        for i, url in enumerate(urls, 1):
            print(f"\n{'='*60}")
            print(f"Playlist {i}/{total}")
            print(f"{'='*60}")
            
            success = downloader.download_playlist(url, username, password, str(output_dir))
            
            if success:
                successful += 1
            else:
                failed += 1
                failed_urls.append(url)
            
            # Pause zwischen Downloads
            if i < total:
                print(f"\n[*] Warte 5 Sekunden vor nächster Playlist...")
                time.sleep(5)
        
        # Zusammenfassung
        print(f"\n{'='*60}")
        print("ZUSAMMENFASSUNG")
        print(f"{'='*60}")
        print(f"Playlists gesamt: {total}")
        print(f"Erfolgreich: {successful}")
        print(f"Fehlgeschlagen: {failed}")
        
        if failed_urls:
            print(f"\nFehlgeschlagene Playlists:")
            for url in failed_urls:
                print(f"  - {url}")
        
        if successful > 0:
            print(f"\n[+] Downloads: {output_dir}")
        
        if failed > 0:
            print(f"\n[!] Prüfe die Error-Logs in: {downloader.work_dir}")
            sys.exit(1)
        else:
            print(f"\n[+] Alle Playlists erfolgreich heruntergeladen!")
            sys.exit(0)
    
    except KeyboardInterrupt:
        print("\n\n[!] Abbruch durch Benutzer")
        print(f"\n[!] Bereits heruntergeladen: {successful}/{total}")
        sys.exit(130)
    
    except Exception as e:
        print(f"\n\n[-] Unerwarteter Fehler: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
