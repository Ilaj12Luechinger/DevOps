# Architektur

> **Vorlage.** Passen Sie Diagramme und Text an Ihr Projekt an. Mermaid rendert
> auf GitHub automatisch; ersetzen Sie `<…>` durch Ihre Angaben.

## Überblick

<Zwei bis drei Sätze: Woraus besteht das System, welche Technologien tragen es,
worauf beruhen die zentralen Entscheidungen? Verweisen Sie auf die zugehörigen
ADRs unter [docs/adr/](adr/).>

## C4 – Ebene 1: Kontext

Wer nutzt das System, mit welchen Nachbarsystemen spricht es?

```mermaid
graph TD
    user["<Benutzerin><br/>(Person)"]
    system["<Projektname><br/>(Software-System)"]
    monitoring["Prometheus / Grafana<br/>(Monitoring)"]

    user -->|"nutzt über den Browser"| system
    monitoring -->|"scrapt /metrics"| system
```

## C4 – Ebene 2: Container

Aus welchen separat deploybaren Teilen besteht das System?

```mermaid
graph TD
    user["<Benutzerin>"]

    subgraph cluster["Kubernetes-Namespace: <namespace>"]
        web["Web-App<br/>Flask + Gunicorn<br/>Port 8000, ≥ 2 Replikate"]
        db[("PostgreSQL 16")]
    end

    prom["Prometheus"]

    user -->|"HTTPS"| web
    web -->|"SQL über DATABASE_URL"| db
    prom -->|"GET /metrics"| web
```

## Zentrale Entscheidungen

| Thema | Entscheidung | ADR |
|---|---|---|
| Datenbank | <z. B. PostgreSQL statt SQLite> | [0001](adr/0001-beispiel-entscheidung.md) |
| <Thema> | <Entscheidung> | <ADR-Link> |
