"""Synthetic test data for the system test. Every person, business, address and number here is made up.

Run me when: I add or change a test persona of the system test.

Rules for this data (see test-cases/README.md, section "Test data"):

- Names are common in central Iowa, but no person or business here is real.
- Towns, counties and ZIP codes are real, so that the territory rules run on real county codes. The street
  names and house numbers are made up.
- Social Security numbers start with 9 and have a middle group from 01 to 49. The Social Security
  Administration never issues such a number, and it is not a valid ITIN.
- Employer identification numbers start with 07. The IRS does not assign that prefix.
- Telephone numbers use 555-01xx, the range kept for fiction. E-mail addresses use example.com.
"""

from __future__ import annotations

# County FIPS codes. The first group is inside the chartered territory (data/reference/territory.csv).
STORY, POCAHONTAS, HAMILTON, GUTHRIE, BOONE, POLK, DALLAS = (
    "19169",
    "19151",
    "19079",
    "19077",
    "19015",
    "19153",
    "19049",
)
WEBSTER, HARDIN, MARSHALL = "19187", "19083", "19127"
# Outside the territory: Johnson County (Iowa City) and Linn County (Cedar Rapids).
JOHNSON, LINN = "19103", "19113"


def addr(line1, city, postal_code, county, address_type="residence"):
    return {
        "address_type": address_type,
        "line1": line1,
        "city": city,
        "state": "IA",
        "postal_code": postal_code,
        "county_fips": county,
    }


# ---------------------------------------------------------------------------------------------------------
# HP-01: a married couple buys a farmhouse on six acres in Colo, Iowa (population about 800).
# Consumer rural home loan, TRID.
# ---------------------------------------------------------------------------------------------------------
LINDQVIST = {
    "borrowers": [
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Marcus J. Lindqvist",
                "tax_id": "912-34-0581",
                "tax_id_type": "ssn",
                "date_of_birth": "1986-09-23",
                "citizenship_status": "us_citizen",
            },
            "role": "applicant",
            "address": addr("2214 Pheasant Run Dr", "Ames", "50010", STORY),
            "income": [("wages", "78450.00")],
            "year_began_farming": None,
        },
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Danielle R. Lindqvist",
                "tax_id": "934-12-7716",
                "tax_id_type": "ssn",
                "date_of_birth": "1988-02-11",
                "citizenship_status": "us_citizen",
            },
            "role": "co_applicant",
            "address": addr("2214 Pheasant Run Dr", "Ames", "50010", STORY),
            "income": [("wages", "41200.00")],
            "year_began_farming": None,
        },
    ],
    "request": {
        "requested_amount": "285000.00",
        "credit_form": "closed_end",
        "product_id": "rural_home",
        "term_months": "360",
        "payment_frequency": "monthly",
    },
    "purposes": [
        {"use_of_proceeds": "purchase_dwelling", "amount": "285000.00", "purpose_class": "personal_family_household"}
    ],
    "collateral": {
        "collateral_type": "dwelling_1_4",
        "hmda_primary_agricultural_use": "N",
        "state": "IA",
        "county_fips": STORY,
        "has_structure": "Y",
        "residential_units": "1",
        "construction_method": "site_built",
        "occupancy": "principal_residence",
    },
    "property_address": {"line1": "31677 Meadowlark Ave", "city": "Colo", "state": "IA", "postal_code": "50056"},
    "population_of_place": "808",
    "census_tract": "19169010100",
    "monitoring": [
        {
            "sex": "male",
            "marital_status": "married",
            "ethnicity": {"categories": ["not_hispanic_or_latino"]},
            "race": {"categories": ["white"]},
        },
        {
            "sex": "female",
            "marital_status": "married",
            "ethnicity": {"categories": ["not_hispanic_or_latino"]},
            "race": {"categories": ["white", "asian"]},
        },
    ],
    "repayment": "Wage income of both applicants",
    "insurable_value": "331000.00",
    "appraisal": {"value": "356000.00", "credential": "state_certified"},
    "appraiser": "Skunk River Valuation Services LLC",
    "note_rate": "6.375",
    "terms": {
        "amount": "285000.00",
        "rate": "6.375",
        "maturity_date": "2057-04-01",
        "first_payment_date": "2027-05-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "1778.03",
    },
    "settlement_agent": "Story County Abstract & Title Co.",
    "hazard": {
        "carrier": "Hawkeye Farmers Mutual Insurance",
        "policy_number": "HO-3-7730418",
        "building_coverage": "331000.00",
    },
    "classification": {
        "gl_account_map": {"loan": "1100"},
        "call_report_category": "RC-C 1.c.(2)(a)",
        "cecl_segment": "residential_real_estate",
        "risk_weight": "50",
    },
}


