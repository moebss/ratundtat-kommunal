# UX-Audit: RatUndTat Kommunal

**Prüfdatum:** 16.12.2026  
**Prüfumgebung:** Lokale Live-App (`http://127.0.0.1:8090/`), getestet im Browser bei **Desktop `1280×800 px`** und **Mobil `390×844 px`** sowie Code-/CSS-Analyse von `app/static/index.html`, `app/static/app.js` und `app/static/styles.css`.  
**Zielgruppe:** Ehrenamtliche und teilzeitbeschäftigte Fraktionsgeschäftsführer, Fraktionsvorsitzende, Ratsmitglieder und sachkundige Bürger (45–75 Jahre, gemischte Digitalkompetenz).  
**Umfang:** Reines Audit ohne Code-Änderungen.

---

## 1. Fazit & die 3 größten Hebel

RatUndTat Kommunal bildet den kommunalpolitischen Alltag fachlich außergewöhnlich stark ab, und sämtliche 16 geprüften Farbkombinationen im neuen Warm-Paper/Navy-Design erfüllen **WCAG AA (`5,01:1` bis `17,46:1`)**. Im praktischen Einsatz der Zielgruppe (45–75 Jahre, Handy in der Sitzung, geringe Fehlertoleranz) bremsen jedoch **drei konkrete Fehler und ergonomische Hürden** den Alltag: Im mobilen „Im Ratssaal“-Spickzettel (`390 px`) ragt die Fußzeile um `203 px` über den Bildschirm hinaus, gespeicherte Abstimmungsergebnisse aktualisieren sich auf der Übersicht nicht sichtbar (fehlende Rückmeldung + veralteter Zustand), und zentrale Touch-Ziele (`28–42 px`) sowie Schriftgrößen (`12,5–15 px`) bleiben unter den Anforderungen älterer Nutzer bei einhändiger Bedienung. Zusätzlich trüben ein JavaScript-Fehler beim Registrierungs-Tab (`app.js:912`), fehlende „Vor Einreichung prüfen“-Hinweise bei Verwaltungsvorlagen sowie verbleibende Fach-/Technikbegriffe (z. B. `deterministisch`, `Technisches Datenbank-Backup`, KI-Zugangsschlüssel im Antragsformular) das Vertrauen.

**Die 3 größten Hebel (hohe Wirkung, kleiner Aufwand):**
1. **Mobilen Sitzungsmodus (`#ratssaalOverlay`) reparieren & absichern:** Umbruch der Modal-Fußzeile (`flex-wrap: wrap`), sofortige Aktualisierung der Übersicht + sichtbare Speicherbestätigung nach dem Speichern, `Escape`-Schließen und Touch-Ziele ≥ `44 px` im Sitzungsmodus.
2. **Alltags-Ergonomie für 45–75 Jährige anheben:** Standard-Schriftgröße auf `16 px` (Hilfstexte ≥ `14 px`), konsistente Touch-Ziele ≥ `44 px` mobil für Primäraktionen und klare Trennung von Alltags- und Admin-/Technik-Funktionen (KI-Anbieter & technisches Backup aus den Alltagsansichten entfernen).
3. **Vertrauen & Orientierung schärfen:** JavaScript-Fehler beim Registrierungs-Tab (`app.js:907-914`) beheben, doppelte Anmeldung in den Einstellungen entfernen, expliziten Hinweis „Vor Einreichung prüfen“ + NÖ-/KI-Herkunftsstatus bei Vorlagen ergänzen und Menüpunkte eindeutig trennen.

---

## 2. Priorisierte Befunde (max. 12)

*Schweregrad: 0 kein Problem · 1 kosmetisch · 2 stört · 3 erschwert Aufgabe / fehlerträchtig · 4 Aufgabe scheitert / Risiko*

