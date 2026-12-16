# Team-Status: UI-Redesign „RatUndTat Kommunal“

**Stand:** 2026-12-16  
**Arbeitsbasis (unberührt):** `main` @ `acebb4c` (`C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-fraktions-agent`)  
**Integrationsstand:** `integration/ui-redesign` (`C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-wt-integration`) — Basis `fa92ca5` + R5-Dokumentation (`docs/team-status.md`, `docs/ui-redesign-report.md`)  
**Merge-Regel (R3/R4/Acceptance Criteria):** Kein Merge nach `main` durchgeführt.

---

## 1. Team-Übersicht nach Wellen & Rollen

| Welle | Rolle / Agent | Auftrag | Status | Branch / Worktree & Commit | Offene Fragen / Hinweise |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **W1** | **Struktur** (`teamwork_explorer_w1_struktur`) | Lese-Analyse: Navigationsvorschlag (max. 6 Hauptpunkte), 0-Verlust-Funktionszuordnung, Entwurf Startseite „Heute“ | **Abgeschlossen** | `main` @ `acebb4c` (nur lesend, `struktur_proposal.md`) | — (Option A in D1/D2 übernommen; Hinweis auf `app.js:5830`/`5584` & fehlende Legacy-Skripte) |
| **W1** | **Texte** (`teamwork_explorer_w1_texte`) | Lese-Analyse: Vollständiges Textinventar (B1, Sie-Form, IT-Begriffe → Alltagssprache, Kommunalbegriffe erhalten, Kategorie-b-Quarantäne) | **Abgeschlossen** | `main` @ `acebb4c` (nur lesend, `text_inventory.md`) | Items #37 & #88 in W1-Review als Kategorie (b) zurückgestellt; 13 rechtliche Textgruppen als PO-Vorschlag in Abschnitt 6 |
| **W1** | **Visual** (`teamwork_explorer_w1_visual`) | Lese-Analyse: CSS-Ist-Analyse (Schriftgrößen, WCAG-AA-Kontraste, Touch-Ziele, Status ohne nur Farbe) & CSS-Variablen-Entwurf | **Abgeschlossen** | `main` @ `acebb4c` (nur lesend, `visual_proposal.md`) | W1-Review korrigierte `< 14 px`-Ausnahmen (`.cal-pill`/`.no-badge`) und ergänzte schmale Touch-Ziele |
| **W1** | **QA Baseline** (`teamwork_challenger_w1_qa`) | Baseline-Messung auf `main` (`:8090`, Aufgaben a–e, Klicks, Konsole, `390 px`-Überlauf) & Erstellung wiederholbares QA-Skript | **Abgeschlossen** | `qa/baseline-script` (`kommunal-wt-qa`) @ `0c27f54` | Fehlende Legacy-Skripte `scripts/js_balance.py` & `scripts/audit_workflows.py` gemeldet; 6 Messlücken in W2-Patch behoben |
| **W1** | **Reviewer** (`teamwork_reviewer_w1_review`) | Bewertung aller W1-Vorschläge, Liste von Widersprüchen, Risiken & Rechts-Quarantäne (`wave1_review.md`) | **Abgeschlossen** (`REQUEST_CHANGES` → in D1–D7 aufgelöst) | `main` @ `acebb4c` (nur lesend) | D1–D7 als verbindliche Vorgaben für Welle 2 festgeschrieben |
| **W2** | **QA Patch** (`teamwork_challenger_w2_qa_patch`) | 6 blinde Flecken in `scripts/qa_ui_check.py` schließen (Opacity-Kontrast, Mobil/`landing_gate` `<14 px`, Option-A-Selektoren, `radar`, `A+`) | **Abgeschlossen** | `qa/baseline-script` (`kommunal-wt-qa`) @ `6f8763f` | Live-Playwright-Lauf aus Sandbox-Gründen an W2/W3 QA übergeben |
| **W2** | **Visual** (`teamwork_worker_w2_visual`) | CSS-Umsetzung exklusiv in `app/static/styles.css` (Tokens, `>=14 px`/`>=16 px`, Kontraste, Touch-Ziele, Status-Icons, `390 px`, Helper-Klassen) | **Abgeschlossen** | `feat/ui-visual` (`kommunal-wt-visual`) @ `9e8ef4a` | — (Nach QA-Texte-Check folgte Hotfix `4022fb2`) |
| **W2** | **Struktur** (`teamwork_worker_w2_struktur`) | Option-A-6-Punkt-Navigation, `Heute`-Layout-Umstellung & Inline-Style-Bereinigung in `app/static/index.html` + Nav-Logik in `app.js` | **Abgeschlossen** | `feat/ui-struktur` (`kommunal-wt-struktur`) @ `05bac77` | 405/405 DOM-IDs und 11/11 `.workspace` erhalten; 3 strukturelle Desktop-Grids bewusst belassen |
| **W2** | **Reviewer Visual+Struktur** (`teamwork_reviewer_w2_vis_struk`) | Diff-Prüfung von `feat/ui-visual` (`9e8ef4a`) & `feat/ui-struktur` (`05bac77`), Konflikt- & R1-Check | **Abgeschlossen (`APPROVE`)** | `feat/ui-visual` & `feat/ui-struktur` (nur lesend) | 0 Merge-Konflikte bestätigt |
| **W2** | **QA Gate 1** (`teamwork_challenger_w2_qa_gate1`) | Live-Browser-Gate für `main` v2, `feat/ui-visual` & `feat/ui-struktur` | **Teilweise blockiert** (`BypassSandbox` 60s-Timeout) | — | Durch `teamwork_challenger_w2_qa_texte` & `teamwork_challenger_w3_qa_r2` vollständig abgelöst |
| **W2** | **Texte** (`teamwork_worker_w2_texte`) | Integration Visual+Struktur auf `integration/ui-redesign` (`24fe4c9`, `fb4d804`) + Kategorie-(a)-Texte (`B1`, Sie-Form, D2-Sync) & `app.js`-Inline-Cleanup auf `feat/ui-texte` | **Abgeschlossen** | `feat/ui-texte` (`kommunal-wt-texte`) @ `a7e7a62` (Texte) & `64a7577` (Inline-Cleanup) | Alle Kategorie-(b)-Texte inkl. #37 & #88 unberührt gelassen |
| **W2** | **Reviewer Texte** (`teamwork_reviewer_w2_texte`) | Diff-Prüfung von `feat/ui-texte` (`64a7577`) auf R1, R2 (B1/Sie-Form), Rechts-Quarantäne & Sync | **Abgeschlossen (`APPROVE`)** | `feat/ui-texte` (nur lesend) | — |
| **W2** | **QA Gate Texte** (`teamwork_challenger_w2_qa_texte`) | QA-Prüfung auf `feat/ui-texte` & Baseline v2 (In-Sandbox Edge Blink + Checkliste) | **Abgeschlossen** (Befunde gemeldet) | `feat/ui-texte` @ `64a7577` | Fand 4 mobile `<44 px` Touch-Ziele (`#brandHomeBtn`, `Entfernen`, `.cal-pill-session`, `a.cite-pill`) & `.group-btn`-Kontrastübergang |
| **W2** | **Visual Hotfix** (`teamwork_worker_w2_visual_fix`) | Behebung der 4 mobilen `<44 px` Touch-Ziele, `.jurisdiction-card a` & `.group-btn { transition: none; }` in `app/static/styles.css` | **Abgeschlossen** | `feat/ui-visual` (`kommunal-wt-visual`) @ `4022fb2` | 0 Touch-Verstöße, 0 Kontrastverstöße, 0 Überlauf in Edge Blink bestätigt |
| **W3** | **Integration** (`teamwork_worker_w3_integration`) | `--no-ff`-Merges (`feat/ui-visual` `4022fb2` → `422b695`, `feat/ui-texte` `64a7577` → `3e2e841`, `qa/baseline-script` `6f8763f` → `ed190a3`) + `build_gh_pages.py` Rebuild von `docs/` | **Abgeschlossen** (`72/72` `tests_verify.py`) | `integration/ui-redesign` (`kommunal-wt-integration`) @ `fa92ca5` | `scripts/build_gh_pages.py` unverändert (`0 B` Diff) |
| **W3** | **Final QA** (`teamwork_challenger_w3_qa` → `teamwork_challenger_w3_qa_r2`) | Vorher/Nachher-Live-Playwright-Messung (`main` @ `:8090` vs. `integration/ui-redesign` @ `:8094`) + ASGI HTTP-200-Check (29 Routen) | **Abgeschlossen (`12/12` PASS strict)** *(Erstanlauf HTTP 429, in r2 erfolgreich)* | `integration/ui-redesign` @ `fa92ca5` | Fehlendes `js_balance.py` / `audit_workflows.py` & noch ausstehende R5-Doku gemeldet |
| **W3** | **Final Reviewer** (`teamwork_reviewer_w3_final` → `teamwork_reviewer_w3_final_r2`) | Finale Code-/Diff-/Invarianzprüfung, `tests_verify.py` (`72/72`), HTML/CSS/JS-Balance, `docs/`-Bytevergleich & R2-Quarantäne-Audit | **Abgeschlossen (`APPROVE`)** *(Erstanlauf HTTP 429, in r2 erfolgreich)* | `integration/ui-redesign` @ `fa92ca5` | 0 Critical/Major-Befunde; 4 Minor/Governance-Hinweise für Abschlussbericht |
| **W3** | **Dokumentation (R5)** (`teamwork_worker_w3_docs`) | Erstellung von `docs/team-status.md` & `docs/ui-redesign-report.md` (Abschlussbericht) + Post-Commit-Verifikation | **Abgeschlossen** | `integration/ui-redesign` (`kommunal-wt-integration`) | Siehe Abschnitt 3 (Offene Fragen an PO/Rechtsprüfung) |
| **W3** | **Forensic Auditor** (`teamwork_auditor_w3_final` / Nachfolger nach R5-Commit) | Unabhängige Integritäts- & Abschlussprüfung der Deliverables auf `integration/ui-redesign` | **Ausstehend (Folgeschritt nach R5-Commit)** *(Erstanlauf HTTP 429 vor Doku-Commit)* | `integration/ui-redesign` | Prüft finalen Stand inkl. `docs/team-status.md` & `docs/ui-redesign-report.md` |

