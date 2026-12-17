# Abschlussbericht: UI-Redesign „RatUndTat Kommunal“

**Datum:** 2026-12-16  
**Zielgruppe:** Ehrenamtliche Kommunalpolitikerinnen und Kommunalpolitiker (45–75 Jahre, ohne IT-Kenntnisse)  
**Baseline (`Vorher`):** Branch `main`, Commit `acebb4c` (`C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-fraktions-agent`, weiterhin **unberührt**)  
**Integrationsstand (`Nachher`):** Branch `integration/ui-redesign` (`C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-wt-integration`, technischer Code-Stand `fa92ca5` + R5-Dokumentation)  
**Verwandte Dokumente:** `docs/team-status.md`, `docs/ux-audit.md`, `scripts/qa_ui_check.py`

---

## 1. Vorher/Nachher-Messwerte

Die Live-Browser-Messung erfolgte identisch mit `scripts/qa_ui_check.py` (Chromium headless via Playwright, Desktop `1280×800` & Mobil `390×844`) gegen `main` (`acebb4c` auf `http://127.0.0.1:8090`) und `integration/ui-redesign` (`fa92ca5` auf ephemeralem `uvicorn` `http://127.0.0.1:8094`). Zusätzlich wurden `tests_verify.py`, eine vollständige ASGI-Endpunktprüfung sowie statische Struktur- und Syntaxprüfungen ausgeführt.

### 1.1 Gesamtbewertung (12 Acceptance Criteria)

| Kriterium | Vorher (`main` @ `acebb4c`, `:8090`) | Nachher (`integration/ui-redesign` @ `fa92ca5`, `:8094`) | Ergebnis |
| :--- | :--- | :--- | :--- |
| `tasks_a_to_e_passed` (Aufgaben a–e) | `true` (`5/5`) | `true` (`5/5`) | ✅ Gehalten |
| `all_views_visited` (`landing_gate` + 11 Views × 2 Viewports = 24) | `true` (`0` Fehler) | `true` (`0` Fehler) | ✅ Gehalten |
| `zero_console_errors` (`console.error` + `pageerror`) | `true` (`0`) | `true` (`0`) | ✅ Gehalten |
| `zero_mobile_overflow_390px` (`390×844` inkl. Modal & `A+`) | `true` (`0 px`) | `true` (`0 px`) | ✅ Gehalten |
| `zero_desktop_overflow_1280px` (`1280×800`) | `true` (`0 px`) | `true` (`0 px`) | ✅ Gehalten |
| `nav_max_6_items` (Top-Level inkl. `#btnAccountPill`) | `false` (**`7`** = 6 `.group-btn` + Account-Pill) | `true` (**`6`** = 5 `.group-btn` + Account-Pill) | ✅ **Behoben** |
| `body_font_ge_16px` (`body` in Desktop/Mobil/Landing) | `true` (`16 px`) | `true` (`16 px`) | ✅ Gehalten |
| `font_large_390px_ok` (`#btnFontScaleQuick` → `body.font-large`) | `true` (`18 px`, `0 px` Überlauf) | `true` (`18 px`, `0 px` Überlauf) | ✅ Gehalten |
| `secondary_text_ge_14px` (`< 14 px` Text über alle 24 Snapshots) | `false` (**`24/24`** Views betroffen, `310` Proben) | `true` (**`0/24`** Views betroffen, `0` Proben) | ✅ **Behoben** |
| `mobile_touch_targets_ge_44px` (`390×844` Ziele ≥ `44 px`) | `false` (**`12/12`** mobile Views betroffen, `115` Verstöße) | `true` (**`0/12`** mobile Views betroffen, `0` Verstöße) | ✅ **Behoben** |
| `wcag_aa_contrast_ge_4_5` (inkl. kumulativer Opacity) | `false` (`min 2.35:1`, `2` Verstöße in `kalender`) | `true` (`min 5.01:1`, `0` Verstöße) | ✅ **Behoben** |
| `status_not_color_only` (Pills, `.hint-item`, `.cal-dot-*`, `.status-msg`) | `false` (**`28`** Verstöße) | `true` (**`0`** Verstöße) | ✅ **Behoben** |
| **Gesamtergebnis (`--strict` Exit-Code)** | ❌ **FAIL (`exit=1`, `7/12`)** | ✅ **PASS (`exit=0`, `12/12`)** | **12/12 Bestanden** |

### 1.2 Aufgaben a bis e (Workflows, Klickzahlen, Outputs)

| Aufgabe | Messgröße | Vorher (`main` @ `:8090`) | Nachher (`integration/ui-redesign` @ `:8094`) | Bewertung |
| :--- | :--- | :--- | :--- | :--- |
| **a) Ersteinrichtung → Antragsentwurf** (`1280×800`) | `passed` / `clicks_from_overview` / `clicks_from_landing` | `true` / `2` / `4` | `true` / `2` / `4` | ✅ Klickzahl gleich |
| | Sichtbare Eingabefelder / `#quickSetupDetails.open` | `2` / `false` | `2` / `false` | ✅ Unverändert schlank |
| | `ideas_count` / `doc_text_length` / `console_errors` | `5` / `6858` / `0` | `4` / `6085` / `0` | ✅ Valider Entwurf (`[Q`/`[OFFEN]`, kein „deterministisch“) |
| **b) Verwaltungsvorlage → Änderungsantrag** (`1280×800`) | `passed` / `clicks_from_overview` / `clicks_via_nav` | `true` / `2` / `3` | `true` / `2` / `3` | ✅ Klickzahl gleich |
| | Sichtbare Felder / Prüf-Fragen / Finanzen / Änderungsantrag | `3` / `5` / `true` / `2050 B` | `3` / `5` / `true` / `2051 B` | ✅ Vollständig funktional |
| | Prüfhinweis vorhanden / kein Alt-Text „Ideen & Anträge“ | `true` / `false` | `true` / `false` | ✅ Sauber |
| **c) Mobil `390×844`: TOP-Votum & Speichern** (`#ratssaalOverlay`) | `passed` / `clicks_from_overview` / `via_calendar_fallback` | `true` / `3` / `false` | `true` / `3` / `false` | ✅ Direkt ab Startseite |
| | `#weeklyOverviewBody [data-week-ratssaal]` Größe | `86.0 × 44 px` | `99.7 × 44 px` | ✅ Touch-Ziel ≥ `44 px` |
| | Modal-Geometrie (`390 px`), `footOverflowPx`, Buttons `h` | `modalWidth=366`, `footOverflow=0`, 4 Buttons `h=44` | `modalWidth=366`, `footOverflow=0`, 4 Buttons `h=44` | ✅ Kein Überlauf |
| | Persistenz nach Speichern/Wiederöffnen + `Escape` | `persisted=true`, `escape_closes=true` | `persisted=true`, `escape_closes=true` | ✅ `0` Konsolenfehler |
| **d) Antragsfrist prüfen** (`1280×800`) | `passed` / `clicks_from_overview` / `clicks_via_calendar` | `true` / `0` / `1` | `true` / `0` / `1` | ✅ Sofort auf Startseite |
| | Kalender-Fristen (`cal_deadline_pills`) / Fristrechner | `1` / `16.12.2026` | `2` / `16.12.2026` | ✅ Rechner & Kalender OK |
| **e) Amtsübergabe vorbereiten** (`1280×800`) | `passed` / `clicks_from_overview` | `true` / `2` | `true` / `2` | ✅ Klickzahl gleich |
| | `handover.zip` Status & Größe / Technik-Backup eingeklappt | `200` (`37.333 B`) / `true` | `200` (`39.954 B`) / `true` | ✅ Valides PK-ZIP |

### 1.3 View-für-View-Messwerte (Desktop `1280×800` & Mobil `390×844`, 24 Snapshots)

*Legende: `ov` = horizontaler Überlauf in px, `smTxt` = eindeutige `< 14 px`-Elemente, `touch390` = `< 44 px`-Touch-Ziele mobil, `minC` = minimaler WCAG-Kontrast `:1`, `cIss` = Kontrastverstöße, `col` = reine Farbstatus-Verstöße.*