| ID | Fundstelle | Fakt | Wirkung | Schweregrad | Konfidenz | Lösungsvorschlag | Aufwand |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| **UX-01** | `app/static/styles.css:1972-1979`, `index.html:1735-1741` (gemessen bei `390×844`) | `.tutorial-modal-foot` nutzt `display: flex` ohne `flex-wrap: wrap`. Bei `390 px` erstreckt sich die Fußzeile bis `x=558,08 px` (**`203,41 px` Überlauf** aus der `334,67 px`-Karte). | `An Fraktion mailen` wird abgeschnitten, `Drucken` und `Schließen` liegen komplett außerhalb des Bildschirms — in der Sitzung am Handy nicht bedienbar. | **4** | gemessen | `.tutorial-modal-foot { flex-wrap: wrap; gap: 8px; }` und mobil (`<= 560 px`) gestapelte volle Breite für Primär-Button + 2er-Reihe für Sekundär-Buttons. | **S** |
| **UX-02** | `app/static/app.js:5454-5473` (gemessen bei `390×844`) | `btnRatssaalSaveResults` speichert per `PATCH /api/calendar/sessions/{id}`, ruft danach aber nur `refreshCalendarView()` auf — **nicht** `refreshWeeklyOverview()` — und zeigt keinen Bestätigungshinweis. | Wer im Ratssaal über `Übersicht → Im Ratssaal →` speichert und erneut öffnet, sieht das Ergebnis wieder auf „Ergebnis festhalten …“ zurückgesetzt. *Annahme, im Nutzertest zu prüfen:* Nutzer glauben an Datenverlust und speichern doppelt oder brechen ab. | **3** | gemessen | Nach erfolgreichem `PATCH` auch `await refreshWeeklyOverview()` ausführen und einen sichtbaren Bestätigungs-Banner/Toast („Abstimmungsergebnisse gespeichert“) für 4 Sek. einblenden. | **S** |
| **UX-03** | `app/static/app.js:907-914` (gemessen auf `#landingGate`) | `document.querySelectorAll(".stab")` bindet an alle `.stab`-Buttons, auch `#tabGateLogin`/`#tabGateRegister` ohne `data-stab`. Klick auf `#tabGateRegister` wirft `Uncaught TypeError: Cannot read properties of null (reading 'classList')` an Zeile 912. | Unbehandelte Laufzeit-Ausnahme beim Wechseln auf „Neue Fraktion“ und Entfernen der `.active`-Markierung anderer `.stab`-Komponenten. | **3** | gemessen | Selektor auf `document.querySelectorAll(".stab[data-stab]")` eingrenzen (gilt nur für Quellen-Tabs in `#mode-antrag`). | **S** |
| **UX-04** | `app/static/styles.css:2350-2410`, `index.html:109-131` (gemessen bei `390×844`) | Zentrale mobile Klickziele liegen unter `44 px`: `#btnOpenTutorial` (`28×31 px`), `Im Ratssaal →` (`28×86 px`), Modal-Sekundärbuttons (`32 px`), `#btnAccountPill` (`37,3 px`), Topbar-Nav-Buttons (`42 px`), Footer-Links (`28 px`). | Bei einhändiger Bedienung am Handy unter Zeitdruck und schlechtem Licht im Ratssaal drohen Fehltipps. *Annahme, im Nutzertest zu prüfen:* Nutzer 55+ verfehlen `28 px`-Buttons häufig. | **3** | gemessen | Mobil (`@media (max-width: 720px)`): `min-height: 44px` für `.group-btn`, `.profile-pill-btn`, `#btnOpenTutorial`, `[data-week-ratssaal]` und Modal-Buttons; `min-height: 36px` für Desktop-Links. | **S** |
| **UX-05** | `app/static/index.html:610-690`, `app/static/app.js` (gemessen in Aufgabe b) | Nach `Vorlage prüfen` erscheint nur das Badge `Lokal (seiten- & quellenbasiert)`; es fehlen ein klarer Hinweis **„Entwurf vor Einreichung rechtlich & sachlich prüfen“** sowie eine sichtbare NÖ-Statusanzeige (ob NÖ erkannt wurde oder nicht). Im Leerzustand (`index.html:654`) steht zudem veraltet `„aus ‚Ideen & Anträge‘“`. | Da Änderungsanträge rechtliche/politische Wirkung haben, fehlt an der kritischsten Stelle die explizite Prüf-Erinnerung und Transparenz, ob Daten lokal geblieben sind. | **3** | gemessen | Direkt über dem Änderungsantrag einen ruhigen Prüfhinweis („Entwurf — Zahlen, Produktkonten & Fristen vor Einreichung prüfen“) sowie eine klare Daten-Badge („Lokal verarbeitet · Keine Cloud-KI“ bzw. „EU-KI aktiv“) ergänzen; veralteten Hinweistext korrigieren. | **S** |
| **UX-06** | `app/static/styles.css:45-57` (gemessen bei `1280×800`) | Basisschriftgröße `body` ist `15 px`, `.helper-text` `13 px`, `.stab` und `.btn-link` `12,5 px`. Die Option `body.font-large` (`17 px`) liegt erst tief in `Mein Konto, Team & Einstellungen`. | Für Zielgruppe 45–75 Jahre (oft abends am Laptop oder im dunklen Ratssaal) sind `12,5–13 px` für Hilfetexte und Buttons anstrengend lesbar. *Annahme, im Nutzertest zu prüfen:* Viele Nutzer finden den Schriftgrößen-Schalter in den Einstellungen nicht. | **2** | gemessen | Basis `body` auf `16 px`, `.helper-text` / `.btn-link` / `.stab` auf mindestens `14 px` anheben; optionalen Schnellschalter `A / A+` direkt in der Hilfe oder im Profil-Menü anbieten. | **S** |
| **UX-07** | `app/static/index.html:109-116` (gelesen & im Live-Test geprüft) | Zwei direkte Nachbar-Menüpunkte heißen **„Anträge & Vorlagen“** und **„Laufende Anträge“**; zusätzlich zeigt das Antragsformular im Unter-Tab teils noch „Bibliothek“ bzw. „Ideen & Anträge“ in Meldungen. | Hohe Verwechslungsgefahr beim Suchen eines bereits gespeicherten Antrags vs. Schreiben eines neuen Antrags. *Annahme, im Nutzertest zu prüfen:* Erstnutzer klicken falsch und suchen ihre Liste unter „Anträge & Vorlagen“. | **2** | gelesen | Eindeutige Verb-/Zweck-Benennung entlang des Arbeitsablaufs: **„Neu erstellen“** (oder **„Schreiben & Prüfen“** → **„Entwerfen & Prüfen“**) vs. **„Unsere Anträge“** (oder **„Antragsliste“**). | **S** |
| **UX-08** | `app/static/index.html:495-525` & `1145-1155` (gelesen) | Technik-/Admin-Elemente stehen in Alltagsbereichen: (a) KI-Anbieter, Sprachmodell, Zugangsschlüssel & Server-Adresse (`#llmProvider`, `#llmApiKey`, `#llmBaseUrl`) stecken in `#mode-antrag` (`Weitere Einstellungen`); (b) `Technisches Datenbank-Backup (.zip)` steht direkt neben `Lesbares Übergabe-Paket (.zip)` in `#mode-profil`. | Ehrenamtliche ohne IT-Kenntnisse stolpern über „Zugangsschlüssel“, „Server-Adresse“ und „Datenbank-Backup“ und fürchten, etwas falsch zu konfigurieren. | **2** | gelesen | KI-Anbieter/API-Key komplett aus `#mode-antrag` in den Admin-Bereich (`Mein Konto → Technik`) verschieben; `Technisches Datenbank-Backup` in ein eingeklapptes `<details>` („Für IT-Betreuung“) unter dem Übergabe-Paket auslagern. | **M** |
| **UX-09** | `app/static/index.html:56-85` & `1525-1585` (gemessen in Aufgabe e) | (a) Im Gast-Modus dupliziert `#mode-settings` die Anmeldung/Registrierung (`Zur Anmeldung / Fraktion anlegen` + darunter noch ein zweites Formular `Oder direkt hier anmelden / registrieren`). (b) Auf `#landingGate` mischt der Tab `Neue Fraktion` das Gründen einer neuen Fraktion mit dem Beitritt via `Einladungscode`. | Doppelte Wege und vermischte Konzepte („Neue Fraktion gründen“ vs. „Bestehender Fraktion beitreten“) erzeugen Unsicherheit beim Onboarding. | **2** | gemessen | Zweites Inline-Login-Formular in `#mode-settings` entfernen (ein klarer Button zur Startseite genügt); auf `#landingGate` den Beitritt per Einladungscode klar als eigene kleine Option („Ich habe einen Einladungscode“) trennen. | **S** |
| **UX-10** | `app/static/app.js` / `app/agent_pipeline.py` (gemessen in Aufgabe a & b) | Sichtbare Fach-/Technikbegriffe über B1-Niveau: `deterministisch, 100% offline/DSGVO-sicher`, `Produktbereich`, `Straßenbaulastträger`, `Kasseler Sonderborde`, `PBefG-Ziel`, `GaFöG`, `Destatis`, `Drucksachen-Nr.`. | Ehrenamtliche Neu-Ratsmitglieder verstehen juristische/IT-Abkürzungen nicht ohne Erklärung; `deterministisch` wirkt unnötig technisch. | **2** | gemessen | IT-Begriff `deterministisch` ersetzen durch „Vorlagen-Modus (ohne externe KI, 100 % lokal)“; juristische Begriffe im Antragstext beibehalten (dort fachlich nötig), aber in der Oberfläche mit kurzer 1-Satz-Erklärung oder Alltagswort (z. B. „Haushaltskonto“ neben „Produktkonto“) ergänzen. | **S** |
| **UX-11** | `app/static/index.html:100-135`, `app/static/app.js:5340-5474` (gelesen) | Barrierefreiheit Tastatur: Es fehlt ein **„Zum Inhalt springen“-Link** (`#mainContent`) für Tastatur- und Screenreader-Nutzer, und `#ratssaalOverlay` lässt sich nicht per **`Escape`-Taste** schließen (kein Fokus-Trap/Rücksprung). | Tastaturnutzer müssen bei jedem Seitenaufruf erst durch 9 Kopfzeilen-Elemente tabben; Modal-Schließen per Tastatur funktioniert nicht. | **2** | gelesen | Versteckten, bei Fokus sichtbaren Skip-Link `<a href="#mainContent" class="skip-link">Zum Hauptinhalt springen</a>` ergänzen und `keydown` (`Escape`) für alle 3 Modals (`#ratssaalOverlay`, `#tutorialOverlay`, `#legalOverlay`) einbauen. | **S** |
| **UX-12** | `app/static/app.js:3110-3130` (gemessen in Aufgabe d) | Bei vergangenen Sitzungen zeigt die Sitzungskarte in `Sitzungen` nur `Sitzung vergangen`, ohne das frühere Antragsfrist-Datum anzuzeigen; zudem bleibt bei der Demo-Erstsicht `#mode-uebersicht` bei veralteter/vorhandener Demo-Session (`0` kommende Sitzungen) die Wochenübersicht leer, solange `seed_showcase_demo` nicht mit `force` greift. | Wer rückblickend prüft, wann die Frist war, findet das Datum nur im Vormonat des Kalenders (+1 Klick). Erstnutzer einer bereits benutzten Demo sehen trotz vorhandener Demo-Funktion `0` Kacheln. | **2** | gemessen | Frist-Datum auch bei vergangenen Sitzungen dezent anzeigen (`Frist war: TT.MM.JJJJ`); in der Demo sicherstellen, dass mindestens 1 zukünftige Muster-Sitzung vorhanden ist, falls nur abgelaufene Testtermine existieren. | **S** |

