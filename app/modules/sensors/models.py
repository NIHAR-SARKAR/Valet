"""Sensors module models."""
from pydantic import BaseModel
from typing import dict


class SensorReading(BaseModel):
    name: str
    value: float
    unit: str
    timestamp: str


class SensorSnapshot(BaseModel):
    readings: list[SensorReading]
    source: str = "gpiozero"
