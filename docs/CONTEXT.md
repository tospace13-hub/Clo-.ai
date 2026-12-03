# Context pack — facts already established (do not re-research)

Last verified: 2026-10-08. Each section says which sprint needs it.

## A. What TOS13 is (all sprints, skim once)

- **TOS13 — Textile Opportunity Space 13** (https://space13.to). A digital-physical fieldlab
  at the Textile Campus Tilburg, led by TU/e, part of the NewTexEco programme, funded by
  CLICKNL. 18 partner organisations. Central question: use data to create a sector-level
  digital orchestration layer for Dutch textile SMEs.
- Three work packages: **01 Encode / Connect** (orchestration platform that connects partners
  through TELL, matches SME questions to knowledge and capacity — *Cloé lives here*),
  02 Distill / Make (Hollanders, Vlisco, Vodde, TextielLab, Saxion), 03 Elevate / Retain
  value (ValueSort.ai, United Repair Centre, TexPlus, NXP, Saxion, ArtEZ, VNYX).
- Lineage: **WoTO** (BYBORRE's showroom) → **NewTexEco** (national network; TELL
  infrastructure) → **TOS13** (fieldlab).
- Partners (from `_data/partners.yml` on the site): TU/e, HvA, Saxion, ArtEZ, TextielMuseum
  & TextielLab Tilburg, TextielCampus Tilburg, Vlisco, EnhanceThat, Vodde, Fashion Tech Farm,
  Modint, Hollanders Printing Solutions, NewTexEco, ValueSort.ai, Stichting TexPlus, United
  Repair Centre, VNYX, NXP Semiconductors. Funder: CLICKNL.
- Contact: hello@space13.to, privacy@space13.to.
- Website repo: `tospace13-hub/tos13website` (Jekyll). Cloned read-only at
  `/home/user/tospace13-hub/tos13website` in the session that wrote this; re-clone if needed.
- Site statements that bind Cloé: the **AI statement** (`ai.md`) says no AI talks to you on
  the site today and "when a system built in the fieldlab interacts with people or
  generates content, we say so". The **privacy statement** (`privacy.md`) says join-form
  answers are used "to answer your request and involve you in the fieldlab", newsletter only
  with the tick, name/email/role never shared with NewTexEco. Both must be updated before Cloé
  messages anyone (Sprint 7).

## B. WoTO and Chloe (Sprint 0 persona, Sprint 4 composing)

- **WoTO = Window of Textile Opportunities**, launched by BYBORRE on 28 Oct 2021 at
  Naritaweg 70, Amsterdam: a physical walk-through of the textile supply chain, each stage
  (needle makers, machine makers, yarn suppliers, finishing) with its own space, plus
  BYBORRE Create workstations, panels, workshops.
- Launch consortium named in the press release (news.byborre.com, tag "woto"): machine
  makers **MEC by Santoni**, **Mayer & Cie**; material suppliers **Südwolle Group**,
  **XINAO**, **Nylstar (Hydrogen Technologies)**, **Sorona**, **Indorama Ventures / Sinterama**,
  **Trevira**; founding partner **Avery Dennison**; exhibitors **The Woolmark Company**,
  **Parley for the Oceans**; universities FIT, Parsons, AMFI, Saxion, London College of
  Fashion. Borre Akkersdijk is BYBORRE's co-founder.
- **Chloe** is the person who brought these companies together. The AI is **Cloé**, named
  after and modelled on her (the repo is "Cloé.ai"; GitHub turned the é into `-`, hence
  `Clo-.ai`). Spelling: *Chloe* for the human, *Cloé* for the AI, always signed
  "Cloé (AI)". Code identifiers are ASCII: package and CLI `cloe`, env vars `CLOE_*`. Her actual
  surname, role and writing samples are still to be collected (Sprint 0 open question).
- The full press-release text could not be read from the cloud session (host blocked, see
  section G). Read it on the MacBook and drop a copy into `docs/sources/woto-press-release.md`.

## C. Join form on space13.to (Sprint 1)

Backend: Google Apps Script (`_tools/join-form/Code.gs`) → first tab of the Google Sheet
"TOS13 join form responses" + notification email to hello@space13.to. Cloé reads the sheet
directly (`cloe ingest joinform`, Sheets API, read-only service account; Sprint 1) or a
CSV/XLSX export (`cloe ingest joinform <file>`). Tab `Responses` — header row checked
against the live sheet on 2026-10-08, identical to the list below. Tab `Unsubscribe` —
`submitted_at, email, responses_updated`. Columns of `Responses`, in order:

```
submitted_at, name, email, role,
trade_name, website, city, postcode, kvk, employees, year_start,
tier, tier_other, category, tags, outside_nl, on_tell,
interests, dpp_data, question,
consent_privacy, consent_newsletter,
tell_match, team_notes
```

- Multi-value fields are joined with `"; "`. `kvk`, `tell_match`, `team_notes` are filled by
  the team, never by the form. Cells starting with `= + - @` are stored with a leading `'`.
- `tier` values (TELL's own list): Fiber producer | Yarn & Textile producer (semi-finished
  products) | Garment production (finished product) | Wholesale | Retail | Brand | Collection
  & sorting of used textiles | Repair & Re-manufacturing | Recycling | Research & network
  organization | Other.
- `category`: Fashion | Home | Other. `outside_nl`: Yes | No. `on_tell`: Yes | No | Don't know.
- `interests`: Becoming an associate partner | Bringing a case from my organisation |
  Visiting the fieldlab | Something else. `dpp_data`: Not yet | Partly | Yes.
- `consent_privacy` = "Yes" (required; "stores my answers to follow up on this request").
  `consent_newsletter` = "Yes" or empty; the unsubscribe form sets it to "No". **This is the
  consent ledger's seed.** No SMS consent exists on the form yet — phone numbers are not
  even collected. Cloé may only SMS people who gave a number and said yes (Sprint 5 policy).

## D. TELL — tell.newtexeco.nl (Sprint 1, Sprint 3)

- Textile Ecosystem Living Lab, NewTexEco's map of ~11,000 Dutch TCLF companies from a
  Modint-KvK 2021 dataset. Built by Francesco Sollitto and Troy Nachtigall (AMFI/HvA).
  Code: `r4nd0m4gent/TELL_NTE` (public; cloned read-only at
  `/home/user/r4nd0m4gent/tell_nte` in the session that wrote this). Dash + Flask, MySQL on
  DigitalOcean, Excel fallback `data/companies.xlsx`.
- DB env (`db/mysql/.env`): `DB_USER DB_PASSWORD DB_HOST DB_NAME DB_PORT=25060 DB_CA_CERT`,
  `mysql+pymysql://…`, SSL required. Ask the TELL team for read-only credentials; never
  commit them.
- Tables: `organizations` (id, trade_name, city, postcode, status, website, employees,
  surface, year_start, legal_form, main_activity, new_main, activity_2, activity_3),
  `tags` (id, tags, category, tier, tier_original), `tags_scraped` (id, trade_name, website,
  tags_old, tags_new — curated tags + scraped keywords/bigrams), `company_class` (id,
  company_class: SME / Multinational / Frontrunner / Unclassified), `geographies` (city,
  region, latitude, longitude), `affiliations` (org_id + one flag column per consortium:
  `newtexeco2026`, `newtexeco2023`), `scraping17092026` (website, `Website emails`,
  `Website languages`, `English keywords`, `English bigrams` — the TELL scraper's output,
  emails separated by `"; "`).
- Dashboard export (no auth): `https://tell.newtexeco.nl/dashboard/export/companies.xlsx?f=<b64 json>`
  → columns Company, City, Region, Website, Employees, Surface (m2), Founded, Legal form,
  Status, Product category, Supply chain tier, Company class, Email contacts, Keywords.
  Empty `f` exports everything. Prefer this export over DB access for v1.
- Contribution form at `/contribute/` writes `additions`, `edits`, `comments` tables — Cloé
  can propose edits there instead of writing to TELL directly.
- Identity key for matching Cloé ↔ TELL: normalised website domain, then trade_name + city.

## E. Research library sources (Sprint 2)

- **m-dpp.nl/nl_funding_network.html**: M-DPP's "NL Textile Research Funding Network —
  All Sources" page. M-DPP (Molecular Digital Physical Product Passport) is NWO/SIA-funded
  and HvA-led; partners include BYBORRE, Dutch Circular Textile Valley and Knitwear Lab.
  The site's source is the **public repo `github.com/MDPP-ops/MDPP_Website`** (Jekyll on
  GitHub Pages, CNAME m-dpp.nl, made by the TOS13 team; checked 2026-10-13 at commit
  836204b). The page is a **D3 network drawn in the browser**; its HTML has no project list.
  Its data are three JSON files in the repo:
  - `cordis_textile_projects.json` (28 MB): 8,429 H2020 and Horizon Europe projects. Built
    by `fetch_cordis_bulk.py` from the official CORDIS open-data ZIPs
    (`cordis.europa.eu/data/cordis-HORIZONprojects-xlsx.zip`, `…h2020projects…`), filtered
    on a textile/fashion keyword list. Fields: `project_id, acronym, title_en, programme,
    funding_scheme, start_date, end_date, status, total_cost, ec_grant(_num), objective`
    (cut at 1,200 characters), `topics, project_members[{organisation, country, role,
    activityType}], project_page_url`, plus `_pi_*` and `_matched_terms`.
  - `erasmus_textile_projects.json` (21 MB): 6,631 Erasmus+ projects, the same shape plus
    `key_action, call_year, project_website`.
  - `nwo_textile_raw.json` (4,090 NWO/SIA projects, not filtered) and
    `nwo_fashion_textile_filtered.json` (124 projects). Members are named researchers with
    ORCIDs; `products` lists publications, with DOIs.

  The page keeps EU projects with a Dutch member: **1,983 CORDIS** (1,102 H2020, 881
  Horizon Europe) and **423 Erasmus+**, plus the NWO projects. M-DPP's keyword match is
  broad ("value chain", "coating"), so only 785 of the 2,530 mention a textile term.
  There are 1,765 distinct Dutch organisations. Nothing in the datasets lists
  deliverables; those are on CORDIS results pages.
