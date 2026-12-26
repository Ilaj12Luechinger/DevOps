# Monitoring

## Übersicht
| Applikation | URL | Prüfung / Anmeldung |
| --- | --- | --- |
| Budet | http://localhost:8000 | Bibliotheksoberfläche |
| Prometheus Targets | http://localhost:9090/targets | Der Job `shelfops` muss nach dem ersten Scrape UP anzeigen. |
| Prometheus Alerts | http://localhost:9090/alerts | Alarmregeln und deren Zustände anzeigen |
| Grafana | http://localhost:3000 | Benutzer `admin`, Passwort aus `.env`|

## Aussetzen

Im Root Verzeichnis
`docker compose -f docker-compose.observability.yaml up -d --build`

Überprüfung, ob alle korrekt gestartet ist mittels
`docker compose -f docker-compose.observability.yml ps`

Falls die Webapplikation nicht startet, muss überprüft werden ob im `docker-compose.observability.yaml` alle Services im selben Netzwerk sind.

Anschliessend können alle Services können heruntergefahren werden mit dem Befehl:
`docker compose -f docker-compose.observability.yml down`


## Was wird erhoben?

Die Anwendung stellt unter `/metrics` Metriken im Prometheus-Format bereit
(u. a. `budget_info`, HTTP-Request-Zähler und -Dauer aus dem
`prometheus-flask-exporter`).

| Metrik | Typ | Bedeutung |
|---|---|---|
| `flask_http_request_total` | Counter | Anzahl HTTP-Requests nach Status/Methode |
| `flask_http_request_duration_seconds` | Histogram | Antwortdauer |
| `budget_info` | Gauge | Version und Metadaten |
| `process_cpu_seconds_total` | Histogramm | CPU Auslastung |

## Prometheus

- Scrape-Ziel: `htt:8000/metrics`
- Scrape-Intervall: `15s`
- **Kontrolle:** `Status → Targets` zeigt das Ziel als **UP**.

Due aktuelle Prometheus Konfiguration liegt unter: `monitoring/prometheus/prometheus.yml`

## Grafana-Dashboard „Budget Overview"

Das Dashboard-JSON liegt versioniert unter `monitoring/grafana/dashboards/budget-overview.json>` und lässt sich
in Grafana importieren.

| Panel | Zeigt | Quelle |
|---|---|---|
| Request-Rate | Requests pro Sekunde | `rate(flask_http_request_total[5m])` |
| Fehlerrate | Anteil 5xx-Antworten | `sum(rate(flask_http_request_total{status=~"5.."}[5m])) / sum(rate(flask_http_request_total[5m]))` |
| Latenz (p95) | 95-Perzentil der Antwortdauer | `histogram_quantile(0.95, sum by (le) (rate(flask_http_request_duration_seconds_bucket[5m])))` |
| Version (budget_info) | Zeigt die deployte Version an | `budget_info` |
| CPU-Auslastung (Kerne) | Zeigt wie starkt die CPU ausgelastet sind | `rate(process_cpu_seconds_total[5m]) and on (job, instance) budget_info` |

## Schwellwerte und Aufmerksamkeit


#### Version (budget_info)

|Wert|Beschreibung|
|-|-|
|Metrik|Version (budget_info)|
|PromQL-Ausdruck|budget_info|
|Frage|Welche Version der Applikation läuft?|
|Normalbereich|Es gibt keinen Normalbereich. Stand 26.12.2026, ist die Version 1.0.0 Standard, jedoch mit jedem Major Release ändert sich die Hauptversion um 1|
|Eingriffsschwelle|Kein Schwelle, Eingriff nur notwendig, wenn eine falsche Version deployt ist.|

#### p95-Latenz (s)


|Wert|Beschreibung|
|-|-|
|Metrik|p95-Latenz (s)|
|PromQL-Ausdruck|histogram_quantile(0.95, sum by (le) (rate(flask_http_request_duration_seconds_bucket[5m])))|
|Frage|In welcher Zeit wurden in den letzten 5 Minuten 95 Prozent der Flask HTTP Requests verarbeitet|
|Normalbereich|5-50ms|
|Eingriffsschwelle|500ms, da es sich zum grossteil um sehr simple Abfragen handelt, sollten 95% der Aufrufe nicht länger als 500ms dauern.|

#### Request-Rate (req/s)
|Wert|Beschreibung|
|-|-|
|Metrik|Request-Rate (req/s)|
|PromQL-Ausdruck|sum(rate(flask_http_request_total[5m]))|
|Frage|Wie viele Requests in der Sekunde wurden in den letzten 5 Minuten durschschnitt auf den Server abgesetzt?|
|Normalbereich|4 Requests pro Sekunde für 10 Aktive Users|
|Eingriffsschwelle|Bei über einem Request pro Sekunde pro aktiven User muss eingegriffen werden, da es nicht möglich ist so viele Requests zu machen mit der Applikatikon|

