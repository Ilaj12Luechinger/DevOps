# Abnahme-Checkliste

Vor der Abgabe des Abschlussprojekts selbst zu prüfen. Jeder Punkt ist
objektiv erfüllt oder nicht. Ist ein Kasten leer, fehlt Arbeit.

## Git und Zusammenarbeit

- [ ] Öffentliches GitHub-Repository existiert und ist erreichbar.
- [ ] **`normansuesstrunk`** ist als Collaborator eingeladen (Leserechte genügen).
- [ ] `main` ist durch eine Branch Protection Rule gegen direkte Pushes geschützt
      („Require a pull request before merging").
- [ ] Mindestens fünf Pull Requests sind gemergt.
- [ ] Jeder dieser PRs hat eine Beschreibung, die *was* und *warum* festhält.
- [ ] Jeder dieser PRs war zum Merge-Zeitpunkt grün in der CI.
- [ ] `CONTRIBUTING.md` beschreibt GitHub Flow, Commit- und Selbstprüfungsregeln.
- [ ] Die Commit-Historie zeigt kontinuierliche Arbeit über die Wochen, nicht
      einen einzelnen Grosscommit.
- [ ] Tag `v1.0.0` ist gesetzt und ein Release mit Anmerkungen ist veröffentlicht.

## Containerisierung

- [ ] `Dockerfile` verwendet einen Multi-Stage-Build.
- [ ] Das Runtime-Image enthält keine Build-Tools oder pip-Caches.
- [ ] `docker run --rm <image> whoami` gibt nicht `root` aus.
- [ ] `docker build .` läuft ohne Fehler durch.
- [ ] `curl localhost:8000/health` liefert im Container `{"status":"ok",...}`.
- [ ] `docker-compose.yml` definiert die Dienste `web` und `db`.
- [ ] Nach `down` und erneutem `up` sind Daten dank benanntem Volume erhalten.
- [ ] `web` startet erst, wenn `db` gesund ist (`condition: service_healthy`).

## CI-Pipeline

- [ ] `.github/workflows/ci.yml` läuft bei jedem Pull Request.
- [ ] Die Pipeline enthält einen Lint-Schritt (`ruff check` und Formatprüfung).
- [ ] Die Pipeline führt die Tests aus (`pytest`).
- [ ] Ein Coverage-Gate von mindestens 80 % ist aktiv (`fail_under = 80`).
- [ ] Die Pipeline baut das Container-Image.
- [ ] Ein absichtlich fehlerhafter Commit macht die Pipeline nachweislich rot.
- [ ] Grüner CI-Status ist Voraussetzung zum Mergen.

## CD und Deployment

- [ ] `render.yaml` beschreibt den Dienst auf Render.
- [ ] Die Anwendung ist unter einer öffentlichen Render-URL erreichbar.
- [ ] `GET /health` liefert auf Render `200`.
- [ ] Ein Merge auf `main` löst automatisch ein neues Deployment aus.
- [ ] `DEPLOYMENT.md` beschreibt Deployment, Rollback und Störungsbehandlung.

## Infrastructure as Code

- [ ] Terraform-Konfiguration nutzt den Provider `kreuzwerker/docker`.
- [ ] `terraform init` und `terraform validate` laufen fehlerfrei.
- [ ] `terraform apply` startet den Container, `terraform destroy` entfernt ihn.
- [ ] Konfiguration nutzt Variablen statt hartkodierter Werte.
- [ ] `terraform.tfstate` und `.terraform/` stehen in `.gitignore`.

## Kubernetes

- [ ] Manifeste für Namespace, Deployment und Service liegen unter `k8s/`.
- [ ] Der Service bildet Port 80 auf targetPort 8000 ab.
- [ ] Das Deployment läuft mit mindestens zwei Replikaten.
- [ ] Eine Liveness-Probe prüft `/health`.
- [ ] Eine Readiness-Probe prüft `/ready`.
- [ ] `kubectl get pods` zeigt alle Replikate als `Running` und `READY 1/1`.

## Monitoring und Sicherheit

- [ ] Prometheus scrapt den `/metrics`-Endpunkt.
- [ ] Das Target steht in Prometheus unter `Status → Targets` auf UP.
- [ ] Ein Grafana-Dashboard „<Projekt> Overview" existiert.
- [ ] Das Dashboard zeigt mindestens Request-Rate, Fehlerrate und Latenz.
- [ ] Das Dashboard-JSON ist im Repository versioniert.
- [ ] Ein Trivy-Scan läuft in der Pipeline und ist im Log sichtbar.
- [ ] Der Trivy-Schwellwert ist gesetzt und dokumentiert.
- [ ] `git log -p` enthält keine Passwörter, Tokens oder Keys.
- [ ] Secrets liegen in GitHub Secrets bzw. der Deploy-Umgebung, nicht im Code.

## Dokumentation

- [ ] `README.md` erklärt Was, Warum und einen kopierbaren Schnellstart.
- [ ] Eine Architekturübersicht mit C4-Diagramm (Kontext + Container) existiert.
- [ ] `DEPLOYMENT.md` ist als abarbeitbares Runbook geschrieben.
- [ ] `MONITORING.md` beschreibt Metriken, Dashboard und Schwellwerte.
- [ ] Mindestens zwei ADRs unter `docs/adr/` mit den vier Pflichtabschnitten.
- [ ] Eine kursfremde Person kann das Projekt allein anhand der Doku starten.

## Selbsteinschätzung und Abgabe

- [ ] Die Selbsteinschätzung nach dem Bewertungsschema ist ausgefüllt und liegt
      als `BEWERTUNG.md` im Repository.
- [ ] Ein frischer Klon des Repositorys startet allein nach dem README.
- [ ] Der Einsatz von KI-Werkzeugen ist deklariert.
- [ ] Tag `v1.0.0` ist gesetzt, Release mit Anmerkungen veröffentlicht.
