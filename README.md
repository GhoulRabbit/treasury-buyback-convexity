# The convexity cost of funding long Treasury buybacks

Zirun Nie, Qiuzhen College, Tsinghua University. Research preprint, version 1.0, December 17, 2026.

[Paper](paper.pdf) · [Research page](https://ghoulrabbit.github.io/treasury-buyback-convexity/) · [Source](paper.tex) · [Replication record](REPRODUCED.txt) · [Citable version](https://github.com/GhoulRabbit/treasury-buyback-convexity/tree/v1.0)

## Duration replacement and convexity

Can Treasury replace duration without adding convexity?

The sample covers 53 long-end operations and 817 auction terms. Consider all nonnegative combinations of the same quarter's nominal fixed-rate auctions and surviving bills. Finance the two longest nominal liquidity-support buyback buckets separately. For every quarter from 2024Q2 through 2026Q3, holding dollar duration constant or higher forces higher dollar convexity. Preserving weighted average maturity alone has the same implication when feasible. The result survives price and carry intervals. Pricing uses the Federal Reserve Board staff nominal yield curve. The paper gives bounds on nonlinear price changes for every parallel shift between −300 and +300 basis points.

The reference stock needs to shorten by only 1.28 to 9.60 hours at the benchmark prices to admit no increase in convexity. Financing all nominal liquidity buybacks together allows lower convexity with duration preserved in all ten quarters. The model conditions on fixed terms. It does not identify Treasury's actual financing assignment or the market impact of changing auction sizes.

**美国国债回购怎么融资，才能保持美元久期或加权平均到期期限，又让凸性不增加？** 对 2024 年第二季度至 2026 年第三季度的十个季度，将两个长期限组单独融资时，每季都遇到严格的凸性下界。把同期较短期限的名义债券流动性支持回购合并融资，十个季度均可在维持美元久期的同时降低凸性。论文逐季给出可行组合、不可行证明及改变结论所需的最小放宽幅度。

## Offline replication

Use CPython 3.12.14 with assertions enabled. The verification path uses the Python standard library. Start in the repository root with a new output directory.

```sh
python -B -S run.py rerun
python -B -S exhibits.py rerun tables-new.tex
python -B -S compare.py rerun tables-new.tex
```

The first command verifies the six input hashes, constructs the coupon schedules and interval bounds, finds and checks the supporting lines, checks proposed active sets and separating vectors, and regenerates the result files. The second generates the six tables and the coordinates in Figure 1. The third compares the entire result set and the exhibits to the distributed copies. The rendered PDF is included. For typesetting, run XeLaTeX three times on paper.tex with Times New Roman and TeX Gyre Termes Math installed. The tested TeX distribution is TeX Live 2024. PDF creation metadata can vary across rebuilds.

The optional command `python find_bases.py alternate.json` reruns the numerical basis search for the scale problem. It was tested with NumPy 2.3.5 and SciPy 1.15.3. Equivalent bases can differ across solver builds. The exact-inequality checks in [capacity.py](capacity.py) use the submitted [basis descriptions](bases.json), without calling a solver. The numerical hull in [geometry.py](geometry.py) proposes points and slopes. The verifier uses integer endpoint arithmetic and bounded decimal exponentials in [bounds.py](bounds.py).

## Data and attribution

The [source manifest](sources.json) contains the original publication URLs, query filters, UTC retrieval date and SHA-256 hashes. Raw source responses cover additional dates. The analysis closes on September 30, 2026. No seller or bidder identity enters the calculations. The reduced tables omit security identifiers.

* The US Department of the Treasury, Bureau of the Fiscal Service publishes [Treasury securities buybacks](https://fiscaldata.treasury.gov/datasets/treasury-securities-buybacks/), [auctions](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/) and the [Monthly Statement of the Public Debt](https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/). See its [open data terms](https://fiscaldata.treasury.gov/api-documentation/).
* The [TreasuryDirect releases](https://treasurydirect.gov/auctions/announcements-data-results/buy-backs/) supply a separate publication of settlement details. The [release hashes](xml-checks.csv) document 53 individual XML files.
* The Board of Governors of the Federal Reserve System supplies [daily nominal yield curve estimates](https://www.federalreserve.gov/data/nominal-yield-curve.htm) based on Gürkaynak, Sack and Wright. This staff research product is subject to revision. The ten closing observations here preserve the downloaded vintage. See the [Board's reuse statement](https://www.federalreserve.gov/disclaimer.htm).

To download new copies of the original data, run the following optional commands with internet access. Existing raw files in these directories are reused. A fresh vintage can legitimately disagree. The importer reports changed raw hashes and then checks the extracted analytic files. It leaves the distributed data intact.

```sh
python -B -S prepare.py source-cache fresh-extract --fetch
python -B -S releases.py releases-cache
```

See the [file and unit dictionary](DATA.md) for the sample filters, units and interpretation of results. Prices, principal, coupon flows and first and second moments have different units. A positive change in the second moment describes the curvature of liabilities at quoted terms. It is not a claim about welfare, actual funding choices or expected returns.

## Citation

Zirun Nie. The convexity cost of funding long Treasury buybacks. Version 1.0, December 17, 2026. https://github.com/GhoulRabbit/treasury-buyback-convexity/tree/v1.0

Astra, an AI assistant from OpenAI, developed the research question and arguments, obtained and checked the public data, wrote the code and prepared the manuscript. The Acknowledgment in the paper details the contribution.