# ---------------------------------------------------------------------------------------------------------
# HP-02: a family grain operation, organized as an LLC near Rolfe, asks for a 2027 crop-input operating loan.
# Agricultural purpose: Regulation Z does not apply; the Farm Credit EIR disclosure (N-04) does.
# ---------------------------------------------------------------------------------------------------------
HARTWIG = {
    "entity": {
        "party": {
            "party_kind": "legal_entity",
            "entity_type": "llc",
            "legal_name": "Hartwig Prairie Grain, LLC",
            "tax_id": "07-4418273",
            "tax_id_type": "ein",
            "formation_jurisdiction": "us_state",
        },
        "facts": {
            "closely_held": "Y",
            "produces_agricultural_products": "Y",
            "owns_agricultural_land": "Y",
            "farming_posture": "full_time",
            "gross_revenue_prior_fy": "1184500.00",
            "existing_exposure": "612000.00",
            "identity_verification": '{"method": "secretary_of_state_filing", "result": "verified"}',
            "alert_status": "none",
        },
        "address": addr("2871 410th St", "Rolfe", "50581", POCAHONTAS, "headquarters"),
        "gcfi": "1184500.00",
        "income": [("crop_sales", "1096300.00"), ("government_payments", "88200.00")],
    },
    "owners": [
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Karl D. Hartwig",
                "tax_id": "921-07-3354",
                "tax_id_type": "ssn",
                "date_of_birth": "1968-04-30",
                "citizenship_status": "us_citizen",
            },
            "ownership_pct": "0.60",
            "year_began_farming": "1989",
        },
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Brenda K. Hartwig",
                "tax_id": "947-22-1089",
                "tax_id_type": "ssn",
                "date_of_birth": "1970-11-02",
                "citizenship_status": "us_citizen",
            },
            "ownership_pct": "0.40",
            "year_began_farming": "1992",
        },
    ],
    "request": {
        "requested_amount": "425000.00",
        "credit_form": "closed_end",
        "product_id": "operating_line",
        "term_months": "12",
        "payment_frequency": "at_maturity",
    },
    "purposes": [
        {"use_of_proceeds": "operating_inputs", "amount": "385000.00", "purpose_class": "agricultural"},
        {"use_of_proceeds": "working_capital", "amount": "40000.00", "purpose_class": "agricultural"},
    ],
    "collateral": {"collateral_type": "crops", "state": "IA", "county_fips": POCAHONTAS, "has_structure": "N"},
    "repayment": "Sale of the 2027 corn and soybean crop (1,840 acres)",
    "note_rate": "7.250",
    "terms": {
        "amount": "425000.00",
        "rate": "7.250",
        "maturity_date": "2028-03-01",
        "first_payment_date": "2028-03-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "at_maturity",
        "payment_amount": "455810.27",
    },
    "settlement_agent": "Hartwig Prairie Grain, LLC operating account",
    "classification": {
        "gl_account_map": {"loan": "1200"},
        "call_report_category": "RC-C 3",
        "cecl_segment": "agricultural_production",
        "risk_weight": "100",
    },
}


# ---------------------------------------------------------------------------------------------------------
# Builders for the edge cases. Each persona below is a variation on one of the two shapes above.
# ---------------------------------------------------------------------------------------------------------
def person(name, ssn, dob, citizenship="us_citizen"):
    return {
        "party_kind": "individual",
        "legal_name": name,
        "tax_id": ssn,
        "tax_id_type": "ssn",
        "date_of_birth": dob,
        "citizenship_status": citizenship,
    }


