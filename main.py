from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models import RouteRequest, RouteResponse, Route, RouteStep, SensorySummary
from services.tfl import TfLClient
from services.scoring import JourneyScorer
import logging
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv
from datetime import datetime, date, time

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CalmRoute TfL API",
    description="Neurodivergent-friendly journey planning for London transport",
    version="1.0.0"
)

# CORS for Flutter app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Hackathon only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

tfl_client = TfLClient()
scorer = JourneyScorer()


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CalmRoute TfL API",
        "tfl_auth": "configured" if os.getenv("TFL_APP_KEY") else "no auth (rate limited)"
    }


# ---------------------------------------------------------------------
# TIME-AWARE JOURNEY PARSER
# ---------------------------------------------------------------------
def parse_tfl_journey(
    journey_data: Dict,
    journey_id: str,
    preferences: dict,
    disruptions: Dict[str, str],
    travel_date: Optional[date],
    travel_time: Optional[time]
) -> Route:
    """
    Parse TfL journey response into Route model with sensory scoring.
    Fully time-aware.
    """

    start_time_raw = journey_data.get("startDateTime")
    arrival_time_raw = journey_data.get("arrivalDateTime")

    def format_time(dt: Optional[str]) -> Optional[str]:
        if not dt:
            return None
        return datetime.fromisoformat(dt.replace("Z", "+00:00")).strftime("%H:%M")


    legs = journey_data.get("legs", [])
    duration = journey_data.get("duration", 0)

    # Build datetime for scoring (fallback = now)
    requested_datetime: Optional[datetime] = None
    if travel_date and travel_time:
        requested_datetime = datetime.combine(travel_date, travel_time)

    steps: List[RouteStep] = []
    num_transport_legs = 0

    for leg in legs:
        mode_name = leg.get("mode", {}).get("name", "walking").lower()

        # Skip tiny walking legs
        if mode_name == "walking" and leg.get("duration", 0) < 2:
            continue

        from_point = leg.get("departurePoint", {})
        to_point = leg.get("arrivalPoint", {})

        from_name = from_point.get("commonName", "Unknown")
        to_name = to_point.get("commonName", "Unknown")

        line_name = None
        if leg.get("routeOptions"):
            line_name = leg["routeOptions"][0].get("name")

        if mode_name != "walking":
            num_transport_legs += 1

        if mode_name == "walking":
            instructions = f"Walk to {to_name}"
        elif "bus" in mode_name:
            instructions = f"Take {line_name or 'bus'} from {from_name} to {to_name}"
        else:
            instructions = f"Take {line_name or 'tube'} from {from_name} to {to_name}"

        steps.append(RouteStep(
            mode=mode_name,
            line=line_name,
            from_station=from_name,
            to_station=to_name,
            duration_minutes=leg.get("duration", 0),
            instructions=instructions
        ))

    # Changes = transport legs - 1
    number_of_changes = max(0, num_transport_legs - 1)

    # -----------------------------------------------------------------
    # SCORING (time-aware)
    # -----------------------------------------------------------------
    crowding_score, crowd_level, crowd_desc = scorer.score_crowding(
        journey_data,
        preferences,
        disruptions,
        requested_datetime
    )

    noise_score, noise_level, noise_desc = scorer.score_noise(
        journey_data,
        preferences
    )

    heat_score, heat_level, heat_desc = scorer.score_heat(
        journey_data,
        preferences,
        requested_datetime
    )

    reliability_score, rel_level, rel_desc = scorer.score_reliability(
        journey_data,
        preferences,
        disruptions
    )

    overall_score = scorer.calculate_overall_score(
        crowding_score,
        noise_score,
        heat_score,
        reliability_score,
        preferences
    )

    warnings = scorer.generate_warnings(
        journey_data,
        disruptions,
        crowding_score,
        heat_score,
        requested_datetime
    )

    sensory_summary = SensorySummary(
        crowding={
            "score": crowding_score,
            "level": crowd_level,
            "description": crowd_desc
        },
        noise={
            "score": noise_score,
            "level": noise_level,
            "description": noise_desc
        },
        heat={
            "score": heat_score,
            "level": heat_level,
            "description": heat_desc
        },
        reliability={
            "score": reliability_score,
            "level": rel_level,
            "description": rel_desc
        }
    )

    return Route(
        journey_id=journey_id,
        duration_minutes=duration,
        number_of_changes=number_of_changes,
        steps=steps,
        sensory_summary=sensory_summary,
        warnings=warnings,
        overall_score=overall_score,
        recommended=False,
        suggested_departure_time=format_time(start_time_raw),
        expected_arrival_time=format_time(arrival_time_raw)
    )


# ---------------------------------------------------------------------
# ROUTE ENDPOINT
# ---------------------------------------------------------------------
@app.post("/route", response_model=RouteResponse)
async def plan_route(request: RouteRequest):
    try:
        logger.info(f"Route request: {request.origin} → {request.destination}")

        journey_data = tfl_client.get_journey_results(
            from_location=request.origin,
            to_location=request.destination,
            travel_date=request.travel_date,
            travel_time=request.start_time,
            arrive_by=request.arrive_by
        )

        if not journey_data or "journeys" not in journey_data:
            raise HTTPException(status_code=503, detail="TfL API unavailable")

        if not journey_data["journeys"]:
            return RouteResponse(success=False, error="No routes found")

        disruptions = tfl_client.get_line_disruptions()
        preferences_dict = request.preferences.model_dump()

        routes: List[Route] = []

        for idx, journey in enumerate(journey_data["journeys"][:5]):
            try:
                route = parse_tfl_journey(
                    journey,
                    f"route_{idx}",
                    preferences_dict,
                    disruptions,
                    request.travel_date,
                    request.start_time
                )
                routes.append(route)
            except Exception as e:
                logger.warning(f"Failed to parse journey {idx}")
                raise

        if not routes:
            return RouteResponse(success=False, error="No valid routes parsed")

        # Prefer buses
        if preferences_dict.get("prefer_buses"):
            fastest = min(r.duration_minutes for r in routes)
            for r in routes:
                if any("bus" in s.mode for s in r.steps) and r.duration_minutes <= fastest + 10:
                    r.overall_score += 15

        # Minimise changes
        if preferences_dict.get("minimise_changes"):
            for r in routes:
                if r.number_of_changes == 0:
                    r.overall_score += 20
                elif r.number_of_changes == 1:
                    r.overall_score += 10

        routes.sort(key=lambda r: r.overall_score, reverse=True)
        routes[0].recommended = True

        primary = routes[0]
        alternative = None

        for r in routes[1:]:
            if len(
                {s.line for s in primary.steps if s.line} &
                {s.line for s in r.steps if s.line}
            ) / max(len(primary.steps), 1) < 0.5:
                alternative = r
                break

        if not alternative and len(routes) > 1:
            alternative = routes[1]

        return RouteResponse(
            success=True,
            primary_route=primary,
            alternative_route=alternative
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Unexpected error", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":  # pyright: ignore[reportUnreachableCode]
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
