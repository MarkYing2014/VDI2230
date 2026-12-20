from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .calc import tables as T
from .calc.engine import calculate
from .calc.examples import EXAMPLES
from .schemas import CalcResult, JointInput

app = FastAPI(title="VDI 2230 螺栓连接计算 API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/tables")
def get_tables():
    return {
        "threads": T.METRIC_COARSE,
        "strength_classes": T.STRENGTH_CLASSES,
        "plate_materials": T.PLATE_MATERIALS,
        "embedding": T.EMBEDDING,
        "tightening_factor": T.TIGHTENING_FACTOR,
    }


@app.get("/api/examples")
def get_examples():
    return {k: v.model_dump() for k, v in EXAMPLES.items()}


@app.post("/api/calculate", response_model=CalcResult)
def post_calculate(inp: JointInput):
    try:
        return calculate(inp)
    except (ValueError, ZeroDivisionError) as e:
        raise HTTPException(status_code=422, detail=str(e))