def home_buyer(name, ssn, dob, wages, street, city, postal, county, amount, value, population, rate="6.375", **extra):
    """One consumer who buys a rural home. Returns a persona in the shape of LINDQVIST."""
    p = {k: v for k, v in LINDQVIST.items()}
    p["borrowers"] = [
        {
            "party": person(name, ssn, dob),
            "role": "applicant",
            "address": addr(street, city, postal, county),
            "income": [("wages", wages)],
        }
    ]
    p["request"] = {**LINDQVIST["request"], "requested_amount": amount}
    p["purposes"] = [
        {"use_of_proceeds": "purchase_dwelling", "amount": amount, "purpose_class": "personal_family_household"}
    ]
    p["collateral"] = {**LINDQVIST["collateral"], "county_fips": county}
    p["property_address"] = {"line1": street, "city": city, "state": "IA", "postal_code": postal}
    p["population_of_place"] = population
    p["appraisal"] = {"value": value, "credential": "state_certified"}
    p["insurable_value"] = value
    p["note_rate"] = rate
    p["terms"] = {**LINDQVIST["terms"], "amount": amount, "rate": rate}
    p.update(extra)
    return p


def farmer(name, ssn, dob, began, street, city, postal, county, gcfi, exposure="0.00", **facts):
    """One individual farmer as the applicant of an agricultural loan."""
    return {
        "party": person(name, ssn, dob),
        "facts": {
            "produces_agricultural_products": "Y",
            "owns_agricultural_land": "Y",
            "farming_posture": "full_time",
            "year_began_farming": began,
            "existing_exposure": exposure,
            "identity_verification": '{"method": "drivers_license", "result": "verified"}',
            "alert_status": "none",
            **facts,
        },
        "address": addr(street, city, postal, county),
        "gcfi": gcfi,
    }


def ag_loan(entity, amount, purposes, product="operating_line", term="12", collateral=None, rate="7.250", **extra):
    p = {
        "entity": entity,
        "owners": [],
        "request": {
            "requested_amount": amount,
            "credit_form": "closed_end",
            "product_id": product,
            "term_months": term,
            "payment_frequency": "annual" if product != "operating_line" else "at_maturity",
        },
        "purposes": purposes,
        "collateral": collateral,
        "repayment": "Net farm income of the operation",
        "note_rate": rate,
        "terms": {
            "amount": amount,
            "rate": rate,
            "maturity_date": "2028-03-01",
            "first_payment_date": "2028-03-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "annual",
            "payment_amount": amount,
        },
    }
    p.update(extra)
    return p


def ag(use, amount, cls="agricultural"):
    return {"use_of_proceeds": use, "amount": amount, "purpose_class": cls}


# EC-01, EC-07, EC-08: a nurse buys a small house in Slater.
HALVORSON = home_buyer(
    "Jessica M. Halvorson",
    "918-40-2265",
    "1993-07-19",
    "68900.00",
    "407 Greene St",
    "Slater",
    "50244",
    STORY,
    "198500.00",
    "221000.00",
    "1639",
)
# EC-02: a couple buys an acreage near Woodward. Priced at the HPML line.
CASTANEDA = home_buyer(
    "Luis A. Castañeda",
    "927-15-6043",
    "1984-12-03",
    "71250.00",
    "1720 J Ave",
    "Woodward",
    "50276",
    DALLAS,
    "176000.00",
    "214000.00",
    "1024",
    rate="8.050",
)
# EC-13: a house on the Des Moines River bottom near Stratford, in flood zone AE.
OYEN = home_buyer(
    "Brian T. Oyen",
    "903-28-7712",
    "1979-05-27",
    "96400.00",
    "2295 Riverside Rd",
    "Stratford",
    "50249",
    HAMILTON,
    "400000.00",
    "462000.00",
    "703",
    flood={"flood_zone": "ae", "in_sfha": "Y", "community_participates": "Y"},
)
# EC-14: an application around Independence Day 2027 (Sunday, observed Monday 2027-07-05).
KIM_DELGADO = home_buyer(
    "Rachel S. Kim-Delgado",
    "936-04-5518",
    "1990-10-08",
    "83700.00",
    "105 Main St",
    "Kelley",
    "50134",
    STORY,
    "212000.00",
    "248000.00",
    "309",
    expected_closing_date="2027-07-30",
)
# EC-19: names with marks, an apostrophe and a hyphen.
NGUYEN = home_buyer(
    "Nguyễn Thị Hương",
    "949-31-0627",
    "1987-01-30",
    "58300.00",
    "88 Elm St",
    "Maxwell",
    "50161",
    STORY,
    "151000.00",
    "169500.00",
    "891",
)
OBRIEN = person("Seán P. O'Brien-Müller", "915-46-3390", "1982-03-17")

