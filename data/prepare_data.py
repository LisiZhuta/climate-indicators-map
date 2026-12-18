from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent
RAW = DATA / "raw"
OUT = DATA / "processed"

START_YEAR, END_YEAR = 1990, 2024

VARIABLES = [
    "population",
    "gdp",
    "co2",
    "co2_per_capita",
    "consumption_co2",
    "consumption_co2_per_capita",
    "trade_co2",
    "trade_co2_share",
    "land_use_change_co2",
    "methane",
    "nitrous_oxide",
    "total_ghg",
    "temperature_change_from_co2",
    "temperature_change_from_ch4",
    "temperature_change_from_n2o",
    "temperature_change_from_ghg",
]
ALL_VARIABLES = VARIABLES + ["gdp_per_capita"]

DECIMALS = {
    "population": 0,
    "gdp": 0,
    "gdp_per_capita": 0,
    "trade_co2_share": 2,
    "temperature_change_from_co2": 9,
    "temperature_change_from_ch4": 9,
    "temperature_change_from_n2o": 9,
    "temperature_change_from_ghg": 9,
}
PER_CAPITA_DECIMALS = 3
DEFAULT_DECIMALS = 4


# 1. load
def load_raw() -> pd.DataFrame:
    return pd.read_csv(RAW / "owid_co2.csv")


# 2. countries, years and columns
def select_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.loc[df.country == "Kosovo", "iso_code"] = "OWID_KOS"
    df = df[df.iso_code.notna()]
    df = df[~df.country.isin(["Antarctica", "Christmas Island"])]
    df = df[df.year.between(START_YEAR, END_YEAR)]
    return df[["iso_code", "country", "year"] + VARIABLES]


# 3. placeholder values
def remove_placeholder_values(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    belgium_luxembourg = df.country.isin(["Belgium", "Luxembourg"]) & (df.year <= 1998)
    southern_africa = df.country.isin(["South Africa", "Botswana", "Namibia"]) & (
        df.year <= 1999
    )
    df.loc[
        belgium_luxembourg | southern_africa,
        [
            "consumption_co2",
            "consumption_co2_per_capita",
            "trade_co2",
            "trade_co2_share",
        ],
    ] = None

    east_timor = (df.country == "East Timor") & (df.year <= 2001)
    kosovo = (df.country == "Kosovo") & (df.year <= 1999)
    df.loc[east_timor | kosovo, ["co2", "co2_per_capita"]] = None

    return df


# 4. new columns: GDP per capita and continent
def add_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["gdp_per_capita"] = df.gdp / df.population

    cont = pd.read_csv(RAW / "continents.csv")
    cont = cont.rename(columns={"code": "iso_code", "owid_region": "continent"})
    df = df.merge(cont[["iso_code", "continent"]], on="iso_code", how="left")

    df = df[["iso_code", "country", "continent", "year"] + ALL_VARIABLES]
    return df.sort_values(["country", "year"]).reset_index(drop=True)


# 5. checks
def check(df: pd.DataFrame) -> None:
    assert len(df) == 222 * 35, "missing or extra rows"
    assert not df.duplicated(["iso_code", "year"]).any(), "duplicate country-year rows"
    assert not df.duplicated(["country", "year"]).any(), (
        "duplicate country names in a year"
    )
    assert df.year.min() == START_YEAR and df.year.max() == END_YEAR, (
        "unexpected year range"
    )
    assert df.continent.notna().all(), (
        f"no continent for: {df[df.continent.isna()].country.unique()}"
    )
    assert df.population.notna().all(), "missing population"
    for col in [
        "population",
        "gdp",
        "co2",
        "consumption_co2",
        "methane",
        "nitrous_oxide",
    ]:
        assert (df[col].dropna() >= 0).all(), f"negative values in {col}"

    sub = df.dropna(subset=["co2", "consumption_co2", "trade_co2"])
    err = (sub.consumption_co2 - sub.co2 - sub.trade_co2).abs()
    assert (err < 0.01 + 0.001 * sub.co2.abs()).all(), (
        "trade_co2 != consumption_co2 - co2"
    )

    sub = df.dropna(subset=["trade_co2", "co2", "trade_co2_share"])
    sub = sub[sub.co2 > 1]
    err = (sub.trade_co2 / sub.co2 * 100 - sub.trade_co2_share).abs()
    assert (err < 0.5).all(), "trade_co2_share != trade_co2 / co2 * 100"

    for col in ["co2", "consumption_co2", "trade_co2"]:
        assert not (df[col] == 0).any(), f"placeholder value 0 left in {col}"

    for total, per_cap in [
        ("co2", "co2_per_capita"),
        ("consumption_co2", "consumption_co2_per_capita"),
    ]:
        sub = df.dropna(subset=[total, per_cap, "population"])
        sub = sub[sub.population > 0]
        err = (sub[total] * 1e6 / sub.population - sub[per_cap]).abs()
        assert (err < 0.01 + 0.01 * sub[per_cap].abs()).all(), (
            f"{per_cap} != {total} / population"
        )


# 6. round and save
def round_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in ALL_VARIABLES:
        default = (
            PER_CAPITA_DECIMALS if col.endswith("_per_capita") else DEFAULT_DECIMALS
        )
        d = DECIMALS.get(col, default)
        df[col] = df[col].round(d)
        if d == 0:
            df[col] = df[col].astype("Int64")
    return df


def main() -> None:
    df = load_raw()
    df = select_data(df)
    df = remove_placeholder_values(df)
    df = add_columns(df)
    check(df)
    df = round_columns(df)

    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "climate_data.csv", index=False)

    print(
        f"All checks passed: {df.iso_code.nunique()} countries, {df.year.min()}-{df.year.max()}, {len(df)} rows"
    )
    print("Wrote data/processed/climate_data.csv")


if __name__ == "__main__":
    main()
