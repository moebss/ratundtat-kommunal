"""Kommunalrechtliche Wissensbasis (16 Bundesländer), Zuständigkeitsprüfung & Förderquellen."""

from __future__ import annotations
from typing import Any, Dict, List

BUNDESLAENDER: Dict[str, Dict[str, Any]] = {
    "NW": {
        "code": "NW",
        "name": "Nordrhein-Westfalen",
        "law_short": "GO NRW",
        "law_title": "Gemeindeordnung für das Land Nordrhein-Westfalen (GO NRW)",
        "kreis_law": "Kreisordnung für das Land Nordrhein-Westfalen (KrO NRW)",
        "motion_basis": "§ 48 Abs. 1 GO NRW i.V.m. der Geschäftsordnung des Rates (Aufnahme von Verhandlungsgegenständen auf Antrag einer Fraktion)",
        "inquiry_basis": "§ 55 Abs. 1 GO NRW i.V.m. der Geschäftsordnung (Unterrichtungs- und Auskunftsrecht gegenüber der Verwaltung)",
        "budget_basis": "§ 75 ff. GO NRW (Haushaltswirtschaft, Grundsatz der Sparsamkeit und Wirtschaftlichkeit)",
        "source_url": "https://recht.nrw.de",
        "councils": ["Rat der Stadt", "Gemeinderat", "Kreistag", "Bezirksvertretung"],
    },
    "BY": {
        "code": "BY",
        "name": "Bayern",
        "law_short": "BayGO",
        "law_title": "Gemeindeordnung für den Freistaat Bayern (BayGO)",
        "kreis_law": "Landkreisordnung für den Freistaat Bayern (LKrO)",
        "motion_basis": "Art. 46 Abs. 2 BayGO i.V.m. der Geschäftsordnung des Gemeinderats/Stadtrats (Behandlung von Anträgen aus der Mitte des Gremiums)",
        "inquiry_basis": "Art. 30 Abs. 3 und Art. 46 BayGO i.V.m. der Geschäftsordnung (Überwachungs- und Fragerecht der Gemeinderatsmitglieder)",
        "budget_basis": "Art. 61 ff. BayGO (Haushaltsgrundsätze und Deckungsfähigkeit)",
        "source_url": "https://www.gesetze-bayern.de",
        "councils": ["Stadtrat", "Marktgemeinderat", "Gemeinderat", "Kreistag", "Bezirksausschuss"],
    },
    "BW": {
        "code": "BW",
        "name": "Baden-Württemberg",
        "law_short": "GemO BW",
        "law_title": "Gemeindeordnung für Baden-Württemberg (GemO)",
        "kreis_law": "Landkreisordnung für Baden-Württemberg (LKrO BW)",
        "motion_basis": "§ 34 Abs. 1 S. 4 GemO BW (Verhandlungsgegenstand auf Antrag einer Fraktion oder eines Sechstels der Gemeinderäte)",
        "inquiry_basis": "§ 24 Abs. 3 und Abs. 4 GemO BW (Unterrichtungsanspruch sowie Fragerecht einzelner Gemeinderäte und Fraktionen)",
        "budget_basis": "§ 77 ff. GemO BW (Allgemeine Haushaltsgrundsätze)",
        "source_url": "https://www.landesrecht-bw.de",
        "councils": ["Gemeinderat", "Kreistag", "Ortschaftsrat", "Bezirksbeirat"],
    },
    "NI": {
        "code": "NI",
        "name": "Niedersachsen",
        "law_short": "NKomVG",
        "law_title": "Niedersächsisches Kommunalverfassungsgesetz (NKomVG)",
        "kreis_law": "Niedersächsisches Kommunalverfassungsgesetz (NKomVG)",
        "motion_basis": "§ 56 S. 1 NKomVG (Recht jeder Fraktion und Gruppe, zu verlangen, dass ein Gegenstand auf die Tagesordnung gesetzt wird)",
        "inquiry_basis": "§ 56 S. 2 NKomVG i.V.m. der Geschäftsordnung (Auskunftsrecht jeder/jedes Abgeordneten in Angelegenheiten der Kommune)",
        "budget_basis": "§ 110 ff. NKomVG (Kommunale Haushaltswirtschaft)",
        "source_url": "https://voris.wolterskluwer-online.de",
        "councils": ["Rat der Stadt", "Rat der Gemeinde", "Kreistag", "Stadtbezirksrat", "Ortsrat"],
    },
    "HE": {
        "code": "HE",
        "name": "Hessen",
        "law_short": "HGO",
        "law_title": "Hessische Gemeindeordnung (HGO)",
        "kreis_law": "Hessische Landkreisordnung (HKO)",
        "motion_basis": "§ 58 Abs. 1 und § 36a HGO i.V.m. der Geschäftsordnung (Antragsrecht der Fraktionen in der Gemeindevertretung/Stadtverordnetenversammlung)",
        "inquiry_basis": "§ 50 Abs. 2 HGO (Überwachung der Verwaltung durch Anfragen und Akteneinsichtsausschüsse)",
        "budget_basis": "§ 92 ff. HGO (Grundsätze der Haushaltsführung)",
        "source_url": "https://www.rv.hessenrecht.hessen.de",
        "councils": ["Stadtverordnetenversammlung", "Gemeindevertretung", "Kreistag", "Ortsbeirat"],
    },
    "SN": {
        "code": "SN",
        "name": "Sachsen",
        "law_short": "SächsGemO",
        "law_title": "Sächsische Gemeindeordnung (SächsGemO)",
        "kreis_law": "Sächsische Landkreisordnung (SächsLKrO)",
        "motion_basis": "§ 36 Abs. 5 SächsGemO (Aufnahme auf die Tagesordnung auf Verlangen einer Fraktion oder mindestens eines Fünftels der Gemeinderäte)",
        "inquiry_basis": "§ 28 Abs. 5 und Abs. 6 SächsGemO (Auskunfts- und Fragerecht der Gemeinderäte gegenüber dem Bürgermeister)",
        "budget_basis": "§ 72 ff. SächsGemO (Allgemeine Haushaltsgrundsätze)",
        "source_url": "https://www.revosax.sachsen.de",
        "councils": ["Stadtrat", "Gemeinderat", "Kreistag", "Ortschaftsrat", "Stadtbezirksbeirat"],
    },
    "RP": {
        "code": "RP",
        "name": "Rheinland-Pfalz",
        "law_short": "GemO RLP",
        "law_title": "Gemeindeordnung Rheinland-Pfalz (GemO)",
        "kreis_law": "Landkreisordnung Rheinland-Pfalz (LKO)",
        "motion_basis": "§ 34 Abs. 5 GemO RLP (Beratungsgegenstand auf Antrag einer Fraktion oder eines Viertels der Ratsmitglieder)",
        "inquiry_basis": "§ 33 Abs. 1 und Abs. 3 GemO RLP (Unterrichtungs- und Fragerecht der Ratsmitglieder und Fraktionen)",
        "budget_basis": "§ 93 ff. GemO RLP (Haushaltswirtschaft)",
        "source_url": "https://landesrecht.rlp.de",
        "councils": ["Stadtrat", "Ortsgemeinderat", "Verbandsgemeinderat", "Kreistag", "Ortsbeirat"],
    },
    "SH": {
        "code": "SH",
        "name": "Schleswig-Holstein",
        "law_short": "GO SH",
        "law_title": "Gemeindeordnung für Schleswig-Holstein (GO)",
        "kreis_law": "Kreisordnung für Schleswig-Holstein (KrO)",
        "motion_basis": "§ 34 Abs. 4 GO SH (Tagesordnungspunkt auf Antrag einer Fraktion oder eines Drittels der Gemeindevertreter)",
        "inquiry_basis": "§ 30 GO SH (Unterrichtungs- und Akteneinsichtsrecht der Gemeindevertreter)",
        "budget_basis": "§ 75 ff. GO SH (Haushaltswirtschaft)",
        "source_url": "https://www.gesetze-rechtsprechung.sh.juris.de",
        "councils": ["Ratsversammlung", "Stadtvertretung", "Gemeindevertretung", "Kreistag"],
    },
    "BB": {
        "code": "BB",
        "name": "Brandenburg",
        "law_short": "BbgKVerf",
        "law_title": "Kommunalverfassung des Landes Brandenburg (BbgKVerf)",
        "kreis_law": "Kommunalverfassung des Landes Brandenburg (BbgKVerf)",
        "motion_basis": "§ 35 Abs. 2 S. 1 BbgKVerf (Aufnahme in die Tagesordnung auf Vorschlag einer Fraktion oder eines Zehntels der Gemeindevertreter)",
        "inquiry_basis": "§ 29 Abs. 1 BbgKVerf (Auskunftsrecht und Fragerecht der Gemeindevertreter)",
        "budget_basis": "§ 63 ff. BbgKVerf (Allgemeine Haushaltsgrundsätze)",
        "source_url": "https://bravors.brandenburg.de",
        "councils": ["Stadtverordnetenversammlung", "Gemeindevertretung", "Kreistag", "Ortsbeirat"],
    },
    "TH": {
        "code": "TH",
        "name": "Thüringen",
        "law_short": "ThürKO",
        "law_title": "Thüringer Kommunalordnung (ThürKO)",
        "kreis_law": "Thüringer Kommunalordnung (ThürKO)",
        "motion_basis": "§ 35 Abs. 4 ThürKO (Beratungsgegenstand auf Antrag einer Fraktion oder eines Viertels der Gemeinderatsmitglieder)",
        "inquiry_basis": "§ 22 Abs. 3 ThürKO i.V.m. der Geschäftsordnung (Überwachungs- und Auskunftsrecht des Gemeinderats)",
        "budget_basis": "§ 53 ff. ThürKO (Haushaltswirtschaft)",
        "source_url": "https://landesrecht.thueringen.de",
        "councils": ["Stadtrat", "Gemeinderat", "Kreistag", "Ortsteilrat"],
    },
    "ST": {
        "code": "ST",
        "name": "Sachsen-Anhalt",
        "law_short": "KVG LSA",
        "law_title": "Kommunalverfassungsgesetz des Landes Sachsen-Anhalt (KVG LSA)",
        "kreis_law": "Kommunalverfassungsgesetz Sachsen-Anhalt (KVG LSA)",
        "motion_basis": "§ 53 Abs. 4 S. 3 KVG LSA (Verhandlungsgegenstand auf Antrag einer Fraktion oder eines Viertels der Mitglieder)",
        "inquiry_basis": "§ 43 Abs. 3 KVG LSA (Auskunfts- und Fragerecht jedes Mitglieds der Vertretung)",
        "budget_basis": "§ 98 ff. KVG LSA (Allgemeine Haushaltsgrundsätze)",
        "source_url": "https://www.landesrecht.sachsen-anhalt.de",
        "councils": ["Stadtrat", "Gemeinderat", "Kreistag", "Ortschaftsrat"],
    },
    "MV": {
        "code": "MV",
        "name": "Mecklenburg-Vorpommern",
        "law_short": "KV M-V",
        "law_title": "Kommunalverfassung für das Land Mecklenburg-Vorpommern (KV M-V)",
        "kreis_law": "Kommunalverfassung Mecklenburg-Vorpommern (KV M-V)",
        "motion_basis": "§ 29 Abs. 1 S. 3 KV M-V (Angelegenheit auf die Tagesordnung auf Antrag einer Fraktion oder eines Viertels der Mitglieder)",
        "inquiry_basis": "§ 23 Abs. 4 KV M-V (Unterrichtungs- und Fragerecht der Mitglieder der Gemeindevertretung)",
        "budget_basis": "§ 43 ff. KV M-V (Haushaltswirtschaft)",
        "source_url": "https://www.landesrecht-mv.de",
        "councils": ["Bürgerschaft", "Stadtvertretung", "Gemeindevertretung", "Kreistag", "Ortsteilvertretung"],
    },
    "SL": {
        "code": "SL",
        "name": "Saarland",
        "law_short": "KSVG",
        "law_title": "Kommunalselbstverwaltungsgesetz (KSVG)",
        "kreis_law": "Kommunalselbstverwaltungsgesetz (KSVG)",
        "motion_basis": "§ 41 Abs. 3 KSVG (Aufnahme in die Tagesordnung auf Antrag einer Fraktion oder mindestens eines Viertels der Mitglieder)",
        "inquiry_basis": "§ 34 KSVG i.V.m. der Geschäftsordnung (Unterrichtung und Kontrolle der Verwaltung)",
        "budget_basis": "§ 82 ff. KSVG (Haushaltswirtschaft)",
        "source_url": "https://recht.saarland.de",
        "councils": ["Stadtrat", "Gemeinderat", "Kreistag", "Ortsrat", "Bezirksrat"],
    },
    "BE": {
        "code": "BE",
        "name": "Berlin",
        "law_short": "BezVG Berlin",
        "law_title": "Bezirksverwaltungsgesetz Berlin (BezVG)",
        "kreis_law": "Bezirksverwaltungsgesetz Berlin (BezVG)",
        "motion_basis": "§ 12 und § 13 BezVG i.V.m. der Geschäftsordnung der BVV (Ersuchen, Empfehlungen und Anträge der Fraktionen in der Bezirksverordnetenversammlung)",
        "inquiry_basis": "§ 11 Abs. 1 und Abs. 2 BezVG (Kleine, Große und Mündliche Anfragen der Bezirksverordneten an das Bezirksamt)",
        "budget_basis": "§ 4 Abs. 2 BezVG (Bezirkshaushaltsplan im Rahmen der Globalsummenzuweisung)",
        "source_url": "https://gesetze.berlin.de",
        "councils": ["Bezirksverordnetenversammlung (BVV)"],
    },
    "HH": {
        "code": "HH",
        "name": "Hamburg",
        "law_short": "BezVG HH",
        "law_title": "Bezirksverwaltungsgesetz Hamburg (BezVG)",
        "kreis_law": "Bezirksverwaltungsgesetz Hamburg (BezVG)",
        "motion_basis": "§ 19 und § 21 BezVG HH (Beschlüsse, Empfehlungen und Anträge in der Bezirksversammlung)",
        "inquiry_basis": "§ 24 und § 27 BezVG HH (Auskunftsrecht und Kleine/Große Anfragen an die Bezirksamtsleitung)",
        "budget_basis": "Rahmenzuweisungen der Fachbehörden an die Bezirksämter",
        "source_url": "https://www.landesrecht-hamburg.de",
        "councils": ["Bezirksversammlung"],
    },
    "HB": {
        "code": "HB",
        "name": "Bremen",
        "law_short": "BeirOG / VerfBrhv",
        "law_title": "Ortsgesetz über Beiräte und Ortsämter (BeirOG Bremen) bzw. Verfassung für die Stadt Bremerhaven (VerfBrhv)",
        "kreis_law": "Verfassung für die Stadt Bremerhaven / BeirOG",
        "motion_basis": "§ 10 BeirOG Bremen bzw. § 28 VerfBrhv (Anträge und Beschlüsse im Stadtteilbeirat bzw. in der Stadtverordnetenversammlung Bremerhaven)",
        "inquiry_basis": "§ 8 und § 15 BeirOG Bremen (Unterrichtungs-, Frage- und Akteneinsichtsrecht der Beiräte)",
        "budget_basis": "Stadtteilbezogene Globalmittel (BeirOG) bzw. Haushaltssatzung Bremerhaven",
        "source_url": "https://www.transparenz.bremen.de",
        "councils": ["Stadtteilbeirat (Bremen)", "Stadtverordnetenversammlung (Bremerhaven)"],
    },
}