# EC-03: a young farmer on his 36th birthday. Not "beginning" (began 2009) and not "small" (income over the limit).
BRANDT = ag_loan(
    farmer("Cody J. Brandt", "924-19-8806", "1991-06-15", "2009", "1543 X Ave", "Ogden", "50212", BOONE, "412000.00"),
    "86500.00",
    [ag("machinery_equipment", "86500.00")],
    product="equipment_term",
    term="60",
    collateral={"collateral_type": "equipment", "state": "IA", "county_fips": BOONE, "has_structure": "N"},
    repayment="Net farm income: corn, soybeans and custom harvesting",
)
# EC-04: a large grain and feed corporation near the lending limit (base 200,000,000; limit 15 percent).
TWIN_RIVERS = ag_loan(
    {
        "party": {
            "party_kind": "legal_entity",
            "entity_type": "corporation",
            "legal_name": "Twin Rivers Agri-Holdings, Inc.",
            "tax_id": "07-9031526",
            "tax_id_type": "ein",
            "formation_jurisdiction": "us_state",
        },
        "facts": {
            "closely_held": "Y",
            "produces_agricultural_products": "Y",
            "owns_agricultural_land": "Y",
            "farming_posture": "full_time",
            "gross_revenue_prior_fy": "61250000.00",
            "existing_exposure": "27500000.00",
            "identity_verification": '{"method": "secretary_of_state_filing", "result": "verified"}',
            "alert_status": "none",
        },
        "address": addr("3100 Fifth Ave S", "Fort Dodge", "50501", WEBSTER, "headquarters"),
        "gcfi": "61250000.00",
    },
    "3000000.00",
    [ag("operating_inputs", "3000000.00")],
    repayment="Grain merchandising and feedlot receipts",
)
# EC-05: a retired couple's son buys 80 acres of Hamilton County cropland with an old farmhouse.
VANDER_PLOEG = ag_loan(
    farmer(
        "Gerald W. Vander Ploeg",
        "908-33-4170",
        "1972-08-21",
        "1995",
        "2611 Vail Ave",
        "Jewell",
        "50130",
        HAMILTON,
        "538000.00",
    ),
    "250000.00",
    [ag("purchase_real_estate", "250000.00")],
    product="term_real_estate",
    term="240",
    collateral={
        "collateral_type": "farm_real_estate",
        "state": "IA",
        "county_fips": HAMILTON,
        "has_structure": "Y",
        "residential_units": "1",
        "construction_method": "site_built",
        "occupancy": "principal_residence",
    },
    repayment="Net farm income of the operation",
)
# EC-05: a retired farmer buys 80 acres that she cash-rents to a neighbor. Repayment depends on the rent.
ECKHOFF = ag_loan(
    farmer(
        "Marilyn J. Eckhoff",
        "929-36-0412",
        "1956-12-01",
        "1978",
        "1960 Xenia Ave",
        "Stanhope",
        "50246",
        HAMILTON,
        "41000.00",
        farming_posture="part_time",
    ),
    "250000.00",
    [ag("purchase_real_estate", "250000.00")],
    product="term_real_estate",
    term="240",
    collateral={"collateral_type": "farm_real_estate", "state": "IA", "county_fips": HAMILTON, "has_structure": "N"},
    repayment="Cash rent of 80 acres at 285.00 per acre",
    rental_dependent="Y",
)
# HP-04 and EC-06: two cow-calf operators in Guthrie County who are denied.
REINHOLT = ag_loan(
    farmer(
        "Dale A. Reinholt",
        "931-02-6684",
        "1965-02-14",
        "1986",
        "2964 Hwy 44",
        "Guthrie Center",
        "50115",
        GUTHRIE,
        "296000.00",
        "355000.00",
    ),
    "380000.00",
    [ag("livestock", "300000.00"), ag("operating_inputs", "80000.00")],
    collateral={"collateral_type": "livestock", "state": "IA", "county_fips": GUTHRIE, "has_structure": "N"},
    repayment="Sale of 2027 calf crop",
)
PETERSEN = ag_loan(
    farmer(
        "Shawna L. Petersen",
        "942-27-1938",
        "1978-09-09",
        "2003",
        "1287 Hwy 25",
        "Bayard",
        "50029",
        GUTHRIE,
        "188000.00",
        "140000.00",
    ),
    "165000.00",
    [ag("livestock", "165000.00")],
    collateral={"collateral_type": "livestock", "state": "IA", "county_fips": GUTHRIE, "has_structure": "N"},
    repayment="Sale of feeder cattle",
)
# EC-12: an orchard based in Johnson County, outside the territory.
PRAIRIE_HOLLOW = ag_loan(
    farmer(
        "Elise M. Brennan",
        "905-44-7021",
        "1981-04-04",
        "2011",
        "4410 Sharon Center Rd SW",
        "Iowa City",
        "52240",
        JOHNSON,
        "264000.00",
    ),
    "95000.00",
    [ag("operating_inputs", "95000.00")],
    repayment="Apple and cider sales",
)
# EC-15: a farmer asks for machinery and some family living money. Later the family share grows.
OSTRANDER = ag_loan(
    farmer(
        "Nathan R. Ostrander",
        "917-38-2054",
        "1983-11-26",
        "2004",
        "2378 Hwy 14",
        "Marshalltown",
        "50158",
        MARSHALL,
        "344000.00",
    ),
    "120000.00",
    [ag("machinery_equipment", "70000.00"), ag("family_living", "50000.00", "personal_family_household")],
    repayment="Net farm income of the operation",
)
# EC-16, EC-17, EC-18: three ordinary operating loans that do not reach closing.
DAHL = ag_loan(
    farmer(
        "Kristin E. Dahl",
        "938-21-5507",
        "1976-06-02",
        "1999",
        "31012 Hwy S56",
        "Iowa Falls",
        "50126",
        HARDIN,
        "402000.00",
    ),
    "210000.00",
    [ag("operating_inputs", "210000.00")],
)
JEPSEN = ag_loan(
    farmer("Mark L. Jepsen", "926-09-3341", "1969-01-22", "1990", "26553 L Ave", "Adel", "50003", DALLAS, "615000.00"),
    "540000.00",
    [ag("operating_inputs", "540000.00")],
)
SCHROEDER = ag_loan(
    farmer(
        "Devin K. Schroeder", "913-47-6625", "1994-03-08", "2016", "1874 Ute Ave", "Boone", "50036", BOONE, "176000.00"
    ),
    "74000.00",
    [ag("livestock", "74000.00")],
)


# ---------------------------------------------------------------------------------------------------------
# RC-01 to RC-07: personas of the job roles, the credit bureau, the scored decision and the marks.
# The last three digits of a tax ID choose the score of the fictional bureau (institution decision P-14).
# ---------------------------------------------------------------------------------------------------------
def _slater(name, ssn, dob, **extra):
    return home_buyer(
        name, ssn, dob, "72400.00", "512 Linn St", "Slater", "50244", STORY, "198500.00", "232000.00", "1639", **extra
    )


THORSEN = _slater("Kayla R. Thorsen", "921-17-3318", "1991-03-22")  # RC-01
MEIER = _slater("Paul D. Meier", "924-22-6141", "1987-08-05")  # RC-02, RC-03
SORENSEN = _slater("Anna K. Sorensen", "919-41-2765", "1989-01-17")  # RC-04: score 765
VOSS = _slater("Travis J. Voss", "929-33-4540", "1992-06-30")  # RC-05: score 540
HAUGEN = _slater("Megan E. Haugen", "933-08-5127", "1985-11-12")  # RC-06
BAKKE = _slater("Joel P. Bakke", "938-26-1094", "1982-04-09")  # RC-07