| View | Vorher Desktop (`ov`/`smTxt`/`minC`/`cIss`/`col`) | Nachher Desktop (`ov`/`smTxt`/`minC`/`cIss`/`col`) | Vorher Mobil (`ov`/`smTxt`/`touch390`/`minC`/`cIss`/`col`) | Nachher Mobil (`ov`/`smTxt`/`touch390`/`minC`/`cIss`/`col`) |
| :--- | :--- | :--- | :--- | :--- |
| `landing_gate` | `0 / 4 / 5.97 / 0 / 1` | `0 / 0 / 6.45 / 0 / 0` | `0 / 4 / 5 / 5.97 / 0 / 1` | `0 / 0 / 0 / 6.45 / 0 / 0` |
| `uebersicht` | `0 / 23 / 6.35 / 0 / 2` | `0 / 0 / 6.57 / 0 / 0` | `0 / 23 / 15 / 6.35 / 0 / 2` | `0 / 0 / 0 / 6.57 / 0 / 0` |
| `radar` | `0 / 19 / 6.35 / 0 / 1` | `0 / 0 / 6.57 / 0 / 0` | `0 / 19 / 5 / 6.35 / 0 / 1` | `0 / 0 / 0 / 6.57 / 0 / 0` |
| `antrag` | `0 / 11 / 6.69 / 0 / 1` | `0 / 0 / 7.22 / 0 / 0` | `0 / 11 / 4 / 6.69 / 0 / 1` | `0 / 0 / 0 / 7.22 / 0 / 0` |
| `vorlage` | `0 / 10 / 6.35 / 0 / 1` | `0 / 0 / 6.86 / 0 / 0` | `0 / 10 / 4 / 6.35 / 0 / 1` | `0 / 0 / 0 / 6.86 / 0 / 0` |
| `buerger` | `0 / 8 / 6.69 / 0 / 1` | `0 / 0 / 7.22 / 0 / 0` | `0 / 8 / 2 / 6.69 / 0 / 1` | `0 / 0 / 0 / 7.22 / 0 / 0` |
| `tracker` | `0 / 7 / 6.69 / 0 / 1` | `0 / 0 / 6.57 / 0 / 0` | `0 / 7 / 9 / 6.69 / 0 / 1` | `0 / 0 / 0 / 6.57 / 0 / 0` |
| `kalender` | `0 / 23 / 2.35 / 1 / 2` | `0 / 0 / 5.01 / 0 / 0` | `0 / 23 / 12 / 2.35 / 1 / 2` | `0 / 0 / 0 / 5.01 / 0 / 0` |
| `bibliothek` | `0 / 16 / 6.35 / 0 / 1` | `0 / 0 / 6.57 / 0 / 0` | `0 / 16 / 28 / 6.35 / 0 / 1` | `0 / 0 / 0 / 6.57 / 0 / 0` |
| `kontakte` | `0 / 8 / 6.69 / 0 / 1` | `0 / 0 / 6.57 / 0 / 0` | `0 / 8 / 14 / 6.69 / 0 / 1` | `0 / 0 / 0 / 6.57 / 0 / 0` |
| `profil` | `0 / 16 / 6.35 / 0 / 1` | `0 / 0 / 6.35 / 0 / 0` | `0 / 16 / 12 / 6.35 / 0 / 1` | `0 / 0 / 0 / 6.35 / 0 / 0` |
| `settings` | `0 / 10 / 5.97 / 0 / 1` | `0 / 0 / 6.45 / 0 / 0` | `0 / 10 / 5 / 5.97 / 0 / 1` | `0 / 0 / 0 / 6.45 / 0 / 0` |

**Konkrete Ergonomie-Verbesserungen (Vorher → Nachher):**
- **Navigation (`7` → `6` Top-Level-Ziele):** Vorher `['Übersicht', 'Entwerfen & Prüfen', 'Antragsliste', 'Sitzungen', 'Unterlagen', 'Kontakte', 'Fraktion & Profil']` → Nachher `['Heute', 'Schreiben & Prüfen', 'Unsere Anträge', 'Sitzungen', 'Unterlagen', 'Fraktion & Kontakte']` (`5` `.group-btn` + `#btnAccountPill`, `Skip-Link` `a.skip-link` erhalten).
- **Typografie `< 14 px` (`310` → `0` Proben):** `.badge-subtle` (`11.5 px`), `.law-pill`/`.home-kpi-lbl`/`.count-pill` (`12 px`), `.btn-small` (`12.5 px`), `.subtitle`/`label`/`strong` (`13 px`), `.btn-secondary`/`summary` (`13.5 px`), `.group-btn` (`13.8 px`) sowie Inline-Styles auf `>= 14 px` (`--fs-sm`) angehoben; `body` durchgängig `16 px`, `body.font-large` bei `390 px` = `18 px` bei `0 px` Überlauf.
- **Mobile Touch-Ziele `390×844` (`115` → `0` Verstöße):** `#brandHomeBtn` (`34 px` → `44 px`), `#btnFontScaleQuick` (`41.64 px` → `>= 44 px`), `input`/`select` (`40 px` → `>= 44 px`), `.btn-link` (`28 px` → `>= 44 px`), `.cat-pill` (`28 px` → `>= 44 px`), `summary` (`25.59 px` → `>= 44 px`), `label.checkbox-row` (`41.59 px` → `>= 44 px`), `.cal-pill-session`, `a.cite-pill` sowie `.jurisdiction-card a` / `.sources-audit-list a` (`>= 44 px`).
- **WCAG-AA-Kontrast (`2.35:1` → `5.01:1`, `2` → `0` Verstöße):** `.cal-day-num` bei Vormonats-/Folgemonatstagen (`opacity: 0.45`) und `.group-btn`-Übergänge korrigiert (`transition: none;`).
- **Status ohne nur Farbe (`28` → `0` Verstöße):** `.status-msg` vs. `.status-msg.error` (`24×`), `.hint-item.is-danger` (`2×`) und `.cal-dot-session` vs. `.cal-dot-deadline` (`2×`) mit zusätzlichen Form-/Rahmen-/Text-Markern differenziert.

### 1.4 Backend-, Integrations-, HTTP-200- & R1-Invarianz-Prüfungen

- **`tests_verify.py` (auf `integration/ui-redesign`):** `ALL 72 VERIFICATION & SECURITY CHECKS PASSED SUCCESSFULLY!` (`EXIT_CODE=0`).
- **ASGI HTTP-200-Prüfung (`integration/ui-redesign` @ `fa92ca5`):**
  - Alle `27` parameterlosen `GET`-`APIRoute`s (`/`, `/api/health`, `/api/config`, `/api/saas/status`, `/api/auth/me`, `/api/profile`, `/api/calendar/sessions`, `/api/calendar/export.ics`, `/api/tasks`, `/api/library`, `/api/library/checklist`, `/api/contacts`, `/api/tracker`, `/api/dossiers`, `/api/overview/week`, `/api/radar/config`, `/api/radar/briefings`, `/api/archive/stats`, `/api/levels/overview`, `/api/quicklinks`, `/api/settings`, `/api/storage/stats`, `/api/supabase/schema`, `/api/oparl/resolve`, `/api/info/vorstand-infoblatt.docx`, `/api/backup/handover.zip`, `/api/backup/zip`) sowie `/static/styles.css` (`62.088 B`) und `/static/app.js` (`263.295 B`) lieferten **`HTTP 200`**.
  - Die `2` parameterpflichtigen `GET`-Routen (`/api/detect-state`, `/api/geo/locate`) lieferten erwartungsgemäß `422` ohne Parameter und **`HTTP 200`** mit gültigen Parametern (`?city=Kerpen`, `?lat=50.87&lon=6.69`).
- **R1-Invarianz (`git diff main..integration/ui-redesign`):**
  - DOM-IDs in `app/static/index.html`: `405/405` erhalten (`removed: []`, `added: []`).
  - Workspaces (`.workspace`): `11/11` erhalten.
  - `/api/`-Aufrufe in `app/static/app.js`: `103/103` Stellen erhalten (`removed: []`, `added: []`).
  - Markenname `"RatUndTat"` erhalten (`13` in HTML, `5` in JS); `0` Backend-, DB-, Auth-, NÖ- oder Header-Dateien geändert.
- **Syntax-, Balance- & `docs/`-Bundle-Prüfung:**
  - `HTMLParser` Tag-Stack: `errors: []`, `unclosed: []`; CSS-Klammern: `429`/`429` ausgeglichen; JS lexer-aware Klammer-/Template-Prüfung: `balanced=True` (`remaining stack=[]`); `python -m py_compile scripts/qa_ui_check.py`: Exit `0`.
  - `docs/static/styles.css` (`62.088 B`), `docs/static/app.js` (`263.295 B`), `docs/static/favicon.svg` (`627 B`) und `docs/index.html` (`101.246` Zeichen / `103.655 B` mit CRLF) stimmen 100 % mit `scripts/build_gh_pages.py` überein.