CITY_STATE_HINTS: Dict[str, str] = {
    "köln": "NW", "düsseldorf": "NW", "dortmund": "NW", "essen": "NW", "duisburg": "NW",
    "bochum": "NW", "wuppertal": "NW", "bielefeld": "NW", "bonn": "NW", "münster": "NW",
    "aachen": "NW", "mönchengladbach": "NW", "gelsenkirchen": "NW", "krefeld": "NW",
    "oberhausen": "NW", "hagen": "NW", "hamm": "NW", "mülheim": "NW", "leverkusen": "NW",
    "solingen": "NW", "herne": "NW", "neuss": "NW", "paderborn": "NW", "bottrop": "NW",
    "recklinghausen": "NW", "bergisch gladbach": "NW", "remscheid": "NW", "moers": "NW",
    "siegen": "NW", "gütersloh": "NW", "kerpen": "NW", "bergheim": "NW", "hürth": "NW",
    "frechen": "NW", "brühl": "NW", "pulheim": "NW", "wesseling": "NW", "erftstadt": "NW",
    "düren": "NW", "troisdorf": "NW", "sankt augustin": "NW", " Siegburg": "NW",
    "münchen": "BY", "nürnberg": "BY", "augsburg": "BY", "regensburg": "BY", "ingolstadt": "BY",
    "fürth": "BY", "würzburg": "BY", "erlangen": "BY", "bamberg": "BY", "bayreuth": "BY",
    "landshut": "BY", "aschaffenburg": "BY", "kempten": "BY", "rosenheim": "BY", "passau": "BY",
    "stuttgart": "BW", "karlsruhe": "BW", "mannheim": "BW", "freiburg": "BW", "heidelberg": "BW",
    "ulm": "BW", "heilbronn": "BW", "pforzheim": "BW", "reutlingen": "BW", "esslingen": "BW",
    "ludwigsburg": "BW", "tübingen": "BW", "konstanz": "BW", "offenburg": "BW",
    "hannover": "NI", "braunschweig": "NI", "oldenburg": "NI", "osnabrück": "NI", "wolfsburg": "NI",
    "göttingen": "NI", "salzgitter": "NI", "hildesheim": "NI", "delmenhorst": "NI", "lüneburg": "NI",
    "celle": "NI", "wilhelmshaven": "NI",
    "frankfurt": "HE", "wiesbaden": "HE", "kassel": "HE", "darmstadt": "HE", "offenbach": "HE",
    "hanau": "HE", "gießen": "HE", "marburg": "HE", "fulda": "HE",
    "leipzig": "SN", "dresden": "SN", "chemnitz": "SN", "zwickau": "SN", "plauen": "SN", "görlitz": "SN",
    "mainz": "RP", "ludwigshafen": "RP", "koblenz": "RP", "trier": "RP", "kaiserslautern": "RP", "worms": "RP",
    "kiel": "SH", "lübeck": "SH", "flensburg": "SH", "neumünster": "SH", "norderstedt": "SH",
    "potsdam": "BB", "cottbus": "BB", "brandenburg an der havel": "BB", "frankfurt (oder)": "BB",
    "erfurt": "TH", "jena": "TH", "gera": "TH", "weimar": "TH", "gotha": "TH",
    "magdeburg": "ST", "halle": "ST", "dessau": "ST",
    "rostock": "MV", "schwerin": "MV", "neubrandenburg": "MV", "stralsund": "MV", "greifswald": "MV",
    "saarbrücken": "SL", "neunkirchen": "SL", "homburg": "SL", "völklingen": "SL",
    "berlin": "BE", "mitte": "BE", "pankow": "BE", "friedrichshain": "BE", "neukölln": "BE",
    "hamburg": "HH", "altona": "HH", "eimsbüttel": "HH", "wandsbek": "HH", "harburg": "HH",
    "bremen": "HB", "bremerhaven": "HB",
}

OPARL_PRESETS: List[Dict[str, str]] = [
    {
        "city": "Köln",
        "state": "NW",
        "label": "Stadt Köln – Ratsinformationssystem (OParl)",
        "system_url": "https://buergerinfo.stadt-koeln.de/oparl/system",
        "papers_url": "https://buergerinfo.stadt-koeln.de/oparl/system",
        "portal_url": "https://ratsinformation.stadt-koeln.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Münster",
        "state": "NW",
        "label": "Stadt Münster – Ratsinformationssystem (OParl)",
        "system_url": "https://oparl.stadt-muenster.de/system",
        "papers_url": "https://oparl.stadt-muenster.de/system",
        "portal_url": "https://www.stadt-muenster.de/sessionnet/sessionnetbi/infobi.php",
        "verified_on": "2026-12-15",
    },
    {
        "city": "München",
        "state": "BY",
        "label": "München Transparent (OParl API)",
        "system_url": "https://www.muenchen-transparent.de/oparl/v1.0",
        "papers_url": "https://www.muenchen-transparent.de/oparl/v1.0",
        "portal_url": "https://www.muenchen-transparent.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Freiburg im Breisgau",
        "state": "BW",
        "label": "Stadt Freiburg – RIS OParl",
        "system_url": "https://ris.freiburg.de/oparl",
        "papers_url": "https://ris.freiburg.de/oparl",
        "portal_url": "https://ris.freiburg.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Bochum",
        "state": "NW",
        "label": "Stadt Bochum – Ratsinfomanagement OParl",
        "system_url": "https://bochum.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://bochum.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://bochum.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Aachen",
        "state": "NW",
        "label": "Stadt Aachen – Ratsinfo OParl",
        "system_url": "https://ratsinfo.aachen.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ratsinfo.aachen.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ratsinfo.aachen.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Bonn",
        "state": "NW",
        "label": "Bundesstadt Bonn – BoRIS OParl",
        "system_url": "https://www.bonn.sitzung-online.de/public/oparl/system",
        "papers_url": "https://www.bonn.sitzung-online.de/public/oparl/system",
        "portal_url": "https://www.bonn.sitzung-online.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Essen",
        "state": "NW",
        "label": "Stadt Essen – RIS OParl",
        "system_url": "https://ris.essen.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ris.essen.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ris.essen.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Düsseldorf",
        "state": "NW",
        "label": "Landeshauptstadt Düsseldorf – Ratsinfo OParl",
        "system_url": "https://ris-oparl.itk-rheinland.de/Oparl/systems/05111000",
        "papers_url": "https://ris-oparl.itk-rheinland.de/Oparl/systems/05111000",
        "portal_url": "https://ratsinfo.duesseldorf.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Neuss",
        "state": "NW",
        "label": "Stadt Neuss – ITK Rheinland OParl",
        "system_url": "https://ris-oparl.itk-rheinland.de/Oparl/systems/05162024",
        "papers_url": "https://ris-oparl.itk-rheinland.de/Oparl/systems/05162024",
        "portal_url": "https://ratsinfo.neuss.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Krefeld",
        "state": "NW",
        "label": "Stadt Krefeld – Ratsinfo OParl",
        "system_url": "https://ris.krefeld.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ris.krefeld.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ris.krefeld.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Mönchengladbach",
        "state": "NW",
        "label": "Stadt Mönchengladbach – ITK Rheinland OParl",
        "system_url": "https://ris-oparl.itk-rheinland.de/Oparl/systems/05116000",
        "papers_url": "https://ris-oparl.itk-rheinland.de/Oparl/systems/05116000",
        "portal_url": "https://ratsinfo.moenchengladbach.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Gelsenkirchen",
        "state": "NW",
        "label": "Stadt Gelsenkirchen – Ratsinfo OParl",
        "system_url": "https://ratsinfo.gelsenkirchen.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ratsinfo.gelsenkirchen.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ratsinfo.gelsenkirchen.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Bielefeld",
        "state": "NW",
        "label": "Stadt Bielefeld – Ratsinfo OParl",
        "system_url": "https://anwendungen.bielefeld.de/webservice/oparl/v1.1/system",
        "papers_url": "https://anwendungen.bielefeld.de/webservice/oparl/v1.1/system",
        "portal_url": "https://anwendungen.bielefeld.de/ratsinfo",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Paderborn",
        "state": "NW",
        "label": "Stadt Paderborn – Ratsinfo OParl",
        "system_url": "https://paderborn.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://paderborn.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://paderborn.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Gütersloh",
        "state": "NW",
        "label": "Stadt Gütersloh – Ratsinfo OParl",
        "system_url": "https://guetersloh.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://guetersloh.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://guetersloh.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Herne",
        "state": "NW",
        "label": "Stadt Herne – Ratsinfo OParl",
        "system_url": "https://herne.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://herne.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://herne.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Hamm",
        "state": "NW",
        "label": "Stadt Hamm – Ratsinfo OParl",
        "system_url": "https://hamm.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://hamm.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://hamm.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Siegen",
        "state": "NW",
        "label": "Universitätsstadt Siegen – Ratsinfo OParl",
        "system_url": "https://siegen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://siegen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://siegen.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Kerpen",
        "state": "NW",
        "label": "Kolpingstadt Kerpen – Ratsinfo (SD.NET / OParl)",
        "system_url": "https://kerpen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://kerpen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://kerpen.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Rhein-Erft-Kreis",
        "state": "NW",
        "label": "Rhein-Erft-Kreis – Kreistagsinfo (OParl)",
        "system_url": "https://rhein-erft-kreis.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://rhein-erft-kreis.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://rhein-erft-kreis.ratsinfomanagement.net",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Frankfurt am Main",
        "state": "HE",
        "label": "Stadt Frankfurt am Main – PARLIS OParl",
        "system_url": "https://www.stvv.frankfurt.de/oparl/system",
        "papers_url": "https://www.stvv.frankfurt.de/oparl/system",
        "portal_url": "https://www.stvv.frankfurt.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Hannover",
        "state": "NI",
        "label": "Landeshauptstadt Hannover – Ratsinfo OParl",
        "system_url": "https://e-government.hannover-stadt.de/lhhsimwebdd.nsf/oparl/system",
        "papers_url": "https://e-government.hannover-stadt.de/lhhsimwebdd.nsf/oparl/system",
        "portal_url": "https://e-government.hannover-stadt.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Kiel",
        "state": "SH",
        "label": "Landeshauptstadt Kiel – Ratsinfo OParl",
        "system_url": "https://ratsinfo.kiel.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ratsinfo.kiel.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ratsinfo.kiel.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Rostock",
        "state": "MV",
        "label": "Hanse- und Universitätsstadt Rostock – KSRIS OParl",
        "system_url": "https://ksris.rostock.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ksris.rostock.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ksris.rostock.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Potsdam",
        "state": "BB",
        "label": "Landeshauptstadt Potsdam – ALLRIS / OParl",
        "system_url": "https://egov.potsdam.de/bi/oparl/1.0/system",
        "papers_url": "https://egov.potsdam.de/bi/oparl/1.0/system",
        "portal_url": "https://egov.potsdam.de/bi/",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Mainz",
        "state": "RP",
        "label": "Landeshauptstadt Mainz – Ratsinfo OParl",
        "system_url": "https://bi.mainz.de/oparl/system",
        "papers_url": "https://bi.mainz.de/oparl/system",
        "portal_url": "https://bi.mainz.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Karlsruhe",
        "state": "BW",
        "label": "Stadt Karlsruhe – Ratsinfo OParl",
        "system_url": "https://sitzungskalender.karlsruhe.de/oparl/system",
        "papers_url": "https://sitzungskalender.karlsruhe.de/oparl/system",
        "portal_url": "https://sitzungskalender.karlsruhe.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Augsburg",
        "state": "BY",
        "label": "Stadt Augsburg – Ratsinfo OParl",
        "system_url": "https://ratsinfo.augsburg.de/oparl/system",
        "papers_url": "https://ratsinfo.augsburg.de/oparl/system",
        "portal_url": "https://ratsinfo.augsburg.de",
        "verified_on": "2026-12-15",
    },
    {
        "city": "Bergheim",
        "state": "NW",
        "label": "Kreisstadt Bergheim – Ratsinfo OParl",
        "system_url": "https://bergheim.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://bergheim.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://bergheim.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Frechen",
        "state": "NW",
        "label": "Stadt Frechen – Ratsinfo OParl",
        "system_url": "https://frechen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://frechen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://frechen.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Hürth",
        "state": "NW",
        "label": "Stadt Hürth – Ratsinfo OParl",
        "system_url": "https://huerth.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://huerth.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://huerth.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Pulheim",
        "state": "NW",
        "label": "Stadt Pulheim – Ratsinfo OParl",
        "system_url": "https://pulheim.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://pulheim.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://pulheim.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Brühl",
        "state": "NW",
        "label": "Stadt Brühl – Ratsinfo OParl",
        "system_url": "https://bruehl.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://bruehl.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://bruehl.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Erftstadt",
        "state": "NW",
        "label": "Stadt Erftstadt – Ratsinfo OParl",
        "system_url": "https://erftstadt.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://erftstadt.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://erftstadt.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Wesseling",
        "state": "NW",
        "label": "Stadt Wesseling – Ratsinfo OParl",
        "system_url": "https://wesseling.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://wesseling.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://wesseling.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Dortmund",
        "state": "NW",
        "label": "Stadt Dortmund – Ratsinfo OParl",
        "system_url": "https://dosys01.digistadtdo.de/dosys/oparl/system",
        "papers_url": "https://dosys01.digistadtdo.de/dosys/oparl/system",
        "portal_url": "https://dosys01.digistadtdo.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Wuppertal",
        "state": "NW",
        "label": "Stadt Wuppertal – Ratsinfo OParl",
        "system_url": "https://ris.wuppertal.de/oparl/system",
        "papers_url": "https://ris.wuppertal.de/oparl/system",
        "portal_url": "https://ris.wuppertal.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Leverkusen",
        "state": "NW",
        "label": "Stadt Leverkusen – Ratsinfo OParl",
        "system_url": "https://ris.leverkusen.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ris.leverkusen.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ris.leverkusen.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Solingen",
        "state": "NW",
        "label": "Klingenstadt Solingen – Ratsinfo OParl",
        "system_url": "https://ris.solingen.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ris.solingen.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ris.solingen.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Oberhausen",
        "state": "NW",
        "label": "Stadt Oberhausen – ALLRIS OParl",
        "system_url": "https://allris.oberhausen.de/oparl/system",
        "papers_url": "https://allris.oberhausen.de/oparl/system",
        "portal_url": "https://allris.oberhausen.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Mülheim an der Ruhr",
        "state": "NW",
        "label": "Stadt Mülheim an der Ruhr – Ratsinfo OParl",
        "system_url": "https://ratsinfo.muelheim-ruhr.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ratsinfo.muelheim-ruhr.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ratsinfo.muelheim-ruhr.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Bergisch Gladbach",
        "state": "NW",
        "label": "Stadt Bergisch Gladbach – Ratsinfo OParl",
        "system_url": "https://ratsinfo.bergischgladbach.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ratsinfo.bergischgladbach.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ratsinfo.bergischgladbach.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Moers",
        "state": "NW",
        "label": "Stadt Moers – Ratsinfo OParl",
        "system_url": "https://ris.moers.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ris.moers.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ris.moers.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Rhein-Sieg-Kreis",
        "state": "NW",
        "label": "Rhein-Sieg-Kreis – Kreistagsinfo OParl",
        "system_url": "https://rhein-sieg-kreis.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://rhein-sieg-kreis.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://rhein-sieg-kreis.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Kreis Mettmann",
        "state": "NW",
        "label": "Kreis Mettmann – Kreistagsinfo OParl",
        "system_url": "https://kreis-mettmann.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://kreis-mettmann.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://kreis-mettmann.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Kreis Recklinghausen",
        "state": "NW",
        "label": "Kreis Recklinghausen – Kreistagsinfo OParl",
        "system_url": "https://kreis-recklinghausen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://kreis-recklinghausen.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://kreis-recklinghausen.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Kreis Unna",
        "state": "NW",
        "label": "Kreis Unna – Kreistagsinfo OParl",
        "system_url": "https://kreis-unna.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "papers_url": "https://kreis-unna.ratsinfomanagement.net/webservice/oparl/v1.1/system",
        "portal_url": "https://kreis-unna.ratsinfomanagement.net",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Stuttgart",
        "state": "BW",
        "label": "Landeshauptstadt Stuttgart – Ratsinfo OParl",
        "system_url": "https://www.domino1.stuttgart.de/web/ksd/ksdredir.nsf/oparl/system",
        "papers_url": "https://www.domino1.stuttgart.de/web/ksd/ksdredir.nsf/oparl/system",
        "portal_url": "https://www.domino1.stuttgart.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Mannheim",
        "state": "BW",
        "label": "Stadt Mannheim – Ratsinfo OParl",
        "system_url": "https://buergerinfo.mannheim.de/oparl/system",
        "papers_url": "https://buergerinfo.mannheim.de/oparl/system",
        "portal_url": "https://buergerinfo.mannheim.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Nürnberg",
        "state": "BY",
        "label": "Stadt Nürnberg – Ratsinfo OParl",
        "system_url": "https://online-service2.nuernberg.de/buergerinfo/oparl/system",
        "papers_url": "https://online-service2.nuernberg.de/buergerinfo/oparl/system",
        "portal_url": "https://online-service2.nuernberg.de/buergerinfo/",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Leipzig",
        "state": "SN",
        "label": "Stadt Leipzig – ALLRIS OParl",
        "system_url": "https://ratsinformation.leipzig.de/oparl/system",
        "papers_url": "https://ratsinformation.leipzig.de/oparl/system",
        "portal_url": "https://ratsinformation.leipzig.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Dresden",
        "state": "SN",
        "label": "Landeshauptstadt Dresden – Ratsinfo OParl",
        "system_url": "https://ratsinfo.dresden.de/oparl/system",
        "papers_url": "https://ratsinfo.dresden.de/oparl/system",
        "portal_url": "https://ratsinfo.dresden.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Oldenburg",
        "state": "NI",
        "label": "Stadt Oldenburg – Ratsinfo OParl",
        "system_url": "https://buergerinfo.oldenburg.de/oparl/system",
        "papers_url": "https://buergerinfo.oldenburg.de/oparl/system",
        "portal_url": "https://buergerinfo.oldenburg.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Osnabrück",
        "state": "NI",
        "label": "Stadt Osnabrück – Ratsinfo OParl",
        "system_url": "https://ris.osnabrueck.de/webservice/oparl/v1.1/system",
        "papers_url": "https://ris.osnabrueck.de/webservice/oparl/v1.1/system",
        "portal_url": "https://ris.osnabrueck.de",
        "verified_on": "2026-12-16",
    },
    {
        "city": "Lübeck",
        "state": "SH",
        "label": "Hansestadt Lübeck – Ratsinfo OParl",
        "system_url": "https://www.luebeck.de/oparl/system",
        "papers_url": "https://www.luebeck.de/oparl/system",
        "portal_url": "https://www.luebeck.de/de/rathaus/politik/buergerschaft/",
        "verified_on": "2026-12-16",
    },
]