#### Fehlerrate 5xx (Anteil)
|Wert|Beschreibung|
|-|-|
|Metrik|Fehlerrate 5xx (Anteil)|
|PromQL-Ausdruck|sum(rate(flask_http_request_total{status=~"5.."}[5m])) / sum(rate(flask_http_request_total[5m]))|
|Frage|Wie viel Prozent der Request sind Server Fehler (500 Range)|
|Normalbereich|0-1 Prozent der Aufrufe haben Server Fehler|
|Eingriffsschwelle|Wenn über 5 Prozenz der Aufrufe in Fehler laufen, muss etwas mit der Applikation kaputt sein, entsprechend muss gehandelt werden.|

#### CPU-Auslastung (Kerne)
|Wert|Beschreibung|
|-|-|
|Metrik|Fehlerrate 5xx (Anteil)|
|PromQL-Ausdruck|rate(process_cpu_seconds_total[5m]) and on (job, instance) budget_info|
|Frage|Wie stark ist die CPU ausgelastet?|
|Normalbereich|0-60 Prozent an CPU Auslastung|
|Eingriffsschwelle|Höhere als 80 prozentige Auslastung der Server für mehr als 5 Minuten, da hier die CPU nahezu ausgelastet ist.|


Wann sollte jemand hinschauen?

| Signal | Schwelle | Reaktion |
|---|---|---|
| Fehlerrate | `> 5 %` über `5 Minuten` | Siehe Runbook unten |
| Latenz p95 | `> 500 ms` über `5 Minuten` | Siehe Runbook unten |
| Target down | > `1 Minute` wurden die Scapes verpasst | Siehe Runbook unten |
| High CPU Usage | `> 0.8` Auslastung über `5 Minuten` | Siehe Runbook unten |


## Service Level Offerings
#### SLO 1: Fehlerrate (Verfügbarkeit)
SLI: Anzahl der gemessenen Requests ohne 5xx Antwort.
Metrik:
```PromQL
1 - (
  (sum(rate(flask_http_request_total{status=~"5.."}[30d])) or vector(0))
  / sum(rate(flask_http_request_total[30d]))
)
```
SLO: Über 30 Tage werden mindestens 99.5 Prozenz aller Abfragen ohne 5xx Response zurückgeliefert.
Begründung: Mit 99.5 Prozent sind allfällige Wartungen und Fehlerbehebungen möglich.

#### SLO 2: Latenz
SLI: 95 Prozent der Request dauern maximal 500 ms
Metrik:
```PromQL
sum(rate(flask_http_request_duration_seconds_bucket{le="0.5"}[30d]))
/ sum(rate(flask_http_request_duration_seconds_count[30d]))
```
SLO: Über 30 Tage werden 95 Prozent der Anfragen in unter 500ms beantwortet.
Begründung: Mit einer Abfragegeschwindigkeit von 500ms kann die Applikation flüssig benutzt werden. Dabei können Ausreissen oder komplexere Abfragen in den anderen 5 Prozent abgedeckt werden.


## Eigenes Alerting

Es gibt eine Alerting für hohe CPU-Auslastung.
```yaml
      - alert: HighCpuUsage
        expr: rate(process_cpu_seconds_total{job="budget"}[1m]) > 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage on Budget"
          description: "{{ $labels.instance }} has used {{ $value | humanizePercentage }} of one CPU core (threshold 80%)."
```
Wenn die CPU für die letzten fünf Minuten, in jeder Minute eine höhere CPU-Auslastung hatte als 80% wird der Alert gefeuert.


### Runbooks
#### BudgetDown (critical)
Bedeutung: Prometheus kann die App seit mehr als 1 Minute nicht scrapen.
1.  Prüfen, ob der App-Prozess bzw. Container läuft, und die letzten Logs lesen.
2.  Den Endpunkt /metrics der App vom Prometheus-Host oder -Container aus aufrufen.
3.  Auf der Seite „Targets“ in Prometheus den Scrape-Fehler für den Job budget lesen.
Behebung: Die App neu starten, falls sie abgestürzt ist. War ein Deployment die Ursache, ein Rollback durchführen. Läuft die App, Netzwerk, Port und Scrape-Konfiguration prüfen.

