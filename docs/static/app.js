/* Frontend controller for RatUndTat – Kommunaler Fraktions-Agent */

// Automatically attach logged-in X-Session-Token to all /api/* requests, normalize FastAPI 422 error arrays, and handle expired sessions cleanly
(() => {
  const origFetch = window.fetch.bind(window);
  const FIELD_LABELS_DE = {
    city: "Kommune",
    topic: "Thema",
    title: "Titel",
    name: "Name",
    email: "E-Mail-Adresse",
    password: "Passwort",
    inquiry_text: "Bürgeranfrage",
    body: "Text",
    url: "Internetadresse",
    session_date: "Sitzungsdatum",
  };
  window.fetch = async (input, init = {}) => {
    const urlStr = typeof input === "string" ? input : (input && input.url) || "";
    const isApi = urlStr.startsWith("/api/") || urlStr.includes("/api/");
    if (isApi) {
      const tok = localStorage.getItem("ratspilot_token") || "";
      if (tok) {
        const hdrs = new Headers(init.headers || {});
        if (!hdrs.has("X-Session-Token")) hdrs.set("X-Session-Token", tok);
        init = { ...init, headers: hdrs };
      }
    }
    const resp = await origFetch(input, init);
    if (isApi && !resp.ok) {
      if (resp.status === 401 && localStorage.getItem("ratspilot_token") && !urlStr.includes("/api/auth/login")) {
        localStorage.removeItem("ratspilot_token");
        try {
          localStorage.removeItem("ratspilot_draft_autosave_v1");
        } catch (_) {}
      }
      const origJson = resp.json.bind(resp);
      resp.json = async () => {
        const data = await origJson();
        if (data && Array.isArray(data.detail)) {
          const human = data.detail
            .map((e) => {
              const field = Array.isArray(e.loc) ? e.loc[e.loc.length - 1] : "";
              const lbl = FIELD_LABELS_DE[field] || field || "Eingabe";
              return `${lbl}: ${e.msg === "field required" || e.msg === "Field required" ? "Pflichtfeld fehlt" : (e.msg || "ungültig")}`;
            })
            .join(" · ");
          data.detail = `Bitte prüfen Sie Ihre Angaben (${human}).`;
        } else if (data && data.detail && typeof data.detail === "object") {
          data.detail = JSON.stringify(data.detail);
        }
        return data;
      };
    }
    return resp;
  };
})();

async function withBusyButton(btn, busyLabel, fn) {
  if (!btn || btn.disabled) return;
  const old = btn.textContent;
  btn.disabled = true;
  if (busyLabel) btn.textContent = busyLabel;
  try {
    return await fn();
  } finally {
    btn.disabled = false;
    btn.textContent = old;
  }
}

const state = {
  bundeslaender: [],
  demos: [],
  attachedSources: [],
  currentResult: null,
  activeDocTab: "pruefantrag",
  editMode: false,
  vorlagePdfBase64: "",
  vorlagePdfFilename: "",
  currentVorlageResult: null,
  currentCitizenResult: null,
  budgetPdfBase64: "",
  budgetPdfFilename: "",
  currentFollowup: null,
  profile: null,
};

// ---- Erweitertes Fraktionsprofil: Formular <-> Datenobjekt ----
function addSchwerpunktRow(item = {}) {
  const row = document.createElement("div");
  row.className = "schwerpunkt-row";
  row.innerHTML = `
    <input type="text" class="sp-topic" placeholder="Thema (z. B. Schulwegsicherheit)" value="${escapeHtml(item.topic || "")}" />
    <input type="text" class="sp-position" placeholder="Position der Fraktion" value="${escapeHtml(item.position || "")}" />
    <select class="sp-prio" title="Priorität">
      <option value="1" ${Number(item.prioritaet) === 1 ? "selected" : ""}>Prio 1</option>
      <option value="2" ${!item.prioritaet || Number(item.prioritaet) === 2 ? "selected" : ""}>Prio 2</option>
      <option value="3" ${Number(item.prioritaet) === 3 ? "selected" : ""}>Prio 3</option>
    </select>
    <button type="button" class="btn-remove" title="Entfernen">&times;</button>`;
  row.querySelector(".btn-remove").addEventListener("click", () => row.remove());
  document.getElementById("profSchwerpunkte").appendChild(row);
}

function collectExtended() {
  const g = (id) => document.getElementById(id).value.trim();
  const schwerpunkte = Array.from(document.querySelectorAll(".schwerpunkt-row"))
    .map((row) => ({
      topic: row.querySelector(".sp-topic").value.trim(),
      position: row.querySelector(".sp-position").value.trim(),
      prioritaet: parseInt(row.querySelector(".sp-prio").value, 10) || 2,
    }))
    .filter((s) => s.topic);
  return {
    partei: g("profPartei"),
    leitbild: g("profLeitbild"),
    programm_kernforderungen: g("profProgramm"),
    rote_linien: g("profRoteLinien"),
    schwerpunkte,
    rolle: g("profRolle"),
    haushaltslinie: g("profHaushaltslinie"),
    sitze_fraktion: g("profSitzeFraktion"),
    sitze_gesamt: g("profSitzeGesamt"),
    ausschuesse: g("profAusschuesse"),
    einwohner: g("profEinwohner"),
    haushaltssicherung: document.getElementById("profHaushaltssicherung").checked,
    ortsteile_zielgruppen: g("profOrtsteile"),
    erfolge_projekte: g("profErfolge"),
    netzwerk_partner: g("profNetzwerk"),
    ton_stil: g("profTon"),
    oparl_url: document.getElementById("profOparlUrl") ? g("profOparlUrl") : "",
  };
}

function fillExtendedForm(ext) {
  ext = ext || {};
  const set = (id, v) => {
    const n = document.getElementById(id);
    if (n) n.value = v === 0 || v ? String(v) : "";
  };
  set("profPartei", ext.partei);
  if (document.getElementById("quickPartySelect")) set("quickPartySelect", ext.partei);
  set("profOparlUrl", ext.oparl_url);
  if (ext.oparl_url && document.getElementById("oparlCustomUrl") && !document.getElementById("oparlCustomUrl").value.trim()) {
    document.getElementById("oparlCustomUrl").value = ext.oparl_url;
  }
  const opHint = document.getElementById("profOparlHint");
  if (opHint) {
    const countyTxt = ext.county_name ? ` · Zuständiger Landkreis: ${ext.county_name}` : "";
    opHint.textContent = ext.oparl_url
      ? `Ratsportal verbunden ✓${countyTxt} — Vorlagen, Sitzungen und Tagesordnungen lassen sich direkt laden.`
      : `Wird beim Einrichten automatisch gesucht${countyTxt} (falls Ihre Stadt ein offenes Ratsportal anbietet).`;
  }
  set("profLeitbild", ext.leitbild);
  set("profProgramm", ext.programm_kernforderungen);
  set("profRoteLinien", ext.rote_linien);
  set("profRolle", ext.rolle);
  set("profHaushaltslinie", ext.haushaltslinie);
  set("profSitzeFraktion", ext.sitze_fraktion || "");
  set("profSitzeGesamt", ext.sitze_gesamt || "");
  set("profAusschuesse", ext.ausschuesse);
  set("profEinwohner", ext.einwohner || "");
  document.getElementById("profHaushaltssicherung").checked = !!ext.haushaltssicherung;
  set("profOrtsteile", ext.ortsteile_zielgruppen);
  set("profErfolge", ext.erfolge_projekte);
  set("profNetzwerk", ext.netzwerk_partner);
  set("profTon", ext.ton_stil);
  document.getElementById("profSchwerpunkte").innerHTML = "";
  (ext.schwerpunkte || []).forEach((s) => addSchwerpunktRow(s));
}

function updateCompleteness(c) {
  if (!c) return;
  document.getElementById("profPercent").textContent = `${c.percent} %`;
  document.getElementById("profBar").style.width = `${c.percent}%`;
  document.getElementById("profMissing").textContent = (c.missing || []).length
    ? `Noch offen: ${c.missing.join(", ")}`
    : "Profil vollständig.";
}

function renderProfileInsights(ins) {
  const box = document.getElementById("profileInsightsCard");
  if (!ins || !ins.used) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }
  const items = [];
  (ins.red_lines_hit || []).forEach((r) =>
    items.push(`<li class="warn-line">Berührt rote Linie: ${escapeHtml(r)} – vor Einreichung intern klären</li>`)
  );
  if (ins.strategy && ins.strategy.advice) {
    const st = ins.strategy;
    const seats = st.sitze_fraktion && st.sitze_gesamt
      ? ` (${st.sitze_fraktion} von ${st.sitze_gesamt} Sitzen${st.anteil_prozent ? `, ${st.anteil_prozent} %` : ""})`
      : "";
    items.push(`<li><strong>Empfohlenes Instrument:</strong> ${escapeHtml(st.preferred_instrument)}${escapeHtml(seats)}<br>${escapeHtml(st.advice)}</li>`);
  }
  (ins.matched_schwerpunkte || []).forEach((m) =>
    items.push(`<li><strong>Fraktions-Schwerpunkt „${escapeHtml(m.topic)}“</strong> (Prio ${m.prioritaet}): ${escapeHtml(m.position || "keine Position hinterlegt")}</li>`)
  );
  (ins.hints || []).forEach((h) => items.push(`<li>${escapeHtml(h)}</li>`));
  if (ins.haushaltssicherung) {
    items.push(`<li class="warn-line">Haushaltssicherung: neue freiwillige Ausgaben sind genehmigungspflichtig – Prüfantrag oder kostenneutrale Deckung bevorzugen.</li>`);
  }
  if (ins.framing && ins.framing.active) {
    items.push(
      `<li><strong>Programmatische Akzentuierung (${escapeHtml(ins.framing.active)} · ${escapeHtml(ins.framing.party_label)}):</strong> ${escapeHtml(ins.framing.paragraph)}</li>`
    );
  }
  box.innerHTML = `<h3>Aus dem Fraktionsprofil</h3><ul>${items.join("")}</ul>`;
  box.classList.remove("hidden");
}

async function triggerDocxDownload(markdownText, meta, docKind) {
  const token = localStorage.getItem("ratspilot_token") || "";
  const headers = { "Content-Type": "application/json" };
  if (token) headers["X-Session-Token"] = token;
  const r = await fetch("/api/export/docx", {
    method: "POST",
    headers,
    body: JSON.stringify({
      markdown_text: markdownText,
      meta: meta || {},
      doc_kind: docKind || "antrag",
    }),
  });
  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || "Word-Export fehlgeschlagen.");
  }
  const blob = await r.blob();
  const citySlug = (meta?.city || "kommune").toLowerCase().replace(/[^a-z0-9äöüß]+/g, "-");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${docKind}-${citySlug}.docx`;
  a.click();
  URL.revokeObjectURL(a.href);
}

const el = (id) => document.getElementById(id);

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderRichTextWithBadges(text) {
  let html = escapeHtml(text);
  const srcList = (state.currentResult && Array.isArray(state.currentResult.sources)) ? state.currentResult.sources : [];
  // Highlight [Q1], [Q2] as clickable citation pills with instant source tooltip
  html = html.replace(/\[(Q\d+)\]/g, (_, qid) => {
    const src = srcList.find((s) => s.id === qid);
    let tip = `Zur Belegstelle ${qid} im Quellenverzeichnis springen`;
    if (src) {
      const label = src.citation_label || src.title || qid;
      const snippet = src.primary_quote ? ` — „${String(src.primary_quote).slice(0, 120)}${String(src.primary_quote).length > 120 ? "…" : ""}“` : "";
      tip = `${qid} · ${label}${snippet} (Klicken für Vollzitat)`;
    }
    return `<a href="#src-${qid}" class="cite-pill doc-cite-pill" data-qid="${qid}" title="${escapeHtml(tip)}">[${qid}]</a>`;
  });
  // Highlight [OFFEN] and [OFFEN: ...] markers as clear review badges
  html = html.replace(/\[OFFEN(?::([^\]]+))?\]/g, (_, inner) => {
    const label = inner ? `[OFFEN:${inner}]` : `[OFFEN]`;
    return `<span class="open-pill doc-open-pill" title="Prüfpunkt: Vor Einreichung im Ratsbüro Zahlen oder Frist kurz prüfen">${label}</span>`;
  });
  return html;
}

function markdownToHtml(md) {
  const lines = String(md || "").split(/\r?\n/);
  const out = [];
  let listTag = null; // "ul" | "ol" | null
  let metaPairs = [];

  const closeList = () => {
    if (listTag) {
      out.push(`</${listTag}>`);
      listTag = null;
    }
  };

  const flushMeta = () => {
    if (!metaPairs.length) return;
    const rows = metaPairs
      .map(
        (pair) =>
          `<div class="doc-meta-row"><dt>${escapeHtml(pair.k)}</dt><dd>${pair.v}</dd></div>`
      )
      .join("");
    out.push(`<dl class="doc-meta-grid">${rows}</dl>`);
    metaPairs = [];
  };

  const formatInline = (line) => {
    let s = renderRichTextWithBadges(line);
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/\*([^*]+)\*/g, "<em>$1</em>");
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    s = s.replace(
      /(https?:\/\/[^\s<)]+)/g,
      '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>'
    );
    return s;
  };

  const META_KEY_RE = /^\*\*(Antragsteller|Adressat|Beratungsfolge|Datum|Rechtsgrundlage|Gremium|Drucksache|Fraktion|Anlass|Bezug|Federführung):\*\*\s*(.+)$/i;
  const BETREFF_RE = /^\*\*Betreff:\*\*\s*(.+)$/i;

  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      closeList();
      continue;
    }
    const metaMatch = trimmed.match(META_KEY_RE);
    if (metaMatch) {
      closeList();
      metaPairs.push({ k: metaMatch[1], v: formatInline(metaMatch[2]) });
      continue;
    }
    flushMeta();

    const betreffMatch = trimmed.match(BETREFF_RE);
    if (betreffMatch) {
      closeList();
      out.push(
        `<div class="doc-betreff-block"><span class="doc-betreff-lbl">Betreff</span><div class="doc-betreff-val">${formatInline(betreffMatch[1])}</div></div>`
      );
      continue;
    }
    if (trimmed === "---") {
      closeList();
      out.push("<hr class='divider' />");
      continue;
    }
    if (trimmed.startsWith("# ")) {
      closeList();
      out.push(`<h1>${formatInline(trimmed.slice(2))}</h1>`);
      continue;
    }
    if (trimmed.startsWith("## ")) {
      closeList();
      out.push(`<h2>${formatInline(trimmed.slice(3))}</h2>`);
      continue;
    }
    if (trimmed.startsWith("### ")) {
      closeList();
      out.push(`<h3>${formatInline(trimmed.slice(4))}</h3>`);
      continue;
    }
    if (trimmed.startsWith("> ")) {
      closeList();
      out.push(`<blockquote>${formatInline(trimmed.slice(2))}</blockquote>`);
      continue;
    }
    if (/^\d+\.\s+/.test(trimmed)) {
      if (listTag !== "ol") {
        closeList();
        out.push("<ol class='doc-ol'>");
        listTag = "ol";
      }
      const content = trimmed.replace(/^\d+\.\s+/, "");
      out.push(`<li>${formatInline(content)}</li>`);
      continue;
    }
    if (/^[-*]\s+/.test(trimmed)) {
      if (listTag !== "ul") {
        closeList();
        out.push("<ul>");
        listTag = "ul";
      }
      const content = trimmed.replace(/^[-*]\s+/, "");
      out.push(`<li>${formatInline(content)}</li>`);
      continue;
    }
    closeList();
    out.push(`<p>${formatInline(trimmed)}</p>`);
  }
  flushMeta();
  closeList();
  return out.join("\n");
}

function showSourceStatus(msg, isError = false) {
  const box = el("sourceStatusMsg");
  box.textContent = msg;
  box.classList.toggle("error", isError);
  box.classList.remove("hidden");
}

function updateActiveContextSummary() {
  const sum = el("activeContextSummary");
  if (!sum) return;
  const city = (el("cityInput")?.value || "").trim() || "Ort wählen";
  const council = (el("councilSelect")?.value || "").trim() || "Gremium";
  sum.textContent = `${city} · ${council}`;
}

async function copyWithFeedback(btn, text) {
  if (!text) return;
  await navigator.clipboard.writeText(text);
  const old = btn.textContent;
  btn.textContent = "Kopiert ✓";
  setTimeout(() => (btn.textContent = old), 1500);
}

function updateStateLawBadge(detected = true) {
  updateActiveContextSummary();
  const code = el("stateSelect").value;
  const bl = state.bundeslaender.find((b) => b.code === code);
  const pill = el("lawBadge");
  if (!bl) {
    pill.textContent = "Bundesland wählen!";
    pill.classList.add("warn");
    return;
  }
  const councilVal = (el("councilSelect").value || "").toLowerCase();
  const isCounty = councilVal.includes("kreis") || councilVal.includes("landkreis");
  if (!detected) {
    pill.textContent = `Bundesland prüfen (${bl.law_short})`;
    pill.title = `${bl.law_short} (${bl.name})`;
    pill.classList.add("warn");
  } else {
    pill.textContent = isCounty ? `Kreisrecht · ${bl.code}` : bl.law_short;
    pill.title = `${bl.law_short} (${bl.name})`;
    pill.classList.remove("warn");
  }
  const dl = el("councilSuggestions");
  dl.innerHTML = (bl.councils || []).map((c) => `<option value="${escapeHtml(c)}"></option>`).join("");
}

async function refreshArchiveStats() {
  const city = el("cityInput").value.trim();
  try {
    const r = await fetch(`/api/archive/stats?city=${encodeURIComponent(city)}`);
    if (!r.ok) return;
    const d = await r.json();
    el("archiveCountInfo").textContent = `${d.city_count || 0} Einträge für ${city || "Ort"} (Gesamt: ${d.total_all || 0})`;
  } catch (_) {
    // ignore
  }
}

function renderAttachedSources() {
  const container = el("attachedSourcesList");
  const count = state.attachedSources.length;
  el("sourceCountBadge").textContent = `${count} eigene Quelle${count === 1 ? "" : "n"}`;

  if (!count) {
    container.innerHTML = "";
    return;
  }

  const typeLabel = {
    pdf: "PDF-Dokument",
    url: "Internetseite",
    oparl: "Ratsportal",
    manual: "Textauszug",
  };

  container.innerHTML = state.attachedSources
    .map(
      (s, idx) => `
      <div class="source-chip">
        <div>
          <div class="source-chip-title">[Lokal ${idx + 1}] ${escapeHtml(s.title)}</div>
          <div class="source-chip-meta">
            ${escapeHtml(typeLabel[s.source_type] || "Quelle")} · ${escapeHtml(s.publisher || "")}
            ${s.page_count ? ` · ${s.page_count} ${s.page_count === 1 ? "Seite" : "Seiten"}` : ""}
          </div>
        </div>
        <button type="button" class="btn-remove" data-remove-idx="${idx}" title="Quelle entfernen">&times;</button>
      </div>`
    )
    .join("");

  container.querySelectorAll("[data-remove-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.getAttribute("data-remove-idx"));
      state.attachedSources.splice(idx, 1);
      renderAttachedSources();
    });
  });
}

async function refreshHistoryDropdown() {
  // History dropdown replaced by explicit per-idea / per-draft saving into Library & Tracker
}

function renderResult(result) {
  state.currentResult = result;
  el("emptyState").classList.add("hidden");
  el("resultContainer").classList.remove("hidden");

  const meta = result.meta || {};
  const comp = result.competency_check || {};
  const audit = result.audit || {};

  if (meta.pii_redacted_count > 0) {
    const piiBox = el("piiNotice");
    piiBox.textContent = `DSGVO-Schutz aktiv: ${meta.pii_redacted_count} personenbezogene Angabe(n) (E-Mail/Telefon/IBAN) wurden automatisch geschwärzt.`;
    piiBox.classList.remove("hidden");
  }

  const nonPublicWarn =
    (meta.non_public_markers || []).length > 0
      ? `<div class="open-pill" style="margin-top:6px;">Nicht-öffentlicher Hinweis erkannt (${escapeHtml(
          meta.non_public_markers.join(", ")
        )}) – Cloud-KI gesperrt, nur lokale Verarbeitung.</div>`
      : "";
  const jur = result.jurisdiction || {};
  const cityStateStr = [meta.city, meta.state_name || meta.state_code].filter(Boolean).join(" · ");
  const jMetaBits = [
    meta.law_short || jur.law ? `Rechtsrahmen: ${escapeHtml(meta.law_short || jur.law)}` : "",
    meta.council_type ? `Gremium: ${escapeHtml(meta.council_type)}` : "",
    comp.committee || jur.level ? `Zuständig: ${escapeHtml(comp.committee || jur.level)}` : "",
    comp.status ? escapeHtml(comp.status) : "",
    meta.archive_hits_added > 0 ? `+${meta.archive_hits_added} Unterlagen-Quelle eingebunden` : "",
  ].filter(Boolean);

  const legalRightsBits = [
    comp.legal_basis_motion ? `<strong>Antragsrecht:</strong> ${escapeHtml(comp.legal_basis_motion)}` : "",
    comp.legal_basis_inquiry ? `<strong>Fragerecht:</strong> ${escapeHtml(comp.legal_basis_inquiry)}` : "",
  ].filter(Boolean);

  el("jurisdictionCard").innerHTML = `
    <h3>Kommunalrechtliche Einordnung${cityStateStr ? ` (${escapeHtml(cityStateStr)})` : ""}</h3>
    ${jMetaBits.length ? `<div class="inline-muted-meta" style="margin:4px 0 8px;">${jMetaBits.join(" · ")}</div>` : ""}
    ${comp.explanation || jur.summary ? `<p style="margin:0 0 6px;">${escapeHtml(comp.explanation || jur.summary)}</p>` : ""}
    ${legalRightsBits.length ? `<div class="inline-muted-meta">${legalRightsBits.join(" · ")}</div>` : ""}
    ${nonPublicWarn}
  `;

  el("engineBadge").textContent = result.engine_used || "";
  renderProfileInsights(result.profile_insights);

  // Ideas Grid (each idea can be saved individually to Tracker/Calendar or Library)
  const ideasArr = result.ideas || [];
  el("ideasGrid").innerHTML = ideasArr
    .map((idea, idx) => {
      const openTxt = (idea.open_facts || idea.open_point || "").trim();
      const horizonTxt = (idea.effort_horizon || idea.horizon || "").trim();
      return `
      <article class="idea-card">
        <div class="idea-top">
          <span class="idea-instrument">${escapeHtml(idea.instrument || "Option")}</span>
          ${horizonTxt ? `<span class="idea-horizon">${escapeHtml(horizonTxt)}</span>` : ""}
        </div>
        <h3>${escapeHtml(idea.title)}</h3>
        <p>${renderRichTextWithBadges(idea.summary)}</p>
        ${openTxt ? `<div class="idea-open"><strong>Vor Ort zu klären:</strong> ${escapeHtml(openTxt)}</div>` : ""}
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:auto;padding-top:8px;">
          <button type="button" class="btn-secondary btn-small" data-save-idea-tracker="${idx}">In „Unsere Anträge“ merken</button>
          <button type="button" class="btn-link" data-save-idea-lib="${idx}">In Unterlagen ablegen</button>
        </div>
      </article>`;
    })
    .join("");

  el("ideasGrid").querySelectorAll("[data-save-idea-tracker]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const idea = ideasArr[Number(btn.getAttribute("data-save-idea-tracker"))];
      if (!idea) return;
      const r = await fetch("/api/tracker", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: meta.city || el("cityInput").value.trim(),
          council_type: meta.council_type || el("councilSelect").value.trim(),
          title: idea.title,
          motion_type: idea.instrument || "Prüfantrag",
          committee: comp.committee || "",
          status: "Entwurf",
          notes: `${idea.summary}\nOffen: ${idea.open_facts}`,
        }),
      });
      if (r.ok) {
        btn.textContent = "In „Unsere Anträge“ ✓";
        btn.disabled = true;
      }
    });
  });

  el("ideasGrid").querySelectorAll("[data-save-idea-lib]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const idea = ideasArr[Number(btn.getAttribute("data-save-idea-lib"))];
      if (!idea) return;
      const r = await fetch("/api/library/save-draft", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: meta.city || el("cityInput").value.trim(),
          title: idea.title,
          doc_kind: "idee",
          markdown_text: `${idea.title}\n\nInstrument: ${idea.instrument}\n\n${idea.summary}\n\nVor Ort zu klären: ${idea.open_facts}`,
          faction_name: meta.faction_name || el("factionInput").value.trim(),
        }),
      });
      if (r.ok) {
        btn.textContent = "In Unterlagen ✓";
        btn.disabled = true;
        refreshArchiveStats();
      }
    });
  });

  // Active Document Tab
  renderActiveDocument();

  // Open Verifications Box
  let checks = [...(audit.open_verifications || result.open_checks || [])];
  if (!checks.length && result.documents) {
    const allDocText = Object.values(result.documents).join("\n");
    const openMatches = Array.from(allDocText.matchAll(/\[OFFEN(?::\s*([^\]]+))?\]/g)).map((m) =>
      m[1] ? `Offene Angabe im Entwurf klären: ${m[1].trim()}` : "Offene [OFFEN]-Markierung im Entwurf vor Einreichung ausfüllen."
    );
    checks = Array.from(new Set(openMatches));
  }
  el("openChecksBox").innerHTML = checks.length
    ? `<h4>Offene Prüfpunkte vor Einreichung im Ratsbüro (${checks.length})</h4>
       <ul>${checks.map((c) => `<li>${escapeHtml(c)}</li>`).join("")}</ul>`
    : `<div class="helper-text" style="margin:0;">Keine offenen Platzhalter erkannt — Zahlen und Antragsfrist vor Einreichung kurz gegenprüfen.</div>`;

  // Full Sources Audit List
  const typeBadge = {
    pdf: "PDF-Vorlage",
    archive_pdf: "Eigene Unterlage (PDF)",
    manifesto_pdf: "Wahlprogramm",
    satzung_pdf: "Satzung / Geschäftsordnung",
    konzept_pdf: "Fachkonzept",
    vorlage_pdf: "Sitzungsvorlage",
    beschluss_pdf: "Ratsbeschluss",
    base_source: "Landesrecht / Förderung",
    media_source: "Lokalpresse",
    bund_dip: "Bundestags-Drucksache",
    oparl_archive: "Ratsportal",
    ris_html: "Ratsportal / Webseite",
    demo_archive: "Beispiel-Unterlage",
    url: "Webseite",
    oparl: "Ratsportal",
    manual: "Eigene Notiz",
    law: "Gemeinde-/Kreisordnung",
    profile: "Fraktionsprofil",
    funding_law: "Fachgesetz / Förderprogramm",
  };

  el("sourcesAuditList").innerHTML = (result.sources || [])
    .map(
      (s) => `
      <div class="audit-source-card" id="src-${escapeHtml(s.id)}">
        <div class="audit-source-head">
          <div>
            <span class="cite-pill">[${escapeHtml(s.id)}]</span>
            <strong>${escapeHtml(s.citation_label)}</strong>
          </div>
          <span class="badge-subtle">${escapeHtml(typeBadge[s.source_type] || s.source_type)}</span>
        </div>
        <div class="inline-muted-meta">
          Herausgeber/Quelle: ${escapeHtml(s.publisher)} · Stand/Abruf: ${escapeHtml(s.date)}
          ${
            s.url
              ? ` · <a href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer">Originalquelle öffnen ↗</a>`
              : ""
          }
        </div>
        <div class="audit-quote">
          <strong>Gefundene Textstelle:</strong> „${escapeHtml(s.primary_quote || "")}“
        </div>
      </div>`
    )
    .join("");

  bindCitationJumpLinks();
  if (typeof refreshDraftSessionSelect === "function") refreshDraftSessionSelect();
}

async function refreshDraftSessionSelect() {
  const sels = [el("draftAssignSession"), el("vorlageAssignSession")].filter(Boolean);
  if (!sels.length) return;
  try {
    const r = await fetch("/api/calendar/sessions");
    if (!r.ok) return;
    const d = await r.json();
    const upcoming = (d.items || []).filter((s) => s.days_until_session === null || s.days_until_session >= 0);
    const optsHtml =
      `<option value="">Ziel-Sitzung (optional später)</option>` +
      upcoming
        .map(
          (s) =>
            `<option value="${s.id}">${escapeHtml(s.session_date)} · ${escapeHtml(s.title)}${
              s.deadline_date ? ` (Frist: ${escapeHtml(s.deadline_date)})` : ""
            }</option>`
        )
        .join("");
    sels.forEach((sel) => {
      const curVal = sel.value;
      sel.innerHTML = optsHtml;
      if (curVal && upcoming.some((s) => String(s.id) === String(curVal))) sel.value = curVal;
    });
  } catch (_) {}
}

const DRAFT_AUTOSAVE_KEY = "ratundtat_draft_autosave";
let draftAutosaveTimer = null;

function saveDraftAutosaveNow() {
  try {
    if (state.editMode && state.currentResult && state.currentResult.documents && el("docEditor")) {
      state.currentResult.documents[state.activeDocTab] = el("docEditor").value;
    }
    const topic = el("topicInput") ? el("topicInput").value : "";
    const context = el("contextInput") ? el("contextInput").value : "";
    if (!topic.trim() && !context.trim() && !state.currentResult) {
      localStorage.removeItem(DRAFT_AUTOSAVE_KEY);
      return;
    }
    const snapshot = {
      topic,
      context,
      activeDocTab: state.activeDocTab || "pruefantrag",
      editMode: !!state.editMode,
      currentResult: state.currentResult || null,
      savedAt: new Date().toISOString(),
    };
    localStorage.setItem(DRAFT_AUTOSAVE_KEY, JSON.stringify(snapshot));
  } catch (_) {
    // ignore storage quota errors
  }
}

function scheduleDraftAutosave() {
  clearTimeout(draftAutosaveTimer);
  draftAutosaveTimer = setTimeout(saveDraftAutosaveNow, 250);
}

function clearDraftAutosave() {
  clearTimeout(draftAutosaveTimer);
  try {
    localStorage.removeItem(DRAFT_AUTOSAVE_KEY);
  } catch (_) {}
}

function inlineNodesToMd(node) {
  let out = "";
  node.childNodes.forEach((ch) => {
    if (ch.nodeType === 3) {
      out += ch.nodeValue || "";
    } else if (ch.nodeType === 1) {
      const tag = ch.tagName.toUpperCase();
      if (tag === "BR") {
        out += "\n";
      } else if (tag === "HR") {
        out += "\n\n---\n\n";
      } else if (tag === "DIV" || tag === "P") {
        const inner = inlineNodesToMd(ch).trim();
        if (inner) out += (out && !out.endsWith("\n") ? "\n\n" : "") + inner;
      } else if (tag === "STRONG" || tag === "B") {
        const inner = inlineNodesToMd(ch).trim();
        out += inner ? `**${inner}**` : "";
      } else if (tag === "EM" || tag === "I") {
        const inner = inlineNodesToMd(ch).trim();
        out += inner ? `*${inner}*` : "";
      } else if (tag === "CODE") {
        const inner = (ch.textContent || "").trim();
        out += inner.startsWith("[OFFEN") ? `\`${inner}\`` : inner;
      } else {
        out += inlineNodesToMd(ch);
      }
    }
  });
  return out;
}

function htmlViewerToMarkdown(viewerEl) {
  if (!viewerEl) return "";
  const blocks = [];
  const walkBlock = (node) => {
    if (node.nodeType === 3) {
      const t = (node.nodeValue || "").trim();
      if (t) blocks.push(t);
      return;
    }
    if (node.nodeType !== 1) return;
    const tag = node.tagName.toUpperCase();
    if (tag === "HR") {
      blocks.push("---");
    } else if (tag === "H1" || tag === "H2") {
      const t = inlineNodesToMd(node).trim();
      if (t) blocks.push(`# ${t}`);
    } else if (tag === "H3") {
      const t = inlineNodesToMd(node).trim();
      if (t) blocks.push(`## ${t}`);
    } else if (tag === "H4") {
      const t = inlineNodesToMd(node).trim();
      if (t) blocks.push(`### ${t}`);
    } else if (tag === "BLOCKQUOTE") {
      const lines = inlineNodesToMd(node)
        .split(/\r?\n/)
        .map((ln) => ln.trim())
        .filter(Boolean)
        .map((ln) => `> ${ln}`);
      if (lines.length) blocks.push(lines.join("\n"));
    } else if (tag === "UL") {
      const lis = Array.from(node.querySelectorAll(":scope > li"))
        .map((li) => `- ${inlineNodesToMd(li).trim()}`)
        .filter((x) => x.length > 2);
      if (lis.length) blocks.push(lis.join("\n"));
    } else if (tag === "OL") {
      const lis = Array.from(node.querySelectorAll(":scope > li"))
        .map((li, i) => `${i + 1}. ${inlineNodesToMd(li).trim()}`)
        .filter((x) => x.length > 3);
      if (lis.length) blocks.push(lis.join("\n"));
    } else if (tag === "DIV" && Array.from(node.children).some((c) => /^(DIV|P|H[1-4]|UL|OL|HR|BLOCKQUOTE)$/i.test(c.tagName))) {
      node.childNodes.forEach(walkBlock);
    } else {
      const t = inlineNodesToMd(node).trim();
      if (t) blocks.push(t);
    }
  };
  viewerEl.childNodes.forEach(walkBlock);
  return blocks.join("\n\n").replace(/\n{3,}/g, "\n\n").trim();
}

function syncInlineViewerToState() {
  const viewer = el("docViewer");
  const editor = el("docEditor");
  if (!state.editMode || !viewer || !state.currentResult) return;
  const md = htmlViewerToMarkdown(viewer);
  if (editor) editor.value = md;
  if (state.currentResult.documents) {
    state.currentResult.documents[state.activeDocTab] = md;
  }
}

function formatCleanOfficialSubmission(rawMd, sources) {
  const citedIds = [];
  String(rawMd || "").replace(/\[(Q\d+)\]/g, (_, qid) => {
    if (!citedIds.includes(qid)) citedIds.push(qid);
    return "";
  });
  let cleaned = String(rawMd || "")
    .replace(/[ \t]*\[Q\d+\]/g, "")
    .replace(/ +([.,;:!?])/g, "$1");
  const srcList = Array.isArray(sources) ? sources : [];
  const matched = citedIds
    .map((qid) => srcList.find((s) => s.id === qid))
    .filter(Boolean);
  if (matched.length && !/Bezugsunterlagen:/i.test(cleaned)) {
    const refs = matched.map((s) => `- ${s.citation_label || s.title}`).join("\n");
    cleaned = `${cleaned.trim()}\n\n## Bezugsunterlagen\n${refs}`;
  }
  return cleaned.trim();
}

function renderActiveDocument() {
  if (!state.currentResult) return;
  const docs = state.currentResult.documents || {};
  const rawMd = docs[state.activeDocTab] || "";
  const viewer = el("docViewer");
  const editor = el("docEditor");

  editor.value = rawMd;
  viewer.innerHTML = markdownToHtml(rawMd);
  viewer.classList.remove("hidden");
  editor.classList.add("hidden");
  viewer.contentEditable = state.editMode ? "true" : "false";
  viewer.classList.toggle("is-inline-editing", !!state.editMode);
  if (el("docInlineEditHint")) el("docInlineEditHint").classList.toggle("hidden", !state.editMode);

  el("btnToggleEdit").textContent = state.editMode ? "Fertig bearbeitet ✓" : "Bearbeiten";
  document.querySelectorAll(".dtab").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-doc") === state.activeDocTab);
  });
  if (!state.editMode) bindCitationJumpLinks();
}

function bindCitationJumpLinks() {
  document.querySelectorAll(".cite-pill[data-qid]").forEach((link) => {
    link.addEventListener("click", (ev) => {
      const qid = link.getAttribute("data-qid");
      const target = document.getElementById(`src-${qid}`);
      if (target) {
        ev.preventDefault();
        let det = target.closest("details");
        while (det) {
          det.open = true;
          det = det.parentElement ? det.parentElement.closest("details") : null;
        }
        target.scrollIntoView({ behavior: "smooth", block: "center" });
        target.classList.add("highlight");
        setTimeout(() => target.classList.remove("highlight"), 2200);
      }
    });
  });
}

async function init() {
  const resp = await fetch("/api/config");
  const cfg = await resp.json();
  state.bundeslaender = cfg.bundeslaender || [];
  state.demos = cfg.demos || [];

  // Populate Bundesländer
  const stateSel = el("stateSelect");
  const stateOpts = state.bundeslaender
    .map((b) => `<option value="${b.code}">${escapeHtml(b.name)} (${escapeHtml(b.law_short)})</option>`)
    .join("");
  stateSel.innerHTML = stateOpts;
  el("profState").innerHTML = stateOpts;

  // Populate party dropdowns (Profil + 1-Minuten-Einrichtung)
  const partySel = el("profPartei");
  const quickPartySel = el("quickPartySelect");
  if ((cfg.party_profiles || []).length) {
    const optsHtml = cfg.party_profiles
      .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.label)}</option>`)
      .join("");
    if (partySel) partySel.innerHTML = optsHtml;
    if (quickPartySel) quickPartySel.innerHTML = optsHtml;
  }
  if (partySel && quickPartySel) {
    quickPartySel.addEventListener("change", () => {
      partySel.value = quickPartySel.value;
    });
    partySel.addEventListener("change", () => {
      quickPartySel.value = partySel.value;
    });
  }

  // Apply persisted faction profile
  state.profile = cfg.profile || null;
  if (state.profile) {
    el("cityInput").value = state.profile.city || "Kerpen";
    stateSel.value = state.profile.state_code || "NW";
    el("councilSelect").value = state.profile.council_type || "Rat der Stadt";
    el("factionInput").value = state.profile.faction_name || "Ratsfraktion vor Ort";
    el("profCity").value = state.profile.city || "Kerpen";
    el("profState").value = state.profile.state_code || "NW";
    el("profCouncil").value = state.profile.council_type || "Rat der Stadt";
    el("profFaction").value = state.profile.faction_name || "Ratsfraktion vor Ort";
    el("profAddress").value = state.profile.letterhead_address || "";
    el("profSignatory").value = state.profile.signatory_name || "";
    el("profDeadlineDays").value = String(state.profile.motion_deadline_days || 14);
    el("profManifesto").value = state.profile.manifesto_notes || "";
    fillExtendedForm(state.profile.extended);
    updateCompleteness(state.profile.completeness);
  } else {
    stateSel.value = "NW";
  }
  function updateProfileLetterheadPreview() {
    const fac = (el("profFaction")?.value || el("factionInput")?.value || "Ratsfraktion Musterstadt").trim();
    const city = (el("profCity")?.value || el("cityInput")?.value || "Kerpen").trim();
    const council = (el("profCouncil")?.value || el("councilSelect")?.value || "Rat der Stadt").trim();
    const addr = (el("profAddress")?.value || "").trim();
    const sign = (el("profSignatory")?.value || "").trim() || fac;
    const dateDe = new Date().toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });
    if (el("profPrevFaction")) el("profPrevFaction").textContent = fac.toUpperCase();
    if (el("profPrevAddress")) el("profPrevAddress").textContent = [ `${council} ${city}`, addr ].filter(Boolean).join(" · ");
    if (el("profPrevDate")) el("profPrevDate").textContent = `${city}, den ${dateDe}`;
    if (el("profPrevSign")) el("profPrevSign").textContent = sign;
  }
  ["profCity", "profCouncil", "profFaction", "profAddress", "profSignatory"].forEach((fid) => {
    if (el(fid)) el(fid).addEventListener("input", updateProfileLetterheadPreview);
  });
  updateProfileLetterheadPreview();
  updateStateLawBadge(true);
  if (el("quickSetupDetails")) {
    const isSetupDone =
      localStorage.getItem("ratundtat_setup_done") === "1" ||
      !!(state.profile && (state.profile.letterhead_address || state.profile.signatory_name));
    if (isSetupDone) {
      el("quickSetupDetails").removeAttribute("open");
      if (el("quickSetupSummaryLabel") && state.profile) {
        el("quickSetupSummaryLabel").textContent = `Eingerichtet für ${state.profile.city || "Kommune"} · ${
          state.profile.council_type || "Rat"
        } (ändern / PDFs nachladen)`;
      }
    }
  }

  // Populate Glossary (plain-language civic guide)
  const glossaryBox = el("civicGlossaryBox");
  if (glossaryBox && (cfg.glossary || []).length) {
    glossaryBox.innerHTML = cfg.glossary
      .map(
        (g) => `<div class="audit-source-card">
          <strong style="color:var(--accent);">${escapeHtml(g.term)}</strong>
          <div class="helper-text" style="color:var(--ink);margin:2px 0 0;">${escapeHtml(g.explanation)}</div>
        </div>`
      )
      .join("");
  }

  function renderStarterPack(items) {
    const box = el("starterPackList");
    if (!box) return;
    box.innerHTML = (items || [])
      .map(
        (it) => `<div class="audit-source-card">
          <div class="audit-source-head">
            <strong>${escapeHtml(it.title)}</strong>
            <span class="${it.source_type === "media_source" ? "open-pill" : "cite-pill"}">${escapeHtml(it.paper_type)}</span>
          </div>
          <div class="inline-muted-meta">
            ${escapeHtml(it.excerpt)}
            ${it.url ? ` · <a href="${escapeHtml(it.url)}" target="_blank" rel="noopener noreferrer">Öffnen ↗</a>` : ""}
          </div>
        </div>`
      )
      .join("");
  }
  renderStarterPack(cfg.starter_pack || []);

  await refreshArchiveStats();

  // City auto-detect Bundesland (no silent NRW override)
  let cityTimer = null;
  el("cityInput").addEventListener("input", () => {
    clearTimeout(cityTimer);
    cityTimer = setTimeout(async () => {
      const city = el("cityInput").value.trim();
      await refreshArchiveStats();
      if (city.length < 3) return;
      const r = await fetch(`/api/detect-state?city=${encodeURIComponent(city)}`);
      if (r.ok) {
        const d = await r.json();
        if (d.detected && d.state_code) {
          el("stateSelect").value = d.state_code;
          updateStateLawBadge(true);
          updateProfileLetterheadPreview();
  if (el("quickSetupDetails")) {
    const isSetupDone =
      localStorage.getItem("ratundtat_setup_done") === "1" ||
      !!(state.profile && (state.profile.letterhead_address || state.profile.signatory_name));
    if (isSetupDone) {
      el("quickSetupDetails").removeAttribute("open");
      if (el("quickSetupSummaryLabel") && state.profile) {
        el("quickSetupSummaryLabel").textContent = `Eingerichtet für ${state.profile.city || "Kommune"} · ${
          state.profile.council_type || "Rat"
        } (ändern / PDFs nachladen)`;
      }
    }
  }
        } else {
          updateStateLawBadge(false);
        }
      }
    }, 250);
  });

  el("stateSelect").addEventListener("change", () => updateStateLawBadge(true));
  el("councilSelect").addEventListener("input", () => updateStateLawBadge(true));

  // Local FTS5 Archive actions
  el("btnSeedArchive").addEventListener("click", async () => {
    const city = el("cityInput").value.trim() || "Kerpen";
    showSourceStatus(`Lade Beispieldaten für ${city} …`);
    const r = await fetch("/api/archive/seed-sample", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city }),
    });
    const d = await r.json();
    showSourceStatus(d.message || "Beispieldaten geladen.", !r.ok);
    await refreshArchiveStats();
  });

  el("btnSyncOparlArchive").addEventListener("click", async () => {
    const city = el("cityInput").value.trim();
    const customUrl = el("oparlCustomUrl").value.trim();
    showSourceStatus(`Lade aktuelle Vorlagen aus dem Ratsportal für ${city} …`);
    const r = await fetch("/api/archive/sync-oparl", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city, custom_oparl_url: customUrl, max_pages: 5 }),
    });
    const d = await r.json();
    showSourceStatus(d.message || "Vorlagen aus dem Ratsportal übernommen.", !d.connected);
    await refreshArchiveStats();
  });

  el("btnSearchArchive").addEventListener("click", async () => {
    const city = el("cityInput").value.trim();
    const query = el("archiveQueryInput").value.trim() || el("topicInput").value.trim();
    const box = el("archiveResults");
    const r = await fetch("/api/archive/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city, query, limit: 6 }),
    });
    const d = await r.json();
    const items = d.items || [];
    if (!items.length) {
      box.innerHTML = `<div class="helper-text">Keine Treffer in den Unterlagen für ${escapeHtml(city)}. Laden Sie z. B. ein PDF hoch oder klicken Sie auf „Beispieldaten laden“.</div>`;
      return;
    }
    box.innerHTML = items
      .map(
        (it, i) => `
        <div class="oparl-item">
          <div>
            <strong>${escapeHtml(it.title)}</strong>
            <div class="source-chip-meta">${escapeHtml(it.paper_type)} · ${escapeHtml(it.date)}</div>
          </div>
          <button type="button" class="btn-secondary btn-small" data-arch-idx="${i}">Als Quelle</button>
        </div>`
      )
      .join("");
    box.querySelectorAll("[data-arch-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const chosen = items[Number(btn.getAttribute("data-arch-idx"))];
        state.attachedSources.push(chosen);
        renderAttachedSources();
        btn.textContent = "Übernommen ✓";
        btn.disabled = true;
      });
    });
  });

  el("archivePdfInput").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const city = el("cityInput").value.trim() || "Kommune";
    showSourceStatus(`Lese PDF „${file.name}“ seitenweise in die Unterlagen für ${city} ein …`);
    const reader = new FileReader();
    reader.onload = async () => {
      try {
        const r = await fetch("/api/archive/index-pdf", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city,
            filename: file.name,
            content_base64: String(reader.result || ""),
          }),
        });
        const d = await r.json();
        if (!r.ok) throw new Error(d.detail || "Speichern in den Unterlagen fehlgeschlagen.");
        showSourceStatus(d.message);
        await refreshArchiveStats();
      } catch (err) {
        showSourceStatus(err.message, true);
      }
    };
    reader.readAsDataURL(file);
    e.target.value = "";
  });

  // Source input tabs (scoped strictly to buttons with data-stab)
  document.querySelectorAll(".stab[data-stab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".stab[data-stab]").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".stab-pane").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      const targetPane = el(`stab-${btn.getAttribute("data-stab")}`);
      if (targetPane) targetPane.classList.add("active");
    });
  });

  // PDF Upload -> Base64 extraction (+ optional auto-save to Library)
  const handlePdfFile = async (file) => {
    if (!file) return;
    showSourceStatus(`Lese PDF „${file.name}“ seitengenau ein …`);
    const reader = new FileReader();
    reader.onload = async () => {
      try {
        const b64 = String(reader.result || "");
        const r = await fetch("/api/sources/pdf", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            filename: file.name,
            content_base64: b64,
          }),
        });
        const data = await r.json();
        if (!r.ok) throw new Error(data.detail || "PDF-Fehler");
        state.attachedSources.push(data);
        renderAttachedSources();
        let extraMsg = "";
        if (el("pdfAutoSaveLibrary") && el("pdfAutoSaveLibrary").checked) {
          const city = el("cityInput").value.trim() || "Kommune";
          const rArch = await fetch("/api/archive/index-pdf", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ city, filename: file.name, content_base64: b64 }),
          });
          if (rArch.ok) {
            extraMsg = " & in den Unterlagen gespeichert";
            await refreshArchiveStats();
          }
        }
        showSourceStatus(`PDF „${data.title}“ (${data.page_count} Seiten) als Quelle hinzugefügt${extraMsg}.`);
      } catch (err) {
        showSourceStatus(err.message, true);
      }
    };
    reader.readAsDataURL(file);
  };

  el("pdfFileInput").addEventListener("change", (e) => {
    if (e.target.files && e.target.files[0]) {
      handlePdfFile(e.target.files[0]);
      e.target.value = "";
    }
  });

  const dropzone = document.querySelector(".dropzone");
  dropzone.addEventListener("dragover", (e) => e.preventDefault());
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handlePdfFile(e.dataTransfer.files[0]);
    }
  });

  // URL Source fetch
  el("btnAddUrl").addEventListener("click", async () => {
    const url = el("urlSourceInput").value.trim();
    if (!url) return;
    showSourceStatus("Lade Internetseite und lese Text aus …");
    try {
      const r = await fetch("/api/sources/url", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Internetadresse konnte nicht geladen werden.");
      state.attachedSources.push(data);
      el("urlSourceInput").value = "";
      renderAttachedSources();
      showSourceStatus(`Internet-Quelle „${data.title}“ erfolgreich eingebunden.`);
    } catch (err) {
      showSourceStatus(err.message, true);
    }
  });

  // OParl RIS Search
  el("btnSearchOparl").addEventListener("click", async () => {
    const city = el("cityInput").value.trim();
    const query = el("oparlQueryInput").value.trim() || el("topicInput").value.trim();
    const customUrl = el("oparlCustomUrl").value.trim();
    const box = el("oparlResults");
    box.innerHTML = `<div class="helper-text">Frage öffentliches Ratsportal ab …</div>`;
    try {
      const r = await fetch("/api/sources/oparl", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ city, query, custom_oparl_url: customUrl }),
      });
      const data = await r.json();
      showSourceStatus(data.message || "Abfrage des Ratsportals abgeschlossen.", !data.connected);
      const papers = data.papers || [];
      box.innerHTML = papers
        .map(
          (p, i) => `
          <div class="oparl-item">
            <div>
              <strong>${escapeHtml(p.title)}</strong>
              <div class="source-chip-meta">${escapeHtml(p.publisher)} · ${escapeHtml(p.date)}</div>
            </div>
            <button type="button" class="btn-secondary btn-small" data-oparl-idx="${i}">Übernehmen</button>
          </div>`
        )
        .join("");

      box.querySelectorAll("[data-oparl-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = papers[Number(btn.getAttribute("data-oparl-idx"))];
          state.attachedSources.push(item);
          renderAttachedSources();
          btn.textContent = "Übernommen ✓";
          btn.disabled = true;
        });
      });
    } catch (err) {
      box.innerHTML = "";
      showSourceStatus(err.message, true);
    }
  });

  // Manual Source Add
  el("btnAddManual").addEventListener("click", () => {
    const title = el("manualTitle").value.trim();
    const publisher = el("manualPublisher").value.trim() || "Interne Fraktionsunterlage";
    const excerpt = el("manualExcerpt").value.trim();
    if (!title || !excerpt) {
      showSourceStatus("Bitte Titel und Textauszug für die eigene Quelle angeben.", true);
      return;
    }
    state.attachedSources.push({
      source_type: "manual",
      title,
      publisher,
      url: "",
      date: new Date().toISOString().slice(0, 10),
      excerpt,
    });
    el("manualTitle").value = "";
    el("manualPublisher").value = "";
    el("manualExcerpt").value = "";
    renderAttachedSources();
    showSourceStatus(`Quelle „${title}“ hinzugefügt.`);
  });

  // Explicit GDPR / PII scrub button
  el("btnAnonymize").addEventListener("click", async () => {
    const text = el("contextInput").value;
    if (!text.trim()) return;
    const r = await fetch("/api/anonymize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (r.ok) {
      const d = await r.json();
      el("contextInput").value = d.cleaned_text;
      const piiBox = el("piiNotice");
      piiBox.textContent =
        d.total_redacted > 0
          ? `DSGVO-Bereinigung durchgeführt: ${d.total_redacted} personenbezogene Angabe(n) entfernt.`
          : "DSGVO-Check: Keine E-Mail-Adressen, Telefonnummern oder IBANs erkannt.";
      piiBox.classList.remove("hidden");
    }
  });

  // LLM Provider label update
  el("llmProvider").addEventListener("change", () => {
    const opt = el("llmProvider").selectedOptions[0];
    el("llmSummaryLabel").textContent = opt ? opt.textContent : "";
  });

  // Document tabs
  document.querySelectorAll(".dtab").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (state.editMode && state.currentResult) {
        syncInlineViewerToState();
      }
      document.querySelectorAll(".dtab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.activeDocTab = btn.getAttribute("data-doc");
      renderActiveDocument();
      saveDraftAutosaveNow();
    });
  });

  // Document actions (Inline WYSIWYG Edit on Briefpapier, Copy, Print)
  el("btnToggleEdit").addEventListener("click", () => {
    if (!state.currentResult) return;
    if (state.editMode) {
      syncInlineViewerToState();
    }
    state.editMode = !state.editMode;
    renderActiveDocument();
    if (state.editMode && el("docViewer")) {
      el("docViewer").focus();
    }
    saveDraftAutosaveNow();
  });

  if (el("topicInput")) el("topicInput").addEventListener("input", scheduleDraftAutosave);
  if (el("contextInput")) el("contextInput").addEventListener("input", scheduleDraftAutosave);
  if (el("docViewer")) {
    el("docViewer").addEventListener("input", () => {
      if (state.editMode) {
        syncInlineViewerToState();
        scheduleDraftAutosave();
      }
    });
  }
  if (el("docEditor")) {
    el("docEditor").addEventListener("input", () => {
      if (state.currentResult && state.currentResult.documents) {
        state.currentResult.documents[state.activeDocTab] = el("docEditor").value;
      }
      scheduleDraftAutosave();
    });
  }

  el("btnCopyDoc").addEventListener("click", async () => {
    if (!state.currentResult) return;
    if (state.editMode) syncInlineViewerToState();
    const rawTxt = state.currentResult.documents[state.activeDocTab] || "";
    const cleanTxt = formatCleanOfficialSubmission(rawTxt, state.currentResult.sources);
    await copyWithFeedback(el("btnCopyDoc"), cleanTxt);
  });

  if (el("btnSettingsGoToGate")) {
    el("btnSettingsGoToGate").addEventListener("click", () => {
      sessionStorage.removeItem("ratspilot_guest");
      showLandingGate();
    });
  }

  el("btnPrintDoc").addEventListener("click", () => window.print());

  let activeLibCategory = "all";

  const modeToNavGroup = {
    uebersicht: "uebersicht",
    antrag: "antraege",
    vorlage: "antraege",
    buerger: "antraege",
    tracker: "tracker",
    kalender: "kalender",
    bibliothek: "unterlagen",
    haushalt: "unterlagen",
    kontakte: "profile_menu",
    radar: "uebersicht",
    profil: "profile_menu",
    settings: "profile_menu",
  };

  function setAccountPillLabel(txt) {
    if (el("accountPillLabel")) {
      el("accountPillLabel").textContent = txt;
    } else if (el("btnAccountPill")) {
      el("btnAccountPill").textContent = txt;
    }
  }

  let currentActiveMode = "uebersicht";

  function activateMode(rawMode) {
    let mode = rawMode || "uebersicht";
    if (mode === "haushalt") {
      activeLibCategory = "haushalt";
      mode = "bibliothek";
    }
    const prevMode = currentActiveMode;
    currentActiveMode = mode;
    const navGrp = modeToNavGroup[mode] || "uebersicht";
    document.querySelectorAll(".group-btn[data-nav-group]").forEach((g) => {
      g.classList.toggle("active", g.getAttribute("data-nav-group") === navGrp);
    });
    if (el("btnAccountPill")) {
      el("btnAccountPill").classList.toggle("active", navGrp === "profile_menu");
    }
    document.querySelectorAll(".inline-mode-switch button[data-switch-mode]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-switch-mode") === mode);
    });
    [
      "uebersicht",
      "antrag",
      "vorlage",
      "buerger",
      "kalender",
      "tracker",
      "haushalt",
      "profil",
      "bibliothek",
      "kontakte",
      "radar",
      "settings",
    ].forEach((m) => {
      if (el(`mode-${m}`)) el(`mode-${m}`).classList.toggle("hidden", m !== mode);
    });
    if (prevMode !== mode) {
      window.scrollTo({ top: 0, left: 0, behavior: "auto" });
    }
    if (mode === "uebersicht" && typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
    if (mode === "kalender" && typeof refreshCalendarView === "function") refreshCalendarView();
    if (mode === "tracker") refreshTrackerList();
    if (mode === "bibliothek") refreshLibrary();
    if (mode === "kontakte" && typeof refreshContacts === "function") refreshContacts();
    if (mode === "radar") refreshRadarView();
    if (mode === "settings") {
      refreshSettingsAndAuth();
      if (typeof refreshStorageStats === "function") refreshStorageStats();
    }
  }

  // --- Mode 9: Einstellungen, Konto & Supabase ---
  function getSessionToken() {
    return localStorage.getItem("ratspilot_token") || "";
  }

  function applyAppSettings(s) {
    if (!s) return;
    document.body.classList.toggle("font-large", s.font_scale === "large");
    if (el("framingSelect") && s.default_framing) el("framingSelect").value = s.default_framing;
    if (el("autoArchiveCheckbox") && typeof s.default_auto_archive === "boolean") {
      el("autoArchiveCheckbox").checked = s.default_auto_archive;
    }
    if (el("pdfAutoSaveLibrary") && typeof s.default_auto_save_pdf === "boolean") {
      el("pdfAutoSaveLibrary").checked = s.default_auto_save_pdf;
    }
    if (el("setDefaultFraming")) el("setDefaultFraming").value = s.default_framing || "aus";
    if (el("setFontScale")) el("setFontScale").value = s.font_scale || "normal";
    if (el("setAutoArchive")) el("setAutoArchive").checked = s.default_auto_archive !== false;
    if (el("setAutoSavePdf")) el("setAutoSavePdf").checked = s.default_auto_save_pdf !== false;
    if (el("setAuthMode")) el("setAuthMode").value = s.auth_mode || "local";
    if (el("setSupabaseUrl")) el("setSupabaseUrl").value = s.supabase_url || "";
    if (el("setSupabaseKey")) el("setSupabaseKey").value = "";
    if (el("setSupabaseStatus")) {
      el("setSupabaseStatus").textContent = s.supabase_configured ? "(verbunden ✓)" : "(nicht konfiguriert)";
    }
  }

  function renderAuthContext(ctx) {
    const auth = !!(ctx && ctx.authenticated && ctx.user);
    el("authGuestBox").classList.toggle("hidden", auth);
    el("authUserBox").classList.toggle("hidden", !auth);
    if (!auth) {
      el("authStatusPill").textContent = "Lokal (Gast)";
      setAccountPillLabel("Fraktion & Kontakte");
      return;
    }
    const u = ctx.user;
    const f = ctx.faction || {};
    const roleLabelMap = {
      vorsitz: "Fraktionsvorsitz",
      geschaeftsstelle: "Geschäftsführung",
      mitglied: "Ratsmitglied",
      sachkundig: "Sachkundige/r Bürger/in",
    };
    const humanRole = (r) => roleLabelMap[r] || r || "Ratsmitglied";
    el("authStatusPill").textContent = `${u.display_name} (${humanRole(u.member_role)})`;
    setAccountPillLabel(`${u.display_name} · ${f.name || "Fraktion"}`);
    const isAdmin = u.member_role === "vorsitz" || u.member_role === "geschaeftsstelle";
    el("factionWorkspaceBanner").innerHTML = `
      <h3>Fraktionsbereich: ${escapeHtml(f.name || "Fraktion")}</h3>
      <div class="jurisdiction-meta">
        <span class="j-tag">Kommune: ${escapeHtml(f.city || "")} (${escapeHtml(f.state_code || "")})</span>
        <span class="j-tag">Einladungscode: <strong>${escapeHtml(f.invite_code || "")}</strong></span>
        <span class="j-tag">Ihre Rolle: ${escapeHtml(humanRole(u.member_role))}</span>
      </div>
      ${isAdmin ? `<div style="margin-top:8px;"><button type="button" id="btnRotateInvite" class="btn-secondary btn-small">Neuen Einladungscode erzeugen (alten sperren)</button></div>` : ""}`;
    if (isAdmin && el("btnRotateInvite")) {
      el("btnRotateInvite").addEventListener("click", () => {
        withBusyButton(el("btnRotateInvite"), "Erzeuge Code …", async () => {
          const r = await fetch("/api/auth/rotate-invite", {
            method: "POST",
            headers: { "X-Session-Token": getSessionToken() },
          });
          const d = await r.json().catch(() => ({}));
          if (!r.ok) return authMsg(d.detail || "Einladungscode konnte nicht erneuert werden.", true);
          renderAuthContext(d);
          authMsg(d.message || "Neuer Einladungscode aktiv.");
        });
      });
    }
    el("uProfName").value = u.display_name || "";
    el("uProfRole").value = u.role_title || "";
    el("uProfCommittee").value = u.preferred_committee || "";
    el("uProfSignature").value = u.personal_signature || "";
    const roleOpts = ["vorsitz", "geschaeftsstelle", "mitglied", "sachkundig"];
    el("factionMembersList").innerHTML = (ctx.members || [])
      .map((m) => {
        const isSelf = m.id === u.id;
        const adminControls =
          isAdmin && !isSelf
            ? `<div style="display:flex;gap:8px;align-items:center;margin-top:6px;flex-wrap:wrap;">
                <select class="select-compact compact-control" data-member-role="${escapeHtml(m.id)}" aria-label="Rolle für ${escapeHtml(m.display_name)}" style="max-width:195px;">
                  ${roleOpts.map((r) => `<option value="${r}" ${r === m.member_role ? "selected" : ""}>${escapeHtml(humanRole(r))}</option>`).join("")}
                </select>
                <button type="button" class="btn-link" data-remove-member="${escapeHtml(m.id)}" style="color:var(--danger-ink);">Entfernen &amp; sperren</button>
              </div>`
            : "";
        return `<div class="audit-source-card">
          <strong>${escapeHtml(m.display_name)}</strong> (${escapeHtml(m.role_title)}) ·
          <span class="badge-subtle">${escapeHtml(humanRole(m.member_role))}</span>${isSelf ? ' <span class="cite-pill">Sie</span>' : ""}
          <div class="inline-muted-meta">${escapeHtml(m.email)}</div>
          ${adminControls}
        </div>`;
      })
      .join("");

    if (el("adminLlmSettingsBox")) {
      el("adminLlmSettingsBox").classList.toggle("hidden", !isAdmin);
    }

    if (isAdmin) {
      el("factionMembersList").querySelectorAll("[data-member-role]").forEach((sel) => {
        sel.addEventListener("change", async () => {
          const r = await fetch(`/api/auth/members/${encodeURIComponent(sel.getAttribute("data-member-role"))}/role`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json", "X-Session-Token": getSessionToken() },
            body: JSON.stringify({ member_role: sel.value }),
          });
          const d = await r.json().catch(() => ({}));
          if (!r.ok) return authMsg(d.detail || "Rolle konnte nicht geändert werden.", true);
          renderAuthContext(d);
          authMsg("Mitgliederrolle aktualisiert.");
        });
      });
      el("factionMembersList").querySelectorAll("[data-remove-member]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Mitglied wirklich entfernen und alle aktiven Sitzungen sofort sperren?")) return;
          const r = await fetch(`/api/auth/members/${encodeURIComponent(btn.getAttribute("data-remove-member"))}`, {
            method: "DELETE",
            headers: { "X-Session-Token": getSessionToken() },
          });
          const d = await r.json().catch(() => ({}));
          if (!r.ok) return authMsg(d.detail || "Mitglied konnte nicht entfernt werden.", true);
          renderAuthContext(d);
          authMsg(d.message || "Mitglied entfernt und gesperrt.");
        });
      });
    }
  }

  async function refreshSettingsAndAuth() {
    const token = getSessionToken();
    const [rMe, rSet] = await Promise.all([
      fetch("/api/auth/me", { headers: token ? { "X-Session-Token": token } : {} }),
      fetch("/api/settings"),
    ]);
    if (rMe.ok) renderAuthContext(await rMe.json());
    if (rSet.ok) applyAppSettings(await rSet.json());
  }

  function authMsg(msg, isError = false) {
    const b = el("authStatusMsg");
    b.textContent = msg;
    b.classList.toggle("error", isError);
    b.classList.remove("hidden");
  }

  el("btnAccountPill").addEventListener("click", () => activateMode("profil"));

  // Quick font-size toggle (A+ / A-) in topbar synced with localStorage & #setFontScale
  function applyQuickFontScale(isLarge) {
    document.body.classList.toggle("font-large", !!isLarge);
    if (el("setFontScale")) el("setFontScale").value = isLarge ? "large" : "normal";
    if (el("btnFontScaleQuick")) {
      el("btnFontScaleQuick").textContent = isLarge ? "A−" : "A+";
      el("btnFontScaleQuick").setAttribute("aria-pressed", isLarge ? "true" : "false");
    }
    try { localStorage.setItem("ratundtat_font_large", isLarge ? "1" : "0"); } catch (_) {}
  }
  try {
    if (localStorage.getItem("ratundtat_font_large") === "1") applyQuickFontScale(true);
  } catch (_) {}
  if (el("btnFontScaleQuick")) {
    el("btnFontScaleQuick").addEventListener("click", () => {
      applyQuickFontScale(!document.body.classList.contains("font-large"));
    });
  }

  el("btnSaveUserProfile").addEventListener("click", async () => {
    const r = await fetch("/api/auth/user-profile", {
      method: "PUT",
      headers: { "Content-Type": "application/json", "X-Session-Token": getSessionToken() },
      body: JSON.stringify({
        display_name: el("uProfName").value.trim(),
        role_title: el("uProfRole").value.trim(),
        preferred_committee: el("uProfCommittee").value.trim(),
        personal_signature: el("uProfSignature").value.trim(),
      }),
    });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) return authMsg(d.detail || "Speichern fehlgeschlagen.", true);
    renderAuthContext(d);
    authMsg("Persönliches Nutzerprofil gespeichert.");
  });

  el("btnDoLogout").addEventListener("click", async () => {
    await fetch("/api/auth/logout", { method: "POST", headers: { "X-Session-Token": getSessionToken() } });
    localStorage.removeItem("ratspilot_token");
    sessionStorage.removeItem("ratspilot_guest");
    clearDraftAutosave();
    renderAuthContext({ authenticated: false });
    showLandingGate();
  });

  if (el("btnChangePassword")) {
    el("btnChangePassword").addEventListener("click", () => {
      const cur = el("uProfCurPwd") ? el("uProfCurPwd").value : "";
      const nw = el("uProfNewPwd") ? el("uProfNewPwd").value : "";
      if (!cur || nw.length < 6) {
        return authMsg("Bitte geben Sie Ihr aktuelles Passwort und ein neues Passwort mit mindestens 6 Zeichen an.", true);
      }
      withBusyButton(el("btnChangePassword"), "Ändere …", async () => {
        const r = await fetch("/api/auth/change-password", {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Session-Token": getSessionToken() },
          body: JSON.stringify({ current_password: cur, new_password: nw }),
        });
        const d = await r.json().catch(() => ({}));
        if (!r.ok) return authMsg(d.detail || "Passwort konnte nicht geändert werden.", true);
        if (el("uProfCurPwd")) el("uProfCurPwd").value = "";
        if (el("uProfNewPwd")) el("uProfNewPwd").value = "";
        authMsg(d.message || "Passwort erfolgreich geändert ✓");
      });
    });
  }

  el("btnSaveAppSettings").addEventListener("click", () => {
    withBusyButton(el("btnSaveAppSettings"), "Speichere …", async () => {
      const box = el("settingsStatusMsg");
      try {
        const r = await fetch("/api/settings", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            default_framing: el("setDefaultFraming").value,
            font_scale: el("setFontScale").value,
            default_auto_archive: el("setAutoArchive").checked,
            default_auto_save_pdf: el("setAutoSavePdf").checked,
            auth_mode: el("setAuthMode").value,
            supabase_url: el("setSupabaseUrl").value.trim(),
            supabase_anon_key: el("setSupabaseKey").value.trim(),
          }),
        });
        const d = await r.json().catch(() => ({}));
        if (!r.ok) {
          box.textContent = d.detail || "Einstellungen konnten nicht gespeichert werden.";
          box.classList.add("error");
          box.classList.remove("hidden");
          return;
        }
        applyAppSettings(d);
        box.textContent = "Einstellungen gespeichert und direkt angewendet.";
        box.classList.remove("error", "hidden");
      } catch (_) {
        box.textContent = "Keine Verbindung zum Dienst.";
        box.classList.add("error");
        box.classList.remove("hidden");
      }
    });
  });

  // --- Searchable Municipality/County Dropdown + Geolocation Suggestion ---
  const municipalities = cfg.municipalities || [];
  const muniInput = el("quickMuniSearch");
  const muniList = el("quickMuniDropdown");

  function applyMunicipalityChoice(m) {
    if (!m) return;
    if (muniInput) muniInput.value = `${m.name} (${m.kind} · ${m.state_name})`;
    el("cityInput").value = m.name;
    el("stateSelect").value = m.state_code;
    if (m.council) el("councilSelect").value = m.council;
    updateStateLawBadge(true);
    updateProfileLetterheadPreview();
  if (el("quickSetupDetails")) {
    const isSetupDone =
      localStorage.getItem("ratundtat_setup_done") === "1" ||
      !!(state.profile && (state.profile.letterhead_address || state.profile.signatory_name));
    if (isSetupDone) {
      el("quickSetupDetails").removeAttribute("open");
      if (el("quickSetupSummaryLabel") && state.profile) {
        el("quickSetupSummaryLabel").textContent = `Eingerichtet für ${state.profile.city || "Kommune"} · ${
          state.profile.council_type || "Rat"
        } (ändern / PDFs nachladen)`;
      }
    }
  }
    refreshArchiveStats();
    if (typeof refreshDocumentChecklist === "function") refreshDocumentChecklist();
    if (muniList) muniList.classList.add("hidden");
  }

  let muniMatches = [];
  let muniActiveIdx = -1;

  function updateMuniHighlight() {
    if (!muniList) return;
    const opts = muniList.querySelectorAll("[data-muni-idx]");
    opts.forEach((opt, i) => {
      opt.classList.toggle("is-active", i === muniActiveIdx);
      if (i === muniActiveIdx) opt.scrollIntoView({ block: "nearest" });
    });
  }

  function renderMuniDropdown(filterText) {
    if (!muniList) return;
    const q = (filterText || "").trim().toLowerCase();
    muniMatches = municipalities
      .filter((m) => !q || `${m.name} ${m.state_name} ${m.kind}`.toLowerCase().includes(q))
      .slice(0, 30);
    muniActiveIdx = -1;

    if (!muniMatches.length) {
      muniList.innerHTML = `<div class="combo-item inline-muted-meta" style="cursor:default;">Kein Eintrag in der Vorauswahl – Sie können „${escapeHtml(filterText.trim())}“ einfach direkt übernehmen.</div>`;
    } else {
      muniList.innerHTML = muniMatches
        .map(
          (m, idx) => `<button type="button" class="combo-item" role="option" data-muni-idx="${idx}">
            <span><strong>${escapeHtml(m.name)}</strong></span>
            <span class="combo-item-meta">${escapeHtml(m.kind)} · ${escapeHtml(m.state_name)}</span>
          </button>`
        )
        .join("");
      muniList.querySelectorAll("[data-muni-idx]").forEach((btn) => {
        btn.addEventListener("mousedown", (ev) => {
          ev.preventDefault();
          applyMunicipalityChoice(muniMatches[Number(btn.getAttribute("data-muni-idx"))]);
        });
      });
    }
    muniList.classList.remove("hidden");
  }

  if (muniInput && muniList) {
    if (el("cityInput").value.trim()) {
      muniInput.value = el("cityInput").value.trim();
    }
    muniInput.addEventListener("focus", () => renderMuniDropdown(muniInput.value));
    muniInput.addEventListener("input", () => {
      renderMuniDropdown(muniInput.value);
      const plain = muniInput.value.split("(")[0].trim();
      if (plain) el("cityInput").value = plain;
    });
    muniInput.addEventListener("keydown", (ev) => {
      if (muniList.classList.contains("hidden")) return;
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        if (muniMatches.length) {
          muniActiveIdx = (muniActiveIdx + 1) % muniMatches.length;
          updateMuniHighlight();
        }
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        if (muniMatches.length) {
          muniActiveIdx = (muniActiveIdx - 1 + muniMatches.length) % muniMatches.length;
          updateMuniHighlight();
        }
      } else if (ev.key === "Enter" && muniActiveIdx >= 0 && muniMatches[muniActiveIdx]) {
        ev.preventDefault();
        applyMunicipalityChoice(muniMatches[muniActiveIdx]);
      } else if (ev.key === "Escape") {
        muniList.classList.add("hidden");
      }
    });
    muniInput.addEventListener("blur", () => {
      setTimeout(() => muniList.classList.add("hidden"), 150);
    });
  }

  if (el("btnUseLocation")) {
    el("btnUseLocation").addEventListener("click", () => {
      const sugBox = el("geoSuggestionBox");
      const softHint = el("geoSoftHint");
      sugBox.classList.add("hidden");
      softHint.classList.add("hidden");

      const fallbackGraceful = (msg) => {
        softHint.textContent = msg;
        softHint.classList.remove("hidden");
        if (muniInput) {
          muniInput.focus();
          renderMuniDropdown("");
        }
      };

      if (!navigator.geolocation) {
        fallbackGraceful("Standorterkennung ist in diesem Browser nicht verfügbar – wählen Sie Ihre Kommune direkt oben in der Liste aus.");
        return;
      }

      const btn = el("btnUseLocation");
      const oldTxt = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Ermittle Standort …";

      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          btn.disabled = false;
          btn.textContent = oldTxt;
          try {
            const { latitude, longitude } = pos.coords;
            const r = await fetch(`/api/geo/locate?lat=${encodeURIComponent(latitude)}&lon=${encodeURIComponent(longitude)}`);
            if (!r.ok) {
              fallbackGraceful("Standort konnte gerade nicht zugeordnet werden – wählen Sie Ihre Kommune direkt in der Liste aus.");
              return;
            }
            const data = await r.json();
            const m = data.match;
            if (!m) {
              fallbackGraceful("Kein passender Ort gefunden – wählen Sie Ihre Kommune direkt in der Liste aus.");
              return;
            }
            // Pre-select visibly and allow 1-click accept OR 1-click change
            sugBox.innerHTML = `
              <div>
                <strong>Standort-Vorschlag:</strong> ${escapeHtml(m.name)} (${escapeHtml(m.kind)} · ${escapeHtml(m.state_name)})
              </div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <button type="button" class="btn-primary btn-small compact-control" id="btnAcceptGeo" style="width:auto;margin:0;">Übernehmen</button>
                <button type="button" class="btn-secondary btn-small" id="btnChangeGeo">Ändern</button>
              </div>`;
            sugBox.classList.remove("hidden");

            el("btnAcceptGeo").addEventListener("click", () => {
              applyMunicipalityChoice(m);
              sugBox.classList.add("hidden");
            });
            el("btnChangeGeo").addEventListener("click", () => {
              sugBox.classList.add("hidden");
              if (muniInput) {
                muniInput.value = "";
                muniInput.focus();
                renderMuniDropdown("");
              }
            });
          } catch (_) {
            fallbackGraceful("Standort konnte gerade nicht zugeordnet werden – wählen Sie Ihre Kommune direkt in der Liste aus.");
          }
        },
        () => {
          btn.disabled = false;
          btn.textContent = oldTxt;
          fallbackGraceful("Standort wurde nicht freigegeben – wählen Sie Ihre Kommune oder Ihren Kreis direkt in der Liste aus.");
        },
        { timeout: 8000, maximumAge: 300000 }
      );
    });
  }

  // 1-Click Quick Auto-Onboarding (fills library with base portals, newspapers, party resources & optional legal city crawl)
  if (el("btnQuickAutoSetup")) {
    el("btnQuickAutoSetup").addEventListener("click", async () => {
      const btn = el("btnQuickAutoSetup");
      const msg = el("quickSetupMsg");
      const old = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Richte Unterlagen ein …";
      try {
        const chosenCity = el("cityInput").value.trim() || "Kerpen";
        const chosenState = el("stateSelect").value || "NW";
        const chosenCouncil = el("councilSelect").value.trim() || "Rat der Stadt";
        const chosenFaction = el("factionInput").value.trim() || "Ratsfraktion vor Ort";

        const chosenParty = (el("quickPartySelect") && el("quickPartySelect").value) || (el("profPartei") && el("profPartei").value) || "";
        const mergedExt = { ...((state.profile && state.profile.extended) || {}), partei: chosenParty };

        // Persist chosen municipality, council & party to profile so reload keeps the selection
        const rProf = await fetch("/api/profile", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...(state.profile || {}),
            city: chosenCity,
            state_code: chosenState,
            council_type: chosenCouncil,
            faction_name: chosenFaction,
            extended: mergedExt,
            seed_base_sources: false,
          }),
        }).catch(() => null);
        if (rProf && rProf.ok) {
          state.profile = await rProf.json().catch(() => state.profile);
        }

        const r = await fetch("/api/onboarding/auto-setup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city: chosenCity,
            state_code: chosenState,
            party_id: chosenParty,
            website_url: el("quickCityWebUrl") ? el("quickCityWebUrl").value.trim() : "",
            include_sample_budgets: true,
            try_oparl_sync: false,
          }),
        });
        const d = await r.json();
        if (!r.ok) throw new Error(d.detail || "Einrichtung fehlgeschlagen.");
        msg.textContent = `${d.message} (${(d.steps || []).join(" · ")})`;
        msg.classList.remove("error", "hidden");
        localStorage.setItem("ratundtat_setup_done", "1");
        if (el("quickSetupSummaryLabel")) {
          el("quickSetupSummaryLabel").textContent = `Eingerichtet für ${chosenCity} · ${chosenCouncil} (ändern / PDFs nachladen)`;
        }
        await refreshArchiveStats();
        if (typeof refreshDocumentChecklist === "function") await refreshDocumentChecklist();
      } catch (err) {
        msg.textContent = err.message;
        msg.classList.add("error");
        msg.classList.remove("hidden");
      } finally {
        btn.disabled = false;
        btn.textContent = old;
      }
    });
  }

  // Guided Chat Notification Templates (Slack, Discord, Teams, E-Mail)
  const hookGuides = {
    slack: {
      ph: "Empfangs-Adresse aus Slack hier einfügen …",
      html: "<strong>Slack:</strong> 1. In Slack unter „Apps → Eingehende Nachrichten“ Ihren Fraktions-Kanal wählen. 2. Die erzeugte Empfangs-Adresse einfügen und auf „Test senden“ klicken.",
    },
    discord: {
      ph: "Empfangs-Adresse aus Discord hier einfügen …",
      html: "<strong>Discord:</strong> 1. Im Fraktions-Kanal auf Zahnrad → Integrationen → „Neue Empfangs-Adresse“ anlegen. 2. Adresse kopieren, hier einfügen und testen.",
    },
    teams: {
      ph: "Empfangs-Adresse aus Teams oder Chat-System einfügen …",
      html: "<strong>Teams / Fraktions-Chat:</strong> 1. Im Kanal einen automatischen Nachrichten-Empfänger anlegen. 2. Adresse hier einfügen und per Klick testen.",
    },
    n8n: {
      ph: "Weiterleitungs-Adresse (z. B. für automatische E-Mails) …",
      html: "<strong>E-Mail-Weiterleitung:</strong> 1. In Ihrem Automatisierungsdienst eine Empfangs-Adresse anlegen und mit E-Mail-Versand an die Fraktion verbinden. 2. Adresse hier eintragen.",
    },
  };

  document.querySelectorAll("[data-hook-tpl]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-hook-tpl]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const g = hookGuides[btn.getAttribute("data-hook-tpl")] || hookGuides.slack;
      if (el("hookHelpText")) el("hookHelpText").innerHTML = g.html;
      if (el("radarWebhookUrl")) el("radarWebhookUrl").placeholder = g.ph;
    });
  });

  if (el("btnTestWebhook")) {
    el("btnTestWebhook").addEventListener("click", async () => {
      radarStatus("Sende Test-Nachricht an Ihren Fraktions-Chat …");
      const r = await fetch("/api/radar/webhook-test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ webhook_url: el("radarWebhookUrl").value.trim() }),
      });
      const d = await r.json().catch(() => ({}));
      radarStatus(
        r.ok
          ? "Test-Nachricht erfolgreich gesendet ✓"
          : (d.detail || "Die Test-Nachricht konnte nicht zugestellt werden. Bitte prüfen Sie die Empfangs-Adresse und versuchen Sie es erneut."),
        !r.ok
      );
    });
  }

  // --- Landing / Login Gate + Guest Demo Mode ---
  function showAppShell(isAuthenticated) {
    if (el("landingGate")) el("landingGate").classList.add("hidden");
    if (el("appShell")) el("appShell").classList.remove("hidden");
    if (!isAuthenticated) {
      setAccountPillLabel("Fraktion & Kontakte");
    }
  }

  function showLandingGate() {
    if (el("appShell")) el("appShell").classList.add("hidden");
    if (el("landingGate")) el("landingGate").classList.remove("hidden");
  }

  function gateMsg(msg, isError = false) {
    const b = el("gateStatusMsg");
    if (!b) return;
    b.textContent = msg;
    b.classList.toggle("error", isError);
    b.classList.remove("hidden");
  }

  if (el("tabGateLogin") && el("tabGateRegister")) {
    const setGateTab = (mode) => {
      el("tabGateLogin").classList.toggle("active", mode === "login");
      el("tabGateRegister").classList.toggle("active", mode === "register");
      if (el("tabGateJoin")) el("tabGateJoin").classList.toggle("active", mode === "join");
      el("paneGateLogin").classList.toggle("hidden", mode !== "login");
      el("paneGateRegister").classList.toggle("hidden", mode === "login");
      if (el("gateRegFactionField")) el("gateRegFactionField").classList.toggle("hidden", mode === "join");
      if (el("gateRegInviteField")) el("gateRegInviteField").classList.toggle("hidden", mode !== "join");
      if (mode === "register" && el("gateRegInvite")) el("gateRegInvite").value = "";
      if (mode === "join" && el("gateRegFaction")) el("gateRegFaction").value = "";
      if (el("btnGateRegister")) {
        el("btnGateRegister").textContent = mode === "join" ? "Mit Einladungscode beitreten" : "Fraktionsbereich anlegen";
      }
    };
    el("tabGateLogin").addEventListener("click", () => setGateTab("login"));
    el("tabGateRegister").addEventListener("click", () => setGateTab("register"));
    if (el("tabGateJoin")) el("tabGateJoin").addEventListener("click", () => setGateTab("join"));
  }

  async function enterGuestDemoSession(openTour = true) {
    sessionStorage.setItem("ratspilot_guest", "1");
    showAppShell(false);
    activateMode("uebersicht");
    try {
      const r = await fetch("/api/demo/seed-showcase", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ force: false }),
      });
      if (r.ok) {
        const d = await r.json().catch(() => ({}));
        if (d.seeded) {
          if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
          if (typeof refreshCalendarView === "function") refreshCalendarView();
          if (typeof refreshTrackerList === "function") refreshTrackerList();
          if (typeof refreshContacts === "function") refreshContacts();
          if (typeof refreshHomeTasks === "function") refreshHomeTasks();
        }
      }
    } catch (_) {}
    if (openTour && typeof openTutorialModal === "function") openTutorialModal(0);
  }

  if (el("btnEnterGuestDemo")) {
    el("btnEnterGuestDemo").addEventListener("click", () => enterGuestDemoSession(true));
  }

  document.querySelectorAll("[data-demo-jump]").forEach((jbtn) => {
    jbtn.addEventListener("click", async () => {
      const target = jbtn.getAttribute("data-demo-jump");
      await enterGuestDemoSession(false);
      if (target === "antrag") {
        activateMode("antrag");
        if (el("topicInput")) el("topicInput").value = "Sichere Querungshilfe & Tempo 30 vor der Grundschule";
        if (el("contextInput")) el("contextInput").value = "";
        if (el("btnGenerate")) el("btnGenerate").click();
      } else if (target === "vorlage") {
        activateMode("vorlage");
        const exChip = document.querySelector('[data-example-vorlage="kita"]');
        if (exChip) exChip.click();
        if (el("btnAnalyzeVorlage")) el("btnAnalyzeVorlage").click();
      } else if (target === "radar") {
        activateMode("radar");
      } else if (target === "spickzettel") {
        try {
          const rs = await fetch("/api/calendar/sessions");
          const ds = rs.ok ? ((await rs.json()).items || []) : [];
          if (ds.length && typeof openRatssaalModal === "function") {
            openRatssaalModal(ds[0]);
          } else {
            activateMode("kalender");
          }
        } catch (_) {
          activateMode("kalender");
        }
      }
    });
  });

  if (el("btnBackToGate")) {
    el("btnBackToGate").addEventListener("click", () => {
      sessionStorage.removeItem("ratspilot_guest");
      showLandingGate();
    });
  }

  if (el("btnGateLogin")) {
    el("btnGateLogin").addEventListener("click", () => {
      withBusyButton(el("btnGateLogin"), "Anmeldung läuft …", async () => {
        try {
          const r = await fetch("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              email: el("gateLoginEmail").value.trim(),
              password: el("gateLoginPassword").value,
            }),
          });
          const d = await r.json().catch(() => ({}));
          if (!r.ok) return gateMsg(d.detail || "Anmeldung nicht möglich. Bitte prüfen Sie E-Mail-Adresse und Passwort.", true);
          localStorage.setItem("ratspilot_token", d.token);
          el("gateLoginPassword").value = "";
          renderAuthContext(d);
          showAppShell(true);
        } catch (_) {
          gateMsg("Keine Verbindung zum Dienst. Bitte prüfen Sie, ob RatUndTat gestartet ist, und versuchen Sie es erneut.", true);
        }
      });
    });
  }

  if (el("btnGateRegister")) {
    el("btnGateRegister").addEventListener("click", () => {
      withBusyButton(el("btnGateRegister"), "Konto wird angelegt …", async () => {
        try {
          const r = await fetch("/api/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              display_name: el("gateRegName").value.trim(),
              faction_name: el("gateRegFaction").value.trim() || "Ratsfraktion",
              email: el("gateRegEmail").value.trim(),
              password: el("gateRegPassword").value,
              invite_code: el("gateRegInvite").value.trim(),
            }),
          });
          const d = await r.json().catch(() => ({}));
          if (!r.ok) return gateMsg(d.detail || "Anmeldung konnte nicht angelegt werden. Bitte prüfen Sie Ihre Angaben.", true);
          localStorage.setItem("ratspilot_token", d.token);
          el("gateRegPassword").value = "";
          renderAuthContext(d);
          showAppShell(true);
        } catch (_) {
          gateMsg("Keine Verbindung zum Dienst. Bitte prüfen Sie, ob RatUndTat gestartet ist, und versuchen Sie es erneut.", true);
        }
      });
    });
  }

  // Load initial settings & decide Landing Gate vs App Shell
  if (cfg.app_settings) applyAppSettings(cfg.app_settings);
  (async () => {
    const token = getSessionToken();
    if (token) {
      const rMe = await fetch("/api/auth/me", { headers: { "X-Session-Token": token } });
      if (rMe.ok) {
        const me = await rMe.json();
        renderAuthContext(me);
        if (me.authenticated) {
          showAppShell(true);
          return;
        }
      }
      localStorage.removeItem("ratspilot_token");
      clearDraftAutosave();
    }
    if (sessionStorage.getItem("ratspilot_guest") === "1") {
      showAppShell(false);
    } else {
      showLandingGate();
    }
  })();

  document.querySelectorAll(".group-btn").forEach((gbtn) => {
    gbtn.addEventListener("click", () => {
      activateMode(gbtn.getAttribute("data-mode") || "uebersicht");
    });
  });

  document.querySelectorAll("[data-switch-mode]").forEach((sbtn) => {
    sbtn.addEventListener("click", () => {
      activateMode(sbtn.getAttribute("data-switch-mode") || "uebersicht");
    });
  });

  if (el("brandHomeBtn")) {
    el("brandHomeBtn").addEventListener("click", () => activateMode("uebersicht"));
    el("brandHomeBtn").addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        activateMode("uebersicht");
      }
    });
  }

  if (el("btnQuickFocusTopic")) {
    el("btnQuickFocusTopic").addEventListener("click", () => {
      activateMode("antrag");
      if (el("topicInput")) el("topicInput").focus();
    });
  }

  if (el("btnHomeQuickDraft")) {
    const startImmediateDraftFromTopic = (topicText) => {
      const qVal = (topicText || "").trim();
      if (!qVal) {
        if (el("homeQuickTopicInput")) {
          el("homeQuickTopicInput").focus();
          el("homeQuickTopicInput").setAttribute("placeholder", "Bitte hier kurz Ihr Thema eingeben (oder unten einen 1-Klick-Start wählen) …");
        }
        return;
      }
      activateMode("antrag");
      if (el("topicInput")) el("topicInput").value = qVal;
      if (el("contextInput")) el("contextInput").value = "";
      if (el("homeQuickTopicInput")) el("homeQuickTopicInput").value = "";
      if (el("btnGenerate")) {
        el("btnGenerate").click();
        setTimeout(() => {
          const stage = document.querySelector("#mode-antrag .panel-paper-stage");
          if (stage) stage.scrollIntoView({ behavior: "smooth", block: "start" });
        }, 120);
      }
    };
    const runQuickDraftFromHome = () => {
      const qVal = (el("homeQuickTopicInput")?.value || "").trim();
      startImmediateDraftFromTopic(qVal);
    };
    el("btnHomeQuickDraft").addEventListener("click", runQuickDraftFromHome);
    if (el("homeQuickTopicInput")) {
      el("homeQuickTopicInput").addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          ev.preventDefault();
          runQuickDraftFromHome();
        }
      });
    }
    document.querySelectorAll("[data-home-quick-topic]").forEach((chip) => {
      chip.addEventListener("click", () => {
        startImmediateDraftFromTopic(chip.getAttribute("data-home-quick-topic") || "");
      });
    });
  }

  if (el("btnQuickCityJump")) {
    el("btnQuickCityJump").addEventListener("click", () => {
      const det = el("quickSetupDetails");
      if (det) {
        const parentFold = det.closest("details.home-more-tools");
        if (parentFold) parentFold.open = true;
        det.open = true;
        det.scrollIntoView({ behavior: "smooth", block: "center" });
        if (el("quickMuniSearch")) setTimeout(() => el("quickMuniSearch").focus(), 120);
      }
    });
  }

  // --- Mode 8: Tages-Radar & 4-Ebenen-Monitor ---
  let currentRadarBriefing = null;

  function radarStatus(msg, isError = false) {
    const b = el("radarStatusMsg");
    b.textContent = msg;
    b.classList.toggle("error", isError);
    b.classList.remove("hidden");
  }

  function formatDateDe(iso, withWeekday = false) {
    const s = String(iso || "").trim();
    if (!/^\d{4}-\d{2}-\d{2}/.test(s)) return s;
    const [y, m, d] = s.slice(0, 10).split("-").map(Number);
    const dt = new Date(y, m - 1, d);
    if (Number.isNaN(dt.getTime())) return s;
    const dd = String(d).padStart(2, "0");
    const mm = String(m).padStart(2, "0");
    if (!withWeekday) return `${dd}.${mm}.${y}`;
    const wd = ["So.", "Mo.", "Di.", "Mi.", "Do.", "Fr.", "Sa."][dt.getDay()];
    return `${wd} ${dd}.${mm}.${y}`;
  }

  function renderRadarBriefing(b) {
    currentRadarBriefing = b;
    el("radarBriefingEmpty").classList.add("hidden");
    const sections = [];

    const newCount = (b.meta && typeof b.meta.new_hits_count === "number") ? b.meta.new_hits_count : 0;
    const newsItems = b.news_impulses || [];
    const dateTxt = formatDateDe(b.meta?.briefing_date || "");
    const cityTxt = b.meta?.city || "";
    const newsLbl = newsItems.length === 1 ? "1 regionale Meldung" : `${newsItems.length} regionale Meldungen`;
    const hitsLbl = newCount === 1 ? "1 Abgleich in Ihren Unterlagen" : `${newCount} Abgleiche in Ihren Unterlagen`;

    if (newsItems.length) {
      const newsRows = newsItems
        .map((ni, nidx) => {
          const sm = ni.suggested_measure;
          const instr = sm && sm.instrument ? sm.instrument : "Antrag";
          const btnLbl = instr.toLowerCase().includes("anfrage") ? "Anfrage entwerfen" : `${instr} entwerfen`;
          const libTxt = (ni.library_hits || []).length
            ? `In Ihren Unterlagen: ${(ni.library_hits || []).map((h) => h.title).join(", ")}`
            : "";
          const kickerParts = [
            escapeHtml(ni.source || "Lokalpresse"),
            ni.committee ? escapeHtml(ni.committee) : "",
          ].filter(Boolean);
          const titleHtml = ni.url
            ? `<a href="${escapeHtml(ni.url)}" target="_blank" rel="noopener noreferrer" class="home-radar-link">${escapeHtml(ni.headline)}</a>`
            : escapeHtml(ni.headline);
          return `<div class="home-radar-row">
            <div class="home-radar-copy">
              <div class="radar-row-kicker">${kickerParts.join(" · ")}</div>
              <strong class="home-radar-title">${titleHtml}</strong>
              ${ni.summary ? `<div class="radar-row-summary">${escapeHtml(ni.summary)}</div>` : ""}
              ${libTxt ? `<div class="radar-row-ref">${escapeHtml(libTxt)}</div>` : ""}
            </div>
            <button type="button" class="btn-secondary btn-small home-radar-cta" data-news-open="${nidx}">${escapeHtml(btnLbl)}</button>
          </div>`;
        })
        .join("");

      sections.push(`<section class="home-calm-section">
        <div class="home-section-bar">
          <div class="home-section-title-group">
            <h3>Lokalpresse &amp; Förderprogramme</h3>
            <span class="home-section-sub">${escapeHtml([cityTxt, dateTxt, newsLbl].filter(Boolean).join(" · "))}</span>
          </div>
        </div>
        <div class="home-calm-surface">${newsRows}</div>
      </section>`);
    }

    if ((b.impulses || []).length) {
      const impRows = (b.impulses || [])
        .map((imp, idx) => {
          const sm = imp.suggested_measure;
          const instr = sm && sm.instrument ? sm.instrument : "Antrag";
          const btnLbl = instr.toLowerCase().includes("anfrage") ? "Anfrage entwerfen" : `${instr} entwerfen`;
          const budTxt = (imp.budget_hits || []).length
            ? (imp.budget_hits || []).map((bh) => bh.title).join(", ")
            : "";
          return `<div class="home-radar-row">
            <div class="home-radar-copy">
              ${imp.committee ? `<div class="radar-row-kicker">${escapeHtml(imp.committee)}</div>` : ""}
              <strong class="home-radar-title">${escapeHtml(sm ? sm.title : imp.topic)}</strong>
              ${sm && sm.summary ? `<div class="radar-row-summary">${escapeHtml(sm.summary)}</div>` : ""}
              ${budTxt ? `<div class="radar-row-ref">In Ihren Unterlagen: ${escapeHtml(budTxt)}</div>` : ""}
            </div>
            <button type="button" class="btn-secondary btn-small home-radar-cta" data-radar-open="${idx}">${escapeHtml(btnLbl)}</button>
          </div>`;
        })
        .join("");

      sections.push(`<section class="home-calm-section">
        <div class="home-section-bar">
          <div class="home-section-title-group">
            <h3>Schwerpunktthemen &amp; Haushaltsabgleich</h3>
            <span class="home-section-sub">${escapeHtml(hitsLbl)}</span>
          </div>
        </div>
        <div class="home-calm-surface">${impRows}</div>
      </section>`);
    }

    if ((b.due_motions || []).length) {
      const dueRows = b.due_motions
        .map(
          (m) => `<div class="home-matter-row">
            <div class="home-matter-copy">
              <strong class="home-matter-title">${escapeHtml(m.title)}</strong>
              <div class="home-matter-meta"><span class="week-dl-text--soon">Wiedervorlage fällig seit ${escapeHtml(formatDateDe(m.followup_date))}</span> · ${escapeHtml(m.status)}</div>
            </div>
          </div>`
        )
        .join("");
      sections.push(`<section class="home-calm-section">
        <div class="home-section-bar"><h3>Fällige Wiedervorlagen (${b.due_motions.length})</h3></div>
        <div class="home-calm-surface">${dueRows}</div>
      </section>`);
    }

    const box = el("radarBriefingCards");
    box.innerHTML = sections.join("");
    box.querySelectorAll("[data-news-open]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ni = (b.news_impulses || [])[Number(btn.getAttribute("data-news-open"))];
        if (!ni) return;
        el("topicInput").value = ni.headline;
        if (ni.summary) el("contextInput").value = `${ni.summary} (Quelle: ${ni.source})`;
        state.attachedSources.push({
          source_type: "url",
          title: ni.headline,
          publisher: ni.source || "Lokalpresse",
          url: ni.url || "",
          date: ni.published_at || "",
          page_count: 1,
          pages: [{ page: 1, text: `${ni.headline}. ${ni.summary || ""}` }],
          excerpt: ni.summary || ni.headline,
        });
        renderAttachedSources();
        activateMode("antrag");
        if (el("btnGenerate")) el("btnGenerate").click();
      });
    });

    box.querySelectorAll("[data-radar-open]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const imp = b.impulses[Number(btn.getAttribute("data-radar-open"))];
        if (!imp) return;
        el("topicInput").value = imp.suggested_measure ? imp.suggested_measure.title : imp.topic;
        activateMode("antrag");
        if (el("btnGenerate")) el("btnGenerate").click();
      });
    });
  }

  async function refreshRadarView() {
    const city = el("cityInput").value.trim() || "Kerpen";
    const st = el("stateSelect").value || "NW";
    const [rCfg, rLvl, rHist] = await Promise.all([
      fetch("/api/radar/config"),
      fetch(`/api/levels/overview?city=${encodeURIComponent(city)}&state_code=${encodeURIComponent(st)}`),
      fetch("/api/radar/briefings"),
    ]);
    if (rCfg.ok) {
      const cfg = await rCfg.json();
      el("radarEnabled").checked = !!cfg.enabled;
      el("radarTime").value = cfg.run_time || "07:30";
      el("radarTopics").value = cfg.topics_csv || "";
      el("radarOparlUrl").value = cfg.oparl_url || "";
      el("radarRisHtmlUrl").value = cfg.ris_html_url || "";
      el("radarDipKey").value = "";
      el("radarDipStatus").textContent = cfg.has_bund_dip_key ? "(gespeichert ✓)" : "(nicht hinterlegt)";
      el("radarWebhookUrl").value = "";
      el("radarWebhookStatus").textContent = cfg.has_webhook_url ? "(gespeichert ✓)" : "(nicht hinterlegt)";
    }
    if (rLvl.ok) {
      const lv = await rLvl.json();
      el("levelsGrid").innerHTML = (lv.levels || [])
        .map(
          (l) => `<article class="idea-card">
            <div class="idea-top">
              <span class="idea-instrument">${escapeHtml(l.label)}</span>
              <span class="cite-pill">${l.budget_pages} Haushalt-S. · ${l.total_entries} Dok.</span>
            </div>
            <p style="margin:2px 0 4px;">${escapeHtml(l.plain_summary || "")}</p>
            <div class="helper-text" style="margin:0;color:var(--ink-secondary);">
              <strong style="color:var(--cite-ink);">✓ Hier richtig:</strong>
              <ul style="margin:2px 0 6px;padding-left:16px;">
                ${(l.yes_examples || l.responsibilities || []).slice(0, 3).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}
              </ul>
              ${
                (l.no_examples || []).length
                  ? `<strong style="color:var(--warn-ink);">✕ Andere Ebene:</strong>
                     <ul style="margin:2px 0 4px;padding-left:16px;">
                       ${l.no_examples.slice(0, 2).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}
                     </ul>`
                  : ""
              }
            </div>
            <div class="inline-muted-meta">Quelle/Portal: ${escapeHtml(l.portal_hint)}</div>
          </article>`
        )
        .join("");
    }
    if (rHist.ok) {
      const hd = await rHist.json();
      const items = hd.items || [];
      el("radarHistorySelect").innerHTML =
        `<option value="">Frühere Übersichten (${items.length})</option>` +
        items.map((it) => `<option value="${it.id}">#${it.id} · ${escapeHtml(it.briefing_date)} (${escapeHtml(it.city)})</option>`).join("");
      if (items.length && !currentRadarBriefing) {
        const rb = await fetch(`/api/radar/briefings/${items[0].id}`);
        if (rb.ok) renderRadarBriefing(await rb.json());
      } else if (!items.length && !currentRadarBriefing) {
        if (el("radarBriefingEmpty")) el("radarBriefingEmpty").classList.remove("hidden");
        try {
          const rAuto = await fetch("/api/radar/run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              city,
              state_code: st,
              council_type: el("councilSelect").value.trim() || "Rat der Stadt",
              faction_name: el("factionInput").value.trim() || "Ratsfraktion",
              include_news: true,
              sync_live: false,
            }),
          });
          if (rAuto.ok) renderRadarBriefing(await rAuto.json());
        } catch (_) {}
      }
    }
  }

  el("btnSaveRadar").addEventListener("click", async () => {
    const r = await fetch("/api/radar/config", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        enabled: el("radarEnabled").checked,
        run_time: el("radarTime").value.trim() || "07:30",
        topics_csv: el("radarTopics").value.trim(),
        oparl_url: el("radarOparlUrl").value.trim(),
        ris_html_url: el("radarRisHtmlUrl").value.trim(),
        bund_dip_key: el("radarDipKey").value.trim(),
        webhook_url: el("radarWebhookUrl").value.trim(),
      }),
    });
    if (r.ok) {
      const saved = await r.json();
      el("radarDipKey").value = "";
      el("radarDipStatus").textContent = saved.has_bund_dip_key ? "(gespeichert ✓)" : "(nicht hinterlegt)";
      el("radarWebhookUrl").value = "";
      el("radarWebhookStatus").textContent = saved.has_webhook_url ? "(gespeichert ✓)" : "(nicht hinterlegt)";
    }
    const errText = r.ok ? "Zeitplan & Nachrichten-Einstellungen gespeichert." : ((await r.json().catch(() => ({}))).detail || "Speichern fehlgeschlagen.");
    radarStatus(errText, !r.ok);
  });

  el("btnSendRadarWebhook").addEventListener("click", async () => {
    if (!currentRadarBriefing || !currentRadarBriefing.id) {
      radarStatus("Bitte zuerst eine Tages-Übersicht erstellen.", true);
      return;
    }
    radarStatus("Sende Tages-Übersicht an Fraktions-Chat …");
    const r = await fetch(`/api/radar/briefings/${currentRadarBriefing.id}/webhook`, { method: "POST" });
    const d = await r.json().catch(() => ({}));
    radarStatus(d.message || d.detail || (r.ok ? "Gesendet ✓" : "Fehler"), !r.ok);
  });

  if (el("btnRadarToBudget")) {
    el("btnRadarToBudget").addEventListener("click", () => {
      activateMode("bibliothek");
      const hPill = document.querySelector('#libCategoryPills [data-lib-cat="haushalt"]');
      if (hPill) hPill.click();
    });
  }

  el("btnRunRadarNow").addEventListener("click", () => {
    withBusyButton(el("btnRunRadarNow"), "Erstelle Tages-Übersicht …", async () => {
      const syncLive = el("radarSyncLive") ? el("radarSyncLive").checked : false;
      const includeNews = el("radarIncludeNews") ? el("radarIncludeNews").checked : true;
      const customRssUrl = el("radarCustomRssUrl") ? el("radarCustomRssUrl").value.trim() : "";
      radarStatus(
        includeNews
          ? "Lade tagesaktuelle Lokal- & Regionalmeldungen und gleiche mit den Unterlagen ab …"
          : "Erstelle Tages-Übersicht aus Unterlagen & Schwerpunkten …"
      );
      const rawTopics = el("radarTopics").value.trim();
      const topics = rawTopics ? rawTopics.split(",").map((s) => s.trim()).filter(Boolean) : [];
      try {
        const r = await fetch("/api/radar/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city: el("cityInput").value.trim(),
            topics,
            sync_live: syncLive,
            include_news: includeNews,
            custom_rss_url: customRssUrl,
          }),
        });
        const d = await r.json();
        if (!r.ok) {
          radarStatus(d.detail || "Fehler", true);
          return;
        }
        renderRadarBriefing(d);
        const nCount = (d.news_impulses || []).length;
        radarStatus(`Tages-Übersicht erstellt: ${nCount} aktuelle Zeitungsmeldung(en) & ${(d.impulses || []).length} Schwerpunktthemen.`);
        await refreshRadarView();
      } catch (_) {
        radarStatus("Keine Verbindung zum Dienst. Bitte versuchen Sie es erneut.", true);
      }
    });
  });

  el("radarHistorySelect").addEventListener("change", async () => {
    const id = el("radarHistorySelect").value;
    if (!id) return;
    const r = await fetch(`/api/radar/briefings/${id}`);
    if (r.ok) renderRadarBriefing(await r.json());
  });

  el("btnDownloadRadarDocx").addEventListener("click", async () => {
    if (!currentRadarBriefing) return;
    await triggerDocxDownload(currentRadarBriefing.markdown, currentRadarBriefing.meta, "tages-briefing");
  });

  el("btnSeed4Levels").addEventListener("click", async () => {
    const r = await fetch("/api/levels/seed-budgets", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city: el("cityInput").value.trim() || "Kerpen", state_code: el("stateSelect").value || "NW" }),
    });
    const d = await r.json();
    radarStatus(d.message || "Beispiel-Haushalte geladen.", !r.ok);
    await refreshRadarView();
    await refreshArchiveStats();
  });

  // --- Mode 7: Bibliothek ---
  const libTypeLabel = {
    manifesto_pdf: "Wahlprogramm",
    satzung_pdf: "Hauptsatzung / GeschO",
    konzept_pdf: "Fachkonzept / Plan",
    vorlage_pdf: "Sitzungsvorlage",
    beschluss_pdf: "Ratsbeschluss / Antrag",
    archive_pdf: "PDF",
    ris_html: "Web / Ratsvorlage",
    oparl_archive: "Ratsinfosystem",
    bund_dip: "Bundestag",
    base_source: "Basisquelle",
    media_source: "Zeitung / Medium",
    demo_archive: "Beispieldaten",
  };
  const libLevelLabel = { kommune: "Kommune", kreis: "Kreis", land: "Land", bund: "Bund" };

  function libStatus(msg, isError = false) {
    const b = el("libStatusMsg");
    b.textContent = msg;
    b.classList.toggle("error", isError);
    b.classList.remove("hidden");
  }

  function classifyLibItemCategory(it) {
    const st = (it.source_type || "").toLowerCase();
    const pt = (it.paper_type || "").toLowerCase();
    const tl = (it.title || "").toLowerCase();
    if (it.is_budget || pt.includes("haushalt") || tl.includes("haushaltsplan")) return "haushalt";
    if (st === "manifesto_pdf" || pt.includes("wahlprogramm") || tl.includes("koalitionsvertrag")) return "wahlprogramm";
    if (st === "satzung_pdf" || pt.includes("geschäftsordnung") || pt.includes("hauptsatzung") || tl.includes("geschäftsordnung") || tl.includes("hauptsatzung")) return "satzung";
    if (st === "konzept_pdf" || st === "vorlage_pdf" || st === "ris_html" || pt.includes("vorlage") || pt.includes("konzept")) return "vorlagen";
    if (st === "beschluss_pdf" || st === "oparl_archive" || st === "bund_dip" || st === "demo_archive" || pt.includes("beschluss") || pt.includes("antrag") || pt.includes("entwurf")) return "beschluesse";
    if (st === "base_source" || st === "media_source") return "portale";
    return "vorlagen";
  }

  let cachedLibItems = [];

  function syncLibCategoryPills() {
    const bar = el("libCategoryPills");
    if (!bar) return;
    const baseLabels = {
      all: "Alle",
      haushalt: "Haushalt & Finanzen",
      wahlprogramm: "Wahlprogramm",
      satzung: "Satzung & GeschO",
      vorlagen: "Vorlagen & Konzepte",
      beschluesse: "Anträge & Beschlüsse",
      portale: "Presse & Portale",
    };
    const counts = { all: cachedLibItems.length, haushalt: 0, wahlprogramm: 0, satzung: 0, vorlagen: 0, beschluesse: 0, portale: 0 };
    cachedLibItems.forEach((it) => {
      const cat = classifyLibItemCategory(it);
      if (counts[cat] !== undefined) counts[cat] += 1;
    });
    bar.querySelectorAll("[data-lib-cat]").forEach((btn) => {
      const cat = btn.getAttribute("data-lib-cat") || "all";
      btn.classList.toggle("active", cat === activeLibCategory);
      const lbl = baseLabels[cat] || cat;
      const cnt = counts[cat] || 0;
      btn.innerHTML = `<span class="lib-folder-name">${escapeHtml(lbl)}</span><span class="lib-folder-cnt">${cnt}</span>`;
    });
    if (el("libBudgetSearchBox")) {
      el("libBudgetSearchBox").classList.toggle("hidden", activeLibCategory !== "haushalt");
    }
  }

  if (el("libCategoryPills")) {
    el("libCategoryPills").querySelectorAll("[data-lib-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeLibCategory = btn.getAttribute("data-lib-cat") || "all";
        renderLibraryItems();
      });
    });
  }

  if (el("btnLibBudgetSearch")) {
    const runIntegratedBudgetSearch = async () => {
      const q = el("libBudgetQueryInput") ? el("libBudgetQueryInput").value.trim() : "";
      if (!q) {
        if (el("libBudgetQueryInput")) el("libBudgetQueryInput").focus();
        return;
      }
      const box = el("libBudgetHitsList");
      if (box) box.innerHTML = `<div class="helper-text">Durchsuche hinterlegte Haushaltspläne nach „${escapeHtml(q)}“ …</div>`;
      try {
        const r = await fetch("/api/budget/search", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city: el("cityInput").value.trim() || "Kommune",
            query: q,
            pdf_base64: "",
            filename: "",
          }),
        });
        const d = await r.json();
        if (!r.ok) throw new Error(d.detail || "Haushalts-Suche fehlgeschlagen.");
        const hits = d.hits || [];
        if (!box) return;
        box.innerHTML = hits.length
          ? hits
              .map(
                (h, idx) => `<div class="audit-source-card">
                  <div class="audit-source-head">
                    <div><strong>${escapeHtml(h.title)}</strong> <span class="cite-pill">S. ${h.page}</span></div>
                    <button type="button" class="btn-secondary btn-small" data-lib-budget-use="${idx}">Als Deckungsquelle in Antrag übernehmen</button>
                  </div>
                  <div class="inline-muted-meta" style="margin:4px 0;color:var(--ink-secondary);">
                    <strong>Produktkonten:</strong> ${(h.accounts || []).join(", ") || "keine erkannt"} ·
                    <strong>Beträge:</strong> ${(h.amounts || []).join(" · ") || "keine erkannt"}
                  </div>
                  <div class="audit-quote">${escapeHtml(h.excerpt)}</div>
                </div>`
              )
              .join("")
          : `<div class="helper-text">Keine Haushaltsstellen zu „${escapeHtml(q)}“ gefunden. Laden Sie oben über „+ Unterlage hochladen“ einen Haushaltsplan als PDF hoch oder wählen Sie ein anderes Stichwort.</div>`;
        box.querySelectorAll("[data-lib-budget-use]").forEach((ubtn) => {
          ubtn.addEventListener("click", () => {
            const hit = hits[Number(ubtn.getAttribute("data-lib-budget-use"))];
            state.attachedSources.push({
              source_type: "manual",
              title: hit.title,
              publisher: hit.publisher,
              url: hit.url || "",
              date: hit.date || new Date().toISOString().slice(0, 10),
              excerpt: `Produktkonten: ${(hit.accounts || []).join(", ") || "k. A."} | Beträge: ${(hit.amounts || []).join(", ") || "k. A."} | ${hit.excerpt}`,
            });
            renderAttachedSources();
            ubtn.textContent = "In Antrag übernommen ✓";
            ubtn.disabled = true;
          });
        });
      } catch (err) {
        if (box) box.innerHTML = `<div class="status-msg error">${escapeHtml(err.message)}</div>`;
      }
    };
    el("btnLibBudgetSearch").addEventListener("click", runIntegratedBudgetSearch);
    if (el("libBudgetQueryInput")) {
      el("libBudgetQueryInput").addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          ev.preventDefault();
          runIntegratedBudgetSearch();
        }
      });
    }
  }

  async function refreshLibrary() {
    const params = new URLSearchParams();
    if (el("libScope").value === "city") params.set("city", el("cityInput").value.trim());
    if (el("libSearch").value.trim()) params.set("q", el("libSearch").value.trim());
    if (el("libType").value) params.set("type", el("libType").value);
    if (el("libLevel").value) params.set("level", el("libLevel").value);
    if (el("libOnlyBudgets").checked) params.set("only_budgets", "true");
    const r = await fetch(`/api/library?${params.toString()}`);
    if (!r.ok) return;
    const d = await r.json();
    cachedLibItems = d.items || [];
    cachedLibHiddenNoCount = Number(d.non_public_hidden_count) || 0;
    renderLibraryItems();
  }

  let cachedLibHiddenNoCount = 0;

  function renderLibraryItems() {
    syncLibCategoryPills();
    const items =
      activeLibCategory === "all"
        ? cachedLibItems
        : cachedLibItems.filter((it) => classifyLibItemCategory(it) === activeLibCategory);
    el("libCountBadge").textContent = `${items.length} Dokument${items.length === 1 ? "" : "e"}`;
    const noBanner =
      cachedLibHiddenNoCount > 0
        ? `<div class="helper-text lib-no-banner"><strong>§ 30 GO aktiv (Rollenvorschau):</strong> ${cachedLibHiddenNoCount} nichtöffentliche Unterlage${cachedLibHiddenNoCount === 1 ? "" : "n"} für sachkundige Bürgerinnen und Bürger ausgeblendet.</div>`
        : "";
    if (!items.length) {
      el("libList").innerHTML = `${noBanner}<div class="lib-ledger-empty helper-text">Noch keine Unterlagen in dieser Ablage. Über „+ Unterlage hochladen“ können Sie ein PDF oder einen Link ergänzen.</div>`;
      return;
    }
    const rowsHtml = items
      .map((it) => {
        const shortTag = it.is_budget ? "Haushalt" : (libTypeLabel[it.source_type] || it.source_type);
        const pagesTxt = `${it.pages || 1} ${(it.pages || 1) === 1 ? "Seite" : "Seiten"}`;
        const dateTxt = it.doc_date ? formatDateDe(it.doc_date) : "";
        const scopeMeta = [pagesTxt, dateTxt].filter(Boolean).join(" · ");
        const subMeta = [
          escapeHtml(shortTag),
          escapeHtml(it.city || ""),
          libLevelLabel[it.level] && it.level !== "kommune" ? escapeHtml(libLevelLabel[it.level]) : "",
          escapeHtml(pagesTxt),
          dateTxt ? escapeHtml(dateTxt) : "",
        ]
          .filter(Boolean)
          .join(" · ");
        return `<article class="lib-ledger-row">
          <div class="lib-ledger-main">
            <div class="lib-ledger-title-line">
              ${it.is_confidential ? `<span class="open-pill" title="Nichtöffentlich nach § 30 GO">NÖ § 30 GO</span>` : ""}
              <strong class="lib-doc-title">${escapeHtml(it.title)}</strong>
            </div>
            <div class="lib-doc-meta">${subMeta}${it.url ? ` · <a href="${escapeHtml(it.url)}" target="_blank" rel="noopener noreferrer">Quelle ↗</a>` : ""}</div>
          </div>
          <div class="lib-ledger-actions">
            <button type="button" class="btn-secondary btn-small" data-lib-view="${it.first_id}">Lesen</button>
            <button type="button" class="btn-secondary btn-small" data-lib-use="${it.first_id}">Als Quelle</button>
            <button type="button" class="btn-link lib-del-link" data-lib-del="${it.first_id}">Löschen</button>
          </div>
        </article>`;
      })
      .join("");
    el("libList").innerHTML =
      noBanner +
      `<div class="lib-ledger-sheet">
        ${rowsHtml}
      </div>`;

    async function openLibraryDocPreview(docId) {
      const r2 = await fetch(`/api/library/${docId}`);
      if (!r2.ok) return;
      const doc = await r2.json();
      el("libPreviewTitle").textContent = `${doc.title} (${doc.page_count} Seiten)`;
      const rel = doc.related || [];
      const relHtml = rel.length
        ? `<div class="lib-related-links" style="margin-bottom:18px;padding-bottom:14px;border-bottom:1px solid var(--border);">
            <div class="ui-subhead" style="margin:0 0 8px;">Verknüpfte Dokumente in Ihren Unterlagen (${rel.length})</div>
            <ul class="helper-text" style="margin:0;padding-left:18px;color:var(--ink);">
              ${rel
                .map(
                  (x) => `<li style="margin-bottom:6px;"><span class="cite-pill">${escapeHtml(libTypeLabel[x.source_type] || "Unterlage")}</span> ${
                    x.first_id
                      ? `<button type="button" class="btn-link lib-inline-jump" data-lib-jump="${x.first_id}">${escapeHtml(x.title)}</button>`
                      : `<strong>${escapeHtml(x.title)}</strong>`
                  } — ${escapeHtml(x.excerpt)}</li>`
                )
                .join("")}
            </ul>
          </div>`
        : "";
      el("libPreviewBody").innerHTML =
        relHtml +
        doc.pages
          .slice(0, 60)
          .map((p) => `<h3>Seite ${p.page}</h3><p>${escapeHtml(p.text.slice(0, 2500))}</p>`)
          .join("");
      el("libPreviewBody").querySelectorAll("[data-lib-jump]").forEach((jbtn) => {
        jbtn.addEventListener("click", () => openLibraryDocPreview(jbtn.getAttribute("data-lib-jump")));
      });
      el("libPreviewBox").classList.remove("hidden");
      el("libPreviewBox").scrollIntoView({ behavior: "smooth" });
    }

    el("libList").querySelectorAll("[data-lib-view]").forEach((btn) => {
      btn.addEventListener("click", () => openLibraryDocPreview(btn.getAttribute("data-lib-view")));
    });

    el("libList").querySelectorAll("[data-lib-use]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const r2 = await fetch(`/api/library/${btn.getAttribute("data-lib-use")}`);
        if (!r2.ok) return;
        const doc = await r2.json();
        state.attachedSources.push({
          source_type: doc.source_type === "archive_pdf" ? "pdf" : "manual",
          title: doc.title,
          publisher: doc.publisher,
          url: doc.url || "",
          date: doc.date,
          page_count: doc.page_count,
          pages: doc.pages,
          excerpt: (doc.pages[0] && doc.pages[0].text.slice(0, 500)) || "",
        });
        renderAttachedSources();
        btn.textContent = "Übernommen ✓";
        btn.disabled = true;
      });
    });

    el("libList").querySelectorAll("[data-lib-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!confirm("Dokument aus den Unterlagen löschen?")) return;
        await fetch(`/api/library/${btn.getAttribute("data-lib-del")}`, { method: "DELETE" });
        el("libPreviewBox").classList.add("hidden");
        await refreshLibrary();
        await refreshArchiveStats();
        if (typeof refreshDocumentChecklist === "function") await refreshDocumentChecklist();
      });
    });
  }

  let libTimer = null;
  el("libSearch").addEventListener("input", () => {
    clearTimeout(libTimer);
    libTimer = setTimeout(refreshLibrary, 250);
  });
  el("libType").addEventListener("change", refreshLibrary);
  el("libLevel").addEventListener("change", refreshLibrary);
  el("libScope").addEventListener("change", refreshLibrary);
  el("libOnlyBudgets").addEventListener("change", refreshLibrary);
  el("btnLibClosePreview").addEventListener("click", () => el("libPreviewBox").classList.add("hidden"));

  if (el("libUploadCategory") && el("libUploadBudgetMeta")) {
    const syncLibMeta = () => {
      el("libUploadBudgetMeta").classList.toggle("hidden", el("libUploadCategory").value !== "haushalt");
    };
    el("libUploadCategory").addEventListener("change", syncLibMeta);
    syncLibMeta();
  }

  el("libPdfInput").addEventListener("change", async (e) => {
    const files = Array.from(e.target.files || []);
    e.target.value = "";
    const city = el("cityInput").value.trim() || "Kommune";
    const category = el("libUploadCategory") ? el("libUploadCategory").value : "sonstiges";
    const level = el("libUploadLevel") ? el("libUploadLevel").value : "kommune";
    const fiscalYear = el("libUploadYear") ? (el("libUploadYear").value.trim() || "2026") : "2026";
    const factionName = el("factionInput") ? (el("factionInput").value.trim() || "Fraktion vor Ort") : "Fraktion vor Ort";
    for (const file of files) {
      libStatus(`Lese „${file.name}“ vollständig ein (alle Seiten) …`);
      const b64 = await new Promise((res) => {
        const fr = new FileReader();
        fr.onload = () => res(String(fr.result || ""));
        fr.readAsDataURL(file);
      });
      const r = await fetch("/api/library/upload-typed-pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city,
          category,
          filename: file.name,
          content_base64: b64,
          level,
          fiscal_year: fiscalYear,
          entity_name: level === "kommune" ? city : "",
          faction_name: factionName,
        }),
      });
      const d = await r.json();
      if (!r.ok) {
        libStatus(`${file.name}: ${d.detail || "Fehler"}`, true);
        return;
      }
      libStatus(d.message);
    }
    await refreshLibrary();
    await refreshArchiveStats();
    if (typeof refreshDocumentChecklist === "function") await refreshDocumentChecklist();
  });

  el("btnLibAddUrl").addEventListener("click", async () => {
    const url = el("libUrlInput").value.trim();
    if (!url) return;
    const city = el("cityInput").value.trim() || "Kommune";
    libStatus("Lade Link …");
    const r = await fetch("/api/archive/index-url", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city, url }),
    });
    const d = await r.json();
    if (!r.ok) {
      libStatus(d.detail || "Fehler", true);
      return;
    }
    libStatus(d.message);
    el("libUrlInput").value = "";
    await refreshLibrary();
    await refreshArchiveStats();
  });

  // Save current active draft cleanly into the cross-linked Library
  if (el("btnSaveDraftLibrary")) {
    el("btnSaveDraftLibrary").addEventListener("click", async () => {
      if (!state.currentResult) return;
      const m = state.currentResult.meta || {};
      const txt = state.editMode
        ? el("docEditor").value
        : state.currentResult.documents[state.activeDocTab] || "";
      const btn = el("btnSaveDraftLibrary");
      const old = btn.textContent;
      try {
        const r = await fetch("/api/library/save-draft", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city: m.city || el("cityInput").value.trim(),
            title: m.topic || "Ratsentwurf",
            doc_kind: state.activeDocTab || "pruefantrag",
            markdown_text: txt,
            faction_name: m.faction_name || el("factionInput").value.trim(),
          }),
        });
        if (r.ok) {
          btn.textContent = "In Unterlagen ✓";
          await refreshArchiveStats();
          if (typeof refreshDocumentChecklist === "function") await refreshDocumentChecklist();
          setTimeout(() => (btn.textContent = old), 1800);
        }
      } catch (_) {
        showGenerateStatus("Entwurf konnte nicht in den Unterlagen gespeichert werden.", true);
      }
    });
  }

  // Storage Stats & SaaS/AI Quota Status in Settings
  async function refreshStorageStats() {
    const box = el("storageStatsSummary");
    if (box) {
      try {
        const r = await fetch("/api/storage/stats");
        if (r.ok) {
          const s = await r.json();
          box.textContent = `Gesamtspeicher: ${s.total_mb} MB (Unterlagen: ${s.library_db_kb} KB · App-Daten: ${s.app_db_kb} KB · ${s.motions_count} Anträge · ${s.sessions_count} Sitzungen)`;
        }
      } catch (_) {}
    }
    const saasBox = el("saasStatusBox");
    if (saasBox) {
      try {
        const token = getSessionToken();
        const r = await fetch("/api/saas/status", {
          headers: token ? { "X-Session-Token": token } : {},
        });
        if (r.ok) {
          const d = await r.json();
          const llm = d.central_llm || {};
          const u = d.usage || {};
          const llmTxt = llm.configured
            ? `Aktiv (${escapeHtml(llm.provider)} · ${escapeHtml(llm.model_pro || "")}${llm.eu_endpoint ? " · EU" : ""})`
            : "Lokale Vorlagen (kein zentraler Server-KI-Key gesetzt)";
          const sbTxt = d.supabase_configured ? "Verbunden" : "Lokal (SQLite)";
          saasBox.innerHTML = `
            <div class="helper-text" style="margin:0;color:var(--ink);display:flex;flex-direction:column;gap:5px;">
              <div><strong>Zentrale KI:</strong> ${llmTxt}</div>
              <div><strong>Monats-Kontingent (${escapeHtml(u.month || "")}):</strong> ${u.used_cloud_calls || 0} von ${u.monthly_limit || 100} Cloud-KI-Entwürfen genutzt (${u.used_total_calls || 0} gesamt inkl. lokal)</div>
              <div><strong>Mandanten-Speicher:</strong> ${sbTxt} · <strong>Pflicht-Login:</strong> ${d.require_auth ? "Aktiv (Produktion)" : "Aus (Demo/Lokal)"}</div>
            </div>`;
        }
      } catch (_) {}
    }
  }

  if (el("btnOptimizeStorage")) {
    el("btnOptimizeStorage").addEventListener("click", async () => {
      const msg = el("storageOptMsg");
      const btn = el("btnOptimizeStorage");
      const old = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Speicher wird aufgeräumt …";
      try {
        const r = await fetch("/api/storage/optimize", { method: "POST" });
        const d = await r.json();
        if (msg) {
          msg.textContent = d.message || "Speicher optimiert.";
          msg.classList.remove("error", "hidden");
        }
        await refreshStorageStats();
      } catch (_) {
        if (msg) {
          msg.textContent = "Speicher-Optimierung fehlgeschlagen.";
          msg.classList.add("error");
          msg.classList.remove("hidden");
        }
      } finally {
        btn.disabled = false;
        btn.textContent = old;
      }
    });
  }

  if (el("btnJumpAfterSaveTracker")) {
    el("btnJumpAfterSaveTracker").addEventListener("click", () => activateMode("tracker"));
  }

  // 1-Click Send Current Motion to Tracker (includes full active draft_text + direct owner & target session!)
  el("btnSendToTracker").addEventListener("click", async () => {
    if (!state.currentResult) return;
    const btn = el("btnSendToTracker");
    let savedOk = false;
    let assignedSessionLabel = "";
    await withBusyButton(btn, "Speichere …", async () => {
      const m = state.currentResult.meta || {};
      const comp = state.currentResult.competency_check || {};
      const draftTxt = state.editMode
        ? el("docEditor").value
        : (state.currentResult.documents && state.currentResult.documents[state.activeDocTab]) || "";
      if (state.editMode && state.currentResult.documents) {
        state.currentResult.documents[state.activeDocTab] = draftTxt;
        saveDraftAutosaveNow();
      }
      const ownerVal = el("draftAssignOwner") ? el("draftAssignOwner").value.trim() : "";
      const sessVal = el("draftAssignSession") ? el("draftAssignSession").value : "";
      const mapType = {
        pruefantrag: "Prüfantrag",
        anfrage: "Anfrage",
        beschlussantrag: "Beschlussantrag",
        oeffentlichkeit: "Antrag",
      };
      const r = await fetch("/api/tracker", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: m.city || el("cityInput").value.trim(),
          council_type: m.council_type || el("councilSelect").value.trim(),
          title: m.topic || "Ratsvorgang",
          motion_type: mapType[state.activeDocTab] || "Prüfantrag",
          committee: comp.committee || "",
          status: ownerVal ? "In Abstimmung" : "Entwurf",
          owner: ownerVal,
          draft_text: draftTxt,
        }),
      });
      savedOk = r.ok;
      if (r.ok) {
        const created = await r.json().catch(() => null);
        if (created && created.id && sessVal) {
          const rAss = await fetch("/api/calendar/assign", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ motion_id: Number(created.id), session_id: Number(sessVal) }),
          });
          if (rAss.ok && el("draftAssignSession").selectedOptions[0]) {
            assignedSessionLabel = el("draftAssignSession").selectedOptions[0].textContent;
          }
        }
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
      }
    });
    const genMsg = el("generateStatusMsg");
    if (savedOk) {
      if (el("btnJumpAfterSaveTracker")) el("btnJumpAfterSaveTracker").classList.remove("hidden");
      const origTxt = btn.textContent;
      btn.textContent = "Übernommen ✓";
      setTimeout(() => {
        btn.textContent = origTxt;
      }, 2200);
      if (genMsg) {
        genMsg.textContent = assignedSessionLabel
          ? `In „Unsere Anträge“ gespeichert und Sitzung (${assignedSessionLabel}) zugeordnet ✓`
          : "In „Unsere Anträge“ gespeichert ✓ (inkl. vollständigem Text).";
        genMsg.classList.remove("error", "hidden");
      }
    } else if (genMsg) {
      genMsg.textContent = "Speichern fehlgeschlagen. Bitte versuchen Sie es noch einmal.";
      genMsg.classList.add("error");
      genMsg.classList.remove("hidden");
    }
  });

  // --- Mode 10: Sitzungskalender & Google/ICS-Sync ---
  const calNow = new Date();
  let calViewYear = calNow.getFullYear();
  let calViewMonth = calNow.getMonth(); // 0..11
  let calCachedSessions = [];
  let openCalSessionId = null;
  let calAgendaCollapsed = false;
  let calInitialMonthSynced = false;

  function syncCalSplitMode() {
    const twoCol = el("calTwoCol");
    const showBtn = el("btnShowCalAgenda");
    const colBtn = el("btnCollapseCalAgenda");
    const anyOpen = !!(el("calSessionList") && el("calSessionList").querySelector(".cal-session-accordion[open]"));
    if (anyOpen && calAgendaCollapsed) {
      calAgendaCollapsed = false;
    }
    if (twoCol) {
      twoCol.classList.toggle("is-agenda-hidden", calAgendaCollapsed);
      twoCol.classList.toggle("has-open-session", anyOpen && !calAgendaCollapsed);
    }
    if (showBtn) {
      const cnt = calCachedSessions.length;
      showBtn.textContent = cnt ? `Sitzungen einblenden (${cnt})` : "Sitzungen einblenden";
      showBtn.classList.toggle("hidden", !calAgendaCollapsed);
    }
    if (colBtn) {
      colBtn.textContent = anyOpen ? "Details einklappen" : "Liste ausblenden";
      colBtn.title = anyOpen
        ? "Geöffnete Sitzungsdetails zuklappen und Monatskalender vergrößern"
        : "Sitzungsliste rechts ausblenden und Kalender über die gesamte Breite öffnen";
    }
  }

  if (el("btnCollapseCalAgenda")) {
    el("btnCollapseCalAgenda").addEventListener("click", () => {
      const openCards = el("calSessionList")
        ? Array.from(el("calSessionList").querySelectorAll(".cal-session-accordion[open]"))
        : [];
      if (openCards.length) {
        openCalSessionId = null;
        openCards.forEach((c) => {
          c.open = false;
        });
      } else {
        calAgendaCollapsed = true;
      }
      syncCalSplitMode();
    });
  }

  if (el("btnShowCalAgenda")) {
    el("btnShowCalAgenda").addEventListener("click", () => {
      calAgendaCollapsed = false;
      syncCalSplitMode();
    });
  }

  const MONTH_NAMES_DE = [
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
  ];

  function toIsoDate(y, mZero, d) {
    return `${y}-${String(mZero + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
  }

  function renderCalendarMonthGrid(sessions) {
    const grid = el("calMonthGrid");
    if (!grid) return;
    calCachedSessions = sessions || [];
    if (el("calMonthLabel")) {
      el("calMonthLabel").textContent = `${MONTH_NAMES_DE[calViewMonth]} ${calViewYear}`;
    }

    const sessionsByDate = {};
    const deadlinesByDate = {};
    calCachedSessions.forEach((s) => {
      if (s.session_date) {
        (sessionsByDate[s.session_date] = sessionsByDate[s.session_date] || []).push(s);
      }
      if (s.deadline_date) {
        (deadlinesByDate[s.deadline_date] = deadlinesByDate[s.deadline_date] || []).push(s);
      }
    });

    const todayIso = toIsoDate(calNow.getFullYear(), calNow.getMonth(), calNow.getDate());
    const firstDay = new Date(calViewYear, calViewMonth, 1);
    const startOffset = (firstDay.getDay() + 6) % 7; // Monday = 0 .. Sunday = 6
    const daysInMonth = new Date(calViewYear, calViewMonth + 1, 0).getDate();
    const totalCells = Math.ceil((startOffset + daysInMonth) / 7) * 7;

    const weekdays = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];
    const cellsHtml = weekdays.map((w) => `<div class="cal-weekday">${w}</div>`);

    for (let i = 0; i < totalCells; i++) {
      const cellDate = new Date(calViewYear, calViewMonth, 1 - startOffset + i);
      const iso = toIsoDate(cellDate.getFullYear(), cellDate.getMonth(), cellDate.getDate());
      const isOther = cellDate.getMonth() !== calViewMonth;
      const isToday = iso === todayIso;
      const daySessions = sessionsByDate[iso] || [];
      const dayDeadlines = deadlinesByDate[iso] || [];
      const firstSid = daySessions.length ? daySessions[0].id : "";

      const pillsHtml = [
        ...daySessions.map((s) => {
          const cnt = (s.attached_motions || []).length;
          const cntTxt = cnt ? ` (${cnt})` : "";
          return `<span role="button" tabindex="0" class="cal-pill cal-pill-session" data-cal-jump="${s.id}" data-drop-session-pill="${s.id}" title="${escapeHtml(s.title)} · ${escapeHtml(s.start_time || "18:00")} Uhr">${escapeHtml(s.start_time || "")} ${escapeHtml(s.title)}${cntTxt}</span>`;
        }),
        ...dayDeadlines.map(
          (s) => `<span class="cal-pill cal-pill-deadline" title="Antragsfrist für ${escapeHtml(s.title)} (${escapeHtml(s.session_date)})">Frist: ${escapeHtml(s.title)}</span>`
        ),
      ].join("");

      cellsHtml.push(
        `<div class="cal-cell ${isOther ? "is-other-month" : ""} ${isToday ? "is-today" : ""}" tabindex="0" role="button" aria-label="${iso}" data-cal-day="${iso}" ${firstSid ? `data-drop-day-sid="${firstSid}"` : ""}>
          <span class="cal-day-num">${cellDate.getDate()}</span>
          ${pillsHtml}
        </div>`
      );
    }

    grid.innerHTML = cellsHtml.join("");

    // Clicking or pressing Enter on a day cell pre-fills the date input
    grid.querySelectorAll("[data-cal-day]").forEach((cell) => {
      const pickDay = () => {
        const iso = cell.getAttribute("data-cal-day");
        if (el("calDate") && iso) {
          if (el("calAddSessionDetails")) el("calAddSessionDetails").open = true;
          el("calDate").value = iso;
          if (el("calTitle")) {
            el("calTitle").scrollIntoView({ behavior: "smooth", block: "center" });
            el("calTitle").focus();
          }
        }
      };
      cell.addEventListener("click", (ev) => {
        if (ev.target.closest("[data-cal-jump]")) return;
        pickDay();
      });
      cell.addEventListener("keydown", (ev) => {
        if ((ev.key === "Enter" || ev.key === " ") && ev.target === cell) {
          ev.preventDefault();
          pickDay();
        }
      });

      // Allow dropping an open motion onto a calendar day that has a session
      const sid = cell.getAttribute("data-drop-day-sid");
      if (sid) {
        cell.addEventListener("dragover", (ev) => {
          ev.preventDefault();
          cell.classList.add("drop-active");
        });
        cell.addEventListener("dragleave", () => cell.classList.remove("drop-active"));
        cell.addEventListener("drop", (ev) => {
          ev.preventDefault();
          cell.classList.remove("drop-active");
          const mid = ev.dataTransfer.getData("text/plain");
          if (mid) assignMotionToSession(mid, sid);
        });
      }
    });

    // Clicking a session pill opens the side panel, expands that session (shrinking the calendar), and highlights it
    grid.querySelectorAll("[data-cal-jump]").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const sid = btn.getAttribute("data-cal-jump");
        calAgendaCollapsed = false;
        openCalSessionId = Number(sid);
        if (el("calSessionList")) {
          el("calSessionList").querySelectorAll(".cal-session-accordion[open]").forEach((other) => {
            if (other.id !== `cal-session-${sid}`) other.open = false;
          });
        }
        const card = document.getElementById(`cal-session-${sid}`);
        if (card) {
          if (card.tagName === "DETAILS") card.open = true;
          syncCalSplitMode();
          card.scrollIntoView({ behavior: "smooth", block: "nearest" });
          card.classList.add("drop-active");
          setTimeout(() => card.classList.remove("drop-active"), 1400);
        } else {
          syncCalSplitMode();
        }
      });
      // Also allow dropping directly on a specific session pill (if multiple sessions on one day)
      const sid = btn.getAttribute("data-drop-session-pill");
      btn.addEventListener("dragover", (ev) => ev.preventDefault());
      btn.addEventListener("drop", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        const mid = ev.dataTransfer.getData("text/plain");
        if (mid && sid) assignMotionToSession(mid, sid);
      });
    });
  }

  if (el("btnCalPrevMonth")) {
    el("btnCalPrevMonth").addEventListener("click", () => {
      calViewMonth -= 1;
      if (calViewMonth < 0) {
        calViewMonth = 11;
        calViewYear -= 1;
      }
      renderCalendarMonthGrid(calCachedSessions);
    });
  }
  if (el("btnCalNextMonth")) {
    el("btnCalNextMonth").addEventListener("click", () => {
      calViewMonth += 1;
      if (calViewMonth > 11) {
        calViewMonth = 0;
        calViewYear += 1;
      }
      renderCalendarMonthGrid(calCachedSessions);
    });
  }
  if (el("btnCalToday")) {
    el("btnCalToday").addEventListener("click", () => {
      calViewYear = calNow.getFullYear();
      calViewMonth = calNow.getMonth();
      renderCalendarMonthGrid(calCachedSessions);
    });
  }

  function calStatus(msg, isError = false) {
    const b = el("calStatusMsg");
    if (!b) return;
    b.textContent = msg;
    b.classList.toggle("error", isError);
    b.classList.remove("hidden");
  }

  async function assignMotionToSession(motionId, sessionId) {
    try {
      const r = await fetch("/api/calendar/assign", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          motion_id: Number(motionId),
          session_id: sessionId ? Number(sessionId) : null,
        }),
      });
      if (!r.ok) {
        const d = await r.json().catch(() => ({}));
        calStatus(d.detail || "Zuordnung fehlgeschlagen.", true);
        return;
      }
      calStatus(sessionId ? "Antrag der Sitzung zugeordnet." : "Zuordnung entfernt.");
      await refreshCalendarView();
    } catch (_) {
      calStatus("Keine Verbindung zum Dienst.", true);
    }
  }

  async function refreshCalendarView() {
    if (!el("calSessionList")) return;
    try {
      const [rSess, rMot] = await Promise.all([
        fetch("/api/calendar/sessions"),
        fetch("/api/tracker"),
      ]);
      const sessions = rSess.ok ? (await rSess.json()).items || [] : [];
      const motions = rMot.ok ? (await rMot.json()).items || [] : [];

      el("calSessionCountBadge").textContent = `${sessions.length} Sitzung${sessions.length === 1 ? "" : "en"}`;
      if (!calInitialMonthSynced && sessions.length) {
        calInitialMonthSynced = true;
        const curPrefix = `${calViewYear}-${String(calViewMonth + 1).padStart(2, "0")}`;
        const hasInCurrent = sessions.some(
          (s) => String(s.session_date || "").startsWith(curPrefix) || String(s.deadline_date || "").startsWith(curPrefix)
        );
        if (!hasInCurrent) {
          const nextUp = [...sessions]
            .filter((s) => s.session_date && (s.days_until_session === null || s.days_until_session >= 0))
            .sort((a, b) => String(a.session_date).localeCompare(String(b.session_date)))[0];
          if (nextUp && /^\d{4}-\d{2}-\d{2}$/.test(nextUp.session_date)) {
            calViewYear = Number(nextUp.session_date.slice(0, 4));
            calViewMonth = Number(nextUp.session_date.slice(5, 7)) - 1;
          }
        }
      }
      renderCalendarMonthGrid(sessions);

      const unassigned = motions.filter((m) => !m.session_id && m.status !== "Umgesetzt" && m.status !== "Abgelehnt");
      el("calUnassignedBadge").textContent = `${unassigned.length} offen`;

      if (!unassigned.length) {
        el("calMotionPool").innerHTML = `<div class="helper-text">Alle offenen Anträge sind bereits zugeordnet — oder legen Sie unter „Unsere Anträge“ bzw. bei einem neuen Antrag einen Vorgang an.</div>`;
      } else {
        const sessOpts = sessions
          .map((s) => `<option value="${s.id}">${escapeHtml(s.session_date)} · ${escapeHtml(s.title)}</option>`)
          .join("");
        el("calMotionPool").innerHTML = unassigned
          .map(
            (m) => `<div class="cal-motion-chip" draggable="true" data-drag-motion="${m.id}">
              <div style="display:flex;justify-content:space-between;gap:6px;align-items:center;">
                <strong class="ui-subhead" style="margin:0;">${escapeHtml(m.title)}</strong>
                <span class="badge-subtle">${escapeHtml(m.motion_type)}</span>
              </div>
              ${
                sessions.length
                  ? `<div style="display:flex;gap:6px;align-items:center;">
                      <select class="select-compact compact-control" data-quick-assign-motion="${m.id}" style="flex:1;">
                        <option value="">Sitzung wählen …</option>
                        ${sessOpts}
                      </select>
                    </div>`
                  : `<div class="helper-text" style="margin:0;">Legen Sie oben eine Sitzung an, um diesen Antrag zuzuordnen.</div>`
              }
            </div>`
          )
          .join("");

        el("calMotionPool").querySelectorAll("[data-drag-motion]").forEach((chip) => {
          chip.addEventListener("dragstart", (ev) => {
            ev.dataTransfer.setData("text/plain", chip.getAttribute("data-drag-motion"));
          });
        });
        el("calMotionPool").querySelectorAll("[data-quick-assign-motion]").forEach((sel) => {
          sel.addEventListener("change", () => {
            if (sel.value) assignMotionToSession(sel.getAttribute("data-quick-assign-motion"), sel.value);
          });
        });
      }

      if (!sessions.length) {
        el("calSessionList").innerHTML = `<div class="helper-text">Noch keine Sitzungen eingetragen. Legen Sie Ihren nächsten Rats- oder Ausschusstermin im Formular an oder übernehmen Sie eine .ics-Datei aus Google Kalender oder Ihrem Ratsportal.</div>`;
        return;
      }

      const dlBadge = (s) => {
        if (!s.deadline_date) return "";
        const dFmt = escapeHtml(formatDateDe(s.deadline_date));
        if (s.deadline_state === "vergangen") return `<span class="badge-subtle">Sitzung vergangen · Frist war: ${dFmt}</span>`;
        if (s.deadline_state === "ueberfaellig") return `<span class="open-pill">Antragsfrist abgelaufen (${dFmt})</span>`;
        if (s.deadline_state === "bald") {
          const rem = s.days_until_deadline === 0 ? "heute" : s.days_until_deadline === 1 ? "in 1 Tag" : `in ${s.days_until_deadline} Tagen`;
          return `<span class="open-pill">Antragsfrist ${rem} (${dFmt})</span>`;
        }
        return `<span class="cite-pill">Antragsfrist: ${dFmt}</span>`;
      };

      const nextBar = el("calNextSessionBar");
      if (nextBar) {
        // Die nächste Sitzung ist direkt darunter in #calSessionList bereits aufgeklappt — kein doppeltes Banner
        nextBar.classList.add("hidden");
      }

      const votumClass = (pos) => {
        if (pos === "Zustimmung") return "votum-pill--zustimmung";
        if (pos === "Ablehnung") return "votum-pill--ablehnung";
        if (pos === "Änderungsantrag") return "votum-pill--aenderung";
        if (pos === "Enthaltung") return "votum-pill--enthaltung";
        return "votum-pill--offen";
      };

      const buildAgendaRowHtml = (ag = {}) => {
        const positions = ["Offen", "Zustimmung", "Änderungsantrag", "Ablehnung", "Enthaltung"];
        const curPos = positions.includes(ag.position) ? ag.position : "Offen";
        const isOpen = !String(ag.title || "").trim();
        const metaParts = [
          ag.speaker ? ag.speaker : "",
          ag.ref ? ag.ref : "",
          ag.result ? `Ergebnis: ${ag.result}` : "",
        ].filter(Boolean);
        return `<details class="cal-agenda-row cal-top-accordion" data-ag-result="${escapeHtml(ag.result || "")}"${isOpen ? " open" : ""}>
          <summary class="cal-top-summary">
            <div class="cal-top-summary-main">
              <span class="cal-top-num" data-ag-sum-top>${escapeHtml(ag.top || "TOP")}</span>
              <span class="no-badge${ag.is_non_public ? "" : " hidden"}" data-ag-sum-no>NÖ</span>
              <strong class="cal-top-title" data-ag-sum-title>${escapeHtml(ag.title || "Neuer Tagesordnungspunkt …")}</strong>
              <span class="cal-top-meta" data-ag-sum-meta>${escapeHtml(metaParts.join(" · "))}</span>
            </div>
            <div class="cal-top-summary-right">
              <span class="votum-pill ${votumClass(curPos)}" data-ag-sum-votum>${escapeHtml(curPos)}</span>
              <span class="cal-top-edit-hint">Bearbeiten ▾</span>
            </div>
          </summary>
          <div class="cal-top-editor">
            <div class="cal-agenda-grid-main" style="display:grid;grid-template-columns:76px 1fr 155px 32px;gap:6px;align-items:center;">
              <input type="text" class="compact-control" data-ag-field="top" value="${escapeHtml(ag.top || "")}" placeholder="TOP 1" style="font-weight:600;" aria-label="TOP-Nummer" />
              <input type="text" class="compact-control" data-ag-field="title" value="${escapeHtml(ag.title || "")}" placeholder="Thema / Verwaltungsvorlage …" aria-label="Tagesordnungspunkt" />
              <select data-ag-field="position" class="select-compact compact-control" aria-label="Haltung der Fraktion">
                ${positions.map((p) => `<option value="${p}" ${p === curPos ? "selected" : ""}>${p}</option>`).join("")}
              </select>
              <button type="button" class="btn-remove" data-ag-remove title="TOP entfernen" aria-label="TOP entfernen">&times;</button>
            </div>
            <div class="cal-agenda-subgrid">
              <input type="text" class="compact-control" data-ag-field="speaker" list="factionPeopleSuggestions" value="${escapeHtml(ag.speaker || "")}" placeholder="Redner/in …" aria-label="Redner oder Rednerin" />
              <input type="text" class="compact-control" data-ag-field="ref" value="${escapeHtml(ag.ref || "")}" placeholder="Drucksachen-Nr." aria-label="Drucksachen-Nummer" />
              <label class="checkbox-row" style="margin:0;color:var(--danger-ink);white-space:nowrap;" title="Nichtöffentlicher Teil (§ 30 GO)">
                <input type="checkbox" data-ag-field="is_non_public" ${ag.is_non_public ? "checked" : ""} /> NÖ
              </label>
              <button type="button" class="btn-link" data-ag-check-vorlage style="white-space:nowrap;">Vorlage prüfen →</button>
              <input type="text" class="compact-control" data-ag-field="notes" value="${escapeHtml(ag.notes || "")}" placeholder="Kernpunkte &amp; Argumente für den Ratssaal (optional) …" aria-label="Kernpunkte" />
            </div>
          </div>
        </details>`;
      };

      const sortedSessions = [...sessions].sort((a, b) => {
        const aPast = a.days_until_session !== null && a.days_until_session < 0 ? 1 : 0;
        const bPast = b.days_until_session !== null && b.days_until_session < 0 ? 1 : 0;
        if (aPast !== bPast) return aPast - bPast;
        return String(a.session_date || "").localeCompare(String(b.session_date || ""));
      });

      el("calSessionList").innerHTML = sortedSessions
        .map((s, idx) => {
          const attached = s.attached_motions || [];
          const agendaItems = s.agenda_items || [];
          const attachedHtml = attached.length
            ? attached
                .map(
                  (m) => `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:4px 0;border-bottom:1px solid var(--border);">
                    <span><span class="badge-subtle">${escapeHtml(m.motion_type)}</span> <strong>${escapeHtml(m.title)}</strong> (${escapeHtml(m.status)})</span>
                    <button type="button" class="btn-link" data-unassign-motion="${m.id}">Entfernen</button>
                  </div>`
                )
                .join("")
            : `<span class="inline-muted-meta">Antrag oben über „Anträge zuordnen“ auswählen oder auf die Sitzung ziehen.</span>`;

          const attendanceSummary = s.attendance_notes
            ? `<div class="helper-text cal-attendance-line"><strong>Teilnahme / Vertretung:</strong> ${escapeHtml(s.attendance_notes)}</div>`
            : "";
          const agendaSummaryBadge = agendaItems.length
            ? ` · ${agendaItems.length} TOP${agendaItems.length === 1 ? "" : "s"}`
            : "";
          const votumQuickStrip = agendaItems.length
            ? `<div class="cal-votum-quickstrip">${agendaItems
                .slice(0, 6)
                .map(
                  (ag) =>
                    `<span class="votum-pill ${votumClass(ag.position)}" title="${escapeHtml(ag.title)}">${escapeHtml(ag.top || "TOP")}: ${escapeHtml(ag.position)}${ag.is_non_public ? " (NÖ)" : ""}</span>`
                )
                .join("")}${agendaItems.length > 6 ? `<span class="helper-text" style="margin:2px 0 0;">+${agendaItems.length - 6} weitere</span>` : ""}</div>`
            : "";
          const initialRowsHtml = (agendaItems.length ? agendaItems : [{ top: "TOP 1", title: "", position: "Offen", speaker: "", ref: "", is_non_public: false, notes: "", result: "" }])
            .map((ag) => buildAgendaRowHtml(ag))
            .join("");
          const countSummary = [
            agendaItems.length ? `${agendaItems.length} TOP${agendaItems.length === 1 ? "" : "s"}` : "",
            attached.length ? `${attached.length} ${attached.length === 1 ? "Antrag" : "Anträge"}` : "",
          ]
            .filter(Boolean)
            .join(" · ");

          const isCardOpen = openCalSessionId !== null && Number(openCalSessionId) === Number(s.id);
          return `<details id="cal-session-${s.id}" class="cal-session-accordion cal-session-card" data-drop-session="${s.id}"${isCardOpen ? " open" : ""}>
            <summary class="cal-session-summary">
              <div class="cal-session-summary-main">
                <span class="cal-session-date-pill">${escapeHtml(formatDateDe(s.session_date, true))} · ${escapeHtml(s.start_time || "18:00")} Uhr</span>
                <strong class="cal-session-title">${escapeHtml(s.title)}</strong>
                ${countSummary ? `<span class="cal-session-counts">${countSummary}</span>` : ""}
              </div>
              <div class="cal-session-summary-right">
                ${dlBadge(s)}
                <span class="cal-session-chevron" aria-hidden="true">▾</span>
              </div>
            </summary>
            <div class="cal-session-body">
              <div class="cal-session-top-actions">
                <div class="inline-muted-meta">
                  ${escapeHtml(s.city || "")}${s.location ? ` · Ort: ${escapeHtml(s.location)}` : ""}
                </div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
                  <button type="button" class="btn-primary btn-small compact-control" style="width:auto;margin:0;" data-cal-ratssaal="${s.id}" data-ratssaal="${s.id}">Im Ratssaal (Spickzettel)</button>
                  <button type="button" class="btn-secondary btn-small btn-docx" data-cal-docx="${s.id}">Sitzungsmappe (.docx)</button>
                  <button type="button" class="home-quiet-link cal-fold-inline-btn" data-cal-fold-session="${s.id}">Einklappen</button>
                </div>
              </div>
              ${attendanceSummary}
              ${votumQuickStrip}
              ${
                Number(s.non_public_hidden_count) > 0
                  ? `<div class="helper-text" style="margin:6px 0 8px;padding:7px 10px;border-radius:6px;background:#fef7e6;border:1px solid #e6c675;color:#6c4a08;"><strong>§ 30 GO aktiv:</strong> ${Number(s.non_public_hidden_count)} nichtöffentliche${Number(s.non_public_hidden_count) === 1 ? "r Punkt" : " Punkte"} für sachkundige Bürgerinnen und Bürger ausgeblendet.</div>`
                  : ""
              }
              <div class="cal-attached-list">${attachedHtml}</div>
              <details class="prof-group" style="margin-top:10px;margin-bottom:4px;"${agendaItems.length ? " open" : ""}>
                <summary>Tagesordnung (TOPs), Fraktionslinie &amp; Vertretung${agendaSummaryBadge}${s.attendance_notes ? " · Vertretung geregelt ✓" : ""}</summary>
                <div style="margin-top:8px;">
                  <div class="field" style="margin-bottom:10px;">
                    <label>Teilnahme &amp; Vertretung bei Ausfall</label>
                    <input type="text" data-cal-attendance="${s.id}" value="${escapeHtml(s.attendance_notes || "")}" placeholder="z. B. Ausfall: Max M. → Vertretung durch Lisa S. (Unterlagen übergeben)" />
                  </div>
                  <details style="margin-bottom:10px;padding:8px 10px;background:var(--surface-subtle);border:1px solid var(--border);border-radius:6px;">
                    <summary class="ui-subhead" style="cursor:pointer;margin:0;">Tagesordnung schnell einlesen (Einladung als Text oder PDF)</summary>
                    <div style="margin-top:8px;">
                      <textarea data-cal-import-text="${s.id}" rows="4" placeholder="Tagesordnung aus E-Mail oder Ratsportal hier einfügen (z. B. TOP 1 Haushalt 2026 DS 012/2026 …)" style="width:100%;margin-bottom:6px;"></textarea>
                      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
                        <button type="button" class="btn-secondary btn-small" data-cal-import-text-btn="${s.id}">Text als TOPs übernehmen</button>
                        <label class="btn-secondary btn-small" style="cursor:pointer;margin:0;">
                          Einladungs-PDF einlesen
                          <input type="file" accept="application/pdf,.pdf" data-cal-import-pdf="${s.id}" hidden />
                        </label>
                      </div>
                    </div>
                  </details>
                  <div class="ui-subhead" style="margin-bottom:6px;">Tagesordnungspunkte, Fraktionsvotum, Redner/in &amp; Kernpunkte</div>
                  <div data-cal-agenda-box="${s.id}">${initialRowsHtml}</div>
                  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;">
                    <button type="button" class="btn-secondary btn-small" data-cal-add-top="${s.id}">+ TOP hinzufügen</button>
                    <button type="button" class="btn-primary btn-small compact-control" style="width:auto;margin:0;" data-cal-save-prep="${s.id}">Sitzungsmappe speichern</button>
                  </div>
                </div>
              </details>
              <div class="cal-session-foot-actions">
                <button type="button" class="btn-secondary btn-small btn-docx" data-cal-protokoll="${s.id}">Fraktionsprotokoll (.docx)</button>
                <a href="${escapeHtml(s.google_calendar_url)}" target="_blank" rel="noopener noreferrer" class="btn-secondary btn-small" style="text-decoration:none;">
                  In Google Kalender ↗
                </a>
                <button type="button" class="btn-secondary btn-small" data-edit-session="${s.id}">Termin ändern</button>
                <button type="button" class="btn-link" data-del-session="${s.id}" style="color:var(--danger-ink);margin-left:auto;">Löschen</button>
              </div>
            </div>
          </details>`;
        })
        .join("");

      el("calSessionList").querySelectorAll("[data-cal-docx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = Number(btn.getAttribute("data-cal-docx"));
          const s = sessions.find((x) => Number(x.id) === sid);
          if (!s) return;
          withBusyButton(btn, "Erstelle Word …", async () => {
            const agLines = (s.agenda_items || []).length
              ? s.agenda_items.map(
                  (ag) =>
                    `- **${ag.top || "TOP"}${ag.is_non_public ? " [NÖ]" : ""}: ${ag.title}**${ag.ref ? ` (${ag.ref})` : ""} — Votum: **${ag.position}**${
                      ag.speaker ? ` · Redner/in: ${ag.speaker}` : ""
                    }${ag.result ? ` · Ergebnis: ${ag.result}` : ""}${ag.notes ? `\n  - Kernpunkte: ${ag.notes}` : ""}`
                )
              : ["- Noch keine einzelnen Tagesordnungspunkte hinterlegt."];
            const motLines = (s.attached_motions || []).length
              ? s.attached_motions.map(
                  (m) => `- **[${m.motion_type}] ${m.title}** (Status: ${m.status}${m.reference ? `, DS: ${m.reference}` : ""})`
                )
              : ["- Keine eigenen Fraktionsanträge zugeordnet."];
            const md = [
              `# Sitzungsmappe: ${s.title}`,
              `**Datum & Uhrzeit:** ${s.session_date} um ${s.start_time || "18:00"} Uhr  `,
              `**Ort:** ${s.location || "Rathaus / Sitzungssaal"}  `,
              `**Antragsfrist laut Geschäftsordnung:** ${s.deadline_date || "–"}  `,
              `**Teilnahme & Vertretung bei Ausfall:** ${s.attendance_notes || "Reguläre Besetzung"}`,
              "",
              "## 1. Tagesordnung, Fraktionsvotum & Redner/innen",
              ...agLines,
              "",
              "## 2. Eigene Anträge & Anfragen der Fraktion in dieser Sitzung",
              ...motLines,
              ...(s.notes ? ["", "## 3. Weitere Hinweise", s.notes] : []),
            ].join("\n");
            await triggerDocxDownload(
              md,
              {
                city: s.city || el("cityInput").value.trim() || "Kommune",
                council_type: el("councilSelect").value.trim() || "Rat der Stadt",
                faction_name: el("factionInput").value.trim() || "Ratsfraktion",
                topic: `Sitzungsmappe ${s.title} (${s.session_date})`,
              },
              "sitzungsmappe"
            );
          });
        });
      });

      const bindAgendaRowActions = (root) => {
        root.querySelectorAll(".cal-agenda-row").forEach((row) => {
          const syncRowSummary = () => {
            const topVal = (row.querySelector('[data-ag-field="top"]')?.value || "").trim() || "TOP";
            const titleVal = (row.querySelector('[data-ag-field="title"]')?.value || "").trim() || "Neuer Tagesordnungspunkt …";
            const posVal = row.querySelector('[data-ag-field="position"]')?.value || "Offen";
            const spkVal = (row.querySelector('[data-ag-field="speaker"]')?.value || "").trim();
            const refVal = (row.querySelector('[data-ag-field="ref"]')?.value || "").trim();
            const noVal = !!row.querySelector('[data-ag-field="is_non_public"]')?.checked;
            const resVal = row.getAttribute("data-ag-result") || "";
            const sumTop = row.querySelector("[data-ag-sum-top]");
            const sumTitle = row.querySelector("[data-ag-sum-title]");
            const sumMeta = row.querySelector("[data-ag-sum-meta]");
            const sumNo = row.querySelector("[data-ag-sum-no]");
            const sumVotum = row.querySelector("[data-ag-sum-votum]");
            if (sumTop) sumTop.textContent = topVal;
            if (sumTitle) sumTitle.textContent = titleVal;
            if (sumMeta) sumMeta.textContent = [spkVal, refVal, resVal ? `Ergebnis: ${resVal}` : ""].filter(Boolean).join(" · ");
            if (sumNo) sumNo.classList.toggle("hidden", !noVal);
            if (sumVotum) {
              sumVotum.textContent = posVal;
              sumVotum.className = `votum-pill ${votumClass(posVal)}`;
            }
          };
          row.querySelectorAll("[data-ag-field]").forEach((fld) => {
            fld.oninput = syncRowSummary;
            fld.onchange = syncRowSummary;
          });
        });
        root.querySelectorAll("[data-ag-remove]").forEach((rm) => {
          rm.onclick = () => {
            const row = rm.closest(".cal-agenda-row");
            if (row) row.remove();
          };
        });
        root.querySelectorAll("[data-ag-check-vorlage]").forEach((chkBtn) => {
          chkBtn.onclick = () => {
            const row = chkBtn.closest(".cal-agenda-row");
            const tVal = (row?.querySelector('[data-ag-field="title"]')?.value || "").trim();
            const rVal = (row?.querySelector('[data-ag-field="ref"]')?.value || "").trim();
            if (el("vorlageTitleInput")) el("vorlageTitleInput").value = tVal;
            if (el("vorlageRefInput")) el("vorlageRefInput").value = rVal;
            activateMode("vorlage");
            if (el("vorlageTextInput")) el("vorlageTextInput").focus();
          };
        });
      };
      bindAgendaRowActions(el("calSessionList"));

      el("calSessionList").querySelectorAll("[data-cal-import-text-btn]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = btn.getAttribute("data-cal-import-text-btn");
          const ta = el("calSessionList").querySelector(`[data-cal-import-text="${sid}"]`);
          const txt = (ta?.value || "").trim();
          if (!txt) {
            calStatus("Bitte fügen Sie zuerst die Tagesordnung als Text ein.", true);
            return;
          }
          withBusyButton(btn, "Lese ein …", async () => {
            const r = await fetch(`/api/calendar/sessions/${sid}/import-agenda`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ agenda_text: txt, replace: false }),
            });
            const d = await r.json().catch(() => ({}));
            if (r.ok) {
              calStatus(d.message || "Tagesordnung übernommen ✓");
              await refreshCalendarView();
            } else {
              calStatus(d.detail || "Tagesordnung konnte nicht erkannt werden.", true);
            }
          });
        });
      });

      el("calSessionList").querySelectorAll("[data-cal-import-pdf]").forEach((inp) => {
        inp.addEventListener("change", async () => {
          const file = inp.files?.[0];
          if (!file) return;
          if (!checkPdfFileLimit(file, 35, calStatus)) {
            inp.value = "";
            return;
          }
          const sid = inp.getAttribute("data-cal-import-pdf");
          calStatus(`Lese Einladungs-PDF „${file.name}“ ein …`);
          try {
            const b64 = await fileToBase64(file);
            const r = await fetch(`/api/calendar/sessions/${sid}/import-agenda`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ filename: file.name, content_base64: b64, replace: false }),
            });
            const d = await r.json().catch(() => ({}));
            if (r.ok) {
              calStatus(d.message || "Tagesordnung aus PDF übernommen ✓");
              await refreshCalendarView();
            } else {
              calStatus(d.detail || "Keine Tagesordnungspunkte im PDF erkannt.", true);
            }
          } catch (_) {
            calStatus("PDF konnte nicht gelesen werden.", true);
          } finally {
            inp.value = "";
          }
        });
      });

      el("calSessionList").querySelectorAll("[data-cal-ratssaal]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = Number(btn.getAttribute("data-cal-ratssaal"));
          const s = sessions.find((x) => Number(x.id) === sid);
          if (!s) return;
          openRatssaalModal(s);
        });
      });

      el("calSessionList").querySelectorAll("[data-cal-protokoll]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = Number(btn.getAttribute("data-cal-protokoll"));
          const s = sessions.find((x) => Number(x.id) === sid);
          if (!s) return;
          withBusyButton(btn, "Erstelle Protokoll …", async () => {
            let openTasks = [];
            try {
              const tr = await fetch("/api/tasks?include_done=false");
              if (tr.ok) openTasks = (await tr.json()).items || [];
            } catch (_) {}
            const agLines = (s.agenda_items || []).length
              ? s.agenda_items.map(
                  (ag) =>
                    `- **${ag.top || "TOP"}${ag.is_non_public ? " [NÖ]" : ""}: ${ag.title}**${ag.ref ? ` (${ag.ref})` : ""} — Beschlossene Fraktionslinie: **${ag.position}**${
                      ag.speaker ? ` · Redner/in: ${ag.speaker}` : ""
                    }${ag.result ? ` · Ergebnis: ${ag.result}` : ""}${ag.notes ? `\n  - Kernpunkte: ${ag.notes}` : ""}`
                )
              : ["- Keine Tagesordnungspunkte protokolliert."];
            const motLines = (s.attached_motions || []).length
              ? s.attached_motions.map((m) => `- **[${m.motion_type}] ${m.title}** (Status: ${m.status})`)
              : ["- Keine eigenen Anträge für diese Sitzung zugeordnet."];
            const taskLines = openTasks.length
              ? openTasks.map((t) => `- **${t.title}**${t.assignee ? ` (Zuständig: ${t.assignee})` : ""}${t.due_date ? ` – bis ${t.due_date}` : ""}`)
              : ["- Keine offenen Fraktions-Aufgaben eingetragen."];
            const md = [
              `# Ergebnisprotokoll der Fraktionssitzung zur Vorbereitung: ${s.title}`,
              `**Sitzungstermin Gremium:** ${s.session_date} um ${s.start_time || "18:00"} Uhr · **Ort:** ${s.location || "Rathaus"}  `,
              `**Teilnahme & Vertretungsregelung:** ${s.attendance_notes || "Reguläre Besetzung"}`,
              "",
              "## 1. Beschlossene Fraktionslinie je Tagesordnungspunkt",
              ...agLines,
              "",
              "## 2. Eigene Anträge & Anfragen",
              ...motLines,
              "",
              "## 3. Offene Aufgaben & Zuständigkeiten aus der Fraktion",
              ...taskLines,
            ].join("\n");
            await triggerDocxDownload(
              md,
              {
                city: s.city || el("cityInput").value.trim() || "Kommune",
                council_type: el("councilSelect").value.trim() || "Rat der Stadt",
                faction_name: el("factionInput").value.trim() || "Ratsfraktion",
                topic: `Fraktionsprotokoll ${s.title} (${s.session_date})`,
              },
              "fraktionsprotokoll"
            );
          });
        });
      });

      el("calSessionList").querySelectorAll("[data-cal-add-top]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = btn.getAttribute("data-cal-add-top");
          const box = el("calSessionList").querySelector(`[data-cal-agenda-box="${sid}"]`);
          if (!box) return;
          const nextNum = box.querySelectorAll(".cal-agenda-row").length + 1;
          box.insertAdjacentHTML("beforeend", buildAgendaRowHtml({ top: `TOP ${nextNum}`, title: "", position: "Offen", speaker: "", ref: "", is_non_public: false, notes: "", result: "" }));
          bindAgendaRowActions(box);
        });
      });

      el("calSessionList").querySelectorAll("[data-cal-save-prep]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = btn.getAttribute("data-cal-save-prep");
          const attInp = el("calSessionList").querySelector(`[data-cal-attendance="${sid}"]`);
          const box = el("calSessionList").querySelector(`[data-cal-agenda-box="${sid}"]`);
          const agendaItems = [];
          if (box) {
            box.querySelectorAll(".cal-agenda-row").forEach((row) => {
              const top = (row.querySelector('[data-ag-field="top"]')?.value || "").trim();
              const title = (row.querySelector('[data-ag-field="title"]')?.value || "").trim();
              const ref = (row.querySelector('[data-ag-field="ref"]')?.value || "").trim();
              const position = row.querySelector('[data-ag-field="position"]')?.value || "Offen";
              const speaker = (row.querySelector('[data-ag-field="speaker"]')?.value || "").trim();
              const is_non_public = !!row.querySelector('[data-ag-field="is_non_public"]')?.checked;
              const notes = (row.querySelector('[data-ag-field="notes"]')?.value || "").trim();
              const result = row.getAttribute("data-ag-result") || "";
              if (title) agendaItems.push({ top: top || "TOP", title, ref, position, speaker, is_non_public, notes, result });
            });
          }
          withBusyButton(btn, "Speichere …", async () => {
            const r = await fetch(`/api/calendar/sessions/${sid}`, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                attendance_notes: attInp ? attInp.value.trim() : "",
                agenda_items: agendaItems,
              }),
            });
            if (r.ok) {
              calStatus("Tagesordnung, Fraktionsvotum & Vertretung für die Sitzung gespeichert ✓");
              await refreshCalendarView();
              if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
            } else {
              calStatus("Sitzungsmappe konnte nicht gespeichert werden.", true);
            }
          });
        });
      });

      el("calSessionList").querySelectorAll("[data-edit-session]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = Number(btn.getAttribute("data-edit-session"));
          const sess = sessions.find((x) => Number(x.id) === sid);
          if (!sess) return;
          editingCalSessionId = sid;
          if (el("calAddSessionDetails")) el("calAddSessionDetails").open = true;
          el("calTitle").value = sess.title || "";
          el("calDate").value = sess.session_date || "";
          el("calTime").value = sess.start_time || "18:00";
          el("calLocation").value = sess.location || "";
          if (el("btnAddCalSession")) el("btnAddCalSession").textContent = "Änderungen speichern";
          calStatus(`Bearbeite „${sess.title}“ — ändern Sie die Felder und klicken Sie auf „Änderungen speichern“.`);
          el("calTitle").scrollIntoView({ behavior: "smooth", block: "center" });
          el("calTitle").focus();
        });
      });

      el("calSessionList").querySelectorAll("[data-drop-session]").forEach((card) => {
        const sid = card.getAttribute("data-drop-session");
        card.addEventListener("dragover", (ev) => {
          ev.preventDefault();
          card.classList.add("drop-active");
        });
        card.addEventListener("dragleave", () => card.classList.remove("drop-active"));
        card.addEventListener("drop", (ev) => {
          ev.preventDefault();
          card.classList.remove("drop-active");
          const mid = ev.dataTransfer.getData("text/plain");
          if (mid) assignMotionToSession(mid, sid);
        });
      });

      el("calSessionList").querySelectorAll("[data-unassign-motion]").forEach((btn) => {
        btn.addEventListener("click", () => assignMotionToSession(btn.getAttribute("data-unassign-motion"), null));
      });

      el("calSessionList").querySelectorAll("[data-del-session]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Sitzung aus dem Kalender löschen?")) return;
          const delId = Number(btn.getAttribute("data-del-session"));
          if (openCalSessionId === delId) openCalSessionId = null;
          await fetch(`/api/calendar/sessions/${delId}`, { method: "DELETE" });
          await refreshCalendarView();
        });
      });

      el("calSessionList").querySelectorAll(".cal-session-accordion").forEach((card) => {
        card.addEventListener("toggle", () => {
          const sid = Number(card.getAttribute("data-drop-session"));
          if (card.open) {
            openCalSessionId = sid;
            el("calSessionList").querySelectorAll(".cal-session-accordion[open]").forEach((other) => {
              if (other !== card) other.open = false;
            });
          } else if (openCalSessionId === sid) {
            const stillOpen = el("calSessionList").querySelector(".cal-session-accordion[open]");
            openCalSessionId = stillOpen ? Number(stillOpen.getAttribute("data-drop-session")) : null;
          }
          syncCalSplitMode();
        });
      });

      el("calSessionList").querySelectorAll("[data-cal-fold-session]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = btn.getAttribute("data-cal-fold-session");
          const card = document.getElementById(`cal-session-${sid}`);
          if (card && card.tagName === "DETAILS") {
            card.open = false;
          }
          openCalSessionId = null;
          syncCalSplitMode();
        });
      });

      syncCalSplitMode();
    } catch (_) {
      calStatus("Sitzungskalender konnte nicht geladen werden.", true);
    }
  }

  let editingCalSessionId = null;

  if (el("btnAddCalSession")) {
    el("btnAddCalSession").addEventListener("click", () => {
      withBusyButton(el("btnAddCalSession"), "Speichere …", async () => {
        const title = el("calTitle").value.trim();
        const sdate = el("calDate").value.trim();
        if (!title || !sdate) {
          calStatus("Bitte geben Sie mindestens Gremium/Ausschuss und ein Sitzungsdatum an.", true);
          return;
        }
        try {
          const isEdit = !!editingCalSessionId;
          const url = isEdit ? `/api/calendar/sessions/${editingCalSessionId}` : "/api/calendar/sessions";
          const r = await fetch(url, {
            method: isEdit ? "PATCH" : "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              city: el("cityInput").value.trim() || "Kommune",
              title,
              committee: title,
              session_date: sdate,
              start_time: el("calTime").value.trim() || "18:00",
              location: el("calLocation").value.trim(),
            }),
          });
          const d = await r.json().catch(() => ({}));
          if (!r.ok) {
            calStatus(d.detail || "Sitzung konnte nicht gespeichert werden.", true);
            return;
          }
          editingCalSessionId = null;
          el("calTitle").value = "";
          el("calLocation").value = "";
          // Jump calendar grid to the created/updated session's month so it's immediately visible
          if (d.session_date && /^\d{4}-\d{2}-\d{2}$/.test(d.session_date)) {
            calViewYear = Number(d.session_date.slice(0, 4));
            calViewMonth = Number(d.session_date.slice(5, 7)) - 1;
          }
          calStatus(isEdit ? `Sitzung „${d.title}“ aktualisiert.` : `Sitzung „${d.title}“ am ${d.session_date} gespeichert.`);
          await refreshCalendarView();
          if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
        } catch (_) {
          calStatus("Keine Verbindung zum Dienst.", true);
        }
      }).then(() => {
        if (!editingCalSessionId && el("btnAddCalSession")) el("btnAddCalSession").textContent = "Sitzung speichern";
      });
    });
  }

  if (el("calIcsFile")) {
    el("calIcsFile").addEventListener("change", async (e) => {
      const file = e.target.files && e.target.files[0];
      e.target.value = "";
      if (!file) return;
      const text = await file.text();
      calStatus(`Übernehme Termine aus „${file.name}“ …`);
      try {
        const r = await fetch("/api/calendar/import-ics", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ city: el("cityInput").value.trim() || "Kommune", ics_text: text }),
        });
        const d = await r.json().catch(() => ({}));
        calStatus(d.message || d.detail || "Fertig", !r.ok);
        if (r.ok) await refreshCalendarView();
      } catch (_) {
        calStatus("Kalenderdatei konnte nicht importiert werden.", true);
      }
    });
  }

  if (el("btnImportIcsUrl")) {
    el("btnImportIcsUrl").addEventListener("click", async () => {
      const url = el("calIcsUrl").value.trim();
      if (!url) {
        calStatus("Bitte fügen Sie zuerst eine Kalender-Adresse (.ics) ein.", true);
        return;
      }
      calStatus("Lade Kalendertermine …");
      try {
        const r = await fetch("/api/calendar/import-ics", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ city: el("cityInput").value.trim() || "Kommune", ics_url: url }),
        });
        const d = await r.json().catch(() => ({}));
        calStatus(d.message || d.detail || "Fertig", !r.ok);
        if (r.ok) {
          el("calIcsUrl").value = "";
          await refreshCalendarView();
        }
      } catch (_) {
        calStatus("Kalender-Adresse konnte nicht geladen werden.", true);
      }
    });
  }

  // --- Mode 4: Laufende Anträge (Laufende Anträge) ---
  let cachedTrackerItems = [];

  function renderTrackerItems() {
    const items = cachedTrackerItems || [];
    const q = (el("trSearchInput") ? el("trSearchInput").value : "").trim().toLowerCase();
    const stGroup = el("trFilterStatus") ? el("trFilterStatus").value : "";

    // Update live counts on status filter pills
    if (el("trStatusPills")) {
      const counts = {
        "": items.length,
        offen_intern: items.filter((x) => ["Entwurf", "In Abstimmung", "Freigegeben"].includes(x.status)).length,
        im_rat: items.filter((x) => ["Eingereicht", "Im Ausschuss"].includes(x.status)).length,
        beschlossen: items.filter((x) => x.status === "Beschlossen").length,
        ueberfaellig: items.filter((x) => x.due_state === "ueberfaellig").length,
        erledigt: items.filter((x) => ["Umgesetzt", "Abgelehnt"].includes(x.status)).length,
      };
      const labels = {
        "": "Alle",
        offen_intern: "Entwurf & Abstimmung",
        im_rat: "Eingereicht & Ausschuss",
        beschlossen: "Beschlossen",
        ueberfaellig: "Überfällig",
        erledigt: "Erledigt",
      };
      el("trStatusPills").querySelectorAll("[data-tr-pill]").forEach((pb) => {
        const k = pb.getAttribute("data-tr-pill") || "";
        pb.classList.toggle("active", k === stGroup);
        pb.textContent = `${labels[k] || k} (${counts[k] || 0})`;
      });
    }

    const filtered = items.filter((it) => {
      if (stGroup === "offen_intern" && !["Entwurf", "In Abstimmung", "Freigegeben"].includes(it.status)) return false;
      if (stGroup === "im_rat" && !["Eingereicht", "Im Ausschuss"].includes(it.status)) return false;
      if (stGroup === "beschlossen" && it.status !== "Beschlossen") return false;
      if (stGroup === "ueberfaellig" && it.due_state !== "ueberfaellig") return false;
      if (stGroup === "erledigt" && !["Umgesetzt", "Abgelehnt"].includes(it.status)) return false;
      if (!q) return true;
      const hay = [
        it.title,
        it.motion_type,
        it.reference,
        it.committee,
        it.status,
        it.owner,
        it.notes,
        it.draft_text,
        it.admin_reply,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });

    if (el("trackerCountBadge")) {
      el("trackerCountBadge").textContent =
        q || stGroup ? `${filtered.length} von ${items.length} Anträgen` : `${items.length} Anträge`;
    }

    const dueLabel = {
      ueberfaellig: { text: "Überfällig", cls: "open-pill" },
      bald_faellig: { text: "Bald fällig", cls: "open-pill" },
      im_zeitplan: { text: "Im Zeitplan", cls: "cite-pill" },
      erledigt: { text: "Abgeschlossen", cls: "badge-subtle" },
      offen: { text: "Offen", cls: "badge-subtle" },
    };
    if (!items.length) {
      el("trackerList").innerHTML = `<div class="elevated-card"><div class="helper-text" style="margin:0;">Noch keine laufenden Anträge gespeichert. Klicken Sie oben auf „+ Antrag manuell nachtragen“ oder übernehmen Sie einen Entwurf direkt aus „Schreiben & Prüfen“.</div></div>`;
      return;
    }
    if (!filtered.length) {
      el("trackerList").innerHTML = `<div class="elevated-card"><div class="helper-text" style="margin:0;">Keine Anträge passend zu Ihrer Suche oder Filterauswahl gefunden.</div></div>`;
      return;
    }

    const buildMotionCardHtml = (it) => {
      const dl = dueLabel[it.due_state] || dueLabel.offen;
      const statuses = ["Entwurf", "In Abstimmung", "Freigegeben", "Eingereicht", "Im Ausschuss", "Beschlossen", "Umgesetzt", "Abgelehnt"];
      const comments = it.comments || [];
      const commentsHtml = comments.length
        ? comments
            .map(
              (cm) => `<div class="helper-text" style="padding:8px 10px;background:var(--surface-subtle);border:1px solid var(--border);border-radius:6px;margin-bottom:6px;color:var(--ink);">
                <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;margin-bottom:2px;">
                  <span><strong>${escapeHtml(cm.author_name || "Fraktion")}</strong> <span class="inline-muted-meta">· ${escapeHtml(formatDateDe((cm.created_at || "").slice(0, 10)))}</span></span>
                  <button type="button" class="btn-link" data-tr-del-comment="${it.id}:${cm.id}" style="color:var(--danger-ink);">Entfernen</button>
                </div>
                <div style="white-space:pre-wrap;">${escapeHtml(cm.body || "")}</div>
              </div>`
            )
            .join("")
        : `<div class="helper-text" style="margin:0 0 6px;">Noch keine internen Kommentare.</div>`;
      const defaultAuthor = (el("uProfName") && el("uProfName").value.trim()) || "";
      const historyBlock = it.history_log
        ? `<div class="inline-muted-meta" style="margin-top:10px;padding-top:8px;border-top:1px solid var(--border);"><strong>Status-Verlauf:</strong><div style="white-space:pre-line;margin-top:3px;">${escapeHtml(it.history_log)}</div></div>`
        : "";
      const metaParts = [
        escapeHtml(it.committee || "Gremium"),
        it.owner ? escapeHtml(it.owner) : "",
        it.reference ? escapeHtml(it.reference) : "",
        it.followup_date ? `Frist: ${escapeHtml(formatDateDe(it.followup_date))}` : "",
      ].filter(Boolean);

      const nextStage = ["Entwurf", "In Abstimmung", "Freigegeben"].includes(it.status)
        ? { status: "Eingereicht", label: "Einreichen", title: "Antrag als eingereicht markieren und in „Im Rat & Ausschuss“ verschieben" }
        : ["Eingereicht", "Im Ausschuss"].includes(it.status)
          ? { status: "Beschlossen", label: "Beschlossen", title: "Antrag als beschlossen markieren und in „Beschlossen & Wiedervorlage“ verschieben" }
          : it.status === "Beschlossen"
            ? { status: "Umgesetzt", label: "Umgesetzt", title: "Beschluss als umgesetzt abschließen" }
            : null;

      const showDueFlag = it.due_state === "ueberfaellig" || it.due_state === "bald_faellig";

      return `<article id="tr-card-${it.id}" class="tr-motion-card ${it.due_state === "ueberfaellig" ? "is-overdue" : ""}" draggable="true" data-drag-tr="${it.id}">
        <div class="tr-card-top">
          <span class="tr-card-kicker">${escapeHtml(it.motion_type)}${it.reference ? ` · <span class="tr-card-ref">${escapeHtml(it.reference)}</span>` : ""}</span>
          ${showDueFlag ? `<span class="${dl.cls}">${dl.text}</span>` : ""}
        </div>
        <strong class="tr-card-title">${escapeHtml(it.title)}</strong>
        <div class="tr-card-meta">${metaParts.filter((p) => p !== escapeHtml(it.reference || "")).join(" · ")}${comments.length ? ` · ${comments.length} Komm.` : ""}${it.admin_reply ? ` · Antwort liegt vor` : ""}</div>
        <div class="tr-card-actions">
          ${
            it.draft_text || it.notes
              ? `<button type="button" class="btn-link tr-read-link" data-tr-read="${it.id}" title="Antragstext oben auf Briefpapier lesen">Lesen</button>`
              : `<button type="button" class="btn-link tr-read-link" data-tr-followup="${it.id}" title="Sachstandsanfrage an die Verwaltung erstellen">Sachstand</button>`
          }
          ${
            nextStage
              ? `<button type="button" class="btn-advance-stage" data-tr-advance="${it.id}" data-next-status="${escapeHtml(nextStage.status)}" title="${escapeHtml(nextStage.title)}">${escapeHtml(nextStage.label)}</button>`
              : ""
          }
        </div>
        <details class="tr-dossier-drawer">
          <summary>Bearbeiten, Status &amp; Word${comments.length ? ` (${comments.length})` : ""}</summary>
          <div style="margin-top:10px;">
            <div class="tr-drawer-quickrow">
              <select class="select-compact compact-control" data-tr-status="${it.id}" aria-label="Status für ${escapeHtml(it.title)}" style="flex:1 1 140px;min-width:0;">
                ${statuses.map((st) => `<option value="${st}" ${st === it.status ? "selected" : ""}>${st}</option>`).join("")}
              </select>
              ${
                it.draft_text || it.notes
                  ? `<button type="button" class="btn-secondary btn-small btn-docx" data-tr-docx="${it.id}" title="Als Word-Dokument herunterladen">Word (.docx)</button>
                     <button type="button" class="btn-secondary btn-small" data-tr-followup="${it.id}" title="Sachstandsanfrage an die Verwaltung erstellen">Sachstand</button>`
                  : ""
              }
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
              <button type="button" class="btn-secondary btn-small" data-tr-open-editor="${it.id}">Im Editor öffnen</button>
              <button type="button" class="btn-secondary btn-small" data-tr-press="${it.id}">Presse</button>
              <button type="button" class="btn-link" data-tr-del="${it.id}" style="color:var(--danger-ink);margin-left:auto;">Löschen</button>
            </div>
            <div style="margin-bottom:10px;padding-bottom:10px;border-bottom:1px solid var(--border);">
              <strong class="ui-subhead" style="display:block;margin-bottom:6px;">Fraktions-Kommentare</strong>
              ${commentsHtml}
              <div style="display:grid;grid-template-columns:1fr;gap:6px;margin-top:6px;">
                <input type="text" list="factionPeopleSuggestions" data-tr-cmt-author="${it.id}" value="${escapeHtml(defaultAuthor)}" class="compact-control" placeholder="Ihr Name …" aria-label="Name für Kommentar" />
                <div class="inline-form">
                  <input type="text" data-tr-cmt-body="${it.id}" class="compact-control" placeholder="Kommentar hinzufügen …" aria-label="Kommentartext" />
                  <button type="button" class="btn-secondary btn-small" data-tr-add-comment="${it.id}">Senden</button>
                </div>
              </div>
            </div>
            <div class="field" style="margin-bottom:8px;">
              <label>Antragstext</label>
              <textarea rows="5" data-tr-draft-input="${it.id}" placeholder="Vollständiger Antragstext …">${escapeHtml(it.draft_text || it.notes || "")}</textarea>
            </div>
            <div class="field" style="margin-bottom:6px;">
              <label>Zuständig</label>
              <input type="text" list="factionPeopleSuggestions" data-tr-owner-input="${it.id}" value="${escapeHtml(it.owner || "")}" placeholder="Zuständige Person …" />
            </div>
            <div class="field" style="margin-bottom:8px;">
              <label>Antwort der Verwaltung</label>
              <textarea rows="2" data-tr-reply-input="${it.id}" placeholder="Verwaltungsantwort notieren …">${escapeHtml(it.admin_reply || "")}</textarea>
            </div>
            <button type="button" class="btn-primary btn-small compact-control" style="width:auto;margin:0;" data-tr-save-details="${it.id}">Änderungen speichern</button>
            ${historyBlock}
          </div>
        </details>
      </article>`;
    };

    const isBoardMode = (window.__trackerViewMode || "board") === "board";
    if (el("trackerFilterBar")) {
      el("trackerFilterBar").classList.toggle("hidden", isBoardMode && !stGroup);
    }
    const useKanban = isBoardMode && !stGroup;
    if (useKanban) {
      const colPrep = filtered.filter((x) => ["Entwurf", "In Abstimmung", "Freigegeben"].includes(x.status));
      const colCouncil = filtered.filter((x) => ["Eingereicht", "Im Ausschuss"].includes(x.status));
      const colDone = filtered.filter((x) => !["Entwurf", "In Abstimmung", "Freigegeben", "Eingereicht", "Im Ausschuss"].includes(x.status));
      const renderCol = (title, stageCls, targetStatus, list, emptyHint) => `
        <section class="tr-kanban-col ${stageCls}" data-kanban-drop-status="${escapeHtml(targetStatus)}">
          <header class="tr-kanban-head">
            <strong>${escapeHtml(title)}</strong>
            <span class="tr-col-count">${list.length}</span>
          </header>
          <div class="tr-kanban-stack">
            ${list.length ? list.map(buildMotionCardHtml).join("") : `<div class="tr-kanban-empty">${escapeHtml(emptyHint)}</div>`}
          </div>
        </section>`;
      el("trackerList").innerHTML = `<div class="tr-kanban-board">
        ${renderCol("In Vorbereitung", "tr-col--prep", "In Abstimmung", colPrep, "Keine offenen Entwürfe — Karte hierher ziehen.")}
        ${renderCol("Im Rat & Ausschuss", "tr-col--council", "Eingereicht", colCouncil, "Karte hierher ziehen, sobald eingereicht.")}
        ${renderCol("Beschlossen & Wiedervorlage", "tr-col--done", "Beschlossen", colDone, "Karte hierher ziehen, sobald beschlossen.")}
      </div>`;
    } else {
      el("trackerList").innerHTML = `<div class="tr-cards-grid">${filtered.map(buildMotionCardHtml).join("")}</div>`;
    }

    el("trackerList").querySelectorAll("[data-drag-tr]").forEach((card) => {
      card.addEventListener("dragstart", (ev) => {
        if (ev.target && ev.target.closest && ev.target.closest("input, textarea, select, button")) {
          ev.preventDefault();
          return;
        }
        card.classList.add("is-dragging");
        ev.dataTransfer.effectAllowed = "move";
        ev.dataTransfer.setData("text/plain", card.getAttribute("data-drag-tr") || "");
      });
      card.addEventListener("dragend", () => card.classList.remove("is-dragging"));
    });

    el("trackerList").querySelectorAll("[data-kanban-drop-status]").forEach((col) => {
      col.addEventListener("dragover", (ev) => {
        ev.preventDefault();
        col.classList.add("is-drop-target");
      });
      col.addEventListener("dragleave", (ev) => {
        if (!col.contains(ev.relatedTarget)) col.classList.remove("is-drop-target");
      });
      col.addEventListener("drop", async (ev) => {
        ev.preventDefault();
        col.classList.remove("is-drop-target");
        const mid = ev.dataTransfer.getData("text/plain");
        const targetStatus = col.getAttribute("data-kanban-drop-status");
        if (!mid || !targetStatus) return;
        const cur = items.find((x) => String(x.id) === String(mid));
        if (cur && cur.status === targetStatus) return;
        await fetch(`/api/tracker/${mid}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: targetStatus }),
        });
        await refreshTrackerList();
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
      });
    });

    el("trackerList").querySelectorAll("[data-tr-open-editor]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.getAttribute("data-tr-open-editor"));
        const it = items.find((x) => Number(x.id) === id);
        if (!it) return;
        const liveDraft = el("trackerList").querySelector(`[data-tr-draft-input="${id}"]`);
        const mdText = (liveDraft ? liveDraft.value.trim() : "") || it.draft_text || `# ${it.motion_type}: ${it.title}\n\n${it.notes || ""}`;
        const tabKey =
          it.motion_type === "Anfrage"
            ? "anfrage"
            : it.motion_type === "Beschlussantrag" || it.motion_type === "Änderungsantrag"
              ? "beschlussantrag"
              : "pruefantrag";
        const city = it.city || el("cityInput").value.trim() || "Kerpen";
        const council = it.council_type || el("councilSelect").value.trim() || "Rat der Stadt";
        const faction = el("factionInput").value.trim() || "Ratsfraktion";
        if (el("topicInput")) el("topicInput").value = it.title || "";
        if (el("contextInput")) el("contextInput").value = it.notes || "";
        state.activeDocTab = tabKey;
        state.editMode = false;
        renderResult({
          meta: {
            city,
            state_code: el("stateSelect").value || "NW",
            council_type: council,
            faction_name: faction,
            topic: it.title,
            engine_used: "Übernommen aus „Unsere Anträge“",
          },
          jurisdiction: {
            level: it.committee || council,
            law: (el("lawBadge") && el("lawBadge").textContent) || "GO",
            warning: "",
            summary: `Laufender Vorgang (${it.status}) zur Weiterbearbeitung geöffnet.`,
          },
          ideas: [{ title: it.title, instrument: it.motion_type || "Antrag", summary: it.notes || "Aus „Unsere Anträge“ übernommen." }],
          documents: {
            pruefantrag: tabKey === "pruefantrag" ? mdText : `# Prüfantrag: ${it.title}\n\n${mdText}`,
            anfrage: tabKey === "anfrage" ? mdText : `# Anfrage: ${it.title}\n\n1. Wie ist der aktuelle Sachstand zu **${it.title}**?\n2. Welche nächsten Schritte plant die Verwaltung?`,
            beschlussantrag: tabKey === "beschlussantrag" ? mdText : `# Beschlussantrag: ${it.title}\n\n${mdText}`,
            oeffentlichkeit: `# 2-Minuten-Rede & Kurzmeldung: ${it.title}\n\nMit unserer Initiative **„${it.title}“** (${it.committee || council}) setzen wir uns für eine konkrete Lösung vor Ort in ${city} ein.`,
          },
          sources: [],
          open_checks: [],
        });
        activateMode("antrag");
      });
    });

    el("trackerList").querySelectorAll("[data-tr-read]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.getAttribute("data-tr-read"));
        const it = items.find((x) => Number(x.id) === id);
        if (!it) return;
        const mdText = it.draft_text || `# ${it.motion_type}: ${it.title}\n\n${it.notes || ""}`;
        state.currentFollowup = {
          markdown: mdText,
          meta: {
            city: it.city || el("cityInput").value.trim() || "Kommune",
            council_type: it.council_type || el("councilSelect").value.trim() || "Rat der Stadt",
            faction_name: el("factionInput").value.trim() || "Ratsfraktion",
            topic: it.title,
          },
        };
        if (el("followupBoxTitle")) el("followupBoxTitle").textContent = `${it.motion_type}: ${it.title}`;
        if (el("followupViewer")) el("followupViewer").innerHTML = markdownToHtml(mdText);
        if (el("followupPreviewBox")) {
          el("followupPreviewBox").classList.remove("hidden");
          el("followupPreviewBox").scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });

    el("trackerList").querySelectorAll("[data-tr-add-comment]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-tr-add-comment");
        const authorInp = el("trackerList").querySelector(`[data-tr-cmt-author="${id}"]`);
        const bodyInp = el("trackerList").querySelector(`[data-tr-cmt-body="${id}"]`);
        const body = bodyInp ? bodyInp.value.trim() : "";
        if (!body) {
          if (bodyInp) bodyInp.focus();
          return;
        }
        withBusyButton(btn, "Sende …", async () => {
          const r = await fetch(`/api/tracker/${id}/comments`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              author_name: authorInp ? authorInp.value.trim() : "",
              body,
            }),
          });
          if (r.ok) await refreshTrackerList();
        });
      });
    });

    el("trackerList").querySelectorAll("[data-tr-del-comment]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const [mid, cid] = (btn.getAttribute("data-tr-del-comment") || "").split(":");
        if (!mid || !cid) return;
        await fetch(`/api/tracker/${mid}/comments/${cid}`, { method: "DELETE" });
        await refreshTrackerList();
      });
    });

    el("trackerList").querySelectorAll("[data-tr-docx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.getAttribute("data-tr-docx"));
        const it = items.find((x) => Number(x.id) === id);
        if (!it) return;
        const liveDraft = el("trackerList").querySelector(`[data-tr-draft-input="${id}"]`);
        const mdText = (liveDraft ? liveDraft.value.trim() : "") || it.draft_text || `# ${it.motion_type}: ${it.title}\n\n${it.notes || ""}`;
        withBusyButton(btn, "Erstelle Word …", async () => {
          await triggerDocxDownload(
            mdText,
            {
              city: it.city || el("cityInput").value.trim() || "Kommune",
              council_type: it.council_type || el("councilSelect").value.trim() || "Rat der Stadt",
              faction_name: el("factionInput").value.trim() || "Ratsfraktion",
              topic: it.title,
            },
            "antrag"
          );
        });
      });
    });

    el("trackerList").querySelectorAll("[data-tr-save-details]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-tr-save-details");
        const draftInp = el("trackerList").querySelector(`[data-tr-draft-input="${id}"]`);
        const ownerInp = el("trackerList").querySelector(`[data-tr-owner-input="${id}"]`);
        const replyInp = el("trackerList").querySelector(`[data-tr-reply-input="${id}"]`);
        withBusyButton(btn, "Speichere …", async () => {
          await fetch(`/api/tracker/${id}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              draft_text: draftInp ? draftInp.value.trim() : undefined,
              owner: ownerInp ? ownerInp.value.trim() : "",
              admin_reply: replyInp ? replyInp.value.trim() : "",
            }),
          });
          await refreshTrackerList();
          if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
        });
      });
    });

    el("trackerList").querySelectorAll("[data-tr-advance]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-tr-advance");
        const nextStatus = btn.getAttribute("data-next-status");
        if (!id || !nextStatus) return;
        withBusyButton(btn, "Verschiebe …", async () => {
          await fetch(`/api/tracker/${id}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: nextStatus }),
          });
          await refreshTrackerList();
          if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
        });
      });
    });

    el("trackerList").querySelectorAll("[data-tr-status]").forEach((sel) => {
      sel.addEventListener("change", async () => {
        const id = sel.getAttribute("data-tr-status");
        await fetch(`/api/tracker/${id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: sel.value }),
        });
        refreshTrackerList();
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
      });
    });

    el("trackerList").querySelectorAll("[data-tr-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!confirm("Diesen Vorgang wirklich aus „Unsere Anträge“ löschen?")) return;
        const id = btn.getAttribute("data-tr-del");
        await fetch(`/api/tracker/${id}`, { method: "DELETE" });
        refreshTrackerList();
      });
    });

    el("trackerList").querySelectorAll("[data-tr-followup]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.getAttribute("data-tr-followup");
        const r2 = await fetch(`/api/tracker/${id}/followup`, { method: "POST" });
        if (r2.ok) {
          const data = await r2.json();
          state.currentFollowup = data;
          if (el("followupBoxTitle")) el("followupBoxTitle").textContent = "Sachstandsanfrage (Wiedervorlage)";
          el("followupPreviewBox").classList.remove("hidden");
          el("followupViewer").innerHTML = markdownToHtml(data.markdown || "");
          el("followupPreviewBox").scrollIntoView({ behavior: "smooth" });
        }
      });
    });

    el("trackerList").querySelectorAll("[data-tr-press]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.getAttribute("data-tr-press"));
        const it = cachedTrackerItems.find((x) => Number(x.id) === id);
        if (!it) return;
        const city = it.city || el("cityInput")?.value.trim() || "unserer Kommune";
        const faction = el("factionInput")?.value.trim() || "Unsere Fraktion";
        const sign = el("profSignatory")?.value.trim() || `Fraktionsvorsitz (${faction})`;
        const committee = it.committee || "Stadtrat";
        const isDone = ["Beschlossen", "Umgesetzt"].includes(it.status);
        const headline = isDone
          ? `Erfolg für ${city}: ${committee} beschließt Initiative „${it.title}“`
          : `Initiative für ${city}: ${faction} beantragt „${it.title}“`;
        const lead = isDone
          ? `Auf Initiative von ${faction} hat der ${committee} den ${it.motion_type} „${it.title}“${it.reference ? ` (${it.reference})` : ""} auf den Weg gebracht.`
          : `${faction} bringt das Thema „${it.title}“ als ${it.motion_type}${it.reference ? ` (${it.reference})` : ""} in den ${committee} ein.`;
        const details = it.admin_reply
          ? `\n\n**Aktueller Stand der Verwaltung:** ${it.admin_reply}`
          : (it.notes ? `\n\n**Worum es geht:** ${it.notes}` : "");
        const md = [
          `# Pressemitteilung: ${headline}`,
          "",
          `**${city}** – ${lead}${details}`,
          "",
          `> „Uns ist wichtig, dass bei diesem Thema endlich spürbar vorangeht — konkret, transparent und im Sinne der Menschen vor Ort.“ — *${sign}*`,
          "",
          "---",
          "",
          "## Kurzfassung für Instagram / Facebook / Website",
          "",
          `${isDone ? "Gute Nachricht" : "Neu eingereicht"} für ${city}: **${it.title}** (${it.status}). ${lead}`,
          it.admin_reply ? `\nStand aus dem Rathaus: ${it.admin_reply}` : "",
          `\n#${city.replace(/[^A-Za-zÄÖÜäöüß0-9]/g, "")} #Kommunalpolitik #${committee.replace(/[^A-Za-zÄÖÜäöüß0-9]/g, "")}`,
        ].join("\n");
        state.currentFollowup = { markdown: md, meta: { city, faction_name: faction, council_type: committee, topic: `Presse – ${it.title}` } };
        if (el("followupBoxTitle")) el("followupBoxTitle").textContent = `Presse & Kurzmeldung (${it.status})`;
        el("followupPreviewBox").classList.remove("hidden");
        el("followupViewer").innerHTML = markdownToHtml(md);
        el("followupPreviewBox").scrollIntoView({ behavior: "smooth" });
      });
    });
  }

  async function refreshTrackerList() {
    const r = await fetch("/api/tracker");
    if (!r.ok) return;
    const d = await r.json();
    cachedTrackerItems = d.items || [];
    renderTrackerItems();
  }

  if (el("trSearchInput")) el("trSearchInput").addEventListener("input", renderTrackerItems);
  if (el("trFilterStatus")) el("trFilterStatus").addEventListener("change", renderTrackerItems);
  if (el("trStatusPills")) {
    el("trStatusPills").querySelectorAll("[data-tr-pill]").forEach((pb) => {
      pb.addEventListener("click", () => {
        if (el("trFilterStatus")) el("trFilterStatus").value = pb.getAttribute("data-tr-pill") || "";
        renderTrackerItems();
      });
    });
  }
  document.querySelectorAll("[data-tr-view]").forEach((vb) => {
    vb.addEventListener("click", () => {
      window.__trackerViewMode = vb.getAttribute("data-tr-view") || "board";
      if (window.__trackerViewMode === "board" && el("trFilterStatus")) {
        el("trFilterStatus").value = "";
      }
      document.querySelectorAll("[data-tr-view]").forEach((b) => b.classList.toggle("active", b === vb));
      renderTrackerItems();
    });
  });

  // Auto-close "Mehr ▾" document menu after clicking a menu item or clicking outside
  document.querySelectorAll(".doc-more-menu .doc-more-item").forEach((item) => {
    item.addEventListener("click", () => {
      const menu = item.closest("details.doc-more-menu");
      if (menu) menu.open = false;
    });
  });
  document.addEventListener("click", (ev) => {
    document.querySelectorAll("details.doc-more-menu[open]").forEach((menu) => {
      if (!menu.contains(ev.target)) menu.open = false;
    });
  });
  if (el("btnCloseFollowupBox")) {
    el("btnCloseFollowupBox").addEventListener("click", () => {
      if (el("followupPreviewBox")) el("followupPreviewBox").classList.add("hidden");
    });
  }

  el("btnAddTrackedMotion").addEventListener("click", () => {
    withBusyButton(el("btnAddTrackedMotion"), "Speichere …", async () => {
      const tMsg = el("trackerStatusMsg");
      const showTMsg = (txt, err = false) => {
        if (!tMsg) return;
        tMsg.textContent = txt;
        tMsg.classList.toggle("error", err);
        tMsg.classList.remove("hidden");
      };
      const title = el("trTitle").value.trim();
      if (!title) {
        showTMsg("Bitte geben Sie zuerst einen Titel für den Antrag oder Vorgang ein.", true);
        el("trTitle").focus();
        return;
      }
      try {
        const r = await fetch("/api/tracker", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city: el("cityInput").value.trim() || "Kommune",
            council_type: el("councilSelect").value.trim() || "Rat der Stadt",
            title,
            motion_type: el("trType").value,
            status: el("trStatus").value,
            reference: el("trRef").value.trim(),
            committee: el("trCommittee").value.trim(),
            session_date: el("trSessionDate").value.trim(),
            followup_date: el("trFollowupDate").value.trim(),
            notes: el("trNotes").value.trim(),
            owner: el("trOwner") ? el("trOwner").value.trim() : "",
          }),
        });
        if (!r.ok) {
          const d = await r.json().catch(() => ({}));
          showTMsg(d.detail || "Vorgang konnte nicht gespeichert werden.", true);
          return;
        }
        el("trTitle").value = "";
        el("trRef").value = "";
        el("trNotes").value = "";
        if (el("trOwner")) el("trOwner").value = "";
        showTMsg("Vorgang in „Unsere Anträge“ gespeichert.");
        refreshTrackerList();
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
      } catch (_) {
        showTMsg("Keine Verbindung zum Dienst. Bitte versuchen Sie es erneut.", true);
      }
    });
  });

  el("btnCopyFollowup").addEventListener("click", async () => {
    if (!state.currentFollowup) return;
    await copyWithFeedback(el("btnCopyFollowup"), state.currentFollowup.markdown || "");
  });

  el("btnDownloadFollowupDocx").addEventListener("click", async () => {
    if (!state.currentFollowup) return;
    await triggerDocxDownload(state.currentFollowup.markdown, state.currentFollowup.meta, "sachstandsanfrage");
  });

  // Shared client-side PDF size guard (prevents browser freeze on huge Base64 payloads)
  function checkPdfFileLimit(file, maxMb = 35) {
    if (!file) return null;
    const sizeMb = file.size / (1024 * 1024);
    if (sizeMb > maxMb) {
      return `Die Datei „${file.name}“ ist ${sizeMb.toFixed(1)} MB groß (Limit: ${maxMb} MB). Tipp: Große Haushaltspläne einfach in 2–3 Kapitel-PDFs aufteilen.`;
    }
    return null;
  }

  // --- Einrichtungs-Leitfaden & Dokumenten-Checkliste (Startansicht) ---
  let pendingChecklistCategory = "haushalt";

  async function refreshDocumentChecklist() {
    const grid = el("docChecklistGrid");
    if (!grid) return;
    const city = el("cityInput") ? el("cityInput").value.trim() : "";
    try {
      const r = await fetch(`/api/library/checklist?city=${encodeURIComponent(city)}`);
      if (!r.ok) return;
      const d = await r.json();
      if (el("checklistProgressText")) {
        el("checklistProgressText").textContent = `${d.completed_count} von ${d.total_count} wichtigen Dokumenttypen vorhanden`;
      }
      if (el("checklistPercent")) el("checklistPercent").textContent = `${d.percent} %`;
      if (el("checklistProgressBar")) el("checklistProgressBar").style.width = `${d.percent}%`;

      grid.innerHTML = (d.items || [])
        .map((it) => {
          const statusBadge = it.done
            ? `<span class="checklist-status done">Vorhanden (${it.doc_count})</span>`
            : `<span class="checklist-status open">${escapeHtml(it.priority)}</span>`;
          const extraBtn =
            it.id === "haushalt"
              ? `<button type="button" class="btn-link" data-jump-mode="haushalt">Im Bereich Haushalt öffnen</button>`
              : "";
          return `<div class="checklist-item ${it.done ? "is-done" : ""}">
            <div class="checklist-head">
              <strong>${escapeHtml(it.title)}</strong>
              ${statusBadge}
            </div>
            <p class="checklist-why">${escapeHtml(it.why)}</p>
            <p class="checklist-example">${escapeHtml(it.example)}</p>
            <div class="checklist-actions">
              <button type="button" class="btn-secondary btn-small" data-checklist-upload="${escapeHtml(it.id)}">
                ${it.done ? "Weiteres PDF hinzufügen" : "PDF hochladen"}
              </button>
              ${extraBtn}
            </div>
          </div>`;
        })
        .join("");

      grid.querySelectorAll("[data-checklist-upload]").forEach((btn) => {
        btn.addEventListener("click", () => {
          pendingChecklistCategory = btn.getAttribute("data-checklist-upload") || "sonstiges";
          if (el("checklistPdfInput")) el("checklistPdfInput").click();
        });
      });

      grid.querySelectorAll("[data-jump-mode]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const m = btn.getAttribute("data-jump-mode");
          if (m && typeof activateMode === "function") activateMode(m);
        });
      });
    } catch (_) {
      // ignore transient errors
    }
  }

  if (el("btnToggleChecklist") && el("docChecklistBody")) {
    const applyHide = (hidden) => {
      el("docChecklistBody").classList.toggle("hidden", hidden);
      el("btnToggleChecklist").textContent = hidden ? "Leitfaden anzeigen" : "Ausblenden";
    };
    applyHide(localStorage.getItem("ratspilot_hide_checklist") === "1");
    el("btnToggleChecklist").addEventListener("click", () => {
      const next = !el("docChecklistBody").classList.contains("hidden");
      localStorage.setItem("ratspilot_hide_checklist", next ? "1" : "0");
      applyHide(next);
    });
  }

  if (el("checklistPdfInput")) {
    el("checklistPdfInput").addEventListener("change", async (e) => {
      const file = e.target.files && e.target.files[0];
      e.target.value = "";
      if (!file) return;
      const msg = el("checklistStatusMsg");
      const showMsg = (txt, err = false) => {
        if (!msg) return;
        msg.textContent = txt;
        msg.classList.toggle("error", err);
        msg.classList.remove("hidden");
      };
      const city = el("cityInput").value.trim() || "Kommune";
      const factionName = el("factionInput") ? (el("factionInput").value.trim() || "Fraktion vor Ort") : "Fraktion vor Ort";
      showMsg(`Lese „${file.name}“ vollständig ein (alle Seiten) …`);
      const b64 = await new Promise((res) => {
        const fr = new FileReader();
        fr.onload = () => res(String(fr.result || ""));
        fr.readAsDataURL(file);
      });
      try {
        const r = await fetch("/api/library/upload-typed-pdf", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city,
            category: pendingChecklistCategory,
            level: "kommune",
            fiscal_year: "2026",
            entity_name: city,
            faction_name: factionName,
            filename: file.name,
            content_base64: b64,
          }),
        });
        const d = await r.json();
        if (!r.ok) throw new Error(d.detail || "Hochladen fehlgeschlagen.");
        showMsg(d.message || `„${file.name}“ gespeichert.`);
        await refreshArchiveStats();
        await refreshDocumentChecklist();
      } catch (err) {
        showMsg(err.message, true);
      }
    });
  }

  // --- Startseite "Übersicht": Fristen, Hinweise, Offenes & Regional-News ---
  let autoBootstrappedHomeRadar = false;

  function renderHomeNewsBriefing(b) {
    const box = el("homeNewsList");
    if (!box) return;
    if (!b || (!(b.news_impulses || []).length && !(b.impulses || []).length)) {
      box.innerHTML = `<div class="home-empty-row"><span class="helper-text" style="margin:0;">Noch keine aktuellen Themen-Impulse für Ihre Kommune ausgewertet.</span><button type="button" class="btn-secondary btn-small" data-home-trigger-radar="1">Impulse laden</button></div>`;
      const trig = box.querySelector("[data-home-trigger-radar]");
      if (trig && el("btnHomeRefreshNews")) {
        trig.addEventListener("click", () => el("btnHomeRefreshNews").click());
      }
      return;
    }
    const rows = [];
    const newsItems = (b.news_impulses || []).slice(0, 2);
    newsItems.forEach((ni, idx) => {
      const sm = ni.suggested_measure;
      const instr = sm && sm.instrument ? sm.instrument : "Antrag";
      const btnLbl = instr.toLowerCase().includes("anfrage") ? "Anfrage entwerfen" : `${instr} entwerfen`;
      const libHit = (ni.library_hits || [])[0];
      const metaBits = [
        escapeHtml(ni.source || "Lokalpresse"),
        libHit && libHit.title ? escapeHtml(libHit.title) : (ni.committee ? escapeHtml(ni.committee) : ""),
      ].filter(Boolean);
      const titleHtml = ni.url
        ? `<a href="${escapeHtml(ni.url)}" target="_blank" rel="noopener noreferrer" class="home-radar-link">${escapeHtml(ni.headline)}</a>`
        : escapeHtml(ni.headline);

      rows.push(
        `<div class="home-radar-row">
          <div class="home-radar-copy">
            <strong class="home-radar-title">${titleHtml}</strong>
            <div class="home-radar-meta">${metaBits.join(" · ")}</div>
          </div>
          <button type="button" class="btn-secondary btn-small home-radar-cta" data-home-news-open="${idx}">${escapeHtml(btnLbl)}</button>
        </div>`
      );
    });
    if (!newsItems.length && (b.impulses || []).length) {
      (b.impulses || []).slice(0, 2).forEach((imp, idx) => {
        const sm = imp.suggested_measure;
        const instr = sm && sm.instrument ? sm.instrument : "Antrag";
        const btnLbl = instr.toLowerCase().includes("anfrage") ? "Anfrage entwerfen" : `${instr} entwerfen`;
        const bHit = (imp.budget_hits || [])[0];
        const metaBits = [
          imp.committee ? escapeHtml(imp.committee) : "Kommunaler Schwerpunkt",
          bHit && bHit.title ? escapeHtml(bHit.title) : (sm && sm.summary ? escapeHtml(sm.summary) : ""),
        ].filter(Boolean);
        rows.push(
          `<div class="home-radar-row">
            <div class="home-radar-copy">
              <strong class="home-radar-title">${escapeHtml(sm ? sm.title : imp.topic)}</strong>
              <div class="home-radar-meta">${metaBits.join(" · ")}</div>
            </div>
            <button type="button" class="btn-secondary btn-small home-radar-cta" data-home-imp-open="${idx}">${escapeHtml(btnLbl)}</button>
          </div>`
        );
      });
    }
    box.innerHTML = rows.join("");
    box.querySelectorAll("[data-home-news-open]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ni = newsItems[Number(btn.getAttribute("data-home-news-open"))];
        if (!ni) return;
        const sm = ni.suggested_measure;
        el("topicInput").value = (sm && sm.title) ? sm.title : ni.headline;
        if (ni.summary) el("contextInput").value = `${ni.summary} (Quelle: ${ni.source || "Lokalpresse"})`;
        state.attachedSources.push({
          source_type: "url",
          title: ni.headline,
          publisher: ni.source || "Lokalpresse",
          url: ni.url || "",
          date: ni.published_at || new Date().toISOString().slice(0, 10),
          page_count: 1,
          pages: [{ page: 1, text: `${ni.headline}. ${ni.summary || ""}` }],
          excerpt: ni.summary || ni.headline,
        });
        renderAttachedSources();
        if (sm && sm.instrument && sm.instrument.toLowerCase().includes("anfrage")) {
          state.activeDocTab = "anfrage";
        }
        saveDraftAutosaveNow();
        activateMode("antrag");
        el("topicInput").focus();
      });
    });
    box.querySelectorAll("[data-home-imp-open]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const imp = (b.impulses || [])[Number(btn.getAttribute("data-home-imp-open"))];
        if (!imp) return;
        const sm = imp.suggested_measure;
        el("topicInput").value = sm ? sm.title : imp.topic;
        if (sm && sm.summary) el("contextInput").value = sm.summary;
        saveDraftAutosaveNow();
        activateMode("antrag");
        el("topicInput").focus();
      });
    });
  }

  if (el("btnHomeRefreshNews")) {
    el("btnHomeRefreshNews").addEventListener("click", () => {
      withBusyButton(el("btnHomeRefreshNews"), "Lade Nachrichten …", async () => {
        const stBox = el("homeNewsStatus");
        try {
          const r = await fetch("/api/radar/run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              city: el("cityInput").value.trim(),
              topics: [],
              sync_live: false,
              include_news: true,
              custom_rss_url: el("radarCustomRssUrl") ? el("radarCustomRssUrl").value.trim() : "",
            }),
          });
          const d = await r.json();
          if (!r.ok) throw new Error(d.detail || "Nachrichten konnten nicht geladen werden.");
          renderHomeNewsBriefing(d);
          if (stBox) {
            stBox.textContent = `Aktualisiert: ${(d.news_impulses || []).length} regionale Meldung(en) & ${(d.impulses || []).length} Themen-Impulse.`;
            stBox.classList.remove("error", "hidden");
          }
        } catch (err) {
          if (stBox) {
            stBox.textContent = err.message;
            stBox.classList.add("error");
            stBox.classList.remove("hidden");
          }
        }
      });
    });
  }

  async function refreshWeeklyOverview() {
    const card = el("weeklyOverviewCard");
    const body = el("weeklyOverviewBody");
    if (!card || !body) return;
    try {
      const r = await fetch("/api/overview/week");
      if (!r.ok) return;
      const d = await r.json();
      const ps = d.profile_summary || {};
      const cnts = d.counts || {};
      if (el("homeFactionHeading") && ps.faction_name) {
        el("homeFactionHeading").textContent = ps.faction_name;
      }
      if (el("homeCityBadge") && ps.city) {
        el("homeCityBadge").textContent = `${ps.city} · ${ps.council_type || "Rat"}`;
      }
      if (el("homeKpiSessions")) el("homeKpiSessions").textContent = String(cnts.sessions || 0);
      if (el("homeKpiDeadlines")) el("homeKpiDeadlines").textContent = String(cnts.deadlines || 0);
      if (el("homeKpiDrafts")) el("homeKpiDrafts").textContent = String(cnts.open_drafts || 0);
      if (el("homeKpiTasks")) el("homeKpiTasks").textContent = String(cnts.open_tasks || 0);

      if (el("homeHintsList") && el("homeHintsSection")) {
        // Deduplicate: deadline/expired/due_motion items are already shown inside weeklyOverviewCard right above
        const rawHints = d.hints || [];
        const hints = rawHints.filter((h) => {
          if (h.kind && ["deadline", "expired_deadline", "due_motion"].includes(h.kind)) return false;
          const t = String(h.text || "");
          if (/Antragsfrist|Wiedervorlage-Datum/.test(t) && d.has_items) return false;
          return true;
        });
        el("homeHintsSection").classList.toggle("hidden", !hints.length);
        el("homeHintsList").innerHTML = hints
          .map(
            (h) => `<div class="hint-item ${h.level === "danger" ? "is-danger" : h.level === "warn" ? "is-warn" : ""}">
              <span>${escapeHtml(h.text)}</span>
              ${
                h.target_mode
                  ? `<button type="button" class="btn-secondary btn-small" data-hint-jump="${escapeHtml(h.target_mode)}">${escapeHtml(h.action_label || "Öffnen")}</button>`
                  : ""
              }
            </div>`
          )
          .join("");
        el("homeHintsList").querySelectorAll("[data-hint-jump]").forEach((jbtn) => {
          jbtn.addEventListener("click", () => activateMode(jbtn.getAttribute("data-hint-jump")));
        });
      }

      if (d.latest_briefing) {
        renderHomeNewsBriefing(d.latest_briefing);
      } else if (!autoBootstrappedHomeRadar) {
        autoBootstrappedHomeRadar = true;
        fetch("/api/radar/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city: ps.city || el("cityInput")?.value?.trim() || "Kerpen",
            topics: [],
            sync_live: false,
            include_news: true,
          }),
        })
          .then((rr) => (rr.ok ? rr.json() : null))
          .then((bd) => {
            if (bd) renderHomeNewsBriefing(bd);
          })
          .catch(() => {});
      }

      const mattersBox = el("homeOpenMattersBody");
      card.classList.remove("hidden");
      if (!d.has_items) {
        body.innerHTML = `<div class="home-empty-row">
          <span class="helper-text" style="margin:0;">Noch keine Sitzungen eingetragen.</span>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" class="btn-secondary btn-small" data-week-seed-demo="1">Muster-Fraktion laden</button>
            <button type="button" class="btn-secondary btn-small" data-week-jump="kalender">Erste Sitzung anlegen</button>
          </div>
        </div>`;
        if (mattersBox) {
          mattersBox.innerHTML = `<div class="helper-text" style="margin:0;padding:16px 20px;">Keine offenen Wiedervorlagen oder Entwürfe.</div>`;
        }
        body.querySelectorAll("[data-week-jump]").forEach((jb) => {
          jb.addEventListener("click", () => activateMode(jb.getAttribute("data-week-jump")));
        });
        const seedBtn = body.querySelector("[data-week-seed-demo]");
        if (seedBtn) {
          seedBtn.addEventListener("click", () => {
            withBusyButton(seedBtn, "Lade Muster-Fraktion …", async () => {
              await fetch("/api/demo/seed-showcase", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ force: true }),
              });
              await refreshWeeklyOverview();
              if (typeof refreshCalendarView === "function") refreshCalendarView();
              if (typeof refreshTrackerList === "function") refreshTrackerList();
              if (typeof refreshContacts === "function") refreshContacts();
              if (typeof refreshHomeTasks === "function") refreshHomeTasks();
            });
          });
        }
        return;
      }

      const MONTHS_SHORT_DE = ["Jan.", "Feb.", "Mär.", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sep.", "Okt.", "Nov.", "Dez."];
      const upcoming = d.upcoming_sessions || [];
      if (upcoming.length) {
        const sessRows = upcoming
          .map((s) => {
            const topCount = (s.agenda_items || []).length;
            const motCount = (s.attached_motions || []).length;
            const isoParts = String(s.session_date || "").split("-");
            const dayNum = isoParts.length === 3 ? String(Number(isoParts[2])) : "";
            const monLbl = isoParts.length === 3 ? (MONTHS_SHORT_DE[Number(isoParts[1]) - 1] || "") : "";
            const dateStr = dayNum ? `${dayNum}. ${monLbl}` : formatDateDe(s.session_date);

            let dlInline = "";
            let expiredLink = "";
            if (s.deadline_state === "ueberfaellig") {
              dlInline = `<span class="week-dl-text week-dl-text--expired">Antragsfrist abgelaufen (${escapeHtml(formatDateDe(s.deadline_date))})</span>`;
              expiredLink = ` <button type="button" class="btn-link expired-anfrage-link" data-expired-anfrage="${escapeHtml(s.title)}">Anfrage stellen</button>`;
            } else if (typeof s.days_until_deadline === "number" && s.days_until_deadline >= 0 && s.days_until_deadline <= 7) {
              const dTxt = s.days_until_deadline === 0 ? "Antragsfrist endet heute" : s.days_until_deadline === 1 ? "Antragsfrist: noch 1 Tag" : `Antragsfrist: noch ${s.days_until_deadline} Tage`;
              dlInline = `<span class="week-dl-text week-dl-text--soon">${escapeHtml(dTxt)}</span>`;
            } else if (s.deadline_date) {
              dlInline = `<span>Antragsfrist bis ${escapeHtml(formatDateDe(s.deadline_date))}</span>`;
            }

            const metaBits = [];
            if (s.start_time) metaBits.push(`${escapeHtml(s.start_time)} Uhr`);
            if (topCount) metaBits.push(`${topCount} ${topCount === 1 ? "TOP" : "TOPs"}`);
            if (motCount > 0) metaBits.push(`${motCount} ${motCount === 1 ? "eigener Antrag" : "eigene Anträge"}`);
            if (dlInline) metaBits.push(dlInline);
            const locTitle = s.location ? ` title="${escapeHtml(s.location)}"` : "";

            const btnLbl = topCount ? `Spickzettel (${topCount})` : "Spickzettel";
            return `<div class="home-session-row"${locTitle}>
              <div class="home-session-date">${escapeHtml(dateStr)}</div>
              <div class="home-session-main">
                <div class="home-session-top">
                  <strong class="home-session-title">${escapeHtml(s.title)}</strong>
                  ${expiredLink}
                </div>
                <div class="home-session-meta">${metaBits.join(" · ")}</div>
              </div>
              <button type="button" class="btn-secondary btn-small home-spick-btn" data-week-ratssaal="${s.id}">${escapeHtml(btnLbl)}</button>
            </div>`;
          })
          .join("");
        body.innerHTML = sessRows;
      } else {
        body.innerHTML = `<div class="home-empty-row"><span class="helper-text" style="margin:0;">Keine kommenden Sitzungen eingetragen.</span><button type="button" class="btn-secondary btn-small" data-week-jump="kalender">Sitzung anlegen</button></div>`;
      }

      const matterRows = [];
      (d.due_motions || []).forEach((m) => {
        matterRows.push(`<div class="home-matter-row">
          <div class="home-matter-copy">
            <strong class="home-matter-title">${escapeHtml(m.title)}</strong>
            <div class="home-matter-meta"><span class="week-dl-text--soon">Wiedervorlage fällig seit ${escapeHtml(formatDateDe(m.followup_date))}</span>${m.owner ? ` · ${escapeHtml(m.owner)}` : ""}</div>
          </div>
          <button type="button" class="home-quiet-link" data-week-jump="tracker">Prüfen</button>
        </div>`);
      });
      (d.open_drafts || []).forEach((m) => {
        matterRows.push(`<div class="home-matter-row">
          <div class="home-matter-copy">
            <strong class="home-matter-title">${escapeHtml(m.title)}</strong>
            <div class="home-matter-meta">${escapeHtml(m.status)}${m.owner ? ` · ${escapeHtml(m.owner)}` : ""}</div>
          </div>
          <button type="button" class="home-quiet-link" data-week-jump="tracker">Öffnen</button>
        </div>`);
      });

      if (mattersBox) {
        mattersBox.innerHTML = matterRows.length
          ? matterRows.join("")
          : `<div class="helper-text" style="margin:0;padding:16px 20px;">Keine offenen Wiedervorlagen oder Entwürfe.</div>`;
        mattersBox.querySelectorAll("[data-week-jump]").forEach((jb) => {
          jb.addEventListener("click", () => activateMode(jb.getAttribute("data-week-jump")));
        });
      }
      body.querySelectorAll("[data-week-ratssaal]").forEach((rsBtn) => {
        rsBtn.addEventListener("click", () => {
          const sid = Number(rsBtn.getAttribute("data-week-ratssaal"));
          const sess = (d.upcoming_sessions || []).find((x) => Number(x.id) === sid);
          if (sess && typeof openRatssaalModal === "function") openRatssaalModal(sess);
        });
      });
      body.querySelectorAll("[data-week-jump]").forEach((jb) => {
        jb.addEventListener("click", () => activateMode(jb.getAttribute("data-week-jump")));
      });
      body.querySelectorAll("[data-expired-anfrage]").forEach((ab) => {
        ab.addEventListener("click", () => {
          const committee = ab.getAttribute("data-expired-anfrage") || "";
          state.activeDocTab = "anfrage";
          activateMode("antrag");
          if (el("topicInput")) {
            if (!el("topicInput").value.trim() && committee) {
              el("topicInput").placeholder = `Anfrage für ${committee} eingeben (auch nach Ablauf der Antragsfrist möglich) …`;
            }
            el("topicInput").focus();
          }
        });
      });
      card.classList.remove("hidden");
    } catch (_) {
      // ignore transient error
    }
  }

  if (el("btnWeekToCal")) el("btnWeekToCal").addEventListener("click", () => activateMode("kalender"));
  if (el("btnWeekToTracker")) el("btnWeekToTracker").addEventListener("click", () => activateMode("tracker"));
  refreshWeeklyOverview();

  refreshDocumentChecklist();

  // --- Mode 6: Fraktionsprofil & Fristenrechner ---
  function updateDeadlineCalc() {
    const val = el("calcSessionDate").value;
    const days = parseInt(el("profDeadlineDays").value || "14", 10) || 14;
    if (!val) return;
    const dtObj = new Date(`${val}T12:00:00`);
    dtObj.setDate(dtObj.getDate() - days);
    const formatted = dtObj.toLocaleDateString("de-DE", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric" });
    el("calcDeadlineResult").textContent = `Spätestens am ${formatted} (${days} Tage vor der Sitzung)`;
  }

  el("btnAddSchwerpunkt").addEventListener("click", () => addSchwerpunktRow());
  el("calcSessionDate").addEventListener("change", updateDeadlineCalc);
  el("profDeadlineDays").addEventListener("input", updateDeadlineCalc);

  if (el("manifestoPdfInput")) {
    el("manifestoPdfInput").addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const box = el("profStatusMsg");
      if (el("manifestoPdfLabel")) el("manifestoPdfLabel").textContent = `Lade „${file.name}“ in die Unterlagen …`;
      const reader = new FileReader();
      reader.onload = async () => {
        try {
          const r = await fetch("/api/profile/manifesto-pdf", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              city: el("profCity").value.trim() || el("cityInput").value.trim() || "Kerpen",
              faction_name: el("profFaction").value.trim() || el("factionInput").value.trim() || "Fraktion",
              filename: file.name,
              content_base64: String(reader.result || ""),
            }),
          });
          const d = await r.json();
          if (!r.ok) throw new Error(d.detail || "Wahlprogramm konnte nicht eingelesen werden.");
          if (el("manifestoPdfLabel")) el("manifestoPdfLabel").textContent = `Wahlprogramm gespeichert: ${file.name} (${d.indexed_pages} Seiten)`;
          box.textContent = d.message;
          box.classList.remove("error", "hidden");
          await refreshArchiveStats();
          if (typeof refreshDocumentChecklist === "function") await refreshDocumentChecklist();
        } catch (err) {
          box.textContent = err.message;
          box.classList.add("error");
          box.classList.remove("hidden");
        }
      };
      reader.readAsDataURL(file);
      e.target.value = "";
    });
  }

  el("btnSaveProfile").addEventListener("click", () => {
    withBusyButton(el("btnSaveProfile"), "Speichere Profil …", async () => {
      const payload = {
        city: el("profCity").value.trim() || "Kerpen",
        state_code: el("profState").value,
        council_type: el("profCouncil").value.trim() || "Rat der Stadt",
        faction_name: el("profFaction").value.trim() || "Ratsfraktion vor Ort",
        letterhead_address: el("profAddress").value.trim(),
        signatory_name: el("profSignatory").value.trim(),
        motion_deadline_days: parseInt(el("profDeadlineDays").value || "14", 10) || 14,
        manifesto_notes: el("profManifesto").value.trim(),
        extended: collectExtended(),
        seed_base_sources: el("profSeedBaseSources") ? el("profSeedBaseSources").checked : true,
      };
      const box = el("profStatusMsg");
      try {
        const r = await fetch("/api/profile", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        if (r.ok) {
          state.profile = await r.json();
          fillExtendedForm(state.profile.extended);
          updateCompleteness(state.profile.completeness);
          if (state.profile.starter_pack) renderStarterPack(state.profile.starter_pack);
          el("cityInput").value = state.profile.city;
          el("stateSelect").value = state.profile.state_code;
          el("councilSelect").value = state.profile.council_type;
          el("factionInput").value = state.profile.faction_name;
          updateStateLawBadge(true);
          updateProfileLetterheadPreview();
  if (el("quickSetupDetails")) {
    const isSetupDone =
      localStorage.getItem("ratundtat_setup_done") === "1" ||
      !!(state.profile && (state.profile.letterhead_address || state.profile.signatory_name));
    if (isSetupDone) {
      el("quickSetupDetails").removeAttribute("open");
      if (el("quickSetupSummaryLabel") && state.profile) {
        el("quickSetupSummaryLabel").textContent = `Eingerichtet für ${state.profile.city || "Kommune"} · ${
          state.profile.council_type || "Rat"
        } (ändern / PDFs nachladen)`;
      }
    }
  }
          await refreshArchiveStats();
          if (typeof refreshDocumentChecklist === "function") await refreshDocumentChecklist();
          const seeded = state.profile.base_sources_seeded || 0;
          box.textContent = seeded
            ? `Fraktionsprofil gespeichert · ${seeded} Basisquellen & Regionalzeitungen in den Unterlagen hinterlegt.`
            : "Fraktionsprofil gespeichert und für alle Briefköpfe (.docx) aktiviert.";
          box.classList.remove("error", "hidden");
        } else {
          box.textContent = "Profil konnte nicht gespeichert werden.";
          box.classList.add("error");
          box.classList.remove("hidden");
        }
      } catch (_) {
        box.textContent = "Keine Verbindung zum Dienst.";
        box.classList.add("error");
        box.classList.remove("hidden");
      }
    });
  });

  // SessionNet / ALLRIS / SD.NET HTML RIS sync
  el("btnSyncRisHtml").addEventListener("click", async () => {
    const city = el("cityInput").value.trim();
    const url = el("risHtmlUrlInput").value.trim();
    if (!url) return;
    showSourceStatus(`Lese öffentliche Vorlagenliste (${url}) aus …`);
    try {
      const r = await fetch("/api/archive/sync-ris-html", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ city, url }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Abruf aus dem Ratsportal fehlgeschlagen.");
      showSourceStatus(d.message);
      el("risHtmlUrlInput").value = "";
      await refreshArchiveStats();
    } catch (err) {
      showSourceStatus(err.message, true);
    }
  });

  // Einreichungs-Wächter: Warnt bei offenen [OFFEN]-Stellen & bereinigt interne [Q1]-Klammern für das Ratsbüro
  let pendingSubGuardAction = null;
  function closeSubmissionGuard() {
    if (el("submissionGuardOverlay")) el("submissionGuardOverlay").classList.add("hidden");
    pendingSubGuardAction = null;
  }
  if (el("btnCloseSubGuard")) el("btnCloseSubGuard").addEventListener("click", closeSubmissionGuard);
  if (el("submissionGuardOverlay")) {
    el("submissionGuardOverlay").addEventListener("click", (ev) => {
      if (ev.target === el("submissionGuardOverlay")) closeSubmissionGuard();
    });
  }
  if (el("btnSubGuardEditNow")) {
    el("btnSubGuardEditNow").addEventListener("click", () => {
      closeSubmissionGuard();
      if (state.currentResult) {
        state.editMode = true;
        renderActiveDocument();
        const firstOpen = el("docViewer")?.querySelector(".doc-open-pill");
        if (firstOpen) firstOpen.scrollIntoView({ behavior: "smooth", block: "center" });
        el("docViewer")?.focus();
      }
    });
  }
  if (el("btnSubGuardProceed")) {
    el("btnSubGuardProceed").addEventListener("click", async () => {
      const fn = pendingSubGuardAction;
      closeSubmissionGuard();
      if (typeof fn === "function") await fn();
    });
  }

  function runWithSubmissionGuard(rawMd, sources, onProceedClean) {
    const matches = String(rawMd || "").match(/\[OFFEN(?::[^\]]*)?\]/g) || [];
    const cleanText = formatCleanOfficialSubmission(rawMd, sources);
    if (!matches.length || !el("submissionGuardOverlay")) {
      return onProceedClean(cleanText);
    }
    if (el("subGuardBody")) {
      el("subGuardBody").textContent =
        matches.length === 1
          ? "In Ihrem Entwurf ist noch 1 Stelle als [OFFEN] markiert. Vor dem Versand ans Ratsbüro sollten Sie diese kurz prüfen oder ergänzen:"
          : `In Ihrem Entwurf sind noch ${matches.length} Stellen als [OFFEN] markiert. Vor dem Versand ans Ratsbüro sollten Sie diese kurz prüfen oder ergänzen:`;
    }
    if (el("subGuardList")) {
      el("subGuardList").innerHTML = matches
        .slice(0, 5)
        .map((m) => `<div class="audit-source-card" style="padding:8px 10px;"><span class="open-pill doc-open-pill">${escapeHtml(m)}</span></div>`)
        .join("");
    }
    pendingSubGuardAction = () => onProceedClean(cleanText);
    el("submissionGuardOverlay").classList.remove("hidden");
  }

  // Word (.docx) Export for main dossier
  el("btnDownloadDocx").addEventListener("click", () => {
    if (!state.currentResult) return;
    if (state.editMode) syncInlineViewerToState();
    const rawTxt = state.currentResult.documents[state.activeDocTab] || "";
    runWithSubmissionGuard(rawTxt, state.currentResult.sources, (cleanTxt) =>
      withBusyButton(el("btnDownloadDocx"), "Erstelle Word …", async () => {
        try {
          await triggerDocxDownload(cleanTxt, state.currentResult.meta, state.activeDocTab);
        } catch (err) {
          showGenerateStatus(err.message || "Word-Dokument konnte nicht erstellt werden.", true);
        }
      })
    );
  });

  // Mode 2: Verwaltungsvorlage prüfen
  el("vorlagePdfInput").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const sizeErr = checkPdfFileLimit(file, 35);
    if (sizeErr) {
      el("vorlageStatusMsg").textContent = sizeErr;
      el("vorlageStatusMsg").classList.add("error");
      el("vorlageStatusMsg").classList.remove("hidden");
      e.target.value = "";
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      state.vorlagePdfBase64 = String(reader.result || "");
      state.vorlagePdfFilename = file.name;
      el("vorlagePdfLabel").textContent = `Geladen: ${file.name}`;
    };
    reader.readAsDataURL(file);
  });

  el("btnAnalyzeVorlage").addEventListener("click", async () => {
    const statusBox = el("vorlageStatusMsg");
    statusBox.classList.add("hidden");
    const btn = el("btnAnalyzeVorlage");
    const oldTxt = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Prüfe Kosten, Fristen & Risiken …";
    try {
      const r = await fetch("/api/vorlage/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: el("cityInput").value.trim(),
          state_code: el("stateSelect").value,
          council_type: el("councilSelect").value.trim(),
          faction_name: el("factionInput").value.trim() || "Fraktion vor Ort",
          title: el("vorlageTitleInput").value.trim(),
          reference: el("vorlageRefInput").value.trim(),
          filename: state.vorlagePdfFilename,
          pdf_base64: state.vorlagePdfBase64,
          raw_text: el("vorlageTextInput").value.trim(),
          is_non_public: el("vorlageIsNonPublic") ? el("vorlageIsNonPublic").checked : false,
          use_profile: el("useProfileCheckbox").checked,
        }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Vorlagenprüfung fehlgeschlagen.");
      state.currentVorlageResult = d;
      el("vorlageEmpty").classList.add("hidden");
      el("vorlageResult").classList.remove("hidden");

      const m = d.meta || {};
      const engStr = String(m.engine_used || "");
      const isNoProtected = /NÖ-Schutz/i.test(engStr) || (m.non_public_markers && m.non_public_markers.length > 0);
      const isLocalOnly = !engStr || /Lokal/i.test(engStr);
      const originBanner = isNoProtected
        ? `<div class="pii-notice" style="margin:8px 0 0;border-color:var(--danger-border);background:var(--danger-bg);color:var(--danger-ink);"><strong>NÖ-Schutz aktiv:</strong> Nichtöffentliche Unterlage erkannt (§ 30 GO) — Weitergabe an externe Cloud-KI ist technisch gesperrt.</div>`
        : isLocalOnly
        ? `<div class="helper-text" style="margin:8px 0 0;"><strong>Datenverarbeitung:</strong> Nur lokal ausgewertet — keine Daten an externe Cloud-KI gesendet.</div>`
        : `<div class="helper-text" style="margin:8px 0 0;"><strong>Datenverarbeitung:</strong> ${escapeHtml(engStr)}</div>`;
      const cleanAccounts = (m.accounts_found || [])
        .map((a) => String(a || "").replace(/^produktkonto\s*:?\s*/i, "").trim())
        .filter(Boolean);
      const vorlageMetaBits = [
        `${m.page_count || 1} ${(m.page_count || 1) === 1 ? "Seite" : "Seiten"} geprüft`,
        escapeHtml(m.law_short || "GO"),
        `${(d.risk_flags || []).length} ${(d.risk_flags || []).length === 1 ? "Prüfpunkt" : "Prüfpunkte"}`,
        cleanAccounts.length ? `Konto: ${escapeHtml(cleanAccounts.join(", "))}` : "",
      ].filter(Boolean);
      el("vorlageHeaderCard").innerHTML = `
        <h3>${escapeHtml(m.title)} (${escapeHtml(m.city)})</h3>
        <div class="inline-muted-meta" style="margin-top:4px;">${vorlageMetaBits.join(" · ")}</div>${originBanner}`;

      if (el("vorlageKpiStrip")) {
        const allAmounts = (d.financial_findings || []).flatMap((f) => f.amounts || []);
        const topAmount = allAmounts[0] || "Keine Zahl genannt";
        const riskCnt = (d.risk_flags || []).length;
        const riskCls = riskCnt > 0 ? "vorlage-kpi--amber" : "vorlage-kpi--sage";
        const noCls = isNoProtected ? "vorlage-kpi--danger" : "vorlage-kpi--sage";
        el("vorlageKpiStrip").innerHTML = `
          <div class="vorlage-kpi-tile vorlage-kpi--navy">
            <span class="vorlage-kpi-lbl">Finanzen / Betrag</span>
            <strong class="vorlage-kpi-val">${escapeHtml(topAmount)}</strong>
          </div>
          <div class="vorlage-kpi-tile ${riskCls}">
            <span class="vorlage-kpi-lbl">Kritische Punkte</span>
            <strong class="vorlage-kpi-val">${riskCnt ? `${riskCnt} ${riskCnt === 1 ? "Hinweis" : "Hinweise"}` : "Unauffällig"}</strong>
          </div>
          <div class="vorlage-kpi-tile ${noCls}">
            <span class="vorlage-kpi-lbl">Vertraulichkeit</span>
            <strong class="vorlage-kpi-val">${isNoProtected ? "NÖ (§ 30 GO)" : "Öffentlich"}</strong>
          </div>`;
      }

      el("vorlageRisks").innerHTML = (d.risk_flags || []).length
        ? d.risk_flags
            .map(
              (rf) => `<div class="audit-source-card">
                <div class="audit-source-head">
                  <strong>${escapeHtml(rf.title)}</strong>
                  <span class="open-pill">Priorität: ${escapeHtml(rf.severity)}</span>
                </div>
                <div class="helper-text" style="margin:0;color:var(--ink);">${escapeHtml(rf.detail)}</div>
              </div>`
            )
            .join("")
        : `<div class="pii-notice">Keine auffälligen formalen Risiko-Signale erkannt.</div>`;

      const finItems = [
        ...(d.financial_findings || []).map(
          (f) => `<div class="audit-source-card">
            <span class="cite-pill">[S. ${f.page}]</span> <strong>Finanzen:</strong> ${(f.amounts || []).join(" · ")}
            <div class="audit-quote">${escapeHtml(f.quote)}</div>
          </div>`
        ),
        ...(d.deadline_findings || []).map(
          (dl) => `<div class="audit-source-card">
            <span class="cite-pill">[S. ${dl.page}]</span> <strong>Frist/Termin:</strong> ${(dl.dates || []).join(" · ")}
            <div class="audit-quote">${escapeHtml(dl.quote)}</div>
          </div>`
        ),
      ];
      el("vorlageFinances").innerHTML = finItems.join("") || `<div class="helper-text">Keine expliziten Beträge oder Termine im Text erkannt.</div>`;
      const pf = d.profile_findings || { schwerpunkte: [], red_lines: [] };
      const pfItems = [
        ...(pf.red_lines || []).map(
          (x) => `<div class="audit-source-card"><span class="open-pill">Rote Linie</span> <strong>${escapeHtml(x.line)}</strong> <span class="cite-pill">[S. ${x.page}]</span>
            <div class="audit-quote">${escapeHtml(x.quote)}</div></div>`
        ),
        ...(pf.schwerpunkte || []).map(
          (x) => `<div class="audit-source-card"><span class="cite-pill">Schwerpunkt</span> <strong>${escapeHtml(x.topic)}</strong> <span class="cite-pill">[S. ${x.page}]</span>
            <div class="helper-text" style="margin:4px 0;color:var(--ink-secondary);">Position der Fraktion: ${escapeHtml(x.position || "keine hinterlegt")}</div>
            <div class="audit-quote">${escapeHtml(x.quote)}</div></div>`
        ),
      ];
      el("vorlageProfileList").innerHTML = pfItems.join("");
      el("vorlageProfileBlock").classList.toggle("hidden", !pfItems.length);

      const cmpItems = [
        ...(d.budget_comparison || []).map(
          (b) => `<div class="audit-source-card">
            <div class="audit-source-head">
              <div><span class="open-pill">Haushalt</span> <strong>${escapeHtml(b.title)}</strong></div>
              <span class="badge-subtle">${escapeHtml(formatDateDe(b.date || b.level || ""))}</span>
            </div>
            ${
              (b.accounts || []).length || (b.amounts || []).length
                ? `<div class="helper-text" style="margin:3px 0;color:var(--ink-secondary);"><strong>Konten:</strong> ${escapeHtml((b.accounts || []).join(", ") || "–")} · <strong>Beträge:</strong> ${escapeHtml((b.amounts || []).join(" · ") || "–")}</div>`
                : ""
            }
            <div class="audit-quote">${escapeHtml(b.excerpt || "")}</div>
          </div>`
        ),
        ...(d.related_motions || []).map(
          (rm) => `<div class="audit-source-card">
            <div class="audit-source-head">
              <div><span class="cite-pill">Eigener Antrag</span> <strong>${escapeHtml(rm.title)}</strong></div>
              <span class="badge-subtle">${escapeHtml(rm.status)}${rm.owner ? ` · ${escapeHtml(rm.owner)}` : ""}</span>
            </div>
            ${rm.admin_reply ? `<div class="audit-quote"><strong>Antwort der Verwaltung:</strong> ${escapeHtml(rm.admin_reply)}</div>` : ""}
          </div>`
        ),
        ...(d.related_archive || []).map(
          (ar) => `<div class="audit-source-card">
            <div class="audit-source-head">
              <div><span class="badge-subtle">Früherer Beschluss / Unterlage</span> <strong>${escapeHtml(ar.title)}</strong></div>
              <span class="badge-subtle">${escapeHtml(formatDateDe(ar.date || ""))}</span>
            </div>
            <div class="audit-quote">${escapeHtml((ar.excerpt || "").slice(0, 280))}</div>
          </div>`
        ),
      ];
      if (el("vorlageCompareList")) {
        el("vorlageCompareList").innerHTML =
          cmpItems.join("") ||
          `<div class="helper-text">Noch keine passenden Haushaltsstellen, früheren Beschlüsse oder eigenen Anträge in den Unterlagen gefunden. Hinterlegen Sie Ihren Haushaltsplan unter „Unterlagen“, um den Abgleich automatisch zu füllen.</div>`;
      }
      if (typeof refreshDraftSessionSelect === "function") refreshDraftSessionSelect();
      if (el("btnVorlageJumpTracker")) el("btnVorlageJumpTracker").classList.add("hidden");

      el("vorlageQuestions").innerHTML = (d.committee_questions || []).map((q) => `<li>${escapeHtml(q)}</li>`).join("");
      el("vorlageAmendmentViewer").innerHTML = markdownToHtml(d.amendment_markdown || "");
    } catch (err) {
      statusBox.textContent = err.message;
      statusBox.classList.add("error");
      statusBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = oldTxt;
    }
  });

  if (el("btnCopyVorlageQuestions")) {
    el("btnCopyVorlageQuestions").addEventListener("click", async () => {
      if (!state.currentVorlageResult) return;
      const qs = (state.currentVorlageResult.committee_questions || [])
        .map((q, i) => `${i + 1}. ${q}`)
        .join("\n");
      await copyWithFeedback(el("btnCopyVorlageQuestions"), qs);
    });
  }

  el("btnCopyAmendment").addEventListener("click", async () => {
    if (!state.currentVorlageResult) return;
    await copyWithFeedback(el("btnCopyAmendment"), state.currentVorlageResult.amendment_markdown || "");
  });

  el("btnDownloadAmendmentDocx").addEventListener("click", async () => {
    if (!state.currentVorlageResult) return;
    await triggerDocxDownload(
      state.currentVorlageResult.amendment_markdown,
      state.currentVorlageResult.meta,
      "aenderungsantrag"
    );
  });

  // Mode 3: Bürgeranfrage beantworten
  el("btnDraftCitizen").addEventListener("click", async () => {
    const statusBox = el("citizenStatusMsg");
    statusBox.classList.add("hidden");
    const btn = el("btnDraftCitizen");
    const oldTxt = btn.textContent;
    btn.disabled = true;
    btn.textContent = "DSGVO-Prüfung & Archivabgleich …";
    try {
      const r = await fetch("/api/citizen/reply", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: el("cityInput").value.trim(),
          state_code: el("stateSelect").value,
          council_type: el("councilSelect").value.trim(),
          faction_name: el("factionInput").value.trim() || "Fraktion vor Ort",
          inquiry_text: el("citizenInquiryInput").value.trim(),
        }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Antwortentwurf fehlgeschlagen.");
      state.currentCitizenResult = d;
      el("citizenEmpty").classList.add("hidden");
      el("citizenResult").classList.remove("hidden");

      const m = d.meta || {};
      const internalHintHtml = m.internal_hint
        ? `<div class="helper-text" style="margin:8px 0 0;padding:8px 10px;background:var(--surface-subtle);border-left:3px solid var(--accent);border-radius:4px;color:var(--ink);"><strong>Interner Hinweis für die Fraktion (nicht im Brief enthalten):</strong> ${escapeHtml(m.internal_hint)}</div>`
        : "";
      el("citizenHeaderCard").innerHTML = `
        <h3>Bürgeranfrage (${escapeHtml(m.city)}) · ${escapeHtml(m.domain_title)}</h3>
        <div class="inline-muted-meta" style="margin-top:4px;">
          DSGVO geschwärzt: ${m.pii_redacted_count || 0} Angabe(n) · Fachausschuss: ${escapeHtml(m.committee)} · Unterlagen-Treffer: ${(d.archive_sources || []).length}
        </div>${internalHintHtml}`;
      if (el("citizenRedactedDetails") && el("citizenRedactedBody")) {
        const cnt = m.pii_redacted_count ?? d.total_redacted ?? 0;
        if (el("citizenRedactedSummary")) {
          el("citizenRedactedSummary").textContent = cnt
            ? `Geprüfter Eingangstext (${cnt} Personendaten automatisch geschwärzt ✓)`
            : "Geprüfter Eingangstext (keine ungeschwärzten Personendaten erkannt ✓)";
        }
        el("citizenRedactedBody").textContent = d.cleaned_inquiry || "";
        el("citizenRedactedDetails").open = cnt > 0;
      }
      el("citizenReplyViewer").innerHTML = markdownToHtml(d.reply_markdown || "");
      el("citizenArchiveSources").innerHTML = (d.archive_sources || []).length
        ? d.archive_sources
            .map(
              (s) => `<div class="audit-source-card" id="src-${escapeHtml(s.id)}">
                <span class="cite-pill">[${escapeHtml(s.id)}]</span> <strong>${escapeHtml(s.title)}</strong> (${escapeHtml(s.date)})
                <div class="audit-quote">${escapeHtml(s.quote)}</div>
              </div>`
            )
            .join("")
        : `<div class="helper-text">Noch keine passenden Drucksachen in den Unterlagen für ${escapeHtml(m.city)} gefunden.</div>`;
    } catch (err) {
      statusBox.textContent = err.message;
      statusBox.classList.add("error");
      statusBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = oldTxt;
    }
  });

  el("btnCopyCitizen").addEventListener("click", async () => {
    if (!state.currentCitizenResult) return;
    await copyWithFeedback(el("btnCopyCitizen"), state.currentCitizenResult.reply_markdown || "");
  });

  el("btnDownloadCitizenDocx").addEventListener("click", async () => {
    if (!state.currentCitizenResult) return;
    await triggerDocxDownload(
      state.currentCitizenResult.reply_markdown,
      state.currentCitizenResult.meta,
      "buergerantwort"
    );
  });

  // Breite Leseansicht (Formular links ein-/ausblenden für ruhiges Lesen am Briefpapier)
  function setWidePaperMode(active) {
    const ws = el("mode-antrag");
    const btn = el("btnToggleWidePaper");
    if (!ws || !btn) return;
    ws.classList.toggle("is-paper-focus", !!active);
    btn.setAttribute("aria-pressed", active ? "true" : "false");
    btn.textContent = active ? "← Eingaben einblenden" : "Breite Leseansicht ↔";
  }
  if (el("btnToggleWidePaper")) {
    el("btnToggleWidePaper").addEventListener("click", () => {
      const ws = el("mode-antrag");
      setWidePaperMode(!(ws && ws.classList.contains("is-paper-focus")));
    });
  }

  // 1-Click Reset to Start / New Draft
  if (el("btnNewDraftReset")) {
    el("btnNewDraftReset").addEventListener("click", () => {
      setWidePaperMode(false);
      state.currentResult = null;
      state.editMode = false;
      clearDraftAutosave();
      el("topicInput").value = "";
      el("contextInput").value = "";
      if (el("generateStatusMsg")) el("generateStatusMsg").classList.add("hidden");
      el("resultContainer").classList.add("hidden");
      el("emptyState").classList.remove("hidden");
      el("topicInput").focus();
      if (typeof refreshDocumentChecklist === "function") refreshDocumentChecklist();
    });
  }

  if (el("btnVorlageJumpTracker")) {
    el("btnVorlageJumpTracker").addEventListener("click", () => activateMode("tracker"));
  }

  // 1-Click Save Vorlage Amendment to Tracker (including full amendment draft + 5 committee questions + owner & target session!)
  if (el("btnVorlageToTracker")) {
    el("btnVorlageToTracker").addEventListener("click", async () => {
      if (!state.currentVorlageResult) return;
      const vr = state.currentVorlageResult;
      const m = vr.meta || {};
      const btn = el("btnVorlageToTracker");
      const old = btn.textContent;
      const ownerVal = el("vorlageAssignOwner") ? el("vorlageAssignOwner").value.trim() : "";
      const sessVal = el("vorlageAssignSession") ? el("vorlageAssignSession").value : "";
      const questionsBlock = (vr.committee_questions || []).length
        ? "\n\n---\n### 5 Rückfragen für die Ausschusssitzung\n" + vr.committee_questions.map((q, i) => `${i + 1}. ${q}`).join("\n")
        : "";
      const r = await fetch("/api/tracker", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: m.city || el("cityInput").value.trim(),
          council_type: el("councilSelect").value.trim() || "Rat der Stadt",
          title: `Änderungsantrag: ${m.title || "Verwaltungsvorlage"}`,
          motion_type: "Änderungsantrag",
          reference: el("vorlageRefInput") ? el("vorlageRefInput").value.trim() : "",
          status: ownerVal ? "In Abstimmung" : "Entwurf",
          owner: ownerVal,
          draft_text: (vr.amendment_markdown || "") + questionsBlock,
        }),
      });
      if (r.ok) {
        const created = await r.json().catch(() => null);
        if (created && created.id && sessVal) {
          await fetch("/api/calendar/assign", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ motion_id: Number(created.id), session_id: Number(sessVal) }),
          });
        }
        btn.textContent = "Übernommen ✓";
        if (el("btnVorlageJumpTracker")) el("btnVorlageJumpTracker").classList.remove("hidden");
        setTimeout(() => (btn.textContent = old), 2200);
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
      }
    });
  }

  function extractCleanSubjectFromInquiry(rawText, fallbackTitle = "Bürgeranliegen vor Ort") {
    let txt = String(rawText || "").trim();
    if (!txt) return fallbackTitle;
    const subjMatch = txt.match(/^\s*(?:betreff|thema|anliegen)\s*:\s*(.+)$/im);
    if (subjMatch && subjMatch[1]) {
      const cand = subjMatch[1].replace(/\[[A-ZÄÖÜ\- ]+GESCHWÄRZT\]/g, "").trim().replace(/^[-–—,:;.]+|[-–—,:;.]+$/g, "");
      if (cand.length >= 6) return cand.length > 85 ? cand.slice(0, 85).replace(/\s+\S*$/, "") : cand;
    }
    txt = txt.split(/^\s*(?:mit\s+freundlichen\s+grüßen|freundliche\s+grüße|viele\s+grüße|beste\s+grüße|hochachtungsvoll|mfg)\b/im)[0];
    const lines = [];
    for (const rawLine of txt.split(/\r?\n/)) {
      const line = rawLine.trim();
      if (!line) continue;
      if (/^(?:sehr\s+geehrte|guten\s+tag|hallo\b|liebe[rs]?\b|moin\b)/i.test(line)) {
        const after = line.replace(/^(?:sehr\s+geehrte[^,\n]*|guten\s+tag[^,\n]*|hallo[^,\n]*|liebe[rs]?[^,\n]*),\s*/i, "");
        if (after && after !== line && after.length > 15) lines.push(after);
        continue;
      }
      lines.push(line);
    }
    let body = lines
      .join(" ")
      .replace(/\[[A-ZÄÖÜ\- ]+GESCHWÄRZT\]/g, "")
      .replace(/\(\s*[,;/\- ]*\s*\)/g, "")
      .replace(/\s{2,}/g, " ")
      .trim();
    body = body.replace(
      /^(?:frau|herr|familie|ein[e]?\s+bürger(?:in)?|anwohner(?:in)?)\b[^.!\n]{0,140}?\b(?:meldet|berichtet|schreibt|beschwert\s+sich|weist\s+darauf\s+hin|bittet\s+darum|teilt\s+mit|fragt)\s*,\s*(?:dass\s+)?/i,
      ""
    );
    body = body.replace(
      /^(?:ich\s+(?:möchte|will|würde\s+gerne)\s+(?:melden|darauf\s+hinweisen|berichten|anregen|bitten)|hiermit\s+(?:melde|berichte)\s+ich|mir\s+ist\s+aufgefallen|wir\s+möchten\s+melden)\s*,?\s*(?:dass\s+)?/i,
      ""
    );
    let first = (body.split(/[.!?]+/)[0] || "").trim();
    if (first.length > 65 && first.includes(" und ")) {
      const p0 = first.split(" und ")[0].trim();
      if (p0.length >= 22) first = p0;
    }
    first = first.replace(/\s+\b(?:ist|sind|war|waren|wird|werden)\s*$/i, "").replace(/^[-–—,:;.]+|[-–—,:;.]+$/g, "").trim();
    if (first.length < 6) return fallbackTitle;
    first = first.charAt(0).toUpperCase() + first.slice(1);
    if (first.length > 85) {
      return first.slice(0, 85).replace(/\s+\S*$/, "").replace(/[,;:\-]+$/, "") || first.slice(0, 85);
    }
    return first;
  }

  // 1-Click Turn Citizen Inquiry into Council Motion / Inquiry
  if (el("btnCitizenToMotion")) {
    el("btnCitizenToMotion").addEventListener("click", () => {
      if (!state.currentCitizenResult) return;
      const cleaned = state.currentCitizenResult.cleaned_inquiry || el("citizenInquiryInput").value.trim();
      const m = state.currentCitizenResult.meta || {};
      const subject =
        m.suggested_subject || extractCleanSubjectFromInquiry(cleaned, m.domain_title || "Bürgeranliegen vor Ort");
      el("topicInput").value = subject;
      el("contextInput").value = cleaned;
      saveDraftAutosaveNow();
      activateMode("antrag");
      el("topicInput").focus();
    });
  }

  // --- Interaktiver, bebilderter 3-Schritte-Rundgang (Demo-Start & jederzeit über Hilfe) ---
  const TUTORIAL_STEPS = [
    {
      title: "1. Ihr Arbeitstisch „Heute“",
      visual: `<svg viewBox="0 0 420 148" width="100%" height="148" role="img" aria-label="Vorschau Arbeitstisch Heute">
        <rect x="0" y="0" width="420" height="148" rx="10" fill="#f3f0e8"/>
        <rect x="16" y="14" width="388" height="36" rx="8" fill="#ffffff" stroke="#d9d4c7"/>
        <rect x="28" y="25" width="236" height="14" rx="4" fill="#eef2f6"/>
        <text x="36" y="35" font-family="sans-serif" font-size="9" fill="#5b6778">Neues Thema vor Ort als Antrag starten …</text>
        <rect x="276" y="21" width="116" height="22" rx="6" fill="#1b3b5f"/>
        <text x="292" y="35" font-family="sans-serif" font-size="9.5" font-weight="700" fill="#ffffff">Antrag entwerfen →</text>
        <rect x="16" y="60" width="224" height="74" rx="8" fill="#ffffff" stroke="#d9d4c7"/>
        <rect x="28" y="70" width="98" height="14" rx="4" fill="#1b3b5f"/>
        <text x="34" y="80" font-family="sans-serif" font-size="8" font-weight="700" fill="#ffffff">Mi. · 18:00 Uhr</text>
        <text x="28" y="99" font-family="sans-serif" font-size="10.5" font-weight="700" fill="#162231">Bau- &amp; Verkehrsausschuss</text>
        <rect x="28" y="108" width="104" height="16" rx="5" fill="#fef5e6" stroke="#e0a946"/>
        <text x="35" y="119" font-family="sans-serif" font-size="8" font-weight="600" fill="#8b5a00">Antragsfrist im Blick</text>
        <rect x="142" y="108" width="86" height="16" rx="5" fill="#1b3b5f"/>
        <text x="155" y="119" font-family="sans-serif" font-size="8" font-weight="600" fill="#ffffff">Spickzettel →</text>
        <rect x="252" y="60" width="152" height="74" rx="8" fill="#ffffff" stroke="#d9d4c7"/>
        <text x="264" y="76" font-family="sans-serif" font-size="9.5" font-weight="700" fill="#162231">Offene Aufgaben</text>
        <rect x="264" y="84" width="10" height="10" rx="2" fill="none" stroke="#1b3b5f" stroke-width="1.4"/>
        <rect x="280" y="86" width="110" height="6" rx="3" fill="#dce3ec"/>
        <rect x="264" y="102" width="10" height="10" rx="2" fill="none" stroke="#1b3b5f" stroke-width="1.4"/>
        <rect x="280" y="104" width="92" height="6" rx="3" fill="#dce3ec"/>
        <rect x="264" y="120" width="10" height="10" rx="2" fill="#2c6e49"/>
        <rect x="280" y="122" width="76" height="6" rx="3" fill="#d5e8dc"/>
      </svg>`,
      body: `<p>Auf der Startseite <strong>Heute</strong> sehen Sie auf einen Blick Ihre anstehenden Sitzungen, das Themen-Radar mit lokalen Impulsen sowie offene Vorgänge und Aufgaben.</p>
             <ul>
               <li><strong>Direkt starten:</strong> Über <strong>Neuer Antrag</strong> oben rechts oder mit einem Klick aus dem <strong>Themen-Radar</strong> erstellen Sie sofort einen quellengebundenen Entwurf.</li>
               <li><strong>Schrift anpassen:</strong> Mit <strong>A+</strong> oben rechts vergrößern Sie die Schrift jederzeit noch weiter.</li>
             </ul>`,
      jumpLabel: "",
      jumpMode: "",
    },
    {
      title: "2. Vorlagen prüfen & Anträge schreiben",
      visual: `<svg viewBox="0 0 420 148" width="100%" height="148" role="img" aria-label="Vorschau Briefpapier und Quellenprüfung">
        <rect x="0" y="0" width="420" height="148" rx="10" fill="#f3f0e8"/>
        <rect x="28" y="12" width="238" height="124" rx="6" fill="#ffffff" stroke="#d9d4c7"/>
        <rect x="28" y="12" width="238" height="6" rx="3" fill="#1b3b5f"/>
        <text x="42" y="34" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#1b3b5f">RATSFRAKTION MUSTERSTADT · ANTRAG</text>
        <line x1="42" y1="40" x2="250" y2="40" stroke="#e0a946" stroke-width="1.5"/>
        <text x="42" y="56" font-family="serif" font-size="11.5" font-weight="700" fill="#162231">Sichere Querungshilfe Grundschule</text>
        <rect x="42" y="65" width="196" height="7" rx="3" fill="#e6ebf1"/>
        <rect x="42" y="78" width="160" height="7" rx="3" fill="#e6ebf1"/>
        <rect x="208" y="75" width="32" height="13" rx="4" fill="#e6eff8" stroke="#1b3b5f" stroke-width="0.8"/>
        <text x="215" y="84.5" font-family="sans-serif" font-size="8" font-weight="700" fill="#1b3b5f">[Q1]</text>
        <rect x="42" y="92" width="182" height="7" rx="3" fill="#e6ebf1"/>
        <rect x="42" y="110" width="96" height="18" rx="5" fill="#1b3b5f"/>
        <text x="53" y="122" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#ffffff">Als Word (.docx)</text>
        <rect x="280" y="24" width="122" height="100" rx="8" fill="#ffffff" stroke="#d9d4c7"/>
        <text x="292" y="42" font-family="sans-serif" font-size="9" font-weight="700" fill="#1b3b5f">Quellen-Check</text>
        <rect x="292" y="50" width="98" height="20" rx="5" fill="#eef6f1"/>
        <text x="298" y="63" font-family="sans-serif" font-size="8" font-weight="600" fill="#1f5c3a">✓ Haushalt S. 142</text>
        <rect x="292" y="76" width="98" height="20" rx="5" fill="#fef5e6"/>
        <text x="298" y="89" font-family="sans-serif" font-size="8" font-weight="600" fill="#8b5a00">5 Ausschuss-Fragen</text>
        <rect x="292" y="102" width="98" height="14" rx="4" fill="#f3f0e8"/>
        <text x="298" y="112" font-family="sans-serif" font-size="7.5" fill="#5b6778">Keine erfundenen Fakten</text>
      </svg>`,
      body: `<p>Unter <strong>Schreiben &amp; Prüfen</strong> arbeiten Sie direkt auf dem Briefpapier Ihrer Fraktion — mit klaren Quellenangaben <code>[Q1]</code> aus Ihren eigenen Unterlagen.</p>
             <ul>
               <li><strong>Eigener Antrag:</strong> Prüfantrag, Anfrage, Beschlussantrag &amp; 2-Minuten-Rede direkt als Word-Datei (<code>.docx</code>).</li>
               <li><strong>Verwaltungsvorlage prüfen:</strong> PDF hochladen und sofort Folgekosten, Risiken und 5 Ausschuss-Rückfragen erhalten.</li>
             </ul>`,
      jumpLabel: "Zu Schreiben & Prüfen",
      jumpMode: "antrag",
    },
    {
      title: "3. Im Rat & Ausschuss dranbleiben",
      visual: `<svg viewBox="0 0 420 148" width="100%" height="148" role="img" aria-label="Vorschau Kanban-Board und Sitzungen">
        <rect x="0" y="0" width="420" height="148" rx="10" fill="#f3f0e8"/>
        <rect x="14" y="16" width="122" height="116" rx="8" fill="#ffffff" stroke="#d9d4c7"/>
        <circle cx="26" cy="30" r="4" fill="#d97706"/>
        <text x="35" y="33" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#162231">In Vorbereitung</text>
        <rect x="22" y="44" width="106" height="58" rx="6" fill="#faf8f3" stroke="#dfd8c8"/>
        <text x="29" y="59" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#162231">Tempo 30 Schule</text>
        <rect x="29" y="76" width="76" height="18" rx="5" fill="#1b3b5f"/>
        <text x="38" y="88" font-family="sans-serif" font-size="8" font-weight="700" fill="#ffffff">Einreichen →</text>
        <rect x="149" y="16" width="122" height="116" rx="8" fill="#ffffff" stroke="#d9d4c7"/>
        <circle cx="161" cy="30" r="4" fill="#1b3b5f"/>
        <text x="170" y="33" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#162231">Im Rat &amp; Ausschuss</text>
        <rect x="157" y="44" width="106" height="58" rx="6" fill="#faf8f3" stroke="#dfd8c8"/>
        <text x="164" y="59" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#162231">Trinkbrunnen</text>
        <rect x="164" y="76" width="84" height="18" rx="5" fill="#e6eff8" stroke="#1b3b5f" stroke-width="0.8"/>
        <text x="171" y="88" font-family="sans-serif" font-size="8" font-weight="700" fill="#1b3b5f">Beschlossen →</text>
        <rect x="284" y="16" width="122" height="116" rx="8" fill="#ffffff" stroke="#d9d4c7"/>
        <circle cx="296" cy="30" r="4" fill="#2c6e49"/>
        <text x="305" y="33" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#162231">Beschlossen</text>
        <rect x="292" y="44" width="106" height="58" rx="6" fill="#eef6f1" stroke="#b9dec7"/>
        <text x="299" y="59" font-family="sans-serif" font-size="8.5" font-weight="700" fill="#1f5c3a">Schultoiletten</text>
        <text x="299" y="75" font-family="sans-serif" font-size="7.5" fill="#1f5c3a">Wiedervorlage aktiv</text>
        <text x="299" y="92" font-family="sans-serif" font-size="8" font-weight="700" fill="#1f5c3a">✓ Umgesetzt</text>
      </svg>`,
      body: `<p>Behalten Sie alle Vorgänge vom Entwurf bis zur Umsetzung im Griff — auch direkt in der Sitzung am Tablet oder Handy:</p>
             <ul>
               <li><strong>Unsere Anträge:</strong> Schieben Sie jeden Antrag mit einem Klick in die nächste Spalte (<em>Einreichen → Beschlossen → Umgesetzt</em>).</li>
               <li><strong>Sitzungen:</strong> Klappen Sie Sitzungen per Klick auf und öffnen Sie den <strong>Spickzettel</strong> mit allen Voten und Rednern.</li>
             </ul>`,
      jumpLabel: "Zu Unsere Anträge",
      jumpMode: "tracker",
    },
  ];

  let tutStepIdx = 0;

  function renderTutorialStep() {
    const step = TUTORIAL_STEPS[tutStepIdx] || TUTORIAL_STEPS[0];
    if (el("tutStepBadge")) el("tutStepBadge").textContent = `Schritt ${tutStepIdx + 1} von ${TUTORIAL_STEPS.length}`;
    if (el("tutDots")) {
      el("tutDots").innerHTML = TUTORIAL_STEPS.map(
        (_, i) => `<span class="tutorial-dot${i === tutStepIdx ? " is-active" : ""}"></span>`
      ).join("");
    }
    if (el("tutVisual")) el("tutVisual").innerHTML = step.visual || "";
    if (el("tutTitle")) el("tutTitle").textContent = step.title;
    if (el("tutBody")) el("tutBody").innerHTML = step.body;
    if (el("btnTutPrev")) el("btnTutPrev").classList.toggle("hidden", tutStepIdx === 0);
    if (el("btnTutNext")) {
      el("btnTutNext").textContent = tutStepIdx === TUTORIAL_STEPS.length - 1 ? "Fertig & loslegen" : "Weiter →";
    }
    if (el("btnTutJump")) {
      el("btnTutJump").textContent = step.jumpLabel || "";
      el("btnTutJump").classList.toggle("hidden", !step.jumpLabel);
    }
  }

  function openTutorialModal(startIdx = 0) {
    tutStepIdx = startIdx;
    renderTutorialStep();
    if (el("tutorialOverlay")) el("tutorialOverlay").classList.remove("hidden");
  }

  function closeTutorialModal() {
    if (el("tutorialOverlay")) el("tutorialOverlay").classList.add("hidden");
    localStorage.setItem("ratundtat_tour_seen", "1");
  }

  if (el("btnOpenTutorial")) el("btnOpenTutorial").addEventListener("click", () => openTutorialModal(0));
  if (el("btnCloseTutorial")) el("btnCloseTutorial").addEventListener("click", closeTutorialModal);
  if (el("tutorialOverlay")) {
    el("tutorialOverlay").addEventListener("click", (ev) => {
      if (ev.target === el("tutorialOverlay")) closeTutorialModal();
    });
  }
  if (el("btnTutPrev")) {
    el("btnTutPrev").addEventListener("click", () => {
      if (tutStepIdx > 0) {
        tutStepIdx -= 1;
        renderTutorialStep();
      }
    });
  }
  if (el("btnTutNext")) {
    el("btnTutNext").addEventListener("click", () => {
      if (tutStepIdx < TUTORIAL_STEPS.length - 1) {
        tutStepIdx += 1;
        renderTutorialStep();
      } else {
        closeTutorialModal();
      }
    });
  }
  if (el("btnTutJump")) {
    el("btnTutJump").addEventListener("click", () => {
      const step = TUTORIAL_STEPS[tutStepIdx];
      closeTutorialModal();
      if (step && step.jumpMode) activateMode(step.jumpMode);
    });
  }
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && el("tutorialOverlay") && !el("tutorialOverlay").classList.contains("hidden")) {
      closeTutorialModal();
    }
  });

  // Rechtliches Modal (Impressum, Datenschutz, AVV-Hinweis)
  const LEGAL_DOCS = {
    impressum: {
      title: "Impressum (Vorlage vor Live-Schaltung ausfüllen)",
      html: `<p><strong>Angaben gemäß § 5 DDG:</strong></p>
             <p>[Name / Firma des Betreibers]<br/>[Straße &amp; Hausnummer]<br/>[PLZ &amp; Ort]</p>
             <p><strong>Kontakt:</strong> E-Mail: [kontakt@ihre-domain.de]</p>
             <p class="helper-text">Hinweis: Bitte vor öffentlichem Produktstart Ihre vollständigen Betreiberangaben eintragen.</p>`,
    },
    datenschutz: {
      title: "Datenschutz (DSGVO)",
      html: `<p><strong>Grundprinzipien von RatUndTat Kommunal:</strong></p>
             <ul>
               <li><strong>Automatische Schwärzung:</strong> Namen, Adressen, E-Mails, Telefonnummern und IBANs aus Bürgeranfragen und Kontextfeldern werden vor jeder Weiterverarbeitung automatisch unkenntlich gemacht.</li>
               <li><strong>Kein Training auf Fraktionsdaten:</strong> Im Standardmodus bleiben alle Daten lokal auf diesem Rechner. Im Online-Betrieb werden ausschließlich EU-Server und API-Zugänge ohne Trainingsnutzung verwendet.</li>
               <li><strong>Nicht-öffentliche Vorlagen (NÖ):</strong> Werden automatisch erkannt und niemals an externe Cloud-KI-Dienste gesendet.</li>
             </ul>`,
    },
    avv: {
      title: "AVV-Hinweis für kommunale Fraktionen (Art. 28 DSGVO)",
      html: `<p>Für den produktiven Einsatz in Rats-, Gemeinde- oder Kreistagsfraktionen stellt der Betreiber einen schriftlichen <strong>Auftragsverarbeitungsvertrag (AVV)</strong> nach Art. 28 DSGVO bereit.</p>
             <ul>
               <li>Technische Mandantentrennung (Row-Level Security pro Fraktion).</li>
               <li>Hosting in Rechenzentren innerhalb der Europäischen Union (Frankfurt).</li>
               <li>Jederzeitiger vollständiger Datenexport (ZIP) und rückstandsfreie Löschung bei Vertragsende.</li>
             </ul>`,
    },
  };

  function closeLegalModal() {
    if (el("legalOverlay")) el("legalOverlay").classList.add("hidden");
  }
  document.querySelectorAll("[data-legal-doc]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.getAttribute("data-legal-doc");
      const doc = LEGAL_DOCS[key];
      if (!doc || !el("legalOverlay")) return;
      el("legalModalTitle").textContent = doc.title;
      el("legalModalBody").innerHTML = doc.html;
      el("legalOverlay").classList.remove("hidden");
    });
  });
  if (el("btnCloseLegal")) el("btnCloseLegal").addEventListener("click", closeLegalModal);
  if (el("btnCloseLegalOk")) el("btnCloseLegalOk").addEventListener("click", closeLegalModal);
  if (el("legalOverlay")) {
    el("legalOverlay").addEventListener("click", (ev) => {
      if (ev.target === el("legalOverlay")) closeLegalModal();
    });
  }

  // Enter-to-submit for all primary single-line inputs (faster keyboard workflow)
  const bindEnter = (inputId, btnId) => {
    const inp = el(inputId);
    const btn = el(btnId);
    if (inp && btn) {
      inp.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" && !ev.shiftKey) {
          ev.preventDefault();
          btn.click();
        }
      });
    }
  };
  bindEnter("gateLoginEmail", "btnGateLogin");
  bindEnter("gateLoginPassword", "btnGateLogin");
  bindEnter("topicInput", "btnGenerate");
  bindEnter("urlSourceInput", "btnAddUrl");
  bindEnter("libUrlInput", "btnLibAddUrl");
  bindEnter("oparlQueryInput", "btnSearchOparl");
  bindEnter("archiveQueryInput", "btnSearchArchive");
  bindEnter("calTitle", "btnAddCalSession");
  bindEnter("calLocation", "btnAddCalSession");
  bindEnter("trTitle", "btnAddTrackedMotion");
  bindEnter("calIcsUrl", "btnImportIcsUrl");

  // Generate Dossier CTA
  el("btnGenerate").addEventListener("click", async () => {
    const genMsg = el("generateStatusMsg");
    if (genMsg) genMsg.classList.add("hidden");

    const topicVal = el("topicInput").value.trim();
    if (!topicVal) {
      if (genMsg) {
        genMsg.textContent = "Bitte geben Sie zuerst oben ein Thema oder Anliegen ein (z. B. „Schatten an Bushaltestellen“).";
        genMsg.classList.add("error");
        genMsg.classList.remove("hidden");
      }
      if (typeof showGlobalToast === "function") {
        showGlobalToast("Bitte geben Sie zuerst ein Thema oder Anliegen ein.", true);
      }
      el("topicInput").focus();
      return;
    }

    const btn = el("btnGenerate");
    const oldLabel = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Prüfe Zuständigkeit, Quellen & erstelle Entwürfe …";

    try {
      const payload = {
        city: el("cityInput").value.trim(),
        state_code: el("stateSelect").value,
        council_type: el("councilSelect").value.trim(),
        faction_name: el("factionInput").value.trim() || "Fraktion vor Ort",
        topic: topicVal,
        local_context: el("contextInput").value.trim(),
        sources: state.attachedSources,
        include_legal_sources: el("includeLegalCheckbox").checked,
        auto_search_archive: el("autoArchiveCheckbox").checked,
        use_profile: el("useProfileCheckbox").checked,
        framing_intensity: el("framingSelect") ? el("framingSelect").value : "aus",
        save_to_history: false,
        llm_config: {
          provider: el("llmProvider").value,
          model: el("llmModel").value.trim(),
          api_key: el("llmApiKey").value.trim(),
          base_url: el("llmBaseUrl").value.trim(),
        },
      };

      const tok = getSessionToken();
      const r = await fetch("/api/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(tok ? { "X-Session-Token": tok } : {}),
        },
        body: JSON.stringify(payload),
      });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Der Entwurf konnte gerade nicht erstellt werden. Bitte prüfen Sie Ort und Thema und versuchen Sie es noch einmal.");

      state.editMode = false;
      renderResult(data);
      saveDraftAutosaveNow();
      await refreshHistoryDropdown();
    } catch (err) {
      if (genMsg) {
        genMsg.textContent = err.message;
        genMsg.classList.add("error");
        genMsg.classList.remove("hidden");
      } else {
        showSourceStatus(err.message, true);
      }
    } finally {
      btn.disabled = false;
      btn.textContent = oldLabel;
    }
  });

  // Restore last unsaved draft workspace after F5 / interruption
  try {
    const rawSaved = localStorage.getItem(DRAFT_AUTOSAVE_KEY);
    if (rawSaved) {
      const snap = JSON.parse(rawSaved);
      if (snap && (snap.topic || snap.context || snap.currentResult)) {
        if (el("topicInput") && snap.topic) el("topicInput").value = snap.topic;
        if (el("contextInput") && snap.context) el("contextInput").value = snap.context;
        if (snap.activeDocTab) state.activeDocTab = snap.activeDocTab;
        state.editMode = !!snap.editMode;
        if (snap.currentResult && snap.currentResult.documents) {
          renderResult(snap.currentResult);
        }
      }
    }
  } catch (_) {
      // ignore corrupt autosave
  }

  // --- Mode 11: Kontaktbuch (Fraktion, Sachkundige, Verwaltung & Presse/Vereine) ---
  let cachedContacts = [];
  let activeContactCat = "";
  let editingContactId = null;

  const contactCatLabels = {
    fraktion: "Fraktion & Rat",
    sachkundig: "Sachkundige/r Bürger/in",
    verwaltung: "Verwaltung & Fachamt",
    presse_vereine: "Presse & Vereine",
  };

  function cntMsg(txt, isErr = false) {
    const b = el("cntStatusMsg");
    if (!b) return;
    b.textContent = txt;
    b.classList.toggle("error", isErr);
    b.classList.remove("hidden");
  }

  function updatePeopleDatalist() {
    const dl = el("factionPeopleSuggestions");
    if (!dl) return;
    const people = cachedContacts.filter((c) => c.category === "fraktion" || c.category === "sachkundig");
    dl.innerHTML = people
      .map((p) => {
        const sub = p.role_or_department || p.committee || "";
        return `<option value="${escapeHtml(p.name)}">${escapeHtml(sub)}</option>`;
      })
      .join("");
  }

  function renderContactsList() {
    const box = el("cntList");
    if (!box) return;
    const q = (el("cntSearchInput") ? el("cntSearchInput").value : "").trim().toLowerCase();
    const counts = { "": cachedContacts.length, fraktion: 0, sachkundig: 0, verwaltung: 0, presse_vereine: 0 };
    cachedContacts.forEach((c) => {
      if (counts[c.category] !== undefined) counts[c.category] += 1;
    });

    if (el("cntCategoryPills")) {
      const pillLabels = {
        "": "Alle",
        fraktion: "Fraktion & Rat",
        sachkundig: "Sachkundige",
        verwaltung: "Verwaltung & Ämter",
        presse_vereine: "Presse & Vereine",
      };
      el("cntCategoryPills").querySelectorAll("[data-cnt-cat]").forEach((btn) => {
        const cat = btn.getAttribute("data-cnt-cat") || "";
        btn.classList.toggle("active", cat === activeContactCat);
        btn.textContent = `${pillLabels[cat] || cat} (${counts[cat] || 0})`;
      });
    }

    const filtered = cachedContacts.filter((c) => {
      if (activeContactCat && c.category !== activeContactCat) return false;
      if (!q) return true;
      const hay = [c.name, c.role_or_department, c.committee, c.phone, c.email, c.notes]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });

    if (el("cntCountBadge")) {
      el("cntCountBadge").textContent =
        q || activeContactCat ? `${filtered.length} von ${cachedContacts.length} Kontakten` : `${cachedContacts.length} Kontakte`;
    }

    if (!cachedContacts.length) {
      box.innerHTML = `<div class="helper-text">Noch keine Kontakte hinterlegt. Klicken Sie oben auf „+ Neuen Kontakt eintragen“, um Ratsmitglieder, sachkundige Bürgerinnen und Bürger sowie wichtige Stellen im Rathaus (z. B. Ratsbüro, Kämmerei, Tiefbauamt) zu speichern.</div>`;
      return;
    }
    if (!filtered.length) {
      box.innerHTML = `<div class="helper-text">Keine Kontakte passend zu Ihrer Suche gefunden.</div>`;
      return;
    }

    const rowsHtml = filtered
      .map((c) => {
        const reachParts = [];
        if (c.phone) {
          const telHref = "tel:" + c.phone.replace(/[^+\d]/g, "");
          reachParts.push(`<a class="cnt-inline-link cnt-reach-line" href="${escapeHtml(telHref)}">${escapeHtml(c.phone)}</a>`);
        }
        if (c.email) {
          reachParts.push(`<a class="cnt-inline-link cnt-reach-line" href="mailto:${escapeHtml(c.email)}">${escapeHtml(c.email)}</a>`);
        }
        const roleStr = (c.role_or_department || "").trim();
        const catStr = contactCatLabels[c.category] || "Kontakt";
        const subMeta = [
          roleStr ? escapeHtml(roleStr) : escapeHtml(catStr),
          escapeHtml(c.committee || ""),
        ]
          .filter(Boolean)
          .join(" · ");
        return `<article class="cnt-ledger-row">
          <div class="cnt-ledger-main">
            <strong class="cnt-ledger-name">${escapeHtml(c.name)}</strong>
            <div class="cnt-ledger-meta">${subMeta}</div>
            ${c.notes ? `<div class="cnt-ledger-notes">${escapeHtml(c.notes)}</div>` : ""}
          </div>
          <div class="cnt-ledger-reach">${reachParts.join("") || `<span class="inline-muted-meta">Keine Durchwahl</span>`}</div>
          <div class="cnt-ledger-actions">
            <button type="button" class="btn-secondary btn-small" data-cnt-edit="${c.id}">Bearbeiten</button>
            <button type="button" class="btn-link" data-cnt-del="${c.id}" style="color:var(--danger-ink);">Löschen</button>
          </div>
        </article>`;
      })
      .join("");
    box.innerHTML = `<div class="home-calm-surface cnt-ledger-sheet">${rowsHtml}</div>`;

    box.querySelectorAll("[data-cnt-edit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cid = Number(btn.getAttribute("data-cnt-edit"));
        const c = cachedContacts.find((x) => Number(x.id) === cid);
        if (!c) return;
        editingContactId = cid;
        if (el("contactFormDetails")) el("contactFormDetails").open = true;
        el("cntName").value = c.name || "";
        el("cntCategory").value = c.category || "fraktion";
        el("cntRole").value = c.role_or_department || "";
        el("cntCommittee").value = c.committee || "";
        el("cntPhone").value = c.phone || "";
        el("cntEmail").value = c.email || "";
        el("cntNotes").value = c.notes || "";
        if (el("contactFormHeading")) el("contactFormHeading").textContent = "Kontakt bearbeiten";
        if (el("btnSaveContact")) el("btnSaveContact").textContent = "Änderungen speichern";
        if (el("btnCancelContactEdit")) el("btnCancelContactEdit").classList.remove("hidden");
        el("cntName").scrollIntoView({ behavior: "smooth", block: "center" });
        el("cntName").focus();
      });
    });

    box.querySelectorAll("[data-cnt-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const cid = btn.getAttribute("data-cnt-del");
        const removed = cachedContacts.find((x) => String(x.id) === String(cid));
        await fetch(`/api/contacts/${cid}`, { method: "DELETE" });
        await refreshContacts();
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
        if (removed && typeof showUndoToast === "function") {
          showUndoToast(`Kontakt „${removed.name}“ gelöscht`, async () => {
            await fetch("/api/contacts", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                name: removed.name,
                category: removed.category || "fraktion",
                role_or_department: removed.role_or_department || "",
                committee: removed.committee || "",
                phone: removed.phone || "",
                email: removed.email || "",
                notes: removed.notes || "",
              }),
            });
            await refreshContacts();
            if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
          });
        }
      });
    });
  }

  function getFilteredContacts() {
    const q = (el("cntSearchInput") ? el("cntSearchInput").value : "").trim().toLowerCase();
    return (cachedContacts || []).filter((c) => {
      if (activeContactCat && c.category !== activeContactCat) return false;
      if (!q) return true;
      const hay = [c.name, c.role_or_department, c.committee, c.phone, c.email, c.notes].filter(Boolean).join(" ").toLowerCase();
      return hay.includes(q);
    });
  }

  if (el("btnEmailFilteredContacts")) {
    el("btnEmailFilteredContacts").addEventListener("click", () => {
      const list = getFilteredContacts();
      const emails = list.map((c) => (c.email || "").trim()).filter(Boolean);
      if (!emails.length) {
        cntMsg("In der aktuellen Auswahl ist noch keine E-Mail-Adresse hinterlegt.", true);
        return;
      }
      const catNames = { "": "Kontakte", fraktion: "Fraktion & Rat", sachkundig: "Sachkundige", verwaltung: "Verwaltung", presse_vereine: "Presse & Vereine" };
      openMailClient({
        to: emails.join(","),
        subject: `Information Ihrer Ratsfraktion (${catNames[activeContactCat] || "Auswahl"})`,
        body: "",
      });
    });
  }

  if (el("btnExportContactsCsv")) {
    el("btnExportContactsCsv").addEventListener("click", () => {
      const list = getFilteredContacts();
      if (!list.length) {
        cntMsg("Keine Kontakte zum Exportieren vorhanden.", true);
        return;
      }
      const csvEsc = (v) => `"${String(v || "").replace(/"/g, '""')}"`;
      const rows = [
        "\uFEFFName;Bereich;Funktion_Amt;Ausschuss;Telefon;E_Mail;Notizen",
        ...list.map((c) =>
          [c.name, contactCatLabels[c.category] || c.category, c.role_or_department, c.committee, c.phone, c.email, c.notes]
            .map(csvEsc)
            .join(";")
        ),
      ].join("\r\n");
      const blob = new Blob([rows], { type: "text/csv;charset=utf-8" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "Fraktions-Kontaktbuch.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    });
  }

  function resetContactForm() {
    editingContactId = null;
    if (el("cntName")) el("cntName").value = "";
    if (el("cntRole")) el("cntRole").value = "";
    if (el("cntCommittee")) el("cntCommittee").value = "";
    if (el("cntPhone")) el("cntPhone").value = "";
    if (el("cntEmail")) el("cntEmail").value = "";
    if (el("cntNotes")) el("cntNotes").value = "";
    if (el("contactFormHeading")) el("contactFormHeading").textContent = "+ Neuen Kontakt eintragen";
    if (el("btnSaveContact")) el("btnSaveContact").textContent = "Kontakt speichern";
    if (el("btnCancelContactEdit")) el("btnCancelContactEdit").classList.add("hidden");
  }

  async function refreshContacts() {
    try {
      const r = await fetch("/api/contacts");
      if (!r.ok) return;
      const d = await r.json();
      cachedContacts = d.items || [];
      updatePeopleDatalist();
      renderContactsList();
    } catch (_) {}
  }

  if (el("cntCategoryPills")) {
    el("cntCategoryPills").querySelectorAll("[data-cnt-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeContactCat = btn.getAttribute("data-cnt-cat") || "";
        renderContactsList();
      });
    });
  }
  if (el("cntSearchInput")) el("cntSearchInput").addEventListener("input", renderContactsList);
  if (el("btnCancelContactEdit")) el("btnCancelContactEdit").addEventListener("click", resetContactForm);

  if (el("btnSaveContact")) {
    el("btnSaveContact").addEventListener("click", () => {
      const name = el("cntName") ? el("cntName").value.trim() : "";
      if (!name) {
        cntMsg("Bitte geben Sie einen Namen oder eine Dienststelle an.", true);
        if (el("cntName")) el("cntName").focus();
        return;
      }
      const isEdit = !!editingContactId;
      withBusyButton(el("btnSaveContact"), "Speichere …", async () => {
        const url = isEdit ? `/api/contacts/${editingContactId}` : "/api/contacts";
        const r = await fetch(url, {
          method: isEdit ? "PATCH" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name,
            category: el("cntCategory").value,
            role_or_department: el("cntRole").value.trim(),
            committee: el("cntCommittee").value.trim(),
            phone: el("cntPhone").value.trim(),
            email: el("cntEmail").value.trim(),
            notes: el("cntNotes").value.trim(),
          }),
        });
        const d = await r.json().catch(() => ({}));
        if (!r.ok) {
          cntMsg(d.detail || "Kontakt konnte nicht gespeichert werden.", true);
          return;
        }
        resetContactForm();
        cntMsg(isEdit ? `Kontakt „${d.name}“ aktualisiert ✓` : `Kontakt „${d.name}“ gespeichert ✓`);
        await refreshContacts();
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
      }).then(() => {
        if (!editingContactId && el("btnSaveContact")) el("btnSaveContact").textContent = "Kontakt speichern";
      });
    });
  }
  bindEnter("cntName", "btnSaveContact");
  refreshContacts();

  // --- IM RATSSAAL – ABSTIMMUNGS-SPICKZETTEL MODAL ---
  let activeRatssaalSession = null;
  let ratssaalDirty = false;
  function closeRatssaalModal() {
    if (el("ratssaalOverlay")) el("ratssaalOverlay").classList.add("hidden");
    document.body.classList.remove("is-ratssaal-open");
    const wasDirty = ratssaalDirty;
    activeRatssaalSession = null;
    ratssaalDirty = false;
    if (wasDirty) {
      refreshCalendarView();
      if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
    }
  }
  function openRatssaalModal(s) {
    if (!el("ratssaalOverlay") || !s) return;
    document.body.classList.add("is-ratssaal-open");
    activeRatssaalSession = s;
    if (el("ratssaalTitle")) el("ratssaalTitle").textContent = s.title || "Sitzung";
    if (el("ratssaalMeta")) {
      el("ratssaalMeta").textContent = `${formatDateDe(s.session_date || "", true)} · ${s.start_time || "18:00"} Uhr${s.location ? " · " + s.location : ""}${s.attendance_notes ? " · Vertretung: " + s.attendance_notes : ""}`;
    }
    const items = s.agenda_items || [];
    const vClass = (pos) => {
      if (pos === "Zustimmung") return "votum-pill--zustimmung";
      if (pos === "Ablehnung") return "votum-pill--ablehnung";
      if (pos === "Änderungsantrag") return "votum-pill--aenderung";
      if (pos === "Enthaltung") return "votum-pill--enthaltung";
      return "votum-pill--offen";
    };
    const results = ["", "Beschlossen", "Vertagt", "Abgelehnt", "Zur Kenntnis"];
    if (el("ratssaalBody")) {
      if (!items.length) {
        el("ratssaalBody").innerHTML = `<div class="helper-text">Noch keine Tagesordnungspunkte hinterlegt. Öffnen Sie „Tagesordnung (TOPs)“ an der Sitzung und lesen Sie die Einladung als Text oder PDF ein.</div>`;
      } else {
        const quickChips = ["Beschlossen", "Abgelehnt", "Vertagt"];
        const hiddenNo = Number(s.non_public_hidden_count) || 0;
        const hiddenBanner =
          hiddenNo > 0
            ? `<div style="margin-bottom:12px;padding:10px 14px;border-radius:10px;background:#fef7e6;border:1px solid #e6c675;color:#6c4a08;font-size:0.92rem;line-height:1.45;"><strong>§ 30 GO aktiv (Rollenvorschau):</strong> ${hiddenNo} nichtöffentliche${hiddenNo === 1 ? "r Punkt" : " Punkte"} für sachkundige Bürgerinnen und Bürger automatisch ausgeblendet.</div>`
            : "";
        el("ratssaalBody").innerHTML =
          hiddenBanner +
          items
          .map((ag, idx) => {
            const curRes = results.includes(ag.result || "") ? (ag.result || "") : "";
            return `<div class="ratssaal-card ${ag.is_non_public ? "ratssaal-card--no" : ""}" data-rs-idx="${idx}">
              <div class="ratssaal-head">
                <div>
                  <strong>${escapeHtml(ag.top || "TOP")}</strong>
                  ${ag.is_non_public ? `<span class="no-badge" style="margin-left:5px;">NÖ</span>` : ""}
                  ${ag.ref ? `<span class="badge-subtle" style="margin-left:5px;">${escapeHtml(ag.ref)}</span>` : ""}
                  <div class="ui-subhead" style="margin:3px 0 0;">${escapeHtml(ag.title || "")}</div>
                </div>
                <span class="votum-pill ${vClass(ag.position)}">${escapeHtml(ag.position || "Offen")}</span>
              </div>
              <div class="helper-text" style="margin:6px 0 0;color:var(--ink-secondary);">
                ${ag.speaker ? `<strong>Redner/in:</strong> ${escapeHtml(ag.speaker)}` : `<span style="color:var(--ink-muted);">Kein/e Redner/in festgelegt</span>`}
                ${ag.notes ? `<div style="margin-top:4px;padding:6px 8px;background:var(--surface-subtle);border-radius:4px;">${escapeHtml(ag.notes)}</div>` : ""}
              </div>
              <div class="ratssaal-result-bar">
                <div class="ratssaal-quick-chips" role="group" aria-label="Schnellwahl Abstimmungsergebnis">
                  ${quickChips
                    .map(
                      (qc) =>
                        `<button type="button" class="rs-chip${curRes === qc ? " is-active" : ""}" data-rs-chip="${idx}" data-rs-val="${qc}">${qc}</button>`
                    )
                    .join("")}
                </div>
                <div class="ratssaal-result-more">
                  <select data-rs-result="${idx}" class="select-compact compact-control rs-result-select" aria-label="Abstimmungsergebnis">
                    ${results.map((rv) => `<option value="${rv}" ${rv === curRes ? "selected" : ""}>${rv || "Weiteres Ergebnis …"}</option>`).join("")}
                  </select>
                  <button type="button" class="btn-link" data-rs-check-vorlage="${idx}">Vorlage →</button>
                </div>
              </div>
            </div>`;
          })
          .join("");

        el("ratssaalBody").querySelectorAll("[data-rs-demo-role]").forEach((btn) => {
          btn.addEventListener("click", () => {
            if (typeof window.__setRatUndTatDemoRole === "function") {
              window.__setRatUndTatDemoRole(btn.getAttribute("data-rs-demo-role"));
            }
          });
        });

        const persistRatssaalDraftQuietly = async () => {
          if (!activeRatssaalSession) return;
          ratssaalDirty = true;
          const updated = (activeRatssaalSession.agenda_items || []).map((ag, i) => {
            const sel = el("ratssaalBody")?.querySelector(`[data-rs-result="${i}"]`);
            return { ...ag, result: sel ? sel.value : (ag.result || "") };
          });
          activeRatssaalSession.agenda_items = updated;
          try {
            await fetch(`/api/calendar/sessions/${activeRatssaalSession.id}`, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ agenda_items: updated }),
            });
          } catch (_) {}
        };

        const syncChipsForIdx = (idx, val) => {
          el("ratssaalBody")
            .querySelectorAll(`[data-rs-chip="${idx}"]`)
            .forEach((b) => b.classList.toggle("is-active", b.getAttribute("data-rs-val") === val));
        };

        el("ratssaalBody").querySelectorAll("[data-rs-chip]").forEach((chip) => {
          chip.addEventListener("click", () => {
            const idx = chip.getAttribute("data-rs-chip");
            const clickedVal = chip.getAttribute("data-rs-val") || "";
            const sel = el("ratssaalBody").querySelector(`[data-rs-result="${idx}"]`);
            if (!sel) return;
            const nextVal = sel.value === clickedVal ? "" : clickedVal;
            sel.value = nextVal;
            syncChipsForIdx(idx, nextVal);
            persistRatssaalDraftQuietly();
          });
        });

        el("ratssaalBody").querySelectorAll("[data-rs-result]").forEach((sel) => {
          sel.addEventListener("change", () => {
            const idx = sel.getAttribute("data-rs-result");
            syncChipsForIdx(idx, sel.value);
            persistRatssaalDraftQuietly();
          });
        });

        el("ratssaalBody").querySelectorAll("[data-rs-check-vorlage]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const idx = Number(btn.getAttribute("data-rs-check-vorlage"));
            const ag = items[idx];
            if (!ag) return;
            closeRatssaalModal();
            if (el("vorlageTitleInput")) el("vorlageTitleInput").value = ag.title || "";
            if (el("vorlageRefInput")) el("vorlageRefInput").value = ag.ref || "";
            activateMode("vorlage");
          });
        });
      }
    }
    el("ratssaalOverlay").classList.remove("hidden");
  }
  if (el("btnCloseRatssaal")) el("btnCloseRatssaal").addEventListener("click", closeRatssaalModal);
  if (el("btnCloseRatssaalFoot")) el("btnCloseRatssaalFoot").addEventListener("click", closeRatssaalModal);
  if (el("btnPrintRatssaal")) el("btnPrintRatssaal").addEventListener("click", () => window.print());

  document.addEventListener("keydown", (ev) => {
    if (ev.key !== "Escape") return;
    if (el("ratssaalOverlay") && !el("ratssaalOverlay").classList.contains("hidden")) {
      closeRatssaalModal();
    } else if (el("tutorialOverlay") && !el("tutorialOverlay").classList.contains("hidden")) {
      el("tutorialOverlay").classList.add("hidden");
    } else if (el("legalOverlay") && !el("legalOverlay").classList.contains("hidden")) {
      el("legalOverlay").classList.add("hidden");
    }
  });
  function ensureToastElement() {
    let toast = document.getElementById("globalToastBanner");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "globalToastBanner";
      toast.className = "global-toast";
      toast.setAttribute("role", "status");
      toast.setAttribute("aria-live", "polite");
      document.body.appendChild(toast);
    }
    return toast;
  }

  function showGlobalToast(message, isError = false) {
    const toast = ensureToastElement();
    toast.textContent = message;
    toast.classList.toggle("is-error", !!isError);
    toast.classList.add("is-visible");
    clearTimeout(toast._hideTimer);
    toast._hideTimer = setTimeout(() => toast.classList.remove("is-visible"), 4000);
  }

  function showUndoToast(message, onUndo) {
    const toast = ensureToastElement();
    toast.classList.remove("is-error");
    toast.innerHTML = "";
    const span = document.createElement("span");
    span.textContent = message;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "toast-undo-btn";
    btn.textContent = "Rückgängig ↺";
    btn.addEventListener("click", async () => {
      clearTimeout(toast._hideTimer);
      btn.disabled = true;
      btn.textContent = "Stelle wieder her …";
      try {
        await onUndo();
        showGlobalToast("Wiederhergestellt ✓");
      } catch (_) {
        showGlobalToast("Wiederherstellung fehlgeschlagen.", true);
      }
    });
    toast.appendChild(span);
    toast.appendChild(btn);
    toast.classList.add("is-visible");
    clearTimeout(toast._hideTimer);
    toast._hideTimer = setTimeout(() => toast.classList.remove("is-visible"), 6500);
  }

  if (el("btnRatssaalSaveResults")) {
    el("btnRatssaalSaveResults").addEventListener("click", () => {
      if (!activeRatssaalSession) return;
      const items = (activeRatssaalSession.agenda_items || []).map((ag, idx) => {
        const sel = el("ratssaalBody")?.querySelector(`[data-rs-result="${idx}"]`);
        return { ...ag, result: sel ? sel.value : (ag.result || "") };
      });
      withBusyButton(el("btnRatssaalSaveResults"), "Speichere …", async () => {
        const r = await fetch(`/api/calendar/sessions/${activeRatssaalSession.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ agenda_items: items }),
        });
        if (r.ok) {
          closeRatssaalModal();
          await Promise.all([
            refreshCalendarView(),
            typeof refreshWeeklyOverview === "function" ? refreshWeeklyOverview() : Promise.resolve(),
          ]);
          showGlobalToast("Abstimmungsergebnisse gespeichert ✓");
        } else {
          showGlobalToast("Abstimmungsergebnisse konnten nicht gespeichert werden.", true);
        }
      });
    });
  }

  // --- OPARL SITZUNGEN ABRUFEN & AUTO-ERKENNUNG IM PROFIL ---
  if (el("btnImportOparlSessions")) {
    el("btnImportOparlSessions").addEventListener("click", () => {
      withBusyButton(el("btnImportOparlSessions"), "Rufe Sitzungen ab …", async () => {
        const r = await fetch("/api/calendar/import-oparl", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            city: (el("cityInput")?.value || "").trim(),
            custom_oparl_url: (el("profOparlUrl")?.value || el("oparlCustomUrl")?.value || "").trim(),
          }),
        });
        const d = await r.json().catch(() => ({}));
        const msgBox = el("calStatusMsg");
        if (msgBox) {
          msgBox.textContent = d.message || (r.ok ? "Sitzungen abgerufen." : "Abruf fehlgeschlagen.");
          msgBox.classList.remove("hidden", "error");
          if (!d.connected) msgBox.classList.add("error");
        }
        if (d.imported_count > 0) await refreshCalendarView();
      });
    });
  }

  if (el("btnAutoDetectOparl")) {
    el("btnAutoDetectOparl").addEventListener("click", () => {
      const city = (el("profCity")?.value || el("cityInput")?.value || "").trim();
      const st = (el("profState")?.value || "NW").trim();
      if (!city) return;
      withBusyButton(el("btnAutoDetectOparl"), "Suche …", async () => {
        const r = await fetch(`/api/oparl/resolve?city=${encodeURIComponent(city)}&state_code=${encodeURIComponent(st)}`);
        const d = await r.json().catch(() => ({}));
        if (d.found && d.system_url) {
          if (el("profOparlUrl")) el("profOparlUrl").value = d.system_url;
          if (el("oparlCustomUrl")) el("oparlCustomUrl").value = d.system_url;
          if (el("profOparlHint")) el("profOparlHint").textContent = `Gefunden: ${d.label || d.system_url} (bitte Profil speichern).`;
        } else if (el("profOparlHint")) {
          el("profOparlHint").textContent = `Für „${city}“ ist keine öffentliche Ratsportal-Adresse im Verzeichnis bekannt — eigene Adresse oder PDF-/Link-Einlesen jederzeit nutzbar.`;
        }
      });
    });
  }

  // --- ZENTRALER FRAKTIONS-CHAT (MEHRSTUFIG ÜBER EURE UNTERLAGEN) & QUICKLINKS ---
  let memoryChatHistory = [];
  function renderMemoryChat() {
    const thread = el("memoryChatThread");
    const clrBtn = el("btnClearMemoryChat");
    if (!thread) return;
    if (!memoryChatHistory.length) {
      thread.classList.add("hidden");
      if (clrBtn) clrBtn.classList.add("hidden");
      thread.innerHTML = "";
      return;
    }
    thread.classList.remove("hidden");
    if (clrBtn) clrBtn.classList.remove("hidden");
    thread.innerHTML = memoryChatHistory
      .map((msg) => {
        if (msg.role === "user") {
          return `<div class="chat-bubble chat-bubble--user">${escapeHtml(msg.content)}</div>`;
        }
        const cites = (msg.citations || []).length
          ? `<div style="margin-top:6px;display:flex;gap:5px;flex-wrap:wrap;">${msg.citations
              .slice(0, 4)
              .map((c) => `<span class="cite-pill">${escapeHtml(c)}</span>`)
              .join("")}</div>`
          : "";
        const eng = msg.engine_used
          ? `<div class="inline-muted-meta" style="margin-top:5px;">${escapeHtml(msg.engine_used)}</div>`
          : "";
        return `<div class="chat-bubble chat-bubble--bot">${escapeHtml(msg.content)}${cites}${eng}</div>`;
      })
      .join("");
    thread.scrollTop = thread.scrollHeight;
  }

  async function sendMemoryChatMessage(rawMsg) {
    const q = String(rawMsg || "").trim();
    if (!q) return;
    if (el("memoryQueryInput")) el("memoryQueryInput").value = "";
    memoryChatHistory.push({ role: "user", content: q });
    renderMemoryChat();
    const runSend = async () => {
      const r = await fetch("/api/memory/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: q,
          history: memoryChatHistory.slice(-8).map((x) => ({ role: x.role, content: x.content })),
          city: (el("cityInput")?.value || "").trim(),
          llm_config: typeof getLlmConfig === "function" ? getLlmConfig() : null,
        }),
      });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) {
        memoryChatHistory.push({ role: "assistant", content: d.detail || "Antwort konnte nicht erstellt werden." });
      } else {
        memoryChatHistory.push({
          role: "assistant",
          content: d.reply || "Keine Fundstelle gefunden.",
          citations: d.citations || [],
          engine_used: d.engine_used || "",
        });
      }
      renderMemoryChat();
    };
    if (el("btnAskMemory")) {
      await withBusyButton(el("btnAskMemory"), "Schreibe …", runSend);
    } else {
      await runSend();
    }
  }

  if (el("btnAskMemory")) {
    el("btnAskMemory").addEventListener("click", () => {
      sendMemoryChatMessage(el("memoryQueryInput")?.value || "");
    });
  }
  if (el("btnClearMemoryChat")) {
    el("btnClearMemoryChat").addEventListener("click", () => {
      memoryChatHistory = [];
      renderMemoryChat();
    });
  }
  document.querySelectorAll("[data-chat-prompt]").forEach((chip) => {
    chip.addEventListener("click", () => {
      sendMemoryChatMessage(chip.getAttribute("data-chat-prompt") || "");
    });
  });
  bindEnter("memoryQueryInput", "btnAskMemory");

  async function refreshQuicklinks() {
    const bar = el("homeQuicklinksBar");
    if (!bar) return;
    try {
      const r = await fetch("/api/quicklinks");
      if (!r.ok) return;
      const d = await r.json();
      const items = d.items || [];
      if (!items.length) {
        bar.innerHTML = `<span class="helper-text" style="margin:0;">Noch keine eigenen Links hinterlegt.</span>`;
        return;
      }
      bar.innerHTML = items
        .map((ql) => {
          const delBtn =
            ql.kind === "custom"
              ? `<button type="button" class="quicklink-del" data-del-ql="${ql.index}" title="Link entfernen" aria-label="Link entfernen">&times;</button>`
              : "";
          return `<span class="quicklink-pill"><a href="${escapeHtml(ql.url)}" target="_blank" rel="noopener noreferrer" style="color:inherit;text-decoration:none;">${escapeHtml(ql.label)} ↗</a>${delBtn}</span>`;
        })
        .join("");
      bar.querySelectorAll("[data-del-ql]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const idx = btn.getAttribute("data-del-ql");
          await fetch(`/api/quicklinks/${idx}`, { method: "DELETE" });
          refreshQuicklinks();
        });
      });
    } catch (_) {}
  }

  if (el("btnToggleQuicklinkAdd")) {
    el("btnToggleQuicklinkAdd").addEventListener("click", () => {
      const f = el("qlAddForm");
      if (!f) return;
      f.classList.toggle("hidden");
      if (!f.classList.contains("hidden") && el("qlLabelInput")) el("qlLabelInput").focus();
    });
  }
  if (el("btnAddQuicklink")) {
    el("btnAddQuicklink").addEventListener("click", () => {
      const label = (el("qlLabelInput")?.value || "").trim();
      const url = (el("qlUrlInput")?.value || "").trim();
      if (!label || !url) return;
      withBusyButton(el("btnAddQuicklink"), "Speichere …", async () => {
        const r = await fetch("/api/quicklinks", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ label, url }),
        });
        if (r.ok) {
          if (el("qlLabelInput")) el("qlLabelInput").value = "";
          if (el("qlUrlInput")) el("qlUrlInput").value = "";
          if (el("qlAddForm")) el("qlAddForm").classList.add("hidden");
          refreshQuicklinks();
        }
      });
    });
  }
  refreshQuicklinks();

  // --- FRAKTIONS-AUFGABEN (TO-DOS OHNE FORMELLEN ANTRAG) ---
  async function refreshHomeTasks() {
    const listEl = el("homeTasksList");
    const badgeEl = el("homeTasksBadge");
    if (!listEl) return;
    try {
      const r = await fetch("/api/tasks");
      if (!r.ok) return;
      const d = await r.json();
      const items = d.items || [];
      const openCount = items.filter((t) => !t.done).length;
      if (badgeEl) badgeEl.textContent = `${openCount} offen`;
      if (el("homeKpiTasks")) el("homeKpiTasks").textContent = String(openCount);
      if (!items.length) {
        listEl.innerHTML = `<div class="helper-text" style="margin:0;">Noch keine offenen Fraktions-Aufgaben — tragen Sie oben schnell Aufgaben aus der Fraktionssitzung ein.</div>`;
        return;
      }
      listEl.innerHTML = items
        .slice(0, 12)
        .map((t) => {
          const subBits = [
            t.assignee ? escapeHtml(t.assignee) : "",
            t.due_date ? `Fällig: ${escapeHtml(formatDateDe(t.due_date))}` : "",
          ].filter(Boolean);
          return `<div class="task-item-row ${t.done ? "is-done" : ""}">
            <label style="display:flex;align-items:flex-start;gap:10px;flex:1;cursor:pointer;margin:0;">
              <input type="checkbox" data-task-toggle="${t.id}" ${t.done ? "checked" : ""} style="margin-top:3px;" />
              <span class="task-item-copy">
                <span class="task-item-text">${escapeHtml(t.title)}</span>
                ${subBits.length ? `<span class="task-item-sub">${subBits.join(" · ")}</span>` : ""}
              </span>
            </label>
            <button type="button" class="btn-remove" data-task-del="${t.id}" title="Aufgabe löschen" aria-label="Aufgabe löschen">&times;</button>
          </div>`;
        })
        .join("");
      listEl.querySelectorAll("[data-task-toggle]").forEach((cb) => {
        cb.addEventListener("change", async () => {
          const tid = cb.getAttribute("data-task-toggle");
          await fetch(`/api/tasks/${tid}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ done: cb.checked }),
          });
          refreshHomeTasks();
        });
      });
      listEl.querySelectorAll("[data-task-del]").forEach((db) => {
        db.addEventListener("click", async () => {
          const tid = db.getAttribute("data-task-del");
          const removed = items.find((x) => String(x.id) === String(tid));
          await fetch(`/api/tasks/${tid}`, { method: "DELETE" });
          await refreshHomeTasks();
          if (removed && typeof showUndoToast === "function") {
            showUndoToast(`Aufgabe „${removed.title}“ gelöscht`, async () => {
              const rNew = await fetch("/api/tasks", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  title: removed.title,
                  assignee: removed.assignee || "",
                  due_date: removed.due_date || "",
                }),
              });
              if (rNew.ok && removed.done) {
                const created = await rNew.json().catch(() => null);
                if (created && created.id) {
                  await fetch(`/api/tasks/${created.id}`, {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ done: true }),
                  });
                }
              }
              await refreshHomeTasks();
            });
          }
        });
      });
    } catch (_) {}
  }

  if (el("btnAddHomeTask")) {
    el("btnAddHomeTask").addEventListener("click", () => {
      const title = (el("homeTaskTitle")?.value || "").trim();
      if (!title) {
        if (el("homeTaskTitle")) el("homeTaskTitle").focus();
        return;
      }
      withBusyButton(el("btnAddHomeTask"), "Speichere …", async () => {
        const r = await fetch("/api/tasks", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title,
            assignee: (el("homeTaskAssignee")?.value || "").trim(),
            due_date: (el("homeTaskDue")?.value || "").trim(),
          }),
        });
        if (r.ok) {
          if (el("homeTaskTitle")) el("homeTaskTitle").value = "";
          if (el("homeTaskAssignee")) el("homeTaskAssignee").value = "";
          if (el("homeTaskDue")) el("homeTaskDue").value = "";
          await refreshHomeTasks();
        }
      });
    });
  }
  if (el("btnKpiOpenTasks")) {
    el("btnKpiOpenTasks").addEventListener("click", () => {
      if (el("homeTaskAddDetails")) el("homeTaskAddDetails").open = true;
      if (el("homeTasksCard")) el("homeTasksCard").scrollIntoView({ behavior: "smooth", block: "center" });
      if (el("homeTaskTitle")) el("homeTaskTitle").focus();
    });
  }
  bindEnter("homeTaskTitle", "btnAddHomeTask");
  refreshHomeTasks();

  // --- 1-KLICK MUSTER-FRAKTION LADEN ---
  if (el("btnLoadDemoShowcase")) {
    el("btnLoadDemoShowcase").addEventListener("click", () => {
      withBusyButton(el("btnLoadDemoShowcase"), "Lade Muster-Fraktion …", async () => {
        const r = await fetch("/api/demo/seed-showcase", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ force: true }),
        });
        const d = await r.json().catch(() => ({}));
        const msgEl = el("quickSetupMsg");
        if (msgEl) {
          msgEl.textContent = d.message || "Muster-Fraktion geladen ✓";
          msgEl.classList.remove("hidden", "error");
        }
        if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
        if (typeof refreshCalendarView === "function") refreshCalendarView();
        if (typeof refreshTrackerList === "function") refreshTrackerList();
        if (typeof refreshContacts === "function") refreshContacts();
        if (typeof refreshHomeTasks === "function") refreshHomeTasks();
      });
    });
  }

  // --- 1-KLICK PER E-MAIL ÖFFNEN (VERKNÜPFT MIT KONTAKTBUCH: RATSBÜRO & FRAKTION) ---
  function getRatsbueroEmail() {
    const list = cachedContacts || [];
    const exact = list.find(
      (c) => c.email && c.category === "verwaltung" && /ratsb|sitzung|gremien/i.test(`${c.name} ${c.role_or_department}`)
    );
    if (exact) return exact.email;
    const anyAdmin = list.find((c) => c.email && c.category === "verwaltung");
    return anyAdmin ? anyAdmin.email : "";
  }

  function getFactionEmails() {
    const list = cachedContacts || [];
    return list
      .filter((c) => c.email && (c.category === "fraktion" || c.category === "sachkundig"))
      .map((c) => c.email.trim())
      .filter(Boolean)
      .join(",");
  }

  function markdownToPlainMailText(md) {
    return String(md || "")
      .replace(/\r\n/g, "\n")
      .replace(/^#{1,4}\s+(.+)$/gm, (_, h) => h.trim().toUpperCase())
      .replace(/^\s*---\s*$/gm, "────────────────────────────────────────")
      .replace(/\*\*([^*]+)\*\*/g, "$1")
      .replace(/\*([^*]+)\*/g, "$1")
      .replace(/`([^`]+)`/g, "$1")
      .replace(/^>\s?/gm, "» ")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  }

  function openMailClient({ to = "", subject = "", body = "" }) {
    const cleanBody = markdownToPlainMailText(body);
    const encTo = encodeURIComponent(to).replace(/%2C/g, ",");
    const encSubj = encodeURIComponent(subject);
    const prefix = `mailto:${encTo}?subject=${encSubj}&body=`;
    const maxHrefBytes = 1900; // Sicher unter dem Windows-/Outlook-Limit (~2.048 Zeichen)

    let finalBody = cleanBody;
    let href = prefix + encodeURIComponent(finalBody);
    if (href.length > maxHrefBytes) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(cleanBody).catch(() => {});
      }
      const notice =
        "\n\n[Hinweis: Vollständiger Text wurde automatisch in Ihre Zwischenablage kopiert — bitte mit Strg+V einfügen oder Word-Datei (.docx) anhängen.]";
      let cut = Math.min(cleanBody.length, 750);
      while (cut > 120 && (prefix + encodeURIComponent(cleanBody.slice(0, cut) + notice)).length > maxHrefBytes) {
        cut -= 60;
      }
      finalBody = cleanBody.slice(0, cut).trim() + notice;
      href = prefix + encodeURIComponent(finalBody);
      showGlobalToast("Langer E-Mail-Text wurde vollständig in Ihre Zwischenablage kopiert (Strg+V im E-Mail-Programm).");
    }
    window.location.href = href;
  }

  if (el("btnEmailDraft")) {
    el("btnEmailDraft").addEventListener("click", () => {
      if (state.editMode) syncInlineViewerToState();
      const docKey = state.activeDocTab || state.activeDoc || "pruefantrag";
      const rawTxt = state.currentResult?.documents?.[docKey] || "";
      const topic = state.currentResult?.meta?.topic || el("topicInput")?.value.trim() || "Antrag der Fraktion";
      const faction = el("factionInput")?.value.trim() || "Fraktion";
      runWithSubmissionGuard(rawTxt, state.currentResult?.sources, (cleanTxt) => {
        openMailClient({
          to: getRatsbueroEmail(),
          subject: `${faction}: ${topic}`,
          body: cleanTxt || `Sehr geehrte Damen und Herren,\n\nanbei übersenden wir unseren Antrag zum Thema „${topic}“.\n\nMit freundlichen Grüßen\n${faction}`,
        });
      });
    });
  }

  // --- 1-KLICK FRAKTIONSSITZUNG VORBEREITEN (MONTAGABEND-TAGESORDNUNG ALS .DOCX ODER RUNDMAIL) ---
  async function buildFactionMeetingMarkdown() {
    const [rWeek, rSess] = await Promise.all([fetch("/api/overview/week"), fetch("/api/calendar/sessions")]);
    const week = rWeek.ok ? await rWeek.json() : {};
    const sessions = rSess.ok ? ((await rSess.json()).items || []) : [];
    const ps = week.profile_summary || {};
    const city = ps.city || el("cityInput")?.value.trim() || "Kommune";
    const council = ps.council_type || el("councilSelect")?.value.trim() || "Rat der Stadt";
    const faction = ps.faction_name || el("factionInput")?.value.trim() || "Ratsfraktion";
    const upcoming = sessions.filter((s) => s.days_until_session === null || s.days_until_session >= 0).slice(0, 3);
    const drafts = week.open_drafts || [];
    const dueMotions = week.due_motions || [];
    const tasks = week.open_tasks || [];

    const lines = [
      `# Einladung & Tagesordnung zur Fraktionssitzung`,
      `**${faction} im ${council} ${city}**`,
      "",
      "## TOP 1: Vorbereitung der kommenden Rats- und Ausschusssitzungen",
    ];
    if (!upcoming.length) {
      lines.push("- Aktuell sind keine kommenden Gremiensitzungen im Kalender eingetragen.");
    } else {
      for (const s of upcoming) {
        lines.push(`- **${formatDateDe(s.session_date, true)} (${s.start_time || "18:00"} Uhr): ${s.title}**${s.attendance_notes ? ` — ${s.attendance_notes}` : ""}`);
        for (const ag of s.agenda_items || []) {
          if (ag.is_non_public) {
            lines.push(`  - ${ag.top || "TOP"} [Nichtöffentlich § 30 GO]: Vertraulicher Beratungspunkt (nur für Berechtigte in der Sitzung)`);
          } else {
            lines.push(`  - ${ag.top || "TOP"}: ${ag.title}${ag.ref ? ` (${ag.ref})` : ""} — Votum: **${ag.position || "Offen"}**${ag.speaker ? ` · Redner/in: ${ag.speaker}` : ""}`);
          }
        }
      }
    }

    lines.push("", "## TOP 2: Beratung & Freigabe eigener Anträge und Anfragen");
    if (!drafts.length) {
      lines.push("- Keine offenen Antragsentwürfe zur Freigabe vorgemerkt.");
    } else {
      for (const m of drafts) {
        lines.push(`- **${m.motion_type || "Antrag"}: ${m.title}** (Status: ${m.status}${m.committee ? ` · ${m.committee}` : ""}${m.owner ? ` · Vorbereitung: ${m.owner}` : ""})`);
      }
    }

    lines.push("", "## TOP 3: Offene Aufgaben & fällige Wiedervorlagen");
    if (!tasks.length && !dueMotions.length) {
      lines.push("- Alle Aufgaben aus der letzten Fraktionssitzung sind erledigt.");
    } else {
      for (const t of tasks) {
        lines.push(`- Aufgabe: **${t.title}**${t.assignee ? ` (${t.assignee})` : ""}${t.due_date ? ` — bis ${formatDateDe(t.due_date)}` : ""}`);
      }
      for (const dm of dueMotions) {
        lines.push(`- Wiedervorlage prüfen: **${dm.title}** (${dm.reference || dm.status}) — Sachstand bei der Verwaltung abfragen`);
      }
    }

    lines.push("", "## TOP 4: Berichte aus den Fachausschüssen & Verschiedenes", "- Kurze Rückmeldungen aus Gesprächen vor Ort, Vereinen und Bürgerschaft.");
    return { markdown: lines.join("\n"), meta: { city, council_type: council, faction_name: faction, topic: "Einladung zur Fraktionssitzung" } };
  }

  ["btnPrepFactionMeeting", "btnPrepFactionMeetingCal"].forEach((bid) => {
    if (el(bid)) {
      el(bid).addEventListener("click", () => {
        withBusyButton(el(bid), "Erstelle Word …", async () => {
          const doc = await buildFactionMeetingMarkdown();
          await triggerDocxDownload(doc.markdown, doc.meta, "fraktionssitzung-einladung");
        });
      });
    }
  });

  ["btnMailFactionMeeting", "btnMailFactionMeetingCal"].forEach((bid) => {
    if (el(bid)) {
      el(bid).addEventListener("click", async () => {
        const doc = await buildFactionMeetingMarkdown();
        openMailClient({
          to: getFactionEmails(),
          subject: `${doc.meta.faction_name}: Einladung & Tagesordnung zur Fraktionssitzung`,
          body: doc.markdown,
        });
      });
    }
  });

  // --- 1-KLICK BEISPIELE IN „SCHREIBEN & PRÜFEN“ ---
  const EXAMPLE_ANTRAEGE = {
    tempo30: {
      topic: "Sichere Querungshilfe & Tempo 30 vor der Grundschule West",
      context: "Elternbeirat und Anwohnerschaft melden regelmäßig gefährliche Überholmanöver und fehlende Querungsmöglichkeiten zu Unterrichtsbeginn.",
    },
    toiletten: {
      topic: "Verbindlicher Sanierungs- und Hygieneplan für die Schultoiletten an allen Grundschulen",
      context: "Mehrere Schulpflegschaften berichten über defekte Sanitäranlagen und unklare Zuständigkeiten bei Reparaturen.",
    },
    brunnen: {
      topic: "Trinkwasserbrunnen und Beschattung am Bahnhofsvorplatz sowie auf Spielplätzen",
      context: "Prüfung technisch geeigneter Standorte unter Nutzung des Landesförderprogramms Klimaanpassung (bis zu 80 % Förderquote).",
    },
  };
  document.querySelectorAll("[data-example-antrag]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const ex = EXAMPLE_ANTRAEGE[chip.getAttribute("data-example-antrag")];
      if (!ex) return;
      if (el("topicInput")) el("topicInput").value = ex.topic;
      if (el("contextInput")) el("contextInput").value = ex.context;
      if (el("btnGenerate")) el("btnGenerate").focus();
    });
  });

  const EXAMPLE_VORLAGEN = {
    kita: {
      title: "Neubau Kita Süd – Kostenfortschreibung und Nachtragshaushalt",
      ref: "DS 0223/2026",
      text: "Beschlussvorschlag:\nDer Rat beschließt die überplanmäßige Mittelbereitstellung in Höhe von 420.000 EUR im Produktkonto 0601.785100 für den Neubau der 4-gruppigen Kita Süd. Die Vergabe soll bis zum 15.02.2027 erfolgen.\n\nSachverhalt & Finanzielle Auswirkungen:\nAufgrund gestiegener Baukosten für Dach- und Heizungstechnik erhöht sich das Gesamtvolumen von 3,40 Mio. EUR auf 3,82 Mio. EUR (+12,4 %). Die Deckung soll aus allgemeinen Rücklagen erfolgen. Laufende Folgekosten für Betrieb und Wartung ab 2027 werden nachgereicht. Alternativen zur Bauausführung wurden aufgrund des engen Zeitplans nicht gesondert ausgeschrieben.",
    },
    parken: {
      title: "Anpassung der Parkgebührenordnung im Innenstadtbereich",
      ref: "DS 0219/2026",
      text: "Beschlussvorschlag:\nDie Gebühren in Parkzone I (Ortskern / Marktplatz) werden zum 01.04.2027 von 1,00 EUR auf 2,00 EUR je Stunde angehoben. Die bisherige kostenfreie Kurzzeitparkregelung (15 Minuten Brötchentaste) entfällt.\n\nFinanzielle Auswirkungen:\nDie Verwaltung rechnet mit Mehreinnahmen von rund 95.000 EUR jährlich im Produktkonto 1201.432100. Eine vorherige Anhörung des Einzelhandelsverbands und des Seniorenbeirats hat noch nicht stattgefunden.",
    },
  };
  document.querySelectorAll("[data-example-vorlage]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const ex = EXAMPLE_VORLAGEN[chip.getAttribute("data-example-vorlage")];
      if (!ex) return;
      if (el("vorlageTitleInput")) el("vorlageTitleInput").value = ex.title;
      if (el("vorlageRefInput")) el("vorlageRefInput").value = ex.ref;
      if (el("vorlageTextInput")) el("vorlageTextInput").value = ex.text;
      if (el("btnAnalyzeVorlage")) el("btnAnalyzeVorlage").focus();
    });
  });

  const EXAMPLE_BUERGER = {
    schulweg:
      "Guten Tag, mein Name ist Petra Hoffmann aus der Nordstraße 18 (Tel. 0171 9988123, petra.hoffmann@example.de). Jeden Morgen gegen 7:45 Uhr rasen Autos an der Grundschule West vorbei, ohne dass die Kinder sicher über die Straße kommen. Hat der Stadtrat hierzu endlich etwas unternommen oder wann passiert etwas?",
    baenke:
      "Sehr geehrte Ratsfraktion, ich bin Karl-Heinz Becker aus der Marktstraße 4 (kh.becker@example.de). Wir älteren Bürgerinnen und Bürger verstehen nicht, warum am Marktplatz Sitzbänke abgebaut werden sollen und es im Sommer kaum Schatten oder Trinkwasser gibt. Wie steht Ihre Fraktion dazu?",
  };
  document.querySelectorAll("[data-example-buerger]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const txt = EXAMPLE_BUERGER[chip.getAttribute("data-example-buerger")];
      if (!txt) return;
      if (el("citizenInquiryInput")) el("citizenInquiryInput").value = txt;
      if (el("btnDraftCitizen")) el("btnDraftCitizen").focus();
    });
  });

  if (el("btnEmailFollowup")) {
    el("btnEmailFollowup").addEventListener("click", () => {
      const md = state.currentFollowup?.markdown || "";
      const subj = state.currentFollowup?.meta?.topic || "Sachstandsanfrage / Mitteilung der Fraktion";
      openMailClient({
        to: getRatsbueroEmail(),
        subject: subj,
        body: md,
      });
    });
  }

  if (el("btnEmailRatssaal")) {
    el("btnEmailRatssaal").addEventListener("click", () => {
      if (!activeRatssaalSession) return;
      const s = activeRatssaalSession;
      const hasNo = (s.agenda_items || []).some((ag) => ag.is_non_public);
      const councilOnlyEmails = (cachedContacts || [])
        .filter((c) => c.email && c.category === "fraktion")
        .map((c) => c.email.trim())
        .filter(Boolean)
        .join(",");
      const lines = [
        `Sitzungsvorbereitung: ${s.title}`,
        `Datum: ${formatDateDe(s.session_date, true)} um ${s.start_time || "18:00"} Uhr${s.location ? ` · Ort: ${s.location}` : ""}`,
        s.attendance_notes ? `Teilnahme / Vertretung: ${s.attendance_notes}` : "",
        "",
        "Tagesordnung & Fraktionslinie:",
        ...(s.agenda_items || []).map((ag) =>
          ag.is_non_public
            ? `- ${ag.top || "TOP"} [Nichtöffentlich § 30 GO]: Vertraulicher Beratungspunkt (Details zum Schutz der Verschwiegenheitspflicht nicht per E-Mail)`
            : `- ${ag.top || "TOP"}: ${ag.title}${ag.ref ? ` (${ag.ref})` : ""} -> ${ag.position}${ag.speaker ? ` | Redner/in: ${ag.speaker}` : ""}${ag.notes ? ` | ${ag.notes}` : ""}`
        ),
        hasNo ? "\nHinweis (§ 30 GO): Nichtöffentliche Beratungspunkte wurden in dieser E-Mail automatisch gekürzt." : "",
      ].filter((x) => x !== undefined && x !== "");
      openMailClient({
        to: hasNo ? (councilOnlyEmails || getFactionEmails()) : getFactionEmails(),
        subject: `Sitzungsvorbereitung: ${s.title} (${formatDateDe(s.session_date)})`,
        body: lines.join("\n"),
      });
    });
  }

  if (el("btnEmailCitizen")) {
    el("btnEmailCitizen").addEventListener("click", () => {
      if (!state.currentCitizenResult) return;
      const d = state.currentCitizenResult;
      const subj = d.subject || (d.meta && d.meta.domain_title ? `Rückmeldung zu Ihrem Anliegen: ${d.meta.domain_title}` : "Rückmeldung Ihrer Ratsfraktion");
      openMailClient({
        to: "",
        subject: subj,
        body: d.reply_markdown || "",
      });
    });
  }

  // --- GLOBALE FRAKTIONS-SCHNELLSUCHE (STRG + K) ---
  let globalSearchCache = null;
  async function loadGlobalSearchData() {
    try {
      const [rMot, rSess, rLib, rCnt] = await Promise.all([
        fetch("/api/tracker"),
        fetch("/api/calendar/sessions"),
        fetch("/api/library"),
        fetch("/api/contacts"),
      ]);
      globalSearchCache = {
        motions: rMot.ok ? ((await rMot.json()).items || []) : [],
        sessions: rSess.ok ? ((await rSess.json()).items || []) : [],
        library: rLib.ok ? ((await rLib.json()).items || []) : [],
        contacts: rCnt.ok ? ((await rCnt.json()).items || []) : [],
      };
    } catch (_) {
      globalSearchCache = { motions: [], sessions: [], library: [], contacts: [] };
    }
  }

  function closeGlobalSearch() {
    if (el("globalSearchOverlay")) el("globalSearchOverlay").classList.add("hidden");
  }

  function renderGlobalSearchResults() {
    const box = el("globalSearchResults");
    if (!box) return;
    if (!globalSearchCache) {
      box.innerHTML = `<div class="helper-text">Durchsuche Fraktions-Arbeitsplatz …</div>`;
      return;
    }
    const q = (el("globalSearchInput")?.value || "").trim().toLowerCase();
    const match = (str) => !q || String(str || "").toLowerCase().includes(q);
    const groups = [];

    const mHits = globalSearchCache.motions
      .filter((m) => match(`${m.title} ${m.motion_type} ${m.committee} ${m.owner} ${m.reference} ${m.notes}`))
      .slice(0, q ? 6 : 2);
    if (mHits.length) {
      groups.push(
        `<div class="gs-group-label">Unsere Anträge (${mHits.length})</div>` +
          mHits
            .map(
              (m) => `<button type="button" class="gs-hit-row" data-gs-kind="motion" data-gs-id="${m.id}">
                <span class="badge-subtle">${escapeHtml(m.motion_type)}</span>
                <strong class="gs-hit-title">${escapeHtml(m.title)}</strong>
                <span class="gs-hit-meta">${escapeHtml(m.status)}${m.committee ? ` · ${escapeHtml(m.committee)}` : ""}</span>
              </button>`
            )
            .join("")
      );
    }

    const sHits = [];
    for (const s of globalSearchCache.sessions) {
      if (match(`${s.title} ${s.location} ${s.attendance_notes}`)) {
        sHits.push({ sid: s.id, badge: formatDateDe(s.session_date), title: s.title, meta: `${(s.agenda_items || []).length} TOPs` });
      }
      for (const ag of s.agenda_items || []) {
        if (q && match(`${ag.top} ${ag.title} ${ag.ref} ${ag.speaker} ${ag.notes}`)) {
          sHits.push({ sid: s.id, badge: `${s.title} · ${ag.top || "TOP"}`, title: ag.title, meta: `${ag.position || "Offen"}${ag.speaker ? ` · ${ag.speaker}` : ""}` });
        }
      }
    }
    const sTop = sHits.slice(0, q ? 6 : 2);
    if (sTop.length) {
      groups.push(
        `<div class="gs-group-label">Sitzungen &amp; Tagesordnung (${sTop.length})</div>` +
          sTop
            .map(
              (sh) => `<button type="button" class="gs-hit-row" data-gs-kind="session" data-gs-id="${sh.sid}">
                <span class="cite-pill">${escapeHtml(sh.badge)}</span>
                <strong class="gs-hit-title">${escapeHtml(sh.title)}</strong>
                <span class="gs-hit-meta">${escapeHtml(sh.meta)}</span>
              </button>`
            )
            .join("")
      );
    }

    const lHits = globalSearchCache.library
      .filter((d) => match(`${d.title} ${d.excerpt || ""} ${d.reference || ""} ${d.paper_type || ""}`))
      .slice(0, q ? 6 : 2);
    if (lHits.length) {
      groups.push(
        `<div class="gs-group-label">Unterlagen &amp; Haushalt (${lHits.length})</div>` +
          lHits
            .map(
              (d) => `<button type="button" class="gs-hit-row" data-gs-kind="library" data-gs-q="${escapeHtml(d.title)}">
                <span class="${d.is_budget ? "open-pill" : "cite-pill"}">${d.is_budget ? "Haushalt" : "Unterlage"}</span>
                <strong class="gs-hit-title">${escapeHtml(d.title)}</strong>
                <span class="gs-hit-meta">${escapeHtml(d.city || "")}</span>
              </button>`
            )
            .join("")
      );
    }

    const cHits = globalSearchCache.contacts
      .filter((c) => match(`${c.name} ${c.role_or_department} ${c.committee} ${c.email} ${c.phone} ${c.notes}`))
      .slice(0, q ? 5 : 2);
    if (cHits.length) {
      groups.push(
        `<div class="gs-group-label">Kontakte (${cHits.length})</div>` +
          cHits
            .map(
              (c) => `<button type="button" class="gs-hit-row" data-gs-kind="contact" data-gs-q="${escapeHtml(c.name)}">
                <span class="badge-subtle">${escapeHtml(c.role_or_department || "Kontakt")}</span>
                <strong class="gs-hit-title">${escapeHtml(c.name)}</strong>
                <span class="gs-hit-meta">${escapeHtml(c.phone || c.email || c.committee || "")}</span>
              </button>`
            )
            .join("")
      );
    }

    if (!groups.length) {
      box.innerHTML = `<div class="helper-text" style="padding:10px 4px;">Keine Treffer zu „${escapeHtml(q)}“ gefunden.</div>`;
      return;
    }

    box.innerHTML = groups.join("");
    box.querySelectorAll(".gs-hit-row").forEach((row) => {
      row.addEventListener("click", () => {
        const kind = row.getAttribute("data-gs-kind");
        const id = row.getAttribute("data-gs-id");
        const qStr = row.getAttribute("data-gs-q") || "";
        closeGlobalSearch();
        if (kind === "motion") {
          if (el("trSearchInput")) el("trSearchInput").value = "";
          activateMode("tracker");
          setTimeout(() => {
            const card = document.getElementById(`tr-card-${id}`);
            if (card) {
              card.scrollIntoView({ behavior: "smooth", block: "center" });
              card.classList.add("highlight");
              setTimeout(() => card.classList.remove("highlight"), 2000);
            }
          }, 180);
        } else if (kind === "session") {
          activateMode("kalender");
          setTimeout(() => {
            const card = document.getElementById(`cal-session-${id}`);
            if (card) {
              if (card.tagName === "DETAILS") card.open = true;
              card.scrollIntoView({ behavior: "smooth", block: "center" });
            }
          }, 180);
        } else if (kind === "library") {
          if (el("libSearch")) el("libSearch").value = qStr;
          activateMode("bibliothek");
        } else if (kind === "contact") {
          if (el("cntSearchInput")) el("cntSearchInput").value = qStr;
          activateMode("kontakte");
        }
      });
    });
  }

  async function openGlobalSearch() {
    if (!el("globalSearchOverlay")) return;
    el("globalSearchOverlay").classList.remove("hidden");
    if (el("globalSearchInput")) {
      el("globalSearchInput").value = "";
      setTimeout(() => el("globalSearchInput").focus(), 40);
    }
    renderGlobalSearchResults();
    await loadGlobalSearchData();
    renderGlobalSearchResults();
  }

  if (el("btnGlobalSearch")) el("btnGlobalSearch").addEventListener("click", openGlobalSearch);
  if (el("btnCloseGlobalSearch")) el("btnCloseGlobalSearch").addEventListener("click", closeGlobalSearch);
  if (el("globalSearchOverlay")) {
    el("globalSearchOverlay").addEventListener("click", (ev) => {
      if (ev.target === el("globalSearchOverlay")) closeGlobalSearch();
    });
  }
  if (el("globalSearchInput")) {
    el("globalSearchInput").addEventListener("input", renderGlobalSearchResults);
  }
  document.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") {
      if (el("appShell") && !el("appShell").classList.contains("hidden")) {
        ev.preventDefault();
        openGlobalSearch();
      }
    } else if (ev.key === "Escape" && el("globalSearchOverlay") && !el("globalSearchOverlay").classList.contains("hidden")) {
      closeGlobalSearch();
    }
  });

  // Live-Aktualisierung bei Demo-Rollenwechsel (§ 30 GO Rollenvorschau)
  window.addEventListener("ratundtat:demo-role-changed", async (ev) => {
    const role = (ev && ev.detail && ev.detail.role) || "vorsitz";
    globalSearchCache = null;
    if (typeof refreshWeeklyOverview === "function") refreshWeeklyOverview();
    if (typeof refreshCalendarView === "function") await refreshCalendarView();
    if (typeof refreshLibrary === "function") await refreshLibrary();
    if (activeRatssaalSession && el("ratssaalOverlay") && !el("ratssaalOverlay").classList.contains("hidden")) {
      try {
        const r = await fetch("/api/calendar/sessions");
        if (r.ok) {
          const d = await r.json();
          const upd = (d.items || []).find((x) => Number(x.id) === Number(activeRatssaalSession.id));
          if (upd) openRatssaalModal(upd);
        }
      } catch (_) {}
    }
    showGlobalToast(
      role === "sachkundig"
        ? "Rollenvorschau: Sachkundige Bürgerin aktiv — nichtöffentliche Punkte & Unterlagen (§ 30 GO) sind ausgeblendet."
        : "Rollenvorschau: Fraktionsvorsitz aktiv — alle öffentlichen und nichtöffentlichen (§ 30 GO) Punkte sichtbar."
    );
  });
}

document.addEventListener("DOMContentLoaded", init);
