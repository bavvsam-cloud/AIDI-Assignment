from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

try:
    from .inference import (
        AddressNotFoundError,
        AmbiguousAddressError,
        predict_lot,
    )
except ImportError:
    from inference import (
        AddressNotFoundError,
        AmbiguousAddressError,
        predict_lot,
    )


app = FastAPI()


class PredictRequest(BaseModel):
    address: str
    proposed_sale_date: str


@app.get("/add")
def add(a: int, b: int):
    return {"sum": a + b}


@app.post("/predict")
def predict(request: PredictRequest):
    try:
        sale_date = date.fromisoformat(request.proposed_sale_date)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=422,
            detail="Invalid proposed sale date: use YYYY-MM-DD.",
        )

    try:
        result = predict_lot(request.address, sale_date)
    except AddressNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Address not found: {request.address}",
        )
    except AmbiguousAddressError:
        raise HTTPException(
            status_code=409,
            detail=f"Ambiguous address: {request.address}. Supply the house number or a more complete address.",
        )

    return {
        "probability": result["probability"],
        "class": result["class"],
        "model_version": result["model_version"],
        "pluto_version": result["pluto_version"],
        "lot_bbl": result["lot_bbl"],
    }