---

## 2. Liste aller geänderten Texte (Alt → Neu)

Alle Änderungen folgen Sprachniveau B1, Sie-Form, aktiver Alltagssprache unter Erhalt aller Kommunalbegriffe (R2) sowie den verbindlichen Navigationsnamen der Option A (D1/D2).

### 2.1 Navigations- & Bereichsumbenennungen (Option A)

| Stelle / Element | Alt | Neu | Hinweis |
| :--- | :--- | :--- | :--- |
| `.group-btn[data-mode="uebersicht"]` (`index.html:118`) | `Übersicht` | `Heute` | Hauptpunkt 1 |
| `.group-btn[data-mode="antrag"]` (`index.html:119`) | `Entwerfen & Prüfen` | `Schreiben & Prüfen` | Hauptpunkt 2 |
| `.group-btn[data-mode="tracker"]` (`index.html:120`) | `Antragsliste` | `Unsere Anträge` | Hauptpunkt 3 |
| `.group-btn[data-mode="kalender"]` (`index.html:121`) | `Sitzungen` | `Sitzungen` | Hauptpunkt 4 (unverändert) |
| `.group-btn[data-nav-group="unterlagen"][data-mode="bibliothek"]` (`index.html:122`) | `Unterlagen` | `Unterlagen` | Hauptpunkt 5 (unverändert) |
| `#btnAccountPill` / `#accountPillLabel` (`index.html:139`, `app.js:1247, 1773`) | `Fraktion & Profil` *(+ separater Topbar-Button `Kontakte`)* | `Fraktion & Kontakte` | Hauptpunkt 6 (`Kontakte` als Sub-Tab integriert) |
| `#mode-uebersicht` / `#mode-radar` Sub-Tabs (`index.html:152–153, 1417–1418`) | *(versteckter Link `Quellen & Zeitplan →` / `Tages-Radar`)* | `Heute` \| `Themen-Radar & Lokalpresse` | Sichtbare `.inline-mode-switch`-Leiste |
| `#mode-antrag` / `#mode-vorlage` / `#mode-buerger` Sub-Tabs (`index.html:354–356, 619–621, 716–718`) | `Eigener Antrag` \| `Verwaltungsvorlage` \| `Bürgerantwort` | `Eigener Antrag` \| `Verwaltungsvorlage` \| `Bürgerantwort` | Unverändert; `aria-label` synchronisiert (`Schreiben & Prüfen`) |
| `#mode-profil` / `#mode-kontakte` / `#mode-settings` Sub-Tabs (`index.html:976–978, 1337–1339, 1543–1545`) | `Fraktionsprofil & Übergabe` \| `Mein Konto, Team & Einstellungen` *(ohne `Kontakte`)* | `Fraktionsprofil & Übergabe` \| `Kontaktbuch` \| `Konto & Einstellungen` | 3er-`.inline-mode-switch` unter Hauptpunkt 6 |
| `#brandHomeBtn` (`index.html:110`) | `title="Zur Arbeitsübersicht"` | `title="Zur Startseite Heute"` | D2-Sync |
| `#btnAccountPill` (`index.html:132`) | `title="Fraktionsprofil, Team & Konto öffnen"` | `title="Fraktionsprofil, Kontakte & Konto öffnen"` | Option-A-Sync |

### 2.2 Alle geänderten UI-Texte in `app/static/index.html`

