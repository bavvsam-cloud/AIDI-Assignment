import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR))

from import_pluto import import_pluto
from features import build_features
import main as main_module
from main import app


def test_homepage_and_docs_routes():
    client = TestClient(app)

    homepage = client.get("/")
    assert homepage.status_code == 200
    assert "text/html" in homepage.headers["content-type"]
    assert 'id="predict-form"' in homepage.text
    assert 'id="address"' in homepage.text
    assert 'id="proposed-sale-date"' in homepage.text
    assert 'fetch("/predict"' in homepage.text
    assert "leaflet@1.9.4" in homepage.text
    assert "openstreetmap.org" in homepage.text
    assert 'className = "gauge-track"' in homepage.text

    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "swagger-ui" in docs.text


def test_saved_example_features_equal_training_features():
    metadata = json.loads((PROJECT_DIR / "models" / "metadata.json").read_text())
    example = json.loads(
        (PROJECT_DIR / "models" / "example_prediction.json").read_text()
    )
    model = joblib.load(PROJECT_DIR / "models" / "queens_logistic_regression.joblib")

    rebuilt = build_features(
        example["raw_pluto_inputs"],
        example["sale_date"],
    )

    assert list(rebuilt) == metadata["feature_list"]
    assert rebuilt == example["features"]

    frame = pd.DataFrame([rebuilt], columns=metadata["feature_list"])
    probability = float(model.predict_proba(frame)[0, 1])
    predicted_class = int(probability >= metadata["decision_threshold"])

    assert predicted_class == example["prediction"]["class"]
    assert np.isclose(
        probability,
        example["prediction"]["probability"],
        rtol=0,
        atol=1e-12,
    )


def test_good_predict_response():
    client = TestClient(app)
    response = client.post(
        "/predict",
        json={
            "address": "98-03 69 AVENUE",
            "proposed_sale_date": "2025-01-02",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "probability": 0.8325343477379293,
        "class": 1,
        "model_version": "a4-logistic-regression-v1",
        "pluto_version": "24v2",
        "lot_bbl": "4032020036",
        "latitude": 40.7183398,
        "longitude": -73.851449,
    }


def test_predict_returns_null_when_lot_coordinates_are_missing(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "predict_lot",
        lambda address, sale_date: {
            "probability": 0.5,
            "class": 0,
            "model_version": "a4-logistic-regression-v1",
            "pluto_version": "24v2",
            "lot_bbl": "4032020036",
            "latitude": None,
            "longitude": None,
        },
    )
    response = TestClient(app).post(
        "/predict",
        json={
            "address": "98-03 69 AVENUE",
            "proposed_sale_date": "2025-01-02",
        },
    )

    assert response.status_code == 200
    assert response.json()["latitude"] is None
    assert response.json()["longitude"] is None


def test_predict_address_not_found():
    response = TestClient(app).post(
        "/predict",
        json={
            "address": "000 NOWHERE STREET",
            "proposed_sale_date": "2025-01-02",
        },
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Address not found: 000 NOWHERE STREET",
    }


def test_predict_ambiguous_address():
    response = TestClient(app).post(
        "/predict",
        json={
            "address": "102 STREET",
            "proposed_sale_date": "2025-01-02",
        },
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": (
            "Ambiguous address: 102 STREET. "
            "Supply the house number or a more complete address."
        ),
    }


def test_predict_invalid_date():
    response = TestClient(app).post(
        "/predict",
        json={
            "address": "98-03 69 AVENUE",
            "proposed_sale_date": "not-a-date",
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": "Invalid proposed sale date: use YYYY-MM-DD.",
    }


def test_bad_record_is_rejected(tmp_path):
    bad_input = tmp_path / "bad.csv"
    clean_output = tmp_path / "clean.csv"
    rejects_output = tmp_path / "rejects.csv"

    bad_input.write_text(
        "bbl,borough,block,lot,zipcode,address,lotarea,bldgarea,"
        "numfloors,bldgclass,yearbuilt,appdate,version\n"
        "not-a-bbl,QN,9999,1,123,123 BAD STREET,-25,1000,2,A1,1950,"
        "not-a-date,24v2\n",
        encoding="utf-8",
    )

    clean, rejects = import_pluto(
        bad_input,
        clean_output,
        rejects_output,
    )

    assert len(clean) == 0
    assert len(rejects) == 1
    assert rejects.iloc[0]["reason"]


def test_rerun_does_not_duplicate_bbl(tmp_path):
    input_path = tmp_path / "pluto.csv"
    clean_output = tmp_path / "clean.csv"
    rejects_output = tmp_path / "rejects.csv"

    input_path.write_text(
        "bbl,borough,block,lot,zipcode,address,lotarea,bldgarea,"
        "numfloors,bldgclass,yearbuilt,appdate,version\n"
        "4032020036,QN,3202,36,11375,98-03 69 AVENUE,3500,2620,2,"
        "B3,1940,,24v2\n"
        "4032020036,QN,3202,36,11375,98-03 69 AVENUE,3500,2620,2,"
        "B3,1940,,24v2\n",
        encoding="utf-8",
    )

    first, _ = import_pluto(input_path, clean_output, rejects_output)
    second, _ = import_pluto(input_path, clean_output, rejects_output)

    assert len(first) == 1
    assert len(second) == 1
    assert second["bbl"].nunique() == 1