# Automatische Zuordnung kreisangehöriger Städte zum zuständigen Landkreis (für Kreis-Zuständigkeiten & Kreis-OParl)
CITY_TO_COUNTY: Dict[str, str] = {
    "kerpen": "Rhein-Erft-Kreis",
    "bergheim": "Rhein-Erft-Kreis",
    "frechen": "Rhein-Erft-Kreis",
    "hürth": "Rhein-Erft-Kreis",
    "pulheim": "Rhein-Erft-Kreis",
    "brühl": "Rhein-Erft-Kreis",
    "erftstadt": "Rhein-Erft-Kreis",
    "wesseling": "Rhein-Erft-Kreis",
    "bedburg": "Rhein-Erft-Kreis",
    "elsdorf": "Rhein-Erft-Kreis",
    "neuss": "Rhein-Kreis Neuss",
    "dormagen": "Rhein-Kreis Neuss",
    "grevenbroich": "Rhein-Kreis Neuss",
    "meerbusch": "Rhein-Kreis Neuss",
    "kaarst": "Rhein-Kreis Neuss",
    "troisdorf": "Rhein-Sieg-Kreis",
    "sankt augustin": "Rhein-Sieg-Kreis",
    "siegburg": "Rhein-Sieg-Kreis",
    "hennef": "Rhein-Sieg-Kreis",
    "bornheim": "Rhein-Sieg-Kreis",
    "ratingen": "Kreis Mettmann",
    "hilden": "Kreis Mettmann",
    "langenfeld": "Kreis Mettmann",
    "velbert": "Kreis Mettmann",
    "monheim am rhein": "Kreis Mettmann",
    "mettmann": "Kreis Mettmann",
    "bergisch gladbach": "Rheinisch-Bergischer Kreis",
    "overath": "Rheinisch-Bergischer Kreis",
    "rösrath": "Rheinisch-Bergischer Kreis",
    "moers": "Kreis Wesel",
    "wesel": "Kreis Wesel",
    "dinslaken": "Kreis Wesel",
    "marl": "Kreis Recklinghausen",
    "dorsten": "Kreis Recklinghausen",
    "castrop-rauxel": "Kreis Recklinghausen",
    "gladbeck": "Kreis Recklinghausen",
    "recklinghausen": "Kreis Recklinghausen",
    "unna": "Kreis Unna",
    "lünen": "Kreis Unna",
    "kamen": "Kreis Unna",
    "schwerte": "Kreis Unna",
    "gütersloh": "Kreis Gütersloh",
    "paderborn": "Kreis Paderborn",
    "siegen": "Kreis Siegen-Wittgenstein",
    "celle": "Landkreis Celle",
    "dachau": "Landkreis Dachau",
    "freising": "Landkreis Freising",
    "starnberg": "Landkreis Starnberg",
    "fürstenfeldbruck": "Landkreis Fürstenfeldbruck",
    "esslingen": "Landkreis Esslingen",
    "ludwigsburg": "Landkreis Ludwigsburg",
    "tübingen": "Landkreis Tübingen",
    "konstanz": "Landkreis Konstanz",
    "marburg": "Landkreis Marburg-Biedenkopf",
    "gießen": "Landkreis Gießen",
    "fulda": "Landkreis Fulda",
}


def resolve_county_for_city(city: str, state_code: str = "") -> Dict[str, Any]:
    """Resolve the supervising county (Landkreis) and its OParl endpoint for a kreisangehörige municipality."""
    raw = (city or "").strip().lower()
    for prefix in ("stadt ", "gemeinde ", "kolpingstadt ", "kreisstadt ", "universitätsstadt ", "hansestadt "):
        if raw.startswith(prefix):
            raw = raw[len(prefix):].strip()
    county = CITY_TO_COUNTY.get(raw, "")
    if not county:
        return {"found": False, "county_name": "", "county_oparl_url": "", "county_portal_url": ""}
    op = resolve_oparl_endpoint(county, state_code)
    return {
        "found": True,
        "county_name": county,
        "county_oparl_url": str(op.get("system_url") or "") if op.get("found") else "",
        "county_portal_url": str(op.get("portal_url") or "") if op.get("found") else "",
    }


def resolve_oparl_endpoint(city: str, state_code: str = "") -> Dict[str, Any]:
    """Match a German municipality/county name against known public OParl endpoints."""
    raw = (city or "").strip().lower()
    if not raw:
        return {"found": False, "system_url": "", "portal_url": "", "label": "", "city": ""}

    # Strip common municipal prefixes like "Stadt ", "Gemeinde ", "Landkreis ", "Kreis "
    cleaned = raw
    for prefix in ("stadt ", "gemeinde ", "landkreis ", "kreis ", "hansestadt ", "kolpingstadt ", "universitätsstadt ", "landeshauptstadt ", "bundesstadt "):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):].strip()

    st = (state_code or "").strip().upper()
    # 1. Exact match first
    for preset in OPARL_PRESETS:
        p_city = preset["city"].lower()
        if cleaned == p_city or raw == p_city:
            return {"found": True, **preset}

    # 2. Prefix / clean word boundary match (e.g., "Freiburg" -> "Freiburg im Breisgau", "Frankfurt" -> "Frankfurt am Main")
    for preset in OPARL_PRESETS:
        p_city = preset["city"].lower()
        if st and preset.get("state") and preset["state"] != st:
            continue
        if len(cleaned) >= 4 and (p_city.startswith(cleaned + " ") or cleaned.startswith(p_city + " ")):
            return {"found": True, **preset}

    return {"found": False, "system_url": "", "portal_url": "", "label": "", "city": city}

# 4-Ebenen-Zuständigkeitsmatrix (Kommune / Kreis / Land / Bund) — verständlich erklärt für Einsteiger
FEDERAL_LEVELS: Dict[str, Dict[str, Any]] = {
    "kommune": {
        "id": "kommune",
        "label": "Kommune (Stadt / Gemeinde)",
        "plain_summary": "Alles, was direkt vor der eigenen Haustür passiert. Hier entscheidet der Stadt- oder Gemeinderat selbst (Art. 28 Abs. 2 GG).",
        "yes_examples": [
            "Schulgebäude, Schultoiletten, Schulhöfe, OGS-Räume (äußere Schulangelegenheiten)",
            "Gemeindestraßen, Zebrastreifen, Parkplätze, Straßenbeleuchtung, Spielplätze & Stadtgrün",
            "Bebauungspläne (Wo darf gebaut werden?), Freiwillige Feuerwehr, Trinkwasserbrunnen",
        ],
        "no_examples": [
            "Lehrermangel & Lehrpläne (dafür ist das Bundesland zuständig)",
            "Autobahnen, Bundes- und Landesstraßen (nur über Baulastträger / Land / Bund)",
        ],
        "responsibilities": [
            "Gemeindestraßen, Radwege an Gemeindestraßen, Parkraum, Straßenbeleuchtung",
            "Äußere Schulangelegenheiten (Schulgebäude, Toiletten, Schulhöfe, OGS-Räume, IT-Ausstattung)",
            "Bauleitplanung (Bebauungspläne, Flächennutzungsplan, Stellplatzsatzung, Konzeptvergabe)",
            "Stadtgrün, Spielplätze, Trinkwasserbrunnen, kommunale Wärmeplanung, Freiwillige Feuerwehr, Kultur & Sport",
        ],
        "budget_examples": "Kommunaler Haushaltsplan (Ergebnis- & Finanzplan nach Produktbereichen)",
        "portal_hint": "Lokales Ratsinformationssystem (OParl / SessionNet / ALLRIS / SD.NET) & Stadthaushalt",
    },
    "kreis": {
        "id": "kreis",
        "label": "Landkreis / Kreistag",
        "plain_summary": "Übernimmt Aufgaben, die für eine einzelne kleinere Gemeinde zu groß sind — finanziert u. a. über die Kreisumlage der Städte.",
        "yes_examples": [
            "Kreisstraßen (K-Straßen) und überörtlicher Bus-/ÖPNV-Nahverkehrsplan",
            "Rettungsdienst, Katastrophenschutz, Gesundheitsamt, Abfallentsorgung",
            "Jugendamt & Sozialhilfe (bei Gemeinden ohne eigenes Jugendamt), Berufskollegs",
        ],
        "no_examples": [
            "Gemeindestraßen oder lokale Bebauungspläne einzelner Städte",
            "Polizeistreifen und Strafverfolgung (dafür ist das Land zuständig)",
        ],
        "responsibilities": [
            "Kreisstraßen (K-Straßen) und überörtlicher ÖPNV / Nahverkehrsplan",
            "Rettungsdienst, Katastrophenschutz, Gesundheitsamt, Veterinär- und Bauaufsicht (je nach Gemeindegröße)",
            "Örtlicher Träger der öffentlichen Jugendhilfe (Jugendamt) & Sozialhilfe / Jobcenter (bei kreisangehörigen Gemeinden ohne eigenes Jugendamt)",
            "Abfallwirtschaft, Berufskollegs / Förderschulen, Kreiskliniken",
        ],
        "budget_examples": "Kreishaushalt & Kreisumlage (finanziert maßgeblich durch die kreisangehörigen Kommunen)",
        "portal_hint": "Kreistags-Informationssystem (OParl / SessionNet / ALLRIS) & Kreishaushalt",
    },
    "land": {
        "id": "land",
        "label": "Bundesland (Landtag / Landesregierung)",
        "plain_summary": "Regelt Schulen, Polizei, Landesstraßen und verteilt wichtige Fördergelder sowie den kommunalen Finanzausgleich an die Städte.",
        "yes_examples": [
            "Lehrkräfte, Unterrichtsausfall, Lehrpläne, Schulaufsicht (innere Schulangelegenheiten)",
            "Polizei, Justiz, Hochschulen, Landesstraßen (L-/Staatsstraßen)",
            "Landesförderprogramme (Städtebau, Kita, Radwege) & Schlüsselzuweisungen an Kommunen",
        ],
        "no_examples": [
            "Einzelne Schlaglöcher in Gemeindestraßen oder Öffnungszeiten des örtlichen Bürgerbüros",
            "Bundesgesetze wie StVO, BauGB oder Mietrecht im BGB",
        ],
        "responsibilities": [
            "Innere Schulangelegenheiten (Lehrkräfte, Unterrichtsversorgung, Lehrpläne, Schulaufsicht)",
            "Landespolizei, Justiz, Hochschulen, Krankenhausplanung",
            "Landesstraßen (L-Straßen / Staatsstraßen) & Landesförderprogramme (Städtebau, Kita, Radwege, Klimaanpassung)",
            "Kommunalverfassungsrecht (GO / KrO) & Finanzausgleich (GFG / FAG – Schlüsselzuweisungen an Kommunen)",
        ],
        "budget_examples": "Landeshaushaltsplan (Einzelpläne der Fachministerien & Kommunaler Finanzausgleich)",
        "portal_hint": "Parlamentsdokumentation des jeweiligen Landtags (Drucksachen, Kleine/Große Anfragen)",
    },
    "bund": {
        "id": "bund",
        "label": "Bund (Bundestag / Bundesregierung)",
        "plain_summary": "Setzt den bundesweiten Rechtsrahmen (z. B. StVO, BauGB, GaFöG) und stellt große Investitions- und Förderprogramme bereit.",
        "yes_examples": [
            "Straßenverkehrsordnung (StVO), Baugesetzbuch (BauGB), Mietrecht (BGB), Ganztagsrechtsanspruch (GaFöG)",
            "Autobahnen, Bundesstraßen (B-Straßen) & Schienenfernverkehr",
            "Bundesfördertöpfe (Städtebauförderung, DAS-Klimaanpassung, Stadt & Land, KfW-Kommunalkredite)",
        ],
        "no_examples": [
            "Lokale Standortentscheidungen (z. B. welcher Spielplatz oder welche Haltestelle umgebaut wird)",
        ],
        "responsibilities": [
            "Bundesgesetze: BauGB, StVO, WHG, KAnG, WPG, SGB VIII (Ganztagsrechtsanspruch GaFöG), Mietrecht (BGB)",
            "Bundesautobahnen & Bundesstraßen (B-Straßen), Fernverkehr (DB)",
            "Bundesförderprogramme (Städtebauförderung, DAS-Klimaanpassung, Kommunalrichtlinie, Sonderprogramm Stadt & Land, KfW 208)",
            "Steuergesetzgebung (Einkommensteueranteil, Grundsteuer-Rahmen, Gewerbesteuer)",
        ],
        "budget_examples": "Bundeshaushalt (Einzelpläne BMWSB, BMDV, BMUV, BMFSFJ, BMBF) — bundeshaushalt.de",
        "portal_hint": "DIP API des Deutschen Bundestags (search.dip.bundestag.de/api/v1/drucksache)",
    },
}

