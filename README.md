<p align="center">
  <img src="assets/banner.svg" alt="Kæledyr &amp; Foder — Home Assistant HACS-integration" width="100%">
</p>

# Kæledyr & Foder (`kaeledyr_foder`)

En komplet, 100 % lokal **Home Assistant HACS-integration** til styring af foderbeholder, fodringsskemaer, smart-foderautomat, kalorie- og rationsberegning samt valgfri løbetidscyklus-tracker.

Integrationen understøtter **ét eller flere kæledyr** (én konfiguration pr. kæledyr), hvor hvert kæledyr får sin egen enhed og sit eget sæt entiteter.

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

### Knapper (`button`)
- `Registrér fodring` — registrerer ét standardmåltid og trækker fra beholderen
- `Fyld beholder op` — fylder beholderen op til fuld kapacitet
- `Start ny løbetid` *(valgfri)* — registrerer løbetidsstart i dag og opretter evt. kalenderbegivenheder

---

## Tjenester (Services)

- **`kaeledyr_foder.log_feeding`**: Registrér en fodring (valgfri `grams`, `meal` og `entry_id`).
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
