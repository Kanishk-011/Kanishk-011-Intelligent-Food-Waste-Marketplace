"""
Predictor Module — Loads the trained XGBoost model and provides prediction API.

Usage:
    predictor = SurplusPredictor()
    result = predictor.predict(features_dict)
"""

import numpy as np
from pathlib import Path
from pydantic import BaseModel, Field
import joblib


class PredictionInput(BaseModel):
    """Validated input features for surplus prediction."""
    day_of_week: int = Field(..., ge=0, le=6, description="0=Monday, 6=Sunday")
    month: int = Field(..., ge=1, le=12)
    weather_temp: float = Field(..., ge=-10, le=55, description="Temperature in °C")
    is_holiday: bool = Field(default=False)
    local_event_proximity: float = Field(default=0.0, ge=0.0, le=1.0)
    units_stocked: int = Field(..., ge=1)
    lag_1d: float = Field(default=0.0, description="Previous day units sold")
    lag_7d: float = Field(default=0.0, description="Units sold 7 days ago")
    rolling_7d_avg: float = Field(default=0.0, description="7-day rolling average of sales")
    rolling_30d_avg: float = Field(default=0.0, description="30-day rolling average of sales")
    rolling_7d_std: float = Field(default=0.0, description="7-day sales volatility")
    rolling_7d_surplus_avg: float = Field(default=0.0, description="7-day surplus rolling average")


class PredictionOutput(BaseModel):
    """Prediction result."""
    predicted_surplus_units: float
    confidence_range: tuple[float, float]  # (low, high) estimate
    recommendation: str  # e.g., "List 8 units at 50% discount"


class SurplusPredictor:
    """
    Food surplus predictor using the trained XGBoost model.
    Loaded once at application startup and reused for all predictions.
    """

    def __init__(self):
        self.model = None
        self.feature_columns = None
        self.metrics = None
        self._loaded = False

    def load(self, model_dir: str | Path | None = None):
        """Load the trained model and metadata from disk."""
        if model_dir is None:
            model_dir = Path(__file__).resolve().parent

        model_path = Path(model_dir) / "model.joblib"
        meta_path = Path(model_dir) / "model_meta.joblib"

        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found at {model_path}. Run train_model.py first!"
            )

        self.model = joblib.load(model_path)
        meta = joblib.load(meta_path)
        self.feature_columns = meta["feature_columns"]
        self.metrics = meta["metrics"]
        self._loaded = True

        print(f"[OK] Model loaded (MAE: {self.metrics['mae']:.3f}, RMSE: {self.metrics['rmse']:.3f})")

    def predict(self, input_data: PredictionInput) -> PredictionOutput:
        """
        Predict surplus units for given input features.

        Args:
            input_data: Validated prediction input

        Returns:
            PredictionOutput with predicted surplus, confidence range, and recommendation
        """
        if not self._loaded:
            self.load()

        # Build feature vector in the correct order
        features = np.array([[
            input_data.day_of_week,
            input_data.month,
            input_data.weather_temp,
            int(input_data.is_holiday),
            input_data.local_event_proximity,
            input_data.units_stocked,
            input_data.lag_1d,
            input_data.lag_7d,
            input_data.rolling_7d_avg,
            input_data.rolling_30d_avg,
            input_data.rolling_7d_std,
            input_data.rolling_7d_surplus_avg,
        ]])

        # Predict
        predicted = float(self.model.predict(features)[0])
        predicted = max(0.0, predicted)  # Can't have negative surplus

        # Confidence range based on model RMSE
        rmse = self.metrics["rmse"]
        low = max(0, predicted - rmse)
        high = predicted + rmse

        # Generate recommendation
        recommendation = self._generate_recommendation(predicted, input_data.units_stocked)

        return PredictionOutput(
            predicted_surplus_units=round(predicted, 1),
            confidence_range=(round(low, 1), round(high, 1)),
            recommendation=recommendation,
        )

    def _generate_recommendation(self, predicted: float, units_stocked: int) -> str:
        """Generate an actionable recommendation based on predicted surplus."""
        surplus_ratio = predicted / max(units_stocked, 1)

        if predicted < 2:
            return "[OK] Low surplus expected. No action needed."
        elif surplus_ratio < 0.1:
            return f"[BOX] List {int(predicted)} units as a Surplus Bag at 40% off."
        elif surplus_ratio < 0.2:
            return f"[BOX] List {int(predicted)} units at 50% discount. Consider reducing tomorrow's stock by {int(predicted * 0.5)}."
        elif surplus_ratio < 0.35:
            return f"[WARN] High surplus: {int(predicted)} units. List at 60% off and reduce stock by {int(predicted * 0.7)} tomorrow."
        else:
            return f"[ALERT] Very high surplus: {int(predicted)} units ({surplus_ratio:.0%} of stock). List at 70% off. Strongly reduce ordering."

    def predict_batch(self, inputs: list[PredictionInput]) -> list[PredictionOutput]:
        """Predict surplus for multiple products at once."""
        return [self.predict(inp) for inp in inputs]


# Module-level singleton
_predictor: SurplusPredictor | None = None


def get_predictor() -> SurplusPredictor:
    """Get or create the singleton predictor instance."""
    global _predictor
    if _predictor is None:
        _predictor = SurplusPredictor()
        _predictor.load()
    return _predictor