# Leicht verständliche Erklärungen der kommunalen Begriffe für die Benutzeroberfläche
CIVIC_GLOSSARY: List[Dict[str, str]] = [
    {
        "term": "Pflichtaufgabe (muss die Stadt machen)",
        "explanation": "Aufgaben, die per Gesetz vorgeschrieben sind — z. B. Feuerwehr, Schulgebäude instand halten, Abwasser, Meldewesen. Auch bei knapper Kasse muss die Kommune diese Aufgaben erfüllen.",
    },
    {
        "term": "Freiwillige Aufgabe (darf der Rat entscheiden)",
        "explanation": "Angebote, über die der Rat selbst entscheidet — z. B. Schwimmbad, Bibliothek, Vereinsförderung, Trinkbrunnen. Bei Haushaltssicherung sind neue freiwillige Ausgaben streng begrenzt (Fördermittel oder Umschichtung nutzen!).",
    },
    {
        "term": "Weisungsaufgabe / Übergeordnete Ebene",
        "explanation": "Wenn eigentlich Kreis, Land oder Bund zuständig sind (z. B. Lehrermangel = Land, Bundesstraße = Bund). Hier stellt der Rat keinen direkten Beschluss, sondern eine Prüfbitte, Anfrage oder Resolution an die zuständige Stelle.",
    },
    {
        "term": "Anfrage vs. Prüfantrag vs. Beschlussantrag",
        "explanation": "Anfrage = Fakten & Kosten bei der Verwaltung abfragen (kostet nichts). Prüfantrag = Verwaltung prüft Machbarkeit, Kosten & Fördermittel bis zur nächsten Sitzung. Beschlussantrag = verbindlicher Auftrag (braucht Finanzierungs-/Deckungsvorschlag).",
    },
]

# Basisquellen & regionale Zeitungen / Medien je Bundesland (werden beim Profil-Speichern automatisch angeboten/hinterlegt)
STATE_BASE_SOURCES: Dict[str, Dict[str, Any]] = {
    "NW": {
        "statistics": ("IT.NRW – Landesdatenbank & Kommunalprofile NRW", "https://www.it.nrw/statistik"),
        "funding": ("NRW.BANK – Förderprogramme für Kommunen", "https://www.nrwbank.de/de/foerderung/kommunen/"),
        "parliament": ("Landtag NRW – Parlamentsdatenbank", "https://www.landtag.nrw.de/home/dokumente.html"),
        "media": [
            ("WDR Lokalzeit / Nachrichten NRW", "https://www1.wdr.de/nachrichten/"),
            ("Kölner Stadt-Anzeiger – Region & Kommunales", "https://www.ksta.de/region"),
            ("WAZ / Funke NRW – Lokales", "https://www.waz.de/lokales/"),
            ("Rheinische Post – NRW & Städte", "https://rp-online.de/nrw/"),
        ],
    },
    "BY": {
        "statistics": ("Bayerisches Landesamt für Statistik – Statistik kommunal", "https://www.statistik.bayern.de/produkte/kommunal/"),
        "funding": ("BayernLabo / StMFH – Kommunale Förderung Bayern", "https://www.stmfh.bayern.de/kommunalfinanzen/"),
        "parliament": ("Bayerischer Landtag – Parlamentsdokumentation", "https://www.bayern.landtag.de/parlament/dokumente/"),
        "media": [
            ("BR24 – Bayern & Regionen", "https://www.br.de/nachrichten/bayern"),
            ("Süddeutsche Zeitung – Bayern & München", "https://www.sueddeutsche.de/bayern"),
            ("Augsburger Allgemeine – Bayern", "https://www.augsburger-allgemeine.de/bayern/"),
        ],
    },
    "BW": {
        "statistics": ("Statistisches Landesamt BW – Struktur- und Regionaldatenbank", "https://www.statistik-bw.de/"),
        "funding": ("L-Bank – Kommunalförderung Baden-Württemberg", "https://www.l-bank.de/produkte/kommunen/"),
        "parliament": ("Landtag Baden-Württemberg – Parlamentsdokumentation", "https://www.landtag-bw.de/home/dokumente.html"),
        "media": [
            ("SWR Aktuell – Baden-Württemberg", "https://www.swr.de/swraktuell/baden-wuerttemberg/"),
            ("Stuttgarter Zeitung – Region & Land", "https://www.stuttgarter-zeitung.de/"),
            ("Badische Zeitung – Südbaden", "https://www.badische-zeitung.de/"),
        ],
    },
    "NI": {
        "statistics": ("Landesamt für Statistik Niedersachsen (LSN)", "https://www.statistik.niedersachsen.de/"),
        "funding": ("NBank – Förderung für Kommunen in Niedersachsen", "https://www.nbank.de/"),
        "parliament": ("Niedersächsischer Landtag – Parlamentsdokumentation (NILAS)", "https://www.landtag-niedersachsen.de/parlamentsdokumente/"),
        "media": [
            ("NDR Niedersachsen – Nachrichten", "https://www.ndr.de/nachrichten/niedersachsen/"),
            ("Hannoversche Allgemeine Zeitung (HAZ)", "https://www.haz.de/"),
        ],
    },
    "HE": {
        "statistics": ("Hessisches Statistisches Landesamt", "https://statistik.hessen.de/"),
        "funding": ("WIBank – Kommunalförderung Hessen", "https://www.wibank.de/"),
        "parliament": ("Hessischer Landtag – Starweb Parlamentsdatenbank", "https://starweb.hessen.de/"),
        "media": [
            ("hessenschau.de – Nachrichten aus Hessen", "https://www.hessenschau.de/"),
            ("Frankfurter Rundschau – Rhein-Main & Hessen", "https://www.fr.de/rhein-main/"),
        ],
    },
    "SN": {
        "statistics": ("Statistisches Landesamt des Freistaates Sachsen", "https://www.statistik.sachsen.de/"),
        "funding": ("SAB Sächsische Aufbaubank – Kommunale Förderprogramme", "https://www.sab.sachsen.de/"),
        "parliament": ("Sächsischer Landtag – EDAS Parlamentsdatenbank", "https://edas.landtag.sachsen.de/"),
        "media": [
            ("MDR Sachsen – Nachrichten", "https://www.mdr.de/nachrichten/sachsen/"),
            ("Sächsische Zeitung / LVZ", "https://www.saechsische.de/"),
        ],
    },
    "RP": {
        "statistics": ("Statistisches Landesamt Rheinland-Pfalz", "https://www.statistik.rlp.de/"),
        "funding": ("ISB – Kommunale Förderung Rheinland-Pfalz", "https://isb.rlp.de/"),
        "parliament": ("Landtag Rheinland-Pfalz – OPAL Parlamentsdokumentation", "https://opal.rlp.de/"),
        "media": [
            ("SWR Aktuell – Rheinland-Pfalz", "https://www.swr.de/swraktuell/rheinland-pfalz/"),
            ("Rhein-Zeitung – Regionen", "https://www.rhein-zeitung.de/"),
        ],
    },
    "SH": {
        "statistics": ("Statistikamt Nord – Schleswig-Holstein", "https://www.statistik-nord.de/"),
        "funding": ("IB.SH – Kommunalförderung Schleswig-Holstein", "https://www.ib-sh.de/"),
        "parliament": ("Schleswig-Holsteinischer Landtag – LIS-SH", "https://www.landtag.ltsh.de/"),
        "media": [
            ("NDR Schleswig-Holstein", "https://www.ndr.de/nachrichten/schleswig-holstein/"),
            ("sh:z / Kieler Nachrichten", "https://www.shz.de/"),
        ],
    },
    "BB": {
        "statistics": ("Amt für Statistik Berlin-Brandenburg", "https://www.statistik-berlin-brandenburg.de/"),
        "funding": ("ILB – Kommunale Förderung Brandenburg", "https://www.ilb.de/"),
        "parliament": ("Landtag Brandenburg – Parlamentsdokumentation", "https://www.parlamentsdokumentation.brandenburg.de/"),
        "media": [
            ("rbb24 – Brandenburg", "https://www.rbb24.de/"),
            ("Märkische Allgemeine (MAZ)", "https://www.maz-online.de/"),
        ],
    },
    "TH": {
        "statistics": ("Thüringer Landesamt für Statistik", "https://statistik.thueringen.de/"),
        "funding": ("Thüringer Aufbaubank – Kommunalförderung", "https://www.aufbaubank.de/"),
        "parliament": ("Thüringer Landtag – Parlamentsdokumentation", "https://parldok.thueringer-landtag.de/"),
        "media": [
            ("MDR Thüringen", "https://www.mdr.de/nachrichten/thueringen/"),
            ("Thüringer Allgemeine", "https://www.thueringer-allgemeine.de/"),
        ],
    },
    "ST": {
        "statistics": ("Statistisches Landesamt Sachsen-Anhalt", "https://statistik.sachsen-anhalt.de/"),
        "funding": ("IB Sachsen-Anhalt – Kommunalförderung", "https://www.ib-sachsen-anhalt.de/"),
        "parliament": ("Landtag von Sachsen-Anhalt – Parlamentsdokumentation", "https://padoka.landtag.sachsen-anhalt.de/"),
        "media": [
            ("MDR Sachsen-Anhalt", "https://www.mdr.de/nachrichten/sachsen-anhalt/"),
            ("Mitteldeutsche Zeitung / Volksstimme", "https://www.mz.de/"),
        ],
    },
    "MV": {
        "statistics": ("Statistisches Amt Mecklenburg-Vorpommern", "https://www.laiv-mv.de/Statistik/"),
        "funding": ("LFI M-V – Kommunale Förderung", "https://www.lfi-mv.de/"),
        "parliament": ("Landtag Mecklenburg-Vorpommern – Dokumentationssystem", "https://www.dokumentation.landtag-mv.de/"),
        "media": [
            ("NDR Mecklenburg-Vorpommern", "https://www.ndr.de/nachrichten/mecklenburg-vorpommern/"),
            ("Ostsee-Zeitung / Nordkurier", "https://www.ostsee-zeitung.de/"),
        ],
    },
    "SL": {
        "statistics": ("Statistisches Amt Saarland", "https://www.saarland.de/stat/"),
        "funding": ("SIKB – Förderung Saarland", "https://www.sikb.de/"),
        "parliament": ("Landtag des Saarlandes – Drucksachen", "https://www.landtag-saar.de/"),
        "media": [
            ("SR.de – Saarländischer Rundfunk", "https://www.sr.de/"),
            ("Saarbrücker Zeitung", "https://www.saarbruecker-zeitung.de/"),
        ],
    },
    "BE": {
        "statistics": ("Amt für Statistik Berlin-Brandenburg", "https://www.statistik-berlin-brandenburg.de/"),
        "funding": ("IBB – Förderprogramme Berlin", "https://www.ibb.de/"),
        "parliament": ("Abgeordnetenhaus Berlin – PARDOK", "https://pardok.parlament-berlin.de/"),
        "media": [
            ("rbb24 – Berlin", "https://www.rbb24.de/"),
            ("Tagesspiegel – Berlin & Bezirke", "https://www.tagesspiegel.de/berlin/"),
        ],
    },
    "HH": {
        "statistics": ("Statistikamt Nord – Hamburg", "https://www.statistik-nord.de/"),
        "funding": ("IFB Hamburg – Förderprogramme", "https://www.ifbhh.de/"),
        "parliament": ("Hamburgische Bürgerschaft – Parlamentsdatenbank", "https://www.buergerschaft-hh.de/parldok/"),
        "media": [
            ("NDR 90,3 / Hamburg Journal", "https://www.ndr.de/nachrichten/hamburg/"),
            ("Hamburger Abendblatt", "https://www.abendblatt.de/"),
        ],
    },
    "HB": {
        "statistics": ("Statistisches Landesamt Bremen", "https://www.statistik.bremen.de/"),
        "funding": ("BAB – Förderbank für Bremen und Bremerhaven", "https://www.bab-bremen.de/"),
        "parliament": ("Bremische Bürgerschaft – Parlamentsdokumentation", "https://www.bremische-buergerschaft.de/"),
        "media": [
            ("buten un binnen (Radio Bremen)", "https://www.butenunbinnen.de/"),
            ("Weser-Kurier", "https://www.weser-kurier.de/"),
        ],
    },
}

