"""SQLite store: schema as numbered migrations, a connection helper, and the audit log.

`PRAGMA user_version` records how many migrations have run, so `migrate()` is idempotent.
Never edit a migration that has shipped; append a new one.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MIGRATIONS: list[str] = [
    # 1 — the Sprint 0 schema (sprint.md → Architecture → Data model).
    """
    CREATE TABLE company (
        id          INTEGER PRIMARY KEY,
        name        TEXT NOT NULL,
        domain      TEXT UNIQUE,
        website     TEXT,
        city        TEXT,
        postcode    TEXT,
        kvk         TEXT,
        tier        TEXT,
        category    TEXT,
        employees   TEXT,
        year_start  INTEGER,
        tell_id     TEXT,
        lang        TEXT,
        created_at  TEXT NOT NULL,
        updated_at  TEXT NOT NULL
    );
    CREATE TABLE person (
        id          INTEGER PRIMARY KEY,
        company_id  INTEGER REFERENCES company(id) ON DELETE SET NULL,
        name        TEXT,
        email       TEXT UNIQUE COLLATE NOCASE,
        phone       TEXT,
        role        TEXT,
        lang        TEXT,
        created_at  TEXT NOT NULL
    );
    CREATE INDEX person_company ON person(company_id);
    CREATE TABLE consent (
        id          INTEGER PRIMARY KEY,
        person_id   INTEGER NOT NULL REFERENCES person(id) ON DELETE CASCADE,
        channel     TEXT NOT NULL CHECK (channel IN ('email', 'sms')),
        purpose     TEXT NOT NULL CHECK (purpose IN ('followup', 'newsletter', 'cloe_updates')),
        status      TEXT NOT NULL CHECK (status IN ('yes', 'no', 'unknown')),
        source      TEXT,
        evidence    TEXT,
        at          TEXT NOT NULL
    );
    CREATE INDEX consent_lookup ON consent(person_id, channel, purpose, at);
    CREATE TABLE source (
        id          INTEGER PRIMARY KEY,
        url         TEXT,
        kind        TEXT NOT NULL CHECK (kind IN ('joinform', 'tell', 'web', 'pdf', 'cordis',
                                                  'workorder', 'inbound', 'manual')),
        fetched_at  TEXT NOT NULL,
        sha256      TEXT,
        raw_path    TEXT
    );
    CREATE INDEX source_sha ON source(sha256);
    CREATE TABLE fact (
        id          INTEGER PRIMARY KEY,
        company_id  INTEGER NOT NULL REFERENCES company(id) ON DELETE CASCADE,
        kind        TEXT NOT NULL CHECK (kind IN ('does', 'makes', 'needs', 'has_data', 'project',
                                                  'event', 'contact', 'other')),
        text        TEXT NOT NULL,
        confidence  REAL NOT NULL DEFAULT 0.5 CHECK (confidence BETWEEN 0 AND 1),
        source_id   INTEGER REFERENCES source(id) ON DELETE SET NULL,
        observed_at TEXT NOT NULL,
        expires_at  TEXT,
        flags       TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX fact_company ON fact(company_id, kind);
    CREATE TABLE project (
        id               INTEGER PRIMARY KEY,
        acronym          TEXT,
        title            TEXT NOT NULL,
        programme        TEXT,
        cordis_id        TEXT UNIQUE,
        url              TEXT,
        start_date       TEXT,
        end_date         TEXT,
        partners_nl_json TEXT NOT NULL DEFAULT '[]'
    );
    CREATE TABLE document (
        id           INTEGER PRIMARY KEY,
        source_id    INTEGER REFERENCES source(id) ON DELETE SET NULL,
        project_id   INTEGER REFERENCES project(id) ON DELETE SET NULL,
        title        TEXT NOT NULL,
        summary      TEXT,
        tags_json    TEXT NOT NULL DEFAULT '[]',
        lang         TEXT,
        published_at TEXT,
        body_path    TEXT
    );
    CREATE VIRTUAL TABLE document_fts USING fts5(
        title, summary, tags, body, tokenize = 'unicode61 remove_diacritics 2'
    );
    CREATE TABLE need (
        id          INTEGER PRIMARY KEY,
        company_id  INTEGER NOT NULL REFERENCES company(id) ON DELETE CASCADE,
        text        TEXT NOT NULL,
        kind        TEXT,
        status      TEXT NOT NULL DEFAULT 'open',
        source_id   INTEGER REFERENCES source(id) ON DELETE SET NULL
    );
    CREATE TABLE match (
        id               INTEGER PRIMARY KEY,
        company_id       INTEGER NOT NULL REFERENCES company(id) ON DELETE CASCADE,
        document_id      INTEGER REFERENCES document(id) ON DELETE CASCADE,
        other_company_id INTEGER REFERENCES company(id) ON DELETE CASCADE,
        score            REAL NOT NULL,
        rationale        TEXT NOT NULL,
        status           TEXT NOT NULL DEFAULT 'proposed'
                         CHECK (status IN ('proposed', 'approved', 'rejected', 'used')),
        created_at       TEXT NOT NULL
    );
    CREATE TABLE message (
        id              INTEGER PRIMARY KEY,
        person_id       INTEGER REFERENCES person(id) ON DELETE SET NULL,
        channel         TEXT NOT NULL CHECK (channel IN ('email', 'sms')),
        direction       TEXT NOT NULL CHECK (direction IN ('out', 'in')),
        thread_id       TEXT,
        subject         TEXT,
        body            TEXT NOT NULL,
        lang            TEXT,
        status          TEXT NOT NULL CHECK (status IN ('draft', 'blocked', 'approved', 'sent',
                                                        'failed', 'received')),
        tone_version    TEXT,
        tone_score      REAL,
        approved_by     TEXT,
        approved_at     TEXT,
        sent_at         TEXT,
        provider_id     TEXT,
        content_sha256  TEXT,
        match_ids_json  TEXT NOT NULL DEFAULT '[]',
        flags           TEXT NOT NULL DEFAULT '',
        created_at      TEXT NOT NULL
    );
    CREATE INDEX message_person ON message(person_id, direction, sent_at);
    CREATE TABLE work_order (
        id          INTEGER PRIMARY KEY,
        kind        TEXT NOT NULL,
        status      TEXT NOT NULL DEFAULT 'open',
        path        TEXT NOT NULL,
        result_path TEXT,
        created_at  TEXT NOT NULL,
        ingested_at TEXT
    );
    CREATE TABLE event (
        id      INTEGER PRIMARY KEY,
        at      TEXT NOT NULL,
        actor   TEXT NOT NULL,
        action  TEXT NOT NULL,
        ref     TEXT NOT NULL DEFAULT '',
        detail  TEXT NOT NULL DEFAULT '{}'
    );
    CREATE INDEX event_action ON event(action, at);
    """,
    # 2 — Sprint 1: TELL's company class for the profile header; the name+city identity key
    # (records.identity_key) so matching is an index lookup; the suppression list that keeps
    # `cloe forget` from being undone by the next import (sha256 of the email only).
    """
    ALTER TABLE company ADD COLUMN company_class TEXT;
    ALTER TABLE company ADD COLUMN identity_key TEXT;
    CREATE INDEX company_identity ON company(identity_key);
    CREATE TABLE forgotten (
        email_sha256 TEXT PRIMARY KEY,
        at           TEXT NOT NULL
    );
    """,
    # 3 — Sprint 1 follow-up (team decisions 2026-10-09): person flags (`rejoined`: the
    # welcome says so and shows what we know about their company) and colleague links:
    # two people from one company who registered separately. Names are shared only when
    # both said yes.
    """
    ALTER TABLE person ADD COLUMN flags TEXT NOT NULL DEFAULT '';
    CREATE TABLE colleague_link (
        id           INTEGER PRIMARY KEY,
        company_id   INTEGER NOT NULL REFERENCES company(id) ON DELETE CASCADE,
        newcomer_id  INTEGER NOT NULL REFERENCES person(id) ON DELETE CASCADE,
        existing_id  INTEGER NOT NULL REFERENCES person(id) ON DELETE CASCADE,
        newcomer_ok  TEXT NOT NULL DEFAULT 'unknown'
                     CHECK (newcomer_ok IN ('yes', 'no', 'unknown')),
        existing_ok  TEXT NOT NULL DEFAULT 'unknown'
                     CHECK (existing_ok IN ('yes', 'no', 'unknown')),
        status       TEXT NOT NULL DEFAULT 'detected'
                     CHECK (status IN ('detected', 'asked', 'connected', 'declined')),
        created_at   TEXT NOT NULL,
        updated_at   TEXT NOT NULL,
        UNIQUE (newcomer_id, existing_id)
    );
    """,
    # 4 — Sprint 2: the research library card (library.DocumentCard) next to each document:
    # one line, the kind of document, the full card as JSON (topics, data offered, tiers,
    # needs — filtered with json_each), flags (instruction_like), when it was added and the
    # source hash it was made from (a changed source gets a new card). One document per
    # source.
    """
    ALTER TABLE document ADD COLUMN one_line TEXT;
    ALTER TABLE document ADD COLUMN doc_type TEXT;
    ALTER TABLE document ADD COLUMN card_json TEXT NOT NULL DEFAULT '{}';
    ALTER TABLE document ADD COLUMN flags TEXT NOT NULL DEFAULT '';
    ALTER TABLE document ADD COLUMN added_at TEXT;
    ALTER TABLE document ADD COLUMN source_sha256 TEXT;
    CREATE UNIQUE INDEX document_source ON document(source_id);
    CREATE INDEX project_acronym ON project(acronym);
    """,
    # 5 — Sprint 2 follow-up: projects come from M-DPP's datasets (CORDIS, Erasmus+, NWO),
    # so a project is keyed by `ext_id` ("cordis:<id>", "erasmus:<id>", "nwo:<id>") and
    # keeps its funding scheme, EU grant, keywords and its Dutch organisations with their
    # type and role (Sprint 4 matches those against the network's companies).
    """
    ALTER TABLE project ADD COLUMN ext_id TEXT;
    ALTER TABLE project ADD COLUMN funding_scheme TEXT;
    ALTER TABLE project ADD COLUMN ec_grant REAL;
    ALTER TABLE project ADD COLUMN keywords_json TEXT NOT NULL DEFAULT '[]';
    ALTER TABLE project ADD COLUMN nl_orgs_json TEXT NOT NULL DEFAULT '[]';
    CREATE UNIQUE INDEX project_ext ON project(ext_id);
    """,
    # 6 — contact language (team, 2026-10-20: default to English, offer Dutch). `person.lang`
    # (since migration 1, unused until now) is the language Cloé writes to them in; where it
    # came from (`language.EXPLICIT_SOURCES` / `INFERRED_SOURCES`), the evidence, when, and
    # the Dutch form of address (tone.md §3: je unless they use u).
    """
    ALTER TABLE person ADD COLUMN lang_source TEXT;
    ALTER TABLE person ADD COLUMN lang_evidence TEXT;
    ALTER TABLE person ADD COLUMN lang_at TEXT;
    ALTER TABLE person ADD COLUMN formality TEXT CHECK (formality IN ('je', 'u'));
    """,
    # 7 — orchestrate (team, 2026-10-20), after PONT's "Orkestreren als ontwerpcompetentie"
    # (CONTEXT §H): a challenge (opgave) with its actors (who, when, how; mandate; system
    # level), signals (patterns, tensions, opportunities, blockages), interventions placed
    # in the model's four quadrants, and lessons (the collective memory, searchable).
    """
    CREATE TABLE opgave (
        id          INTEGER PRIMARY KEY,
        slug        TEXT NOT NULL UNIQUE,
        title       TEXT NOT NULL,
        frame       TEXT NOT NULL DEFAULT '',
        region      TEXT NOT NULL DEFAULT '',
        status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'closed')),
        created_at  TEXT NOT NULL,
        updated_at  TEXT NOT NULL
    );
    CREATE TABLE orch_actor (
        id           INTEGER PRIMARY KEY,
        opgave_id    INTEGER NOT NULL REFERENCES opgave(id) ON DELETE CASCADE,
        name         TEXT NOT NULL,
        kind         TEXT NOT NULL CHECK (kind IN ('company', 'knowledge', 'government',
                     'network', 'funder', 'project', 'citizen', 'other')),
        company_id   INTEGER REFERENCES company(id) ON DELETE SET NULL,
        project_id   INTEGER REFERENCES project(id) ON DELETE SET NULL,
        person_id    INTEGER REFERENCES person(id) ON DELETE SET NULL,
        level        TEXT NOT NULL DEFAULT 'meso' CHECK (level IN ('micro', 'meso', 'macro')),
        has_mandate  INTEGER NOT NULL DEFAULT 0 CHECK (has_mandate IN (0, 1)),
        interest     TEXT NOT NULL DEFAULT '',
        timeline     TEXT NOT NULL DEFAULT '',
        involve_when TEXT NOT NULL DEFAULT '',
        staging      TEXT NOT NULL DEFAULT '',
        status       TEXT NOT NULL DEFAULT 'not_yet'
                     CHECK (status IN ('not_yet', 'involved', 'resting', 'left')),
        status_at    TEXT NOT NULL,
        created_at   TEXT NOT NULL,
        UNIQUE (opgave_id, name)
    );
    CREATE TABLE orch_signal (
        id          INTEGER PRIMARY KEY,
        opgave_id   INTEGER NOT NULL REFERENCES opgave(id) ON DELETE CASCADE,
        kind        TEXT NOT NULL CHECK (kind IN ('pattern', 'tension', 'opportunity',
                    'blockage')),
        level       TEXT NOT NULL DEFAULT 'meso' CHECK (level IN ('micro', 'meso', 'macro')),
        text        TEXT NOT NULL,
        actor_id    INTEGER REFERENCES orch_actor(id) ON DELETE SET NULL,
        status      TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'addressed',
                    'dropped')),
        created_at  TEXT NOT NULL
    );
    CREATE TABLE orch_intervention (
        id           INTEGER PRIMARY KEY,
        opgave_id    INTEGER NOT NULL REFERENCES opgave(id) ON DELETE CASCADE,
        title        TEXT NOT NULL,
        kind         TEXT NOT NULL DEFAULT 'other' CHECK (kind IN ('workshop', 'shared_map',
                     'shared_language', 'scenario', 'visualisation', 'prototype', 'pilot',
                     'meeting', 'other')),
        quadrant     TEXT NOT NULL CHECK (quadrant IN ('timing_mandate', 'strategic',
                     'use_space', 'make_space')),
        value        TEXT NOT NULL DEFAULT '',
        planned_for  TEXT NOT NULL DEFAULT '',
        status       TEXT NOT NULL DEFAULT 'idea' CHECK (status IN ('idea', 'planned', 'done',
                     'dropped')),
        follows_id   INTEGER REFERENCES orch_intervention(id) ON DELETE SET NULL,
        signal_id    INTEGER REFERENCES orch_signal(id) ON DELETE SET NULL,
        created_at   TEXT NOT NULL,
        updated_at   TEXT NOT NULL
    );
    CREATE TABLE orch_intervention_actor (
        intervention_id INTEGER NOT NULL REFERENCES orch_intervention(id) ON DELETE CASCADE,
        actor_id        INTEGER NOT NULL REFERENCES orch_actor(id) ON DELETE CASCADE,
        PRIMARY KEY (intervention_id, actor_id)
    );
    CREATE TABLE orch_lesson (
        id              INTEGER PRIMARY KEY,
        opgave_id       INTEGER NOT NULL REFERENCES opgave(id) ON DELETE CASCADE,
        intervention_id INTEGER REFERENCES orch_intervention(id) ON DELETE SET NULL,
        kind            TEXT NOT NULL DEFAULT 'insight' CHECK (kind IN ('success', 'failure',
                        'insight')),
        text            TEXT NOT NULL,
        created_at      TEXT NOT NULL
    );
    CREATE VIRTUAL TABLE orch_lesson_fts USING fts5(
        text, tokenize = 'unicode61 remove_diacritics 2'
    );
    """,
    # 8 — orchestrate part 2 (team, 2026-10-20: targeting Brabant, Oost-Nederland and
    # Amsterdam; AI help for tensions and interventions): a company's province (TELL's
    # `Region`) so suggestions stay in the challenge's region, and proposals: signals and
    # interventions a reader proposed, waiting for the team to accept or reject them.
    """
    ALTER TABLE company ADD COLUMN region TEXT;
    CREATE TABLE orch_proposal (
        id          INTEGER PRIMARY KEY,
        opgave_id   INTEGER NOT NULL REFERENCES opgave(id) ON DELETE CASCADE,
        kind        TEXT NOT NULL CHECK (kind IN ('signal', 'intervention')),
        payload     TEXT NOT NULL,
        engine      TEXT NOT NULL CHECK (engine IN ('api', 'standin', 'workorder')),
        status      TEXT NOT NULL DEFAULT 'proposed'
                    CHECK (status IN ('proposed', 'accepted', 'rejected')),
        result_ref  TEXT,
        created_at  TEXT NOT NULL,
        decided_at  TEXT
    );
    """,
    # 9 — Sprint 3: company research (built as migration 6 on a side branch, renumbered
    # after 8 when merged into main, 2026-10-21). When a company was last researched, what
    # the registers say it is (legal form, SBI activities), and `mention`: every article,
    # register entry, paper or archived page found about it, one row per URL, with the
    # register it came from and the source (the query or page) it was found in.
    """
    ALTER TABLE company ADD COLUMN researched_at TEXT;
    ALTER TABLE company ADD COLUMN legal_form TEXT;
    ALTER TABLE company ADD COLUMN sbi_json TEXT NOT NULL DEFAULT '[]';
    CREATE TABLE mention (
        id           INTEGER PRIMARY KEY,
        company_id   INTEGER NOT NULL REFERENCES company(id) ON DELETE CASCADE,
        url          TEXT NOT NULL,
        title        TEXT,
        published_at TEXT,
        outlet       TEXT,
        kind         TEXT NOT NULL DEFAULT 'other',
        register     TEXT,
        one_line     TEXT,
        source_id    INTEGER REFERENCES source(id) ON DELETE SET NULL,
        found_at     TEXT NOT NULL,
        flags        TEXT NOT NULL DEFAULT '',
        UNIQUE (company_id, url)
    );
    CREATE INDEX mention_company ON mention(company_id, published_at);
    """,
    # 10 — Sprint 4, Monday scope (team, 2026-11-19: drafts Chloe sends herself). A message
    # records its format (welcome, invite, data_drop), the event an invitation is for (so
    # nobody is invited twice), and how Chloe sent it (email or WhatsApp, by hand).
    """
    ALTER TABLE message ADD COLUMN format TEXT;
    ALTER TABLE message ADD COLUMN event TEXT;
    ALTER TABLE message ADD COLUMN sent_via TEXT;
    CREATE INDEX message_format ON message(person_id, format, status);
    """,
    # 11 — Sprint 4, the rest: a match carries the format the judge picked; a message
    # carries what it is about (`ref`: "match:7", "colleague_link:3", "reply:12"), the second
    # addressee of an introduction (deleted with either person), and the model tone check
    # with the content hash it was made on (a changed body needs a new check).
    """
    ALTER TABLE match ADD COLUMN format TEXT;
    ALTER TABLE message ADD COLUMN ref TEXT;
    ALTER TABLE message ADD COLUMN other_person_id INTEGER REFERENCES person(id)
        ON DELETE CASCADE;
    ALTER TABLE message ADD COLUMN tone_json TEXT;
    ALTER TABLE message ADD COLUMN tone_sha256 TEXT;
    """,
]

# Events carry ids and hashes, never bodies (sprint.md → Security → principle 11).
MAX_EVENT_VALUE_CHARS = 200


def now() -> str:
    """UTC timestamp, ISO 8601, second precision."""
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def connect(path: Path | str) -> sqlite3.Connection:
    """Open the database (creating its folder), with foreign keys on and Row results."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    if str(path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    return conn


def schema_version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrate(conn: sqlite3.Connection) -> int:
    """Apply pending migrations. Returns how many ran (0 when already current)."""
    current = schema_version(conn)
    pending = MIGRATIONS[current:]
    for number, sql in enumerate(pending, start=current + 1):
        try:
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
        except sqlite3.Error:
            if conn.in_transaction:
                conn.rollback()
            raise
    return len(pending)


def event(
    conn: sqlite3.Connection,
    actor: str,
    action: str,
    ref: str = "",
    detail: dict[str, Any] | None = None,
) -> int:
    """Append to the audit log. `detail` holds ids, hashes, counts and short codes only."""
    detail = detail or {}
    for key, value in detail.items():
        if isinstance(value, str) and len(value) > MAX_EVENT_VALUE_CHARS:
            raise ValueError(f"event detail {key!r} is too long; log an id or hash, not text")
    cur = conn.execute(
        "INSERT INTO event(at, actor, action, ref, detail) VALUES (?, ?, ?, ?, ?)",
        (now(), actor, action, ref, json.dumps(detail, sort_keys=True, ensure_ascii=False)),
    )
    conn.commit()
    return cur.lastrowid