---

## 3. Aufgabenmessung (Ist-Werte aus Live-Durchlauf)

| Aufgabe | Gemessene Klicks | Sichtbare Eingabefelder | Bildschirmwechsel | Unverständliche / auffällige Begriffe & Hänger |
| :--- | :---: | :---: | :---: | :--- |
| **a) Ersteinrichtung → erster Antragsentwurf** | **4 Klicks** (Tutorial schließen) bzw. **7 Klicks** (4-Schritt-Tutorial durchklicken) | **2** im Hauptbereich (`Thema`, `Hintergrund`) + 3 eingeklappte `<details>` | **1** (`Übersicht` → `Anträge & Vorlagen`) | `GO NRW`, `deterministisch, 100% offline/DSGVO-sicher`, `Straßenbaulastträger`, `PBefG-Ziel`, `Kasseler Sonderborde`; Auto-Restore-Hinweis mit altem Testtext (`Test Beleuchtung`). |
| **b) Verwaltungsvorlage prüfen → Änderungsantrag** | **2 Klicks** (von `Anträge & Vorlagen` oder über Schnellstart-Karte `Vorlage prüfen`), **3 Klicks** über Hauptmenü | **4** (`Titel`, `Drucksachen-Nr.`, `PDF`, `Text`) | **1** (→ `Vorlage prüfen`) | `Produktkonten`, `GaFöG`, `Destatis`, veralteter Hinweistext `„aus ‚Ideen & Anträge‘“`; **kein** Hinweis „Vor Einreichung prüfen“ und keine explizite NÖ-Statusanzeige. |
| **c) Mobil (`390 px`): TOP-Votum finden & Ergebnis speichern** | **3 Klicks** von `Übersicht` (`Im Ratssaal →`, Ergebnis wählen, `Speichern`); **4 Klicks** über `Sitzungen` | **1** (`<select>` pro TOP) | **0** (+ 1 Modal-Overlay) | **Kritischer Überlauf (`+203 px`)** der Modal-Fußzeile (`Drucken`/`Schließen` abgeschnitten); Touch-Ziel `Im Ratssaal →` nur `28 px`; nach Speichern **kein Toast** und veraltete Anzeige beim erneuten Öffnen von `Übersicht`. |
| **d) Antragsfrist für eine Sitzung prüfen** | **0–1 Klick** bei künftiger Sitzung (`Übersicht` oder `Sitzungen`); **2 Klicks** bei vergangener Sitzung (`Sitzungen` → `‹`) bzw. über Profil-Fristenrechner | **0** (Anzeige) bzw. **1** (Fristenrechner) | **0–1** | Bei künftiger Sitzung sofort sichtbar (`Antragsfrist abgelaufen (2026-12-09)` + Kalender-Pill); bei vergangener Sitzung fehlt das Frist-Datum auf der Karte. |
| **e) Amtsübergabe vorbereiten** | **1 Klick** (`Fraktion & Profil`) + **1 Klick** (`Lesbares Übergabe-Paket (.zip)`) | **0** (Download direkt bereit) | **1** (→ `Fraktion & Profil`) | Sehr gut auffindbar, aber direkt daneben liegt `Technisches Datenbank-Backup (.zip)` ohne klare Trennung für Nicht-Techniker. |

