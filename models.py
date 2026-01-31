from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from datetime import date, time


class SensoryLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

class UserPreferences(BaseModel):
    avoid_crowds: bool = False
    avoid_noise: bool = False
    avoid_heat: bool = False
    prefer_buses: bool = False
    minimise_changes: bool = False

class RouteRequest(BaseModel):
    origin: str = Field(..., description="Starting location")
    destination: str = Field(..., description="Ending location")
    preferences: UserPreferences = Field(default_factory=UserPreferences)

class RouteStep(BaseModel):
    mode: str  # tube, bus, walk
    line: Optional[str] = None
    from_station: str
    to_station: str
    duration_minutes: int
    instructions: str

class SensorySummary(BaseModel):
    crowding: dict  # {score, level, description}
    noise: dict
    heat: dict
    reliability: dict

class Route(BaseModel):
    journey_id: str
    duration_minutes: int
    number_of_changes: int
    steps: List[RouteStep]
    sensory_summary: SensorySummary
    warnings: List[str]
    overall_score: float
    recommended: bool = False
    suggested_departure_time: Optional[str] = None
    expected_arrival_time: Optional[str] = None

class RouteResponse(BaseModel):
    success: bool
    primary_route: Optional[Route] = None
    alternative_route: Optional[Route] = None
    error: Optional[str] = None

class RouteRequest(BaseModel):
    origin: str
    destination: str
    preferences: UserPreferences = Field(default_factory=UserPreferences)

    # NEW 👇
    travel_date: Optional[date] = Field(
        None, description="Date of travel (YYYY-MM-DD)"
    )
    start_time: Optional[time] = Field(
        None, description="Desired departure time (HH:MM)"
    )
    arrive_by: bool = Field(
        False, description="If true, time is treated as arrival time"
    )