- Expect project entries to resolve to **CORDIS** (`https://cordis.europa.eu/project/id/<id>`;
  results/deliverables under `/project/id/<id>/results`; CORDIS also has a JSON API and
  bulk datasets). Other likely sources: project websites, Zenodo, OpenAIRE.
- Textile/DPP context the library will be asked about: ESPR Digital Product Passport (EU DPP
  registry live since July 2026, textile delegated act expected 2027), EPR/UPV textiles NL,
  CIRPASS-2 deliverables, JRC textile DPP data points study (May 2026).

## F. Operational surfaces (Sprint 5, Sprint 6)

- **MacBook Pro server**: runs Claude Code under the team's Claude Max subscription. Used
  for work orders that need a person nearby or a logged-in browser (LinkedIn, blocked hosts,
  reading the WoTO press release). Cloud sessions execute sprints; the MacBook executes
  `docs/workorders/`.
- Runtime API calls from Cloé (research, summaries, drafting) need an `ANTHROPIC_API_KEY`
  — separate from Max. Every LLM job in Cloé must also be runnable as a work order so a
  Max session can do it instead (sprint.md → "Two engines, one contract").
- Slack workspace channels: #ai-log (AI session updates), #ai, #wp1 (Encode), #coordination,
  #core-partners (private), #associate-partners, #communications.