FEDERAL_BASE_SOURCES: List[Dict[str, str]] = [
    {
        "title": "Förderdatenbank des Bundes (BMWE / Bund, Länder, EU)",
        "publisher": "Bundesministerium / Förderdatenbank",
        "url": "https://www.foerderdatenbank.de/",
        "level": "bund",
        "excerpt": "Zentrale offizielle Suchmaschine für aktuelle Förderprogramme von Bund, Ländern und EU — auch gezielt filterbar nach Kommunen und öffentlichen Einrichtungen.",
    },
    {
        "title": "Bundeshaushalt Digital – Offizielle Haushaltsdaten des Bundes",
        "publisher": "Bundesministerium der Finanzen (BMF)",
        "url": "https://www.bundeshaushalt.de/",
        "level": "bund",
        "excerpt": "Interaktive Übersicht über alle Einzelpläne und Titel des aktuellen Bundeshaushalts (inkl. Städtebau, Verkehr, Klimaanpassung, Bildung).",
    },
    {
        "title": "Bundestag DIP – Dokumentations- und Informationssystem",
        "publisher": "Deutscher Bundestag",
        "url": "https://dip.bundestag.de/",
        "level": "bund",
        "excerpt": "Öffentliche Suche nach allen Bundestags-Drucksachen, Gesetzentwürfen, Kleinen und Großen Anfragen sowie Plenarprotokollen.",
    },
    {
        "title": "Destatis – Statistisches Bundesamt (Regionalatlas Deutschland)",
        "publisher": "Statistisches Bundesamt",
        "url": "https://regionalatlas.statistikportal.de/",
        "level": "bund",
        "excerpt": "Vergleichbare amtliche Kennzahlen zu Bevölkerung, Kita-Betreuung, Finanzen und Infrastruktur für alle Kreise und Kommunen in Deutschland.",
    },
]

# Synonym-Gruppen für bessere Treffer in FTS5-Archiv, Haushalt und Profil-Matching
SEARCH_SYNONYMS: List[List[str]] = [
    ["trinkwasserbrunnen", "trinkbrunnen", "refill", "trinkwasser", "wasserspender"],
    ["hitze", "hitzeschutz", "verschattung", "beschattung", "klimaanpassung", "hitzeinsel", "schatten"],
    ["schulweg", "schulwegsicherheit", "elterntaxi", "hol- und bringzone", "tempo 30", "zebrastreifen", "querungshilfe", "fußgängerüberweg"],
    ["radweg", "radverkehr", "fahrrad", "fahrradstraße", "radabstellanlage", "bikeparking"],
    ["kita", "kindergarten", "krippe", "tageseinrichtung", "kinderbetreuung", "u3", "ü3"],
    ["ogs", "ganztag", "ganztagsbetreuung", "gafög", "grundschule", "mensa"],
    ["wohnraum", "wohnen", "sozialwohnung", "bebauungsplan", "nachverdichtung", "bauland", "erbbaurecht"],
    ["wärmeplanung", "fernwärme", "wärmenetz", "heizung", "photovoltaik", "solar", "pv"],
    ["haushalt", "produktkonto", "haushaltsstelle", "etat", "finanzplan", "fördermittel", "zuschuss"],
    ["bürgeramt", "bürgerbüro", "terminvergabe", "onlinezugangsgesetz", "ozg", "digitalisierung", "mängelmelder"],
]

# Kuratierter Maßnahmenkatalog je Themenfeld (echte inhaltliche Antragsideen für den Lokal-Modus)
MEASURE_CATALOG: Dict[str, List[Dict[str, Any]]] = {
    "klima_hitze_gruen": [
        {
            "title": "Priorisierte Verschattung & Begrünung stark genutzter ÖPNV-Haltestellen",
            "instrument": "Prüfantrag / Maßnahmenpaket",
            "level": "kommune",
            "effort_horizon": "Kurz- bis mittelfristig (nächster Sommer / Haushaltsjahr)",
            "summary": "Auswahl der 5–10 am stärksten sonnenexponierten Haltestellen und Umsteigepunkte für bauliche Beschattung (Wartehäuschen mit Gründach, Sonnensegel oder Straßenbäume nach Schwammstadt-Prinzip) mit Kofinanzierung über DAS-Klimaanpassung.",
            "open_facts": "Liste der unverschatteten Haltestellen und Eigentums-/Werbevertragsbindung der Wartehäuschen klären.",
        },
        {
            "title": "Aufstellung öffentlicher Trinkwasserbrunnen an Markt- und Bahnhofsplätzen",
            "instrument": "Beschlussantrag mit Standortprüfung",
            "level": "kommune",
            "effort_horizon": "Kurzfristig (1–3 Pilotstandorte)",
            "summary": "Umsetzung der Daseinsvorsorge nach § 50 Abs. 2 WHG durch frostsichere Trinkwasserbrunnen an Orten mit vorhandenem Wasseranschluss und hoher Aufenthaltsqualität (Innenstadt, Bahnhof, Spielplätze), idealerweise in Kooperation mit den lokalen Stadtwerken.",
            "open_facts": "Anschluss-, Wartungs- und regelmäßige Beprobungskosten beim örtlichen Wasserversorger abfragen.",
        },
        {
            "title": "Kommunaler Hitzeaktionsplan & Entsiegelungs-Kataster für Schulhöfe und Plätze",
            "instrument": "Prüfantrag / Konzeptauftrag",
            "level": "kommune",
            "effort_horizon": "Mittelfristig (Förderantrag KAnG / DAS)",
            "summary": "Systematische Erfassung versiegelter städtischer Flächen (Schulhöfe, Parkplätze, Vorplätze) und Erstellung eines Hitzeaktionsplans mit kühlen Aufenthaltsräumen für Seniorinnen, Senioren und Kitas gemäß § 12 KAnG.",
            "open_facts": "Prüfen, ob bereits eine Stadtklimaanalyse oder ein Klimaanpassungsmanager vorhanden ist.",
        },
    ],
    "verkehr_mobilitaet": [
        {
            "title": "Tempo-30-Lückenschluss & sichere Querungshilfen auf Grundschulwegen (StVO-Novelle)",
            "instrument": "Prüf- und Umsetzungsantrag",
            "level": "kommune",
            "effort_horizon": "Kurzfristig (verkehrsrechtliche Anordnung § 45 StVO)",
            "summary": "Systematische Prüfung aller hochfrequentierten Schulwege und Lücken bis 500 m zwischen bestehenden Tempo-30-Abschnitten sowie Einrichtung von Zebrastreifen und Hol- und Bringzonen (gegen Elterntaxis) unter Nutzung der erweiterten § 45 StVO-Möglichkeiten.",
            "open_facts": "Straßenbaulast (Gemeinde- vs. Kreis-/Landesstraße) und Stellungnahme der Straßenverkehrsbehörde einholen.",
        },
        {
            "title": "Sichere Fahrradabstellanlagen & Gefahrenstellen-Sofortprogramm für Radwege",
            "instrument": "Fördermittel-Initiative",
            "level": "kommune",
            "effort_horizon": "Mittelfristig (Förderprogramm Stadt und Land)",
            "summary": "Beseitigung gemeldeter Gefahrenstellen (abgesenkte Bordsteine, Markierungen an Einmündungen) sowie überdachte, abschließbare Fahrradboxen an Bahnhöfen und Schulen mit Bundes-/Landeszuschüssen.",
            "open_facts": "Aktuelle Förderquote des Landes und Eigenanteil im Produktbereich Verkehrsflächen abfragen.",
        },
        {
            "title": "Barrierefreier Ausbau priorisierter Bushaltestellen (Kasseler Sonderborde)",
            "instrument": "Anfrage & Ausbauprogramm",
            "level": "kommune",
            "effort_horizon": "Mittelfristig (Mehrjahres-Investitionsplan)",
            "summary": "Abfrage der Ausbauquote barrierefreier Haltestellen (PBefG-Ziel) und Festlegung einer jährlichen Prioritätenliste nach Fahrgastzahlen sowie Nähe zu Arztpraxen, Schulen und Seniorenheimen.",
            "open_facts": "Abstimmung mit dem Kreis / Verkehrsverbund als ÖPNV-Aufgabenträger klären.",
        },
    ],
    "schule_kita_jugend": [
        {
            "title": "Priorisierter Sanierungsfahrplan für Schultoiletten und Trinkwasserspender",
            "instrument": "Prüfantrag an den Schulträger",
            "level": "kommune",
            "effort_horizon": "Kurz- bis mittelfristig (Schulferien-Umsetzung)",
            "summary": "Zustandsbewertung aller sanitären Anlagen an städtischen Schulen (äußere Schulangelegenheit) mit festem Sanierungsplan für die Sommerferien und klarem Reinigungskonzept.",
            "open_facts": "Zustandsklassen und geschätzte Baukosten pro Standort bei der Gebäudewirtschaft anfragen.",
        },
        {
            "title": "Raum- und Mensa-Ausbauprogramm für den Ganztagsrechtsanspruch 2026 (GaFöG)",
            "instrument": "Anfrage & Investitionsantrag",
            "level": "kommune",
            "effort_horizon": "Kurzfristig (Fristen Bundes-Investitionsprogramm beachten)",
            "summary": "Bestandsaufnahme der fehlenden OGS- und Mensaplätze je Grundschule ab Schuljahr 2026/2027 und gezielter Abruf der Finanzhilfen des Bundes für Umbau, Ausstattung und multifunktionale Räume.",
            "open_facts": "Bereits bewilligte vs. noch offene Förderkontingente beim Land/Schulträger erfragen.",
        },
        {
            "title": "Hitze- und bewegungsfreundliche Umgestaltung versiegelter Schulhöfe & Spielplätze",
            "instrument": "Pilotbeschluss mit Beteiligung",
            "level": "kommune",
            "effort_horizon": "Mittelfristig (Schulkonferenz & Eltern einbinden)",
            "summary": "Stufenweise Entsiegelung, Beschattung (Sonnensegel/Bäume) und barrierearme Spielgeräte an 1–2 Pilotstandorten unter Einbindung von Schülerrat, Eltern und Fördervereinen.",
            "open_facts": "Haushaltsstelle Schulhofunterhaltung und mögliche Förderkombination mit Klimaanpassung prüfen.",
        },
    ],
    "wohnen_stadtentwicklung": [
        {
            "title": "Konzeptvergabe & Erbbaurecht statt Höchstgebotsverkauf für kommunale Grundstücke",
            "instrument": "Grundsatzbeschluss / Richtlinie",
            "level": "kommune",
            "effort_horizon": "Mittelfristig (Steuerung künftiger Baugebiete)",
            "summary": "Festlegung verbindlicher Kriterien (bezahlbare Mieten, Familienfreundlichkeit, Klimastandard) bei der Vergabe städtischer Grundstücke sowie Prüfung von Erbbaurechtsmodellen zum dauerhaften Erhalt kommunalen Bodens.",
            "open_facts": "Aktuelle städtische Grundstücksreserven und Auswirkungen auf Verkaufserlöse im Finanzplan prüfen.",
        },
        {
            "title": "Innenstadt-Leerstandskataster & Zwischennutzungsprogramm (Städtebauförderung)",
            "instrument": "Prüfantrag / ISEK-Baustein",
            "level": "kommune",
            "effort_horizon": "Kurz- bis mittelfristig",
            "summary": "Aufbau eines aktiven Leerstandsmanagements für Ladenlokale im Ortskern mit Pop-up-/Zwischennutzungszuschüssen und Prüfung einer Förderung über das Bund-Länder-Programm „Lebendige Zentren“.",
            "open_facts": "Anzahl leerstehender Ladenlokale im Kernbereich und bestehenden ISEK-Status abfragen.",
        },
        {
            "title": "Baulandbeschluss mit Quote für öffentlich geförderten Wohnraum (§ 11 BauGB)",
            "instrument": "Grundsatzbeschluss Bauleitplanung",
            "level": "kommune",
            "effort_horizon": "Mittelfristig (bei neuen Bebauungsplänen)",
            "summary": "Verbindliche Verankerung einer Quote (z. B. 25–30 %) für geförderten/preisgedämpften Wohnraum in städtebaulichen Verträgen bei neuen Wohnbaugebieten ab einer definierten Wohneinheiten-Schwelle.",
            "open_facts": "Wohnraumbedarfsanalyse der Kommune und Förderkonditionen der Landesförderbank prüfen.",
        },
    ],
    "energie_waerme": [
        {
            "title": "PV-Ausbauprogramm für städtische Dächer (Schulen, Sporthallen, Bauhof)",
            "instrument": "Prüf- und Umsetzungsantrag",
            "level": "kommune",
            "effort_horizon": "Kurz- bis mittelfristig (hohe Wirtschaftlichkeit)",
            "summary": "Systematische Prüfung der Statik und Wirtschaftlichkeit aller geeigneten kommunalen Dachflächen — optional im Pacht- oder Bürgerenergiegenossenschafts-Modell, falls eigene Investitionsmittel knapp sind.",
            "open_facts": "Dachkataster der Gebäudewirtschaft und Eigenverbrauchsanteil der Liegenschaften anfragen.",
        },
        {
            "title": "Bürger-Transparenz & Meilensteinplan für die Kommunale Wärmeplanung (WPG)",
            "instrument": "Anfrage & Begleitbeschluss",
            "level": "kommune",
            "effort_horizon": "Sofort (gesetzliche Fristen 2026 / 2028)",
            "summary": "Verbindlicher Zeitplan für Bestands- und Potenzialanalyse, frühe Einbindung von Stadtwerken, Handwerk und Hauseigentümern sowie verständliche Informationsangebote zu künftigen Wärmenetz-Eignungsgebieten.",
            "open_facts": "Aktuellen Auftrags- und Förderstand der Wärmeplanung in der Verwaltung abfragen.",
        },
        {
            "title": "LED-Umrüstung von Straßen- und Hallenbeleuchtung mit NKI-Förderung",
            "instrument": "Investitions-Prüfantrag",
            "level": "kommune",
            "effort_horizon": "Kurzfristig (schnelle Amortisation durch Stromersparnis)",
            "summary": "Umrüstung verbliebener Altleuchten in Straßenraum und kommunalen Sporthallen auf bedarfsgerechte LED-Technik unter Nutzung der Kommunalrichtlinie (NKI).",
            "open_facts": "Anteil noch nicht umgerüsteter Lichtpunkte und aktuelle jährliche Stromkosten erfragen.",
        },
    ],
    "digitalisierung_verwaltung": [
        {
            "title": "Offene OParl-Schnittstelle & barrierefreies Ratsinformationssystem",
            "instrument": "Prüfantrag Transparenz",
            "level": "kommune",
            "effort_horizon": "Kurzfristig (oft Modul des bestehenden RIS)",
            "summary": "Prüfung der Aktivierung des offenen OParl-Standards im bestehenden RIS (SessionNet / ALLRIS / SD.NET) sowie Verpflichtung zu maschinenlesbaren statt gescannten PDF-Vorlagen.",
            "open_facts": "Lizenzkosten beim RIS-Anbieter und IT-Dienstleister abfragen.",
        },
        {
            "title": "Digitaler Mängelmelder & Online-Terminvergabe im Bürgerbüro mit Wartezeit-Monitoring",
            "instrument": "Anfrage & Service-Antrag",
            "level": "kommune",
            "effort_horizon": "Kurzfristig",
            "summary": "Auswertung der durchschnittlichen Terminwartezeiten im Bürgerbüro sowie Einführung bzw. Ausbau einer einfachen Online-Mängelmeldung (Schlaglöcher, defekte Laternen, wilder Müll) mit Rückmeldestatus.",
            "open_facts": "Aktuelle Wartezeiten und Nutzungszahlen der Online-Terminbuchung erfragen.",
        },
    ],
    "sicherheit_ordnung_sauberkeit": [
        {
            "title": "Beleuchtungs- und Angstraum-Check an Bahnhöfen, Unterführungen und Schulwegen",
            "instrument": "Prüfantrag mit Ortsbegehung",
            "level": "kommune",
            "effort_horizon": "Kurzfristig",
            "summary": "Gemeinsame Begehung gemeldeter dunkler Wegeverbindungen mit Ordnungsamt, Polizei und Bürgerschaft sowie schnelle Nachrüstung von Beleuchtung und Rückschnitt von Bewuchs.",
            "open_facts": "Liste bekannter Schwerpunkte beim Ordnungsamt und Bezirksdienst der Polizei anfragen.",
        },
        {
            "title": "Notfall-Infopunkte („Leuchttürme“) & aktueller Brandschutzbedarfsplan",
            "instrument": "Anfrage Bevölkerungsschutz",
            "level": "kommune",
            "effort_horizon": "Kurz- bis mittelfristig (Abstimmung mit Kreis)",
            "summary": "Abfrage zum Umsetzungsstand von Notstrom-Anlaufstellen bei längerem Stromausfall (BBK-Leitfaden) sowie zur personellen und technischen Ausstattung der örtlichen Feuerwehr.",
            "open_facts": "Schnittstelle zwischen kommunalem Krisenstab und Katastrophenschutz des Landkreises klären.",
        },
    ],
    "finanzen_wirtschaft_soziales": [
        {
            "title": "Fördermittel-Monitoring & jährlicher Förderbericht für den Finanzausschuss",
            "instrument": "Prüfantrag Haushaltssteuerung",
            "level": "kommune",
            "effort_horizon": "Sofort (entlastet den eigenen Haushalt)",
            "summary": "Einrichtung einer systematischen Übersicht über abgerufene und noch offene Landes-, Bundes- und EU-Förderprogramme, damit keine Zuschüsse wegen knapper Personalressourcen verfallen.",
            "open_facts": "Aktuelle personelle Zuständigkeit für Fördermittelakquise in der Verwaltung erfragen.",
        },
        {
            "title": "Vereins- und Ehrenamts-Entlastungspaket (Hallenvergabe & digitale Antragstellung)",
            "instrument": "Anfrage & Maßnahmenpaket",
            "level": "kommune",
            "effort_horizon": "Kurzfristig",
            "summary": "Vereinfachung der Sportstätten- und Vereinsförderanträge, transparente Hallenbelegungspläne sowie Prüfung kostenfreier Nutzung kommunaler Räume für gemeinnützige Vereine.",
            "open_facts": "Aktuelle Vereinsförderrichtlinie und Auslastungszahlen kommunaler Hallen abfragen.",
        },
    ],
}

