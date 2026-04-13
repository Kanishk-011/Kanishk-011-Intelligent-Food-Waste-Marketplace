"""
XGBoost Training Pipeline — Food Surplus Demand Forecaster.

Workflow:
    1. Load sales_history from the database
    2. Engineer lag features (7-day & 30-day rolling averages)
    3. Train/test split (80/20, time-based)
    4. Train XGBoost Regressor with hyperparameter tuning
    5. Evaluate with MAE and RMSE
    6. Serialize model to ml/model.joblib
"""

import asyncio
import os
import sys
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import mean_absolute_error, mean_squared_error
from xgboost import XGBRegressor
import joblib

# Add backend to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import AsyncSessionLocal, init_db
from app.models import SalesHistory, Product


# ─── Feature Engineering ─────────────────────────────────

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add lag features and rolling averages per product.
    These capture temporal demand patterns critical for forecasting.
    """
    df = df.sort_values(["product_id", "date"]).reset_index(drop=True)

    # Group by product for rolling calculations
    grouped = df.groupby("product_id")

    # Lag features: previous day's sales
    df["lag_1d"] = grouped["units_sold"].shift(1)
    df["lag_7d"] = grouped["units_sold"].shift(7)

    # Rolling averages
    df["rolling_7d_avg"] = grouped["units_sold"].transform(
        lambda x: x.rolling(window=7, min_periods=1).mean()
    )
    df["rolling_30d_avg"] = grouped["units_sold"].transform(
        lambda x: x.rolling(window=30, min_periods=1).mean()
    )

    # Rolling standard deviation (demand volatility)
    df["rolling_7d_std"] = grouped["units_sold"].transform(
        lambda x: x.rolling(window=7, min_periods=1).std()
    )

    # Surplus ratio (how much typically goes to waste)
    df["surplus_ratio"] = df["surplus_units"] / df["units_stocked"].clip(lower=1)

    # Rolling surplus average
    df["rolling_7d_surplus_avg"] = grouped["surplus_units"].transform(
        lambda x: x.rolling(window=7, min_periods=1).mean()
    )

    # Fill NaN from lag/rolling with column means
    for col in ["lag_1d", "lag_7d", "rolling_7d_std"]:
        df[col] = df[col].fillna(df[col].mean())

    return df


FEATURE_COLUMNS = [
    "day_of_week",
    "month",
    "weather_temp",
    "is_holiday",
    "local_event_proximity",
    "units_stocked",
    "lag_1d",
    "lag_7d",
    "rolling_7d_avg",
    "rolling_30d_avg",
    "rolling_7d_std",
    "rolling_7d_surplus_avg",
]

TARGET_COLUMN = "surplus_units"


# ─── Data Loading ────────────────────────────────────────

async def load_data() -> pd.DataFrame:
    """Load all sales history records from the database into a DataFrame."""
    from sqlalchemy import select

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(
                SalesHistory.id,
                SalesHistory.product_id,
                SalesHistory.date,
                SalesHistory.units_stocked,
                SalesHistory.units_sold,
                SalesHistory.surplus_units,
                SalesHistory.day_of_week,
                SalesHistory.month,
                SalesHistory.weather_temp,
                SalesHistory.is_holiday,
                SalesHistory.local_event_proximity,
            )
        )
        rows = result.all()

    if not rows:
        raise ValueError("No sales history found. Run seed_data.py first!")

    df = pd.DataFrame(rows, columns=[
        "id", "product_id", "date", "units_stocked", "units_sold",
        "surplus_units", "day_of_week", "month", "weather_temp",
        "is_holiday", "local_event_proximity",
    ])

    # Convert boolean to int for ML
    df["is_holiday"] = df["is_holiday"].astype(int)

    return df


# ─── Training ────────────────────────────────────────────

def train_model(df: pd.DataFrame) -> tuple:
    """
    Train XGBoost regressor with hyperparameter tuning.
    Returns (model, metrics_dict).
    """
    # Engineer features
    df = engineer_features(df)

    # Drop rows with NaN in features (first few rows due to lag)
    df = df.dropna(subset=FEATURE_COLUMNS)

    X = df[FEATURE_COLUMNS].values
    y = df[TARGET_COLUMN].values

    # Time-based split: 80% train, 20% test (no shuffling to preserve time order)
    split_idx = int(len(X) * 0.8)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    print(f"\n📊 Dataset Summary:")
    print(f"   Total samples:    {len(X):,}")
    print(f"   Training samples: {len(X_train):,}")
    print(f"   Test samples:     {len(X_test):,}")
    print(f"   Features:         {len(FEATURE_COLUMNS)}")
    print(f"   Target mean:      {y.mean():.2f} surplus units")
    print(f"   Target std:       {y.std():.2f}")

    # Hyperparameter grid
    param_grid = {
        "max_depth": [4, 6, 8],
        "n_estimators": [100, 200],
        "learning_rate": [0.05, 0.1],
        "subsample": [0.8],
        "colsample_bytree": [0.8],
    }

    print(f"\n🔧 Hyperparameter tuning ({len(param_grid['max_depth']) * len(param_grid['n_estimators']) * len(param_grid['learning_rate'])} combinations)...")

    base_model = XGBRegressor(
        objective="reg:squarederror",
        random_state=42,
        tree_method="hist",
    )

    grid_search = GridSearchCV(
        estimator=base_model,
        param_grid=param_grid,
        cv=3,
        scoring="neg_mean_absolute_error",
        verbose=0,
        n_jobs=-1,
    )

    grid_search.fit(X_train, y_train)
    best_model = grid_search.best_estimator_

    print(f"   Best params: {grid_search.best_params_}")

    # Evaluate on test set
    y_pred = best_model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))

    print(f"\n📈 Test Performance:")
    print(f"   MAE:  {mae:.3f} units")
    print(f"   RMSE: {rmse:.3f} units")

    # Feature importance
    importances = best_model.feature_importances_
    importance_pairs = sorted(
        zip(FEATURE_COLUMNS, importances),
        key=lambda x: x[1],
        reverse=True,
    )
    print(f"\n🔑 Feature Importance:")
    for feat, imp in importance_pairs:
        bar = "█" * int(imp * 50)
        print(f"   {feat:<28s} {imp:.4f} {bar}")

    metrics = {
        "mae": float(mae),
        "rmse": float(rmse),
        "best_params": grid_search.best_params_,
        "feature_importance": {f: float(i) for f, i in importance_pairs},
        "train_size": len(X_train),
        "test_size": len(X_test),
    }

    return best_model, metrics


# ─── Main ────────────────────────────────────────────────

async def main():
    """Load data, train model, and save to disk."""
    print("🧠 Food Surplus Demand Forecaster — Training Pipeline")
    print("=" * 55)

    # Ensure DB is ready
    await init_db()

    # Load data
    print("\n📥 Loading sales history from database...")
    df = await load_data()
    print(f"   Loaded {len(df):,} records for {df['product_id'].nunique()} products")

    # Train
    model, metrics = train_model(df)

    # Save model
    model_dir = Path(__file__).resolve().parent
    model_path = model_dir / "model.joblib"
    joblib.dump(model, model_path)
    print(f"\n💾 Model saved to: {model_path}")

    # Save feature columns list for predictor
    meta_path = model_dir / "model_meta.joblib"
    joblib.dump({
        "feature_columns": FEATURE_COLUMNS,
        "metrics": metrics,
    }, meta_path)
    print(f"📋 Metadata saved to: {meta_path}")

    # Final verdict
    if metrics["mae"] < 5.0:
        print(f"\n✅ SUCCESS: MAE ({metrics['mae']:.3f}) is under 5.0 threshold")
    else:
        print(f"\n⚠️  WARNING: MAE ({metrics['mae']:.3f}) exceeds 5.0 threshold — consider more data or tuning")

    print("\n🏁 Training complete!")
    return model, metrics


if __name__ == "__main__":
    asyncio.run(main())
