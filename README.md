# BitShred - Final Render-ready Project

This project is a Flask app that serves the frontend and provides APIs for ingestion, otolith, and eDNA data. It auto-seeds sample data into MongoDB on first run and provides an interactive visualization page (Chart.js + Plotly).

## Setup (Render)
1. Push this repository to GitHub or upload the zip to Render.
2. Create a new **Web Service** on Render (Docker).
3. Set environment variables in the Render dashboard:
   - `MONGO_URI` = your MongoDB Atlas URI
   - `MONGO_DB` = `marine_platform` (or your preferred name)
4. Deploy.

## Run locally
Create a `.env` or set environment variables, then:

```bash
docker compose up --build
```

Open http://localhost:5000/

