"""
Sustainability Impact Calculator.

Calculates environmental impact metrics based on food rescued:
    - CO₂ savings: 2.5 kg CO₂ per 1 kg of food rescued
    - Water savings: ~1000 L per 1 kg of food rescued (global average)
    - Meal equivalents: ~0.8 meals per 1 kg of food rescued
"""

from pydantic import BaseModel


# ─── Constants ───────────────────────────────────────────

CO2_PER_KG_FOOD = 2.5        # kg of CO₂ saved per kg of food rescued
WATER_PER_KG_FOOD = 1000.0   # liters of water saved per kg of food rescued
MEALS_PER_KG_FOOD = 0.8      # approximate meals per kg of food


# ─── Schemas ─────────────────────────────────────────────

class CO2Result(BaseModel):
    """CO₂ savings for a single transaction."""
    food_weight_kg: float
    co2_saved_kg: float
    water_saved_liters: float
    meals_equivalent: float


class ImpactSummary(BaseModel):
    """Aggregated sustainability impact metrics."""
    total_food_rescued_kg: float
    total_co2_saved_kg: float
    total_water_saved_liters: float
    total_meals_equivalent: float
    total_listings_rescued: int
    trees_equivalent: float  # 1 tree absorbs ~22 kg CO₂/year


# ─── Calculator Functions ────────────────────────────────

def calculate_co2_savings(weight_kg: float) -> CO2Result:
    """
    Calculate environmental impact of rescuing a given weight of food.

    Args:
        weight_kg: Weight of food rescued in kilograms

    Returns:
        CO2Result with all impact metrics
    """
    return CO2Result(
        food_weight_kg=round(weight_kg, 2),
        co2_saved_kg=round(weight_kg * CO2_PER_KG_FOOD, 2),
        water_saved_liters=round(weight_kg * WATER_PER_KG_FOOD, 2),
        meals_equivalent=round(weight_kg * MEALS_PER_KG_FOOD, 1),
    )


def calculate_impact_summary(
    listings_data: list[dict],
) -> ImpactSummary:
    """
    Calculate aggregated impact from a list of completed listings.

    Args:
        listings_data: List of dicts with at minimum a 'weight_kg' key.
                       Each dict represents a rescued food listing.

    Returns:
        ImpactSummary with all aggregated metrics
    """
    total_weight = sum(item.get("weight_kg", 0.0) for item in listings_data)
    total_co2 = total_weight * CO2_PER_KG_FOOD
    total_water = total_weight * WATER_PER_KG_FOOD
    total_meals = total_weight * MEALS_PER_KG_FOOD
    trees = total_co2 / 22.0  # 1 tree absorbs ~22 kg CO₂/year

    return ImpactSummary(
        total_food_rescued_kg=round(total_weight, 2),
        total_co2_saved_kg=round(total_co2, 2),
        total_water_saved_liters=round(total_water, 2),
        total_meals_equivalent=round(total_meals, 1),
        total_listings_rescued=len(listings_data),
        trees_equivalent=round(trees, 1),
    )


def format_impact_display(summary: ImpactSummary) -> str:
    """Format impact summary for display/logging."""
    return (
        f"🌍 Sustainability Impact Report\n"
        f"{'─' * 40}\n"
        f"🥗 Food Rescued:    {summary.total_food_rescued_kg:,.1f} kg\n"
        f"🌿 CO₂ Saved:       {summary.total_co2_saved_kg:,.1f} kg\n"
        f"💧 Water Saved:     {summary.total_water_saved_liters:,.0f} L\n"
        f"🍽️  Meals Provided:  {summary.total_meals_equivalent:,.0f}\n"
        f"🌳 Trees Equivalent: {summary.trees_equivalent:,.1f} trees/year\n"
        f"📦 Listings Rescued: {summary.total_listings_rescued}\n"
        f"{'─' * 40}"
    )
