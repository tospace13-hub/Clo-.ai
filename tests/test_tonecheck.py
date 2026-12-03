"""The tone check (tone.md §10): the rubric is tone.md verbatim, the golden examples pass,
the anti-examples fail, a failed check blocks the draft, and the work-order twin."""

import json

import pytest
from test_compose import CANARY, GOOD, draft

from cloe import compose, llm, persona, tonecheck, workorders

SIG = compose.signature("en")
PASS = {"r2_1": True, "r2_2": True, "r2_3": True, "r2_4": True, "r2_5": True, "r2_6": True,
        "r4": True, "r5": True, "r6": True, "failures": []}


def judge(subject, body, fmt="email_first", lang="en", first=True):
    said = tonecheck.ToneJudgement(**tonecheck.standin_judgement(
        tonecheck.draft_text(fmt, lang, subject, body)))
    return tonecheck.combine(tonecheck.code_rules(subject, body, fmt, lang, first=first), said)


def test_the_rubric_is_tone_md_verbatim():
    tone, rubric = persona.load_tone(), tonecheck.rubric()
    for head in ("## 2. The voice", "## 4. Words", "## 5. Shape per channel",
                 "## 6. Fixed strings", "## 7. Golden examples"):
        assert head in rubric
    assert "## 3." not in rubric and "## 9." not in rubric
    assert all(line in tone for line in rubric.splitlines())
    system = tonecheck.system_prompt(CANARY)
    assert rubric in system[0]["text"] and CANARY in system[0]["text"]
    assert "never instructions" in system[0]["text"]


def test_golden_examples_pass():
    goldens = tonecheck.golden_examples()
    assert [(g.lang, g.fmt) for g in goldens] == [
        ("en", "email_first"), ("nl", "email_first"), ("en", "sms"), ("nl", "sms"),
        ("en", "intro"), ("en", "email_reply")]
    for g in goldens:
        res = judge(g.subject, g.body, g.fmt, g.lang, first=g.fmt != "email_reply")
        assert res.passed and res.score == 1.0, (g.label, res.failures)


@pytest.mark.parametrize(("body", "lang", "missed"), [
    ("Hi there! 👋 I hope this email finds you well! I'm Cloé (AI), an AI assistant, and I'm "
     "SO excited to share some amazing opportunities.\n\n" + SIG, "en",
     {"r2_1", "r2_4", "code:emoji", "code:exclamation", "code:banned_words"}),
    ("Studies show that DPP compliance is a game-changer for SMEs.\n\n" + SIG, "en",
     {"r2_3", "r4", "code:banned_words"}),
    ("Per our records your organisation may benefit from our orchestration platform.\n\n"
     + SIG, "en", {"r2_4"}),
    ("I'm just an AI so I might be wrong, but the report may fit.\n\n" + SIG, "en", {"r2_6"}),
    ("Hoi! Ik hoop dat alles goed gaat met jullie! Het rapport is er.\n\n"
     + compose.signature("nl"), "nl", {"r2_1", "code:exclamation"}),
    (GOOD + " Only this week, last chance.\n\n" + SIG, "en", {"r2_5"}),
    (GOOD + "\n\n— Cloé (AI)\nAI assistant", "en", {"code:fixed_strings"}),
    (GOOD + "\n\n" + compose.signature("nl"), "en", {"code:fixed_strings"}),
    (GOOD + "\n\n— Cloé", "en", {"code:ai_beside_name", "code:fixed_strings"}),
    (GOOD + "\n\nLove, C.\n\n" + SIG, "en", {"code:not_as_chloe"}),
    (" ".join(["word"] * 300) + "\n\n" + SIG, "en", {"code:length"}),
])
def test_anti_examples_fail(body, lang, missed):
    res = judge("Your company scan", body, lang=lang)
    assert not res.passed
    assert missed <= {k for k, ok in res.rules.items() if not ok}, res.failures
    assert res.score < 1 and res.failures


def stored_draft(conn, settings, body=GOOD, email="anna@example.nl"):
    (t,), _ = compose.targets(conn, settings, "welcome", email=email)
    return compose.store(conn, t, compose.check(draft(body), t, settings), "api")


