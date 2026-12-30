# refactor(reports): split reports service into a package by area

Refactored the monolithic reports service into a `shoplite.services.reports` package split into `sales` and `stock` modules. Re-exported report functions from the package init file for clean imports.

## Changes
- Moved sales report functions (`sales_summary`, `top_products`) into `shoplite.services.reports.sales`
- Moved stock report function (`low_stock`) into `shoplite.services.reports.stock`
- Created `shoplite.services.reports` package with an `__init__.py` re-exporting `low_stock`, `sales_summary`, and `top_products`

## Functions
- `shoplite/services/reports/sales.py::sales_summary` (implemented): Calculates orders, revenue, discounts, and average order value between two dates.
- `shoplite/services/reports/sales.py::top_products` (implemented): Returns best-selling products by units between two dates up to a given limit.
- `shoplite/services/reports/stock.py::low_stock` (file does not parse): Returns active products with sellable stock at or below the threshold.

## Could not determine
- shoplite/services/reports/stock.py
- shoplite/services/reports/stock.py does not parse, so its functions could not be read

## Release note
No user-visible change.
