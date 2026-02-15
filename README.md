# TokenLens 🔍💰

**LLM API Token Cost Attribution & Smart Cost Reduction Engine**

Track every LLM dollar to specific features. Auto-detect waste. Cut 30-60% off your AI bill.

## The Problem

Your OpenAI bill went from $5K to $50K. You have no idea which feature, endpoint, or prompt template is burning money. GPT-4 is being used where GPT-3.5-turbo suffices. Identical prompts hit the API 100x/day. System prompts are 4000 tokens of redundant context.

## 🚀 Quick Start

```bash
pip install -r requirements.txt
```

### SDK Usage (3 lines to start saving)

```python
from tokenlens import TokenLens

lens = TokenLens()

# After each LLM call, track it:
lens.track(
    model="gpt-4",
    messages=[{"role": "user", "content": "Summarize this doc"}],
    inp_tok=1500, out_tok=200,
    response=api_response,
    feature="doc-summary"  # Tag by feature!
)

# Check cache before calling LLM:
cached = lens.check_cache(messages)
if cached:
    return cached  # Free! No API call needed.

# Get savings recommendations:
print(lens.get_recommendations())
```

### Dashboard API

```bash
python server.py
# GET http://localhost:8100/api/dashboard
# GET http://localhost:8100/api/recommendations
```

### Run Tests

```bash
pytest test_tokenlens.py -v
```

## 📊 Why Pay for TokenLens?

| Without TokenLens | With TokenLens |
|---|---|
| "Our AI bill is $50K/mo" | "Feature X costs $12K, Y costs $8K" |
| "We need GPT-4 everywhere" | "72% of calls work fine on GPT-4o-mini" |
| "Same questions hit the API 50x/day" | "Semantic cache saves $4K/mo" |
| "Our system prompt is 3000 tokens" | "1800 tokens are redundant context" |

Typical ROI: **$99/mo subscription saves $3,000-15,000/mo in LLM costs.**

## 💰 Pricing

| Feature | Free | Pro $99/mo | Enterprise $799/mo |
|---|---|---|---|
| Cost tracking & attribution | ✅ Up to 10K calls/mo | ✅ Unlimited | ✅ Unlimited |
| Feature-level cost breakdown | ✅ | ✅ | ✅ |
| Semantic response cache | ❌ | ✅ | ✅ |
| Model downgrade detection | ❌ | ✅ | ✅ |
| Prompt bloat analysis | ❌ | ✅ | ✅ |
| Dashboard API | ✅ Basic | ✅ Full | ✅ Full |
| Slack/PagerDuty alerts | ❌ | ✅ | ✅ |
| Budget anomaly detection | ❌ | ❌ | ✅ |
| SSO / SAML | ❌ | ❌ | ✅ |
| PDF cost reports | ❌ | ❌ | ✅ |
| Self-hosted option | ❌ | ❌ | ✅ |
| Support | Community | Email | Dedicated |

## Architecture

```
Your App → TokenLens SDK (track calls) → SQLite/PostgreSQL
                                        → Semantic Cache
                                        → Recommendations Engine
                                        → Dashboard API (FastAPI)
```

## License

BSL 1.1 — Free for small teams. Commercial license required for >10K calls/mo.