| Datei & Stelle | Alt | Neu | Kategorie |
| :--- | :--- | :--- | :--- |
| `index.html:31` | `Passend zur Gemeinde- oder Kreisordnung eures Bundeslandes,` | `Passend zur Gemeinde- oder Kreisordnung Ihres Bundeslandes,` | Du/Ihr→Sie |
| `index.html:33` | `<strong>Eigene Fraktions-Umgebung:</strong> Getrennte Bibliothek, Beschluss-Controlling und tägliche Themen-Übersicht für euer Team.` | `<strong>Eigener Fraktionsbereich:</strong> Eigene Unterlagen, laufende Anträge im Blick und tägliche Themen-Übersicht für Ihr Team.` | Nav-Konsistenz / IT→B1 / Du→Sie |
| `index.html:75` | `Dein Name *` | `Ihr Name *` | Du→Sie |
| `index.html:97` | `Fraktions-Umgebung anlegen` | `Fraktionsbereich anlegen` | IT/Jargon→B1 |
| `index.html:110` | `title="Zur Arbeitsübersicht"` | `title="Zur Startseite Heute"` | D2-Sync |
| `index.html:126` | `title="Schriftgröße umschalten (Standard 16 px / Groß 18 px)"` | `title="Schriftgröße umschalten (Normal / Groß)"` | IT→B1 (`px` entfernt) |
| `index.html:158` | `Fraktionsübersicht` (`#homeFactionHeading`) | `Heute in der Fraktion` | D2-Sync |
| `index.html:216` | `Wähle deine Stadt, Gemeinde oder deinen Kreis aus — RatUndTat legt automatisch …` | `Wählen Sie Ihre Stadt, Gemeinde oder Ihren Kreis aus — RatUndTat legt automatisch …` | Du→Sie |
| `index.html:219` | `Deine Kommune oder dein Kreis (tippen zum Filtern)` | `Ihre Kommune oder Ihr Kreis (tippen zum Filtern)` | Du→Sie |
| `index.html:230` | `title="Schlägt anhand deines Standorts die passende Kommune vor"` | `title="Schlägt anhand Ihres Standorts die passende Kommune vor"` | Du→Sie |
| `index.html:250` | `Optional: Internetseite deiner Stadt einlesen oder Muster-Fraktion laden` | `Optional: Internetseite Ihrer Stadt einlesen oder Muster-Fraktion laden` | Du→Sie |
| `index.html:252` | `aria-label="Optionale Internetseite deiner Stadt"` | `aria-label="Optionale Internetseite Ihrer Stadt"` | Du→Sie |
| `index.html:262` | `Eure 6 wichtigsten Unterlagen (PDF-Checkliste)` | `Ihre 6 wichtigsten Unterlagen (PDF-Checkliste)` | Du/Ihr→Sie |
| `index.html:299` | `Fraktions-Assistent (Chat über eure Unterlagen)` | `Fraktions-Assistent (Fragen zu Ihren Unterlagen)` | IT→B1 / Du→Sie |
| `index.html:300` | `Chat leeren` | `Verlauf leeren` | IT→B1 |
| `index.html:307` | `data-chat-prompt="Mach mir daraus 3 kurze Stichpunkte für meine Rede."` | `data-chat-prompt="Erstellen Sie daraus 3 kurze Stichpunkte für meine Rede."` | Du→Sie |
| `index.html:310` | `placeholder="Frag oder schreib über eure Unterlagen, Haushalt &amp; Anträge …"` | `placeholder="Fragen Sie zu Ihren Unterlagen, Haushalt &amp; Anträgen …"` | Du→Sie |
| `index.html:317` | `Quicklinks eurer Kommune` | `Wichtige Links Ihrer Kommune` | IT→B1 / Du→Sie |
| `index.html:322` | `placeholder="Name (z. B. Fraktions-Cloud)" aria-label="Name des Quicklinks"` | `placeholder="Name (z. B. Fraktions-Ablage)" aria-label="Name des Links"` | IT→B1 |
| `index.html:323` | `aria-label="Adresse des Quicklinks"` | `aria-label="Internetadresse des Links"` | IT→B1 |
| `index.html:331` | `Lokalpresse, regionale Meldungen &amp; passende Antragsideen für eure Kommune` | `Lokalpresse, regionale Meldungen &amp; passende Antragsideen für Ihre Kommune` | Du/Ihr→Sie |
| `index.html:340` | `Klicke oben auf „Nachrichten aktualisieren“, um aktuelle Lokal- und Regionalmeldungen auszuwerten und direkt als Antrag aufzugreifen.` | `Klicken Sie oben auf „Nachrichten aktualisieren“, um aktuelle Lokal- und Regionalmeldungen auszuwerten und direkt als Antrag aufzugreifen.` | Du→Sie |
| `index.html:353, 618, 715` | `aria-label="Aufgabe im Bereich Anträge und Vorlagen wählen"` | `aria-label="Aufgabe im Bereich Schreiben &amp; Prüfen wählen"` | D2-Sync |
| `index.html:435` | `PDF auch dauerhaft in unseren <strong>Unterlagen</strong> speichern` | `PDF auch dauerhaft in den <strong>Unterlagen</strong> speichern` | Konsistenz |
| `index.html:442` | `placeholder="https://… (Zeitungsartikel, Stadt-Webseite oder PDF-Link)"` | `placeholder="https://… (Zeitungsartikel, Stadt-Webseite oder PDF-Adresse)"` | B1 |
| `index.html:457` | `aria-label="Suchbegriff in der Bibliothek" placeholder="In unserer Bibliothek &amp; Haushalten suchen …"` | `aria-label="Suchbegriff in den Unterlagen" placeholder="In unseren Unterlagen &amp; Haushalten suchen …"` | Nav-Konsistenz (`Unterlagen`) |
| `index.html:461` | `placeholder="Öffentliche Vorlagen-Übersicht eurer Stadt einlesen …"` | `placeholder="Öffentliche Vorlagen-Übersicht Ihrer Stadt einlesen …"` | Du/Ihr→Sie |
| `index.html:466` | `Haushaltsplan / Satzung (PDF) dauerhaft in Bibliothek legen` | `Haushaltsplan / Satzung (PDF) dauerhaft in Unterlagen speichern` | Nav-Konsistenz (`Unterlagen`) |
| `index.html:485` | `placeholder="Optional: Internetadresse eures Ratsinformationssystems (leer = Vorauswahl großer Städte)"` | `placeholder="Optional: Internetadresse Ihres Ratsinformationssystems (leer = Vorauswahl großer Städte)"` | Du/Ihr→Sie |
| `index.html:541` | `Gib links dein Thema oder Anliegen vor Ort ein. RatUndTat prüft automatisch die Zuständigkeit nach eurer Gemeindeordnung, …` | `Geben Sie links Ihr Thema oder Anliegen vor Ort ein. RatUndTat prüft automatisch die Zuständigkeit nach Ihrer Gemeindeordnung, …` | Du/Ihr→Sie |
| `index.html:570` | `title="Öffnet dein Mailprogramm mit der im Kontaktbuch gespeicherten Ratsbüro-Adresse"` | `title="Öffnet Ihr E-Mail-Programm mit der im Kontaktbuch gespeicherten Ratsbüro-Adresse"` | Du→Sie / B1 |
| `index.html:593, 697` | `→ Zu Laufende Anträge öffnen` | `→ Zu „Unsere Anträge“` | D2-Sync |
| `index.html:600, 704` | `In Laufende Anträge übernehmen` | `In „Unsere Anträge“ übernehmen` | D2-Sync |
| `index.html:628` | `Lade eine Verwaltungsvorlage (PDF) hoch oder füge den Text ein. Das System extrahiert seitengenau Beschlussvorschläge, Euro-Beträge, Fristen, Risiko-Signale, 5 Ausschuss-Rückfragen und einen Änderungsantrag.` | `Laden Sie eine Verwaltungsvorlage (PDF) hoch oder fügen Sie den Text ein. RatUndTat liest seitengenau Beschlussvorschläge, Euro-Beträge, Fristen, Risiko-Signale, 5 Ausschuss-Rückfragen und einen Entwurf für einen Änderungsantrag aus.` | Du→Sie / IT→B1 |
| `index.html:656` | `Gegenlese-Check für Ausschusssitzungen` | `Gegenlese-Hilfe für Ausschusssitzungen` | Anglizismus→B1 |
| `index.html:657` | `Kommune, Bundesland und Fraktionsname werden automatisch aus eurem Profil übernommen. Lade im Formular eine Vorlage hoch oder füge den Text ein.` | `Kommune, Bundesland und Fraktionsname werden automatisch aus Ihrem Profil übernommen. Laden Sie links eine Vorlage hoch oder fügen Sie den Text ein.` | Du/Ihr→Sie |
| `index.html:670` | `Abgleich mit eurem Haushalt, früheren Beschlüssen &amp; eigenen Anträgen` | `Abgleich mit Ihrem Haushalt, früheren Beschlüssen &amp; eigenen Anträgen` | Du/Ihr→Sie |
| `index.html:674` | `Extrahierte Kostenstellen, Beträge &amp; Fristen (seitengenau)` | `Gefundene Kostenstellen, Beträge &amp; Fristen (seitengenau)` | IT→B1 |
| `index.html:722` | `Datenschutz + Bibliothek` | `Datenschutz + Unterlagen` | Nav-Konsistenz (`Unterlagen`) |
| `index.html:725` | `… Die App prüft eure Bibliothek nach passenden Beschlüssen und entwirft eine sachliche Antwort.` *(Satz 1 unverändert)* | `… Die App prüft Ihre Unterlagen nach passenden Beschlüssen und entwirft eine sachliche Antwort.` | Du/Ihr→Sie / `Unterlagen` |
| `index.html:738` | `Schnelle, faktenbasierte Bürgerkommunikation` | `Schnelle, faktenbasierte Bürgerantworten` | B1 |
| `index.html:739` | `Füge im Formular eine Bürgeranfrage ein, um eine DSGVO-bereinigte Antwort mit Verweis auf echte Drucksachen aus eurer Bibliothek zu erstellen.` | `Fügen Sie links eine Bürgeranfrage ein, um eine DSGVO-bereinigte Antwort mit Verweis auf echte Drucksachen aus Ihren Unterlagen zu erstellen.` | Du/Ihr→Sie / `Unterlagen` *(Item #37: „DSGVO-bereinigte Antwort“ quarantänisiert)* |
| `index.html:755` | `Herangezogene Archiv-Drucksachen` | `Herangezogene Drucksachen aus den Unterlagen` | Nav-Konsistenz (`Unterlagen`) |
| `index.html:770` | `Trage Rats- und Ausschusssitzungen ein oder importiere euren Google-/Stadt-Kalender. Anträge kannst du einfach auf die gewünschte Sitzung ziehen — die Antragsfrist wird automatisch berechnet.` | `Tragen Sie Rats- und Ausschusssitzungen ein oder übernehmen Sie Ihren Kalender aus der Stadt oder Google. Anträge können Sie einfach auf die gewünschte Sitzung ziehen — die Antragsfrist wird automatisch berechnet.` | Du→Sie / IT→B1 |
| `index.html:801` | `Ziehe einen Antrag direkt auf eine Sitzung im Kalender — oder wähle die passende Sitzung im Auswahlfeld.` | `Ziehen Sie einen Antrag direkt auf eine Sitzung im Kalender — oder wählen Sie die passende Sitzung im Auswahlfeld.` | Du→Sie |
| `index.html:808` | `… aus dem Ratsportal eurer Stadt oder aus Google Kalender / Outlook.` | `… aus dem Ratsportal Ihrer Stadt oder aus Google Kalender / Outlook.` | Du/Ihr→Sie |
| `index.html:817–818` | `Kalenderdatei (.ics) importieren` · `Aus Google Kalender, Outlook oder dem Ratsportal eurer Stadt` | `Kalenderdatei (.ics) übernehmen` · `Aus Google Kalender, Outlook oder dem Ratsportal Ihrer Stadt` | Du/Ihr→Sie / B1 |
| `index.html:821–822` | `aria-label="iCal-Adresse (.ics)"` · `Oder .ics-Adresse aus Google Kalender / RIS einfügen …` · `Importieren` | `aria-label="Kalender-Adresse (.ics)"` · `Oder .ics-Adresse aus Google Kalender oder dem Ratsportal einfügen …` · `Übernehmen` | IT→B1 |
| `index.html:853` | `Klicke auf einen Tag im Kalender, um ein Datum vorzuwählen` | `Klicken Sie auf einen Tag im Kalender, um ein Datum vorzuwählen` | Du→Sie |
| `index.html:864` | `Laufende Anträge &amp; Wiedervorlagen` | `Unsere Anträge &amp; Wiedervorlagen` | D2-Sync |
| `index.html:880` | `aria-label="Laufende Anträge durchsuchen"` | `aria-label="Unsere Anträge durchsuchen"` | D2-Sync |
| `index.html:953` | `Unter Laufende Anträge speichern` | `In „Unsere Anträge“ speichern` | D2-Sync |
| `index.html:1030, 1037` | `Ratsportal eurer Stadt verbinden` · `… aus dem Ratsportal eurer Stadt laden.` | `Ratsportal Ihrer Stadt verbinden` · `… aus dem Ratsportal Ihrer Stadt laden.` | Du/Ihr→Sie |
| `index.html:1142` | `… automatisch in der Bibliothek hinterlegen` | `… automatisch in den Unterlagen hinterlegen` | Nav-Konsistenz (`Unterlagen`) |
| `index.html:1178` | `Berechnet anhand eurer gespeicherten Antragsfrist …` | `Berechnet anhand Ihrer gespeicherten Antragsfrist …` | Du/Ihr→Sie |
| `index.html:1191–1192` | `Hinterlegte Basisquellen &amp; Regionalzeitungen eures Bundeslandes` · `… beim Speichern eures Profils …` | `Hinterlegte Basisquellen &amp; Regionalzeitungen Ihres Bundeslandes` · `… beim Speichern Ihres Profils …` | Du/Ihr→Sie |
| `index.html:1206` | `Alle Unterlagen eurer Fraktion an einem Ort: …` | `Alle Unterlagen Ihrer Fraktion an einem Ort: …` | Du/Ihr→Sie |
| `index.html:1288` | `PDF(s) in die Unterlagen hochladen (mehrere möglich)` | `PDF-Dateien in die Unterlagen hochladen (mehrere möglich)` | B1 |
| `index.html:1313` | `… als Deckungsquelle in deinen Antrag übernehmen.` | `… als Deckungsquelle in Ihren Antrag übernehmen.` | Du→Sie |
| `index.html:1348` | `Speichere Ratsmitglieder, sachkundige Bürger/innen …` | `Hinterlegen Sie Ratsmitglieder, sachkundige Bürgerinnen und Bürger …` | Du→Sie |
| `index.html:1423` | `Tages-Radar` | `Themen-Radar &amp; Lokalpresse` | D2-Sync |
| `index.html:1427` | `… für eure Kommune, gleicht sie mit eurer Bibliothek und den Haushalten ab …` | `… für Ihre Kommune, gleicht sie mit Ihren Unterlagen und den Haushalten ab …` | Du/Ihr→Sie / `Unterlagen` |
| `index.html:1437` | `Leer = Schwerpunkte aus eurem Profil …` | `Leer = Schwerpunkte aus Ihrem Profil …` | Du/Ihr→Sie |
| `index.html:1446` | `Zeitplan &amp; eigener Zeitungs-Feed (optional)` | `Zeitplan &amp; eigene Nachrichten-Quelle (optional)` | Anglizismus→B1 |
| `index.html:1458–1459` | `Eigener RSS-Feed eurer Lokalzeitung (optional)` · `https://… (z. B. RSS-Adresse der Lokalredaktion)` | `Eigene Nachrichten-Adresse (RSS) Ihrer Lokalzeitung (optional)` · `https://… (z. B. Feed-Adresse der Lokalredaktion)` | IT→B1 / Du/Ihr→Sie |
| `index.html:1469, 1471, 1480` | `Automatische Nachricht an euren Fraktions-Chat …` · `Wähle euren Dienst aus — …` · `… euren Fraktions-Kanal wählen.` | `Automatische Nachricht an Ihren Fraktions-Chat …` · `Wählen Sie Ihren Dienst aus — …` · `… Ihren Fraktions-Kanal wählen.` | Du/Ihr→Sie |
| `index.html:1495, 1499` | `z. B. Adresse eures öffentlichen Ratsportals` · `Link zur Vorlagen-Übersicht eurer Stadt` | `z. B. Adresse Ihres öffentlichen Ratsportals` · `Link zur Vorlagen-Übersicht Ihrer Stadt` | Du/Ihr→Sie |
| `index.html:1525` | `… Klicke auf „Tages-Übersicht jetzt erstellen“, um aktuelle Meldungen aus eurer Region auszuwerten.` | `… Klicken Sie auf „Tages-Übersicht jetzt erstellen“, um aktuelle Meldungen aus Ihrer Region auszuwerten.` | Du/Ihr→Sie |
| `index.html:1551, 1558, 1606` | `Konto &amp; Fraktions-Umgebung` · `Du nutzt RatUndTat gerade im kostenlosen <strong>Gast-Modus</strong>. Lege eine eigene Fraktions-Umgebung an oder tritt mit einem Einladungscode deiner Fraktion bei.` · `Mitglieder in dieser Fraktions-Umgebung:` | `Konto &amp; Fraktionsbereich` · `Sie nutzen RatUndTat gerade im kostenlosen <strong>Gast-Modus</strong>. Legen Sie einen eigenen Fraktionsbereich an oder treten Sie mit einem Einladungscode Ihrer Fraktion bei.` · `Mitglieder in diesem Fraktionsbereich:` | Du→Sie / B1 |
| `index.html:1629–1630` | `Standard (16 px)` · `Groß &amp; besser lesbar (18 px)` | `Normal` · `Groß &amp; besser lesbar` | IT→B1 (`px` entfernt) |
| `index.html:1640` | `Hochgeladene PDFs aus „Entwerfen &amp; Prüfen“ standardmäßig auch in unseren Unterlagen speichern` | `Hochgeladene PDFs aus „Schreiben &amp; Prüfen“ standardmäßig auch in unseren Unterlagen speichern` | D2-Sync |
| `index.html:1716` | `Speicher jetzt aufräumen &amp; komprimieren` | `Speicherplatz jetzt aufräumen` | IT→B1 |

### 2.3 Alle geänderten UI-Texte in `app/static/app.js`

| Datei & Stelle | Alt | Neu | Kategorie |
| :--- | :--- | :--- | :--- |
| `app.js:114` | `(falls eure Stadt ein offenes Ratsportal anbietet).` | `(falls Ihre Stadt ein offenes Ratsportal anbietet).` | Du/Ihr→Sie |
| `app.js:367–368` | `url: "Web-Quelle"`, `oparl: "OParl-RIS"` | `url: "Internetseite"`, `oparl: "Ratsportal"` | IT→B1 |
| `app.js:461–462` | `Unter Laufende Anträge merken` · `In Bibliothek ablegen` | `In „Unsere Anträge“ merken` · `In Unterlagen ablegen` | D2-Sync / `Unterlagen` |
| `app.js:486` | `Unter Laufende Anträge ✓` | `In „Unsere Anträge“ ✓` | D2-Sync |
| `app.js:508, 2622` | `In Bibliothek ✓` | `In Unterlagen ✓` | Nav-Konsistenz (`Unterlagen`) |
| `app.js:562` | `Extrahierte Belegstelle:` | `Gefundene Textstelle:` | IT→B1 |
| `app.js:815, 822` | `Lade Beispiel-Ratsarchiv für ${city} …` · `Beispiel-Archiv geladen.` | `Lade Beispieldaten für ${city} …` · `Beispieldaten geladen.` | IT/Altname→B1 |
| `app.js:852` | `Keine Treffer im lokalen Archiv für ${escapeHtml(city)}. Lade z. B. ein PDF oder klicke „Beispiel-Archiv laden“.` | `Keine Treffer in den Unterlagen für ${escapeHtml(city)}. Laden Sie z. B. ein PDF hoch oder klicken Sie auf „Beispieldaten laden“.` | Du→Sie / IT→B1 |
| `app.js:882, 896` | `Indiziere PDF „${file.name}“ seitenweise ins Archiv für ${city} …` · `Archiv-Indizierung fehlgeschlagen.` | `Lese PDF „${file.name}“ seitenweise in die Unterlagen für ${city} ein …` · `Speichern in den Unterlagen fehlgeschlagen.` | IT→B1 |
| `app.js:921, 947` | `Extrahiere PDF „${file.name}“ seitengenau …` · `" & in der Bibliothek gespeichert"` | `Lese PDF „${file.name}“ seitengenau ein …` · `" & in den Unterlagen gespeichert"` | IT→B1 / `Unterlagen` |
| `app.js:979, 987, 991` | `Lade und extrahiere Web-Quelle …` · `URL konnte nicht geladen werden.` · `Web-Quelle „${data.title}“ erfolgreich eingebunden.` | `Lade Internetseite und lese Text aus …` · `Internetadresse konnte nicht geladen werden.` · `Internet-Quelle „${data.title}“ erfolgreich eingebunden.` | IT→B1 |
| `app.js:1003, 1011` | `Frage OParl-Schnittstelle ab …` · `OParl-Abfrage abgeschlossen.` | `Frage öffentliches Ratsportal ab …` · `Abfrage des Ratsportals abgeschlossen.` | IT→B1 (`OParl`) |
| `app.js:1047` | `Bitte Titel und Textauszug für die manuelle Quelle angeben.` | `Bitte Titel und Textauszug für die eigene Quelle angeben.` | B1 |
| `app.js:1263, 1267, 1303` | `Fraktions-Umgebung: …` · `Deine Rolle:` · `Du` | `Fraktionsbereich: …` · `Ihre Rolle:` · `Sie` | Du→Sie / B1 |
| `app.js:1413` | `Bitte gib dein aktuelles Passwort und ein neues Passwort mit mindestens 6 Zeichen an.` | `Bitte geben Sie Ihr aktuelles Passwort und ein neues Passwort mit mindestens 6 Zeichen an.` | Du→Sie |
| `app.js:1458, 2968, 3532, 4443` | `Verbindung zum Server fehlgeschlagen.` | `Keine Verbindung zum Dienst.` | IT→B1 (`Server`) |
| `app.js:1516` | `Kein Eintrag in der Vorauswahl – du kannst „…“ einfach direkt übernehmen.` | `Kein Eintrag in der Vorauswahl – Sie können „…“ einfach direkt übernehmen.` | Du→Sie |
| `app.js:1589, 1606, 1612, 1639, 1645` | `… wähle deine Kommune (oder deinen Kreis) einfach direkt in der Liste (oben) aus.` | `… wählen Sie Ihre Kommune (oder Ihren Kreis) direkt (oben) in der Liste aus.` | Du→Sie |
| `app.js:1659` | `Richte Bibliothek ein …` | `Richte Unterlagen ein …` | Nav-Konsistenz (`Unterlagen`) |
| `app.js:1724, 1736, 1752, 1762` | `… euren Fraktions-Kanal …` · `In eurem Automatisierungsdienst …` · `Sende Test-Nachricht an euren Fraktions-Chat …` · `… Bitte prüfe die Empfangs-Adresse und versuche es erneut.` | `… Ihren Fraktions-Kanal …` · `In Ihrem Automatisierungsdienst …` · `Sende Test-Nachricht an Ihren Fraktions-Chat …` · `… Bitte prüfen Sie die Empfangs-Adresse und versuchen Sie es erneut.` | Du/Ihr→Sie |
| `app.js:1802` | `Fraktions-Umgebung anlegen` | `Fraktionsbereich anlegen` | B1 |
| `app.js:1845, 1856, 1862, 1870, 1884, 1890` | `Melde an …` · `Anmeldung nicht möglich. Bitte prüfe E-Mail und Passwort.` · `Verbindung zum Server fehlgeschlagen. Bitte prüfe, ob RatUndTat läuft, und versuche es erneut.` · `Lege Konto an …` · `Registrierung nicht möglich. Bitte prüfe deine Angaben.` | `Anmeldung läuft …` · `Anmeldung nicht möglich. Bitte prüfen Sie E-Mail-Adresse und Passwort.` · `Keine Verbindung zum Dienst. Bitte prüfen Sie, ob RatUndTat gestartet ist, und versuchen Sie es erneut.` · `Konto wird angelegt …` · `Anmeldung konnte nicht angelegt werden. Bitte prüfen Sie Ihre Angaben.` | Du→Sie / IT→B1 |
| `app.js:1980` | `Passend in eurer Bibliothek:` | `Passend in Ihren Unterlagen:` | Du/Ihr→Sie / `Unterlagen` |
| `app.js:2008` | `Fällige Wiedervorlagen im Laufende Anträge (N)` | `Fällige Wiedervorlagen in „Unsere Anträge“ (N)` | D2-Sync + Grammatikfix |
| `app.js:2017` | `Eure laufenden Schwerpunktthemen` | `Ihre laufenden Schwerpunktthemen` | Du/Ihr→Sie |
| `app.js:2037` | `Als Antrag in „Ideen &amp; Anträge“ öffnen →` | `Als Antrag in „Schreiben &amp; Prüfen“ öffnen →` | D2-Sync |
| `app.js:2133` | `Frühere Briefings (N)` | `Frühere Übersichten (N)` | Anglizismus→B1 |
| `app.js:2163, 2169, 2172` | `Tages-Radar-Zeitplan, Feeds & Webhook gespeichert.` · `Bitte zuerst ein Tages-Briefing erzeugen.` · `Sende Tages-Briefing an Webhook …` | `Zeitplan & Nachrichten-Einstellungen gespeichert.` · `Bitte zuerst eine Tages-Übersicht erstellen.` · `Sende Tages-Übersicht an Fraktions-Chat …` | IT→B1 |
| `app.js:2193–2194, 2220` | `… und gleicht Bibliothek ab …` · `… aus Bibliothek & Schwerpunkten …` · `Verbindung zum Server fehlgeschlagen. Bitte versuche es erneut.` | `… und gleiche mit den Unterlagen ab …` · `… aus Unterlagen & Schwerpunkten …` · `Keine Verbindung zum Dienst. Bitte versuchen Sie es erneut.` | IT→B1 / Du→Sie / `Unterlagen` |
| `app.js:2364` | `… Lade links einen Haushaltsplan als PDF hoch oder wähle ein anderes Stichwort.` | `… Laden Sie links einen Haushaltsplan als PDF hoch oder wählen Sie ein anderes Stichwort.` | Du→Sie |
| `app.js:2418` | `… Lade links ein PDF hoch oder füge einen Link hinzu.` | `… Laden Sie links ein PDF hoch oder fügen Sie einen Link hinzu.` | Du→Sie |
| `app.js:2434` | `${Math.round((it.chars || 0) / 1000)}k Zeichen` | `ca. ${Math.round((it.chars || 0) / 1000)} Tsd. Zeichen` | IT→B1 |
| `app.js:2454` | `Verknüpfte Dokumente in eurer Wissensdatenbank (N)` | `Verknüpfte Dokumente in Ihren Unterlagen (N)` | IT→B1 / Du→Sie |
| `app.js:2508, 2628` | `Dokument aus der Bibliothek löschen?` · `Entwurf konnte nicht in der Bibliothek gespeichert werden.` | `Dokument aus den Unterlagen löschen?` · `Entwurf konnte nicht in den Unterlagen gespeichert werden.` | Nav-Konsistenz (`Unterlagen`) |
| `app.js:2641` | `Bibliothek: ${s.library_db_kb} KB` | `Unterlagen: ${s.library_db_kb} KB` | Nav-Konsistenz (`Unterlagen`) |
| `app.js:2677` | `Optimiere Datenbank …` | `Speicher wird aufgeräumt …` | IT→B1 |
| `app.js:2767–2768, 2772` | `Unter „Laufende Anträge“ gespeichert …` · `Bitte versuche es noch einmal.` | `In „Unsere Anträge“ gespeichert …` · `Bitte versuchen Sie es noch einmal.` | D2-Sync / Du→Sie |
| `app.js:2989, 3009, 3028` | `… oder lege im Laufende Anträge …` · `Lege oben eine Sitzung an…` · `Lege deinen nächsten … an oder importiere … aus Google Kalender / eurem Ratsportal.` | `… oder legen Sie unter „Unsere Anträge“ …` · `Legen Sie oben eine Sitzung an…` · `Legen Sie Ihren nächsten … an oder übernehmen Sie … aus Google Kalender oder Ihrem Ratsportal.` | D2-Sync / Du→Sie |
| `app.js:3277, 3452, 3497, 3546, 3566` | `Bitte füge zuerst …` · `… ändere die Felder und klicke auf …` · `Bitte gib mindestens …` · `Importiere Termine aus …` · `Bitte füge zuerst eine .ics-Kalenderadresse ein.` | `Bitte fügen Sie zuerst …` · `… ändern Sie die Felder und klicken Sie auf …` · `Bitte geben Sie mindestens …` · `Übernehme Termine aus …` · `Bitte fügen Sie zuerst eine Kalender-Adresse (.ics) ein.` | Du→Sie / IT→B1 |
| `app.js:3658, 3662, 3710, 3720, 3836, 3893, 3931, 3962, 3966` | `Klicke oben … übernimm einen Entwurf direkt aus „Anträge & Vorlagen“.` · `… zu deiner Suche …` · `Presse / Social-Post` · `Dein Name …` · `… aus den laufenden Anträgen löschen?` · `Presse & Social-Post` · `Bitte gib zuerst einen Titel …` · `Vorgang im Laufende Anträge gespeichert.` · `Verbindung zum Server fehlgeschlagen. Bitte versuche es erneut.` | `Klicken Sie oben … übernehmen Sie einen Entwurf direkt aus „Schreiben & Prüfen“.` · `… zu Ihrer Suche …` · `Presse & Kurzmeldung` · `Ihr Name …` · `… aus „Unsere Anträge“ löschen?` · `Presse & Kurzmeldung` · `Bitte geben Sie zuerst einen Titel …` · `Vorgang in „Unsere Anträge“ gespeichert.` · `Keine Verbindung zum Dienst. Bitte versuchen Sie es erneut.` | D2-Sync / Du→Sie / IT→B1 |
| `app.js:4015, 4101` | `Im Haushalts-Navigator öffnen` · `Upload fehlgeschlagen.` | `Im Bereich Haushalt öffnen` · `Hochladen fehlgeschlagen.` | D2-Sync (`Bereich Haushalt`) / Anglizismus→B1 |
| `app.js:4116` | `Klicke oben auf „Nachrichten aktualisieren“, … für eure Kommune auszuwerten.` | `Klicken Sie oben auf „Nachrichten aktualisieren“, … für Ihre Kommune auszuwerten.` | Du/Ihr→Sie |
| `app.js:4227` *(4224 auf main)* | `${ps.faction_name} · Übersicht` | `${ps.faction_name} · Heute` | D2-Sync |
| `app.js:4354, 4434` | `Lade „${file.name}“ in die Wissensdatenbank …` · `… in der Bibliothek hinterlegt.` | `Lade „${file.name}“ in die Unterlagen …` · `… in den Unterlagen hinterlegt.` | IT→B1 / `Unterlagen` |
| `app.js:4455, 4463` | `Lese RIS-Vorlagenliste (${url}) aus …` · `RIS-Sync fehlgeschlagen.` | `Lese öffentliche Vorlagenliste (${url}) aus …` · `Abruf aus dem Ratsportal fehlgeschlagen.` | IT→B1 |
| `app.js:4638` | `Hinterlege euren Haushaltsplan unter „Unterlagen“…` | `Hinterlegen Sie Ihren Haushaltsplan unter „Unterlagen“…` | Du/Ihr→Sie |
| `app.js:4716` | `Noch keine passenden Drucksachen im lokalen FTS5-Archiv für ${escapeHtml(m.city)}.` | `Noch keine passenden Drucksachen in den Unterlagen für ${escapeHtml(m.city)} gefunden.` | IT→B1 (`FTS5`) |
| `app.js:4870–4915` (`TUTORIAL_STEPS`) | 4 Schritte in Du-/Ihr-Form mit `Bibliothek`, `Ideen & Anträge`, `Tages-Radar`, `Fraktion & Konto`, `Laufende Anträge`, `Drag & Drop` | Vollständig in Sie-Form, B1-Alltagsdeutsch, synchron mit Option A (`Heute`, `Schreiben & Prüfen`, `Unsere Anträge`, `Sitzungen`, `Unterlagen`, `Fraktion & Kontakte`, `Themen-Radar & Lokalpresse`), `Drag & Drop` → `mit der Maus auf den passenden Sitzungstag ziehen` | D2-Sync / Du→Sie / IT→B1 |
| `app.js:5066, 5111, 5146` | `Bitte gib zuerst …` · `Bitte prüfe Ort und Thema und versuche es noch einmal.` · `Dein letzter Arbeitsstand …` | `Bitte geben Sie zuerst …` · `Bitte prüfen Sie Ort und Thema und versuchen Sie es noch einmal.` · `Ihr letzter Arbeitsstand …` | Du→Sie |
| `app.js:5227, 5231, 5334` | `Speichere links eure Ratsmitglieder, sachkundigen Bürger/innen …` · `… zu deiner Suche …` · `Bitte gib einen Namen …` | `Hinterlegen Sie links Ihre Ratsmitglieder, sachkundigen Bürgerinnen und Bürger …` · `… zu Ihrer Suche …` · `Bitte geben Sie einen Namen …` | Du/Ihr→Sie |
| `app.js:5395` | `Öffne „Tagesordnung (TOPs)“ an der Sitzung und lies die Einladung per Text/PDF ein.` | `Öffnen Sie „Tagesordnung (TOPs)“ an der Sitzung und lesen Sie die Einladung als Text oder PDF ein.` | Du→Sie |
| `app.js:5533` | `Für „${city}“ ist kein öffentlicher OParl-Endpunkt im Verzeichnis bekannt — eigene Adresse oder PDF-/Link-Import jederzeit nutzbar.` | `Für „${city}“ ist keine öffentliche Ratsportal-Adresse im Verzeichnis bekannt — eigene Adresse oder PDF-/Link-Einlesen jederzeit nutzbar.` | IT→B1 (`OParl-Endpunkt`) |
| `app.js:5637` | `Noch keine Quicklinks hinterlegt.` | `Noch keine eigenen Links hinterlegt.` | IT→B1 |
| `app.js:5703` | `Noch keine offenen Fraktions-Aufgaben — trage oben schnell kleine To-Dos aus der Fraktionssitzung ein.` | `Noch keine offenen Fraktions-Aufgaben — tragen Sie oben schnell Aufgaben aus der Fraktionssitzung ein.` | Du→Sie / Anglizismus (`To-Dos`) |

---

## 3. Bewusst nicht gemacht (inkl. Quarantäne rechtlicher Texte per R2)

### 3.1 Quarantäne rechtlicher & Compliance-relevanter Texte (`NUR VORSCHLAG — NICHT EINSETZEN OHNE FREIGABE`)

Gemäß **R2** (`ORIGINAL_REQUEST.md`) und **D5** (`WAVE1_SYNTHESIS.md`) wurden **keine** rechtlich relevanten Aussagen (KI-Hinweise, Vertraulichkeit/NÖ-Schutz, Datenspeicherung, „vor Einreichung prüfen“, DSGVO-Schwärzung, Impressum/AVV) geändert oder neu eingesetzt. Alle folgenden Einträge blieben **wortgetreu unverändert** auf `integration/ui-redesign` und stehen ausschließlich als Vorschlag zur Freigabe durch Product Owner / Rechtsprüfung:

1. **`index.html:28` (Startseite / Quellenverlässlichkeit):** `„… verweist auf eure eigenen Quellen, Gesetze oder Haushaltsseiten — fehlende Zahlen werden transparent markiert statt erfunden.“` (*Vorschlag:* `eure` → `Ihre` nach Freigabe).
2. **`index.html:36–38`, `index.html:1751–1755`, `app.js:4984–5010` (`LEGAL_DOCS`):** `Impressum`, `Datenschutz (DSGVO)`, `AVV-Hinweis für kommunale Fraktionen (Art. 28 DSGVO)` inkl. Platzhaltern `deine-domain.de` / `deine vollständigen Betreiberangaben`, sowie Aussagen zu `Automatische Schwärzung`, `Kein Training auf Fraktionsdaten`, `Nicht-öffentliche Vorlagen (NÖ)` und `Row-Level Security pro Fraktion` (*Vorschlag:* juristische Finalisierung + Sie-Form bei Live-Schaltung).
3. **`index.html:415`:** Quellen-/Halluzinations-Hinweis (`[Q1]`, `[Q2]`, `[OFFEN]`).
4. **`index.html:525`:** Prüfhinweis `(vor Einreichung prüfen)` bei Gemeinde-/Kreisordnung & Förderprogrammen.
5. **`index.html:584` & `index.html:690`:** `Hinweis: Entwurf — bitte Zahlen, Haushaltskonten und Fristen vor der Einreichung im Ratsbüro prüfen.`
6. **`index.html:607` & `app.js:521`:** `Quellenverzeichnis & offene Prüfaufträge` · `Offene Prüfpunkte vor Einreichung im Ratsbüro (N)`.
7. **`index.html:725` (Satz 1) & `#mode-buerger` Prüfhinweis-Vorschlag:** Satz 1 (`Namen, Adressen, E-Mails und Telefonnummern werden automatisch geschwärzt.`) blieb unverändert. Der in `text_inventory.md` vorgeschlagene neue Prüfhinweis über `#citizenReplyViewer` (`Hinweis: Entwurf — bitte vor dem Versand prüfen, ob alle persönlichen Daten entfernt wurden und alle Sachangaben stimmen.`) wurde **nicht** eingesetzt.
8. **`index.html:739` (Item #37 aus `text_inventory.md`):** `"DSGVO-bereinigte Antwort"` bewusst **nicht** in `"datenschutzgeprüfte Antwort"` geändert (W1-Review Finding 3: würde über reine Schwärzung hinausgehende Rechtsprüfung suggerieren).
9. **`app.js:412, 1080–1081, 4702`:** `DSGVO-Schutz aktiv …`, `DSGVO-Bereinigung durchgeführt …`, `DSGVO-Check: Keine E-Mail-Adressen…`, `DSGVO geschwärzt: N Angabe(n)`.
10. **`app.js:4676` (Item #88 aus `text_inventory.md`):** `"DSGVO-Prüfung & Archivabgleich …"` bewusst **nicht** in `"Datenschutz-Prüfung & Abgleich mit Unterlagen …"` geändert.
11. **`index.html:988` & `index.html:1647–1668`:** Aussagen zur lokalen vs. Cloud-Datenspeicherung (`sicher auf diesem Rechner gespeichert`, `Wenn eure ganze Fraktion gemeinsam über das Internet arbeiten soll, kann eure IT-Betreuung hier eine geschützte Cloud-Datenbank verbinden.`, `Lokal auf diesem Rechner (Standard)`).
12. **`index.html:1151–1155`:** `Datenschutz, NÖ-Schutz & Vorstands-Infoblatt` (`NÖ-Schutz technisch aktiv`, `§ 30 GO`, `niemals an externe Cloud-KI gesendet`, `Lade hier … für eure nächste Fraktionssitzung`).
13. **`index.html:1677–1711` & `app.js:2653–2666`:** KI-Anbieter-Auswahl (`wird nicht gespeichert`, `Eingebaute Vorlagen (alles bleibt lokal)`, `Mandanten-Speicher: Lokal (SQLite)`, `Pflicht-Login`).
14. **`app.js:152, 166`:** `Berührt rote Linie: … – vor Einreichung intern klären` & `Haushaltssicherung`-Hinweis.
15. **`app.js:418–420, 2427, 4543–4545`:** `Nicht-öffentlicher Hinweis erkannt … Cloud-KI gesperrt`, `Nicht-öffentlich (NÖ)` (`Für sachkundige Bürger/innen gesperrt`), `NÖ-Schutz aktiv`, `Datenverarbeitung: Nur lokal ausgewertet`.
16. **`scripts/build_gh_pages.py:22–24` (statisches Demo-Banner):** `Interaktive Browser-Demo · Alle Änderungen bleiben lokal in deinem Browser. Für echte PDF-Haushaltspläne, Team-Sync & EU-KI läuft RatUndTat auf einem deutschen Server.` — Build-Skript (`0 B` Diff) und Demo-Banner bewusst unverändert gelassen (*Vorschlag:* `in Ihrem Browser`, `Team-Abgleich`).

### 3.2 Bewusst zurückgestellte Code-Fixes & Kosmetik (R1 / D6)

- **`app.js:5833` (`state.activeDoc` vs. `state.activeDocTab`):** Vorbestehender Bug auf `main` im `btnEmailDraft`-Handler; gemäß R1/D6 nicht geändert, damit keine Funktionslogik außerhalb Navigation/Text/CSS verändert wird.
- **`app.js:789–801`:** Vorbestehender doppelter `if (el("quickSetupDetails"))`-Block im `cityInput`-Listener (2-Space-Einrückung, funktional harmlos).
- **`index.html:766` & `app.js:3485`:** Bereichsüberschrift/Fehlermeldung `Sitzungskalender` belassen (klarer Kommunalbegriff neben Nav-Label `Sitzungen`).
- **3 strukturelle Inline-Grids in `index.html`:** `#landingGate .source-tabs` (`grid-template-columns:1fr 1fr 1fr;`), `.task-quick-add` (`grid-template-columns:1fr 130px 125px auto;`, mobil `@media (max-width: 720px)` bereits `1fr !important`) und `#mode-tracker` (`grid-template-columns:1fr;`) bewusst belassen, um bestehende Desktop-Layouts exakt beizubehalten.

### 3.3 Architektur-, Backend- & Git-Grenzen (R1 / R4)

- **Kein Eingriff in Backend, DB, Auth, NÖ-Schutz oder Security-Header:** Keine Python-Module in `app/` geändert (auch backendseitige Meldungen in z. B. `app/ris_indexer.py:741, 812` und `app/storage.py:1737` blieben unberührt).
- **Keine Features entfernt oder hinzugefügt; kein Framework/Build-Tool:** Reines Vanilla HTML/CSS/JS; alle `405` HTML-IDs, `11` `.workspace`-Container und `103` `/api/`-Aufrufe unverändert.
- **Kein Merge nach `main`:** `main` in `kommunal-fraktions-agent` blieb durchgehend bei `acebb4c`.

---

## 4. Offene Risiken & Hinweise

1. **Abwesende Legacy-Prüfskripte (`scripts/js_balance.py` & `scripts/audit_workflows.py`):**  
   Beide in `ORIGINAL_REQUEST.md` genannten Skripte existieren weder auf `main` (`acebb4c`) noch in der Git-Historie (`scripts/` enthält nur `build_gh_pages.py` und das neu erstellte `qa_ui_check.py`). Zudem ist `node` auf diesem Host nicht im `PATH` installiert.  
   *Kompensation / Verifizierter Ersatz:* `tests_verify.py` (`72/72` PASS), `python -m py_compile scripts/qa_ui_check.py`, Python `HTMLParser` + CSS-Klammerprüfung (`429/429`) + lexer-aware JS-Klammer-/Template-Prüfung (`balanced=True`) sowie der vollständige Live-Playwright-Lauf `scripts/qa_ui_check.py --strict` (`12/12` PASS, `0` Konsolen-/Laufzeitfehler über alle 24 Snapshots und Aufgaben a–e).
2. **Vorbestehende JS-Befunde (`app.js:5833` & `app.js:5587`):**  
   - `app.js:5833` (`state.activeDoc` statt `state.activeDocTab`): Beim Klick auf „Per E-Mail“ im nicht-editierbaren Vorschaumodus fällt die E-Mail-Vorlage auf den generischen Standardtext zurück. Empfohlenes separates Bugfix-Ticket nach Merge.  
   - `app.js:5587` (`getLlmConfig`): `sendMemoryChatMessage` prüft `typeof getLlmConfig === "function" ? getLlmConfig() : null`. Da `getLlmConfig` in `app.js` nicht definiert ist, greift der `typeof`-Schutz ohne Laufzeitfehler und sendet `llm_config: null` (der Chat nutzt dadurch die Server-/Standard-Konfiguration statt individueller Admin-Felder).
3. **Ausstehende PO-/Rechtsfreigabe für Kategorie (b) & Demo-Banner:**  
   Vor einer Übernahme der in Abschnitt 3.1 dokumentierten Vorschläge (inkl. `LEGAL_DOCS` `deine-domain.de`, `#mode-buerger`-Prüfhinweis, #37/#88 und `scripts/build_gh_pages.py:22`) ist eine ausdrückliche Freigabe erforderlich.
4. **Statisches GitHub-Pages-Bundle (`docs/` & `docs/static/demo-mock.js`):**  
   `docs/` wurde per `python scripts/build_gh_pages.py` neu gebaut und über Byte-Vergleich mit `app/static/` (`styles.css` `62.088 B`, `app.js` `263.295 B`, `favicon.svg` `627 B`, `docs/index.html` `101.246` Zeichen) verifiziert. Ein separater Live-Playwright-Durchlauf direkt gegen das statische GitHub-Pages-Bundle (`docs/static/demo-mock.js`) erfolgte nicht; zudem enthält `demo-mock.js` noch einzelne Demo-Antworten in Du-Form (z. B. `Du kannst direkt nachfragen`), da `demo-mock.js` Teil der Demo-Mock-Schicht außerhalb `app/static/` ist.