---

## 2. Branch- & Worktree-Inventar

| Branch | Worktree-Pfad | Letzter Commit | Zweck / Zustand |
| :--- | :--- | :--- | :--- |
| `main` | `C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-fraktions-agent` | `acebb4c` | **Unberührte Baseline** (sauberer Arbeitsbaum, `0` Merges nach `main`) |
| `qa/baseline-script` | `C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-wt-qa` | `6f8763f` | Wiederholbares Playwright-QA-Skript (`scripts/qa_ui_check.py`, inkl. W2-Patch) |
| `feat/ui-visual` | `C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-wt-visual` | `4022fb2` | CSS-Redesign (`9e8ef4a`) + Mobile-Touch/Transition-Hotfix (`4022fb2`) |
| `feat/ui-struktur` | `C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-wt-struktur` | `05bac77` | Option-A-6-Punkt-Navigation, `Heute`-Layout & HTML-Inline-Cleanup |
| `feat/ui-texte` | `C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-wt-texte` | `64a7577` | B1/Sie-Form-UI-Texte (`a7e7a62`) + `app.js`-Inline-Cleanup (`64a7577`) |
| `integration/ui-redesign` | `C:\Users\arheindorf\.gemini\antigravity\scratch\kommunal-wt-integration` | `fa92ca5` *(→ neuer R5-Commit)* | Vollständig integrierter Stand (Visual + Struktur + Texte + QA-Skript + `docs/`-Bundle + R5-Dokumentation) |

