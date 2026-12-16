# Data and units

## Frozen inputs

The analysis uses ten separate calendar quarters from 2024Q2 to 2026Q3. Select nominal-coupon liquidity support, a nonmissing accepted total, and settlement during the window. Include completed zero awards. Aggregate positive accepted amounts by the operation date and Eastern start time. The operations file preserves the zero line count where applicable. Select Treasury auctions by issue date, including pre-quarter auctions that settle during the quarter, and drop bills maturing on or before the close. Table III of the monthly debt statement supplies a reference stock. The fitted curve is the last available observation at or before each close.

| File in data | Unit and fields |
|---|---|
| operations.csv | 102 operations. Local key, date, start time, settlement, original maturity bucket, line count, face in USD and result filename. |
| purchases.csv | 753 strictly positive operation-security awards. Maturity, annual coupon in percent, weighted clean price per USD 100, par in USD. Long means the two buckets 10Y to 20Y and 20Y to 30Y, comprising 301 lines. |
| auctions.csv | 817 issuances. Dated by issue and auction, with maturity, term, type, annual coupon in percent, clean price per USD 100, accrual per USD 1,000, total and SOMA accepted in USD. The zero on a bill is mechanical. A missing note or bond accrual is set to zero only at the dated date. |
| stock.csv | Marketable balances by quarter, class and maturity in millions of USD. Each unmatured security contributes its one reported outstanding balance. TIPS use reported adjusted amounts and floating-rate notes use final maturity. |
| stock_controls.csv | Corresponding five class totals in millions, using unmatured controls where supplied. The Federal Financing Bank and already matured balances are excluded. |
| curve.csv | Quarter-end, date of the Board's staff estimate, six Svensson parameters and 30 continuously compounded zero yields in annual percent for the specification check. The beta parameters are in percentage points and the two decay constants in years. |

The raw download hash for each source is in sources.json. XML hashes cover the original bytes fetched by releases.py. The tabular extracts use UTF-8, a header and a line feed after every record. The open inputs suffice for the complete offline replication.

## Model conventions

The model divides principal by one billion and clean price by 100 before computing the transactions. Coupon periods use actual day counts between contractual dates. Discount and bridge time is actual days over 365.25. The benchmark uses continuous funding at 4 percent. Timing bounds allow independent accumulation between 0 and 8 percent and a price change of 0.0000051 in absolute dollars per dollar of face. For the three lines maturing during the quarter, principal and interim coupons reduce required cash.

All first and second moments are dollar moments. D is the negative first derivative, C is the second derivative, and V is fitted value. W denotes a restriction on principal-weighted average maturity using the stock reference. Uppercase G denotes the sum of principal times years to maturity less the specified reference average times face. In the robust tests the reference is seven years. A suffix such as DWV identifies an exact joint match including settlement cash. "outside" encodes proven infeasibility. All normalized ratios use funding cash unless specified.

## Outputs in results

| File | Interpretation |
|---|---|
| inputs.csv | One row per quarter. Face, consideration, net proceeds, stock and fitted value in USD billions, D and C in corresponding dollar-years and dollar-years squared. Coupon is the annual run rate in billions. minFaceFall is a conservative lower bound on retired face less issued face. |
| frontier.csv | Minimum C difference per dollar, supporting-line slope and intercept, primal cash weights, and reverse problem. min_drop is in years per dollar of duration for D and hours of stock WAM for W. gap_if_outside is the normalized first-moment deficit to the most favorable term. |
| dual.csv | The two slopes common to all quarters and quarter-specific certificates. The last column divides the certified increment by upper cash. |
| annual.csv | Coupon-flow certificate at no reduction in D. Central minimum per dollar, then in millions of USD per year. |
| capacity.csv | Interval for the minimum common cap as a fraction of accepted principal excluding SOMA. The last column reports the corresponding convexity increase per funding dollar. |
| portfolios.csv | Issued face in USD billions and its ratio to non-SOMA awards in each feasible scale problem. Use bases.json for the defining equations, since displayed holdings are rounded. |
| shocks.csv | Thirteen shifts per quarter per exposure, in basis points. Bounds already include the interpolation allowance on issued convexity. |
| comparisons.csv | The same endpoint bounds side by side. |
| curves.csv | Five shifts of the base curve, with portfolios reoptimized. A negative robust lower bound alone is inconclusive. A negative central minimum supplies a witness. |
| twists.csv | Term-specific perturbations, adverse endpoints and lower bounds for the two risk restrictions. |
| pool.csv | Brackets on shorter funding dollars per dollar of long funding, observed ratio, full-pool minimum and weights near entry into the feasible region. |
| coupons.csv | Brackets on the fraction of the par coupon, with the upper coupon set to par. Hnn has the minimum coupon and Pnn has the par coupon at nn half-years. The last three columns separately test par or higher, half of par and 90 percent of par or higher. |
| diagram.csv | Per-dollar coordinates of all auction observations and the retired point for 2026Q3. |
| example.csv | Active terms in each central and reverse problem. Each share refers to cash and each amount to face in USD billions. |
| summary.json | Aggregate flow counts and amounts. Summing transactions does not give the outstanding portfolio at a later date. |

Rounded numbers support interpretation. The signs, active-set and comparison checks run before output formatting. A lower bound in a certificate column is rounded down. All model results are conditional on the prescribed counterfactual.