---

## 4. Abgleich der Hypothesen aus dem Demo-Review (Schritt 4)

| Hypothese | Bewertung | Beleg (gemessen / gelesen) |
| :--- | :--- | :--- |
| **1. Leere Startansicht, zu viele Einrichtungsschritte gleichzeitig** | **Teilweise widerlegt / teilweise bestätigt** | **Widerlegt** für Einrichtungsschritte: `#quickSetupDetails` startet sauber eingeklappt (`open: false`, `index.html:210`). **Bestätigt** als Sonderfall: Sobald nur eine abgelaufene Test-Sitzung existiert, greift `seed_showcase_demo(force=false)` nicht und alle 4 KPIs zeigen `0` (gemessen auf `1280×800`). |
| **2. KI-Anbieter und Schlüssel im Haupt-Antragsformular** | **Teilweise bestätigt** | Nicht auf der Hauptfläche sichtbar, sondern doppelt eingeklappt (`Weitere Einstellungen` → `Text-Assistent`, `index.html:495-525`). Technisch dennoch im Antragsformular statt im Admin-Bereich verortet (`UX-08`). |
| **3. Doppelte Anmeldung, Registrierung und Beitritt vermischt** | **Bestätigt** | Gemessen in Aufgabe e: Im Gast-Modus bietet `#mode-settings` (`index.html:1525-1585`) sowohl den Weiterleitungs-Button als auch ein zweites Inline-Login-/Registrierungsformular. Auf `#landingGate` (`index.html:78-80`) sitzt `Einladungscode` im Tab `Neue Fraktion` (`UX-09`). |
| **4. Ähnlich klingende Menüpunkte („Anträge & Vorlagen“ vs. „Laufende Anträge“)** | **Bestätigt** | Stehen direkt nebeneinander in der Hauptnavigation (`index.html:111-112`); klare Trennung nach „Neu entwerfen/prüfen“ vs. „Antragsliste“ fehlt (`UX-07`). |
| **5. Standard-Schriftgröße evtl. zu klein für die Zielgruppe** | **Bestätigt** | Gemessen bei `1280×800`: `body` = `15 px`, `.helper-text` = `13 px`, Tabs & Links = `12,5 px`. Größere Schrift (`17 px`) ist tief in den Einstellungen versteckt (`UX-06`). |