POLICY_DOMAINS: List[Dict[str, Any]] = [
    {
        "id": "klima_hitze_gruen",
        "title": "Klimaanpassung, Hitzeschutz, Stadtgrün & Starkregen",
        "keywords": [
            "hitze", "hitzeschutz", "klima", "klimaanpassung", "baum", "bäume", "stadtgrün",
            "entsiegelung", "trinkbrunnen", "starkregen", "hochwasser", "beschattung",
            "haltestelle", "dachbegrünung", "fassadenbegrünung", "schwammstadt", "park", "grünfläche",
        ],
        "committee": "Umwelt-, Klima- und Grünflächenausschuss / Bauausschuss",
        "competency_status": "Eigener Wirkungskreis (Kommunale Selbstverwaltung, Art. 28 Abs. 2 GG)",
        "competency_note": (
            "Kommunen sind für kommunale Hitzeaktionspläne, öffentliche Grünflächen, Trinkwasserbrunnen im öffentlichen Raum "
            "(§ 50 Abs. 2 Wasserhaushaltsgesetz – WHG) sowie Begrünungs-/Freiflächensatzungen im Rahmen der Bauleitplanung zuständig. "
            "Nach dem Bundes-Klimaanpassungsgesetz (KAnG) sind Länder und Kommunen zur Erstellung von Klimaanpassungskonzepten angehalten."
        ),
        "verified_sources": [
            {
                "title": "Bundes-Klimaanpassungsgesetz (KAnG) – § 12 Klimaanpassungskonzepte für Kommunen",
                "publisher": "Bundesministerium der Justiz / BMUV",
                "url": "https://www.gesetze-im-internet.de/kang/",
                "excerpt": "§ 12 KAnG sieht die Erstellung flächendeckender, aufeinander abgestimmter Klimaanpassungskonzepte mit konkreten Maßnahmenplänen auf kommunaler Ebene vor.",
            },
            {
                "title": "Wasserhaushaltsgesetz (WHG) – § 50 Abs. 2 Öffentliche Trinkwasserbrunnen",
                "publisher": "Bundesministerium der Justiz",
                "url": "https://www.gesetze-im-internet.de/whg_2009/__50.html",
                "excerpt": "Zur Daseinsvorsorge gehört nach § 50 Abs. 2 WHG auch die Bereitstellung von Leitungswasser an öffentlich zugänglichen Orten durch Trinkwasserbrunnen, soweit technisch machbar und verhältnismäßig.",
            },
            {
                "title": "Förderrichtlinie Maßnahmen zur Anpassung an die Folgen des Klimawandels (DAS-Förderung)",
                "publisher": "BMUV / Zukunft – Umwelt – Gesellschaft (ZUG) gGmbH",
                "url": "https://www.z-u-g.org/aufgaben/foerderung-von-massnahmen-zur-anpassung-an-den-klimawandel/",
                "excerpt": "Fördert Kommunen bei Klimaanpassungskonzepten, Klimaanpassungsmanagern sowie investiven Vorbildmaßnahmen zur Hitze- und Starkregenvorsorge (naturbasierte Lösungen, Entsiegelung, Beschattung).",
            },
        ],
    },
    {
        "id": "verkehr_mobilitaet",
        "title": "Verkehr, Radwege, Schulwegsicherheit & ÖPNV",
        "keywords": [
            "verkehr", "radweg", "fahrrad", "tempo 30", "schulweg", "schulwegsicherheit",
            "zebrastreifen", "querungshilfe", "fußgängerüberweg", "elterntaxi", "bus",
            "öpnv", "haltestelle", "parken", "parkraum", "gehweg", "straße", "ampel", "kreuzung",
            "barrierefrei", "mobilität", "ladesäule", "carsharing", "fußgänger",
            "straßenbeleuchtung", "straßenlaterne", "laterne", "bordstein",
        ],
        "committee": "Verkehrs- und Mobilitätsausschuss / Planungsausschuss",
        "competency_status": "Geteilte Zuständigkeit (Straßenbaulastträger vs. Straßenverkehrsbehörde prüfen!)",
        "competency_note": (
            "WICHTIG: Der Rat entscheidet unmittelbar nur über Gemeindestraßen (kommunale Straßenbaulast). "
            "Bei Kreis-, Landes- oder Bundesstraßen (Ortsdurchfahrten) müssen der jeweilige Baulastträger (Kreis/Landesbetrieb Straßenbau) "
            "und die örtliche Straßenverkehrsbehörde nach § 45 StVO beteiligt werden. Seit der StVO-Novelle 2024 sind Tempo 30 auf Schulwegen, "
            "an Spielplätzen, Fußgängerüberwegen sowie Sonderfahrstreifen für Busse/Radverkehr nach § 45 StVO deutlich leichter anzuordnen."
        ),
        "verified_sources": [
            {
                "title": "Straßenverkehrs-Ordnung (StVO) – § 45 Verkehrszeichen und Verkehrseinrichtungen (inkl. StVO-Novelle 2024)",
                "publisher": "Bundesministerium der Justiz / BMDV",
                "url": "https://www.gesetze-im-internet.de/stvo_2013/__45.html",
                "excerpt": "§ 45 Abs. 9 StVO erlaubt erleichterte verkehrsrechtliche Anordnungen (u. a. Tempo 30 im unmittelbaren Bereich von Schulen, Kitas, Spielplätzen, hochfrequentierten Schulwegen, Einrichtungen für Menschen mit Behinderungen sowie Fußgängerüberwege).",
            },
            {
                "title": "Sonderprogramm ‚Stadt und Land‘ – Bundesfinanzhilfen für den Radverkehr",
                "publisher": "Bundesministerium für Digitales und Verkehr (BMDV) / Bundesamt für Logistik und Mobilität",
                "url": "https://www.mobilitaetsforum.bund.de/DE/Themen/Foerderung/Stadt-und-Land/stadt-und-land_node.html",
                "excerpt": "Fördert kommunale Radverkehrsinfrastruktur (sichere Radwege, Kreuzungsumbauten, Fahrradabstellanlagen, Radverkehrskonzepte) über die Länder mit hohen Förderquoten.",
            },
        ],
    },
    {
        "id": "schule_kita_jugend",
        "title": "Schulen (Schulträger), Kitas, Ganztag (OGS) & Jugend",
        "keywords": [
            "schule", "grundschule", "schulhof", "ogs", "ganztag", "kita", "kindergarten",
            "krippe", "spielplatz", "jugend", "jugendzentrum", "sanierung", "klassenraum",
            "toiletten", "schultoiletten", "digitalpakt", "tablet", "schulbau", "betreuung",
        ],
        "committee": "Schulausschuss / Jugendhilfeausschuss",
        "competency_status": "Abgrenzung Pflicht: Nur äußere Schulangelegenheiten & kommunale Jugendhilfe!",
        "competency_note": (
            "ZUSTÄNDIGKEITSFALLE BEACHTEN: Die Kommune ist als Schulträger ausschließlich für die äußeren Schulangelegenheiten zuständig "
            "(Schulgebäude, Sanierung, Toiletten, Mensa/OGS-Räume, Schulhöfe, IT-Infrastruktur, Schulsekretariate, Schulhausmeister). "
            "Für innere Schulangelegenheiten (Lehrermangel, Unterrichtsausfall, Lehrpläne, Klassengrößen) ist allein das Land (Schulaufsicht) zuständig! "
            "Bei Kitas/Jugendhilfe prüfen, ob die Stadt ein eigenes Jugendamt hat oder der Landkreis örtlicher Träger der öffentlichen Jugendhilfe ist."
        ),
        "verified_sources": [
            {
                "title": "Sozialgesetzbuch (SGB) Achtes Buch (VIII) – § 24 Anspruch auf Förderung in Tageseinrichtungen und Ganztagsförderung (GaFöG)",
                "publisher": "Bundesministerium der Justiz / BMFSFJ",
                "url": "https://www.gesetze-im-internet.de/sgb_8/__24.html",
                "excerpt": "§ 24 Abs. 4 SGB VIII (Ganztagsförderungsgesetz – GaFöG) begründet ab dem Schuljahr 2026/2027 stufenweise einen Rechtsanspruch auf Ganztagsbetreuung für Kinder im Grundschulalter.",
            },
            {
                "title": "Investitionsprogramm Ganztagsausbau – Finanzhilfen des Bundes für kommunale Schulträger",
                "publisher": "BMBF / BMFSFJ",
                "url": "https://www.ganztagsbildung.de/finanzhilfen/",
                "excerpt": "Unterstützt kommunale Schulträger bei Neubau, Umbau, Erweiterung und Ausstattung von Ganztagsräumen, Mensen und Außenflächen an Grundschulen.",
            },
        ],
    },
    {
        "id": "wohnen_stadtentwicklung",
        "title": "Wohnen, Bauleitplanung, Innenstadt & Leerstand",
        "keywords": [
            "wohnen", "wohnraum", "sozialwohnung", "bebauungsplan", "b-plan", "baugebiet",
            "nachverdichtung", "leerstand", "innenstadt", "gewerbe", "erbbaurecht", "bauland",
            "stellplatzsatzung", "städtebau", "quartier", "barrierefreiheit", "grundstück",
        ],
        "committee": "Stadtentwicklungs-, Planungs- und Bauausschuss",
        "competency_status": "Kernbereich kommunaler Selbstverwaltung (Planungshoheit nach Art. 28 Abs. 2 GG & BauGB)",
        "competency_note": (
            "Über Flächennutzungspläne, Bebauungspläne (§§ 1–10 BauGB), städtebauliche Verträge (§ 11 BauGB, z. B. Quoten für geförderten Wohnraum), "
            "Konzeptvergaben bei eigenen Grundstücken, Erbbaurecht und Stellplatzsatzungen hat der Rat unmittelbare Steuerungshoheit. "
            "Nicht kommunal regelbar ist hingegen das zivilrechtliche Mietpreisrecht (BGB/Mietpreisbremse = Bund bzw. Landesverordnung)."
        ),
        "verified_sources": [
            {
                "title": "Baugesetzbuch (BauGB) – § 1 Aufgabe, Begriff und Grundsätze der Bauleitplanung & § 11 Städtebaulicher Vertrag",
                "publisher": "Bundesministerium der Justiz / BMWSB",
                "url": "https://www.gesetze-im-internet.de/bbaug/",
                "excerpt": "Kommunen steuern die bauliche Nutzung in eigener Verantwortung durch Bauleitpläne (§ 2 Abs. 1 BauGB) und können über § 11 BauGB Bindungen für sozialen Wohnungsbau und Folgekosten vertraglich sichern.",
            },
            {
                "title": "Bund-Länder-Städtebauförderung (Lebendige Zentren / Sozialer Zusammenhalt / Wachstum und nachhaltige Erneuerung)",
                "publisher": "Bundesministerium für Wohnen, Stadtentwicklung und Bauwesen (BMWSB)",
                "url": "https://www.staedtebaufoerderung.info/",
                "excerpt": "Fördert die Aufwertung von Innenstädten, Ortskernbelebung, Umnutzung von Leerständen, Quartiersmanagement und klimagerechte Freiraumgestaltung auf Basis eines Integrierten Städtebaulichen Entwicklungskonzepts (ISEK).",
            },
        ],
    },
    {
        "id": "energie_waerme",
        "title": "Kommunale Wärmeplanung, Photovoltaik & Energieeffizienz",
        "keywords": [
            "wärme", "wärmeplanung", "fernwärme", "photovoltaik", "pv", "solar", "windkraft",
            "straßenbeleuchtung", "led", "energie", "stadtwerke", "bürgerenergie", "strom", "heizung",
        ],
        "committee": "Ausschuss für Umwelt, Energie und Gebäudewirtschaft / Haupt- und Finanzausschuss",
        "competency_status": "Kommunale Pflicht- und Selbstverwaltungsaufgabe (WPG + eigenes Liegenschaftsmanagement)",
        "competency_note": (
            "Nach dem Wärmeplanungsgesetz (WPG) i.V.m. den Landesgesetzen müssen Großstädte (>100.000 Einw.) bis 30.06.2026 und alle übrigen Kommunen "
            "bis spätestens 30.06.2028 einen kommunalen Wärmeplan vorlegen. Zudem entscheidet der Rat unmittelbar über PV-Anlagen auf kommunalen Dächern "
            "(Rathaus, Schulen, Sporthallen, Bauhof) und die Umrüstung der Straßenbeleuchtung."
        ),
        "verified_sources": [
            {
                "title": "Gesetz für die Wärmeplanung und zur Dekarbonisierung der Wärmenetze (Wärmeplanungsgesetz – WPG)",
                "publisher": "Bundesministerium der Justiz / BMWK / BMWSB",
                "url": "https://www.gesetze-im-internet.de/wpg/",
                "excerpt": "Verpflichtet zur flächendeckenden Erstellung kommunaler Wärmepläne bis zum 30.06.2026 (Kommunen > 100.000 Einwohner) bzw. 30.06.2028 (Kommunen <= 100.000 Einwohner).",
            },
            {
                "title": "Kommunalrichtlinie (Nationale Klimaschutzinitiative – NKI)",
                "publisher": "BMUV / Zukunft – Umwelt – Gesellschaft (ZUG) gGmbH",
                "url": "https://www.klimaschutz.de/de/foerderung/foerderprogramme/kommunalrichtlinie",
                "excerpt": "Bezuschusst Kommunen u. a. bei Energiemanagement, Umrüstung auf hocheffiziente LED-Außen- und Hallenbeleuchtung, Klimaschutzkonzepten und Radabstellanlagen.",
            },
        ],
    },
    {
        "id": "digitalisierung_verwaltung",
        "title": "Digitale Verwaltung, Bürgerservice, Transparenz & Open Data",
        "keywords": [
            "digital", "digitalisierung", "bürgeramt", "termin", "online", "ozg", "open data",
            "oparl", "ratsinformationssystem", "ris", "transparenz", "ki", "livestream", "bürgerbeteiligung",
            "mängelmelder", "formular", "serviceportal",
        ],
        "committee": "Digitalisierungs- und Organisationsausschuss / Hauptausschuss",
        "competency_status": "Kommunale Organisationshoheit (Art. 28 Abs. 2 GG) & OZG-Umsetzung",
        "competency_note": (
            "Die Ausgestaltung des Ratsinformationssystems (z. B. Aktivierung einer offenen OParl-Schnittstelle), die Einführung eines digitalen "
            "Mängelmelders, Livestreams öffentlicher Ratssitzungen (im Rahmen der Geschäftsordnung/Datenschutz) und Terminvergabeprozesse im Bürgerbüro "
            "liegen in der kommunalen Organisationshoheit – unter Beachtung des Direktionsrechts der Hauptverwaltungsbeamtin/des Hauptverwaltungsbeamten für den inneren Dienstbetrieb."
        ),
        "verified_sources": [
            {
                "title": "Onlinezugangsgesetz (OZG) & OZG-Änderungsgesetz (OZG 2.0)",
                "publisher": "Bundesministerium des Innern und für Heimat (BMI)",
                "url": "https://www.digitale-verwaltung.de/Webs/DV/DE/onlinezugangsgesetz/onlinezugangsgesetz-node.html",
                "excerpt": "Verankert die medienbruchfreie Ende-zu-Ende-Digitalisierung von Verwaltungsleistungen über BundID und einheitliche Nachnutzungs-Lösungen („Einer für Alle“ – EfA).",
            },
            {
                "title": "OParl – Offener Schnittstellen-Standard für kommunale Ratsinformationssysteme",
                "publisher": "Open Knowledge Foundation Deutschland e.V. / Vitako",
                "url": "https://oparl.org/",
                "excerpt": "Standardisierte JSON-Schnittstelle für den maschinenlesbaren Abruf öffentlicher Sitzungen, Vorlagen, Anträge und Beschlüsse aus gängigen Ratsinformationssystemen.",
            },
        ],
    },
    {
        "id": "sicherheit_ordnung_sauberkeit",
        "title": "Sicherheit, Sauberkeit, Feuerwehr & Bevölkerungsschutz",
        "keywords": [
            "sicherheit", "ordnungsamt", "sauberkeit", "müll", "abfall", "graffiti", "beleuchtung",
            "angstraum", "feuerwehr", "katastrophenschutz", "sirene", "notfall", "lärm", "hundekot",
        ],
        "committee": "Ausschuss für Sicherheit, Ordnung und Feuerwehr / Hauptausschuss",
        "competency_status": "Kommunale Ordnungsbehörde & örtlicher Brandschutzträger (Abgrenzung zur Landespolizei beachten!)",
        "competency_note": (
            "Kommunaler Ordnungsdienst, Abfallentsorgung/Stadtsauberkeit, Beleuchtung öffentlicher Wege sowie die Ausstattung der Freiwilligen Feuerwehr / "
            "Berufsfeuerwehr (Brandschutzbedarfsplan) sind originär kommunal. Für Strafverfolgung und allgemeinen Polizeivollzugsdienst ist die Landespolizei zuständig "
            "(Kooperation über kommunale Ordnungspartnerschaften möglich)."
        ),
        "verified_sources": [
            {
                "title": "BBK-Leitfaden Kommunales Krisenmanagement & Schutz Kritischer Infrastrukturen",
                "publisher": "Bundesamt für Bevölkerungsschutz und Katastrophenhilfe (BBK)",
                "url": "https://www.bbk.bund.de/DE/Themen/Krisenmanagement/Kommunales-Krisenmanagement/kommunales-krisenmanagement_node.html",
                "excerpt": "Empfehlungen zur Einrichtung von Krisenstäben, Notfall-Informationspunkten (Leuchttürmen bei Stromausfall) und abgestimmten Warnkonzepten auf Gemeinde- und Kreisebene.",
            },
        ],
    },
    {
        "id": "finanzen_wirtschaft_soziales",
        "title": "Kommunalfinanzen, Lokale Wirtschaft, Kultur, Sport & Ehrenamt",
        "keywords": [
            "haushalt", "finanzen", "steuer", "grundsteuer", "gewerbesteuer", "gewerbegebiet",
            "verein", "sport", "sporthalle", "schwimmbad", "kultur", "bibliothek", "ehrenamt",
            "senioren", "pflege", "barrierefrei", "bürgerschaftliches engagement",
        ],
        "committee": "Haupt- und Finanzausschuss / Fachausschuss für Wirtschaft, Sport, Kultur oder Soziales",
        "competency_status": "Kommunale Finanz- und Selbstverwaltungshoheit (Freiwillige Leistungen bei Haushaltssicherung prüfen!)",
        "competency_note": (
            "Bei Sport-, Kultur- und Vereinsförderung handelt es sich meist um freiwillige Selbstverwaltungsaufgaben. "
            "Befindet sich die Kommune in der Haushaltssicherung / vorläufigen Haushaltsführung, unterliegen neue freiwillige Ausgaben strengen "
            "Genehmigungsvorbehalten der Kommunalaufsicht – hier empfehlen sich vorrangig kostenneutrale Umschichtungen, Fördermittelakquise oder Prüfanträge."
        ),
        "verified_sources": [
            {
                "title": "KfW-Programm 208 – Investitionskredit Kommunen (Kommunale und soziale Infrastruktur)",
                "publisher": "KfW Bankengruppe",
                "url": "https://www.kfw.de/inlandsfoerderung/Öffentliche-Einrichtungen/Kommunale-und-soziale-Infrastruktur/",
                "excerpt": "Zinsgünstige langfristige Finanzierung für kommunale Investitionen in Schulen, Kitas, Sportstätten, Barrierefreiheit, Stadtentwicklung und Verwaltungsgebäude.",
            },
        ],
    },
]


