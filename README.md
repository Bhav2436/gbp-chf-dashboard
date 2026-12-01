# GBP/CHF International Finance Dashboard

A Streamlit research dashboard for sterling against the Swiss franc. GBP/CHF gives the number of Swiss francs one pound buys. A higher quote means sterling has appreciated.

## Run locally

Use Python 3.12. Open a terminal in the folder containing `app.py`.

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on macOS/Linux.

```sh
python -m pip install -r requirements.txt
python verify.py
python -m streamlit run app.py
```

Open the local address printed by Streamlit. The app reads the submitted snapshot from disk and works without FRED credentials or live data requests.

## Publish on Streamlit Community Cloud

1. Sign in to GitHub. Create a public repository named `gbp-chf-dashboard`.
2. Extract the submission ZIP. Put the **contents** of the project at the repository root. Include the hidden `.streamlit` directory and the entire `data` folder. Commit to `main`. The repository should show `app.py` alongside `requirements.txt`.
3. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) and authorize access to that repository. Choose **Create app**, then **Yup, I have an app**.
4. Select your repository, branch `main`, and main file `app.py`. Under **Advanced settings**, select Python 3.12. Leave secrets empty. Choose an available app subdomain and select **Deploy**.
5. Once the app loads, choose **Share** and enable public access if prompted. Copy the assigned HTTPS address. Open it in a signed-out browser and switch trade direction to check the public deployment. Submit that verified address.

[Community Cloud deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## Submission contents

| File | Use |
|---|---|
| `data/dataset.xlsx` | Frozen data extract. Monthly panel with calculated fields, source mappings, original daily FX and original monthly macro inputs on four worksheets. |
| `data/monthly.csv` | 322 calendar month ends from January 2000 through October 2026. Default PPP anchor and both carry indexes. |
| `data/raw/*.csv` | Six unmodified FRED graph downloads, including earlier history for lags. |
| `data/sources.csv` | Source IDs, units, providers, frequency, retrieval date, coverage and links. |
| `methodology.pdf` | Two-page formula, data and limitations note. |
| `presentation.md` | Three-minute narration and chart cues using the default sample. |
| `model.py`, `app.py`, `verify.py` | Calculations, interactive interface and reproducibility checks. |

## Read the data

The source snapshot was retrieved on 30 November 2026. The FX input includes November observations through the 20th. The panel stops at October, the last completed month. Each tab uses available pairs without filling missing prices or rates. January 2000 is the default PPP anchor. Selecting a later anchor suppresses earlier implied values. The chart date filter rebases the carry index at its first eligible entry and refits the Fisher regression. UIP realization dates inside the window can have forecast origins before its start.

| Monthly field | Interpretation |
|---|---|
| `month_end`, `fix_date` | Calendar period end and last day that both USD legs had quotes. |
| Six FRED IDs | Selected same-day FX legs and original reference-month CPI/rates. |
| `spot`, `ppp`, `misalignment_pct` | Actual CHF per GBP, implied quotation, and percentage deviation. |
| `uk_inflation_pct`, `ch_inflation_pct` | Trailing 12-calendar-month CPI changes. |
| `yield_gap_pp`, `inflation_proxy_pp`, `fisher_gap_pp` | UK minus Swiss rates, two-month-lagged inflation spread and their difference. |
| `spot_yoy_pct`, `actual_3m_pct` | Annual and quarterly spot changes ending in the row month. |
| `uk_gross_3m`, `ch_gross_3m` | Gross accrual factors at origin using two-month-lagged rate observations. |
| `cip_forward`, `uip_origin_pct`, `uip_due_pct` | Theoretical quarterly outright at origin, predicted percentage move at origin, and that forecast aligned to maturity. |
| `long_gbp_pct`, `long_chf_pct` | Quarterly net P&L per 100 units of funding principal at maturity. Monthly rows describe overlapping candidate trades. |
| `carry_index_gbp`, `carry_index_chf` | Index values on the Jan/Apr/Jul/Oct schedule. Suffix names the investment currency. |

The selected-month CSV uses the active PPP base. The separate trade download has the active direction, eligible maturity dates, returns and rebased index. Excel contains the full fixed submission sample.

## Reproduce the snapshot

Run `python model.py --as-of 2026-11-30` using the supplied raw files to regenerate the monthly panel and source map. Run `python verify.py` for numerical reconciliation and interactive checks. Model and workbook preserve missing observations as blanks. The workbook is a historical snapshot of the calculated dataset.

To obtain a subsequent vintage, download each ID from `https://fred.stlouisfed.org/graph/fredgraph.csv?id=SERIES_ID`, preserving the original ID as its filename. Work in a copy, replace all six raw CSVs and pass the actual retrieval date to the model. Rebuild the workbook and update the dated submission materials before distributing a new vintage.

## Interpretation

The PPP result is an anchor-relative comparison. The theoretical CIP forward uses historical funding proxies. Market forward quotes would be required for an empirical CIP test. UIP compares each forecast to its later spot change. Carry assumes quarterly resets, one unit borrowed per unit of equity, zero collateral yield and no trading costs. Latest-vintage data, benchmark transitions and unavailable executable or timestamped quotes limit claims about investability. The Fisher panel uses trailing inflation as an expectations proxy and measures descriptive association. See the PDF for formulas and timing.

Federal Reserve Board, H.10 Foreign Exchange Rates, and OECD, Main Economic Indicators, via the Federal Reserve Bank of St. Louis. Series-specific FRED URLs and source dates are in the source map.
