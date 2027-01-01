/* RatUndTat Kommunal – Interaktiver Client-Demo-Adapter für GitHub Pages (läuft 100 % im Browser ohne Server) */
(function () {
  "use strict";

  const STORAGE_KEY = "ratundtat_ghpages_demo_v2";
  const todayIso = () => new Date().toISOString().slice(0, 10);
  const addDaysIso = (days) => {
    const d = new Date();
    d.setDate(d.getDate() + days);
    return d.toISOString().slice(0, 10);
  };

  function isInvalidCouncilDate(d) {
    const wd = d.getDay(); // 0=So, 6=Sa; Räte tagen fast immer Di (2), Mi (3) oder Do (4)
    const m = d.getMonth() + 1;
    const day = d.getDate();
    const inXmasRecess = (m === 12 && day >= 23) || (m === 1 && day <= 6);
    const isHoliday = (m === 5 && day === 1) || (m === 10 && day === 3);
    return inXmasRecess || isHoliday || !(wd === 2 || wd === 3 || wd === 4);
  }

  function nextCouncilDayIso(minDays, baseIso) {
    const d = baseIso ? new Date(baseIso + "T12:00:00") : new Date();
    d.setDate(d.getDate() + minDays);
    for (let i = 0; i < 45; i++) {
      if (!isInvalidCouncilDate(d)) return d.toISOString().slice(0, 10);
      d.setDate(d.getDate() + 1);
    }
    return d.toISOString().slice(0, 10);
  }

  function nextWorkdayIso(minDays) {
    const d = new Date();
    d.setDate(d.getDate() + minDays);
    for (let i = 0; i < 20; i++) {
      const wd = d.getDay();
      const m = d.getMonth() + 1;
      const day = d.getDate();
      const isOff =
        wd === 0 ||
        wd === 6 ||
        (m === 1 && day === 1) ||
        (m === 12 && (day === 24 || day === 25 || day === 26 || day === 31)) ||
        (m === 5 && day === 1) ||
        (m === 10 && day === 3);
      if (!isOff) return d.toISOString().slice(0, 10);
      d.setDate(d.getDate() + 1);
    }
    return d.toISOString().slice(0, 10);
  }

  function defaultState() {
    const s1 = nextCouncilDayIso(18);
    const s2 = nextCouncilDayIso(14, s1);
    const overdue = addDaysIso(-12);
    const soon = nextWorkdayIso(3);
    return {
      nextId: 100,
      demoRole: "vorsitz",
      profile: {
        city: "Kerpen",
        state_code: "NW",
        council_type: "Rat der Stadt",
        faction_name: "Ratsfraktion Musterstadt",
        letterhead_address: "Rathausplatz 1 · 50171 Kerpen · fraktion@musterstadt.de",
        signatory_name: "Lisa Schneider, Fraktionsvorsitzende",
        motion_deadline_days: 14,
        manifesto_notes: "Schulwegsicherheit, solide Finanzen, Klimaanpassung, moderne Schulen.",
        updated_at: new Date().toISOString().slice(0, 19),
        extended: {
          partei: "freie_waehler",
          leitbild: "Pragmatische, bürgernahe Kommunalpolitik mit soliden Finanzen und starken Schulen.",
          programm_kernforderungen: "Tempo 30 vor allen Grundschulen\nSanierungsplan für Schultoiletten\nSichere Radwege in allen Ortsteilen",
          rote_linien: "Keine Erhöhung der Grundsteuer B ohne Sparprüfung",
          ausschuesse: "Bau- und Verkehrsausschuss – Markus Weber, Lisa Schneider\nSchulausschuss – Sabine Klein",
          rolle: "Wechselnde Mehrheiten",
          haushaltslinie: "Ausgewogen",
          oparl_url: "https://kerpen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
          schwerpunkte: [],
        },
      },
      contacts: [
        { id: 1, name: "Lisa Schneider", category: "fraktion", role_or_department: "Fraktionsvorsitzende", committee: "Haupt- und Finanzausschuss, Rat", email: "l.schneider@muster-fraktion.de", phone: "0171 4401201", notes: "Spricht zu Haushalt & Verkehr." },
        { id: 2, name: "Markus Weber", category: "fraktion", role_or_department: "Stellv. Fraktionsvorsitzender", committee: "Bau- und Verkehrsausschuss", email: "m.weber@muster-fraktion.de", phone: "0172 8832104", notes: "Vertritt Lisa Schneider im Hauptausschuss." },
        { id: 3, name: "Sabine Klein", category: "sachkundig", role_or_department: "Sachkundige Bürgerin", committee: "Schul- und Kitaausschuss", email: "s.klein@muster-fraktion.de", phone: "0176 5510922", notes: "Ansprechpartnerin für Elternbeiräte." },
        { id: 4, name: "Ratsbüro / Sitzungsdienst", category: "verwaltung", role_or_department: "Einreichung Anträge & Vertretungen", committee: "Rat & alle Fachausschüsse", email: "ratsbuero@muster-kommune.de", phone: "02237 58-100", notes: "Anträge fristgerecht per E-Mail als Word/PDF einreichen." },
        { id: 5, name: "Kämmerei / Haushaltsabteilung", category: "verwaltung", role_or_department: "Finanzen & Produktkonten", committee: "Haupt- und Finanzausschuss", email: "kaemmerei@muster-kommune.de", phone: "02237 58-210", notes: "Rückfragen zu Deckungsvorschlägen & Fördermitteln." },
      ],
      sessions: [
        {
          id: 1,
          city: "Kerpen",
          title: "Bau- und Verkehrsausschuss",
          committee: "Bau- und Verkehrsausschuss",
          session_date: s1,
          start_time: "18:00",
          location: "Rathaus, Großer Sitzungssaal",
          notes: "",
          attendance_notes: "Regulär: Markus Weber, Lisa Schneider (Vertretung bei Ausfall: Sabine Klein)",
          agenda_items: [
            { top: "TOP 1", title: "Sanierung Schulweg & Radweg Nordstraße", ref: "DS 0214/2026", position: "Zustimmung", speaker: "Markus Weber", is_non_public: false, notes: "Wichtige Schulwegsicherheit; 80 % Förderquote hervorheben.", result: "" },
            { top: "TOP 2", title: "Erhöhung der Parkgebühren im Ortskern", ref: "DS 0219/2026", position: "Änderungsantrag", speaker: "Lisa Schneider", is_non_public: false, notes: "Erste 30 Minuten Brötchentaste kostenfrei erhalten.", result: "" },
            { top: "TOP 3", title: "Neubau Kita Süd – Kostenfortschreibung (+420.000 EUR)", ref: "DS 0223/2026", position: "Offen", speaker: "Sabine Klein", is_non_public: false, notes: "Nachfragen zu Folgekosten & Deckung im Produktkonto 0601.", result: "" },
            { top: "TOP 4", title: "Rückbau von 12 Sitzbänken am Marktplatz", ref: "DS 0225/2026", position: "Ablehnung", speaker: "Markus Weber", is_non_public: false, notes: "Seniorenbeirat wurde nicht beteiligt.", result: "" },
            { top: "TOP 5", title: "Grundstücksankauf Erweiterungsfläche Grundschule West", ref: "DS 0228/2026", position: "Zustimmung", speaker: "Lisa Schneider", is_non_public: true, notes: "Nichtöffentlich (§ 30 GO): Kaufpreis im Rahmen des Bodenrichtwerts.", result: "" },
          ],
        },
        {
          id: 2,
          city: "Kerpen",
          title: "Rat der Stadt",
          committee: "Rat der Stadt",
          session_date: s2,
          start_time: "17:30",
          location: "Rathaus, Ratssaal",
          notes: "",
          attendance_notes: "Vollständige Fraktion eingeplant",
          agenda_items: [
            { top: "TOP 1", title: "Haushaltssatzung & Stellenplan 2026", ref: "DS 0200/2026", position: "Änderungsantrag", speaker: "Lisa Schneider", is_non_public: false, notes: "Schwerpunkte: Schultoiletten, Radwege, solide Finanzen.", result: "" },
            { top: "TOP 2", title: "Bericht der Verwaltung zum Stand der Schultoiletten-Sanierung", ref: "DS 0231/2026", position: "Offen", speaker: "Sabine Klein", is_non_public: false, notes: "Konkrete Fertigstellungstermine je Schule abfragen.", result: "" },
          ],
        },
      ],
      motions: [
        {
          id: 1,
          city: "Kerpen",
          council_type: "Rat der Stadt",
          title: "Sichere Querungshilfe & Tempo 30 vor der Grundschule West",
          motion_type: "Prüfantrag",
          reference: "Entwurf-01",
          committee: "Bau- und Verkehrsausschuss",
          status: "In Abstimmung",
          owner: "Markus Weber",
          session_id: 1,
          session_date: s1,
          followup_date: addDaysIso(120),
          notes: "Verwaltung soll Querungshilfe und Tempo 30 prüfen inkl. Kostenschätzung.",
          draft_text: "# Prüfantrag: Sichere Querungshilfe & Tempo 30 vor der Grundschule West\n\n## Beschlussvorschlag\nDie Verwaltung wird beauftragt, bis zur übernächsten Sitzung des Bau- und Verkehrsausschusses die Einrichtung einer Querungshilfe sowie von Tempo 30 vor der Grundschule West zu prüfen.\n\n## Begründung\nElternbeirat und Anwohner melden regelmäßig gefährliche Überholmanöver zum Schulbeginn.",
          admin_reply: "",
          history_log: `${todayIso()}: Entwurf angelegt (Demo)`,
          comments: [{ id: 1, motion_id: 1, author_name: "Lisa Schneider", body: "Sehr guter Entwurf — bitte noch kurz mit dem Elternbeirat abstimmen, dann geben wir ihn am Montag frei.", created_at: todayIso() }],
        },
        {
          id: 2,
          city: "Kerpen",
          council_type: "Rat der Stadt",
          title: "Sanierungsplan für Schultoiletten an allen Grundschulen",
          motion_type: "Beschlussantrag",
          reference: "DS 0142/2025",
          committee: "Schul- und Kitaausschuss",
          status: "Beschlossen",
          owner: "Sabine Klein",
          session_id: null,
          session_date: "",
          followup_date: overdue,
          notes: "Einstimmig beschlossen — Verwaltung sollte nach 6 Monaten den Maßnahmenplan vorlegen.",
          draft_text: "# Beschlussantrag: Sanierungsplan Schultoiletten\n\nDer Rat beschließt die Erstellung eines verbindlichen Prioritäten- und Zeitplans für die Sanierung der Schultoiletten an allen städtischen Grundschulen.",
          admin_reply: "",
          history_log: `${todayIso()}: Beschlossen – Wiedervorlage aktiv`,
          comments: [],
        },
        {
          id: 3,
          city: "Kerpen",
          council_type: "Rat der Stadt",
          title: "Trinkwasserbrunnen am Bahnhof und im Stadtpark",
          motion_type: "Anfrage",
          reference: "DS 0198/2026",
          committee: "Umweltausschuss",
          status: "Eingereicht",
          owner: "Lisa Schneider",
          session_id: null,
          session_date: "",
          followup_date: addDaysIso(45),
          notes: "Anfrage zu Fördermöglichkeiten über Landesprogramm Klimaanpassung.",
          draft_text: "# Anfrage: Trinkwasserbrunnen am Bahnhof\n\nWelche Standorte sind technisch geeignet und welche Landesförderprogramme können genutzt werden?",
          admin_reply: "Verwaltung teilt mit: Zwei Standorte (Bahnhofsvorplatz & Stadtpark) sind technisch geeignet; Förderantrag beim Land (80 % Quote) ist für Q2 in Vorbereitung.",
          history_log: `${todayIso()}: Antwort der Verwaltung eingegangen`,
          comments: [],
        },
      ],
      tasks: [
        { id: 1, title: "Vertretung im Bauausschuss beim Ratsbüro melden", assignee: "Lisa Schneider", due_date: soon, done: false },
        { id: 2, title: "Elternbeirat Grundschule West wegen Tempo-30-Antrag anrufen", assignee: "Sabine Klein", due_date: soon, done: false },
        { id: 3, title: "Pressemitteilung zur Radweg-Sanierung vorbereiten", assignee: "Markus Weber", due_date: s1, done: false },
      ],
      library: [
        { id: 1, first_id: 1, pages: 4, city: "Kerpen", source_type: "archive_pdf", reference: "Haushalt 2026", paper_type: "Haushaltsplan · Kommune", title: "Haushaltsplan 2026 – Produktbereich 12 (Verkehrsflächen & Radwege)", publisher: "Kämmerei", doc_date: "2026-01-15", page_no: 142, level: "kommune", is_budget: true, fiscal_year: "2026", excerpt: "Produktkonto 1201.785200: Investitionen Radwege & Schulwegsicherheit Ansatz 2026: 480.000 EUR (davon bis zu 80 % Landeszuweisung nach Foerderprogramm Nahmobilitaet). Produktkonto 0301.524100: Bauunterhaltung Grundschulen & Schultoiletten: 620.000 EUR." },
        { id: 2, first_id: 2, pages: 12, city: "Kerpen", source_type: "manifesto_pdf", reference: "Wahlprogramm", paper_type: "Wahlprogramm", title: "Kommunalwahlprogramm 2025–2030 – Sichere Schulwege & starke Stadtteile", publisher: "Ratsfraktion", doc_date: "2025-09-01", page_no: 8, level: "kommune", is_budget: false, fiscal_year: "", excerpt: "Kapitel 2 (Schule & Verkehr): Wir setzen uns für Tempo 30 und sichere Querungshilfen vor allen Grundschulen, einen verbindlichen Sanierungsfahrplan für Schultoiletten, sichere Radwege zwischen den Ortsteilen und solide Kommunalfinanzen ohne Steuererhöhungen ein." },
        { id: 3, first_id: 3, pages: 6, city: "Kerpen", source_type: "satzung_pdf", reference: "GeschO", paper_type: "Geschäftsordnung", title: "Geschäftsordnung des Rates (Antragsfristen, Anfragen & § 30 GO NÖ-Schutz)", publisher: "Ratsbüro", doc_date: "2025-11-01", page_no: 4, level: "kommune", is_budget: false, fiscal_year: "", excerpt: "§ 4 Anträge der Fraktionen: Sachanträge zur Tagesordnung müssen spätestens 14 Tage vor der Sitzung schriftlich beim Bürgermeister eingehen. § 18 Nichtöffentliche Sitzungen: Beratungsunterlagen des nichtöffentlichen Teils (§ 30 GO) unterliegen der gesetzlichen Verschwiegenheitspflicht." },
        { id: 4, first_id: 4, pages: 2, city: "Kerpen", source_type: "vorlage_pdf", reference: "DS 0228/2026", paper_type: "Sitzungsvorlage (NÖ)", title: "DS 0228/2026 – Grundstücksankauf Erweiterungsfläche Grundschule West (Nichtöffentlich § 30 GO)", publisher: "Ratsbüro · Vertraulich", doc_date: "2026-01-20", page_no: 2, level: "kommune", is_budget: false, is_confidential: true, fiscal_year: "", excerpt: "Nichtöffentliche Vorlage (§ 30 GO): Kaufpreisverhandlung Flurstück 114/8 im Rahmen des Bodenrichtwerts. Streng vertraulich — nur für stimmberechtigte Ratsmitglieder, keine Weitergabe an externe Cloud-KI." },
        { id: 5, first_id: 5, pages: 18, city: "Kerpen", source_type: "konzept_pdf", reference: "Mobilitätskonzept", paper_type: "Fachkonzept", title: "Kommunales Schulweg- und Nahmobilitätskonzept 2025", publisher: "Amt für Stadtplanung & Verkehr", doc_date: "2025-06-12", page_no: 27, level: "kommune", is_budget: false, fiscal_year: "", excerpt: "Maßnahmenblatt M-04 (Grundschule West): Hohes Konfliktpotenzial im Bring- und Holverkehr zwischen 07:30 und 08:15 Uhr. Empfohlen wird eine Mittelinsel/Querungshilfe in Kombination mit streckenbezogenem Tempo 30 gemäß § 45 Abs. 9 Satz 4 Nr. 6 StVO." },
        { id: 6, first_id: 6, pages: 2, city: "Kerpen", source_type: "beschluss_pdf", reference: "DS 0142/2025", paper_type: "Ratsbeschluss", title: "Ratsbeschluss DS 0142/2025 – Prioritätenplan Sanierung der Schultoiletten", publisher: "Rat der Stadt", doc_date: "2025-06-18", page_no: 1, level: "kommune", is_budget: false, fiscal_year: "", excerpt: "Einstimmiger Beschluss: Die Verwaltung legt dem Schul- und Kitaausschuss innerhalb von sechs Monaten einen schulscharfen Sanierungs- und Kostenplan für alle Grundschultoiletten vor." },
        { id: 7, first_id: 7, pages: 3, city: "Kerpen", source_type: "base_source", reference: "Förderrichtlinie", paper_type: "Landesförderung", title: "Förderrichtlinie Nahmobilität & Kommunale Klimaanpassung (80 % Zuschussquote)", publisher: "Landesministerium", doc_date: "2026-01-10", page_no: 5, level: "land", is_budget: false, url: "https://recht.nrw.de", fiscal_year: "2026", excerpt: "Zuwendungsfähig mit bis zu 80 % der anrechenbaren Baukosten sind barrierefreie Querungshilfen im Umfeld von Schulen und Kitas, Lückenschlüsse im Radwegenetz sowie öffentliche Trinkwasserbrunnen." },
      ],
      briefing: {
        id: 1,
        city: "Kerpen",
        briefing_date: todayIso(),
        meta: { city: "Kerpen", briefing_date: todayIso(), new_hits_count: 2 },
        news_impulses: [
          {
            source: "Kölner Stadt-Anzeiger · Rhein-Erft",
            headline: "Eltern fordern sichere Querung vor der Grundschule West",
            summary: "Zum Schulbeginn kommt es regelmäßig zu gefährlichen Überholmanövern; Land NRW bezuschusst kommunale Querungshilfen mit bis zu 80 %.",
            committee: "Bau- und Verkehrsausschuss",
            competency_status: "Kommune zuständig (GO NRW)",
            suggested_measure: {
              instrument: "Prüfantrag",
              title: "Querungshilfe & Tempo 30 vor der Grundschule West",
              summary: "Verwaltung prüft Standort, Kosten und Landesförderung bis zur nächsten Ausschusssitzung.",
            },
            library_hits: [{ title: "Haushaltsplan 2026 – Produktbereich 12", is_budget: true }],
          },
          {
            source: "Lokalportal Region · Aktuell",
            headline: "Neues Förderprogramm für Trinkwasserbrunnen und Hitzeschutz",
            summary: "Städte und Gemeinden können ab sofort Mittel für öffentliche Trinkbrunnen an Bahnhöfen und Plätzen abrufen.",
            committee: "Umweltausschuss",
            competency_status: "Kommune zuständig (GO NRW)",
            suggested_measure: {
              instrument: "Anfrage",
              title: "Fördermittel für Trinkwasserbrunnen am Bahnhof abrufen",
              summary: "Sachstand zu geeigneten Standorten und Förderquote (80 %) bei der Verwaltung abfragen.",
            },
            library_hits: [{ title: "Kommunalwahlprogramm 2025–2030", is_budget: false }],
          },
        ],
        impulses: [
          {
            topic: "Schulwegsicherheit & Radwege",
            committee: "Bau- und Verkehrsausschuss",
            competency_status: "Eigener Wirkungskreis (GO NRW)",
            suggested_measure: {
              instrument: "Prüfantrag",
              title: "Prüfantrag: Lückenschluss Schulradweg Nordstraße",
              summary: "Abgleich mit Produktkonto 1201.785200 (480.000 EUR Ansatz im Haushalt 2026).",
            },
            budget_hits: [{ level_label: "Haushalt 2026", title: "Produktbereich 12 (Verkehrsflächen)", excerpt: "480.000 EUR für Radwege & Schulwegsicherheit (80 % Landeszuweisung).", is_new: true }],
            paper_hits: [],
          },
          {
            topic: "Sanierung der Schultoiletten",
            committee: "Schul- und Kitaausschuss",
            competency_status: "Pflichtaufgabe Schulträger",
            suggested_measure: {
              instrument: "Anfrage",
              title: "Sachstandsanfrage: Zeitplan Schultoiletten-Sanierung",
              summary: "Umsetzungsstand zum einstimmigen Ratsbeschluss DS 0142/2025 je Grundschule abfragen.",
            },
            budget_hits: [{ level_label: "Haushalt 2026", title: "Produktkonto 0301.524100", excerpt: "Bauunterhaltung Grundschulen & Schultoiletten: 620.000 EUR.", is_new: false }],
            paper_hits: [],
          },
        ],
      },
    };
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        // Heilt ältere Demo-Stände, deren Zufallsdaten auf Silvester, Weihnachten oder Wochenenden fielen
        let healed = false;
        for (const s of parsed.sessions || []) {
          if (s.session_date && (s.id === 1 || s.id === 2)) {
            const dt = new Date(s.session_date + "T12:00:00");
            if (!Number.isNaN(dt.getTime()) && isInvalidCouncilDate(dt)) {
              s.session_date = nextCouncilDayIso(s.id === 1 ? 16 : 28);
              healed = true;
            }
          }
        }
        if (!parsed.demoRole) {
          parsed.demoRole = "vorsitz";
          healed = true;
        }
        if (Array.isArray(parsed.library) && !parsed.library.some((d) => d.is_confidential)) {
          parsed.library.push({
            id: 4,
            first_id: 4,
            pages: 1,
            city: (parsed.profile && parsed.profile.city) || "Kerpen",
            source_type: "vorlage_pdf",
            reference: "DS 0228/2026",
            paper_type: "Sitzungsvorlage (NÖ)",
            title: "DS 0228/2026 – Grundstücksankauf Erweiterungsfläche Grundschule West (Nichtöffentlich § 30 GO)",
            publisher: "Ratsbüro · Vertraulich",
            doc_date: "2026-01-20",
            page_no: 2,
            level: "kommune",
            is_budget: false,
            is_confidential: true,
            fiscal_year: "",
            excerpt: "Nichtöffentliche Vorlage (§ 30 GO): Kaufpreisverhandlung Flurstück 114/8 im Rahmen des Bodenrichtwerts. Streng vertraulich — nur für stimmberechtigte Ratsmitglieder, keine Weitergabe an externe Cloud-KI.",
          });
          healed = true;
        }
        if (healed) saveState(parsed);
        return parsed;
      }
    } catch (_) {}
    const st = defaultState();
    saveState(st);
    return st;
  }

  function saveState(st) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(st));
    } catch (_) {}
  }

  function daysDiff(iso) {
    if (!iso) return null;
    const t = new Date(todayIso() + "T00:00:00");
    const d = new Date(iso + "T00:00:00");
    if (Number.isNaN(d.getTime())) return null;
    return Math.round((d - t) / 86400000);
  }

  function enrichSession(s, motions, deadlineDays) {
    const dSess = daysDiff(s.session_date);
    let dlDate = "";
    let dDl = null;
    let dlState = "ok";
    if (s.session_date) {
      const dObj = new Date(s.session_date + "T00:00:00");
      if (!Number.isNaN(dObj.getTime())) {
        dObj.setDate(dObj.getDate() - (Number(deadlineDays) || 14));
        dlDate = dObj.toISOString().slice(0, 10);
        dDl = daysDiff(dlDate);
        if (dSess < 0) dlState = "vergangen";
        else if (dDl < 0) dlState = "ueberfaellig";
        else if (dDl <= 7) dlState = "bald";
      }
    }
    const attached = motions.filter((m) => Number(m.session_id) === Number(s.id));
    const gcal = `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent(s.title)}&location=${encodeURIComponent(s.location || "")}`;
    return {
      ...s,
      deadline_date: dlDate,
      days_until_session: dSess,
      days_until_deadline: dDl,
      deadline_state: dlState,
      attached_motions: attached,
      google_calendar_url: gcal,
    };
  }

  function enrichMotion(m) {
    const d = daysDiff(m.followup_date);
    let due_state = "offen";
    if (["Umgesetzt", "Abgelehnt"].includes(m.status)) due_state = "erledigt";
    else if (d !== null && d < 0) due_state = "ueberfaellig";
    else if (d !== null && d <= 14) due_state = "bald_faellig";
    else if (d !== null) due_state = "im_zeitplan";
    return { ...m, due_state, comments: m.comments || [] };
  }

  function jsonResp(data, status = 200) {
    return new Response(JSON.stringify(data), {
      status,
      headers: { "Content-Type": "application/json; charset=utf-8" },
    });
  }

  function xmlEsc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&apos;");
  }

  const CRC32_TABLE = (() => {
    const t = new Uint32Array(256);
    for (let i = 0; i < 256; i++) {
      let c = i;
      for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
      t[i] = c >>> 0;
    }
    return t;
  })();

  function crc32Bytes(u8) {
    let c = 0xffffffff;
    for (let i = 0; i < u8.length; i++) c = CRC32_TABLE[(c ^ u8[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }

  function buildStoredZip(entries) {
    const enc = new TextEncoder();
    const parts = [];
    const central = [];
    let offset = 0;
    for (const ent of entries) {
      const nameBytes = enc.encode(ent.name);
      const dataBytes = typeof ent.data === "string" ? enc.encode(ent.data) : ent.data;
      const crc = crc32Bytes(dataBytes);
      const lfh = new Uint8Array(30 + nameBytes.length);
      const lv = new DataView(lfh.buffer);
      lv.setUint32(0, 0x04034b50, true);
      lv.setUint16(4, 20, true);
      lv.setUint16(6, 0x0800, true); // UTF-8 flag
      lv.setUint16(8, 0, true); // STORE
      lv.setUint16(10, 0, true);
      lv.setUint16(12, 0x21, true);
      lv.setUint32(14, crc, true);
      lv.setUint32(18, dataBytes.length, true);
      lv.setUint32(22, dataBytes.length, true);
      lv.setUint16(26, nameBytes.length, true);
      lv.setUint16(28, 0, true);
      lfh.set(nameBytes, 30);
      parts.push(lfh, dataBytes);

      const cdh = new Uint8Array(46 + nameBytes.length);
      const cv = new DataView(cdh.buffer);
      cv.setUint32(0, 0x02014b50, true);
      cv.setUint16(4, 20, true);
      cv.setUint16(6, 20, true);
      cv.setUint16(8, 0x0800, true);
      cv.setUint16(10, 0, true);
      cv.setUint16(12, 0, true);
      cv.setUint16(14, 0x21, true);
      cv.setUint32(16, crc, true);
      cv.setUint32(20, dataBytes.length, true);
      cv.setUint32(24, dataBytes.length, true);
      cv.setUint16(28, nameBytes.length, true);
      cv.setUint16(30, 0, true);
      cv.setUint16(32, 0, true);
      cv.setUint16(34, 0, true);
      cv.setUint16(36, 0, true);
      cv.setUint32(38, 0, true);
      cv.setUint32(42, offset, true);
      cdh.set(nameBytes, 46);
      central.push(cdh);
      offset += lfh.length + dataBytes.length;
    }
    const cdSize = central.reduce((a, b) => a + b.length, 0);
    const eocd = new Uint8Array(22);
    const ev = new DataView(eocd.buffer);
    ev.setUint32(0, 0x06054b50, true);
    ev.setUint16(8, entries.length, true);
    ev.setUint16(10, entries.length, true);
    ev.setUint32(12, cdSize, true);
    ev.setUint32(16, offset, true);
    const total = offset + cdSize + 22;
    const out = new Uint8Array(total);
    let pos = 0;
    for (const p of [...parts, ...central, eocd]) {
      out.set(p, pos);
      pos += p.length;
    }
    return out;
  }

  function renderRunsXml(line, baseSizeHalfPt = 22, colorHex = "162231") {
    const chunks = String(line || "").split(/(\*\*[^*]+\*\*)/g).filter(Boolean);
    if (!chunks.length) return `<w:r><w:t></w:t></w:r>`;
    return chunks
      .map((ch) => {
        const isBold = ch.startsWith("**") && ch.endsWith("**") && ch.length > 4;
        const txt = isBold ? ch.slice(2, -2) : ch;
        return `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>${isBold ? "<w:b/>" : ""}<w:color w:val="${colorHex}"/><w:sz w:val="${baseSizeHalfPt}"/></w:rPr><w:t xml:space="preserve">${xmlEsc(txt)}</w:t></w:r>`;
      })
      .join("");
  }

  function buildRealDocxBytes(markdownText, meta, profile) {
    const prof = profile || {};
    const faction = (meta && meta.faction_name) || prof.faction_name || "Ratsfraktion Musterstadt";
    const city = (meta && meta.city) || prof.city || "Kerpen";
    const council = (meta && meta.council_type) || prof.council_type || "Rat der Stadt";
    const addr = prof.letterhead_address || `${council} ${city}`;
    const signatory = prof.signatory_name || faction;
    const dateDe = new Date().toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });

    const paras = [];
    // Ruhiger Fraktions-Briefkopf (seriöse Linie statt gelber Dekobalken)
    paras.push(
      `<w:p><w:pPr><w:spacing w:before="0" w:after="40"/></w:pPr>` +
        `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:color w:val="1B3B5F"/><w:sz w:val="26"/></w:rPr><w:t>${xmlEsc(faction.toUpperCase())}</w:t></w:r></w:p>`
    );
    paras.push(
      `<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="6" w:color="B8B1A3"/></w:pBdr><w:spacing w:before="0" w:after="180"/></w:pPr>` +
        `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="526071"/><w:sz w:val="19"/></w:rPr><w:t xml:space="preserve">${xmlEsc(`${council} ${city} · ${addr}`)}</w:t></w:r></w:p>`
    );
    paras.push(
      `<w:p><w:pPr><w:jc w:val="right"/><w:spacing w:before="40" w:after="200"/></w:pPr>` +
        `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="526071"/><w:sz w:val="20"/></w:rPr><w:t>${xmlEsc(`${city}, den ${dateDe}`)}</w:t></w:r></w:p>`
    );

    const lines = String(markdownText || "").split(/\r?\n/);
    for (const raw of lines) {
      const trimmed = raw.trim();
      if (!trimmed) {
        paras.push(`<w:p><w:pPr><w:spacing w:before="0" w:after="80"/></w:pPr></w:p>`);
        continue;
      }
      if (trimmed.startsWith("# ")) {
        const h1 = trimmed.replace(/^#\s+/, "");
        paras.push(
          `<w:p><w:pPr><w:spacing w:before="120" w:after="160"/></w:pPr>` +
            `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:color w:val="1B3B5F"/><w:sz w:val="32"/></w:rPr><w:t>${xmlEsc(h1)}</w:t></w:r></w:p>`
        );
      } else if (trimmed.startsWith("## ") || trimmed.startsWith("### ")) {
        const h2 = trimmed.replace(/^#{2,3}\s+/, "");
        paras.push(
          `<w:p><w:pPr><w:spacing w:before="180" w:after="80"/></w:pPr>` +
            `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:color w:val="1B3B5F"/><w:sz w:val="25"/></w:rPr><w:t>${xmlEsc(h2)}</w:t></w:r></w:p>`
        );
      } else if (/^([-*•]|\d+\.)\s+/.test(trimmed)) {
        const prefixMatch = trimmed.match(/^([-*•]|\d+\.)\s+/);
        const bullet = /^\d+\./.test(prefixMatch[1]) ? `${prefixMatch[1]} ` : "• ";
        const rest = trimmed.slice(prefixMatch[0].length);
        paras.push(
          `<w:p><w:pPr><w:ind w:left="360"/><w:spacing w:before="40" w:after="80"/></w:pPr>` +
            `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:color w:val="1B3B5F"/><w:sz w:val="22"/></w:rPr><w:t xml:space="preserve">${xmlEsc(bullet)}</w:t></w:r>` +
            `${renderRunsXml(rest, 22, "162231")}</w:p>`
        );
      } else {
        const cleanLine = trimmed.replace(/^\*([^*]+)\*$/, "$1");
        paras.push(
          `<w:p><w:pPr><w:spacing w:before="40" w:after="120" w:line="300" w:lineRule="auto"/></w:pPr>${renderRunsXml(cleanLine, 22, "162231")}</w:p>`
        );
      }
    }

    if (signatory && !String(markdownText || "").includes(signatory)) {
      paras.push(
        `<w:p><w:pPr><w:spacing w:before="320" w:after="40"/></w:pPr>` +
          `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="526071"/><w:sz w:val="20"/></w:rPr><w:t>Mit freundlichen Grüßen</w:t></w:r></w:p>`
      );
      paras.push(
        `<w:p><w:pPr><w:spacing w:before="160" w:after="60"/></w:pPr>` +
          `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:color w:val="162231"/><w:sz w:val="22"/></w:rPr><w:t>${xmlEsc(signatory)}</w:t></w:r></w:p>`
      );
    }

    const docXml =
      `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
      `<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>` +
      paras.join("") +
      `<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417"/></w:sectPr>` +
      `</w:body></w:document>`;

    const contentTypesXml =
      `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
      `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">` +
      `<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>` +
      `<Default Extension="xml" ContentType="application/xml"/>` +
      `<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>` +
      `</Types>`;

    const relsXml =
      `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
      `<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">` +
      `<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>` +
      `</Relationships>`;

    const zipBytes = buildStoredZip([
      { name: "[Content_Types].xml", data: contentTypesXml },
      { name: "_rels/.rels", data: relsXml },
      { name: "word/document.xml", data: docXml },
    ]);
    return zipBytes;
  }

  function buildRealDocxResponse(filename, markdownText, meta, profile) {
    const zipBytes = buildRealDocxBytes(markdownText, meta, profile);
    return new Response(zipBytes, {
      status: 200,
      headers: {
        "Content-Type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "Content-Disposition": `attachment; filename="${filename}"`,
      },
    });
  }

  function triggerBlobDownload(bytesOrText, filename, mimeType) {
    const blob = new Blob([bytesOrText], { type: mimeType });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1500);
  }

  function buildCalendarIcsText(st) {
    const dlDays = Number(st.profile.motion_deadline_days) || 14;
    const lines = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//RatUndTat Kommunal//Sitzungskalender//DE",
      "CALSCALE:GREGORIAN",
    ];
    for (const s of st.sessions || []) {
      const dt = String(s.session_date || "").replace(/-/g, "");
      if (dt.length !== 8) continue;
      const tm = String(s.start_time || "18:00").replace(":", "") + "00";
      lines.push(
        "BEGIN:VEVENT",
        `UID:session-${s.id}@ratundtat.local`,
        `DTSTART:${dt}T${tm}`,
        `SUMMARY:${s.title} (${st.profile.city})`,
        `LOCATION:${s.location || ""}`,
        `DESCRIPTION:Tagesordnungspunkte: ${(s.agenda_items || []).length}`,
        "END:VEVENT"
      );
      const dObj = new Date(s.session_date + "T00:00:00");
      if (!Number.isNaN(dObj.getTime())) {
        dObj.setDate(dObj.getDate() - dlDays);
        const dlDt = dObj.toISOString().slice(0, 10).replace(/-/g, "");
        lines.push(
          "BEGIN:VEVENT",
          `UID:deadline-${s.id}@ratundtat.local`,
          `DTSTART;VALUE=DATE:${dlDt}`,
          `SUMMARY:Antragsfrist: ${s.title}`,
          `DESCRIPTION:Letzter Tag zur Antragseinreichung (${dlDays} Tage vor Sitzung laut Geschäftsordnung).`,
          "END:VEVENT"
        );
      }
    }
    lines.push("END:VCALENDAR");
    return lines.join("\r\n");
  }

  // Fängt direkte Download-Links (<a href="/api/...">) in der statischen GitHub-Pages-Demo ab
  document.addEventListener("click", (ev) => {
    const link = ev.target && ev.target.closest ? ev.target.closest('a[href^="/api/"]') : null;
    if (!link) return;
    const href = link.getAttribute("href") || "";
    ev.preventDefault();
    const st = loadState();
    const prof = st.profile || {};

    if (href.startsWith("/api/info/vorstand-infoblatt.docx")) {
      const md =
        `# Infoblatt für den Fraktionsvorstand: RatUndTat Kommunal\n\n` +
        `## 1. Zweck & Nutzen im Fraktionsalltag\n` +
        `- **Unterschriftsreife Anträge & Anfragen:** Auf Fraktions-Briefpapier als Word-Datei (.docx) mit festen Quellenverweisen [Q1].\n` +
        `- **Sitzungs-Spickzettel für Rat & Ausschuss:** Alle Tagesordnungspunkte, Voten und Redner/innen auf Laptop, Tablet und Smartphone.\n` +
        `- **Verwaltungsvorlagen in Sekunden gegenlesen:** Folgekosten, Fristen und 5 konkrete Ausschuss-Fragen.\n\n` +
        `## 2. Datenschutz & Schutz nichtöffentlicher Unterlagen (§ 30 GO)\n` +
        `- **Technischer NÖ-Schutz:** Nichtöffentliche Sitzungsvorlagen werden automatisch erkannt und niemals an externe Cloud-KI gesendet.\n` +
        `- **DSGVO-Schwärzung:** Namen, Telefonnummern und E-Mail-Adressen aus Bürgeranfragen werden automatisch unkenntlich gemacht.\n` +
        `- **Kein Datenverlust bei Amtswechsel:** Vollständiges Übergabe-Paket (.zip) mit einem Klick exportierbar.`;
      const bytes = buildRealDocxBytes(md, { city: prof.city, faction_name: prof.faction_name, council_type: prof.council_type }, prof);
      triggerBlobDownload(bytes, "RatUndTat-Vorstand-Infoblatt.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document");
      return;
    }

    if (href.startsWith("/api/calendar/export.ics")) {
      triggerBlobDownload(buildCalendarIcsText(st), `Sitzungskalender-${prof.city || "Fraktion"}.ics`, "text/calendar;charset=utf-8");
      return;
    }

    if (href.startsWith("/api/backup/handover.zip") || href.startsWith("/api/backup/zip")) {
      if (isSachkundigRole(st)) {
        window.alert("Rollenvorschau (§ 30 GO): Das vollständige Übergabe-Paket ist nur für Fraktionsvorsitz oder Geschäftsführung freigegeben.");
        return;
      }
      const reportMd =
        `# Übergabebericht – ${prof.faction_name || "Ratsfraktion"} (${prof.city || "Kommune"})\n\n` +
        `## 1. Eckdaten & Geschäftsordnung\n` +
        `- **Gremium:** ${prof.council_type || "Rat der Stadt"} ${prof.city || ""}\n` +
        `- **Antragsfrist laut Geschäftsordnung:** ${prof.motion_deadline_days || 14} Tage vor Sitzung\n` +
        `- **Unterschriftszeile:** ${prof.signatory_name || "–"}\n\n` +
        `## 2. Laufende Anträge & Wiedervorlagen (${(st.motions || []).length})\n` +
        (st.motions || []).map((m) => `- **${m.title}** [${m.motion_type} · Status: ${m.status}${m.owner ? " · Zuständig: " + m.owner : ""}]`).join("\n") +
        `\n\n## 3. Nächste Sitzungen (${(st.sessions || []).length})\n` +
        (st.sessions || []).map((s) => `- **${s.session_date} (${s.start_time || "18:00"} Uhr): ${s.title}** – ${(s.agenda_items || []).length} TOPs`).join("\n") +
        `\n\n## 4. Offene Aufgaben (${(st.tasks || []).filter((t) => !t.done).length})\n` +
        (st.tasks || []).filter((t) => !t.done).map((t) => `- ${t.title}${t.assignee ? " (" + t.assignee + ")" : ""}`).join("\n");
      const docxBytes = buildRealDocxBytes(reportMd, { city: prof.city, faction_name: prof.faction_name, council_type: prof.council_type }, prof);
      const csvEsc = (v) => `"${String(v || "").replace(/"/g, '""')}"`;
      const motionsCsv =
        "\uFEFFID;Titel;Typ;Status;Ausschuss;Zustaendig;Wiedervorlage\r\n" +
        (st.motions || []).map((m) => [m.id, m.title, m.motion_type, m.status, m.committee, m.owner, m.followup_date].map(csvEsc).join(";")).join("\r\n");
      const sessionsCsv =
        "\uFEFFID;Datum;Uhrzeit;Gremium;Ort;Anzahl_TOPs\r\n" +
        (st.sessions || []).map((s) => [s.id, s.session_date, s.start_time, s.title, s.location, (s.agenda_items || []).length].map(csvEsc).join(";")).join("\r\n");
      const zipBytes = buildStoredZip([
        { name: "01-Uebergabebericht-Fraktion.docx", data: docxBytes },
        { name: "02-Laufende-Antraege.csv", data: motionsCsv },
        { name: "03-Sitzungen.csv", data: sessionsCsv },
        { name: "04-Sitzungskalender.ics", data: buildCalendarIcsText(st) },
      ]);
      triggerBlobDownload(zipBytes, `Uebergabe-Paket-${prof.city || "Fraktion"}.zip`, "application/zip");
      return;
    }

    if (href.startsWith("/api/supabase/schema")) {
      const sql = "-- RatUndTat Kommunal – Mandantenfähiges Datenbank-Schema (Auszug für IT-Betreuung)\nCREATE TABLE IF NOT EXISTS factions (id TEXT PRIMARY KEY, name TEXT NOT NULL, city TEXT);\n";
      triggerBlobDownload(sql, "ratundtat-schema.sql", "text/plain;charset=utf-8");
    }
  });

  const DEMO_OFFICE_TITLES = new Set([
    "bürgermeister", "bürgermeisterin", "oberbürgermeister", "oberbürgermeisterin",
    "landrat", "landrätin", "stadtrat", "stadträtin", "gemeinderat", "gemeinderätin",
    "ratsmitglied", "vorsitzende", "vorsitzender", "beigeordnete", "beigeordneter",
    "kämmerer", "kämmerin", "dezernent", "dezernentin", "kollege", "kollegin", "kollegen",
  ]);

  function anonymizeDemoPii(rawText) {
    let count = 0;
    let cleaned = String(rawText || "")
      .replace(/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g, () => { count += 1; return "[E-MAIL GESCHWÄRZT]"; })
      .replace(/\b[A-Z]{2}\d{2}(?:\s?\d{4}){4,5}(?:\s?\d{1,2})?\b/g, () => { count += 1; return "[IBAN GESCHWÄRZT]"; })
      .replace(/\b(Steuer-?ID|Steueridentifikationsnummer|IdNr\.?)\s*[:\-]?\s*(?:\d[\s\-]?){11}\b/gi, (_, lbl) => { count += 1; return `${lbl}: [STEUER-ID GESCHWÄRZT]`; })
      .replace(/(?<!\d)(?:\+49|0049|0)\s*(?:\(0\)\s*)?(?:\(\d{2,5}\)|\d{2,5})(?:[\s/\-]+\d{2,9}){1,4}(?!\d)/g, (m) => {
        if (/^\d{4}[\-/]\d{2,4}$/.test(m.trim())) return m;
        count += 1;
        return "[TELEFON GESCHWÄRZT]";
      })
      .replace(/((?:mit\s+freundlichen\s+grüßen|freundliche\s+grüße|viele\s+grüße|herzliche\s+grüße|hochachtungsvoll|mfg)[,!]?[ \t]*\r?\n[ \t]*)((?:(?:Dr\.|Prof\.)\s+)*[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*(?:[ \t]+[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*){1,2})(?![A-Za-zÄÖÜäöüß])/gi, (full, g1, g2) => {
        if (g2.split(/\s+/).some((w) => DEMO_OFFICE_TITLES.has(w.toLowerCase()) || /fraktion/i.test(w))) return full;
        count += 1;
        return `${g1}[NAME GESCHWÄRZT]`;
      })
      .replace(/\b(mein\s+Name\s+ist|ich\s+heiße)\s+((?:(?:Dr\.|Prof\.)\s+)*[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*(?:[ \t]+[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*){0,2})(?![A-Za-zÄÖÜäöüß])/gi, (_, pfx) => {
        count += 1;
        return `${pfx} [NAME GESCHWÄRZT]`;
      })
      .replace(/\b(Herr|Herrn|Frau|Familie)\s+((?:(?:Dr\.|Prof\.|Dipl\.-Ing\.)\s+)*(?:(?:von|van|de)\s+)?[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*(?:[ \t]+[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*){0,2})(?![A-Za-zÄÖÜäöüß])/g, (full, sal, captured) => {
        const fw = (captured.trim().split(/\s+/)[0] || "").toLowerCase().replace(/[.,;:]/g, "");
        if (DEMO_OFFICE_TITLES.has(fw)) return full;
        count += 1;
        return `${sal} [NAME GESCHWÄRZT]`;
      })
      .replace(/(?:\b(?:Am|An\s+der|An\s+den|Auf\s+dem|Auf\s+der|Im|In\s+der|Zum|Zur)\s+[A-ZÄÖÜ][a-zäöüß\-]{2,}(?:[ \t]+[A-ZÄÖÜ][a-zäöüß\-]{2,})?[ \t]+\d{1,4}[a-zA-Z]?\b|\b[A-ZÄÖÜ][a-zäöüß\-]{2,}(?:(?:[ \t]+[A-ZÄÖÜ][a-zäöüß\-]{2,})?[ \t]+(?:Straße|Strasse|Str\.|Weg|Allee|Platz|Gasse|Ring|Damm|Ufer|Markt)|(?:straße|strasse|str\.|weg|allee|platz|gasse|ring|damm|ufer|markt))[ \t]+\d{1,4}[a-zA-Z]?\b)/g, () => {
        count += 1;
        return "[ADRESSE GESCHWÄRZT]";
      })
      .replace(/\b\d{5}[ \t]+[A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-]{2,}\b/g, () => { count += 1; return "[ADRESSE GESCHWÄRZT]"; })
      .replace(/\b(geb\.|geboren\s+am|geburtsdatum\s*:?)\s*(\d{1,2}\.\d{1,2}\.(?:19|20)\d{2}|\d{1,2}\.\d{1,2}\.\d{2})\b/gi, (_, lbl) => { count += 1; return `${lbl} [DATUM GESCHWÄRZT]`; })
      .replace(/\b[A-ZÄÖÜ]{1,3}-[A-Z]{1,2}\s?\d{1,4}[EH]?\b/g, () => { count += 1; return "[KENNZEICHEN GESCHWÄRZT]"; });
    return { cleaned, count };
  }

  function detectDemoNonPublic(rawText, explicitFlag) {
    if (explicitFlag) return true;
    const norm = String(rawText || "").replace(/-\s*[\r\n]+\s*/g, "");
    return /(?:\bnicht[\s\-]*öffentlich\w*|\bnö(?:\s*-\s*teil|\s+vorlage\w*|\s+sitzung\w*)?\b|\(\s*nö\s*\)|\bvertraulich\w*|\bverschwiegenheit\w*|(?:§|\bparagraf\w*)\s*(?:30|48\s*abs\.?\s*2|20|52)\b)/i.test(norm);
  }

  function isSachkundigRole(st) {
    return (st && st.demoRole) === "sachkundig";
  }

  function applyRoleToSession(s, st) {
    if (!isSachkundigRole(st)) {
      return { ...s, non_public_hidden_count: 0 };
    }
    const allItems = s.agenda_items || [];
    const visible = allItems.filter((a) => !a.is_non_public);
    return {
      ...s,
      agenda_items: visible,
      non_public_hidden_count: allItems.length - visible.length,
    };
  }

  function filterLibraryForRole(items, st) {
    const arr = items || [];
    if (!isSachkundigRole(st)) return { visible: arr, hiddenCount: 0 };
    const visible = arr.filter((d) => !d.is_confidential);
    return { visible, hiddenCount: arr.length - visible.length };
  }

  function syncDemoRoleBanner(role) {
    const cur = role === "sachkundig" ? "sachkundig" : "vorsitz";
    document.querySelectorAll("[data-demo-role]").forEach((btn) => {
      const isAct = btn.getAttribute("data-demo-role") === cur;
      btn.setAttribute("aria-pressed", isAct ? "true" : "false");
    });
  }

  window.__getRatUndTatDemoRole = function () {
    return loadState().demoRole || "vorsitz";
  };

  window.__setRatUndTatDemoRole = function (role) {
    const next = role === "sachkundig" ? "sachkundig" : "vorsitz";
    const st = loadState();
    st.demoRole = next;
    saveState(st);
    syncDemoRoleBanner(next);
    window.dispatchEvent(new CustomEvent("ratundtat:demo-role-changed", { detail: { role: next } }));
  };

  document.addEventListener("DOMContentLoaded", () => {
    syncDemoRoleBanner(loadState().demoRole || "vorsitz");
  });

  window.__resetRatUndTatDemo = function () {
    try {
      const fresh = defaultState();
      saveState(fresh);
      localStorage.removeItem("ratspilot_draft_autosave_v1");
      localStorage.removeItem("ratundtat_tour_seen");
      sessionStorage.setItem("ratspilot_guest", "1");
    } catch (_) {}
    window.location.reload();
  };

  const BUNDESLAENDER = [
    { code: "NW", name: "Nordrhein-Westfalen", law_short: "GO NRW" },
    { code: "BY", name: "Bayern", law_short: "BayGO" },
    { code: "BW", name: "Baden-Württemberg", law_short: "GemO BW" },
    { code: "NI", name: "Niedersachsen", law_short: "NKomVG" },
    { code: "HE", name: "Hessen", law_short: "HGO" },
    { code: "RP", name: "Rheinland-Pfalz", law_short: "GemO RP" },
    { code: "SN", name: "Sachsen", law_short: "SächsGemO" },
    { code: "SH", name: "Schleswig-Holstein", law_short: "GO SH" },
    { code: "BB", name: "Brandenburg", law_short: "BbgKVerf" },
    { code: "TH", name: "Thüringen", law_short: "ThürKO" },
    { code: "ST", name: "Sachsen-Anhalt", law_short: "KVG LSA" },
    { code: "MV", name: "Mecklenburg-Vorpommern", law_short: "KV M-V" },
    { code: "SL", name: "Saarland", law_short: "KSVG" },
    { code: "BE", name: "Berlin", law_short: "BezVG" },
    { code: "HH", name: "Hamburg", law_short: "BezVG HH" },
    { code: "HB", name: "Bremen", law_short: "Ortsgesetz" },
  ];

  const PARTIES = [
    { id: "", label: "Überparteilich / Neutral" },
    { id: "cdu_csu", label: "CDU / CSU" },
    { id: "spd", label: "SPD" },
    { id: "gruene", label: "Bündnis 90 / Die Grünen" },
    { id: "fdp", label: "FDP" },
    { id: "freie_waehler", label: "Freie Wähler / UWG" },
    { id: "eigene_liste", label: "Eigene lokale Liste" },
  ];

  const MUNIS = [
    { name: "Kerpen", state: "NW", state_code: "NW", state_name: "Nordrhein-Westfalen", kind: "Stadt", council: "Rat der Stadt" },
    { name: "Rhein-Erft-Kreis", state: "NW", state_code: "NW", state_name: "Nordrhein-Westfalen", kind: "Kreis", council: "Kreistag" },
    { name: "Köln", state: "NW", state_code: "NW", state_name: "Nordrhein-Westfalen", kind: "Stadt", council: "Rat der Stadt" },
    { name: "Bonn", state: "NW", state_code: "NW", state_name: "Nordrhein-Westfalen", kind: "Stadt", council: "Rat der Stadt" },
    { name: "Düsseldorf", state: "NW", state_code: "NW", state_name: "Nordrhein-Westfalen", kind: "Stadt", council: "Rat der Stadt" },
    { name: "Münster", state: "NW", state_code: "NW", state_name: "Nordrhein-Westfalen", kind: "Stadt", council: "Rat der Stadt" },
    { name: "München", state: "BY", state_code: "BY", state_name: "Bayern", kind: "Stadt", council: "Stadtrat" },
    { name: "Nürnberg", state: "BY", state_code: "BY", state_name: "Bayern", kind: "Stadt", council: "Stadtrat" },
    { name: "Freiburg im Breisgau", state: "BW", state_code: "BW", state_name: "Baden-Württemberg", kind: "Stadt", council: "Gemeinderat" },
    { name: "Stuttgart", state: "BW", state_code: "BW", state_name: "Baden-Württemberg", kind: "Stadt", council: "Gemeinderat" },
    { name: "Frankfurt am Main", state: "HE", state_code: "HE", state_name: "Hessen", kind: "Stadt", council: "Stadtverordnetenversammlung" },
    { name: "Hannover", state: "NI", state_code: "NI", state_name: "Niedersachsen", kind: "Stadt", council: "Rat der Stadt" },
    { name: "Mainz", state: "RP", state_code: "RP", state_name: "Rheinland-Pfalz", kind: "Stadt", council: "Stadtrat" },
    { name: "Leipzig", state: "SN", state_code: "SN", state_name: "Sachsen", kind: "Stadt", council: "Stadtrat" },
    { name: "Kiel", state: "SH", state_code: "SH", state_name: "Schleswig-Holstein", kind: "Stadt", council: "Ratsversammlung" },
  ];

  const origFetch = window.fetch.bind(window);
  window.fetch = async function (input, init) {
    const urlStr = typeof input === "string" ? input : (input && input.url) || "";
    if (!urlStr.startsWith("/api/")) return origFetch(input, init);

    const method = ((init && init.method) || "GET").toUpperCase();
    const u = new URL(urlStr, window.location.origin);
    const path = u.pathname;
    let body = {};
    if (init && init.body && typeof init.body === "string") {
      try { body = JSON.parse(init.body); } catch (_) {}
    }

    const st = loadState();
    const dlDays = st.profile.motion_deadline_days || 14;

    if (path === "/api/health") return jsonResp({ status: "ok", mode: "github-pages-demo" });

    if (path === "/api/config") {
      return jsonResp({
        bundeslaender: BUNDESLAENDER,
        parties: PARTIES,
        party_profiles: PARTIES,
        municipalities: MUNIS,
        profile: { ...st.profile, completeness: { percent: 85, missing: [] } },
        glossary: [
          { term: "Prüfantrag", explanation: "Beauftragt die Verwaltung, eine Maßnahme fachlich, rechtlich und finanziell zu prüfen und dem Fachausschuss beschlussreif vorzulegen." },
          { term: "Nichtöffentlich (NÖ)", explanation: "Beratungspunkte nach § 30 GO (z. B. Grundstücks-, Vertrags- oder Personalfragen), die der gesetzlichen Verschwiegenheitspflicht unterliegen." },
          { term: "Wiedervorlage", explanation: "Termin, ab dem die Fraktion kontrolliert, ob ein gefasster Ratsbeschluss von der Verwaltung tatsächlich umgesetzt wurde." },
          { term: "Eigener Wirkungskreis", explanation: "Angelegenheiten der örtlichen Gemeinschaft (Art. 28 Abs. 2 GG), über die der Rat in eigener Verantwortung entscheiden kann." },
        ],
      });
    }

    if (path === "/api/auth/me") {
      if (st.demoAuthUser) {
        return jsonResp({
          authenticated: true,
          provider: "demo",
          user: st.demoAuthUser,
          faction: { id: "gh-demo", name: st.profile.faction_name, invite_code: "FRK-DEMO26" },
          members: [{ id: "u1", name: st.demoAuthUser.name, email: st.demoAuthUser.email, role: "admin" }],
        });
      }
      return jsonResp({ authenticated: false, provider: "demo", user: null, faction: null });
    }
    if ((path === "/api/auth/login" || path === "/api/auth/register") && method === "POST") {
      const email = String(body.email || "demo@fraktion.de").trim() || "demo@fraktion.de";
      const name = String(body.name || email.split("@")[0] || "Fraktionsmitglied").trim();
      if (body.faction_name) st.profile.faction_name = String(body.faction_name).trim();
      st.demoAuthUser = { id: "u1", name, email, role: "admin" };
      saveState(st);
      return jsonResp({
        authenticated: true,
        token: "gh-demo-token",
        provider: "demo",
        user: st.demoAuthUser,
        faction: { id: "gh-demo", name: st.profile.faction_name, invite_code: "FRK-DEMO26" },
        members: [{ id: "u1", name, email, role: "admin" }],
      });
    }
    if (path === "/api/auth/logout" && method === "POST") {
      delete st.demoAuthUser;
      saveState(st);
      return jsonResp({ ok: true });
    }
    if (path === "/api/settings") {
      st.appSettings = st.appSettings || { default_framing: "aus", font_scale: "normal", default_auto_archive: true, default_auto_save_pdf: true, auth_mode: "local", supabase_url: "", supabase_configured: false };
      if (method === "PUT") {
        st.appSettings = { ...st.appSettings, ...body };
        saveState(st);
      }
      return jsonResp(st.appSettings);
    }
    if (path === "/api/saas/status") {
      return jsonResp({
        require_auth: false,
        auth_mode: "demo",
        supabase_configured: false,
        central_llm: { configured: false, provider: "local", label: "Interaktive Browser-Demo (lokal)" },
        tenant: { authenticated: false, faction_id: "gh-demo", faction_name: st.profile.faction_name },
        usage: { used_this_month: 0, monthly_limit: 500 },
      });
    }

    if (path === "/api/profile") {
      if (method === "PUT") {
        st.profile = { ...st.profile, ...body, extended: { ...(st.profile.extended || {}), ...(body.extended || {}) } };
        saveState(st);
      }
      return jsonResp({ ...st.profile, completeness: { percent: 85, missing: [] } });
    }

    if (path === "/api/detect-state") {
      const c = (u.searchParams.get("city") || "").toLowerCase();
      const found = MUNIS.find((m) => m.name.toLowerCase().includes(c));
      const bl = BUNDESLAENDER.find((b) => b.code === (found ? found.state : st.profile.state_code)) || BUNDESLAENDER[0];
      return jsonResp({
        detected: !!found,
        state_code: bl.code,
        state_name: bl.name,
        law_short: bl.law_short,
        council_type: found ? found.council : st.profile.council_type,
      });
    }

    if (path === "/api/onboarding/auto-setup" && method === "POST") {
      const chosenCity = String(body.city || st.profile.city || "Kerpen").trim();
      const foundMuni = MUNIS.find((m) => m.name.toLowerCase() === chosenCity.toLowerCase());
      const chosenState = body.state_code || (foundMuni ? foundMuni.state : st.profile.state_code) || "NW";
      const bl = BUNDESLAENDER.find((b) => b.code === chosenState) || BUNDESLAENDER[0];
      const chosenCouncil = foundMuni ? foundMuni.council : (st.profile.council_type || "Rat der Stadt");
      st.profile.city = chosenCity;
      st.profile.state_code = bl.code;
      st.profile.council_type = chosenCouncil;
      if (!st.profile.faction_name || /Musterstadt|vor Ort/i.test(st.profile.faction_name)) {
        st.profile.faction_name = `Ratsfraktion ${chosenCity}`;
      }
      st.profile.letterhead_address = `Rathaus · ${chosenCity}`;
      if (body.party_id) {
        st.profile.extended = { ...(st.profile.extended || {}), partei: body.party_id };
      }
      (st.sessions || []).forEach((s) => { s.city = chosenCity; });
      (st.motions || []).forEach((m) => { m.city = chosenCity; m.council_type = chosenCouncil; });
      (st.library || []).forEach((d) => { d.city = chosenCity; });
      if (st.briefing) {
        st.briefing.city = chosenCity;
        if (st.briefing.meta) st.briefing.meta.city = chosenCity;
      }
      saveState(st);
      return jsonResp({
        ok: true,
        city: chosenCity,
        state_code: bl.code,
        message: `Arbeitsplatz für ${chosenCity} eingerichtet ✓`,
        steps: [`${bl.law_short} (${bl.name}) aktiviert`, "Briefkopf & Unterlagen aktualisiert", "Sitzungen & Schnelllinks angepasst"],
      });
    }

    if (path === "/api/oparl/resolve") {
      const c = (u.searchParams.get("city") || "").toLowerCase();
      if (c.includes("kerpen") || c.includes("köln") || c.includes("münster") || c.includes("münchen") || c.includes("freiburg")) {
        return jsonResp({ found: true, label: `Ratsportal ${u.searchParams.get("city")}`, system_url: "https://kerpen.ratsinfomanagement.net/webservice/oparl/v1.1/system" });
      }
      return jsonResp({ found: false, system_url: "" });
    }

    if (path === "/api/demo/seed-showcase") {
      if (body.force) {
        const fresh = defaultState();
        saveState(fresh);
        return jsonResp({ seeded: true, message: "Muster-Fraktion mit Sitzungen, TOPs, Anträgen, Aufgaben & Kontakten neu geladen ✓" });
      }
      return jsonResp({ seeded: true, message: "Muster-Fraktion bereit ✓" });
    }

    if (path === "/api/overview/week") {
      const sessions = st.sessions.map((s) => applyRoleToSession(enrichSession(s, st.motions, dlDays), st));
      const motions = st.motions.map(enrichMotion);
      const openTasks = st.tasks.filter((t) => !t.done);
      const upcoming = sessions.filter((s) => s.days_until_session !== null && s.days_until_session >= 0);
      const urgentDl = upcoming.filter((s) => s.days_until_deadline !== null && s.days_until_deadline >= 0 && s.days_until_deadline <= 14);
      const expiredDl = upcoming.filter((s) => s.days_until_deadline !== null && s.days_until_deadline < 0);
      const dueM = motions.filter((m) => ["ueberfaellig", "bald_faellig"].includes(m.due_state));
      const openD = motions.filter((m) => ["Entwurf", "In Abstimmung", "Freigegeben"].includes(m.status));
      const hints = [];
      if (dueM.length) hints.push({ kind: "due_motion", level: "danger", text: `${dueM.length === 1 ? "1 Vorgang hat" : dueM.length + " Vorgänge haben"} das Wiedervorlage-Datum erreicht — Sachstand bei der Verwaltung abfragen.`, target_mode: "tracker", action_label: "Sachstand prüfen" });
      if (expiredDl.length) hints.push({ kind: "expired_deadline", level: "warn", text: `Bei ${expiredDl.length === 1 ? "einer anstehenden Sitzung" : expiredDl.length + " anstehenden Sitzungen"} ist die reguläre Antragsfrist abgelaufen (Anfrage oder Dringlichkeit prüfen).`, target_mode: "kalender", action_label: "Sitzung prüfen" });
      return jsonResp({
        today: todayIso(),
        profile_summary: { city: st.profile.city, state_code: st.profile.state_code, council_type: st.profile.council_type, faction_name: st.profile.faction_name, motion_deadline_days: dlDays },
        has_items: true,
        upcoming_sessions: upcoming,
        urgent_deadlines: urgentDl,
        expired_deadlines: expiredDl,
        due_motions: dueM,
        open_drafts: openD,
        submitted_motions: motions.filter((m) => ["Eingereicht", "Im Ausschuss"].includes(m.status)),
        open_tasks: openTasks,
        hints,
        checklist: { completed_count: 3, total_count: 6, percent: 50 },
        latest_briefing: st.briefing,
        counts: { sessions: upcoming.length, deadlines: urgentDl.length, expired_deadlines: expiredDl.length, due_motions: dueM.length, open_drafts: openD.length, contacts: st.contacts.length, open_tasks: openTasks.length },
      });
    }

    if (path === "/api/calendar/sessions" && method === "GET") {
      return jsonResp({
        count: st.sessions.length,
        demo_role: st.demoRole || "vorsitz",
        items: st.sessions.map((s) => applyRoleToSession(enrichSession(s, st.motions, dlDays), st)),
      });
    }
    if (path === "/api/calendar/sessions" && method === "POST") {
      const ns = { id: ++st.nextId, city: st.profile.city, title: body.title || "Neue Sitzung", committee: body.title || "Gremium", session_date: body.session_date || addDaysIso(14), start_time: body.start_time || "18:00", location: body.location || "", notes: body.notes || "", attendance_notes: "", agenda_items: [] };
      st.sessions.push(ns);
      saveState(st);
      return jsonResp(enrichSession(ns, st.motions, dlDays));
    }
    const sessMatch = path.match(/^\/api\/calendar\/sessions\/(\d+)$/);
    if (sessMatch) {
      const sid = Number(sessMatch[1]);
      if (method === "PATCH") {
        const s = st.sessions.find((x) => x.id === sid);
        if (!s) return jsonResp({ detail: "Sitzung nicht gefunden." }, 404);
        if (isSachkundigRole(st) && Array.isArray(body.agenda_items)) {
          const preservedNo = (s.agenda_items || []).filter((a) => a.is_non_public);
          const publicOnly = body.agenda_items.filter((a) => !a.is_non_public).map((a) => ({ ...a, is_non_public: false }));
          Object.assign(s, { ...body, agenda_items: [...publicOnly, ...preservedNo] });
        } else {
          Object.assign(s, body);
        }
        saveState(st);
        return jsonResp(applyRoleToSession(enrichSession(s, st.motions, dlDays), st));
      }
      if (method === "DELETE") {
        if (isSachkundigRole(st)) {
          return jsonResp({ detail: "Diese Aktion ist nur für Fraktionsvorsitz oder Geschäftsführung freigegeben." }, 403);
        }
        st.sessions = st.sessions.filter((x) => x.id !== sid);
        saveState(st);
        return jsonResp({ deleted: true });
      }
    }
    const impAgMatch = path.match(/^\/api\/calendar\/sessions\/(\d+)\/import-agenda$/);
    if (impAgMatch && method === "POST") {
      const sid = Number(impAgMatch[1]);
      const s = st.sessions.find((x) => x.id === sid);
      if (!s) return jsonResp({ detail: "Sitzung nicht gefunden." }, 404);
      let isNo = false;
      const added = [];
      for (const raw of String(body.agenda_text || "").split(/\r?\n/)) {
        const ln = raw.trim();
        if (!ln) continue;
        if (/nichtöffentlich|nö-teil/i.test(ln)) { isNo = true; continue; }
        if (/öffentlicher teil/i.test(ln)) { isNo = false; continue; }
        const m = ln.match(/^(?:TOP\s*)?(\d{1,2}(?:\.\d)?)[.):\s]+(.+)$/i);
        if (m) {
          const refM = m[2].match(/\b(?:DS|VO|BV)\s*[-/]?\s*\d{1,5}(?:\/\d{2,4})?\b/i);
          added.push({ top: `TOP ${m[1]}`, title: m[2].trim(), ref: refM ? refM[0] : "", position: "Offen", speaker: "", is_non_public: isNo, notes: "", result: "" });
        }
      }
      s.agenda_items = [...(s.agenda_items || []), ...added];
      saveState(st);
      return jsonResp({ imported_count: added.length, session: enrichSession(s, st.motions, dlDays), message: `${added.length} Tagesordnungspunkt(e) übernommen ✓` });
    }

    if (path === "/api/calendar/assign" && method === "POST") {
      const mid = Number(body.motion_id);
      const sid = body.session_id ? Number(body.session_id) : null;
      const m = (st.motions || []).find((x) => Number(x.id) === mid);
      if (!m) return jsonResp({ detail: "Antrag nicht gefunden." }, 404);
      const sess = sid ? (st.sessions || []).find((x) => Number(x.id) === sid) : null;
      m.session_id = sess ? sess.id : null;
      m.session_date = sess ? sess.session_date : "";
      saveState(st);
      return jsonResp({ assigned: true, motion: enrichMotion(m) });
    }
    if (path === "/api/calendar/import-oparl" && method === "POST") {
      const city = body.city || st.profile.city || "Kerpen";
      const targetDate = addDaysIso(28);
      const exists = (st.sessions || []).some((s) => s.title === "Haupt- und Finanzausschuss" && s.session_date === targetDate);
      if (!exists) {
        st.sessions.push({
          id: ++st.nextId,
          city,
          title: "Haupt- und Finanzausschuss",
          committee: "Haupt- und Finanzausschuss",
          session_date: targetDate,
          start_time: "17:00",
          location: `Rathaus ${city}, Sitzungssaal`,
          notes: "Aus öffentlichem Ratsportal übernommen (Demo)",
          attendance_notes: "",
          agenda_items: [
            { top: "TOP 1", title: "Finanzzwischenbericht & Fördermittelübersicht", ref: "DS 0245/2026", position: "Offen", speaker: "Lisa Schneider", is_non_public: false, notes: "", result: "" },
          ],
        });
        saveState(st);
      }
      return jsonResp({
        connected: true,
        imported_count: exists ? 0 : 1,
        message: exists ? `Alle aktuellen Sitzungen aus dem Ratsportal ${city} sind bereits vorhanden ✓` : `1 Sitzungstermin aus dem Ratsportal ${city} übernommen ✓`,
      });
    }

    if (path === "/api/tracker" && method === "GET") {
      return jsonResp({ count: st.motions.length, items: st.motions.map(enrichMotion) });
    }
    if (path === "/api/tracker" && method === "POST") {
      const nm = { id: ++st.nextId, city: body.city || st.profile.city, council_type: st.profile.council_type, title: body.title || "Neuer Antrag", motion_type: body.motion_type || "Prüfantrag", reference: body.reference || "", committee: body.committee || "", status: body.status || "Entwurf", owner: body.owner || "", session_id: body.session_id || null, session_date: body.session_date || "", followup_date: body.followup_date || addDaysIso(180), notes: body.notes || "", draft_text: body.draft_text || "", admin_reply: "", history_log: `${todayIso()}: Angelegt`, comments: [] };
      st.motions.unshift(nm);
      saveState(st);
      return jsonResp(enrichMotion(nm));
    }
    const trMatch = path.match(/^\/api\/tracker\/(\d+)$/);
    if (trMatch) {
      const mid = Number(trMatch[1]);
      if (method === "PATCH") {
        const m = st.motions.find((x) => x.id === mid);
        if (!m) return jsonResp({ detail: "Nicht gefunden." }, 404);
        Object.assign(m, body);
        saveState(st);
        return jsonResp(enrichMotion(m));
      }
      if (method === "DELETE") {
        st.motions = st.motions.filter((x) => x.id !== mid);
        saveState(st);
        return jsonResp({ deleted: true });
      }
    }
    const trCmt = path.match(/^\/api\/tracker\/(\d+)\/comments$/);
    if (trCmt && method === "POST") {
      const mid = Number(trCmt[1]);
      const m = st.motions.find((x) => x.id === mid);
      if (!m) return jsonResp({ detail: "Nicht gefunden." }, 404);
      const cm = { id: ++st.nextId, motion_id: mid, author_name: body.author_name || "Fraktion", body: body.body || "", created_at: todayIso() };
      m.comments = [...(m.comments || []), cm];
      saveState(st);
      return jsonResp(cm);
    }
    const trFollow = path.match(/^\/api\/tracker\/(\d+)\/followup$/);
    if (trFollow && method === "POST") {
      const mid = Number(trFollow[1]);
      const m = st.motions.find((x) => x.id === mid);
      const md = `# Sachstandsanfrage zum Beschluss „${m ? m.title : "Antrag"}“\n\n**An den Bürgermeister / die Bürgermeisterin der Stadt ${st.profile.city}**\n\nSehr geehrte Damen und Herren,\n\nwir bitten um Mitteilung zum aktuellen Umsetzungsstand unseres Vorgangs **${m ? m.title : ""}** (${m && m.reference ? m.reference : "o. Nr."}) bis zur nächsten Sitzung des ${m && m.committee ? m.committee : "zuständigen Fachausschusses"}.\n\nMit freundlichen Grüßen\n${st.profile.signatory_name}`;
      return jsonResp({ markdown: md, meta: { city: st.profile.city, faction_name: st.profile.faction_name, council_type: st.profile.council_type, topic: `Sachstandsanfrage – ${m ? m.title : ""}` } });
    }

    if (path === "/api/tasks" && method === "GET") return jsonResp({ count: st.tasks.length, items: st.tasks });
    if (path === "/api/tasks" && method === "POST") {
      const nt = { id: ++st.nextId, title: body.title || "", assignee: body.assignee || "", due_date: body.due_date || "", done: false };
      st.tasks.unshift(nt);
      saveState(st);
      return jsonResp(nt);
    }
    const tMatch = path.match(/^\/api\/tasks\/(\d+)$/);
    if (tMatch) {
      const tid = Number(tMatch[1]);
      if (method === "PATCH") {
        const t = st.tasks.find((x) => x.id === tid);
        if (t) Object.assign(t, body);
        saveState(st);
        return jsonResp(t || {});
      }
      if (method === "DELETE") {
        st.tasks = st.tasks.filter((x) => x.id !== tid);
        saveState(st);
        return jsonResp({ deleted: true });
      }
    }

    if (path === "/api/contacts" && method === "GET") return jsonResp({ count: st.contacts.length, items: st.contacts });
    if (path === "/api/contacts" && method === "POST") {
      const nc = { id: ++st.nextId, ...body };
      st.contacts.push(nc);
      saveState(st);
      return jsonResp(nc);
    }
    const cMatch = path.match(/^\/api\/contacts\/(\d+)$/);
    if (cMatch) {
      const cid = Number(cMatch[1]);
      if (method === "PATCH") {
        const c = st.contacts.find((x) => x.id === cid);
        if (c) Object.assign(c, body);
        saveState(st);
        return jsonResp(c || {});
      }
      if (method === "DELETE") {
        st.contacts = st.contacts.filter((x) => x.id !== cid);
        saveState(st);
        return jsonResp({ deleted: true });
      }
    }

    if (path === "/api/quicklinks") {
      const auto = [
        { label: `Ratsportal ${st.profile.city}`, url: "https://kerpen.ratsinfomanagement.net", kind: "auto" },
        { label: "Kreisportal Rhein-Erft-Kreis", url: "https://rhein-erft-kreis.ratsinfomanagement.net", kind: "auto" },
        { label: "GO NRW", url: "https://recht.nrw.de", kind: "auto" },
      ];
      st.quicklinks = st.quicklinks || [];
      if (method === "POST" && body.label && body.url) {
        st.quicklinks.push({ label: body.label, url: body.url });
        saveState(st);
      }
      const custom = st.quicklinks.map((ql, idx) => ({ ...ql, kind: "custom", index: idx }));
      return jsonResp({ city: st.profile.city, auto, custom, items: [...auto, ...custom] });
    }
    const qlDel = path.match(/^\/api\/quicklinks\/(\d+)$/);
    if (qlDel && method === "DELETE") {
      st.quicklinks = st.quicklinks || [];
      st.quicklinks.splice(Number(qlDel[1]), 1);
      saveState(st);
      return jsonResp({ deleted: true });
    }

    if (path === "/api/memory/chat" && method === "POST") {
      const msg = String(body.message || "");
      const low = msg.toLowerCase();
      const hist = Array.isArray(body.history) ? body.history : [];
      const combined = low + " " + hist.slice(-3).map((h) => h.content || "").join(" ").toLowerCase();
      const terms = combined.split(/\W+/).filter((w) => w.length >= 3);
      const hit = (txt) => !terms.length || terms.some((t) => String(txt || "").toLowerCase().includes(t));
      const mHits = st.motions.filter((m) => hit(`${m.title} ${m.notes} ${m.admin_reply} ${m.committee}`));
      const visibleLib = filterLibraryForRole(st.library, st).visible;
      const dHits = visibleLib.filter((d) => hit(`${d.title} ${d.excerpt}`));
      const cites = [...dHits.map((d) => `${d.title}, S. ${d.page_no}`), ...mHits.map((m) => `Antrag: ${m.title} (${m.status})`)];
      let reply = "";
      if (/stichpunkt|rede|argument/i.test(low)) {
        reply = "Hier sind 3 belegte Stichpunkte aus Ihren Unterlagen:\n• Haushaltsplan 2026 (S. 142): 480.000 EUR für Radwege & Schulwegsicherheit (80 % Landesförderung).\n• Wahlprogramm (S. 8): Tempo 30 vor allen Grundschulen & sanierte Schultoiletten.\n• Laufender Antrag: Querungshilfe & Tempo 30 Grundschule West (aktuell in Abstimmung).";
      } else if (mHits.length || dHits.length) {
        const pts = [
          ...dHits.slice(0, 2).map((d) => `• [${d.title}, S. ${d.page_no}]: ${d.excerpt.slice(0, 145)}`),
          ...mHits.slice(0, 2).map((m) => `• Eigener Antrag „${m.title}“ [${m.status}${m.owner ? " · " + m.owner : ""}]`),
        ];
        reply = `Aus Ihren hinterlegten Unterlagen & Anträgen:\n${pts.join("\n")}\n\nSie können direkt nachfragen — z. B. „Erstellen Sie daraus 3 kurze Stichpunkte für meine Rede“.`;
      } else {
        reply = `Zu „${msg}“ wurde in den Demo-Unterlagen kein direkter Treffer gefunden. Fragen Sie z. B. nach „Radweg“, „Haushalt“, „Schultoiletten“ oder „offene Anträge“.`;
      }
      return jsonResp({ reply, citations: cites.slice(0, 5), total_hits: mHits.length + dHits.length, has_non_public: false, engine_used: "Fraktions-Chat (Interaktive Demo)" });
    }

    if (path === "/api/memory/ask" && method === "POST") {
      const q = String(body.question || "").toLowerCase();
      const terms = q.split(/\W+/).filter((w) => w.length >= 3);
      const hit = (txt) => !terms.length || terms.some((t) => String(txt || "").toLowerCase().includes(t));
      const mHits = st.motions.filter((m) => hit(`${m.title} ${m.notes} ${m.admin_reply} ${m.committee}`));
      const visibleLib = filterLibraryForRole(st.library, st).visible;
      const bHits = visibleLib.filter((d) => d.is_budget && hit(`${d.title} ${d.excerpt}`)).map((d) => ({ ...d, citation: `${d.title}, S. ${d.page_no}` }));
      const dHits = visibleLib.filter((d) => !d.is_budget && hit(`${d.title} ${d.excerpt}`)).map((d) => ({ ...d, citation: `${d.title}, S. ${d.page_no}` }));
      const sHits = st.sessions
        .map((s) => applyRoleToSession(s, st))
        .filter((s) => hit(`${s.title} ${(s.agenda_items || []).map((a) => a.title).join(" ")}`))
        .map((s) => ({ ...s, matched_tops: (s.agenda_items || []).filter((a) => hit(a.title)) }));
      const cHits = st.contacts.filter((c) => hit(`${c.name} ${c.role_or_department} ${c.committee}`));
      const bullets = [];
      if (mHits.length) bullets.push(`Eigene Anträge (${mHits.length} Treffer): „${mHits[0].title}“ [${mHits[0].status}${mHits[0].owner ? " · " + mHits[0].owner : ""}]`);
      if (bHits.length) bullets.push(`Haushalt (${bHits.length} Fundstellen): [${bHits[0].citation}] – ${bHits[0].excerpt.slice(0, 150)}`);
      if (dHits.length) bullets.push(`Unterlagen (${dHits.length} Fundstellen): [${dHits[0].citation}] – ${dHits[0].excerpt.slice(0, 150)}`);
      if (sHits.length) bullets.push(`Sitzungen (${sHits.length} Treffer): ${sHits[0].title} am ${sHits[0].session_date}`);
      if (cHits.length) bullets.push(`Ansprechpartner: ${cHits[0].name} (${cHits[0].role_or_department})`);
      return jsonResp({
        question: body.question,
        city: st.profile.city,
        total_hits: mHits.length + bHits.length + dHits.length + sHits.length + cHits.length,
        has_non_public: false,
        engine_used: "Aus Ihren Unterlagen (Interaktive Demo)",
        ai_answer: "",
        summary_bullets: bullets,
        budget_hits: bHits,
        doc_hits: dHits,
        motion_hits: mHits,
        session_hits: sHits,
        contact_hits: cHits,
      });
    }

    if (path === "/api/generate" && method === "POST") {
      const topic = String(body.topic || "Maßnahme vor Ort").trim();
      const context = String(body.context || "").trim();
      const city = String(body.city || st.profile.city || "Kerpen").trim();
      const stateCode = String(body.state_code || st.profile.state_code || "NW").trim().toUpperCase();
      const council = String(body.council_type || st.profile.council_type || "Rat der Stadt").trim();
      const faction = String(body.faction_name || st.profile.faction_name || "Ratsfraktion").trim();
      const signatory = st.profile.signatory_name || `${faction}`;
      const dateDe = new Date().toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });

      const LAW_BY_STATE = {
        NW: { short: "GO NRW", cite: "§ 48 Abs. 1 GO NRW (Antragsrecht der Fraktionen zur Tagesordnung)", head: "An den Bürgermeister / die Bürgermeisterin" },
        BY: { short: "BayGO", cite: "Art. 60 BayGO i.V.m. der Geschäftsordnung des Stadtrats/Gemeinderats", head: "An den Ersten Bürgermeister / Oberbürgermeister" },
        BW: { short: "GemO BW", cite: "§ 34 Abs. 1 Satz 4 GemO BW (Verhandlungsgegenstände auf Antrag einer Fraktion)", head: "An den Bürgermeister / Oberbürgermeister" },
        NI: { short: "NKomVG", cite: "§ 56 NKomVG (Antrags- und Auskunftsrecht der Fraktionen)", head: "An den Hauptverwaltungsbeamten / die Hauptverwaltungsbeamtin" },
        HE: { short: "HGO", cite: "§ 50 Abs. 1 u. § 56 HGO (Antragsrecht und Kontrolle durch die Gemeindevertretung)", head: "An den Vorsitzenden der Stadtverordnetenversammlung / Gemeindevertretung" },
        RP: { short: "GemO RP", cite: "§ 35 Abs. 1 GemO RP (Aufnahme von Beratungsgegenständen auf Fraktionsantrag)", head: "An den Bürgermeister / Oberbürgermeister" },
        SN: { short: "SächsGemO", cite: "§ 36 Abs. 5 SächsGemO (Verhandlungsgegenstände auf Antrag einer Fraktion)", head: "An den Bürgermeister / Oberbürgermeister" },
        SH: { short: "GO SH", cite: "§ 34 Abs. 4 GO SH (Antragsrecht zur Tagesordnung der Gemeindevertretung)", head: "An die Bürgervorsteherin / den Bürgervorsteher" },
        BB: { short: "BbgKVerf", cite: "§ 34 Abs. 4 BbgKVerf (Aufnahme auf die Tagesordnung der Gemeindevertretung)", head: "An den Vorsitzenden der Gemeindevertretung / Stadtverordnetenversammlung" },
        TH: { short: "ThürKO", cite: "§ 35 Abs. 4 ThürKO (Antragsrecht im Gemeinderat / Stadtrat)", head: "An den Bürgermeister / Oberbürgermeister" },
        ST: { short: "KVG LSA", cite: "§ 43 Abs. 3 KVG LSA (Antragsrecht der Fraktionen im Gemeinderat)", head: "An den Vorsitzenden des Gemeinderates / Stadtrates" },
        MV: { short: "KV M-V", cite: "§ 29 Abs. 3 KV M-V (Verhandlungsgegenstände der Gemeindevertretung)", head: "An die Stadtpräsidentin / den Bürgervorsteher" },
        SL: { short: "KSVG", cite: "§ 41 Abs. 3 KSVG (Antragsrecht im Gemeinderat / Stadtrat)", head: "An den Bürgermeister / Oberbürgermeister" },
        BE: { short: "BezVG", cite: "§ 13 BezVG Berlin (Anträge und Anfragen in der Bezirksverordnetenversammlung)", head: "An die Vorsteherin / den Vorsteher der BVV" },
        HH: { short: "BezVG HH", cite: "§ 21 BezVG Hamburg (Antragsrecht in der Bezirksversammlung)", head: "An das vorsitzende Mitglied der Bezirksversammlung" },
        HB: { short: "Ortsgesetz", cite: "§ 19 Ortsgesetz über Beiräte und Ortsämter Bremen", head: "An das Ortsamt / die Beiratsleitung" },
      };
      const lawInfo = LAW_BY_STATE[stateCode] || LAW_BY_STATE.NW;
      const tLow = `${topic} ${context}`.toLowerCase();
      const isSchool = /schul|toilette|kita|mensa|turnhalle|jugend/.test(tLow);
      const isTraffic = /tempo|querung|radweg|straße|bus|verkehr|park|ampel|gehweg/.test(tLow);
      const isClimate = /brunnen|trinkwasser|hitze|baum|schatten|klima|grün|hochwasser/.test(tLow);

      const committee = isTraffic
        ? "Bau-, Planungs- und Verkehrsausschuss"
        : isSchool
          ? "Schul-, Jugend- und Gebäudewirtschaftsausschuss"
          : isClimate
            ? "Ausschuss für Umwelt, Klima und Stadtgrün"
            : "Haupt- und Finanzausschuss";

      const accountHint = isSchool && !isTraffic
        ? "Produktkonto 0301.524100 (Bauunterhaltung Schulen, Ansatz 620.000 EUR)"
        : "Produktkonto 1201.785200 (Verkehrsflächen, Radwege & Schulwegsicherheit, Ansatz 480.000 EUR)";

      const contextParagraph = context
        ? `**Ausgangslage vor Ort in ${city}:** ${context}\n\n`
        : `**Ausgangslage vor Ort in ${city}:** Aus der Bürgerschaft und bei Ortsterminen wird zum Thema „${topic}“ konkreter kommunaler Handlungsbedarf gemeldet, der mit überschaubarem baulichem bzw. organisatorischem Aufwand gelöst werden kann.\n\n`;

      const sources = [
        {
          id: "Q1",
          source_type: "archive_pdf",
          title: (st.library[0] && st.library[0].title) || `Haushaltsplan 2026 ${city}`,
          publisher: `Kämmerei ${city}`,
          date: "2026-01-15",
          citation_label: `Haushaltsplan 2026 (${city}), S. 142`,
          primary_quote: (st.library[0] && st.library[0].excerpt) || accountHint,
          primary_page: 142,
        },
        {
          id: "Q2",
          source_type: "base_source",
          title: `${lawInfo.short} – Kommunalverfassungsrecht & Förderrichtlinie`,
          publisher: "Landesrecht",
          date: "2026-01-10",
          citation_label: `${lawInfo.cite}`,
          primary_quote: `${lawInfo.cite}. Zuwendungsfähig über Landesförderprogramme mit bis zu 80 % der anrechenbaren Maßnahmenkosten.`,
          primary_page: 5,
        },
        {
          id: "Q3",
          source_type: "manifesto_pdf",
          title: (st.library[1] && st.library[1].title) || `Arbeitsprogramm ${faction}`,
          publisher: faction,
          date: "2025-09-01",
          citation_label: `Wahlprogramm 2025–2030, S. 8`,
          primary_quote: (st.library[1] && st.library[1].excerpt) || "Pragmatische Verbesserungen im Alltag mit solider Gegenfinanzierung.",
          primary_page: 8,
        },
      ];

      const blObj = BUNDESLAENDER.find((b) => b.code === stateCode) || BUNDESLAENDER[0];
      return jsonResp({
        meta: {
          city,
          state_code: stateCode,
          state_name: blObj ? blObj.name : stateCode,
          law_short: lawInfo.short,
          legal_scope: "Kommune",
          council_type: council,
          faction_name: faction,
          topic,
          engine_used: `Quellengebundener Entwurf (${lawInfo.short})`,
        },
        competency_check: {
          committee,
          status: "Eigener Wirkungskreis der Kommune",
          explanation: `Kommunale Selbstverwaltungsaufgabe in ${city} geprüft (${lawInfo.cite}).`,
          legal_basis_motion: lawInfo.cite,
          legal_basis_inquiry: `Fragerecht der Fraktionen nach ${lawInfo.short} & Geschäftsordnung`,
        },
        jurisdiction: {
          level: `Kommune · ${committee}`,
          law: lawInfo.short,
          warning: "",
          summary: `Kommunale Selbstverwaltungsaufgabe in ${city} geprüft (${lawInfo.cite}).`,
        },
        ideas: [
          {
            title: `Stufenweiser Prüfauftrag: ${topic}`,
            instrument: "Prüfantrag",
            effort_horizon: "Nächste Ausschusssitzung",
            horizon: "Nächste Ausschusssitzung",
            summary: `Verwaltung legt bis zur nächsten Sitzung des ${committee} Standort-/Umsetzungsvarianten, Förderquote und Kostenschätzung vor.`,
            open_facts: "Konkrete Baukosten durch Fachamt beziffern lassen",
            open_point: "Konkrete Baukosten durch Fachamt beziffern [OFFEN]",
          },
          {
            title: `Sachstands- und Haushaltsanfrage: ${topic}`,
            instrument: "Anfrage",
            effort_horizon: "Kurzfristig (auch nach Antragsfrist)",
            horizon: "Kurzfristig (auch nach Antragsfrist)",
            summary: "Klärt laufende Verwaltungsplanungen, verfügbare Haushaltsreste und abrufbare Förderprogramme ohne formellen Finanzierungsbeschluss.",
            open_facts: "Freie Haushaltsreste im laufenden Haushaltsjahr abfragen",
          },
        ],
        documents: {
          pruefantrag:
            `# Prüfantrag (${council} ${city})\n\n` +
            `**Antragsteller:** ${faction} im ${council} ${city}  \n` +
            `**Adressat:** ${lawInfo.head} (${city})  \n` +
            `**Beratungsfolge:** ${committee} → ${council}  \n` +
            `**Datum:** ${dateDe}  \n` +
            `**Rechtsgrundlage:** ${lawInfo.cite} [Q2]\n\n` +
            `**Betreff:** Prüfauftrag zur zeitnahen Umsetzung und Fördermittelprüfung im Bereich „${topic}“\n\n` +
            `## Beschlussvorschlag\n\n` +
            `Der ${council} beauftragt die Verwaltung, bis zur übernächsten Sitzung des **${committee}** schriftlich zu prüfen und beschlussreif darzustellen:\n\n` +
            `1. mit welchen konkreten, kurzfristig umsetzbaren Maßnahmen das Vorhaben **„${topic}“** in ${city} realisiert werden kann (inklusive Priorisierung besonders betroffener Standorte),\n` +
            `2. welche einmaligen Investitions- sowie jährlichen Folgekosten hierfür entstehen [OFFEN: Kostenschätzung durch die Fachverwaltung] und inwieweit eine Deckung über **${accountHint}** [Q1] darstellbar ist,\n` +
            `3. welche Landes- oder Bundesförderprogramme (insbesondere Förderquoten bis 80 %) [Q2] fristgerecht beantragt werden können und wie hoch der verbleibende kommunale Eigenanteil ausfällt,\n` +
            `4. in welchem verbindlichen Zeitplan eine Umsetzung — gegebenenfalls zunächst an einem Pilotstandort — erfolgen kann.\n\n` +
            `## Begründung\n\n` +
            contextParagraph +
            `Ein strukturierter Prüfauftrag stellt sicher, dass der ${committee} auf Grundlage belastbarer Zahlen entscheidet, ohne den Haushalt durch ungeprüfte Mehrausgaben zu belasten. Im hinterlegten Haushaltsplan sind unter ${accountHint} bereits einschlägige Mittel veranschlagt [Q1], die bei Nutzung der Landesförderung [Q2] mit geringem Eigenanteil gehebelt werden können.\n\n` +
            `Die Initiative setzt zudem ein zentrales Ziel unseres kommunalpolitischen Arbeitsprogramms für ${city} konsequent um [Q3].\n\n` +
            `Mit freundlichen Grüßen\n\n**${signatory}**`,
          anfrage:
            `# Anfrage nach Geschäftsordnung (${council} ${city})\n\n` +
            `**Fragesteller:** ${faction}  \n` +
            `**Gremium:** ${committee}  \n` +
            `**Datum:** ${dateDe}  \n` +
            `**Rechtsgrundlage:** ${lawInfo.cite} [Q2]\n\n` +
            `**Betreff:** Sachstand, Haushaltsmittel und Zeitplan zu „${topic}“\n\n` +
            `Sehr geehrte Damen und Herren,\n\n` +
            `wir bitten die Verwaltung um schriftliche Beantwortung der folgenden Fragen zur nächsten Sitzung des ${committee}:\n\n` +
            `1. Welche Erkenntnisse, Bürgerhinweise oder eigenen Planungen liegen der Verwaltung in ${city} aktuell zum Thema **„${topic}“** vor?\n` +
            `2. Welche Mittel sind im laufenden Haushaltsjahr unter **${accountHint}** [Q1] noch frei verfügbar bzw. bereits gebunden?\n` +
            `3. Wurde eine Förderung über einschlägige Landes- oder Bundesprogramme [Q2] geprüft und wann enden die nächsten Antragsfristen?\n` +
            `4. Welche rechtlichen oder technischen Hürden sieht die Fachverwaltung derzeit, und wie lassen sich diese kurzfristig ausräumen?\n` +
            `5. Bis wann kann dem ${committee} ein konkreter Umsetzungsvorschlag vorgelegt werden?\n\n` +
            `Mit freundlichen Grüßen\n\n**${signatory}**`,
          beschlussantrag:
            `# Beschlussantrag (${council} ${city})\n\n` +
            `**Antragsteller:** ${faction} im ${council} ${city}  \n` +
            `**Beratungsfolge:** ${committee} → Haupt- und Finanzausschuss → ${council}  \n` +
            `**Datum:** ${dateDe}  \n` +
            `**Rechtsgrundlage:** ${lawInfo.cite} [Q2]\n\n` +
            `**Betreff:** Umsetzung von „${topic}“ unter Ausschöpfung der Landesförderung\n\n` +
            `## Beschlussvorschlag\n\n` +
            `1. Der ${council} beschließt die Umsetzung der Maßnahme **„${topic}“** gemäß den Zielsetzungen der kommunalen Fachplanung [Q3].\n` +
            `2. Die Finanzierung in Höhe von [OFFEN: Konkreten Kostenbetrag nach Rückmeldung der Kämmerei eintragen] erfolgt im Rahmen der verfügbaren Ansätze aus **${accountHint}** [Q1].\n` +
            `3. Die Verwaltung wird beauftragt, vor Vergabe alle einschlägigen Fördermittel (bis zu 80 % Zuschussquote) [Q2] zu beantragen und dem ${committee} in sechs Monaten über den Umsetzungsstand zu berichten.\n\n` +
            `## Begründung\n\n` +
            contextParagraph +
            `Durch die Verknüpfung vorhandener Haushaltsansätze [Q1] mit der Landesförderung [Q2] bleibt der kommunale Eigenanteil verantwortbar. Die verbindliche Wiedervorlage nach sechs Monaten sichert die parlamentarische Umsetzungskontrolle.\n\n` +
            `Mit freundlichen Grüßen\n\n**${signatory}**`,
          oeffentlichkeit:
            `# 2-Minuten-Rede im Rat & Pressemitteilung\n\n` +
            `## 1. Stichwortzettel für die Sitzung (ca. 120 Sekunden)\n\n` +
            `- **Anrede & Einstieg:** Sehr geehrte Sitzungsleitung, liebe Kolleginnen und Kollegen — wer morgens in ${city} vor Ort hinschaut, sieht beim Thema **„${topic}“** sofort, warum wir heute handeln sollten.\n` +
            (context ? `- **Konkreter Anlass vor Ort:** ${context}\n` : "") +
            `- **Was wir vorschlagen:** Kein teures Luftschloss, sondern ein sauberer Prüfauftrag im ${committee} — inklusive Fördermittelcheck mit bis zu 80 % Zuschussquote [Q2].\n` +
            `- **Solide Finanzen:** Wir verweisen konkret auf ${accountHint} im Haushalt [Q1]; offene Einzelkosten soll die Fachverwaltung transparent vorlegen, bevor wir endgültig Geld freigeben.\n` +
            `- **Appell:** Stimmen Sie unserem Prüfantrag zu, damit wir in der übernächsten Sitzung auf Basis klarer Fakten entscheiden können.\n\n` +
            `## 2. Kurzmeldung für Lokalpresse & Website\n\n` +
            `**${faction} bringt Initiative zu „${topic}“ in den ${council} ${city} ein**\n\n` +
            `${city}. Mit einem Antrag für den ${committee} stößt die ${faction} konkrete Verbesserungen beim Thema „${topic}“ an. Ziel ist eine zügige fachliche Prüfung samt Kostenschätzung und die gezielte Nutzung von Fördermitteln, um den städtischen Haushalt zu schonen [Q1] [Q2].`,
        },
        sources,
        audit: {
          open_verifications: [
            "Konkrete Maßnahmen- und Folgekosten vor endgültigem Baubeschluss durch Fachverwaltung beziffern lassen [OFFEN].",
            `Aktuelle Antragsfrist im Ratsbüro ${city} (${dlDays} Tage vor Sitzung laut Geschäftsordnung) beachten.`,
          ],
        },
        open_checks: [
          "Konkrete Maßnahmen- und Folgekosten vor endgültigem Baubeschluss durch Fachverwaltung beziffern lassen [OFFEN].",
          `Aktuelle Antragsfrist im Ratsbüro ${city} (${dlDays} Tage vor Sitzung laut Geschäftsordnung) beachten.`,
        ],
      });
    }

    if (path === "/api/sources/pdf" && method === "POST") {
      const fname = String(body.filename || "Unterlage.pdf");
      const title = fname.replace(/\.pdf$/i, "");
      return jsonResp({
        source_type: "pdf",
        title,
        publisher: st.profile.city,
        date: todayIso(),
        page_count: 1,
        pages: [{ page: 1, text: `Beigefügte PDF-Quelle „${fname}“ (in der Browser-Demo lokal verknüpft; auf dem Fraktions-Server erfolgt die vollständige seitengenaue Text- & Tabellen-Extraktion).` }],
        excerpt: `Beigefügte PDF-Unterlage: ${fname}`,
      });
    }

    if (path === "/api/vorlage/analyze" && method === "POST") {
      let txt = String(body.raw_text || "").trim();
      const fname = String(body.filename || "").trim();
      if (!txt && body.pdf_base64) {
        try {
          const b64 = String(body.pdf_base64).split(",").pop() || "";
          const bin = atob(b64.slice(0, 120000));
          const lit = (bin.match(/\(([A-Za-zÄÖÜäöüß0-9 .,;:€/\-+]{4,})\)/g) || [])
            .map((s) => s.slice(1, -1))
            .join(" ");
          txt = lit.length > 40 ? lit : `Hochgeladene PDF-Vorlage: ${fname || "Verwaltungsvorlage.pdf"}. Prüfung auf Folgekosten, Haushaltsdeckung und Vergabefristen.`;
        } catch (_) {
          txt = `Hochgeladene PDF-Vorlage: ${fname || "Verwaltungsvorlage.pdf"}.`;
        }
      }
      const docTitle = body.title || (fname ? fname.replace(/\.pdf$/i, "") : "Verwaltungsvorlage");
      const isNo = detectDemoNonPublic(`${txt} ${docTitle}`, Boolean(body.is_non_public));
      const txtNorm = txt.toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss");
      const amounts = (txt.match(/\b\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?\s*(?:€|EUR|Euro)\b/gi) || []).slice(0, 6);
      const dates = (txt.match(/\b\d{1,2}\.\d{1,2}\.\d{4}\b/g) || []).slice(0, 4);
      const accounts = Array.from(
        new Set([
          ...(txt.match(/\b\d{3,4}\.\d{4,6}\b/g) || []),
          ...Array.from(txt.matchAll(/(?:Produktkonto|Sachkonto)\s*(\d{3,4}(?:\.\d{3,6})?)/gi)).map((m) => m[1]),
        ])
      ).slice(0, 4);
      const riskFlags = [
        isNo
          ? { title: "Nichtöffentliche Vorlage (§ 30 GO)", severity: "hoch", detail: "Vertrauliche Beratung erkannt — Weitergabe an externe Cloud-KI ist technisch gesperrt." }
          : { title: "Folgekosten & laufende Unterhaltung prüfen", severity: "mittel", detail: "Jährliche Betriebskosten ab Folgejahr und Deckung im Ergebnishaushalt konkret beziffern lassen." },
      ];
      if (!/foerder|zuschuss|zuwendung|kofinanzierung/.test(txtNorm)) {
        riskFlags.push({ title: "Fördermittelprüfung fehlt in der Vorlage", severity: "mittel", detail: "Die Vorlage enthält keinen Hinweis darauf, ob Landes-, Bundes- oder EU-Förderprogramme geprüft wurden." });
      }
      if (/ohne\s+erneute\s+ausschreibung|ohne\s+ausschreibung|freihaendig|direktvergabe|dringlich/.test(txtNorm)) {
        riskFlags.push({ title: "Vergabe- bzw. Dringlichkeitsverfahren kritisch prüfen", severity: "hoch", detail: "Abweichung von regulärer Ausschreibung erwähnt — vergaberechtliche Begründung und Vergleichsangebote im Ausschuss nachfordern." });
      }
      return jsonResp({
        meta: {
          title: docTitle,
          reference: body.reference || "DS Demo",
          city: st.profile.city,
          page_count: 1,
          law_short: "GO NRW",
          accounts_found: accounts,
          non_public_markers: isNo ? ["§ 30 GO"] : [],
          engine_used: isNo ? "Nur lokal (NÖ-Schutz aktiv – keine Cloud-KI)" : "Interaktive Browser-Demo (lokal geprüft)",
        },
        risk_flags: riskFlags,
        financial_findings: amounts.length
          ? [{ page: 1, amounts, quote: txt.slice(0, 220) }]
          : [{ page: 1, amounts: ["Keine explizite Summe im Auszug"], quote: "Im Ausschuss konkrete Gesamtkosten und Förderquote erfragen." }],
        deadline_findings: dates.length ? [{ page: 1, dates, quote: txt.slice(0, 180) }] : [],
        committee_questions: [
          "Wie hoch sind die jährlichen Folgekosten (Personal, Betrieb, Unterhaltung) ab dem nächsten Haushaltsjahr?",
          "Aus welchem Produktkonto erfolgt die genaue Deckung — und welche anderen Maßnahmen werden dafür zurückgestellt?",
          "Wurden Förderprogramme von Land oder Bund vollständig geprüft und fristgerecht beantragt?",
          "Welcher verbindliche Zeitplan mit Meilensteinen gilt bis zur Fertigstellung?",
          "Welche kostengünstigeren Alternativen wurden von der Verwaltung geprüft und aus welchen Gründen verworfen?",
        ],
        amendment_markdown: `# Änderungsantrag zur Vorlage ${body.reference || ""} (${body.title || "Verwaltungsvorlage"})\n\n## Beschlussvorschlag\nDer Beschlussvorschlag der Verwaltung wird wie folgt ergänzt:\n1. Die Verwaltung legt dem Fachausschuss vor Auftragsvergabe eine verbindliche Übersicht der jährlichen Folgekosten sowie den konkreten Deckungsvorschlag im Haushalt vor.\n2. Mögliche Fördermittel von Land und Bund sind vorrangig auszuschöpfen; über den Bewilligungsstand ist im nächsten Ausschuss zu berichten.\n\n## Begründung\nTransparenz über laufende Folgekosten und Förderquoten schützt den kommunalen Haushalt und sichert eine verlässliche Umsetzung.`,
        budget_comparison: st.library.filter((d) => d.is_budget),
        related_motions: st.motions.slice(0, 2),
        related_archive: st.library.slice(0, 2),
      });
    }

    if (path === "/api/citizen/reply" && method === "POST") {
      const rawInq = String(body.inquiry_text || "");
      const { cleaned, count: redactedCnt } = anonymizeDemoPii(rawInq);
      const isTraffic = /schule|tempo|straße|radweg|verkehr|bus/i.test(rawInq);
      return jsonResp({
        meta: {
          city: body.city || st.profile.city,
          domain_title: isTraffic ? "Verkehr & Schulwegsicherheit" : "Bürgeranliegen vor Ort",
          committee: isTraffic ? "Bau- und Verkehrsausschuss" : "Haupt- und Finanzausschuss",
          pii_redacted_count: redactedCnt,
          suggested_subject: isTraffic ? "Verkehrssicherheit & Querungshilfe vor Ort" : "Bürgerhinweis aus der Nachbarschaft",
          internal_hint: "Vor Versand kurz prüfen, ob bereits eine aktuelle Rückmeldung der Fachverwaltung vorliegt.",
        },
        subject: "Rückmeldung zu Ihrem Anliegen",
        cleaned_inquiry: cleaned,
        total_redacted: redactedCnt,
        reply_markdown: `# Antwort auf Ihr Anliegen\n\nSehr geehrte Bürgerin, sehr geehrter Bürger,\n\nvielen Dank für Ihre Nachricht an die **${st.profile.faction_name}** in ${st.profile.city}. Wir haben Ihren Hinweis intern aufgenommen und mit unseren Unterlagen abgeglichen [Q1].\n\nWir nehmen das Thema in die Vorbereitung der nächsten Sitzung des zuständigen Fachausschusses mit und geben Ihnen gerne eine Rückmeldung, sobald uns die Stellungnahme der Verwaltung vorliegt.\n\nMit freundlichen Grüßen\n${st.profile.signatory_name}`,
        archive_sources: st.library.slice(0, 2).map((d, idx) => ({
          id: `Q${idx + 1}`,
          title: d.title,
          date: d.doc_date || "2026",
          quote: d.excerpt,
        })),
      });
    }

    if (path === "/api/library" && method === "GET") {
      const q = (u.searchParams.get("q") || "").trim().toLowerCase();
      const sType = u.searchParams.get("type") || u.searchParams.get("source_type") || "";
      const lvl = u.searchParams.get("level") || "";
      const onlyBud = u.searchParams.get("only_budgets") === "true";
      const roleFiltered = filterLibraryForRole(st.library || [], st);
      const items = roleFiltered.visible
        .map((d) => ({ ...d, first_id: d.first_id || d.id, pages: d.pages || 1 }))
        .filter((d) => {
          if (sType && d.source_type !== sType) return false;
          if (lvl && d.level !== lvl) return false;
          if (onlyBud && !d.is_budget) return false;
          if (q && !`${d.title} ${d.excerpt} ${d.reference || ""}`.toLowerCase().includes(q)) return false;
          return true;
        });
      return jsonResp({
        count: items.length,
        demo_role: st.demoRole || "vorsitz",
        non_public_hidden_count: roleFiltered.hiddenCount,
        items,
      });
    }
    const libMatch = path.match(/^\/api\/library\/(\d+)$/);
    if (libMatch) {
      const docId = Number(libMatch[1]);
      if (method === "GET") {
        const doc = (st.library || []).find((d) => Number(d.first_id || d.id) === docId);
        if (!doc) return jsonResp({ detail: "Dokument nicht gefunden." }, 404);
        if (doc.is_confidential && isSachkundigRole(st)) {
          return jsonResp({ detail: "Zugriff verweigert (§ 30 GO): Nichtöffentliche Unterlage ist für sachkundige Bürger/innen gesperrt." }, 403);
        }
        const related = (st.library || [])
          .filter((d) => Number(d.first_id || d.id) !== docId)
          .slice(0, 2)
          .map((d) => ({ ...d, first_id: d.first_id || d.id }));
        return jsonResp({
          id: doc.id,
          first_id: doc.first_id || doc.id,
          title: doc.title,
          source_type: doc.source_type,
          publisher: doc.publisher || st.profile.city,
          date: doc.doc_date || todayIso(),
          url: doc.url || "",
          is_budget: !!doc.is_budget,
          page_count: doc.pages || 1,
          pages: [{ page: doc.page_no || 1, text: doc.excerpt || doc.title }],
          related,
        });
      }
      if (method === "DELETE") {
        st.library = (st.library || []).filter((d) => Number(d.first_id || d.id) !== docId);
        saveState(st);
        return jsonResp({ deleted: true });
      }
    }
    if (path === "/api/library/upload-typed-pdf" && method === "POST") {
      const catMap = {
        haushalt: { st: "archive_pdf", bud: true, pt: "Haushaltsplan" },
        wahlprogramm: { st: "manifesto_pdf", bud: false, pt: "Wahlprogramm" },
        geschaeftsordnung: { st: "satzung_pdf", bud: false, pt: "Geschäftsordnung" },
        fachkonzept: { st: "konzept_pdf", bud: false, pt: "Fachkonzept" },
        sitzungsvorlage: { st: "vorlage_pdf", bud: false, pt: "Sitzungsvorlage" },
        beschluss: { st: "beschluss_pdf", bud: false, pt: "Ratsbeschluss" },
      };
      let effCat = String(body.category || "auto").toLowerCase();
      const fnLow = String(body.filename || "").toLowerCase();
      if (effCat === "auto" || (effCat === "haushalt" && /vorlage|drucksache|\bds[\s_-]?\d/.test(fnLow))) {
        if (/vorlage|drucksache|\bds[\s_-]?\d/.test(fnLow)) effCat = "sitzungsvorlage";
        else if (/haushalt|stellenplan|etat/.test(fnLow)) effCat = "haushalt";
        else if (/wahlprogramm|koalition/.test(fnLow)) effCat = "wahlprogramm";
        else if (/satzung|gescho|geschäftsordnung/.test(fnLow)) effCat = "geschaeftsordnung";
        else if (/antrag|beschluss|protokoll/.test(fnLow)) effCat = "beschluss";
        else effCat = "sitzungsvorlage";
      }
      const cm = catMap[effCat] || { st: "archive_pdf", bud: false, pt: "Unterlage" };
      const nid = ++st.nextId;
      st.library.unshift({
        id: nid,
        first_id: nid,
        pages: 1,
        city: body.city || st.profile.city,
        source_type: cm.st,
        reference: cm.pt,
        paper_type: cm.pt,
        title: (body.filename || "Dokument.pdf").replace(/\.pdf$/i, ""),
        publisher: st.profile.faction_name,
        doc_date: todayIso(),
        page_no: 1,
        level: body.level || "kommune",
        is_budget: cm.bud,
        fiscal_year: body.fiscal_year || "2026",
        excerpt: `In der Browser-Demo lokal vorgemerktes Dokument „${body.filename || "Dokument.pdf"}“ (${cm.pt}). Auf dem Fraktions-Server werden alle PDF-Seiten vollständig im Volltext durchsuchbar indexiert.`,
      });
      saveState(st);
      return jsonResp({ indexed_pages: 1, message: `„${body.filename}“ in den Unterlagen gespeichert (Demo) ✓` });
    }
    if (path === "/api/archive/index-url" && method === "POST") {
      const nid = ++st.nextId;
      st.library.unshift({
        id: nid,
        first_id: nid,
        pages: 1,
        city: body.city || st.profile.city,
        source_type: "ris_html",
        reference: "Web-Link",
        paper_type: "Webseite",
        title: body.url || "Gespeicherter Link",
        publisher: "Internetquelle",
        url: body.url || "",
        doc_date: todayIso(),
        page_no: 1,
        level: "kommune",
        is_budget: false,
        excerpt: `Hinterlegter Link: ${body.url}`,
      });
      saveState(st);
      return jsonResp({ indexed_pages: 1, message: "Link in den Unterlagen gespeichert ✓" });
    }
    if (path === "/api/library/save-draft" && method === "POST") {
      const nid = ++st.nextId;
      const kindMap = { pruefantrag: "Prüfantrag", anfrage: "Anfrage", beschlussantrag: "Beschlussantrag", oeffentlichkeit: "Rede & Presse" };
      const pt = kindMap[body.doc_kind] || "Eigener Entwurf";
      st.library.unshift({
        id: nid,
        first_id: nid,
        pages: 1,
        city: body.city || st.profile.city,
        source_type: "beschluss_pdf",
        reference: pt,
        paper_type: pt,
        title: `${pt}: ${body.title || "Ratsentwurf"}`,
        publisher: body.faction_name || st.profile.faction_name,
        doc_date: todayIso(),
        page_no: 1,
        level: "kommune",
        is_budget: false,
        excerpt: String(body.markdown_text || "").slice(0, 500),
      });
      saveState(st);
      return jsonResp({ saved: true, id: nid, message: "Entwurf in den Unterlagen gespeichert ✓" });
    }
    if (path === "/api/anonymize" && method === "POST") {
      const { cleaned, count: redacted } = anonymizeDemoPii(body.text || "");
      return jsonResp({ cleaned_text: cleaned, redacted_count: redacted, total_redacted: redacted });
    }
    if (path === "/api/archive/stats") {
      return jsonResp({ total_docs: (st.library || []).length, total_pages: (st.library || []).length, city: st.profile.city });
    }
    if (path === "/api/library/checklist") {
      const cnt = (stType) => (st.library || []).filter((d) => d.source_type === stType).length;
      const items = [
        { id: "haushalt", title: "Haushaltsplan & Stellenplan", done: cnt("archive_pdf") > 0, doc_count: Math.max(1, cnt("archive_pdf")), priority: "Empfohlen", why: "Für Produktkonten, Ansätze und Deckungsvorschläge.", example: "z. B. Haushaltsplan 2026 (PDF)" },
        { id: "wahlprogramm", title: "Wahlprogramm / Koalitionsvertrag", done: cnt("manifesto_pdf") > 0, doc_count: Math.max(1, cnt("manifesto_pdf")), priority: "Empfohlen", why: "Verknüpft Anträge mit den Zielen Ihrer Fraktion.", example: "z. B. Kommunalwahlprogramm 2025–2030" },
        { id: "geschaeftsordnung", title: "Hauptsatzung & Geschäftsordnung", done: cnt("satzung_pdf") > 0, doc_count: Math.max(1, cnt("satzung_pdf")), priority: "Empfohlen", why: "Sichert korrekte Antragsfristen und Zuständigkeiten.", example: "z. B. Geschäftsordnung des Rates" },
        { id: "fachkonzept", title: "Fachkonzept (z. B. Schule / Mobilität)", done: cnt("konzept_pdf") > 0, doc_count: cnt("konzept_pdf"), priority: "Optional", why: "Liefert Zahlen und Maßnahmen aus kommunalen Plänen.", example: "z. B. Radverkehrskonzept oder Schulentwicklungsplan" },
        { id: "sitzungsvorlage", title: "Aktuelle Sitzungsvorlagen", done: cnt("vorlage_pdf") > 0, doc_count: cnt("vorlage_pdf"), priority: "Optional", why: "Für schnelle Gegenprüfung und Änderungsanträge.", example: "z. B. Verwaltungsvorlage aus dem Ratsportal" },
        { id: "beschluss", title: "Frühere Ratsbeschlüsse & Anträge", done: cnt("beschluss_pdf") > 0, doc_count: cnt("beschluss_pdf"), priority: "Optional", why: "Verhindert Doppelanträge und stützt Wiedervorlagen.", example: "z. B. Beschlussprotokoll oder eigener Antrag" },
      ];
      const doneCnt = items.filter((i) => i.done).length;
      return jsonResp({
        completed_count: doneCnt,
        total_count: items.length,
        percent: Math.round((doneCnt / items.length) * 100),
        items,
      });
    }
    if (path === "/api/budget/search") return jsonResp({ count: 1, items: st.library.filter((d) => d.is_budget) });
    if (path === "/api/radar/briefings") {
      const b = { ...st.briefing, city: st.profile.city, briefing_date: todayIso() };
      return jsonResp({ count: 1, items: [b] });
    }
    if (/^\/api\/radar\/briefings\/\d+$/.test(path)) return jsonResp(st.briefing);
    if (path === "/api/radar/run") return jsonResp(st.briefing);
    if (path === "/api/radar/config") return jsonResp({ enabled: false, run_time: "07:30", topics: [], include_news: true });
    if (path === "/api/storage/stats") return jsonResp({ total_mb: 0.2, dossiers_count: 0, motions_count: st.motions.length, sessions_count: st.sessions.length });
    if (path === "/api/export/docx") {
      return buildRealDocxResponse("RatUndTat-Entwurf.docx", body.markdown_text || "Entwurf", body.meta || {}, st.profile);
    }

    return jsonResp({ ok: true, items: [], count: 0 });
  };
})();