## G. Hosts blocked from cloud sessions (network policy)

`m-dpp.nl`, `news.byborre.com`, `thenextcartel.com`, `www.byborre.com`, `space13.to`,
`www.space13.to` returned "blocked by the network egress proxy" (re-tested 2026-10-08).
`tell.newtexeco.nl` is blocked too (proxy 403 on 2026-12-03, export and home page).
On 2026-10-09 the Sprint 2 session also found `cordis.europa.eu`, `ec.europa.eu` (where
CORDIS deliverables download from), `zenodo.org` and `data.europa.eu` blocked (proxy 403).
The research-library sources are therefore MacBook-only until the environment allows them.
The team has asked for them to be allowed. For space13.to, the site's source is the
`tospace13-hub/tos13website` repo on GitHub, which is reachable — read that instead of the
live site. Either add them under *Allowed domains* in the
environment settings (https://code.claude.com/docs/en/cloud-environments#network-access) or
fetch them on the MacBook and commit the HTML into `tests/fixtures/`. `pypi.org` and
GitHub work.

## H. PONT: orchestrating as a design competence (`cloe orchestrate`)

Source: Jotte de Koning & Willem-Jan Renger, "Orkestreren als ontwerpcompetentie", De
Publieke Ontwerppraktijk (PONT), October 2025
(`depubliekeontwerppraktijk.nl/wp-content/uploads/2025/10/PONT_ORKESTREREN.pdf`; host
blocked from cloud sessions; the team shared the PDF on 2026-10-20). It is one of PONT's
four design competences, with reframen, integreren and vormgeven. The team's ACT × PONT
proposal (Drive, "ACT x PONT", March 2026) asks for "een orkestrerende kracht die beweging
organiseert waar regie ontbreekt" (an orchestrating force that creates movement where no one
has the lead) across Brabant, Oost-Nederland and Amsterdam, linking regional and national
policy within the European context.

