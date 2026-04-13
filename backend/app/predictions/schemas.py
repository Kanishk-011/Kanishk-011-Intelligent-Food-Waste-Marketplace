"""
Predictions Pydantic Schemas — Request/Response models for the ML prediction endpoint.
"""

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    """Request to predict surplus for a specific product."""
    product_id: int
    weather_temp: float = Field(..., ge=-10, le=55, description="Current temperature in °C")
    is_holiday: bool = False
    local_event_proximity: float = Field(default=0.0, ge=0.0, le=1.0)


class PredictResponse(BaseModel):
    """Prediction result for a product."""
    product_id: int
    product_name: str
    vendor_name: str
    predicted_surplus_units: float
    confidence_range: tuple[float, float]
    recommendation: str
    current_avg_daily_stock: int
    rolling_7d_avg_sales: float
