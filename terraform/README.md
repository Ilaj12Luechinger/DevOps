# NGINX mit Terraform

## Voraussetzungen
Docker läuft (prüfen mit `docker info`) und Terraform >= 1.5.0 ist installiert. Dies ist mit `terraform version` möglich

## Verwendung
Alle Befehle im müssen im Ordner `terraform/` ausgeführt werden:

Zuerst
```bash
terraform init
```

Für die Initialisierung von Terraform und das Herunterladen der Provider.

Anschliessen kann mit 

```bash
terraform plan
```

angezeigt werden, welche Änderungen/Erstellungen/Löschungen Terraform machen würden.

Mit 
```bash
terraform apply
```
Können die Änderungen gemacht werden. Dazu muss mit yes bestätigt werden, dass die Änderungen vorgenommen werden sollen.

Nach `apply` ist NGINX unter http://localhost:8080 und http://localhost:8081 erreichbar.

Schlussendlich, kann alles wieder gelöscht werden in dem man `terraform destroy` aufruft und mit yes bestätigt.

```bash
terraform destroy
```