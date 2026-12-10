# RatUndTat (Kommunal) – Arbeitsplatz für kommunale Fraktionen

Quellengebundener Arbeitsplatz für ehrenamtliche Mandatsträgerinnen, Mandatsträger und Fraktionsgeschäftsstellen auf kommunaler Ebene (Stadtrat, Gemeinderat, Kreistag, Bezirksvertretung).

## Kernfunktionen

- **Ideen & Anträge:** Alle 16 Landes-Gemeinde-/Kreisordnungen, strikte Quellenbindung (`[Q#]`), transparente Prüfpunkte (`[OFFEN: ...]`) statt Erfindungen, Word-Export (`.docx`) mit Fraktions-Briefkopf.
- **Verwaltungsvorlage prüfen:** Seitengenaue Extraktion von Euro-Beträgen, Produktkonten, Fristen, Risiko-Signalen, 5 Ausschuss-Rückfragen & Änderungsantrag.
- **Bürgeranfrage beantworten:** Automatische DSGVO-Schwärzung (Namen, Adressen, E-Mails, Telefonnummern, IBANs), Abgleich mit eigenen Beschlüssen & 1-Klick-Übernahme als Ratsanfrage.
- **Tages-Radar:** Wertet tagesaktuelle Lokal- & Regionalnachrichten (RSS) aus und erstellt konkrete Antragsideen inkl. Quellenlink.
- **Bibliothek & Haushalts-Navigator:** Komplette Mehrseiten-Haushaltspläne, Wahlprogramm, Geschäftsordnung & Konzepte im SQLite-FTS5-Volltextindex mit automatischen Querverweisen.
- **Sitzungskalender & Beschluss-Tracker:** Monatsraster (Mo–So), automatische Antragsfristen, Drag & Drop von Anträgen auf Sitzungen, 1-Klick-Google-Kalender-Export & `.ics`-Import/-Export.
- **SaaS-Unterbau:** Zentrale `prompts/*.md`-Vorlagen, zentrales EU-LLM-Routing (u. a. Mistral EU, Gemini, OpenAI, Ollama), monatliches KI-Kontingent pro Fraktion, `.env`-Support, `Dockerfile` und vollständiges Supabase-RLS-Schema (`supabase/schema.sql`).

## Lokal starten

```bash
pip install -r requirements.txt
cp .env.example .env   # optional für zentralen EU-KI-Key oder Supabase
python run.py
```

Danach im Browser öffnen: `http://127.0.0.1:8090`

## Docker (EU-Server / Produktion)

```bash
docker build -t ratundtat .
docker run -p 8090:8090 --env-file .env -v ratundtat_data:/app/data ratundtat
```

## Automatisierte Prüfsuite ausführen

```bash
python tests_verify.py
```
