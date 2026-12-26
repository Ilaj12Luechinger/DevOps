## Analyse Rolling Update

Beim Rolling Update ist es wichtig, dass die Readiness Probe auf den `ready` Endpunkt eine positive Antwort zurückgibt. Wenn der Endpuckt keine positive Antwort gibt, ist davon auszugehen, dass der Aufruf fehlschlagen wird. Mit der Readiness Probe können wir sicher stellen, dass die Datenbank vorhanden ist und der Aufruf nicht deswegen fehlschalgen würde.

Desweiteren wird mittels dem Konfigurationsfeld `maxUnavailable` gesagt, wie viele Pods zu einer Zeit nicht erreichbar sein dürfen. Bei uns ist die Einstellung auf 0 gesetzt. Gemeinsam mit dem `maxSurge` von grösser oder gleich 1 kann erreicht werden, dass immer die gewünschte Anzahl an Pods am laufen sind. `maxSurge` sagt wie viele Pods mehr erzeugt werden dürfen, als Replicas angegeben. 

Zusätzlich muss noch eine PreStop Hook eingebaut werden. Die Hook sichert ab, dass der abstellende Pod keine Requests mehr empfängt während dem runterfahren, welche anschliessen wieder zu Fehler führen würden.

Mit diesen drei Schritten kann sichergestellt werden, dass immer die gewünschte Anzahl an Pods verfügbar sind.