#### HighErrorRate (warning)
Bedeutung: Seit 5 Minuten liefern mehr als 5 % der Requests einen 5xx-Status.
1.  Die fehlerhaften Statuscodes ermitteln: sum by (status) (rate(flask_http_request_total{status=~"5.."}[5m]))
2.  In den App-Logs nach Exceptions und betroffenen Endpunkten suchen.
3.  Letzte Deployments, Konfigurationsänderungen und Abhängigkeiten wie die Datenbank prüfen.
Behebung: Die fehlerverursachende Änderung zurückrollen oder die ausgefallene Abhängigkeit wiederherstellen.

#### HighLatencyP95 (warning)
Bedeutung: Die geschätzte Request-Dauer im 95. Perzentil liegt seit 5 Minuten über 1 s.
1.  Mit der Request-Rate und der CPU-Auslastung im Dashboard „Budget Overview“ vergleichen.
2.  In den Logs nach langsamen Endpunkten oder Timeouts suchen.
3.  Die Antwortzeit der Datenbank und anderer Abhängigkeiten prüfen.
Behebung: Ein langsames Release zurückrollen, die langsame Abhängigkeit reparieren oder bei hoher Last die Kapazität erhöhen.

#### HighCpuUsage (warning)
Bedeutung: Die App nutzt seit 5 Minuten mehr als 80 % eines CPU-Kerns.
1.  Die Request-Rate auf eine Lastspitze prüfen.
2.  Anhand der p95-Latenz prüfen, ob Nutzer betroffen sind.
3.  Ist der Traffic normal, in den Logs nach einem kürzlichen Deployment, einer Endlosschleife oder einem rechenintensiven Request suchen.
Behebung: Das fehlerhafte Release zurückrollen, unerwünschten Traffic begrenzen oder zusätzliche App-Instanzen starten. Ein Neustart ist nur eine vorübergehende Massnahme, vorher die Logs sichern.

#### Eskalation
Ist ein Alert nach 15 Minuten Analyse noch aktiv, den App-Verantwortlichen Ilaj Lüchinger informieren: Startzeit, Ursache und ergriffene Massnahmen festhalten.

## Trivy Scans Auswertung

#### CVE-2026-109518 (APT)
|Metrik|Wert|
|-|-|
|CVE-ID|CVE-2026-109518|
|Betroffenes Paket|apt|
|Severity|HIGH|
|Aktuelle Version|3.0.3|
|Fixed Version|3.0.4|

Kontext Bewertung:
Die ATP Vulnerability kann in der Budget Applikation nicht direkt ausgenutzt werden, da im Build keine APT Calls gemacht werden. Zudem hat der Benutzer appuser grundsätzlich keine Rechte um Pakete zu installieren.

Empfehlung:
Hier handelt es sich trotzdem um eine potenzielle Sichereheitslücke. Der Aufwand für die Behebung wird eher als gering eingeschätzt. Trotzdem sollte die Vulnerability bei der nächsten Auslieferung behoben werden.

####  CVE-2026-107494
|Metrik|Wert|
|-|-|
|CVE-ID|CVE-2026-107494|
|Betroffenes Paket|openssl|
|Severity|HIGH|
|Aktuelle Version|3.5.7-1~deb13u3|
|Fixed Version|3.5.10-1~deb13u1|

Kontext Bewertung:
Die OpenSSL Schwachstelle auszunutzten ist bei der Budget Applikation nicht möglich. Da die Applikation keine QUIC nutzt, ist die Schwachstelle nicht ausnutzbar. Wenn sie ausgenutzt wird, kann sie jedoch mit einen Out-Of-Memory grossen Schaden verursachen.

Empfehlung:
Auch bei diese Vulnerability muss nicht umgehend gehandelt werden. Der Aufwand um die Sicherheitslücke zu schliessen ist jedoch klein, deshalb soll sie bei der nächsten Auslieferung mitgeliefert werden.


####  CVE-2026-136270
|Metrik|Wert|
|-|-|
|CVE-ID|CVE-2026-136270|
|Betroffenes Paket|libc-bin|
|Severity|HIGH|
|Aktuelle Version|2.41-12+deb13u4|
|Fixed Version|2.41-12+deb13u6|

Kontext Bewertung:
Bei dieser Priviledge Escalation Vulnerability kann gefährlich sein. Jedoch wird auf dem Kubernetes Deployment bereits untersagt mit dem Feld `allowPrivilegeEscalation: false` und dem entfernen von allen Capabilities mittels `capabilities: drop: - ALL`. 

Empfehlung:
Durch die unterdrücken im Kubernetes Deployment ist auch hier kein direkter Handelsbedarf. Die Vulnerability soll jedoch bei nächsten Rebuild behoben werden.