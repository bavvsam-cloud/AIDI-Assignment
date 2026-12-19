from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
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


@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Queens Sale Predictor</title>
  <style>
    :root {
      color-scheme: light;
      font-family: "Segoe UI", Arial, sans-serif;
      color: #172b3a;
      background: #f3f7f8;
    }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 24px; }
    main { width: min(100%, 520px); padding: 32px; border: 1px solid #dce7e9; border-radius: 16px; background: #fff; box-shadow: 0 12px 36px #19374612; }
    h1 { margin: 0; font-size: 1.7rem; }
    .intro { margin: 8px 0 26px; color: #526977; line-height: 1.5; }
    label { display: block; margin: 18px 0 7px; font-weight: 600; }
    input { width: 100%; padding: 12px 13px; border: 1px solid #bacbd0; border-radius: 8px; color: inherit; font: inherit; }
    input:focus { outline: 3px solid #bce8e2; border-color: #16877d; }
    button { width: 100%; margin-top: 24px; padding: 12px 16px; border: 0; border-radius: 8px; background: #087c72; color: #fff; font: inherit; font-weight: 700; cursor: pointer; }
    button:hover { background: #06665e; }
    button:disabled { cursor: wait; opacity: .7; }
    #message { min-height: 1.5em; margin: 18px 0 0; color: #526977; }
    #message.error { color: #a33131; }
    #result { margin-top: 16px; }
    .result-card { padding: 16px; border: 1px solid #cfe4df; border-radius: 10px; background: #f5fbf9; }
    .result-card h2 { margin: 0 0 12px; font-size: 1.1rem; }
    .result-row { display: flex; justify-content: space-between; gap: 16px; padding: 8px 0; border-top: 1px solid #e0ece9; }
    .result-row span { color: #526977; }
    .result-row strong { text-align: right; overflow-wrap: anywhere; }
    .gauge-label { margin: 14px 0 7px; color: #526977; font-size: .9rem; }
    .gauge-track { height: 10px; overflow: hidden; border-radius: 999px; background: #dce8e7; }
    .gauge-fill { height: 100%; border-radius: inherit; background: #16877d; transition: width .25s ease; }
    .prediction-map { height: 280px; margin-top: 16px; border-radius: 10px; background: #e8eeee; }
    .prediction-map[hidden] { display: none; }
    @media (max-width: 480px) { main { padding: 24px 20px; } }
  </style>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
</head>
<body>
  <main>
    <h1>Queens Sale Predictor</h1>
    <p class="intro">Enter a Queens property and proposed sale date to estimate whether its sale price may be above the recent ZIP-code median.</p>
    <form id="predict-form">
      <label for="address">Property address or 10-digit BBL</label>
      <input id="address" name="address" type="text" autocomplete="street-address" placeholder="98-03 69 AVENUE" required>
      <label for="proposed-sale-date">Proposed sale date</label>
      <input id="proposed-sale-date" name="proposed_sale_date" type="date" required>
      <button id="submit-button" type="submit">Predict</button>
    </form>
    <p id="message" role="status" aria-live="polite"></p>
    <div id="result"></div>
  </main>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const form = document.getElementById("predict-form");
    const button = document.getElementById("submit-button");
    const message = document.getElementById("message");
    const result = document.getElementById("result");
    let currentMap = null;

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      button.disabled = true;
      message.className = "";
      message.textContent = "Predicting...";
      if (currentMap) {
        currentMap.remove();
        currentMap = null;
      }
      result.replaceChildren();

      try {
        const response = await fetch("/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            address: form.elements.address.value.trim(),
            proposed_sale_date: form.elements.proposed_sale_date.value
          })
        });
        const data = await response.json();
        if (!response.ok) {
          const detail = typeof data.detail === "string"
            ? data.detail
            : "Check the address and date, then try again.";
          throw new Error(detail);
        }

        message.textContent = "";
        const probability = Number(data.probability);
        if (!Number.isFinite(probability) || probability < 0 || probability > 1) {
          throw new Error("The prediction response had an invalid probability.");
        }
        const probabilityPercent = probability * 100;
        const probabilityText = `${probabilityPercent.toFixed(2)}%`;
        const card = document.createElement("section");
        card.className = "result-card";
        const heading = document.createElement("h2");
        heading.textContent = "Prediction result";
        card.append(heading);
        const predictionClass = data.class === 1
          ? "1 — above median"
          : "0 — at or below median";
        for (const [label, value] of [
          ["Probability", probabilityText],
          ["Class", predictionClass],
          ["Model version", data.model_version]
        ]) {
          const row = document.createElement("div");
          row.className = "result-row";
          const name = document.createElement("span");
          name.textContent = label;
          const content = document.createElement("strong");
          content.textContent = value;
          row.append(name, content);
          card.append(row);
        }
        const gaugeLabel = document.createElement("p");
        gaugeLabel.className = "gauge-label";
        gaugeLabel.textContent = "Probability";
        const gauge = document.createElement("div");
        gauge.className = "gauge-track";
        gauge.setAttribute("role", "progressbar");
        gauge.setAttribute("aria-label", "Prediction probability");
        gauge.setAttribute("aria-valuemin", "0");
        gauge.setAttribute("aria-valuemax", "100");
        gauge.setAttribute("aria-valuenow", probabilityPercent.toFixed(2));
        const fill = document.createElement("div");
        fill.className = "gauge-fill";
        fill.style.width = `${probabilityPercent}%`;
        gauge.append(fill);
        card.append(gaugeLabel, gauge);
        const mapContainer = document.createElement("div");
        mapContainer.className = "prediction-map";
        mapContainer.hidden = true;
        card.append(mapContainer);
        result.replaceChildren(card);

        const latitude = Number(data.latitude);
        const longitude = Number(data.longitude);
        if (
          data.latitude !== null &&
          data.longitude !== null &&
          Number.isFinite(latitude) &&
          Number.isFinite(longitude) &&
          latitude >= -90 && latitude <= 90 &&
          longitude >= -180 && longitude <= 180 &&
          typeof L !== "undefined"
        ) {
          try {
            mapContainer.hidden = false;
            currentMap = L.map(mapContainer).setView([latitude, longitude], 16);
            L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
              maxZoom: 19,
              attribution: "&copy; OpenStreetMap contributors"
            }).addTo(currentMap);
            const markerColor = data.class === 1 ? "#16803c" : "#f08c00";
            L.circleMarker([latitude, longitude], {
              radius: 9,
              color: markerColor,
              fillColor: markerColor,
              fillOpacity: 0.9
            }).addTo(currentMap).bindPopup(`Probability: ${probabilityText}`).openPopup();
            currentMap.invalidateSize();
          } catch {
            if (currentMap) {
              currentMap.remove();
              currentMap = null;
            }
            mapContainer.hidden = true;
          }
        }
      } catch (error) {
        message.className = "error";
        message.textContent = error.message || "Prediction failed. Please try again.";
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>"""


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
        "latitude": result.get("latitude"),
        "longitude": result.get("longitude"),
    }