def detect_state_code(city: str, explicit_state: str | None = None) -> str | None:
    """Detect Bundesland code from explicit selection or city name. Returns None if unknown (no silent fallback)."""
    if explicit_state and explicit_state.upper() in BUNDESLAENDER:
        return explicit_state.upper()
    cleaned = (city or "").strip().lower()
    if not cleaned:
        return None
    for m in MUNICIPALITY_CATALOG:
        if m["name"].lower() == cleaned:
            return m["state_code"]
    for hint, code in CITY_STATE_HINTS.items():
        if hint.strip() in cleaned:
            return code
    return None


# Durchsuchbare Liste deutscher Städte, Gemeinden & Landkreise (alle 16 Bundesländer) mit Koordinaten für Standort-Vorschlag
MUNICIPALITY_CATALOG: List[Dict[str, Any]] = [
    # Nordrhein-Westfalen (Städte & Kreise)
    {"name": "Kerpen", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.8719, "lon": 6.6961},
    {"name": "Rhein-Erft-Kreis", "state_code": "NW", "kind": "Landkreis", "council": "Kreistag", "lat": 50.9553, "lon": 6.6400},
    {"name": "Bergheim", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.9569, "lon": 6.6408},
    {"name": "Hürth", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.8775, "lon": 6.8764},
    {"name": "Frechen", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.9106, "lon": 6.8117},
    {"name": "Brühl", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.8278, "lon": 6.9056},
    {"name": "Pulheim", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.0000, "lon": 6.8000},
    {"name": "Erftstadt", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.8167, "lon": 6.7667},
    {"name": "Köln", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.9375, "lon": 6.9603},
    {"name": "Bonn", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.7374, "lon": 7.0982},
    {"name": "Düsseldorf", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.2277, "lon": 6.7735},
    {"name": "Dortmund", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.5136, "lon": 7.4653},
    {"name": "Essen", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.4556, "lon": 7.0116},
    {"name": "Duisburg", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.4344, "lon": 6.7623},
    {"name": "Bochum", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.4818, "lon": 7.2162},
    {"name": "Wuppertal", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.2562, "lon": 7.1508},
    {"name": "Münster", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.9607, "lon": 7.6261},
    {"name": "Bielefeld", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 52.0302, "lon": 8.5325},
    {"name": "Aachen", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.7753, "lon": 6.0839},
    {"name": "StädteRegion Aachen", "state_code": "NW", "kind": "Landkreis", "council": "Kreistag", "lat": 50.7750, "lon": 6.1800},
    {"name": "Kreis Düren", "state_code": "NW", "kind": "Landkreis", "council": "Kreistag", "lat": 50.8022, "lon": 6.4828},
    {"name": "Rhein-Sieg-Kreis", "state_code": "NW", "kind": "Landkreis", "council": "Kreistag", "lat": 50.7950, "lon": 7.2078},
    {"name": "Rheinisch-Bergischer Kreis", "state_code": "NW", "kind": "Landkreis", "council": "Kreistag", "lat": 50.9917, "lon": 7.1367},
    {"name": "Kreis Mettmann", "state_code": "NW", "kind": "Landkreis", "council": "Kreistag", "lat": 51.2500, "lon": 6.9739},
    {"name": "Rhein-Kreis Neuss", "state_code": "NW", "kind": "Landkreis", "council": "Kreistag", "lat": 51.1981, "lon": 6.6850},
    {"name": "Mönchengladbach", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.1805, "lon": 6.4428},
    {"name": "Gelsenkirchen", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.5177, "lon": 7.0857},
    {"name": "Krefeld", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.3388, "lon": 6.5853},
    {"name": "Paderborn", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.7189, "lon": 8.7575},
    {"name": "Siegen", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 50.8748, "lon": 8.0243},
    {"name": "Leverkusen", "state_code": "NW", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.0459, "lon": 7.0192},
    # Bayern
    {"name": "München", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 48.1351, "lon": 11.5820},
    {"name": "Landkreis München", "state_code": "BY", "kind": "Landkreis", "council": "Kreistag", "lat": 48.0800, "lon": 11.6500},
    {"name": "Nürnberg", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 49.4521, "lon": 11.0767},
    {"name": "Augsburg", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 48.3705, "lon": 10.8978},
    {"name": "Regensburg", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 49.0134, "lon": 12.1016},
    {"name": "Ingolstadt", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 48.7665, "lon": 11.4258},
    {"name": "Würzburg", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 49.7913, "lon": 9.9534},
    {"name": "Erlangen", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 49.5897, "lon": 11.0120},
    {"name": "Bamberg", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 49.8988, "lon": 10.9028},
    {"name": "Rosenheim", "state_code": "BY", "kind": "Stadt", "council": "Stadtrat", "lat": 47.8561, "lon": 12.1289},
    {"name": "Landkreis Starnberg", "state_code": "BY", "kind": "Landkreis", "council": "Kreistag", "lat": 47.9972, "lon": 11.3406},
    # Baden-Württemberg
    {"name": "Stuttgart", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 48.7758, "lon": 9.1829},
    {"name": "Karlsruhe", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 49.0069, "lon": 8.4037},
    {"name": "Mannheim", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 49.4875, "lon": 8.4660},
    {"name": "Freiburg im Breisgau", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 47.9990, "lon": 7.8421},
    {"name": "Landkreis Breisgau-Hochschwarzwald", "state_code": "BW", "kind": "Landkreis", "council": "Kreistag", "lat": 47.9500, "lon": 7.9800},
    {"name": "Heidelberg", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 49.3988, "lon": 8.6724},
    {"name": "Ulm", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 48.4011, "lon": 9.9876},
    {"name": "Heilbronn", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 49.1427, "lon": 9.2109},
    {"name": "Tübingen", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 48.5216, "lon": 9.0576},
    {"name": "Konstanz", "state_code": "BW", "kind": "Stadt", "council": "Gemeinderat", "lat": 47.6779, "lon": 9.1732},
    # Niedersachsen
    {"name": "Hannover", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 52.3759, "lon": 9.7320},
    {"name": "Region Hannover", "state_code": "NI", "kind": "Landkreis", "council": "Kreistag", "lat": 52.4200, "lon": 9.7500},
    {"name": "Braunschweig", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 52.2689, "lon": 10.5268},
    {"name": "Oldenburg", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 53.1435, "lon": 8.2146},
    {"name": "Osnabrück", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 52.2799, "lon": 8.0472},
    {"name": "Göttingen", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 51.5413, "lon": 9.9158},
    {"name": "Celle", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 52.6226, "lon": 10.0805},
    {"name": "Landkreis Celle", "state_code": "NI", "kind": "Landkreis", "council": "Kreistag", "lat": 52.6500, "lon": 10.1200},
    {"name": "Lüneburg", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 53.2464, "lon": 10.4115},
    {"name": "Wolfsburg", "state_code": "NI", "kind": "Stadt", "council": "Rat der Stadt", "lat": 52.4227, "lon": 10.7865},
    # Hessen
    {"name": "Frankfurt am Main", "state_code": "HE", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 50.1109, "lon": 8.6821},
    {"name": "Wiesbaden", "state_code": "HE", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 50.0782, "lon": 8.2398},
    {"name": "Kassel", "state_code": "HE", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 51.3127, "lon": 9.4797},
    {"name": "Darmstadt", "state_code": "HE", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 49.8728, "lon": 8.6512},
    {"name": "Marburg", "state_code": "HE", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 50.8022, "lon": 8.7668},
    {"name": "Gießen", "state_code": "HE", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 50.5841, "lon": 8.6784},
    {"name": "Main-Taunus-Kreis", "state_code": "HE", "kind": "Landkreis", "council": "Kreistag", "lat": 50.1000, "lon": 8.4500},
    # Sachsen
    {"name": "Leipzig", "state_code": "SN", "kind": "Stadt", "council": "Stadtrat", "lat": 51.3397, "lon": 12.3731},
    {"name": "Dresden", "state_code": "SN", "kind": "Stadt", "council": "Stadtrat", "lat": 51.0504, "lon": 13.7373},
    {"name": "Chemnitz", "state_code": "SN", "kind": "Stadt", "council": "Stadtrat", "lat": 50.8278, "lon": 12.9214},
    {"name": "Zwickau", "state_code": "SN", "kind": "Stadt", "council": "Stadtrat", "lat": 50.7189, "lon": 12.4939},
    {"name": "Landkreis Leipzig", "state_code": "SN", "kind": "Landkreis", "council": "Kreistag", "lat": 51.2000, "lon": 12.5500},
    # Rheinland-Pfalz
    {"name": "Mainz", "state_code": "RP", "kind": "Stadt", "council": "Stadtrat", "lat": 49.9929, "lon": 8.2473},
    {"name": "Koblenz", "state_code": "RP", "kind": "Stadt", "council": "Stadtrat", "lat": 50.3569, "lon": 7.5890},
    {"name": "Trier", "state_code": "RP", "kind": "Stadt", "council": "Stadtrat", "lat": 49.7499, "lon": 6.6371},
    {"name": "Kaiserslautern", "state_code": "RP", "kind": "Stadt", "council": "Stadtrat", "lat": 49.4401, "lon": 7.7491},
    {"name": "Ludwigshafen am Rhein", "state_code": "RP", "kind": "Stadt", "council": "Stadtrat", "lat": 49.4774, "lon": 8.4452},
    # Schleswig-Holstein
    {"name": "Kiel", "state_code": "SH", "kind": "Stadt", "council": "Ratsversammlung", "lat": 54.3233, "lon": 10.1228},
    {"name": "Lübeck", "state_code": "SH", "kind": "Stadt", "council": "Bürgerschaft", "lat": 53.8655, "lon": 10.6866},
    {"name": "Flensburg", "state_code": "SH", "kind": "Stadt", "council": "Ratsversammlung", "lat": 54.7937, "lon": 9.4470},
    {"name": "Kreis Pinneberg", "state_code": "SH", "kind": "Landkreis", "council": "Kreistag", "lat": 53.6600, "lon": 9.8000},
    # Brandenburg
    {"name": "Potsdam", "state_code": "BB", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 52.3906, "lon": 13.0645},
    {"name": "Cottbus", "state_code": "BB", "kind": "Stadt", "council": "Stadtverordnetenversammlung", "lat": 51.7563, "lon": 14.3329},
    {"name": "Landkreis Potsdam-Mittelmark", "state_code": "BB", "kind": "Landkreis", "council": "Kreistag", "lat": 52.2300, "lon": 12.7500},
    # Thüringen
    {"name": "Erfurt", "state_code": "TH", "kind": "Stadt", "council": "Stadtrat", "lat": 50.9848, "lon": 11.0299},
    {"name": "Jena", "state_code": "TH", "kind": "Stadt", "council": "Stadtrat", "lat": 50.9271, "lon": 11.5892},
    {"name": "Weimar", "state_code": "TH", "kind": "Stadt", "council": "Stadtrat", "lat": 50.9795, "lon": 11.3235},
    # Sachsen-Anhalt
    {"name": "Magdeburg", "state_code": "ST", "kind": "Stadt", "council": "Stadtrat", "lat": 52.1205, "lon": 11.6276},
    {"name": "Halle (Saale)", "state_code": "ST", "kind": "Stadt", "council": "Stadtrat", "lat": 51.4969, "lon": 11.9688},
    # Mecklenburg-Vorpommern
    {"name": "Rostock", "state_code": "MV", "kind": "Stadt", "council": "Bürgerschaft", "lat": 54.0924, "lon": 12.0991},
    {"name": "Schwerin", "state_code": "MV", "kind": "Stadt", "council": "Stadtvertretung", "lat": 53.6355, "lon": 11.4012},
    {"name": "Greifswald", "state_code": "MV", "kind": "Stadt", "council": "Bürgerschaft", "lat": 54.0865, "lon": 13.3923},
    # Saarland
    {"name": "Saarbrücken", "state_code": "SL", "kind": "Stadt", "council": "Stadtrat", "lat": 49.2402, "lon": 6.9969},
    {"name": "Regionalverband Saarbrücken", "state_code": "SL", "kind": "Landkreis", "council": "Regionalversammlung", "lat": 49.2600, "lon": 7.0100},
    # Stadtstaaten (Berlin, Hamburg, Bremen)
    {"name": "Berlin-Mitte", "state_code": "BE", "kind": "Bezirk", "council": "Bezirksverordnetenversammlung (BVV)", "lat": 52.5200, "lon": 13.4050},
    {"name": "Berlin-Pankow", "state_code": "BE", "kind": "Bezirk", "council": "Bezirksverordnetenversammlung (BVV)", "lat": 52.5690, "lon": 13.4020},
    {"name": "Berlin-Friedrichshain-Kreuzberg", "state_code": "BE", "kind": "Bezirk", "council": "Bezirksverordnetenversammlung (BVV)", "lat": 52.5015, "lon": 13.4310},
    {"name": "Hamburg-Altona", "state_code": "HH", "kind": "Bezirk", "council": "Bezirksversammlung", "lat": 53.5500, "lon": 9.9350},
    {"name": "Hamburg-Eimsbüttel", "state_code": "HH", "kind": "Bezirk", "council": "Bezirksversammlung", "lat": 53.5760, "lon": 9.9510},
    {"name": "Bremen", "state_code": "HB", "kind": "Stadt", "council": "Stadtteilbeirat (Bremen)", "lat": 53.0793, "lon": 8.8017},
    {"name": "Bremerhaven", "state_code": "HB", "kind": "Stadt", "council": "Stadtverordnetenversammlung (Bremerhaven)", "lat": 53.5396, "lon": 8.5809},
]