- **Definition:** "het vermogen om in complexe contexten de inzet van verschillende actoren,
  belangen en tijdspaden zo met elkaar te verbinden dat er samenhang, momentum en beweging
  ontstaat" (the ability to connect the efforts, interests and timelines of different
  actors so that coherence, momentum and movement emerge). It is not about power or formal
  leadership but about *verbindend sturen* (connective steering). The designer is an
  arranger or concertmaster, not the conductor, and a *boundary spanner* who learns
  stakeholders' languages and makes options visible and tangible.
- **The competence:** guiding multi-stakeholder processes, guarding timing and sequence,
  and making discomfort manageable. Its basis is finding people and connecting them: "wie
  betrek je wanneer, en hoe zorg je dat hun bijdrage relevant blijft, voor het proces en
  voor henzelf?" (who do you involve when, and how do you keep their contribution relevant,
  for the process and for themselves?)
- **Three components:**
  1. *Sturen maar niet besturen* (steer, don't govern): bringing the right people together
     without formal power. **Stakeholder timing**: who is needed when. People involved too
     late, or a crucial voice missing, stall a process; people held too long drop out.
     **Stakeholder staging**: involving people so their input has value. Resistance and
     tension are handled constructively: friction can be needed, but it must stay
     manageable. Practices: scenarios and visualisations, formats that make differences
     discussable without escalation, prototypes that make policy options tangible, and
     small interventions (a workshop, a shared map, a shared vocabulary) at the right
     moment. "Niet door te beslissen, maar door het proces zó te orkestreren dat beslissen
     mogelijk wordt" (not by deciding, but by orchestrating the process so that deciding
     becomes possible). This component is the upper half of the model (seeking access to
     mandate).
  2. *Signaleren en navigeren* (signal and navigate): mapping the context and moving
     across system levels (micro, meso, macro; from the kitchen table to regional
     strategy). It means recognising patterns, tensions, opportunities and blockages,
     questioning frames (reframing is a precondition), and working in a "permanent beta".
     It runs through all quadrants.
  3. *Ruimte maken en ruimte benutten* (make space and use space): in the short term,
     experiments, pilots and temporary interventions within the given rules. In the long
     term, translating those experiences into structural change and stronger learning
     capacity. It involves timing and sequence, radical transparency and strategic
     positioning of experiments; small steps build trust and act as catalysts.
