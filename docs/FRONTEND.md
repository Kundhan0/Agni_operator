# AGNI-OPERATOR Testing Frontend

## Stack
- React 18, Vite 6, Tailwind CSS v4 (`@tailwindcss/vite`), `lucide-react`.
- Communicates with the FastAPI backend exclusively via HTTP JSON (`VITE_API_BASE_URL`, defaulting to `/api/v1/operator`).

## Features
- **Operator Chat:** Multi-turn conversation with preset control-room test queries, category filter, tool-call trace badges, and clickable source citations.
- **Session History:** Persisted conversation list loaded from `GET /api/v1/operator/conversations`.
- **Factory Summary:** KPI cards, Fire Predictions vs. Confirmed Detections, Zone Risk/Occupancy & Camera Confidence warnings, Machinery status, and Blueprint reference.
- **Sensor Knowledge:** Live synthetic sensor table + verified manufacturer datasheet cards.
- **Incident Analysis:** Recent synthetic plant incidents + verified historical U.S. CSB investigations.
- **Data Origin Badges:** Clear visual distinction between `Verified Source`, `Historical CSB`, `Synthetic Fixture`, and `Safety Policy Gate`.

## Running Locally
```bash
cd frontend
cp .env.example .env   # optional
npm install
npm run dev            # http://localhost:5173
```