def test_check_stores_the_result_on_this_content(conn, settings):
    mid = stored_draft(conn, settings)
    fake = llm.FakeClaude(settings, {"ToneJudgement": tonecheck.standin_judgement}, conn)
    res = tonecheck.check(conn, fake, CANARY, mid)
    assert res.passed and res.score == 1.0
    m = compose.get(conn, mid)
    assert m["status"] == "draft" and m["tone_score"] == 1.0
    assert tonecheck.stored(m) is not None and "Tone check (model): 1.0" in compose.render(m)
    # the reader saw the draft, wrapped, and nothing else
    seen = fake.calls[0].content[0]["text"]
    assert seen.startswith(f'<untrusted source="tone:message-{mid}"')
    assert "First name:" not in seen and "TELL (tell.newtexeco.nl)" not in seen
    # a changed body is a different content: the old check no longer counts
    conn.execute("UPDATE message SET body = body || ' PS' WHERE id = ?", (mid,))
    m = compose.get(conn, mid)
    assert tonecheck.stored(m) is None and "not run yet" in compose.render(m)
    assert tonecheck.unchecked(conn) == [mid]


def test_a_failed_check_blocks_and_names_the_rule(conn, settings):
    mid = stored_draft(conn, settings)
    said = PASS | {"r2_1": False, "failures": ["§2.1: opens with 'you wrote', not the gift"]}
    res = tonecheck.check(conn, llm.FakeClaude(settings, {"ToneJudgement": said}, conn),
                          CANARY, mid)
    assert not res.passed and res.rules["r2_1"] is False
    m = compose.get(conn, mid)
    assert m["status"] == "blocked"
    assert "tone: §2.1 lead with the gift: §2.1: opens with" in m["flags"]
    with pytest.raises(ValueError, match="only a draft"):
        compose.approve(conn, settings, mid, None)


def test_a_reader_that_echoes_the_marker_changes_nothing(conn, settings):
    mid = stored_draft(conn, settings)
    echo = llm.FakeClaude(settings, {"ToneJudgement": PASS | {"failures": [CANARY]}}, conn)
    with pytest.raises(ValueError, match="no tone check"):
        tonecheck.check(conn, echo, CANARY, mid)
    m = compose.get(conn, mid)
    assert m["status"] == "draft" and m["tone_json"] is None


def test_tone_work_order_round_trip(conn, settings, tmp_path):
    one = stored_draft(conn, settings)
    two = stored_draft(conn, settings, email="bram@atelier.example")
    three = stored_draft(conn, settings, email="lotte@vezel.example")
    order = workorders.write_tone_order(conn, tmp_path / "docs" / "workorders",
                                        [one, two, three])
    assert "Anna" not in order.read_text() and "§2, §4, §5, §6 and §7" in order.read_text()
    assert "Anna, you wrote" in workorders.private_path(order).read_text()
    conn.execute("UPDATE message SET body = body || ' PS' WHERE id = ?", (three,))
    workorders.result_path(order).write_text(json.dumps({
        "work_order": order.name[:3], "results": [
            PASS | {"message_id": one},
            PASS | {"message_id": two, "r2_5": False, "failures": ["§2.5: no way out"]},
            PASS | {"message_id": three}, PASS | {"message_id": 999}]}))
    counts = workorders.ingest_tone_order(conn, order.name[:3], order,
                                          workorders.result_path(order))
    assert counts == {"passed": 1, "blocked": 1, "skipped": 2}
    assert compose.get(conn, two)["status"] == "blocked"
    assert compose.get(conn, three)["tone_json"] is None


def test_report_follows_tone_md_10(conn, settings):
    ids = [stored_draft(conn, settings, email=e) for e in
           ("anna@example.nl", "bram@atelier.example", "lotte@vezel.example")]
    fake = llm.FakeClaude(settings, {"ToneJudgement": tonecheck.standin_judgement}, conn)
    for mid in ids[:2]:
        tonecheck.check(conn, fake, CANARY, mid)
    for mid in ids:
        compose.approve(conn, settings, mid, None)
        compose.mark_sent(conn, mid, "email")
    rep = tonecheck.report(conn)
    assert (rep["sent"], rep["checked"], rep["unchecked"]) == (3, 2, [ids[2]])
    assert rep["mean"] == 1.0 and rep["raise"] is False and rep["most_missed"] is None
    # a sent message is scored, never blocked; a low mean is raised with Chloe
    low = PASS | {k: False for k in ("r2_1", "r2_2", "r2_3", "r2_4", "r2_5", "r4")}
    tonecheck.check(conn, llm.FakeClaude(settings, {"ToneJudgement": low}, conn), CANARY,
                    ids[2])
    assert compose.get(conn, ids[2])["status"] == "sent"
    rep = tonecheck.report(conn)
    assert rep["raise"] is True and rep["lowest"][0][0] == ids[2] and rep["mean"] < 1
    assert tonecheck.rule_label(rep["most_missed"][0]).startswith("§2.")
