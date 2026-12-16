# Mitarbeit im Projekt

Diese Regeln gelten für dieses Repository. Sie werden im Abschlussprojekt
bewertet (Kriterium „Git und Arbeitsweise"). Das Projekt ist eine Einzelarbeit –
die Regeln sind trotzdem verbindlich: Sie sind die Disziplin, die im Team später
selbstverständlich sein muss.

## Branching-Strategie: GitHub Flow

`main` ist **immer deploybar**. Direkt auf `main` wird **nie** gepusht – `main`
ist per Branch Protection Rule geschützt.

1. Für jede Aufgabe einen kurzlebigen Branch von `main` abzweigen.
2. Committen, pushen, einen **Pull Request** öffnen.
3. Die eigene Änderung im PR **selbst prüfen** (Checkliste unten) und das
   Ergebnis in der PR-Beschreibung festhalten.
4. CI muss **grün** sein (Lint, Test, Coverage-Gate, Build).
5. Danach in `main` mergen und den Branch löschen.

```bash
git switch -c feature/add-ready-endpoint
# ... arbeiten, committen ...
git push -u origin feature/add-ready-endpoint
# Pull Request auf GitHub öffnen, Beschreibung und Selbstprüfung ausfüllen
```

### Branch-Namen

Muster: `<typ>/<kurzbeschreibung>` in Englisch, Kleinbuchstaben, Bindestriche.

| Typ | Zweck | Beispiel |
|---|---|---|
| `feature/` | neue Funktion | `feature/add-ready-endpoint` |
| `fix/` | Fehlerbehebung | `fix/health-500-on-startup` |
| `chore/` | Wartung, Werkzeuge | `chore/bump-ruff` |
| `docs/` | Dokumentation | `docs/add-deployment-runbook` |

## Commit-Konventionen

**Conventional Commits**, in Englisch, Imperativ, ohne Punkt am Ende:

```
<typ>(<optionaler bereich>): <kurze aussage>

<optionaler rumpf: warum, nicht was>
```

Erlaubte Typen: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`.

```
feat(api): add /ready endpoint that checks the database
fix(docker): run container as non-root user
ci: add coverage gate at 80 percent
```

Kleine, thematisch geschlossene Commits sind besser als ein Sammelcommit.

## Selbstprüfung im Pull Request

Im Team ersetzt ein Review diesen Schritt; allein übernehmen Sie ihn selbst.
Lesen Sie den eigenen Diff **auf GitHub** noch einmal durch – die andere
Darstellung deckt erstaunlich viel auf. Jede PR-Beschreibung beantwortet:

- **Was** ändert dieser PR, und **warum**?
- Läuft die CI grün (Lint, Test, Coverage-Gate, Build)?
- Sind Tests für die Änderung vorhanden?
- Ist die Änderung dokumentiert, falls nötig (README, Runbook, ADR)?
- Bleibt etwas bewusst offen? Dann hier benennen.

Vorlage für die PR-Beschreibung:

```markdown
## Was
<eine Zeile>

## Warum
<zwei bis drei Sätze>

## Selbstprüfung
- [ ] CI grün
- [ ] Tests ergänzt oder bewusst nicht nötig (Begründung)
- [ ] Dokumentation angepasst oder nicht betroffen
```

- Keine `--force`-Pushes auf `main`. Auf eigenen Feature-Branches ist ein
  Rebase vor dem Merge erlaubt.
- Nach dem Merge den Branch löschen.

## Vor jedem Commit lokal prüfen

```bash
ruff check . && ruff format --check .
pytest --cov=app --cov-report=term-missing
```

Das erspart rote Pipelines und Nacharbeit im Pull Request.
