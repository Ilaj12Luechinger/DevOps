# Budget Applikation
Die Anwendung kann Benutzer und Ausgabenkategorien erfaassen. Für jeden Benutzer kann ein Budget pro Kategorie festgelegt werden.
Für jeden Benutzer können Ausgaben erfasst werden, welche an einer Ausgabengruppe zugewiesen sind. Die Applikation zeigt, an wie viel von Budget im Monat noch vorrätig sind und wie viel bereits im Monat ausgegeben wurde. Die Appliaktion ist für alle die ein Budget führen möchten.

**Warum dieses Projekt?**
Dieses Projekt wurde entwickelt aufgrund des Faches CDS212 DevOps und soll eine durchgängie DevOps Kette umfassen. Der fachliche Umfang ist deshalb eher klein, da der Fokus auf die DevOps-Kette gelegt wurde.

## Voraussetzungen
- Python Version 3.12

## Schnellstart

Mit Datenbank ohne Monitoring:
```bash
git git@github.com:Ilaj12Luechinger/DevOps.git
cd DevOps
docker compose up --build
```
Anschliessend Web Applikation erreichbar unter http://localhost:8000

Mit Datenbank und mit Monitoring:
```bash
git git@github.com:Ilaj12Luechinger/DevOps.git
cd DevOps
docker compose -f docker-compose.observability.yaml up --build
```
Anschliessend Applikation erreichbar unter:
- Web Applikaton: http://localhost:8000/
- Prometheus: http://localhost:9090/
- Grafana: http://localhost:3000/

Ohne Datenbank (In-Memory-Speicher, z. B. für Tests):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
make run
make test
```
Anschliessend erreichbar unter http://localhost:8080/

## Endpunkte

| Methode | Pfad | Zweck |
|---|---|---|
| `GET` | `/` | HTML-Oberfläche |
| `GET` | `/health` | Liveness – ohne Datenbankzugriff |
| `GET` | `/ready` | Readiness – prüft die Datenbank |
| `GET` | `/metrics` | Prometheus-Metriken |
| `POST` | `/users` | Benutzer anlegen, Body `{"username": "anna"}` |
| `GET` | `/users` | Alle Benutzer auflisten |
| `GET` | `/users/<user_id>` | Einzelnen Benutzer abrufen |
| `PUT` | `/users` | Benutzernamen ändern, Body `{"user_id": 1, "username": "anna"}` |
| `DELETE` | `/users/<user_id>` | Benutzer löschen |
| `POST` | `/categories` | Kategorie anlegen, Body `{"title": "Lebensmittel"}` |
| `GET` | `/categories` | Alle Kategorien auflisten |
| `GET` | `/categories/<category_id>` | Einzelne Kategorie abrufen |
| `PUT` | `/categories` | Kategorie umbenennen, Body `{"category_id": 1, "title": "Freizeit"}` |
| `DELETE` | `/categories/<category_id>` | Kategorie löschen |
| `POST` | `/budgets` | Budget für Benutzer und Kategorie anlegen, Body `{"user_id": 1, "category_id": 2, "budget": 500.0}` |
| `GET` | `/budgets?user_id=<id>` | Alle Budgets eines Benutzers auflisten |
| `GET` | `/budgets?user_id=<id>&category_id=<id>` | Budget eines Benutzers für eine Kategorie abrufen |
| `PUT` | `/budgets` | Budget ändern, Body `{"user_id": 1, "category_id": 2, "budget": 600.0}` |
| `DELETE` | `/budgets?user_id=<id>&category_id=<id>` | Budget löschen |
| `POST` | `/purchases` | Einkauf erfassen, Body `{"user_id": 1, "category_id": 2, "amount": 24.5}` |
| `GET` | `/purchases?user_id=<id>` | Alle Einkäufe eines Benutzers auflisten |
| `GET` | `/purchases?user_id=<id>&category_id=<id>` | Einkäufe eines Benutzers in einer Kategorie auflisten |
| `GET` | `/purchases?user_id=<id>&purchase_id=<id>` | Einzelnen Einkauf abrufen |
| `PUT` | `/purchases` | Betrag eines Einkaufs ändern, Body `{"user_id": 1, "purchase_id": 3, "amount": 30.0}` |
| `DELETE` | `/purchases/<purchase_id>?user_id=<id>` | Einkauf löschen |
| `GET` | `/reports/spending?user_id=<id>&year=<jahr>&month=<monat>` | Ausgaben pro Kategorie für einen Monat |

## Projektstruktur

```
[projekt]/
├── .github/                          [GitHub-Konfiguration, z. B. CI/CD-Workflows]
├── abgabe/                           [Abgabeunterlagen]
├── app/                              [Quellcode der Anwendung]
├── docs/                             [Dokumentation]
├── k8s/                              [Kubernetes-Manifeste]
├── monitoring/                       [Monitoring-Konfiguration]
├── scripts/                          [Hilfsskripte]
├── terraform/                        [Infrastructure as Code]
├── tests/                            [Automatisierte Tests]
├── .gitignore                        [Von Git ignorierte Dateien]
├── .pre-commit-config.yaml           [Pre-Commit-Hooks]
├── .trivyignore                      [Ausnahmen für den Trivy-Scan]
├── abnahme-checkliste.md             [Checkliste zur Abnahme]
├── BEWERTUNG.md                      [Bewertungskriterien]
├── CONTRIBUTING.md                   [Richtlinien zur Mitarbeit]
├── DEPLOYMENT.md                     [Anleitung zum Deployment]
├── docker-compose.observability.yml  [Compose-Setup für Observability]
├── docker-compose.yml                [Compose-Setup der Anwendung]
├── Dockerfile                        [Container-Image]
├── Dockerfile.naiv                   [Nicht optimierte Variante zum Vergleich]
├── LICENSE                           [Lizenz]
├── MONITORING.md                     [Dokumentation zum Monitoring]
├── pyproject.toml                    [Projekt- und Tool-Konfiguration]
├── README.md                         [Projektübersicht]
├── render.yaml                       [Deployment-Konfiguration für Render]
├── requirements-dev.txt              [Abhängigkeiten für die Entwicklung]
├── requirements.txt                  [Abhängigkeiten der Anwendung]
└── wsgi.py                           [WSGI-Einstiegspunkt]
```

## Konfiguration

| Variable | Standard | Wirkung |
|---|---|---|
| `DATABASE_URL` | *(leer)* | Leer ⇒ In-Memory. Gesetzt ⇒ Postgres |
| `APP_VERSION` | `0.0.0-dev` | Erscheint in `/health` und `/metrics` |
| `LOG_LEVEL` | `INFO` | Log-Schwelle |
| `FLASK_APP`| `wsgi.py` | Name der Flask Applikation |
| `POSTGRES_PASSWORD` | *(leer)* | Postgres Datenbank User Password |
| `GUNICORN_WORKERS` | `1` | Anzahl an Gunicorn Workers | 
| `GRAFANA_ADMIN_PASSWORD`| *(leer)* | Passwort für das Grafana Dashboard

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
| `Ilaj Lüchinger` | `@Ilaj12Luechinger` | CDS212 – DevOps |

**Eingesetzte KI-Werkzeuge:**
Claude Sonnet wurde benutzt für die Fehlersuche und die Dokumentation des Projektes. 

## Lizenz

Veröffentlicht unter der MIT-Lizenz (Datei `LICENSE` im Projekt-Repository).