---

## 3. Offene Fragen (Product Owner / Rechtsprüfung / Governance)

1. **Freigabe der Kategorie-(b)-Rechtstexte (R2-Quarantäne):**  
   Alle rechtlich und datenschutzrechtlich relevanten Texte wurden gemäß R2/D5 **nicht** geändert oder neu eingesetzt, sondern im Abschlussbericht (`docs/ui-redesign-report.md`, Abschnitt 3.1) ausschließlich als Vorschläge dokumentiert. Eine Freigabe durch Product Owner / Rechtsprüfung steht aus für:
   - Anpassung der Du-/Ihr-Ansprache in bestehenden Rechtshinweisen (`index.html:28` `eure` → `Ihre`, `index.html:1155` `Lade hier … für eure nächste Fraktionssitzung`, `index.html:1649` `eure ganze Fraktion` / `eure IT-Betreuung`, `app.js:4984–5010` `LEGAL_DOCS` inkl. Platzhalter `deine-domain.de` / `deine vollständigen Betreiberangaben`),
   - Umbenennung von Items #37 (`index.html:739`: `DSGVO-bereinigte Antwort` → Vorschlag `datenschutzgeprüfte Antwort`) und #88 (`app.js:4676`: `DSGVO-Prüfung & Archivabgleich …` → Vorschlag `Datenschutz-Prüfung & Abgleich mit Unterlagen …`),
   - Ergänzung eines expliziten Prüfhinweises über `#citizenReplyViewer` in `#mode-buerger` („Hinweis: Entwurf — bitte vor dem Versand prüfen, ob alle persönlichen Daten entfernt wurden und alle Sachangaben stimmen.“),
   - Anpassung von KI-Anbieter-/Datenspeicher-Beschreibungen (`index.html:1677–1711`, `app.js:2653–2666` inkl. `SQLite`) sowie des GitHub-Pages-Demo-Banners in `scripts/build_gh_pages.py:22–24` (`in deinem Browser`, `Team-Sync`) und der Mock-Antworten in `docs/static/demo-mock.js`.
