# Data

This folder has the data behind the visualization:

- `raw/`: the original files, exactly as downloaded
- `processed/`: the cleaned data the website loads, made by `prepare_data.py`
- `prepare_data.py`: the script that turns `raw/` into `processed/`

## 1. Data we use

| File in `raw/` | What it is | Source | Used for |
|---|---|---|---|
| `owid_co2.csv` | CO₂ and greenhouse gas emissions dataset: 56,269 rows, 79 columns, 259 countries and regions, 1750–2025 | [Our World in Data](https://catalog.ourworldindata.org/emissions/owid_co2/), version **2026-12-18**. It combines the Global Carbon Budget 2026 (CO₂), Jones et al. (methane, nitrous oxide, contribution to warming), UN population and Maddison Project GDP data. License: CC BY 4.0 | all emission, population and GDP values |
| `owid_co2_codebook.csv` | description and unit of every column of the dataset above | Our World in Data | reference for the column meanings and units in section 3 (not read by the script) |
| `continents.csv` | continent of each country | [Our World in Data – Continents according to Our World in Data](https://ourworldindata.org/grapher/continents-according-to-our-world-in-data) | the `continent` column |

### How to download the same files

Save the files in `data/raw/` with exactly the names above.

| File | Download link | Note |
|---|---|---|
| `owid_co2.csv` | https://catalog.ourworldindata.org/garden/emissions/2026-12-18/owid_co2/owid_co2.csv | Use this versioned link. The "latest" link on the OWID page changes when OWID updates the data. |
| `owid_co2_codebook.csv` | https://catalog.ourworldindata.org/emissions/owid_co2/owid_co2.codebook.csv | The browser saves it as `owid_co2.codebook.csv`. Rename it. |
| `continents.csv` | https://ourworldindata.org/grapher/continents-according-to-our-world-in-data.csv?v=1&csvType=full&useColumnShortNames=true | Use the full link. `useColumnShortNames=true` gives the column names the script expects (`entity`, `code`, `year`, `owid_region`). The Download button on the OWID chart page gives different names. |

## 2. Preprocessing steps

`prepare_data.py` runs these steps in order.

| Step | What we do | Why | Result |
|---|---|---|---|
| 1. Load | Read `owid_co2.csv` | | 56,269 rows, 259 countries and regions |
| 2. Select data: countries | Remove rows without an ISO country code: World, continents, income groups, "International shipping", "Kuwaiti Oil Fires", ... Kosovo has no ISO code in this dataset, so we give it OWID's own code `OWID_KOS` instead of removing it. | Aggregates would be counted twice and can't be shown as one country. | 48,481 rows, 224 countries |
| 2. Select data: places without data | Remove Antarctica and Christmas Island: no population, and their CO₂ is 0 or almost 0 in 1990–2024 | Nothing to show for them | 48,030 rows, 222 countries |
| 2. Select data: years and columns | Keep 1990–2024 and the 16 variables we need (listed below) | Consumption and trade CO₂ start in 1990. For 2025, only CO₂, land-use CO₂ and population are available. | 7,770 rows, 222 countries |
| 3. Placeholder values | Make values missing that are not real measurements (see below) | A 0 would be shown as "balanced trade" or "no emissions" | 62 rows changed |
| 4. New columns: GDP per capita | Add `gdp_per_capita = gdp / population` | Needed for task D3 (wealth vs. emissions) and not in the dataset | |
| 4. New columns: continent | Join `continents.csv` on the ISO code | Group and colour countries by continent | 0 countries without a continent |
| 5. Checks | Stop with an error if any check fails (see below) | Catch mistakes, also when the script changes later | all checks pass |
| 6. Round and save | Round the values and write `climate_data.csv` | A smaller file for the browser | `climate_data.csv` (1.1 MB) |

**Placeholder values in step 3.** These values are in the source, but they are not real measurements: they fill a gap or only cover part of the emissions.

| Rows | What the source has | Why it is a placeholder | What we make missing |
|---|---|---|---|
| Belgium, Luxembourg 1990–1998; South Africa, Botswana 1990–1999; Namibia 1991–1999 (47 rows) | consumption CO₂ = production CO₂, so trade CO₂ = 0 | Before 1999, Belgium and Luxembourg reported their trade together. Before 2000, South Africa, Botswana and Namibia reported theirs together as a customs union ([UN Comtrade](https://comtradeapi.un.org/files/v1/app/publicationfiles/2003/VolII2003.pdf)). Consumption CO₂ is calculated from data on trade between countries ([Peters et al. 2011](https://doi.org/10.1073/pnas.1006388108)). The source doesn't explain these zeros. Our conclusion: without separate trade data, it used production as consumption. Non-zero trade values start exactly when separate reporting starts (Belgium 1999: +56 Mt). | consumption CO₂, consumption CO₂ per capita, trade CO₂, trade share |
| East Timor 1994–1997, Kosovo 1994–1999 (10 rows) | CO₂ = 0 | Only gas flaring has a value (0); coal and oil are empty. In the UN energy data, East Timor is part of Indonesia until 2001 and Kosovo is part of Serbia and Montenegro until 1999 ([UN country notes](https://data.un.org/_Docs/Energy_Statistics_Database_notes_UNdata.pdf)). | CO₂, CO₂ per capita |
| East Timor 1998–2001 (4 rows) | CO₂ from gas flaring only | Same reason: oil only has values from 2002, so the total is too low | CO₂, CO₂ per capita |
| Namibia 1990 (1 row) | consumption CO₂ = 0, no production value | Production data only starts in 1991, and 0 is not plausible. We found no source that explains it. | consumption CO₂, consumption CO₂ per capita |

These countries and years are listed by hand in the script. We found them by looking for zeros and for consumption values equal to production, and then checked the reasons. Only the cells are emptied; the rows and all other values stay.

**Checks in step 5** (run on the unrounded values):

- exactly 7,770 rows (222 countries × 35 years)
- no duplicate rows for the same country and year (checked by ISO code and by name)
- the years are exactly 1990–2024
- every country has a continent
- every row has a population
- no negative values in population, GDP, CO₂, consumption CO₂, methane or nitrous oxide
- no placeholder zeros left in CO₂, consumption CO₂ or trade CO₂

**What we don't do:**

- **We don't remove countries or years because a value is missing.** Missing values stay empty, and the views should show "no data". Removing them would hide countries; for example, about half of the countries have no consumption-based data.
- **We don't fill in missing values,** for example by interpolation or estimation. The only values we change are the placeholders above, and we make them missing; we never replace them with a number.

**Rounding:**

| Values | Decimals |
|---|---|
| Mt values | 4 |
| per-capita values (t/person) | 3 |
| `trade_co2_share` | 2 |
| temperature changes | 9 |
| population, GDP and GDP per capita | whole numbers |

## 3. Output (`processed/`)

| File | Contents |
|---|---|
| `climate_data.csv` | one row per country and year: 222 countries × 35 years (1990–2024) = 7,770 rows. Missing values are empty cells; `d3.csv(file, d3.autoType)` turns them into `null`. |

### Columns of `climate_data.csv`

| Column | Unit | Meaning | Missing |
|---|---|---|---|
| `iso_code` | | ISO 3166 alpha-3 country code (Kosovo: `OWID_KOS`) | 0% |
| `country`, `continent`, `year` | | country name, continent, year | 0% |
| `population` | people | population | 0% |
| `gdp` | international-$, 2011 prices | gross domestic product, adjusted for inflation and price differences. **Ends in 2022.** | 30% |
| `gdp_per_capita` | international-$, 2011 prices, per person | `gdp / population`, calculated by us. **Ends in 2022.** | 30% |
| `co2` | Mt | production-based CO₂ from fossil fuels and industry | 2% |
| `co2_per_capita` | t/person | production-based CO₂ per person | 2% |
| `consumption_co2` | Mt | consumption-based CO₂ (production adjusted for trade) | 47% |
| `consumption_co2_per_capita` | t/person | consumption-based CO₂ per person | 47% |
| `trade_co2` | Mt | `consumption_co2 − co2`. Positive = net **importer** of emissions, negative = net **exporter** | 47% |
| `trade_co2_share` | % | `trade_co2` as a percentage of `co2` | 47% |
| `land_use_change_co2` | Mt | CO₂ from land-use change. Can be negative: the land absorbs more than it releases | 11% |
| `methane` | Mt CO₂e (GWP100) | methane emissions, including land use | 10% |
| `nitrous_oxide` | Mt CO₂e (GWP100) | nitrous oxide emissions, including land use | 9% |
| `total_ghg` | Mt CO₂e (GWP100) | all greenhouse gases, including land use | 10% |
| `temperature_change_from_co2`, `_ch4`, `_n2o`, `_ghg` | °C | the country's contribution to global warming from each gas | 4–9% |

### Why are so many values missing?

The percentages above count table cells, so a very small country counts as much as China. Most countries without data are small, and the countries with data cover most of the world's people and emissions:

| In 2022 | Countries with data | Share of population | Share of CO₂ |
|---|---|---|---|
| GDP | 164 of 222 | 99% | >99% |
| Consumption and trade CO₂ | 120 of 222 | 91% | 97% |

- **GDP (30% missing):** 58 countries have no GDP data in the source, and the data ends in 2022.
- **Consumption and trade CO₂ (47% missing):** 102 countries have no data in the source, because [not all countries have good enough trade data](https://ourworldindata.org/grapher/consumption-co2-emissions).
- **Limitation:** the gaps are not random. Only 26 of 57 African countries and territories have consumption data, and some larger emitters such as Iraq and Algeria are missing. The consumption views therefore don't represent all countries equally.

The website shows these countries as "no data", never as 0.

### Coverage

| Variable | Years | Countries with data in 2022 |
|---|---|---|
| population | 1990–2024 | 222 |
| co2, co2_per_capita | 1990–2024 | 219 |
| consumption_co2, consumption_co2_per_capita, trade_co2, trade_co2_share | 1990–2024 | 120 |
| gdp, gdp_per_capita | 1990–**2022** | 164 |
| land_use_change_co2 | 1990–2024 | 197 |
| methane, nitrous_oxide, total_ghg | 1990–2024 | 199–201 |
| temperature_change_from_* | 1990–2024 | 201–214 |

**Important for the views:**

- **GDP ends in 2022.** Anything that uses GDP per capita can only show 1990–2022.
- **Consumption-based and trade data exist for only 120 countries** (114 in 1990–1998, 116 in 1999, 119–120 from 2000). Many countries in Africa and small island states have no consumption data.
