# D22 stock pricing scope

A LOS `stock_purchase` is scoped to one request and represents required stock
for that request. The local Farm Credit effective interest rate (EIR) includes
its recorded amount; a purchase recorded on a different request is not
automatically included. [12 CFR 617.7110](https://www.law.cornell.edu/cfr/text/12/617.7110)
addresses stock purchased in connection with a loan and new stock on a later
loan. The existing LOS record does not prove when stock was purchased or that
it is still held. An empty request-local list establishes neither existing
ownership nor that no new purchase occurred.

`tests/services/test_d22_stock_scope.py` uses real local pricing and purchase
records. It checks that a different request's $1,000 purchase does not enter
the selected request's EIR inputs and that a recorded $1,000 current-request
purchase changes the rate after repricing. The test does not label the prior
purchase as current holdings. A separately recorded planned shared $1.01 stock
cost on $100,000 and $300,000 requests allocates $0.25 and $0.76 under the
configured principal-based policy, reconciles to the cent, and does not reach
a third request. A planned group is not evidence of actual co-closing.

The group writer and current-share reader check the active allocation
method against the authenticated release on a bound database. Missing or
changed policy holds new groups and prevents old shares from appearing as
current. The stored group still provides its historical allocation record.
An unbound legacy database continues to check the local parameter version.

When a request-local stock purchase is added after pricing, the current-rate
reader recomputes against the current scoped costs and withholds the stored
rate if it no longer matches. A recorded stock purchase with no amount also
holds the current EIR for review. Historical stored pricing is retained;
normal repricing is required to update it. This does not prove a complete
inventory of stock or charges from the absence of records, nor independently
verify a stock purchase.

Farm Credit EIR and the Regulation Z APR or HPML spread have different inputs
and meanings. The released exchange has no registered comparable stock-cost
or EIR scope, and the current source records cannot establish current holdings
or a dated stock purchase. No ATR/HPML match or legal APR is claimed from this
witness. The illustrative EIR calculation assumes redemption at the last
payment; that assumption is not a guarantee of redemption.

Run the local checks with `python3 scripts/dev.py test
 tests/services/test_d22_stock_scope.py tests/services/test_pricing.py
 tests/services/test_a13_shared_eir.py tests/notices/test_n04_n11.py -q`.
