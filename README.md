# 🌌 Astronomikalender Danmark

En abonnérbar iCalendar-kalender med:

- 🌕 fuldmåner og traditionelle månedsnavne
- ☄️ de vigtigste årlige meteorregn
- ☀️ jævndøgn og solhverv
- ✨ sæsonens stjernehimmel, Mælkevejen, nordlys, lysende natskyer og zodiakallys

Kalenderen er lavet til Danmark og bruger tidszonen `Europe/Copenhagen`.

## Udgiv på GitHub

1. Opret et nyt offentligt repository, fx `astronomikalender`.
2. Upload alle filer fra dette projekt til repositoryets `main`-branch.
3. Gå til **Settings → Pages**.
4. Vælg **Deploy from a branch**, branch `main` og mappen `/docs`.
5. Gem. Din side bliver:

   `https://DIT-BRUGERNAVN.github.io/astronomikalender/`

Kalenderens abonnementsadresse bliver:

`https://DIT-BRUGERNAVN.github.io/astronomikalender/astronomikalender.ics`

## Abonnér

### Apple Kalender

**Arkiv → Nyt kalenderabonnement**, indsæt `.ics`-adressen og vælg automatisk opdatering.

### Google Kalender

Åbn Google Kalender på en computer. Ved **Andre kalendere** vælges **Fra webadresse**, og `.ics`-adressen indsættes.

### Outlook

Vælg **Tilføj kalender → Abonnér fra internettet**, og indsæt `.ics`-adressen.

> Importér ikke filen som en engangsfil, hvis du ønsker automatiske opdateringer. Brug webadressen som abonnement.

## Automatisk opdatering

GitHub Actions-workflowet genererer kalenderen på ny hver 1. december og medtager seks kalenderår. Det kan også køres manuelt under **Actions → Opdater astronomikalender → Run workflow**.

## Generér lokalt

```bash
python generate_calendar.py --start-year 2026 --years 6
```

Resultatet skrives til `docs/astronomikalender.ics`.

## Datagrundlag og præcision

Fuldmåner, jævndøgn og solhverv beregnes med Meeus-baserede astronomiske approksimationer. Meteorregnenes datoer er planlægningsdatoer for tilbagevendende årlige maksima; den præcise top og observationskvalitet varierer med år, måneskin og vejr. Kalenderteksten anbefaler derfor at kontrollere årets aktuelle IMO Meteor Shower Calendar tæt på datoen.

## Tilpasning

Redigér `METEOR_SHOWERS`, `SEASONAL_EVENTS` og `FULL_MOON_NAMES` i `generate_calendar.py`, og kør derefter generatoren igen.

## Licens

MIT.
