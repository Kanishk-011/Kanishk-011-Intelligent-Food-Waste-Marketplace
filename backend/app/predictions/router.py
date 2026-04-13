"""
Predictions Router — POST /predict endpoint.

Triggers the ML model to predict surplus for a vendor's product
based on historical sales data and current external conditions.
"""

from typing import Annotated
from datetime import datetime, timezone, date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import require_vendor
from app.models import User, Product, SalesHistory, Vendor
from app.predictions.schemas import PredictRequest, PredictResponse
from ml.predictor import get_predictor, PredictionInput

router = APIRouter(prefix="/predict", tags=["Predictions"])


@router.post("", response_model=PredictResponse)
async def predict_surplus(
    data: PredictRequest,
    current_user: Annotated[User, Depends(require_vendor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Predict food surplus for a specific product.
    Uses the trained XGBoost model with historical sales data and current conditions.
    Vendor-only endpoint.
    """
    # Get the product and verify ownership
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.vendor))
        .where(Product.id == data.product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Verify the product belongs to the current vendor
    vendor_result = await db.execute(
        select(Vendor).where(Vendor.user_id == current_user.id)
    )
    vendor = vendor_result.scalar_one_or_none()
    if not vendor or product.vendor_id != vendor.id:
        raise HTTPException(status_code=403, detail="Not your product")

    # Fetch recent sales history for lag/rolling features
    recent_sales = await db.execute(
        select(SalesHistory)
        .where(SalesHistory.product_id == data.product_id)
        .order_by(SalesHistory.date.desc())
        .limit(30)
    )
    sales_rows = recent_sales.scalars().all()

    if len(sales_rows) < 7:
        raise HTTPException(
            status_code=400,
            detail="Insufficient sales history (need at least 7 days)",
        )

    # Calculate features from recent history
    sales_units = [s.units_sold for s in sales_rows]
    surplus_units = [s.surplus_units for s in sales_rows]

    lag_1d = float(sales_units[0]) if sales_units else 0.0
    lag_7d = float(sales_units[6]) if len(sales_units) > 6 else lag_1d
    rolling_7d_avg = sum(sales_units[:7]) / min(7, len(sales_units))
    rolling_30d_avg = sum(sales_units[:30]) / min(30, len(sales_units))

    # Rolling std (7-day)
    if len(sales_units) >= 7:
        mean_7d = rolling_7d_avg
        rolling_7d_std = (sum((x - mean_7d) ** 2 for x in sales_units[:7]) / 7) ** 0.5
    else:
        rolling_7d_std = 0.0

    # Rolling surplus average (7-day)
    rolling_7d_surplus_avg = sum(surplus_units[:7]) / min(7, len(surplus_units))

    # Current date features
    now = datetime.now(timezone.utc)

    # Build prediction input
    prediction_input = PredictionInput(
        day_of_week=now.weekday(),
        month=now.month,
        weather_temp=data.weather_temp,
        is_holiday=data.is_holiday,
        local_event_proximity=data.local_event_proximity,
        units_stocked=product.avg_daily_stock,
        lag_1d=lag_1d,
        lag_7d=lag_7d,
        rolling_7d_avg=rolling_7d_avg,
        rolling_30d_avg=rolling_30d_avg,
        rolling_7d_std=rolling_7d_std,
        rolling_7d_surplus_avg=rolling_7d_surplus_avg,
    )

    # Get prediction
    predictor = get_predictor()
    result = predictor.predict(prediction_input)

    return PredictResponse(
        product_id=product.id,
        product_name=product.name,
        vendor_name=product.vendor.business_name,
        predicted_surplus_units=result.predicted_surplus_units,
        confidence_range=result.confidence_range,
        recommendation=result.recommendation,
        current_avg_daily_stock=product.avg_daily_stock,
        rolling_7d_avg_sales=round(rolling_7d_avg, 1),
    )
