"""Settings for the Quarry Lane distribution centre."""

from .models import Customer, Product

# Shelf life: see docs/stock.md and docs/customers.md.
DEFAULT_MIN_LIFE_DAYS = 7
MIN_RECEIPT_LIFE_DAYS = 14

# Returns: see docs/returns.md.
RETURN_WINDOW_DAYS = 30
RESTOCK_FEE_BP = 1000
RETURNS_QUARANTINE_LOCATION = "QA-01-01"
QUARANTINE_SUFFIX = "-QA"

# The trade counter catalogue used by the command line tool (docs/cli.md).
DEFAULT_PRODUCTS = (
    Product("FLR-16", "Strong white flour 16 kg", 1895, "zero", case_only=True,
            inners_per_case=1),
    Product("OIL-05", "Rapeseed oil 5 l", 1240, "standard", inners_per_case=4,
            reorder_point=40, reorder_qty=120),
    Product("NAP-40", "Paper napkins, pack of 40", 115, "standard", inner_qty=10,
            inners_per_case=6),
    Product("TOM-25", "Chopped tomatoes 2.5 kg tin", 389, "zero", inners_per_case=6,
            reorder_point=60, reorder_qty=180),
    Product("CRM-01", "Single cream 1 l", 245, "zero", perishable=True, inners_per_case=12),
    Product("DET-02", "Kitchen detergent 2 l", 655, "reduced", inners_per_case=6),
)

WALK_IN = Customer("WALKIN", "Trade counter walk-in")
