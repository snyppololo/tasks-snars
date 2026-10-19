import pandas as pd

data = pd.read_csv("votes.csv")

#Edges generation file
data = data[data["year"]==2023].reset_index(drop=True)
to_drop = ["year", "round", "from_country", "to_country", "tele_points", "jury_points"]
data = data.drop(columns=to_drop)
data = data.rename(columns={"from_country_id": "source", "to_country_id": "target", "total_points": "weight"})
data = data[data["weight"]>0]
data.to_csv("votes2023-edges.csv", index=False)

#Nodes generation file
added = set()
# Mapping of ISO-2, ISO-3, and common Eurovision country codes to full country names
EUROVISION_COUNTRY_CODES = {
    # Albania
    "AL": "Albania", "ALB": "Albania",
    # Andorra
    "AD": "Andorra", "AND": "Andorra",
    # Armenia
    "AM": "Armenia", "ARM": "Armenia",
    # Australia
    "AU": "Australia", "AUS": "Australia",
    # Austria
    "AT": "Austria", "AUT": "Austria",
    # Azerbaijan
    "AZ": "Azerbaijan", "AZE": "Azerbaijan",
    # Belarus
    "BY": "Belarus", "BLR": "Belarus",
    # Belgium
    "BE": "Belgium", "BEL": "Belgium",
    # Bosnia and Herzegovina
    "BA": "Bosnia and Herzegovina", "BIH": "Bosnia and Herzegovina",
    # Bulgaria
    "BG": "Bulgaria", "BGR": "Bulgaria", "BUL": "Bulgaria",
    # Croatia
    "HR": "Croatia", "HRV": "Croatia", "CRO": "Croatia",
    # Cyprus
    "CY": "Cyprus", "CYP": "Cyprus",
    # Czech Republic / Czechia
    "CZ": "Czech Republic", "CZE": "Czech Republic", "CZECHIA": "Czech Republic",
    # Denmark
    "DK": "Denmark", "DNK": "Denmark", "DEN": "Denmark",
    # Estonia
    "EE": "Estonia", "EST": "Estonia",
    # Finland
    "FI": "Finland", "FIN": "Finland",
    # France
    "FR": "France", "FRA": "France",
    # Georgia
    "GE": "Georgia", "GEO": "Georgia",
    # Germany
    "DE": "Germany", "DEU": "Germany", "GER": "Germany",
    # Greece
    "GR": "Greece", "GRC": "Greece", "GRE": "Greece",
    # Hungary
    "HU": "Hungary", "HUN": "Hungary",
    # Iceland
    "IS": "Iceland", "ISL": "Iceland", "ICE": "Iceland",
    # Ireland
    "IE": "Ireland", "IRL": "Ireland",
    # Israel
    "IL": "Israel", "ISR": "Israel",
    # Italy
    "IT": "Italy", "ITA": "Italy",
    # Latvia
    "LV": "Latvia", "LVA": "Latvia", "LAT": "Latvia",
    # Lithuania
    "LT": "Lithuania", "LTU": "Lithuania",
    # Luxembourg
    "LU": "Luxembourg", "LUX": "Luxembourg",
    # Malta
    "MT": "Malta", "MLT": "Malta",
    # Moldova
    "MD": "Moldova", "MDA": "Moldova",
    # Monaco
    "MC": "Monaco", "MCO": "Monaco", "MON": "Monaco",
    # Montenegro
    "ME": "Montenegro", "MNE": "Montenegro",
    # Morocco
    "MA": "Morocco", "MAR": "Morocco",
    # Netherlands
    "NL": "Netherlands", "NLD": "Netherlands", "NED": "Netherlands",
    # North Macedonia
    "MK": "North Macedonia", "MKD": "North Macedonia", "FYROM": "North Macedonia",
    # Norway
    "NO": "Norway", "NOR": "Norway",
    # Poland
    "PL": "Poland", "POL": "Poland",
    # Portugal
    "PT": "Portugal", "PRT": "Portugal", "POR": "Portugal",
    # Romania
    "RO": "Romania", "ROU": "Romania", "ROM": "Romania",
    # Russia
    "RU": "Russia", "RUS": "Russia",
    # San Marino
    "SM": "San Marino", "SMR": "San Marino",
    # Serbia
    "RS": "Serbia", "SRB": "Serbia",
    # Serbia and Montenegro (historical participant)
    "CS": "Serbia and Montenegro", "SCG": "Serbia and Montenegro",
    # Slovakia
    "SK": "Slovakia", "SVK": "Slovakia",
    # Slovenia
    "SI": "Slovenia", "SVN": "Slovenia", "SLO": "Slovenia",
    # Spain
    "ES": "Spain", "ESP": "Spain",
    # Sweden
    "SE": "Sweden", "SWE": "Sweden",
    # Switzerland
    "CH": "Switzerland", "CHE": "Switzerland", "SUI": "Switzerland",
    # Turkey
    "TR": "Turkey", "TUR": "Turkey",
    # Ukraine
    "UA": "Ukraine", "UKR": "Ukraine",
    # United Kingdom
    "GB": "United Kingdom", "GBR": "United Kingdom", "UK": "United Kingdom",
    # Yugoslavia (historical participant)
    "YU": "Yugoslavia", "YUG": "Yugoslavia",
    # World (public vote)
    "WLD": "World"
}

def get_country_name(code: str) -> str:
    """Return full country name given an ISO or dataset-specific country code."""
    normalized_code = str(code).strip().upper()
    return EUROVISION_COUNTRY_CODES.get(normalized_code, normalized_code)

data2 = pd.read_csv("votes2023-edges.csv")
data2 = data2.rename(columns={"source": "id"})
nation_codes = data2["id"].unique()
nodes_df = pd.DataFrame()
nodes_df["id"] = nation_codes
nodes_df["label"] = nodes_df["id"].map(get_country_name)
nodes_df.to_csv("votes2023-nodes.csv", index=False)


