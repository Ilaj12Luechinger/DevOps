# Monitoring

> **Vorlage.** Beschreiben Sie, was gemessen wird, was das Dashboard zeigt und
> wann jemand hinschauen sollte. Ersetzen Sie alle `<…>`.

## Was wird erhoben?

Die Anwendung stellt unter `/metrics` Metriken im Prometheus-Format bereit
(u. a. `<app>_info`, HTTP-Request-Zähler und -Dauer aus dem
`prometheus-flask-exporter`).

| Metrik | Typ | Bedeutung |
|---|---|---|
| `flask_http_request_total` | Counter | Anzahl HTTP-Requests nach Status/Methode |
| `flask_http_request_duration_seconds` | Histogram | Antwortdauer |
| `<app>_info` | Gauge | Version und Metadaten |

## Prometheus

- Scrape-Ziel: `<host>:8000/metrics`
- Scrape-Intervall: `<z. B. 15s>`
- **Kontrolle:** `Status → Targets` zeigt das Ziel als **UP**.

<Kurzer Verweis auf die Scrape-Konfiguration im Repo, z. B. `monitoring/prometheus.yml`.>

## Grafana-Dashboard „<Projekt> Overview"

Das Dashboard-JSON liegt versioniert unter `<pfad/dashboard.json>` und lässt sich
in Grafana importieren.

| Panel | Zeigt | Quelle |
|---|---|---|
| Request-Rate | Requests pro Sekunde | `rate(flask_http_request_total[5m])` |
| Fehlerrate | Anteil 5xx-Antworten | <PromQL> |
| Latenz (p95) | 95-Perzentil der Antwortdauer | <PromQL> |

## Schwellwerte und Aufmerksamkeit

Wann sollte jemand hinschauen?

| Signal | Schwelle | Reaktion |
|---|---|---|
| Fehlerrate | `> <x> %` über `<Zeitraum>` | <Massnahme> |
| Latenz p95 | `> <y> ms` | <Massnahme> |
| Target down | > `<z>` Scrapes verpasst | <Massnahme> |

<Falls eine Alert-Regel definiert ist: hier kurz beschreiben, wohin sie meldet.>
