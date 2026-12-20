# Grok Telegram Bot

Ein Telegram-Bot, der Nachrichten an die **xAI-Grok-API** weiterreicht. Die API ist
OpenAI-kompatibel, der Bot spricht sie also ueber das offizielle `openai`-SDK mit
angepasster `base_url` an.

## Features

- Pro-Chat-Gedaechtnis (die letzten 20 Turns, im RAM)
- Streaming-faehiger Client (`grok_client.stream`, falls du Live-Tippen willst)
- Aufteilen langer Antworten auf die Telegram-Grenze von 4096 Zeichen
- Klare Fehlermeldungen bei Rate-Limit, Verbindungs- und API-Fehlern
- Konfiguration ueber Umgebungsvariablen / `.env`

## Start

```bash
# 1. Repo holen
git clone https://github.com/xx404WiFiNotFoundxx/grok-telegram-bot.git
cd grok-telegram-bot

# 2. Abhaengigkeiten in einer virtuellen Umgebung installieren
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Konfiguration anlegen
cp .env.example .env           # Windows: copy .env.example .env
#    .env oeffnen und TELEGRAM_BOT_TOKEN + XAI_API_KEY eintragen

# 4. Bot starten
python bot.py
```

Wenn `Bot startet - Modell grok-4.7` im Log steht, laeuft er. Jetzt in Telegram
deinem Bot `/start` schicken.

### Token besorgen

- **Telegram:** [@BotFather](https://t.me/BotFather) anschreiben, `/newbot`, Namen
  waehlen, Token kopieren.
- **xAI:** Key in der [xAI Console](https://console.x.ai) unter API Keys erstellen.

### Variablen

| Variable | Pflicht | Beschreibung |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | ja | Token von @BotFather |
| `XAI_API_KEY` | ja | Key aus der xAI Console |
| `GROK_MODEL` | nein | Standard: `grok-4.7` |
| `XAI_BASE_URL` | nein | Standard: `https://api.x.ai/v1` |
| `GROK_SYSTEM_PROMPT` | nein | Ueberschreibt den System-Prompt |

## Nutzung

| Kommando | Wirkung |
| --- | --- |
| `/start` | Begruessung und Hilfe |
| `/reset` | Verlauf dieses Chats loeschen |
| `/model` | Aktives Modell anzeigen |

Alles andere wird als Prompt an Grok geschickt - mit dem Verlauf des Chats als Kontext.

## Aufbau

```
bot.py           Telegram-Handler, Memory-Verdrahtung, Nachrichten-Chunking
grok_client.py   xAI-API-Zugriff (complete + stream), Fehler-Mapping
memory.py        ConversationStore: begrenzter Verlauf pro Chat
```

## Deployment

Der Bot nutzt Long Polling, braucht also keinen oeffentlichen Port. Ein `systemd`-Unit
oder ein Container reicht:

```ini
[Unit]
Description=Grok Telegram Bot
After=network-online.target

[Service]
WorkingDirectory=/opt/grok-telegram-bot
ExecStart=/opt/grok-telegram-bot/.venv/bin/python bot.py
Restart=always
EnvironmentFile=/opt/grok-telegram-bot/.env

[Install]
WantedBy=multi-user.target
```

## Hinweise

- Der Verlauf liegt nur im Arbeitsspeicher: ein Neustart setzt ihn zurueck. Fuer
  Persistenz tausch `ConversationStore` gegen SQLite - die Schnittstelle bleibt gleich.
- Chat-Completions ist bei xAI als Legacy-Interface markiert; die Responses-API ist der
  empfohlene Weg fuer neue Integrationen. Der Bot laeuft bewusst ueber Chat-Completions,
  weil das SDK-Oekosystem dort am breitesten ist - der Umstieg ist spaeter ein
  einzelner Aufruf in `grok_client.py`.
- Kein API-Key im Repo. `.env` ist in `.gitignore`.
