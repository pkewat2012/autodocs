# feat(coupons): allow stacking one percent and one flat coupon per order

Updated cart pricing and coupon validation to allow up to two coupons per order, provided they are of different kinds (one percent and one flat). Percent coupons are applied to the subtotal first, and flat coupons are applied to the remaining balance. A helper checks if a coupon kind is already present in the cart.

## Changes
- Increased MAX_COUPONS_PER_ORDER to 2 and added kind-based validation so a cart cannot hold two coupons of the same kind.
- Introduced kind_already_applied helper function to verify existing coupon kinds in the cart.
- Added stack_discounts to sort applied coupons (percent first, then flat) and compute cascading discounts against the remaining subtotal.
- Updated quote_cart to use stack_discounts for calculating cart quote discounts.
- Added test suite coverage for coupon stacking, order of application, discount capping, and redemption logging.

## Functions
- `shoplite/services/coupons.py::kind_already_applied` (implemented): Returns True if the cart already contains an applied coupon of the specified kind.
- `shoplite/services/coupons.py::apply_coupon` (implemented): Attaches a valid coupon to the user's cart if max coupon limits and kind uniqueness rules are satisfied.
- `shoplite/services/pricing.py::quote_cart` (implemented): Computes the price quote for a cart using stacked coupon discounts and shipping rates.
- `shoplite/services/pricing.py::stack_discounts` (implemented): Applies percent coupons first and flat coupons second to the remaining subtotal, returning list of coupon-discount pairs.

## Could not determine
- Nothing.

## Release note
Orders can now use two coupons: one percent and one flat. Percent coupons apply first.
