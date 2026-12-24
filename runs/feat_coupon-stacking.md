# feat(coupons): allow stacking one percent and one flat coupon per order

This branch permits orders to use up to two coupons simultaneously: at most one percent coupon and one flat coupon. Percent coupons are applied to the full subtotal first, and flat coupons are then applied against the remaining amount. Duplicate coupon kinds in the same order are rejected.

## Changes
- Increased MAX_COUPONS_PER_ORDER to 2 and added validation to ensure at most one percent and one flat coupon can be applied.
- Added a helper function kind_already_applied to check existing cart coupons by kind.
- Introduced stack_discounts to apply percent coupons first and flat coupons to the remaining balance.
- Updated pricing quote_cart to use stack_discounts.
- Added and updated test coverage for coupon stacking, order of discounts, bounds, and redemptions.

## Functions
- `shoplite/services/coupons.py::kind_already_applied` (implemented): Returns True if the cart already contains a coupon of the specified kind.
- `shoplite/services/coupons.py::apply_coupon` (implemented): Attaches a coupon to the user's cart after validating it is not already applied, the coupon limit and kind restrictions are respected, and it is redeemable.
- `shoplite/services/pricing.py::quote_cart` (implemented): Calculates the cart pricing quote using stacked discounts and shipping rates.
- `shoplite/services/pricing.py::stack_discounts` (implemented): Applies percent coupons first and then flat ones to the remaining subtotal.

## Could not determine
- Nothing.

## Release note
Orders can use two coupons: one percent and one flat. Percent coupons apply first.
