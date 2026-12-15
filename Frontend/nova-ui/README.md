# Novocaine v3.2 UI

Mission-control and data-science workspace for the Novocaine UAV detection backend.

## Run locally

```bash
npm install
npm run dev
```

The UI expects the Flask service at `http://localhost:5000`. To use another address, copy `.env.example` to `.env` and change `VITE_API_URL`.

The AI Analytics workspace reads persisted records from `Backend/data/detections.csv`. It never creates demo detection data. The optional analytical assistant remains disabled unless `NOVOCAINE_LLM_API_URL` and `NOVOCAINE_LLM_API_KEY` are configured on the backend.

## Checks

```bash
npm run build
npm run lint
```

Flight controls, authentication, and configuration persistence are visibly marked as unavailable until corresponding backend endpoints are implemented.