- **The model (2×2):** access to mandate (top) or working with stakeholders (bottom),
  crossed with short term (left) or long term (right):
  - *timing & mandaat*: for example, using a steering meeting's momentum to present an
    experiment and win formal support. Value: guard timing and sequence; involve
    administrators at the right moment so they feel ownership.
  - *strategische orkestratie*: aligning the order and intensity of transition steps with
    the board or alderman, and recalibrating policy iteratively. Value: anchor change
    structurally, couple experiments to policy, build legitimacy.
  - *ruimte benutten met betrokkenen*: a studio, a small intervention or a pilot where
    stakeholders experiment together. Value: release energy, learn from direct
    experience, build support.
  - *ruimte maken met betrokkenen*: keeping stakeholders involved in vision development
    and structural change. Value: connect small experiences to a larger transition;
    develop long-term collaboration.
- **Closing chord:** a repertoire of interventions and a sharp sense of context. Anchor
  lessons, successes and failures alike, in the organisation's collective memory, so they
  are not rediscovered each time. Shared ownership, openness to friction, the courage to
  experiment, care for the long term.

## I. Company research sources (Sprint 3)

Researched 2026-10-16; the code is `src/cloe/sources/registers.py` (`CATALOGUE`, 50 sources
in 8 groups) and `cloe research <company> --list-sources` prints them with the URLs filled
in for that company. Do not re-research; add a source by adding a `Register`.

- **The KvK number is the key.** TELL's dashboard export (§D) has no KvK column; whether
  TELL's DB `organizations.id` is the KvK number is an open question for the TELL team.
  Cloé takes the number from `company.kvk`, `--kvk`, the company's own site
  (Handelsregisterwet art. 27 obliges Dutch companies to print it; `web.find_kvk`), or the
  KVK API's name search (`kvk_zoeken`).
- **Identity (KvK-keyed):** KVK API (developers.kvk.nl: Zoeken is free with a key,
  Basisprofiel is metered; `CLOE_KVK_API_KEY`), OpenKVK on overheid.io (free tier,
  `CLOE_OVERHEIDIO_API_KEY`), OpenCorporates (`/companies/nl/<kvk>`, open page; API
  rate-limited without a key), Wikidata (property P3220 = KvK number, SPARQL), Wikipedia.
  Never scrape kvk.nl's own search (a JS app; its terms forbid it).
- **Official publications:** zoek.officielebekendmakingen.nl has an SRU 2.0 endpoint
  (CQL `cql.textAndIndexes="<name>"`): Staatscourant (faillissement, surseance, fusie,
  splitsing, ontbinding), Gemeenteblad/Provinciaal blad (vergunningen at the address),
  Kamerstukken. Centraal Insolventieregister (by KvK number, a person). Rechtspraak: the
  open-data API has no full-text search; the site does.
- **Funding and procurement:** M-DPP's 2,530 projects are already loaded (match the
  company among `project.nl_orgs_json`); projecten.rvo.nl (Dutch subsidies), CORDIS,
  Kohesio (EFRO/ESF/Interreg), EU Financial Transparency System, TED and TenderNed
  (awards for workwear, linen, uniforms), keep.eu.
- **IP and certifications:** Espacenet / Google Patents / NL octrooiregister, TMview (trade
  names to search for), GOTS, Textile Exchange, OEKO-TEX, Fair Wear, B Corp, SBTi, UPV
  Textiel (producer register: public or not, to check), ANBI (for stichtingen).
- **News:** Google News RSS (nl and en), Bing News RSS, GDELT DOC 2.0 (all open, parsed by
  code); trade press with a site search (Textilia, FashionUnited, Modint, Innovation in
  Textiles, Ecotextile, Knitting Industry); `registers.PRESS_DOMAINS` for `site:` searches
  in the API engine; YouTube; the Wayback CDX API for the site's history.
- **Academic:** OpenAlex (`raw_affiliation_strings.search`), Crossref (`query.affiliation`),
  Zenodo — open JSON, parsed by code.
- **People:** the company's own team page; LinkedIn only as a person-in-the-loop work order.
- **HvA library (a logged-in person):** Nexis Uni is the full-text archive of Dutch
  newspapers — the real "every article"; Company.info adds annual-accounts figures.