2. **Bugfix-Entscheidung zu `app.js:5833` (`state.activeDoc` vs. `state.activeDocTab`):**  
   Im `btnEmailDraft`-Handler (`app/static/app.js:5833`) wird `state.currentResult?.documents?.[state.activeDoc]` gelesen, obwohl die aktive Tab-Eigenschaft `state.activeDocTab` (`app.js:38`) heißt. Dadurch greift „Per E-Mail“ im Vorschaumodus auf den allgemeinen Fallback-Text statt auf den aktiven Entwurf zurück. Dieser vorbestehende Bug auf `main` (`acebb4c`) wurde gemäß R1/D6 bewusst nicht geändert — der PO sollte über ein gezieltes Folge-Bugfix-Ticket entscheiden (ebenso optional über den harmlosen doppelten `quickSetupDetails`-Block in `app.js:789–801` und `getLlmConfig` in `app.js:5587`).
3. **Merge-Entscheidung für `integration/ui-redesign` → `main`:**  
   Alle Änderungen liegen vereinbarungsgemäß auf `integration/ui-redesign` (und den jeweiligen Maßnahmen-Branches); `main` (`acebb4c`) ist unberührt. Der PO entscheidet über den Zeitpunkt und Ablauf des späteren Merges (ggf. nach einem separaten Live-Browser-Smoke-Test des statischen `docs/`-Bundles auf GitHub Pages).
4. **Umgang mit abwesenden Legacy-Skripten (`scripts/js_balance.py`, `scripts/audit_workflows.py`):**  
   Beide in `ORIGINAL_REQUEST.md` genannten Skripte existieren auf `main` (`acebb4c`) und in der Git-Historie nicht. Zu entscheiden ist, ob das neue `scripts/qa_ui_check.py` (zusammen mit `tests_verify.py` und Python-Syntax-/Balance-Checks) diese Rolle dauerhaft übernimmt.