---

## 5. Was gut funktioniert und bleiben soll

1. **Hervorragende WCAG-AA-Kontraste & ruhige Gestaltung:** Alle 16 geprüften Farbpaare im Warm-Paper/Navy-System liegen deutlich über `4,5:1` (`5,01:1` bis `17,46:1`; Haupttext auf Weiß `17,46:1`, Buttons `11,43:1`). Alle Status-Pills (`.votum-pill`, `.no-badge`, Fristen) kombinieren Farbe immer mit klarem Text — nichts verlässt sich allein auf Farbe.
2. **Starke Aufgaben-Fokussierung beim Antragsstart:** In `#mode-antrag` sind standardmäßig nur **2 Eingabefelder** (`Thema`, `Hintergrund`) sichtbar; alles Weitere ist sauber in `<details>` weggeklappt. Die Quellenbindung (`[Q1]`) und `[OFFEN]`-Markierungen schaffen fachliche Seriosität.
3. **Schneller Weg zur Amtsübergabe & zum Ratssaal-Spickzettel:** Das lesbare Übergabe-Paket (`.zip` mit Word-Bericht, Excel-CSVs & `.ics`) und das Vorstands-Infoblatt (`.docx`) sind in **1 Klick** über `Fraktion & Profil` erreichbar; der Spickzettel öffnet sich ohne Seitenwechsel direkt über der Übersicht.
4. **Fehlervermeidung bei destruktiven Aktionen:** Sowohl beim Löschen von Sitzungen als auch von laufenden Anträgen greift bereits eine Bestätigungsabfrage (`confirm`).

