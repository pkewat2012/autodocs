# fix(stock): prevent stock race conditions and release holds on failed payments

This branch fixes concurrent race conditions during stock reservation by utilizing a single conditional UPDATE statement. It also ensures that failed or gateway-timed-out payments immediately release their stock holds rather than waiting for expiration.

## Changes
- Replaced separate read and write checks for inventory reservation with a single conditional UPDATE statement via `try_reserve`.
- Added `release_order_holds` to immediately release inventory holds when a payment fails or encounters a gateway error.
- Updated tests to verify that declined payments immediately restore sellable stock and gateway errors release stock holds.

## Functions
- `shoplite/services/checkout.py::record_failed_payment` (implemented): Mark the order failed and save the payment attempt.
- `shoplite/services/stock.py::try_reserve` (implemented): Hold units in one conditional UPDATE; False if there is not enough stock.
- `shoplite/services/stock.py::reserve_for_order` (implemented): Hold stock for every line of an order, or raise OutOfStock.
- `shoplite/services/stock.py::release_order_holds` (implemented): Give back all of an order's held stock (skipped under the leak fault).

## Could not determine
- Nothing.

## Release note
Fixed checkout race conditions by performing stock reservations in a single conditional database update, and immediately release stock holds on failed or timed-out payments.
