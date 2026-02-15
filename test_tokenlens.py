"""Tests for TokenLens core SDK."""
import pytest
from tokenlens import TokenLens


@pytest.fixture
def lens(tmp_path):
    return TokenLens(db_path=str(tmp_path / "test.db"))


def test_cost_calculation_gpt4(lens):
    # gpt-4: $30/1M input, $60/1M output
    cost = lens.calc_cost("gpt-4", 1000, 500)
    expected = (1000 * 30.0 + 500 * 60.0) / 1_000_000  # 0.06
    assert cost == pytest.approx(expected, rel=1e-6)


def test_cost_calculation_cheap_model(lens):
    # gpt-4o-mini: $0.15/1M input, $0.60/1M output
    cost = lens.calc_cost("gpt-4o-mini", 10000, 5000)
    expected = (10000 * 0.15 + 5000 * 0.60) / 1_000_000
    assert cost == pytest.approx(expected, rel=1e-6)


def test_track_and_feature_attribution(lens):
    m1 = [{"role": "user", "content": "Hello"}]
    m2 = [{"role": "user", "content": "Search query"}]
    lens.track("gpt-4o", m1, 100, 50, "Hi there", feature="chat")
    lens.track("gpt-4o", m2, 200, 80, "Results", feature="search")
    costs = lens.get_cost_by_feature()
    assert "chat" in costs and "search" in costs
    assert costs["search"] > costs["chat"]  # more tokens = more cost


def test_exact_cache_hit(lens):
    msgs = [{"role": "user", "content": "What is Python?"}]
    lens.track("gpt-4", msgs, 100, 50, {"answer": "A language"}, feature="faq")
    result = lens.check_cache(msgs)
    assert result is not None
    assert result["answer"] == "A language"


def test_semantic_cache_similar_prompt(lens):
    msgs1 = [{"role": "user", "content": "What is the Python programming language?"}]
    lens.track("gpt-4", msgs1, 100, 50, "A scripting language", feature="faq")
    # Very similar prompt (only punctuation differs) should hit cache
    msgs2 = [{"role": "user", "content": "What is the Python programming language!"}]
    result = lens.check_cache(msgs2)
    assert result is not None
    assert result == "A scripting language"


def test_cache_miss_different_prompt(lens):
    msgs1 = [{"role": "user", "content": "Explain quantum computing"}]
    lens.track("gpt-4", msgs1, 100, 50, "QC answer", feature="edu")
    msgs2 = [{"role": "user", "content": "How to make pancakes"}]
    assert lens.check_cache(msgs2) is None


def test_recommendation_model_downgrade(lens):
    msgs = [{"role": "user", "content": "Say hello"}]
    for i in range(5):
        lens.track("gpt-4", msgs, 500, 50, f"Hello {i}", feature="greeting")
    recs = lens.get_recommendations()
    downgrade = [r for r in recs if r["type"] == "model_downgrade"]
    assert len(downgrade) >= 1
    assert downgrade[0]["suggested"] == "gpt-4o-mini"
    assert downgrade[0]["est_savings_usd"] > 0


def test_recommendation_duplicate_detection(lens):
    msgs = [{"role": "user", "content": "What is 2+2?"}]
    for _ in range(5):
        lens.track("gpt-4o-mini", msgs, 50, 10, "4", feature="math")
    recs = lens.get_recommendations()
    cache_recs = [r for r in recs if r["type"] == "semantic_cache"]
    assert len(cache_recs) >= 1
    assert cache_recs[0]["duplicates"] == 5


def test_recommendation_prompt_bloat(lens):
    msgs = [{"role": "system", "content": "x" * 5000}, {"role": "user", "content": "summarize"}]
    for _ in range(3):
        lens.track("gpt-4o", msgs, 3000, 100, "summary", feature="summarizer")
    recs = lens.get_recommendations()
    bloat = [r for r in recs if r["type"] == "prompt_bloat"]
    assert len(bloat) >= 1
    assert bloat[0]["ratio"] > 4.0


def test_dashboard_summary(lens):
    lens.track("gpt-4o", [{"role": "user", "content": "test"}], 200, 100, "ok", feature="api")
    lens.track("gpt-4", [{"role": "user", "content": "test2"}], 300, 150, "ok2", feature="web")
    dash = lens.get_dashboard()
    assert dash["total_calls"] == 2
    assert dash["total_cost_usd"] > 0
    assert dash["total_input_tokens"] == 500
    assert dash["total_output_tokens"] == 250
    assert len(dash["cost_by_feature"]) == 2
    assert "api" in dash["cost_by_feature"]
    assert "web" in dash["cost_by_feature"]
