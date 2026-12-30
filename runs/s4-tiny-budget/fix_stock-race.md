# fix(stock): prevent race conditions and release holds on failed payments

Fixes race conditions during concurrent checkouts by using a single atomic conditional UPDATE for stock reservation. Additionally, stock holds for failed or errored payments are now released immediately instead of waiting for the reservation TTL to expire.

## Changes
- Replaced read-then-write stock checks with an atomic conditional UPDATE (`try_reserve`) to prevent race conditions during concurrent checkouts.
- Released stock holds immediately when a payment fails or encounters a gateway error by calling `release_order_holds` in `record_failed_payment`.
- Updated existing tests to reflect immediate stock release on failed/errored payments and updated metrics expectations.

## Functions
- `shoplite/services/checkout.py::record_failed_payment` (implemented): Releases order stock holds, marks the order as payment failed, and saves the failed payment attempt.
- `shoplite/services/stock.py::try_reserve` (implemented): Attempts to hold units in one conditional UPDATE and returns True if successful, or False if there is not enough stock.
- `shoplite/services/stock.py::reserve_for_order` (implemented): Holds stock for every line of an order using try_reserve, raising OutOfStock if reservation fails.
- `shoplite/services/stock.py::release_order_holds` (implemented): Releases all held stock entries for a given order unless the reservation leak fault is active.

## Could not determine
- Nothing.

## Release note
Fixed checkout race conditions and immediate stock release for failed payments.
