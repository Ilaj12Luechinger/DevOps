# <Projektname>

> **Vorlage.** Ersetzen Sie jeden mit spitzen Klammern markierten `<Platzhalter>`
> durch Ihre Angaben und löschen Sie danach diese Zitatzeile. Alles in `<…>` ist
> auszufüllen.

<Ein Satz: Was macht die Anwendung und für wen?>

**Warum dieses Projekt?** <Ein bis zwei Sätze. Für dieses Modul: Nachweis einer
durchgängigen DevOps-Kette – der fachliche Umfang ist bewusst klein.>

## Schnellstart

```bash
git clone https://github.com/<GITHUB_USER>/<repo>.git
cd <repo>
docker compose up --build     # http://localhost:8000
```

Ohne Datenbank (In-Memory-Speicher, z. B. für Tests):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
make run                       # http://127.0.0.1:8000
make test
```

## Endpunkte

| Methode | Pfad | Zweck |
|---|---|---|
| `GET` | `/` | HTML-Oberfläche |
| `GET` | `/health` | Liveness – ohne Datenbankzugriff |
| `GET` | `/ready` | Readiness – prüft die Datenbank |
| `GET` | `/metrics` | Prometheus-Metriken |
| `GET` | `/api/<ressource>` | <Zweck> |
| `POST` | `/api/<ressource>` | <Zweck>, Body `<{"...": "..."}>` |

## Konfiguration

| Variable | Standard | Wirkung |
|---|---|---|
| `DATABASE_URL` | *(leer)* | Leer ⇒ In-Memory. Gesetzt ⇒ Postgres |
| `APP_VERSION` | `0.0.0-dev` | Erscheint in `/health` und `/metrics` |
| `LOG_LEVEL` | `INFO` | Log-Schwelle |

Vorlage: `cp .env.example .env`. Die Datei `.env` gehört **nie** ins Repository.

## Weiterführende Dokumentation

- [Architekturübersicht](docs/architektur.md) – C4-Diagramm und Entscheidungen
- [DEPLOYMENT.md](DEPLOYMENT.md) – Runbook für Betrieb und Rollback
- [MONITORING.md](MONITORING.md) – Metriken, Dashboard, Schwellwerte
- [Architecture Decision Records](docs/adr/) – begründete Entscheidungen
- [CONTRIBUTING.md](CONTRIBUTING.md) – Branching, Commits, Selbstprüfung
- [BEWERTUNG.md](BEWERTUNG.md) – Selbsteinschätzung nach dem Bewertungsschema

## Autorin / Autor

| Name | GitHub | Modul |
|---|---|---|
| `<Vorname Nachname>` | `@<handle>` | CDS212 – DevOps |

**Eingesetzte KI-Werkzeuge:** `<Werkzeug – wofür eingesetzt; „keine", falls
keine>`
