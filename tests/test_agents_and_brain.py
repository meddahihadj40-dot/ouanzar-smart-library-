import pytest
from app.agents.base import Context, TOOLS
from app.brain import Brain
from app.text import detect_language


@pytest.fixture
def brain():
    return Brain()


def test_ten_agents_declare_their_contract(brain):
    assert len(brain.agents) == 10
    for a in brain.agents.values():
        d = a.describe()
        assert d["responsibility"] and d["input_schema"] and d["output_schema"]
        assert set(d["tools"]) <= set(TOOLS)


def test_no_destructive_or_hardware_tool_exists(brain):
    for name in TOOLS:
        assert not any(w in name for w in ("delete", "user", "role", "move", "physical", "arm"))


@pytest.mark.parametrize("text,lang,agent", [
    ("أريد كتابا عن تاريخ الجزائر", "ar", "book_search"),
    ("Je cherche un livre de sciences", "fr", "book_search"),
    ("I am looking for a history book", "en", "book_search"),
    ("خذني إلى قسم التاريخ", "ar", "navigation"),
    ("Où se trouve le rayon histoire ?", "fr", "navigation"),
    ("Take me to the science section", "en", "navigation"),
    ("اقترح علي قصص", "ar", "recommendation"),
    ("Conseillez-moi un livre sur l'Algérie", "fr", "recommendation"),
    ("مسابقة", "ar", "quiz_education"),
    ("Quels sont les horaires ?", "fr", "library_assistant"),
    ("I need a librarian", "en", "reader_services"),
])
def test_routing_in_three_languages(brain, text, lang, agent):
    r = brain.handle(text, Context())
    assert (r["language"], r["agent"], r["ok"]) == (lang, agent, True), r


@pytest.mark.parametrize("text,title", [
    ("أريد كتابا عن تاريخ الجزائر", "تاريخ الجزائر"),
    ("هل عندكم كتاب في الأدب العربي", "مدخل إلى الأدب العربي"),
    ("Je cherche un livre de sciences", "Initiation aux sciences"),
    ("a book about history", "تاريخ الجزائر"),
    ("قصص الأطفال", "قصص للأطفال"),
    ("تَارِيخ", "تاريخ الجزائر"),
])
def test_catalogue_accuracy(brain, text, title):
    assert brain.handle(text, Context())["data"]["books"][0]["title"] == title


def test_missing_book_is_not_invented(brain):
    r = brain.handle("أريد كتاباً عن الذكاء الاصطناعي", Context())
    assert r["agent"] == "book_search" and r["data"]["books"] == [] and not r["answered"]


def test_each_agent_runs(brain):
    staff = Context(role="librarian", actor="t")
    cases = {"library_assistant": {"intent": "greeting"}, "book_search": {"query": "تاريخ"},
             "recommendation": {"interests": ["sciences"]}, "reader_services": {"reason": "aide"},
             "inventory": {"code": "9780000000001", "shelf": "X-9"}, "voice_interaction": {},
             "computer_vision": {}, "navigation": {"section": "SCI", "robot": True},
             "quiz_education": {"age": "6-8"}, "librarian_support": {}}
    for name, params in cases.items():
        r = brain.handle("salut", staff, agent=name, params=params)
        assert r["ok"] and r["agent"] == name, r
        staff.tools_used.clear()


def test_staff_agents_refuse_visitors(brain):
    for name in ("inventory", "librarian_support"):
        assert brain.handle("x", Context(), agent=name)["ok"] is False


def test_agent_cannot_use_tool_outside_its_list(brain):
    from app.agents.base import ToolDenied
    with pytest.raises(ToolDenied):
        brain.agents["book_search"].use(Context(role="admin"), "robot.simulate", "HIS")


def test_child_mode_stores_no_text(brain):
    from app import db
    brain.handle("أنا أحب قصص الأطفال", Context(), child_mode=True)
    with db.SessionLocal() as s:
        assert s.query(db.Interaction).one().query == ""


def test_personal_data_is_redacted(brain):
    from app import db
    brain.handle("call a librarian 0555 12 34 56 a@b.com", Context())
    with db.SessionLocal() as s:
        stored = s.query(db.Interaction).one().query + s.query(db.AssistanceRequest).one().reason
    assert "0555" not in stored and "a@b.com" not in stored


def test_language_detection():
    assert detect_language("مرحبا") == "ar"
    assert detect_language("Bonjour, merci") == "fr"
    assert detect_language("hello, please help") == "en"
