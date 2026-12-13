import { useState } from 'react';

export default function App() {
  const [activeTab, setActiveTab] = useState<'overview' | 'install' | 'usage' | 'api' | 'flac'>('overview');
  const [links, setLinks] = useState('');
  const [copied, setCopied] = useState('');

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(''), 2000);
  };

  const CodeBlock = ({ code, id, lang = 'bash' }: { code: string; id: string; lang?: string }) => (
    <div className="relative group my-3">
      <div className="absolute top-2 right-2 z-10">
        <button
          onClick={() => copyToClipboard(code, id)}
          className="px-2 py-1 text-xs rounded bg-gray-700 hover:bg-gray-600 text-gray-300 transition-colors"
        >
          {copied === id ? '✓ Kopiert' : 'Kopieren'}
        </button>
      </div>
      <pre className="bg-gray-900 border border-gray-700 rounded-lg p-4 pt-10 overflow-x-auto text-sm">
        <code className="text-green-400 font-mono">{code}</code>
      </pre>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-950 via-gray-900 to-gray-950 text-gray-100">
      {/* Header */}
      <header className="border-b border-gray-800 bg-gray-950/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-emerald-500 to-cyan-500 flex items-center justify-center text-xl">
              🎵
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Beatport Playlist Downloader</h1>
              <p className="text-xs text-gray-400">FLAC Quality • Batch Processing • Python</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="px-3 py-1 text-xs rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              Python 3.8+
            </span>
            <span className="px-3 py-1 text-xs rounded-full bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
              v1.0
            </span>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        {/* Hero Section */}
        <div className="mb-10 text-center">
          <h2 className="text-4xl font-bold mb-4 bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
            Beatport Playlists → FLAC Dateien
          </h2>
          <p className="text-gray-400 text-lg max-w-2xl mx-auto">
            Automatischer Download von Tracks aus Beatport-Playlists in höchster Audioqualität (44.1 kHz FLAC).
            Mit deinem Beatport Streaming Professional Abo.
          </p>
          <div className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-full bg-emerald-500/10 border border-emerald-500/30">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span className="text-sm text-emerald-400">Benötigt: Beatport Streaming Professional Abo (€29.99/Monat)</span>
          </div>
        </div>

        {/* Feature Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-10">
          <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-5 hover:border-emerald-500/50 transition-colors">
            <div className="text-3xl mb-3">🎵</div>
            <h3 className="font-semibold text-white mb-2">FLAC 44.1 kHz</h3>
            <p className="text-sm text-gray-400">Verlustfreies Audio über dein Beatport Streaming Professional Abo</p>
          </div>
          <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-5 hover:border-cyan-500/50 transition-colors">
            <div className="text-3xl mb-3">📁</div>
            <h3 className="font-semibold text-white mb-2">Batch Processing</h3>
            <p className="text-sm text-gray-400">Mehrere Playlists aus einer Textdatei (ein Link pro Zeile)</p>
          </div>
          <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-5 hover:border-purple-500/50 transition-colors">
            <div className="text-3xl mb-3">📂</div>
            <h3 className="font-semibold text-white mb-2">Auto-Organisation</h3>
            <p className="text-sm text-gray-400">Ordner benannt nach der Playlist + Metadaten als JSON</p>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex gap-1 mb-6 bg-gray-800/50 p-1 rounded-lg border border-gray-700 w-fit">
          {[
            { id: 'overview' as const, label: '📋 Übersicht' },
            { id: 'install' as const, label: '⚙️ Installation' },
            { id: 'usage' as const, label: '🚀 Verwendung' },
            { id: 'flac' as const, label: '🎵 FLAC Download' },
            { id: 'api' as const, label: '🔑 API & Auth' },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${
                activeTab === tab.id
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                  : 'text-gray-400 hover:text-gray-200 border border-transparent'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        <div className="bg-gray-800/30 border border-gray-700 rounded-xl p-6">
          {activeTab === 'overview' && (
            <div className="space-y-6">
              <div>
                <h3 className="text-xl font-bold text-white mb-3">Wie es funktioniert</h3>
                <div className="space-y-3">
                  {[
                    { step: '1', title: 'Links eingeben', desc: 'Übergib eine Beatport-Playlist-URL oder eine .txt Datei mit mehreren Links' },
                    { step: '2', title: 'OAuth2 Login', desc: 'Das Programm loggt sich mit deinen Beatport-Credentials ein (Professional Abo benötigt)' },
                    { step: '3', title: 'Playlist parsen', desc: 'Alle Track-IDs werden über /catalog/playlists/{id}/tracks/ abgerufen' },
                    { step: '4', title: 'FLAC Stream', desc: 'Jeder Track wird über /catalog/tracks/{id}/download/ im FLAC-Format gestreamt' },
                    { step: '5', title: 'Speichern', desc: 'Dateien werden als .flac im Playlist-Ordner gespeichert (z.B. "001 - Artist - Track.flac")' },
                  ].map(item => (
                    <div key={item.step} className="flex gap-4 items-start">
                      <div className="w-8 h-8 rounded-full bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-emerald-400 text-sm font-bold shrink-0">
                        {item.step}
                      </div>
                      <div>
                        <h4 className="font-medium text-white">{item.title}</h4>
                        <p className="text-sm text-gray-400">{item.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="border-t border-gray-700 pt-6">
                <h3 className="text-xl font-bold text-white mb-3">Output-Struktur</h3>
                <CodeBlock
                  id="output-structure"
                  code={`./downloads/
├── Summer Vibes 2024/
│   ├── 001 - Artist A - Track Name (Extended Mix).flac
│   ├── 002 - Artist B - Another Track.flac
│   ├── 003 - Artist C - Third Song (Original Mix).flac
│   ├── _playlist_metadata.json
│   └── _failed_downloads.json
└── Techno Essentials/
    ├── 001 - ...
    └── ...`}
                />
              </div>

              <div className="border-t border-gray-700 pt-6">
                <h3 className="text-xl font-bold text-white mb-3">Features</h3>
                <ul className="space-y-2 text-sm text-gray-300">
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> FLAC Download (44.1 kHz verlustfrei) mit Professional Abo</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> OAuth2-Authentifizierung mit Auto-Refresh (alle 10 Min)</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> Pagination-Unterstützung (unbegrenzte Track-Anzahl)</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> Rate-Limiting zum Schutz vor Sperren</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> Resume-Funktion (überspringt bereits geladene Dateien)</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> Metadaten-Export als JSON</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> Fehlerprotokollierung für fehlgeschlagene Downloads</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">✓</span> Batch-Verarbeitung mehrerer Playlists</li>
                </ul>
              </div>
            </div>
          )}

          {activeTab === 'install' && (
            <div className="space-y-6">
              <div>
                <h3 className="text-xl font-bold text-white mb-3">Voraussetzungen</h3>
                <ul className="space-y-2 text-gray-300">
                  <li className="flex items-center gap-2">
                    <span className="text-yellow-400">●</span> Python 3.8 oder höher
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-yellow-400">●</span> pip (Python Package Manager)
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-yellow-400">●</span> Beatport-Konto mit Download-Berechtigung
                  </li>
                </ul>
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">1. Repository klonen / Datei herunterladen</h3>
                <CodeBlock id="clone" code={`# beatport_downloader.py herunterladen
# oder in ein bestehendes Projekt kopieren`} />
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">2. Abhängigkeiten installieren</h3>
                <CodeBlock id="install" code={`pip install -r requirements.txt

# Oder direkt:
pip install requests`} />
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">3. Berechtigungen setzen</h3>
                <CodeBlock id="chmod" code={`chmod +x beatport_downloader.py`} />
              </div>

              <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-4">
                <h4 className="text-yellow-400 font-medium mb-2">⚠️ Hinweis zu Beatport</h4>
                <p className="text-sm text-gray-300">
                  Für den Download von FLAC-Dateien benötigst du ein Beatport-Konto mit entweder:
                </p>
                <ul className="text-sm text-gray-300 mt-2 space-y-1 list-disc list-inside">
                  <li>Gekaufte Tracks in deiner Bibliothek, oder</li>
                  <li>Ein aktives Beatport Streaming/Link Abonnement</li>
                </ul>
              </div>
            </div>
          )}

          {activeTab === 'usage' && (
            <div className="space-y-6">
              <div>
                <h3 className="text-xl font-bold text-white mb-3">Einzelne Playlist</h3>
                <CodeBlock id="single" code={`python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456`} />
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Mehrere Playlists (Datei)</h3>
                <p className="text-sm text-gray-400 mb-2">Erstelle eine Textdatei <code className="bg-gray-700 px-1 rounded">playlists.txt</code>:</p>
                <CodeBlock id="playlist-file" code={`# playlists.txt - Ein Link pro Zeile
https://www.beatport.com/playlist/summer-vibes/123456
https://www.beatport.com/playlist/techno-hits/789012
# Kommentare beginnen mit #
https://www.beatport.com/playlist/deep-house/345678`} />
                <p className="text-sm text-gray-400 mt-2 mb-2">Dann ausführen:</p>
                <CodeBlock id="batch" code={`python beatport_downloader.py playlists.txt`} />
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Mit Login-Daten</h3>
                <CodeBlock id="with-auth" code={`# Über Umgebungsvariablen (empfohlen)
export BEATPORT_USERNAME="deine@email.de"
export BEATPORT_PASSWORD="dein_passwort"
python beatport_downloader.py playlists.txt

# Oder über Parameter
python beatport_downloader.py playlists.txt \\
  --username "deine@email.de" \\
  --password "dein_passwort"`} />
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Custom Output-Verzeichnis</h3>
                <CodeBlock id="output" code={`python beatport_downloader.py playlists.txt --output ./meine_musik`} />
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Nur Metadaten (ohne Login)</h3>
                <CodeBlock id="metadata" code={`python beatport_downloader.py playlists.txt --metadata-only`} />
                <p className="text-sm text-gray-400 mt-2">
                  Speichert Track-Informationen als JSON und Tracklist als Text, ohne Tracks herunterzuladen.
                </p>
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Alle Optionen</h3>
                <CodeBlock id="help" code={`python beatport_downloader.py --help

# Optionen:
#   input               Playlist-URL oder Pfad zur Link-Datei
#   --output, -o        Ausgabeverzeichnis (Standard: .)
#   --username, -u      Beatport E-Mail
#   --password, -p      Beatport Passwort
#   --metadata-only     Nur Metadaten, keine Downloads
#   --delay             Verzögerung zwischen Downloads (Sekunden)`} />
              </div>

              {/* Link Test Area */}
              <div className="border-t border-gray-700 pt-6">
                <h3 className="text-xl font-bold text-white mb-3">🧪 Link-Tester</h3>
                <p className="text-sm text-gray-400 mb-3">Füge Beatport-Playlist-Links ein um die URL-Erkennung zu testen:</p>
                <textarea
                  value={links}
                  onChange={(e) => setLinks(e.target.value)}
                  placeholder="https://www.beatport.com/playlist/example/123456&#10;https://www.beatport.com/playlist/another/789012"
                  className="w-full h-32 bg-gray-900 border border-gray-600 rounded-lg p-3 text-sm font-mono text-gray-300 placeholder-gray-600 focus:border-emerald-500 focus:outline-none resize-none"
                />
                {links && (
                  <div className="mt-3 space-y-2">
                    <p className="text-sm text-gray-400">
                      Erkannte Links: <span className="text-emerald-400 font-bold">
                        {links.split('\n').filter(l => l.trim() && !l.trim().startsWith('#') && (l.includes('beatport.com') || l.startsWith('http'))).length}
                      </span>
                    </p>
                    {links.split('\n').filter(l => l.trim() && !l.trim().startsWith('#')).map((line, i) => {
                      const match = line.match(/\/(\d+)(?:\?|$)/);
                      return (
                        <div key={i} className="flex items-center gap-2 text-xs">
                          {match ? (
                            <span className="text-emerald-400">✓</span>
                          ) : (
                            <span className="text-red-400">✗</span>
                          )}
                          <span className="text-gray-400 truncate">{line.trim()}</span>
                          {match && (
                            <span className="text-cyan-400 ml-auto">ID: {match[1]}</span>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'flac' && (
            <div className="space-y-6">
              <div>
                <h3 className="text-xl font-bold text-white mb-3">FLAC Download mit Streaming-Abo</h3>
                <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-lg p-4 mb-4">
                  <h4 className="text-emerald-400 font-medium mb-2">✓ Mit deinem Abo möglich</h4>
                  <p className="text-sm text-gray-300">
                    Mit einem <strong>Beatport Streaming Professional</strong> (€29.99/Monat) oder 
                    <strong> Professional+</strong> (€34.99/Monat) Abo kannst du Tracks im 
                    <strong> FLAC-Format (44.1 kHz verlustfrei)</strong> streamen und herunterladen.
                  </p>
                </div>
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Abo-Vergleich</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-700">
                        <th className="text-left py-2 px-3 text-gray-400">Plan</th>
                        <th className="text-left py-2 px-3 text-gray-400">Preis</th>
                        <th className="text-left py-2 px-3 text-gray-400">Qualität</th>
                        <th className="text-left py-2 px-3 text-gray-400">FLAC</th>
                      </tr>
                    </thead>
                    <tbody className="text-gray-300">
                      <tr className="border-b border-gray-800">
                        <td className="py-2 px-3">Essential</td>
                        <td className="py-2 px-3">€9.99/Monat</td>
                        <td className="py-2 px-3">128 kbps AAC</td>
                        <td className="py-2 px-3 text-red-400">✗ Nein</td>
                      </tr>
                      <tr className="border-b border-gray-800">
                        <td className="py-2 px-3">Advanced</td>
                        <td className="py-2 px-3">€19.99/Monat</td>
                        <td className="py-2 px-3">128 kbps AAC</td>
                        <td className="py-2 px-3 text-red-400">✗ Nein</td>
                      </tr>
                      <tr className="border-b border-gray-800 bg-emerald-500/5">
                        <td className="py-2 px-3 font-medium text-emerald-400">Professional</td>
                        <td className="py-2 px-3">€29.99/Monat</td>
                        <td className="py-2 px-3">256 kbps AAC + FLAC</td>
                        <td className="py-2 px-3 text-emerald-400">✓ Ja</td>
                      </tr>
                      <tr className="bg-emerald-500/5">
                        <td className="py-2 px-3 font-medium text-emerald-400">Professional+</td>
                        <td className="py-2 px-3">€34.99/Monat</td>
                        <td className="py-2 px-3">256 kbps AAC + FLAC</td>
                        <td className="py-2 px-3 text-emerald-400">✓ Ja</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Wie der FLAC-Download funktioniert</h3>
                <div className="space-y-3">
                  {[
                    { step: '1', title: 'Login', desc: 'OAuth2-Authentifizierung mit deinen Beatport-Credentials' },
                    { step: '2', title: 'Playlist parsen', desc: 'Alle Track-IDs aus der Playlist werden abgerufen' },
                    { step: '3', title: 'FLAC-Stream', desc: 'Jeder Track wird über /catalog/tracks/{id}/download/ gestreamt' },
                    { step: '4', title: 'Speichern', desc: 'Die FLAC-Dateien werden im Playlist-Ordner gespeichert' },
                  ].map(item => (
                    <div key={item.step} className="flex gap-4 items-start">
                      <div className="w-8 h-8 rounded-full bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-emerald-400 text-sm font-bold shrink-0">
                        {item.step}
                      </div>
                      <div>
                        <h4 className="font-medium text-white">{item.title}</h4>
                        <p className="text-sm text-gray-400">{item.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Verwendung</h3>
                <CodeBlock id="flac-usage" code={`# Login-Daten setzen
export BEATPORT_USERNAME="deine@email.de"
export BEATPORT_PASSWORD="dein_passwort"

# Playlist herunterladen (FLAC)
python beatport_downloader.py https://www.beatport.com/playlist/my-playlist/123456

# Mehrere Playlists
python beatport_downloader.py playlists.txt --output ./meine_musik`} />
              </div>

              <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-4">
                <h4 className="text-blue-400 font-medium mb-2">ℹ️ Hinweis</h4>
                <p className="text-sm text-gray-300">
                  Die heruntergeladenen FLAC-Dateien sind für den persönlichen Gebrauch im Rahmen deines 
                  Streaming-Abos bestimmt. Das Programm verwendet die offizielle Beatport API und die 
                  Download-Endpunkte, die in deinem Abo enthalten sind.
                </p>
              </div>

              <div>
                <h3 className="text-xl font-bold text-white mb-3">Troubleshooting</h3>
                <div className="space-y-3">
                  <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4">
                    <h4 className="text-yellow-400 font-medium text-sm mb-2">403 Forbidden Fehler</h4>
                    <p className="text-xs text-gray-400">
                      Prüfe ob dein Streaming-Abo aktiv ist und du die richtigen Login-Daten verwendest.
                      Nur Professional/Professional+ Abos haben FLAC-Zugriff.
                    </p>
                  </div>
                  <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4">
                    <h4 className="text-yellow-400 font-medium text-sm mb-2">Token abgelaufen</h4>
                    <p className="text-xs text-gray-400">
                      Das Programm erneuert Tokens automatisch. Falls Probleme auftreten, starte das 
                      Programm neu.
                    </p>
                  </div>
                  <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4">
                    <h4 className="text-yellow-400 font-medium text-sm mb-2">Datei zu klein</h4>
                    <p className="text-xs text-gray-400">
                      Wenn eine Datei kleiner als 1 KB ist, wird sie automatisch gelöscht. Das passiert 
                      bei Tracks die nicht verfügbar sind.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'api' && (
            <div className="space-y-6">
              <div>
                <h3 className="text-xl font-bold text-white mb-3">Beatport API Authentifizierung</h3>
                <p className="text-gray-400 text-sm mb-4">
                  Das Programm verwendet den OAuth2-Flow der Beatport API v4. Der Ablauf:
                </p>
                <div className="space-y-4">
                  <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4">
                    <h4 className="text-emerald-400 font-medium text-sm mb-2">Schritt 1: Client-ID extrahieren</h4>
                    <p className="text-xs text-gray-400 mb-2">Die Client-ID wird dynamisch aus den Developer Docs extrahiert:</p>
                    <CodeBlock id="client-id" code={`curl -s https://api.beatport.com/v4/docs/ \\
  | grep -oE '/static/btprt/[^"]+\\.js' \\
  | while read p; do
      curl -s "https://api.beatport.com$p" \\
        | grep -oE "API_CLIENT_ID:[[:space:]]*'[^']+'"
    done`} />
                  </div>

                  <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4">
                    <h4 className="text-emerald-400 font-medium text-sm mb-2">Schritt 2: Login (Session-Cookies)</h4>
                    <CodeBlock id="login" code={`POST https://api.beatport.com/v4/auth/login/
Content-Type: application/json

{"username": "email", "password": "passwort"}`} />
                  </div>

                  <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4">
                    <h4 className="text-emerald-400 font-medium text-sm mb-2">Schritt 3: OAuth2 Autorisierung</h4>
                    <CodeBlock id="auth" code={`GET https://api.beatport.com/v4/auth/o/authorize/
  ?client_id={client_id}
  &response_type=code
  &redirect_uri=https://api.beatport.com/v4/auth/o/post-message/
Cookie: {session_cookies}

→ Code aus Location-Header (302 Redirect)`} />
                  </div>

                  <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4">
                    <h4 className="text-emerald-400 font-medium text-sm mb-2">Schritt 4: Token Exchange</h4>
                    <CodeBlock id="token" code={`POST https://api.beatport.com/v4/auth/o/token/
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code
&code={code}
&client_id={client_id}
&redirect_uri=https://api.beatport.com/v4/auth/o/post-message/

→ {access_token, refresh_token, expires_in: 600}`} />
                  </div>
                </div>
              </div>

              <div className="border-t border-gray-700 pt-6">
                <h3 className="text-xl font-bold text-white mb-3">Verwendete API-Endpunkte</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-700">
                        <th className="text-left py-2 px-3 text-gray-400">Endpunkt</th>
                        <th className="text-left py-2 px-3 text-gray-400">Zweck</th>
                      </tr>
                    </thead>
                    <tbody className="text-gray-300">
                      <tr className="border-b border-gray-800">
                        <td className="py-2 px-3 font-mono text-xs text-cyan-400">/catalog/playlists/{'{id}'}/</td>
                        <td className="py-2 px-3">Playlist-Name und Metadaten</td>
                      </tr>
                      <tr className="border-b border-gray-800">
                        <td className="py-2 px-3 font-mono text-xs text-cyan-400">/catalog/playlists/{'{id}'}/tracks/</td>
                        <td className="py-2 px-3">Alle Tracks der Playlist</td>
                      </tr>
                      <tr className="border-b border-gray-800">
                        <td className="py-2 px-3 font-mono text-xs text-cyan-400">/catalog/tracks/{'{id}'}/audio-files/</td>
                        <td className="py-2 px-3">Verfügbare Audio-Formate (FLAC/WAV/MP3)</td>
                      </tr>
                      <tr className="border-b border-gray-800">
                        <td className="py-2 px-3 font-mono text-xs text-cyan-400">/my/downloads/</td>
                        <td className="py-2 px-3">Download-URLs für gekaufte Tracks</td>
                      </tr>
                      <tr>
                        <td className="py-2 px-3 font-mono text-xs text-cyan-400">/auth/o/token/</td>
                        <td className="py-2 px-3">Token-Refresh (alle 10 Min)</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="border-t border-gray-700 pt-6">
                <h3 className="text-xl font-bold text-white mb-3">Token-Management</h3>
                <p className="text-sm text-gray-400">
                  Access Tokens sind nur 10 Minuten gültig. Das Programm handled das automatisch:
                </p>
                <ul className="text-sm text-gray-300 mt-3 space-y-2">
                  <li className="flex items-center gap-2"><span className="text-emerald-400">→</span> Token-Expiry wird überwacht (30s Puffer)</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">→</span> Auto-Refresh vor jedem API-Call</li>
                  <li className="flex items-center gap-2"><span className="text-emerald-400">→</span> Refresh-Token wird mitrotiert</li>
                </ul>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <footer className="mt-12 text-center text-sm text-gray-500 pb-8">
          <p>Beatport Playlist Downloader • FLAC Download mit Streaming-Abo</p>
          <p className="mt-1">Python 3.8+ • requests • Beatport API v4 • Nur für persönliche Nutzung</p>
        </footer>
      </main>
    </div>
  );
}
