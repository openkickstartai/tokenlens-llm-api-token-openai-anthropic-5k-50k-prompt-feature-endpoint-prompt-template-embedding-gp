"""TokenLens Dashboard API — FastAPI server for cost visibility."""
import os
from fastapi import FastAPI
from tokenlens import TokenLens

app = FastAPI(title="TokenLens", version="0.1.0",
              description="LLM cost attribution & reduction dashboard")
lens = TokenLens(db_path=os.getenv("TOKENLENS_DB", "tokenlens.db"))


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "0.1.0"}


@app.get("/api/dashboard")
def dashboard():
    return lens.get_dashboard()


@app.get("/api/cost-by-feature")
def cost_by_feature():
    return lens.get_cost_by_feature()


@app.get("/api/recommendations")
def recommendations():
    return lens.get_recommendations()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
