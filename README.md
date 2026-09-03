# Neuro-Route Backend 

**Personalised, sensory-aware journey planning for London transport.**

Neuro-Route was built at **ICHack '26** to explore a simple idea: the fastest journey is not always the best journey.

Traditional route planners optimise heavily around time and distance. For many neurodivergent travellers, factors such as crowded stations, noisy Tube lines, heat, complex interchanges and unexpected disruption can matter just as much.

Neuro-Route takes candidate journeys from TfL and re-ranks them around the user's sensory preferences.

---

## How it works

The backend sits between the client application and the TfL Journey Planner API.

```text
User
  │
  │ origin + destination
  │ sensory preferences
  ▼
┌──────────────────────┐
│   FastAPI Backend    │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ TfL Journey Planner  │
│ + live disruptions   │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│   Sensory Scoring    │
│                      │
│  • Crowding          │
│  • Noise             │
│  • Heat              │
│  • Reliability       │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Preference-aware     │
│ route ranking        │
└──────────┬───────────┘
           │
           ▼
   Recommended route
   + distinct alternative
```

For each journey, Neuro-Route evaluates four sensory dimensions on a 0–100 scale.

### Crowding

The crowding model considers factors including:

* peak travel periods
* number of interchanges
* major London transport hubs
* deep-level Tube travel

Routes through busy interchanges or during peak periods receive a lower crowding score.

### Noise

Noise scoring considers:

* deep-level Tube lines
* lines known to be particularly noisy
* transport mode

Bus journeys can receive a small preference advantage, while noisier deep-level routes are penalised.

### Heat

Heat scoring considers:

* deep-level Tube lines
* known warmer lines
* season
* peak periods
* air-conditioned or cooler services

For example, the Elizabeth line is treated more favourably for temperature, while several deep-level lines receive heat penalties.

### Reliability

Reliability considers:

* number of journey legs
* live TfL disruption information
* severe or minor delays
* direct journeys
* availability of alternatives

This means a technically fast route may be ranked lower when the service it depends on is currently disrupted.

---

## Personalised ranking

Users can specify which parts of a journey matter most to them:

```json
{
  "avoid_crowds": true,
  "avoid_noise": true,
  "avoid_heat": false,
  "prefer_buses": false,
  "minimise_changes": true
}
```

Each route begins with separate crowding, noise, heat and reliability scores.

The backend then calculates a weighted overall score:

```text
overall score =
    weighted crowding
  + weighted noise
  + weighted heat
  + weighted reliability
```

Selected preferences increase the importance of their corresponding dimensions.

Additional route-level bonuses and penalties are then applied for characteristics such as:

* noisy or hot lines
* major interchange stations
* bus travel
* direct journeys
* routes with several changes

The candidate journeys are ranked by their final score and the highest-scoring journey becomes the recommended route.

---

## Alternative-route selection

Simply returning the second-highest scoring journey can produce two recommendations that are almost identical.

Neuro-Route instead compares the transport lines used by each candidate.

```text
Primary:
Central → Victoria

Candidate A:
Central → Victoria

Candidate B:
Elizabeth → Jubilee
```

If a candidate overlaps too heavily with the primary route, the backend continues searching for a more distinct alternative.

This gives the user a genuinely different option rather than the same journey with a minor variation.

---

## Route output

Each recommended route contains:

* departure and arrival times
* total journey duration
* number of changes
* step-by-step journey instructions
* transport line and mode information
* sensory scores and descriptions
* disruption and sensory warnings
* coordinates for route visualisation
* overall recommendation score

---

## Tech stack

**Backend**

* Python
* FastAPI
* Pydantic
* Uvicorn

**External data**

* Transport for London Journey Planner API
* TfL live line-status data

**Client integration**

* REST API
* CORS support for the Flutter application

---

## Project structure

```text
backend-code/
├── main.py
├── models.py
├── requirements.txt
├── test_api.py
├── test_api.sh
└── services/
    ├── __init__.py
    ├── scoring.py
    └── tfl.py
```

### `main.py`

Defines the FastAPI application, converts TfL journeys into the application's route representation, applies user preferences and selects the recommended and alternative routes.

### `services/scoring.py`

Contains the sensory-scoring logic for crowding, noise, heat and reliability, as well as weighted preference scoring and user-facing warnings.

### `services/tfl.py`

Handles communication with TfL, including journey planning, location disambiguation and live line-status information.

### `models.py`

Defines the Pydantic request and response models shared across the API.

---

## Getting started

### 1. Clone the repository

```bash
git clone https://github.com/ichack-26/backend-code.git
cd backend-code
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure TfL credentials

TfL credentials are optional for basic development but recommended to avoid stricter unauthenticated rate limits.

```bash
export TFL_APP_ID="your_app_id"
export TFL_APP_KEY="your_app_key"
```

### 5. Start the API

```bash
uvicorn main:app --reload
```

The server will run at:

```text
http://localhost:8000
```

FastAPI's interactive API documentation is available at:

```text
http://localhost:8000/docs
```

---

## API

### Health check

```http
GET /health
```

Example:

```bash
curl http://localhost:8000/health
```

---

### Plan a route

```http
POST /route
```

Example request:

```json
{
  "origin": "Warwick Avenue",
  "destination": "Liverpool Street",
  "travel_date": "2026-09-03",
  "start_time": "17:30",
  "arrive_by": false,
  "preferences": {
    "avoid_crowds": true,
    "avoid_noise": true,
    "avoid_heat": false,
    "prefer_buses": false,
    "minimise_changes": true
  }
}
```

Example with `curl`:

```bash
curl -X POST http://localhost:8000/route \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Warwick Avenue",
    "destination": "Liverpool Street",
    "travel_date": "2026-09-03",
    "start_time": "17:30",
    "arrive_by": false,
    "preferences": {
      "avoid_crowds": true,
      "avoid_noise": true,
      "avoid_heat": false,
      "prefer_buses": false,
      "minimise_changes": true
    }
  }'
```

A successful response contains both:

```json
{
  "success": true,
  "primary_route": {
    "...": "highest-ranked personalised route"
  },
  "alternative_route": {
    "...": "meaningfully different alternative"
  }
}
```

---

## Testing

With the API running locally:

```bash
python test_api.py
```

The test client exercises route requests and prints journey information including:

* journey duration
* number of changes
* overall score
* sensory scores
* warnings
* journey steps

---

## Why we built it

Neuro-Route started from conversations with neurodivergent teammates about the parts of public transport that traditional journey planners often fail to capture.

A route that saves five minutes may not actually be preferable if it requires changing at a packed interchange, travelling on a loud deep-level line or relying on a disrupted service.

The project turns those qualitative concerns into explicit features that can be scored and used during route selection.

The result is not intended to replace TfL's routing engine. Instead, Neuro-Route builds a **personalisation layer on top of it**: TfL finds feasible journeys, and Neuro-Route asks which of those journeys best fits the person making the trip.

---

## Future work

The original hackathon version uses heuristic weighted scoring. There are several directions we want to explore further:

* Pareto-frontier filtering for multi-objective route selection
* diversity-aware top-k recommendation
* measured crowding and temperature datasets
* personalised preference weights learned from feedback
* benchmarking ranking behaviour across large generated journey sets
* accessibility constraints and step-free routing
* richer disruption-aware re-ranking

---

## Built at ICHack '26 

Created as a 24-hour hackathon project focused on making journey planning more comfortable and useful for neurodivergent travellers.

**1st Place — Best Travel Hack**
**3rd Place — IMC Trading Social Impact Technology**
