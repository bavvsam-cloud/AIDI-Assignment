# Assignment 5: 8-minute recording checklist

## Before recording

- Install Docker Desktop and make sure it is running.
- Download PLUTO 24v2 and put `pluto_24v2.csv` at
  `project/data/nyc_pluto_24v2_csv/pluto_24v2.csv`.
- From the repository root, create the environment and install requirements:
  ```powershell
  py -3 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install -r requirements-a5.txt
  ```
- Keep the working directory at
  `C:\Users\16474\Desktop\GitHub\AIDI-Assignment`.

## Recording commands, in order

1. Import the real PLUTO lots.
   ```powershell
   python project/import_pluto.py
   ```
   Expected: 323,939 clean rows and 755 rejected rows.

2. Send the deliberately bad sample through the same importer.
   ```powershell
   python project/import_pluto.py --input project/data/pluto_bad_sample.csv --output project/data/imported_pluto_bad_sample.csv --rejects project/data/pluto_rejects_demo.csv
   ```
   Expected: 0 clean rows and 1 rejected row.

3. Show the rejected record and its reasons.
   ```powershell
   Get-Content project/data/pluto_rejects_demo.csv
   ```

4. Build the image (the Dockerfile copies in the imported CSV and A4 model).
   ```powershell
   docker build -t aidi1100-a5 .
   ```

5. Start the API container and leave this window open.
   ```powershell
   docker run --rm -p 8000:8000 aidi1100-a5
   ```

6. In a second PowerShell window, activate the environment and call a good address.
   ```powershell
   .\.venv\Scripts\Activate.ps1
   $body = @{ address = "98-03 69 AVENUE"; proposed_sale_date = "2025-01-02" } | ConvertTo-Json -Compress
   Invoke-RestMethod -Uri "http://127.0.0.1:8000/predict" -Method Post -ContentType "application/json" -Body $body
   ```
   Expected: `200`, probability `0.8325343477379293`, class `1`, BBL `4032020036`.

7. Demonstrate an address not found.
   ```powershell
   $body = @{ address = "000 NOWHERE STREET"; proposed_sale_date = "2025-01-02" } | ConvertTo-Json -Compress
   try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/predict" -Method Post -ContentType "application/json" -Body $body } catch { "HTTP $([int]$_.Exception.Response.StatusCode)"; $_.ErrorDetails.Message }
   ```
   Expected: `404` and an actionable not-found message.

8. Demonstrate an ambiguous address.
   ```powershell
   $body = @{ address = "102 STREET"; proposed_sale_date = "2025-01-02" } | ConvertTo-Json -Compress
   try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/predict" -Method Post -ContentType "application/json" -Body $body } catch { "HTTP $([int]$_.Exception.Response.StatusCode)"; $_.ErrorDetails.Message }
   ```
   Expected: `409` and an actionable ambiguity message.

9. Demonstrate an invalid date.
   ```powershell
   $body = @{ address = "98-03 69 AVENUE"; proposed_sale_date = "not-a-date" } | ConvertTo-Json -Compress
   try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/predict" -Method Post -ContentType "application/json" -Body $body } catch { "HTTP $([int]$_.Exception.Response.StatusCode)"; $_.ErrorDetails.Message }
   ```
   Expected: `422` and a message requiring `YYYY-MM-DD`.

10. Run the A5 tests.
    ```powershell
    python -m pytest project/test_a5.py -q
    ```
    Expected: `7 passed`.

11. Show the independent A4 saved-example parity check.
    ```powershell
    python project/test_a5_handoff.py
    ```
    Expected: model, metadata, rebuilt features, and saved prediction all pass.
