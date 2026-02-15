"""TokenLens — LLM API cost attribution & smart cost reduction engine."""
import json
import hashlib
import sqlite3
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional

MODEL_PRICING = {  # (input, output) USD per 1M tokens
    "gpt-4": (30.0, 60.0), "gpt-4-turbo": (10.0, 30.0),
    "gpt-4o": (2.50, 10.0), "gpt-4o-mini": (0.15, 0.60),
    "gpt-3.5-turbo": (0.50, 1.50), "claude-3-opus-20240229": (15.0, 75.0),
    "claude-3-sonnet-20240229": (3.0, 15.0), "claude-3-haiku-20240307": (0.25, 1.25),
    "claude-3-5-sonnet-20241022": (3.0, 15.0),
}
EXPENSIVE = {"gpt-4", "gpt-4-turbo", "claude-3-opus-20240229"}
SCHEMA = ("CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY AUTOINCREMENT,"
          "ts TEXT,model TEXT,feature TEXT,phash TEXT,preview TEXT,"
          "inp_tok INT,out_tok INT,cost REAL,latency REAL,cached INT)")


class TokenLens:
    def __init__(self, db_path: str = "tokenlens.db", cache_threshold: float = 0.92):
        self.db_path = db_path
        self.threshold = cache_threshold
        self._cache: Dict[str, dict] = {}
        conn = sqlite3.connect(db_path)
        conn.execute(SCHEMA)
        conn.commit()
        conn.close()

    def calc_cost(self, model: str, inp: int, out: int) -> float:
        p = MODEL_PRICING.get(model, (10.0, 30.0))
        return (inp * p[0] + out * p[1]) / 1_000_000

    def _hash(self, messages: list) -> str:
        return hashlib.sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()[:16]

    def check_cache(self, messages: list) -> Optional[Any]:
        h = self._hash(messages)
        if h in self._cache:
            return self._cache[h]["response"]
        text = json.dumps(messages)
        for entry in self._cache.values():
            if SequenceMatcher(None, text, entry["prompt"]).ratio() >= self.threshold:
                return entry["response"]
        return None

    def track(self, model: str, messages: list, inp_tok: int, out_tok: int,
              response: Any, feature: str = "default", latency_ms: float = 0) -> dict:
        h = self._hash(messages)
        cost = self.calc_cost(model, inp_tok, out_tok)
        row = (datetime.utcnow().isoformat(), model, feature, h,
               json.dumps(messages)[:120], inp_tok, out_tok, cost, latency_ms, 0)
        conn = sqlite3.connect(self.db_path)
        conn.execute("INSERT INTO calls VALUES(NULL,?,?,?,?,?,?,?,?,?,?)", row)
        conn.commit()
        conn.close()
        self._cache[h] = {"prompt": json.dumps(messages), "response": response}
        return {"feature": feature, "model": model, "cost_usd": round(cost, 6)}

    def get_cost_by_feature(self) -> Dict[str, float]:
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute("SELECT feature, SUM(cost) FROM calls GROUP BY feature").fetchall()
        conn.close()
        return {r[0]: round(r[1], 6) for r in rows}

    def get_recommendations(self) -> List[dict]:
        conn = sqlite3.connect(self.db_path)
        recs: List[dict] = []
        placeholders = ",".join("?" for _ in EXPENSIVE)
        for feat, model, cnt, avg_out in conn.execute(
            f"SELECT feature,model,COUNT(*),AVG(out_tok) FROM calls "
            f"WHERE model IN ({placeholders}) GROUP BY feature,model", list(EXPENSIVE)
        ).fetchall():
            if avg_out and avg_out < 200:
                save = cnt * self.calc_cost(model, 500, int(avg_out)) * 0.6
                recs.append({"type": "model_downgrade", "feature": feat, "current": model,
                             "suggested": "gpt-4o-mini", "est_savings_usd": round(save, 4),
                             "reason": f"Avg output {int(avg_out)} tok — cheaper model suffices"})
        for phash, cnt, total in conn.execute(
            "SELECT phash,COUNT(*),SUM(cost) FROM calls GROUP BY phash HAVING COUNT(*)>2"
        ).fetchall():
            recs.append({"type": "semantic_cache", "prompt_hash": phash, "duplicates": cnt,
                         "wasted_usd": round(total * 0.8, 4),
                         "reason": f"Same prompt called {cnt}x — cache saves ~80%"})
        for feat, avg_in, avg_out in conn.execute(
            "SELECT feature,AVG(inp_tok),AVG(out_tok) FROM calls GROUP BY feature"
        ).fetchall():
            if avg_in and avg_out and avg_out > 0 and avg_in > 4 * avg_out:
                recs.append({"type": "prompt_bloat", "feature": feat,
                             "ratio": round(avg_in / avg_out, 1),
                             "reason": f"Input {int(avg_in)} >> output {int(avg_out)} tok — trim context"})
        conn.close()
        return recs

    def get_dashboard(self) -> dict:
        conn = sqlite3.connect(self.db_path)
        t = conn.execute("SELECT COUNT(*),COALESCE(SUM(cost),0),"
                         "COALESCE(SUM(inp_tok),0),COALESCE(SUM(out_tok),0) FROM calls").fetchone()
        conn.close()
        return {"total_calls": t[0], "total_cost_usd": round(t[1], 4),
                "total_input_tokens": t[2], "total_output_tokens": t[3],
                "cost_by_feature": self.get_cost_by_feature(),
                "recommendations": self.get_recommendations()}