---

## 6. Entscheidungen für den Product Owner

Diese Punkte sind keine reinen UI-Fragen und erfordern eine Produktentscheidung:

1. **Standard-Datenmodell für Pilot- vs. Gast-Modus (lokale Demo-Daten vs. leere echte Fraktion):**
   - *Option A:* Gast-Modus zeigt immer aktuelle, relative Beispieldaten (automatisch erneuert, wenn Demo-Termine in der Vergangenheit liegen); neu registrierte echte Fraktionen starten bewusst leer mit einer 3-Schritt-Startkarte. *(Empfehlung)*
   - *Option B:* Auch neu registrierte Fraktionen starten mit Beispiel-Sitzung, die per 1-Klick löschbar ist.
2. **Sichtbarkeit von KI-Einstellungen für normale Ratsmitglieder:**
   - *Option A (Empfehlung):* Nur Fraktions-Admins sehen KI-Anbieter/Schlüssel zentral unter *Einstellungen → Technik*; Ratsmitglieder sehen nur das Ergebnis-Badge (*„Lokal“* vs. *„EU-KI“*).
   - *Option B:* Jedes Mitglied kann weiterhin pro Antrag einen eigenen KI-Anbieter wählen.
3. **Verbindlichkeit des Prüfhinweises vor Export/E-Mail:**
   - *Option A (Empfehlung):* Dauerhafter, ruhiger Prüf-Hinweis direkt über `.docx`-Download und „Per E-Mail“ (*„Vor Einreichung Zahlen, Fristen und Zuständigkeit prüfen“*), ohne zusätzlichen Pflicht-Haken.
   - *Option B:* Pflicht-Checkbox (*„Ich habe den Entwurf geprüft“*) vor jedem Export — sicherer, aber +1 Klick pro Vorgang.

---

## 7. Umsetzungspakete

### Paket A — Quick Wins (bis 1 Arbeitstag)
- **Enthaltene Befunde:** `UX-01`, `UX-02`, `UX-03`, `UX-04`, `UX-05`, `UX-06`, `UX-07`, `UX-10`, `UX-11`, `UX-12`
- **Betroffene Dateien:** `app/static/styles.css`, `app/static/index.html`, `app/static/app.js` (+ Rebuild `docs/` via `scripts/build_gh_pages.py`)
- **Regressionsrisiko:** **Niedrig** — rein lokale CSS-/Text-/Event-Korrekturen ohne API- oder Datenbank-Änderung; durch 67 bestehende Tests + Live-Mobiltest bei `390 px` vollständig absicherbar.