def locate_nearest_municipality(lat: float, lon: float) -> Dict[str, Any]:
    """Find the closest German municipality/county from coordinates using local Haversine distance (zero external tracking)."""
    import math

    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * r * math.asin(math.sqrt(a))

    ranked = sorted(
        ((_haversine_km(lat, lon, m["lat"], m["lon"]), m) for m in MUNICIPALITY_CATALOG),
        key=lambda x: x[0],
    )
    best_dist, best = ranked[0]
    alternatives = [
        {**m, "distance_km": round(d, 1), "state_name": BUNDESLAENDER[m["state_code"]]["name"]}
        for d, m in ranked[1:4]
    ]
    return {
        "match": {
            **best,
            "distance_km": round(best_dist, 1),
            "state_name": BUNDESLAENDER[best["state_code"]]["name"],
        },
        "alternatives": alternatives,
    }


def resolve_legal_framework(state_code: str, council_type: str) -> Dict[str, str]:
    """Return exact municipal OR county (Kreisordnung) legal citations depending on council_type."""
    bl = BUNDESLAENDER[state_code]
    is_county = any(w in (council_type or "").lower() for w in ("kreis", "landkreis"))

    if not is_county:
        return {
            "scope": "Gemeinde / Stadt",
            "law_short": bl["law_short"],
            "law_title": bl["law_title"],
            "motion_basis": bl["motion_basis"],
            "inquiry_basis": bl["inquiry_basis"],
            "budget_basis": bl["budget_basis"],
            "source_url": bl["source_url"],
        }

    # County-specific legal citations (checked against official state law portals on 2026-12-08)
    kreis_overrides: Dict[str, Dict[str, str]] = {
        "NW": {
            "law_short": "KrO NRW",
            "motion_basis": "§ 33 KrO NRW i.V.m. der Geschäftsordnung des Kreistags (Aufnahme von Vorschlägen einer Fraktion oder eines Fünftels der Kreistagsmitglieder in die Tagesordnung)",
            "inquiry_basis": "§ 28 / § 40 KrO NRW i.V.m. der Geschäftsordnung (Auskunfts- und Stellungnahmerecht gegenüber dem Landrat)",
            "budget_basis": "§ 53 KrO NRW i.V.m. §§ 75 ff. GO NRW (Kreishaushaltswirtschaft)",
            "verified_on": "2026-12-08",
        },
        "BY": {
            "law_short": "LKrO BY",
            "motion_basis": "Art. 25 und Art. 27 LKrO BY i.V.m. der Geschäftsordnung des Kreistags (Einberufung, Tagesordnung und Fraktionsrechte im Kreistag)",
            "inquiry_basis": "Art. 24 Abs. 3 und Art. 25 LKrO BY i.V.m. der Geschäftsordnung (Überwachungs- und Fragerecht der Kreisräte)",
            "budget_basis": "Art. 55 ff. LKrO BY (Haushaltswirtschaft des Landkreises)",
            "verified_on": "2026-12-08",
        },
        "BW": {
            "law_short": "LKrO BW",
            "motion_basis": "§ 29 LKrO BW i.V.m. der Geschäftsordnung des Kreistags (Verhandlungsgegenstand auf Antrag einer Fraktion / Quorum der Kreisräte)",
            "inquiry_basis": "§ 19 LKrO BW (Unterrichtungs- und Fragerecht der Kreisräte)",
            "budget_basis": "§ 48 LKrO BW i.V.m. §§ 77 ff. GemO BW (Haushaltswirtschaft des Landkreises)",
            "verified_on": "2026-12-08",
        },
        "HE": {
            "law_short": "HKO",
            "motion_basis": "§ 26a und § 32 HKO i.V.m. § 58 HGO (Bildung, Rechte und Antragsrecht der Fraktionen im Kreistag)",
            "inquiry_basis": "§ 29 Abs. 2 HKO (Überwachung der Kreisverwaltung durch Anfragen)",
            "budget_basis": "§ 52 HKO i.V.m. §§ 92 ff. HGO (Kreishaushalt)",
            "verified_on": "2026-12-08",
        },
        "SN": {
            "law_short": "SächsLKrO",
            "motion_basis": "§ 32 SächsLKrO i.V.m. der Geschäftsordnung des Kreistags (Verhandlungsgegenstand auf Antrag einer Fraktion oder eines Quorums von Kreisräten)",
            "inquiry_basis": "§ 24 SächsLKrO (Auskunfts- und Fragerecht gegenüber dem Landrat)",
            "budget_basis": "§ 61 SächsLKrO i.V.m. §§ 72 ff. SächsGemO (Kreishaushalt)",
            "verified_on": "2026-12-08",
        },
        "RP": {
            "law_short": "LKO RLP",
            "motion_basis": "§ 27 LKO RLP i.V.m. der Geschäftsordnung (Beratungsgegenstand auf Antrag einer Fraktion oder eines Viertels der Kreistagsmitglieder)",
            "inquiry_basis": "§ 26 LKO RLP (Unterrichtungs- und Fragerecht im Kreistag)",
            "budget_basis": "§ 57 LKO RLP i.V.m. §§ 93 ff. GemO RLP (Kreishaushalt)",
            "verified_on": "2026-12-08",
        },
        "SH": {
            "law_short": "KrO SH",
            "motion_basis": "§ 29 KrO SH i.V.m. der Geschäftsordnung (Tagesordnungspunkt auf Antrag einer Fraktion oder eines Drittels der Kreistagsabgeordneten)",
            "inquiry_basis": "§ 25 KrO SH (Unterrichtungs- und Akteneinsichtsrecht im Kreistag)",
            "budget_basis": "§ 57 KrO SH i.V.m. §§ 75 ff. GO SH (Kreishaushalt)",
            "verified_on": "2026-12-08",
        },
    }

    ov = kreis_overrides.get(state_code)
    if ov:
        return {
            "scope": "Landkreis / Kreistag",
            "law_short": ov["law_short"],
            "law_title": bl["kreis_law"],
            "motion_basis": ov["motion_basis"],
            "inquiry_basis": ov["inquiry_basis"],
            "budget_basis": ov["budget_basis"],
            "source_url": bl["source_url"],
        }

    # States with unified Kommunalverfassung (NI, BB, TH, ST, MV, SL) or city-states
    return {
        "scope": "Landkreis / Kreistag",
        "law_short": bl["law_short"],
        "law_title": bl["kreis_law"],
        "motion_basis": bl["motion_basis"],
        "inquiry_basis": bl["inquiry_basis"],
        "budget_basis": bl["budget_basis"],
        "source_url": bl["source_url"],
    }


_SYNONYM_SKIP = {
    "der", "die", "das", "den", "dem", "des", "ein", "eine", "einer", "einem", "einen", "eines",
    "und", "oder", "aber", "für", "von", "vom", "mit", "aus", "bei", "vor", "nach", "über", "unter",
    "seit", "durch", "gegen", "ohne", "nicht", "auch", "noch", "wird", "werden", "sind", "sein", "haben",
    "stadt", "gemeinde", "kreis", "land", "bund", "fraktion", "antrag", "anfrage",
}


def expand_synonyms(tokens: List[str]) -> List[str]:
    """Expand search tokens with curated municipal German synonyms (e.g. Refill -> Trinkwasserbrunnen)."""
    out = list(tokens)
    seen = {t.lower() for t in out}
    for tok in list(tokens):
        tl = tok.lower()
        if len(tl) < 3 or tl in _SYNONYM_SKIP:
            continue
        for group in SEARCH_SYNONYMS:
            if any(tl == g or (len(tl) >= 5 and len(g) >= 4 and (tl in g or g in tl)) for g in group):
                for syn in group:
                    if syn not in seen:
                        seen.add(syn)
                        out.append(syn)
    return out


def get_domain_measures(domain_id: str, topic: str, limit: int = 3) -> List[Dict[str, Any]]:
    """Return concrete curated municipal measures matching the policy domain and topic keywords."""
    items = MEASURE_CATALOG.get(domain_id) or MEASURE_CATALOG.get("finanzen_wirtschaft_soziales", [])
    topic_terms = expand_synonyms(
        [w.lower() for w in __import__("re").findall(r"[A-Za-zÄÖÜäöüß0-9]{3,}", topic or "")]
    )
    scored = []
    for idx, m in enumerate(items):
        hay = f"{m['title']} {m['summary']}".lower()
        score = sum(1 for t in topic_terms if t in hay)
        scored.append((-score, idx, m))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [x[2] for x in scored[:limit]]


def classify_policy_domain(topic: str, extra_context: str = "") -> Dict[str, Any]:
    """Match topic & source text (with synonym expansion) against the 8 municipal policy domains."""
    raw_words = __import__("re").findall(r"[A-Za-zÄÖÜäöüß0-9]{3,}", f"{topic} {extra_context}")
    expanded = " ".join(expand_synonyms(raw_words)).lower()
    combined = f"{topic} {extra_context} {expanded}".lower()
    best_domain = POLICY_DOMAINS[-1]
    best_score = 0
    for domain in POLICY_DOMAINS:
        score = sum(2 if kw in topic.lower() else 1 for kw in domain["keywords"] if kw in combined)
        if score > best_score:
            best_score = score
            best_domain = domain
    return best_domain
