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
        self._signal_handled = False
        
        # Signal Handler für graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handler für Ctrl+C - nur einmal ausführen"""
        if self._signal_handled:
            # Zweites Ctrl+C = sofort beenden
            print("\n[!] Sofortiges Beenden...")
            os._exit(130)
        
        self._signal_handled = True
        print("\n\n[!] Unterbrechung erkannt...")
        self.running = False
        
        if self.process:
            print("[*] Beende Download-Prozess...")
            try:
                self.process.terminate()
                self.process.wait(timeout=3)
            except:
                try:
                    self.process.kill()
                except:
                    pass
        
        print(f"\n[!] Abbruch.")
        sys.exit(130)
    
    def download_beatportdl(self, max_retries=3):
        """Lädt beatportdl herunter mit Retry-Logik"""
        if self.beatportdl_path.exists():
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
            try:
                print(f"[*] Lade beatportdl herunter...")
                response = requests.get(url, stream=True, timeout=120)
                response.raise_for_status()
                
                with open(self.beatportdl_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if not self.running:
                            return False
                        f.write(chunk)
                
                if self.system != "windows":
                    os.chmod(self.beatportdl_path, 0o755)
                
                return True
                
            except Exception as e:
                if attempt < max_retries:
                    time.sleep(5)
                else:
                    print(f"[-] Download fehlgeschlagen: {e}")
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
            f'max_download_workers: 3',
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
        
        return config_path
    
    def download_playlist(self, url, username, password, output_dir, max_retries=2):
        """Lädt eine Playlist herunter mit Retry-Logik"""
        if not self.download_beatportdl():
            return False
        
        config_path = self.create_config(username, password, output_dir)
        
        for attempt in range(1, max_retries + 1):
            if not self.running:
                return False
            
            try:
                cmd = [str(self.beatportdl_path), url]
                
                # Prozess im Arbeitsverzeichnis starten
                # stdin=DEVNULL damit beatportdl nicht auf Input wartet
                self.process = subprocess.Popen(
                    cmd,
                    cwd=str(self.work_dir),
                    stdin=subprocess.DEVNULL,  # Kein Input möglich
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )
                
                # Output in Echtzeit anzeigen
                output_lines = []
                skip_output = False
                
                for line in self.process.stdout:
                    if not self.running:
                        self.process.terminate()
                        return False
                    
                    # Filtere unerwünschte Ausgaben
                    if "Enter url or search query:" in line:
                        # beatportdl wartet auf Input -> Prozess beenden
                        print("[!] beatportdl wartet auf Input - beende...")
                        self.process.terminate()
                        try:
                            self.process.wait(timeout=2)
                        except:
                            self.process.kill()
                        return False
                    
                    # Unterdrücke die komische Suchauswahl
                    if any(x in line for x in ["Search results:", "Enter the result number(s):", "[ Tracks ]", "[ Releases ]"]):
                        skip_output = True
                        continue
                    
                    if skip_output and line.strip().startswith(tuple(str(i) + "." for i in range(1, 21))):
                        continue
                    
                    if "invalid result number" in line:
                        skip_output = False
                        continue
                    
                    # Normale Ausgabe
                    print(line, end='')
                    output_lines.append(line)
                
                # Warte auf Abschluss mit Timeout
                try:
                    self.process.wait(timeout=3600)  # 1 Stunde Timeout
                except subprocess.TimeoutExpired:
                    print(f"\n[-] Timeout nach 1 Stunde")
                    self.process.terminate()
                    return False
                
                if self.process.returncode == 0:
                    return True
                else:
                    # Error-Log speichern
                    error_log = self.work_dir / f"error_attempt_{attempt}.log"
                    with open(error_log, 'w', encoding='utf-8') as f:
                        f.writelines(output_lines)
                    
                    if attempt < max_retries:
                        time.sleep(5)
                
            except subprocess.TimeoutExpired:
                self.process.terminate()
                if attempt < max_retries:
                    time.sleep(5)
            
            except Exception as e:
                if attempt < max_retries:
                    time.sleep(5)
        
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
    """Liest Login-Daten aus credentials Datei oder Umgebungsvariablen"""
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
                        return username, password
                        
            except Exception as e:
                print(f"[-] Fehler beim Lesen der credentials Datei: {e}")
            break
    
    # 2. Fallback: Umgebungsvariablen
    username = os.environ.get("BEATPORT_USERNAME")
    password = os.environ.get("BEATPORT_PASSWORD")
    
    if username and password:
        return username, password
    
    # Keine Login-Daten gefunden
    return None, None

def print_progress(current, total, width=40):
    """Gibt eine einfache Progress Bar aus"""
    percent = current / total
    filled = int(width * percent)
    bar = '█' * filled + '░' * (width - filled)
    return f'[{bar}] {current}/{total} ({percent*100:.1f}%)'

def main():
    print("="*60)
    print("Beatport Playlist Downloader v1.2 - Stable")
    print("="*60)
    
    if len(sys.argv) < 2:
        print("\nVerwendung:")
        print("  python beatport_downloader.py <playlist_url_oder_datei>")
        print("\nBeispiele:")
        print("  python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456")
        print("  python beatport_downloader.py playlists.txt")
        sys.exit(1)
    
    input_arg = sys.argv[1]
    
    # URLs lesen
    urls = []
    if os.path.isfile(input_arg):
        urls = read_urls_from_file(input_arg)
        if not urls:
            print("[-] Keine gültigen URLs in der Datei gefunden!")
            sys.exit(1)
    else:
        urls = [input_arg]
    
    # Login-Daten lesen (KEINE Fragen!)
    username, password = read_credentials()
    
    if not username or not password:
        print("[-] Login-Daten fehlen!")
        print("\n[!] Erstelle eine 'credentials' Datei mit:")
        print("    username: deine@email.de")
        print("    password: dein_passwort")
        sys.exit(1)
    
    # Ausgabe-Verzeichnis
    output_dir = Path.cwd() / "downloads"
    output_dir.mkdir(exist_ok=True)
    
    # Downloader starten
    downloader = BeatportDownloader()
    
    # Alle Playlists verarbeiten
    total = len(urls)
    successful = 0
    failed = 0
    failed_urls = []
    
    try:
        for i, url in enumerate(urls, 1):
            # Progress Bar anzeigen
            print(f"\n{print_progress(i, total)}")
            print(f"→ {url}")
            print("-" * 60)
            
            success = downloader.download_playlist(url, username, password, str(output_dir))
            
            if success:
                successful += 1
                print(f"✓ Playlist {i}/{total} erfolgreich")
            else:
                failed += 1
                failed_urls.append(url)
                print(f"✗ Playlist {i}/{total} fehlgeschlagen")
            
            # Kurze Pause zwischen Playlists
            if i < total:
                time.sleep(2)
        
        # Zusammenfassung
        print(f"\n{'='*60}")
        print("FERTIG")
        print(f"{'='*60}")
        print(f"{print_progress(successful, total)}")
        
        if failed_urls:
            print(f"\nFehlgeschlagen:")
            for url in failed_urls:
                print(f"  ✗ {url}")
        
        print(f"\nDownloads: {output_dir}")
        
        if failed > 0:
            sys.exit(1)
        else:
            print(f"\n✓ Alle Playlists erfolgreich!")
            sys.exit(0)
    
    except KeyboardInterrupt:
        print(f"\n\n[!] Abbruch")
        print(f"{print_progress(successful, total)}")
        sys.exit(130)
    
    except Exception as e:
        print(f"\n\n[-] Fehler: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