### Paket B — Struktur & Entschlackung (ca. 3–5 Tage / bis 2 Wochen)
- **Enthaltene Befunde:** `UX-08` (KI-Einstellungen & technisches Backup sauber in den Admin-Bereich verschieben), `UX-09` (doppeltes Login in Einstellungen entfernen, Beitritt via Einladungscode auf Startseite sauber trennen), Vereinheitlichung der verbliebenen Begriffe (`Bibliothek` → `Unterlagen`), plus Einbindung eines leichten Schnellschalters für größere Schrift (`A / A+`) in der Kopfzeile oder im Profil.
- **Betroffene Dateien:** `app/static/index.html`, `app/static/app.js`, `app/static/styles.css`, `tests_verify.py`
- **Regressionsrisiko:** **Mittel** — Verschieben von `#llmProvider`/`#llmApiKey` erfordert Anpassung von `getLlmConfig()` und Prüfung durch `audit_workflows.py`.

### Paket C — Größere Weiterentwicklung (nach erstem echten Nutzertest)
- **Umfang:** Echte Undo-Leiste (5 Sek. „Rückgängig“) statt Browser-`confirm()`, vollständiger Tastatur-Fokus-Trap in allen Modals, automatisierter axe-core/Lighthouse-Accessibility-Check in der Test-Pipeline sowie Aufteilung von `app.js` (~5.700 Zeilen) in wartbare Einzelmodule.
- **Regressionsrisiko:** **Mittel bis Hoch** — erst nach Paket A + Nutzertest sinnvoll.

---

## 8. Testleitfaden für 3–5 echte Nutzer (45–75 Jahre)

**Rahmen:** Einzeltermine à 25 Minuten (3× am eigenen Laptop, 2× am eigenen Smartphone). Laut denken lassen, **nicht helfen**, nur beobachten und notieren.

| # | Aufgabe (Szenario) | Erfolgskriterium |
| :--- | :--- | :--- |
| **1** | **Einstieg & Orientierung (Laptop):** „Du öffnest RatUndTat zum ersten Mal. Schau dich 1 Minute um und starte einen ersten Antragsentwurf zum Thema ‚Tempo 30 vor der Grundschule‘.“ | Nutzer startet ohne Rückfrage, findet das Eingabefeld in `< 90 Sek.`, erzeugt den Entwurf und erkennt, wofür `[Q1]` / `[OFFEN]` stehen. |
| **2** | **Vorlage prüfen (Laptop):** „Die Verwaltung schickt dir diese Kita-Vorlage. Finde heraus, welche Kosten drinstehen und leite einen Änderungsantrag ab.“ | Nutzer findet `Vorlage prüfen` ohne Verwechslung mit `Laufende Anträge`, findet Kosten & 5 Rückfragen und erkennt, ob der Entwurf lokal oder per KI erstellt wurde. |
| **3** | **Im Ratssaal (Handy, einhändig):** „Du sitzt gerade in der Sitzung. Schau nach, wie unsere Fraktion bei TOP 1 abstimmt, wer redet, und trag danach das Ergebnis ‚Beschlossen‘ ein.“ | Nutzer öffnet den Spickzettel in `≤ 2 Klicks`, trifft alle Buttons ohne Fehltipp, speichert das Ergebnis und ist sich sicher, dass es gespeichert wurde (inkl. Schließen ohne horizontales Scrollen). |
| **4** | **Antragsfrist prüfen (Laptop):** „Wann musst du spätestens deinen Antrag für die nächste Ausschusssitzung im Ratsbüro einreichen?“ | Nutzer nennt das exakte Frist-Datum in `< 45 Sek.` ohne falsche Interpretation von Sitzungsdatum vs. Abgabefrist. |
| **5** | **Amtsübergabe (Laptop):** „Du gibst die Geschäftsführung nächsten Monat ab. Wo holst du das Übergabe-Paket für deinen Nachfolger?“ | Nutzer lädt das *lesbare Übergabe-Paket (.zip)* in `< 60 Sek.` herunter, ohne versehentlich das technische Datenbank-Backup zu wählen. |

---

## 9. Umsetzungs- & Prüfstatus (Branch `ux-paket-a`, kein Merge)

