![Kæledyr & Foder logo](assets/logo.png)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://hacs.xyz/)
[![CI](https://img.shields.io/github/actions/workflow/status/MRDonnii/kaeledyr_foder/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/MRDonnii/kaeledyr_foder/actions/workflows/ci.yml)
[![GitHub Release](https://img.shields.io/github/v/release/MRDonnii/kaeledyr_foder?include_prereleases&style=for-the-badge)](https://github.com/MRDonnii/kaeledyr_foder/releases)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Integration-18BCF2.svg?style=for-the-badge&logo=home-assistant&logoColor=white)](https://www.home-assistant.io/)

# Kæledyr & Foder

**Kæledyr & Foder** er en 100 % lokal Home Assistant-integration (HACS), der samler fodringsskemaer, foderbeholdning, smart-foderautomater, vandskål, medicin og daglige pasningsopgaver for ét eller flere kæledyr.

---

## Hvad gør den & hvad bruges den til?

I en travl familie opstår spørgsmålet næsten hver dag: *"Har hunden fået aftensmad?"* eller *"Hvor mange dage er der tilbage i fodersækken?"*.

- **Undgå dobbeltfodring og glemte måltider:** Registrér hvert måltid med ét tryk på dashboardet eller automatisk fra en smart-foderautomat, så hele familien straks kan se status.
- **Altid styr på foderlageret:** Trækker automatisk gram pr. måltid fra posens vægt og giver besked i god tid, før du løber tør.
- **Vand, medicin og rutiner samlet ét sted:** Hold styr på vandskift, vitaminer, loppekur og ekstra opgaver — pr. kæledyr.
- **Hvem er den til?** Hunde- og katteejere (og familier med flere kæledyr) der vil gøre den daglige pasning enkel og overskuelig.

## Tilhørende dashboard-kort

Integrationen har sit eget skræddersyede Lovelace-kort i kortpakken **[MRDonnii/ha-smart-home-cards](https://github.com/MRDonnii/ha-smart-home-cards)** (installeres nemt via HACS):

- **Dedikeret kort:** `custom:ha-pet-care-card` — viser live-status, nøgletal og hurtige betjeningsknapper i et gennemført, mobilvenligt design.
---

## Funktioner

- **Foderbeholder & beholdning:** Holder styr på resterende gram, procentniveau, status (`god` / `medium` / `lav` / `kritisk`), estimerede dage tilbage og advarsel ved lav beholdning.
- **Fodringsskema & dagslog:** Konfigurerbare måltider (morgen, middag, aften), overordnet skema-switch, individuelle måltids-switches og "spring over i dag" (nulstilles automatisk ved midnat).
- **Valgfri smart-foderautomat:** Kan kobles på en dagsforbrug-sensor (f.eks. fra Aqara C1 via Zigbee2MQTT), en portionsvægt-entitet og et MQTT `set`-topic til automatisk synkronisering af fodringsplanen.
- **Ernæring & RER-beregning:** Beregner anbefalet dagligt kalorie- og gramindtag ud fra aktuel vægt, målvægt, foderets `kcal/100 g` og mål (`Tabe sig`, `Holde vægten`, `Aktiv`).
- **Valgfri løbetidscyklus-tracker:** Aktiveres kun for kæledyr der har brug for det. Viser aktuel fase (`proøstrus`, `østrus`, `sidste del`, `ikke i løbetid`), dag i cyklus, næste estimerede løbetid og kan oprette begivenheder i en valgfri Home Assistant-kalender.
- **Fuld UI-opsætning:** Config Flow + Options Flow på dansk og engelsk uden behov for YAML-pakker.

---

## Installation via HACS

1. Åbn **HACS** i Home Assistant.
2. Klik på menuen øverst til højre (**⋮**) og vælg **Brugerdefinerede arkiver** (*Custom repositories*).
3. Indsæt URL'en `https://github.com/MRDonnii/kaeledyr_foder` og vælg kategorien **Integration**.
4. Søg efter **Kæledyr & Foder**, klik **Download**, og genstart Home Assistant.
5. Gå til **Indstillinger → Enheder og tjenester → Tilføj integration** og søg efter **Kæledyr & Foder**.

---

## Opsætning

Opsætningsguiden består af 2–3 enkle trin pr. kæledyr:

1. **Kæledyrsprofil & beholder:** Navn, art (`Hund`, `Kat`, `Andet`), valgfri fødselsdag, beholderkapacitet (g), advarselsgrænse (g), dagsration (g), aktuel vægt, målvægt, foderenergi (`kcal/100 g`) og ernæringsmål.
2. **Fodringsskema & foderautomat:** Tidspunkter for morgen, middag og aften (`TT:MM`), portioner pr. måltid, portionsvægt (g), måletolerance samt valgfrie koblinger til smart-foderautomat og tilvalg af løbetidstracker.
3. **Løbetidscyklus (valgfri):** Sidste startdato (`ÅÅÅÅ-MM-DD`), estimeret interval i måneder, varighed i dage og evt. kalender-entitet.

Alle indstillinger kan senere ændres via **Konfigurer** (Options Flow) på integrationen.

---

## Entiteter

Alle entiteter oprettes under enheden for det enkelte kæledyr:

### Sensorer (`sensor`)
| Entitet | Beskrivelse |
| --- | --- |
| `Foderbeholder beholdning` | Resterende foder i gram (`g`) |
| `Foderbeholder procent` | Resterende niveau i procent (`%`) |
| `Foderbeholder status` | `good`, `medium`, `low` eller `critical` |
| `Dage tilbage i beholder` | Estimeret antal dage tilbage ud fra dagsration (`d`) |
| `Fodret i dag` | Samlet registreret mængde i dag (`g`) inkl. måltidsstatus og dagens log i attributter |
| `Fodringer i dag` | Antal registrerede fodringer i dag |
| `Næste fodring` | Næste planlagte fodringstidspunkt (`TT:MM`) med måltid, gram og portioner i attributter |
| `Morgenmåltid status` | Status for morgenmåltid (`pending`, `done`, `missed` eller `skipped`) |
| `Middagsmåltid status` | Status for middagsmåltid (`pending`, `done`, `missed` eller `skipped`) |
| `Aftenmåltid status` | Status for aftenmåltid (`pending`, `done`, `missed` eller `skipped`) |
| `Alder` | Kæledyrets alder i hele måneder beregnet ud fra valgfri fødselsdag |
| `Anbefalet dagsration` | RER-beregnet anbefalet dagsration (`g`) med kcal og afvigelse i attributter |
| `Løbetidsstatus` *(valgfri)* | `unknown`, `inactive`, `proestrus`, `estrus` eller `late` |
| `Dage til næste løbetid` *(valgfri)* | Estimerede dage til næste løbetid (`d`) |

### Binære sensorer (`binary_sensor`)
| Entitet | Beskrivelse |
| --- | --- |
| `Lav foderbeholdning` | `on` når resterende gram er på eller under advarselsgrænsen |
| `Aktiv løbetid` *(valgfri)* | `on` mens kæledyret er inden for den estimerede løbetidsperiode |

### Tal (`number`)
- `Beholderkapacitet` (`g`)
- `Dagsration` (`g`)
- `Portioner pr. måltid`
- `Advarselsgrænse foder` (`g`)
- `Vægt` (`kg`)
- `Målvægt` (`kg`)

### Kontakter (`switch`)
- `Fodringsskema aktivt`
- `Morgenfodring aktiv`, `Middagsfodring aktiv`, `Aftenfodring aktiv`
- `Spring morgen over i dag`, `Spring middag over i dag`, `Spring aften over i dag` *(nulstilles ved midnat)*

### Valg (`select`)
- `Ernæringsmål` (`Tabe sig`, `Holde vægten`, `Aktiv`)
- `Fodertype` (standard: `Standard`, `Puppy`, `Adult`, `Light`, `Senior` — eller egen kommasepareret liste under **Konfigurer**)

### Knapper (`button`)
- `Registrér fodring` — registrerer ét standardmåltid og trækker fra beholderen
- `Fyld beholder op` — fylder beholderen op til fuld kapacitet
- `Start ny løbetid` *(valgfri)* — registrerer løbetidsstart i dag og opretter evt. kalenderbegivenheder

---

## Tjenester (Services)

- **`kaeledyr_foder.log_feeding`**: Registrér en fodring (valgfri `grams`, `meal` og `entry_id`). Når `meal` (`morning`/`midday`/`evening`) angives, sættes måltidsstatus automatisk til `done`.
- **`kaeledyr_foder.set_meal_status`**: Sæt status for et måltid (`meal`: `morning`/`midday`/`evening`, `status`: `pending`/`done`/`missed`/`skipped`, valgfri `entry_id`).
- **`kaeledyr_foder.refill_hopper`**: Fyld beholder op til kapacitet eller tilføj `grams` (valgfri `entry_id`).
- **`kaeledyr_foder.start_heat_cycle`**: Registrér startdato for løbetid (valgfri `start_date` i `ÅÅÅÅ-MM-DD` og `entry_id`).

### Eksempel på automatisering ved lav beholdning

```yaml
automation:
  - alias: "Kæledyr - Besked ved lav foderbeholdning"
    triggers:
      - trigger: state
        entity_id: binary_sensor.max_lav_foderbeholdning
        to: "on"
    actions:
      - action: notify.persistent_notification
        data:
          title: "Lav foderbeholdning"
          message: >-
            Der er kun {{ states('sensor.max_foderbeholder_beholdning') }} g
            ({{ states('sensor.max_foderbeholder_procent') }} %) tilbage i beholderen.
```

---

## Licens

MIT — se [LICENSE](LICENSE).