- **Considered and left out:** CBS (aggregates only), Kadaster and KvK jaarrekeningen
  (paid), Bing News API (retired), DuckDuckGo HTML (terms), Common Crawl (no reverse
  lookup), Arbeidsinspectie openbaarmaking (rarely textile SMEs), Google Maps / Trustpilot
  (reviews), Crunchbase / Dealroom (paid), Instagram / Facebook / X (never scraped).
- **Reachability (2026-10-16, proxy 403 from the cloud session, do not retry):**
  tell.newtexeco.nl, api.kvk.nl, www.kvk.nl, openkvk.nl, api.overheid.io,
  zoek.officielebekendmakingen.nl, repository.overheid.nl, uitspraken.rechtspraak.nl,
  data.rechtspraak.nl, www.rvo.nl, ted.europa.eu, news.google.com, www.bing.com,
  api.gdeltproject.org, web.archive.org, opencorporates.com, api.opencorporates.com,
  drimble.nl, www.cbs.nl, textilia.nl, www.modint.nl, fashionunited.nl, nos.nl, fd.nl,
  www.wikidata.org, query.wikidata.org, nl.wikipedia.org, api.crossref.org,
  export.arxiv.org. The parsers were written from the formats' documentation and tested on
  hand-written fixtures (`tests/fixtures/site/README.md`); the MacBook runs them live and
  saves the real responses over the fixtures.

## J. The TOS13 partner CRM (cohorts, contact rules, the record of what Cloé does)

Seen on the MacBook on 2026-12-03 (read-only). Nothing personal is copied here.

- **Where:** `~/Projects/tos13-crm` on the team's MacBook: one `app.py`, SQLite at
  `data/crm.db` (never in git), started at login. Its code is in a **private** GitHub
  repository under Troy's account; `tospace13-hub/TOS-CRM` exists, is public and is empty.
  Read its `README.md`, `API.md` and `DECISIONS.md` there before building on it. On the same
  machine Cloé's checkout is `~/Projects/Clo-.ai`.
- **Cohorts:** table `orgs(id, name UNIQUE, type, website, notes, do_not_contact,
  dnc_reason, optout_channels, archived, …)`. `type = 'core'` is the alpha wave: the 17
  consortium organisations, seeded from `seed/partners.yml` (the same list as the
  space13.to footer: TU/e, HvA, Saxion, ArtEZ, TextielMuseum and TextielLab Tilburg,
  TextielCampus Tilburg, Vlisco, EnhanceThat, Vodde, Fashion Tech Farm, Modint, Hollanders
  Printing Solutions, NewTexEco, Stichting TexPlus, United Repair Centre, VNYX, NXP
  Semiconductors). `type = 'additional'` is the beta wave: 43 organisations on 2026-12-03,
  some of them single people. Production is the rest of TELL.
- **Contacts:** `contacts(org_id, name, role, email, phone, categories, notes,
  do_not_contact, optout_channels)`. On 2026-12-03, 11 of the 17 core organisations had no
  contact yet.
- **API for Cloé** (`/api/v1`, bearer token in the Mac's keychain, service `tos13-crm`,
  account `cloe-api-token`; the address is in the CRM's `config.json`, a tailnet address,
  so it is reachable from the MacBook and not from the cloud):
  `GET /partners?type=core|additional`, `GET /partners/{id}`, `GET /contacts?…`,
  `GET /can-contact?contact_id=|partner_id=&channel=` → `{allowed, reasons}`,
  `POST /messages` (log every message sent or received; `external_id` makes it safe to
  repeat), `POST /needs-human`, `POST /pause` (on only). Channels: `meeting call email
  whatsapp other`. Everything written with the token is stored as "Cloé (AI)".
- **The CRM's rule for Cloé:** ask `can-contact` before sending, send only if `allowed`,
  then log the message. That sits beside Cloé's own gates (consent, approval, the 14-day
  cap); neither replaces the other.
- Reading the database while the service runs: open it with `?immutable=1`; a plain
  read-only open fails when the session may not write next to the file.