*Stand: 16.12.2026 · Geprüft mit `tests_verify.py` (67/67), `js_balance.py` (0 Fehler), `audit_workflows.py` (0 Fehler) sowie Live-Browser-Abnahme bei `1280×800` und `390×844` (0 Konsolenfehler). Lighthouse/axe-CLI waren in dieser lokalen Umgebung nicht installiert.*

| Befund | Status | Commit (Branch `ux-paket-a`) | Messwert Vorher → Nachher |
| :--- | :--- | :--- | :--- |
| **UX-01** | **geprüft** | `b3444ea`, `7514e56` | `#ratssaalOverlay .tutorial-modal` bei `390 px`: `right = 614 px` (`+203 px` Überlauf) → `width = 350,67 px, right = 362,67 px` (`0 px` Überlauf); alle 4 Footer-Buttons & TOP-Select `right <= 346 px`. |
| **UX-02** | **geprüft** | `88d8f8a` | Nach Speichern in `Im Ratssaal →`: kein Toast, veralteter Wert beim erneuten Öffnen → `#globalToastBanner` sichtbar (`"Abstimmungsergebnisse gespeichert ✓"`) & `"Vertagt"` nach Re-Open von `Übersicht` korrekt geladen. |
| **UX-03** | **geprüft** | `cbc653a` | Klick auf `#tabGateRegister`: `1` Konsolenfehler (`TypeError` in `app.js:912`) → `0` Konsolenfehler. |
| **UX-04** | **geprüft** | `12f876e` | Mobile Touch-Ziele (`390 px`): `28 px` (`#btnOpenTutorial`, `Im Ratssaal →`), `32 px` (Modal-Footer), `37,3 px` (`#btnAccountPill`), `42 px` (`.group-btn`) → alle **`44,00 px`** (`#btnOpenTutorial` `44×44 px`). |
| **UX-05** | **geprüft** | `main` (nach PO-Freigabe) | Ruhiger Prüf-Hinweis („Entwurf — bitte Zahlen, Haushaltskonten und Fristen vor der Einreichung im Ratsbüro prüfen.“) + explizite NÖ-/Lokal-vs.-KI-Anzeige in `Vorlage prüfen` & `Entwerfen & Prüfen`; veralteter Hinweistext bereinigt. |
| **UX-06** | **geprüft** | `31955cf` | `body` `15 px` / `.helper-text` `13 px` / `.stab` & `.btn-link` `12,5 px` → zentral via `--fs-body: 16px`, `--fs-sm: 14px`. |
| **UX-07** | **geprüft** | `17b19f4` | Doppeltes „Anträge“ in Nachbar-Tabs → `Entwerfen & Prüfen` und `Antragsliste` (bleibt 1-zeilig bei `1280 px`, `y = 16 px`). |
| **UX-08** | **geprüft** | `main` (Paket B) | KI-Anbieter & Zugangsschlüssel aus `#mode-antrag` in den Admin-Bereich (`Mein Konto → Technik`) verschoben; `Technisches Datenbank-Backup (.zip)` in eingeklapptes `<details>` („Für IT-Betreuung“) verlagert. |
| **UX-09** | **geprüft** | `main` (Paket B) | Doppeltes Inline-Login in `#mode-settings` entfernt; auf `#landingGate` „Neue Fraktion“ und „Beitreten (Einladungscode)“ als getrennte Tabs gelöst. |
| **UX-10** | **geprüft** | `main` (nach PO-Freigabe) | IT-Begriff `deterministisch` in `app/agent_pipeline.py` ersetzt durch `Vorlagen-Modus (ohne externe KI, 100 % lokal)`. |
| **UX-11** | **geprüft** | `a14611a` | `a.skip-link` fehlte (`0`), `Escape` schloss `#ratssaalOverlay` nicht → `a.skip-link` vorhanden (`1`), `Escape` schließt `#tutorialOverlay`, `#ratssaalOverlay` & `#legalOverlay`. |
| **UX-12** | **geprüft** | `main` (nach PO-Freigabe) | Vergangene Sitzungen zeigen jetzt `Sitzung vergangen · Frist war: …`; `seed_showcase_demo` erneuert abgelaufene Gast-Demo automatisch (PO-Entscheidung #1 Option A). |

