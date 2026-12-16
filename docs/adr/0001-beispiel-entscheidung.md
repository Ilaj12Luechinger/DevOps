# 0001 – Postgres statt SQLite als Datenbank

## Status

accepted (2026-07-06)

## Kontext

Die Anwendung braucht persistente Speicherung. SQLite ist eine dateibasierte
Datenbank ohne eigenen Server – bequem lokal. In Kubernetes laufen jedoch
mehrere Replikate (Anforderung ≥ 2). Eine SQLite-Datei im Container ist bei
mehreren Replikaten weder geteilt noch nach einem Neustart erhalten; ein
gemeinsames Volume löst das Problem der gleichzeitigen Schreibzugriffe nicht
sauber. Die Anwendung trennt Speicher bereits über eine Repository-Abstraktion,
die per `DATABASE_URL` zwischen In-Memory und Postgres wechselt.

## Entscheidung

Wir verwenden PostgreSQL 16 als Datenbank in Docker Compose, Render und
Kubernetes. Lokal ohne Datenbank (Tests, schneller Start) nutzen wir weiterhin
den In-Memory-Speicher über eine leere `DATABASE_URL`.

## Konsequenzen

Positiv:

- Mehrere Replikate teilen sich denselben konsistenten Datenbestand.
- Derselbe Datenbanktyp läuft in Entwicklung, CI-nah und Produktion – weniger
  Überraschungen zwischen den Umgebungen.
- Die Readiness-Probe (`/ready`) kann echte Datenbankverfügbarkeit prüfen.

Negativ:

- Zusätzlicher Dienst, den wir betreiben, sichern und überwachen müssen.
- Lokal ist ein laufender Postgres (via Compose) nötig, sobald Persistenz
  getestet wird.
- Etwas höhere Einstiegshürde als eine einzelne SQLite-Datei.
