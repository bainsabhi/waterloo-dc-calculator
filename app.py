import streamlit as st
import plotly.graph_objects as go
import pandas as pd

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ═══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Waterloo Region DC Calculator",
    page_icon="🏗️",
    layout="wide",
)

# ═══════════════════════════════════════════════════════════════════════════════
# CUSTOM CSS
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    /* Header banner */
    .header-banner {
        background: linear-gradient(135deg, #1a3a5c 0%, #2d6a9f 100%);
        padding: 1.5rem 2rem;
        border-radius: 10px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .header-banner h1 {
        margin: 0; font-size: 1.75rem; font-weight: 700; color: white;
    }
    .header-banner p {
        margin: 0.25rem 0 0 0; font-size: 0.95rem; opacity: 0.85; color: #d0e4f5;
    }
    .header-logo {
        display: flex; align-items: center; gap: 1rem;
    }
    .logo-placeholder {
        width: 56px; height: 56px; background: rgba(255,255,255,0.15);
        border-radius: 8px; display: flex; align-items: center;
        justify-content: center; font-size: 1.6rem; flex-shrink: 0;
    }

    /* Metric cards */
    .metric-card {
        background: #ffffff; border: 1px solid #e2e8f0;
        border-radius: 10px; padding: 1.25rem 1.5rem;
        text-align: center; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }
    .metric-card.grand {
        background: linear-gradient(135deg, #1a3a5c, #2d6a9f);
        color: white; border: none;
    }
    .metric-card .label {
        font-size: 0.85rem; font-weight: 600; text-transform: uppercase;
        letter-spacing: 0.03em; opacity: 0.7; margin-bottom: 0.25rem;
    }
    .metric-card .value {
        font-size: 1.75rem; font-weight: 700; margin: 0;
    }
    .metric-card.grand .label { opacity: 0.85; color: #d0e4f5; }
    .metric-card.grand .value { color: white; }

    /* Section headers */
    .section-header {
        font-size: 1.1rem; font-weight: 600; color: #1a3a5c;
        border-bottom: 2px solid #2d6a9f; padding-bottom: 0.4rem;
        margin: 1.5rem 0 1rem 0;
    }

    /* Status badge */
    .status-badge {
        display: inline-block; padding: 0.35rem 0.85rem;
        border-radius: 20px; font-size: 0.85rem; font-weight: 600;
    }
    .status-badge.green { background: #dcfce7; color: #166534; }
    .status-badge.blue { background: #dbeafe; color: #1e40af; }
    .status-badge.amber { background: #fef3c7; color: #92400e; }
    .status-badge.red { background: #fee2e2; color: #991b1b; }

    /* Disclaimer */
    .disclaimer {
        background: #fffbeb; border: 1px solid #fbbf24; border-radius: 8px;
        padding: 0.75rem 1rem; font-size: 0.85rem; color: #92400e;
        margin-top: 1.5rem;
    }

    /* Hide default streamlit padding at top */
    .block-container { padding-top: 1rem; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# RATES DATA (Hardcoded from Excel — February 2026)
# ═══════════════════════════════════════════════════════════════════════════════

RENTAL_DISCOUNT_FACTORS = {"Bach/1": 0.85, "2-3": 0.80, "4+": 0.75}

# Municipal Residential Rates ($/unit)  —  keyed by "Municipality|Service"
MUNICIPAL_RES_RATES = {
    "Kitchener|Suburban Full Services":      {"Singles/Semi": 31_587, "Multiples": 22_184, "AptSmall": 15_970, "Apt4p": 15_970, "Lodging": 8_975},
    "Kitchener|Central Neighbourhood":       {"Singles/Semi": 21_215, "Multiples": 14_900, "AptSmall": 10_727, "Apt4p": 10_727, "Lodging": 6_027},
    "Kitchener|Partial No Sewer":            {"Singles/Semi": 26_057, "Multiples": 18_300, "AptSmall": 13_176, "Apt4p": 13_176, "Lodging": 7_403},
    "Kitchener|Partial No Sewer & Water":    {"Singles/Semi": 25_514, "Multiples": 17_919, "AptSmall": 12_900, "Apt4p": 12_900, "Lodging": 7_249},
    "Waterloo|All":                          {"Singles/Semi": 22_331, "Multiples": 14_688, "AptSmall": 12_295, "Apt4p": 27_534, "Lodging": 6_393},
    "Cambridge|All":                         {"Singles/Semi": 42_450, "Multiples": 28_386, "AptSmall": 13_111, "Apt4p": 24_141, "Lodging": 12_222},
}

# Municipal Non-Residential Rates ($/sqft)
MUNICIPAL_NONRES_RATES = {
    "Kitchener|Suburban Full Services":   8.99,
    "Kitchener|Central Neighbourhood":    2.97,
    "Kitchener|Partial No Sewer":         5.76,
    "Kitchener|Partial No Sewer & Water": 5.44,
    "Waterloo|All":                       8.9289111744,
    "Cambridge|All":                      9.44,
}

# Regional Residential Rates ($/unit)
REGIONAL_RES_RATES = {
    "Cities":   {"Singles/Semi": 43_285, "Multiples": 32_350, "Apartments": 23_570, "Lodging": 15_020},
    "Township": {"Singles/Semi": 39_542, "Multiples": 29_553, "Apartments": 21_533, "Lodging": 13_720},
}

REGIONAL_NONRES_BASE = 24.83       # $/sqft
REGIONAL_INDUSTRIAL_FACTOR = 0.40  # 60% discount → pay 40%

# Education Rates (WRDSB + WCDSB combined)
EDUCATION_RES_RATE = 5_187         # $/unit (flat, all unit types)
EDUCATION_NONRES_RATE = 2.63       # $/sqft

KITCHENER_SERVICE_LEVELS = [
    "Suburban Full Services",
    "Central Neighbourhood",
    "Partial No Sewer",
    "Partial No Sewer & Water",
]

MUNICIPALITIES = ["Kitchener", "Waterloo", "Cambridge"]

TOWNSHIP_NAMES = {"Wilmot", "Wellesley", "Woolwich", "North Dumfries"}

UNIT_TYPE_OPTIONS = ["Singles/Semi", "Multiples (Town+Low-rise)", "AptSmall", "Apt4p", "Lodging"]


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def get_service_key(municipality: str, service_level: str) -> str:
    if municipality == "Kitchener":
        return f"Kitchener|{service_level}"
    return f"{municipality}|All"


def muni_res_rate(key: str, category: str) -> float:
    return MUNICIPAL_RES_RATES[key][category]


def muni_rate_for_type(key: str, unit_type: str) -> float:
    """Map the dropdown unit-type label to the rate-table column."""
    mapping = {
        "Singles/Semi": "Singles/Semi",
        "Multiples (Town+Low-rise)": "Multiples",
        "AptSmall": "AptSmall",
        "Apt4p": "Apt4p",
        "Lodging": "Lodging",
    }
    return MUNICIPAL_RES_RATES[key][mapping[unit_type]]


def is_township(municipality: str) -> bool:
    return municipality in TOWNSHIP_NAMES


def regional_area(municipality: str) -> str:
    return "Township" if is_township(municipality) else "Cities"


def regional_rate_for_type(area: str, unit_type: str) -> float:
    mapping = {
        "Singles/Semi": "Singles/Semi",
        "Multiples (Town+Low-rise)": "Multiples",
        "AptSmall": "Apartments",
        "Apt4p": "Apartments",
        "Lodging": "Lodging",
    }
    return REGIONAL_RES_RATES[area][mapping[unit_type]]


def exemption_applies(setting: str, municipality: str) -> bool:
    if setting == "None":
        return False
    if setting in ("All cities", "Auto (use Municipality)"):
        return True
    return setting == municipality


def fmt(amount: float) -> str:
    return f"${amount:,.2f}"


# ═══════════════════════════════════════════════════════════════════════════════
# CALCULATION ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def calculate_residential(inp: dict) -> dict:
    """Calculate Municipal, Regional, and Education DC for residential."""
    key = inp["service_key"]
    area = inp["regional_area"]

    # Auto-computed units
    semi_units = inp["semi_buildings"] * 2
    lowrise_units = inp["duplex_buildings"] * 2 + inp["triplex_buildings"] * 3 + inp["fourplex_buildings"] * 4
    singles_semi_lowrise = inp["single_detached"] + semi_units + lowrise_units
    townhouse = inp["townhouse_units"]
    apt_bach1 = inp["apt_bach1"]
    apt_23 = inp["apt_23"]
    apt_4p = inp["apt_4p"]
    lodging = inp["lodging"]

    mm_lowrise = inp["mm_lowrise"]
    mm_townhouse = inp["mm_townhouse"]
    mm_muni_reg = inp["mm_muni_reg"]
    mm_education = inp["mm_education"]

    rental = inp["rental_discount"]

    # ── MUNICIPAL DC ──────────────────────────────────────────────────────
    if inp["affordable_housing"]:
        muni_dc = 0.0
    else:
        # Singles/Semi charge
        if mm_muni_reg and mm_lowrise:
            ss_charged = min(3, singles_semi_lowrise)
        else:
            ss_charged = singles_semi_lowrise
        ss_charge = ss_charged * muni_res_rate(key, "Singles/Semi")

        # Multiples charge (overflow from MM + townhouse)
        if mm_muni_reg:
            lowrise_overflow = max(0, singles_semi_lowrise - 3) if mm_lowrise else 0
            th_charged = max(0, townhouse - 3) if mm_townhouse else townhouse
            mult_charged = th_charged + lowrise_overflow
        else:
            mult_charged = townhouse
        mult_charge = mult_charged * muni_res_rate(key, "Multiples")

        # Apartment charge
        apt_small_rate = muni_res_rate(key, "AptSmall")
        apt4p_rate = muni_res_rate(key, "Apt4p")
        if rental:
            apt_charge = (
                apt_bach1 * apt_small_rate * RENTAL_DISCOUNT_FACTORS["Bach/1"]
                + apt_23 * apt_small_rate * RENTAL_DISCOUNT_FACTORS["2-3"]
                + apt_4p * apt4p_rate * RENTAL_DISCOUNT_FACTORS["4+"]
            )
        else:
            apt_charge = (
                apt_bach1 * apt_small_rate
                + apt_23 * apt_small_rate
                + apt_4p * apt4p_rate
            )

        # Lodging charge
        lodging_charge = lodging * muni_res_rate(key, "Lodging")

        base_muni = ss_charge + mult_charge + apt_charge + lodging_charge

        # ADU exemption
        adu_exempt_amount = 0.0
        if exemption_applies(inp["adu_exemption_applies_in"], inp["municipality"]):
            adu_units = min(2, inp["adu_exempt_units"])
            adu_exempt_amount = adu_units * muni_rate_for_type(key, inp["adu_exempt_type"])

        # New-build ARU/ASU exemption
        aru_exempt_amount = 0.0
        if inp["aru_conditions_met"]:
            aru_units = min(2, inp["aru_exempt_units"])
            aru_exempt_amount = aru_units * muni_rate_for_type(key, inp["aru_exempt_type"])

        # Redevelopment credit (municipal)
        redev_credit_amount = 0.0
        if inp["redev_credit_units"] > 0 and inp["redev_muni_credit"] and exemption_applies(inp["redev_credit_applies_in"], inp["municipality"]):
            total_units = singles_semi_lowrise + townhouse + apt_bach1 + apt_23 + apt_4p + lodging
            ctype = inp["redev_credit_type"]
            if ctype == "Singles/Semi" and mm_lowrise and mm_muni_reg:
                credit_units = min(inp["redev_credit_units"], 3, singles_semi_lowrise)
            elif ctype == "Multiples (Town+Low-rise)" and mm_townhouse and mm_muni_reg:
                credit_units = min(inp["redev_credit_units"], 3, townhouse)
            else:
                credit_units = min(inp["redev_credit_units"], total_units)
            redev_credit_amount = credit_units * muni_rate_for_type(key, ctype)

        muni_dc = max(0, base_muni - adu_exempt_amount - aru_exempt_amount - redev_credit_amount)

    # ── REGIONAL DC ───────────────────────────────────────────────────────
    reg_rates = REGIONAL_RES_RATES[area]

    if mm_muni_reg and mm_lowrise:
        reg_ss_charged = min(3, singles_semi_lowrise)
    else:
        reg_ss_charged = singles_semi_lowrise
    reg_ss = reg_ss_charged * reg_rates["Singles/Semi"]

    if mm_muni_reg:
        reg_lowrise_overflow = max(0, singles_semi_lowrise - 3) if mm_lowrise else 0
        reg_th_charged = max(0, townhouse - 3) if mm_townhouse else townhouse
        reg_mult = (reg_th_charged + reg_lowrise_overflow) * reg_rates["Multiples"]
    else:
        reg_mult = townhouse * reg_rates["Multiples"]

    reg_apt = (apt_bach1 + apt_23 + apt_4p) * reg_rates["Apartments"]
    reg_lodging = lodging * reg_rates["Lodging"]
    base_regional = reg_ss + reg_mult + reg_apt + reg_lodging

    # Regional exemptions (same structure, regional rates)
    reg_adu = 0.0
    if exemption_applies(inp["adu_exemption_applies_in"], inp["municipality"]):
        reg_adu = min(2, inp["adu_exempt_units"]) * regional_rate_for_type(area, inp["adu_exempt_type"])
    reg_aru = 0.0
    if inp["aru_conditions_met"]:
        reg_aru = min(2, inp["aru_exempt_units"]) * regional_rate_for_type(area, inp["aru_exempt_type"])
    reg_redev = 0.0
    if inp["redev_credit_units"] > 0 and exemption_applies(inp["redev_credit_applies_in"], inp["municipality"]):
        total_units = singles_semi_lowrise + townhouse + apt_bach1 + apt_23 + apt_4p
        ctype = inp["redev_credit_type"]
        if ctype == "Singles/Semi" and mm_lowrise and mm_muni_reg:
            credit_units = min(inp["redev_credit_units"], 3, singles_semi_lowrise)
        elif ctype == "Multiples (Town+Low-rise)" and mm_townhouse and mm_muni_reg:
            credit_units = min(inp["redev_credit_units"], 3, townhouse)
        else:
            credit_units = min(inp["redev_credit_units"], total_units)
        reg_redev = credit_units * regional_rate_for_type(area, ctype)

    regional_dc = max(0, base_regional - reg_adu - reg_aru - reg_redev)

    # ── EDUCATION DC ──────────────────────────────────────────────────────
    # Apply MM townhouse exemption: first 3 townhouse units exempt from Education DC
    if mm_education and mm_townhouse:
        edu_townhouse = max(0, townhouse - 3)
    else:
        edu_townhouse = townhouse
    total_chargeable = singles_semi_lowrise + edu_townhouse + apt_bach1 + apt_23 + apt_4p
    base_edu = total_chargeable * EDUCATION_RES_RATE

    edu_adu = 0.0
    if exemption_applies(inp["adu_exemption_applies_in"], inp["municipality"]):
        edu_adu = min(2, inp["adu_exempt_units"]) * EDUCATION_RES_RATE
    edu_aru = 0.0
    if inp["aru_conditions_met"] and inp["aru_edu_exemption"]:
        edu_aru = min(2, inp["aru_exempt_units"]) * EDUCATION_RES_RATE
    edu_redev = 0.0
    if inp["redev_credit_units"] > 0 and exemption_applies(inp["redev_credit_applies_in"], inp["municipality"]):
        total_units = singles_semi_lowrise + townhouse + apt_bach1 + apt_23 + apt_4p
        ctype = inp["redev_credit_type"]
        if mm_education:
            if ctype == "Singles/Semi" and mm_lowrise:
                credit_units = min(inp["redev_credit_units"], 3, singles_semi_lowrise)
            elif ctype == "Multiples (Town+Low-rise)" and mm_townhouse:
                credit_units = min(inp["redev_credit_units"], 3, townhouse)
            else:
                credit_units = min(inp["redev_credit_units"], total_units)
        else:
            credit_units = min(inp["redev_credit_units"], total_units)
        edu_redev = credit_units * EDUCATION_RES_RATE

    education_dc = max(0, base_edu - edu_adu - edu_aru - edu_redev)

    return {
        "municipal": muni_dc,
        "regional": regional_dc,
        "education": education_dc,
        "grand_total": muni_dc + regional_dc + education_dc,
        # detail helpers
        "semi_units": semi_units,
        "lowrise_units": lowrise_units,
    }


def calculate_nonresidential(inp: dict) -> dict:
    """Calculate Municipal, Regional, and Education DC for non-residential."""
    key = inp["service_key"]
    gfa = inp["gfa_sqft"]
    industrial = inp["industrial"]

    muni_dc = gfa * MUNICIPAL_NONRES_RATES[key]
    regional_dc = gfa * REGIONAL_NONRES_BASE * (REGIONAL_INDUSTRIAL_FACTOR if industrial else 1)
    education_dc = gfa * EDUCATION_NONRES_RATE

    return {
        "municipal": muni_dc,
        "regional": regional_dc,
        "education": education_dc,
        "grand_total": muni_dc + regional_dc + education_dc,
    }


def calculate_semi_lot(inp: dict) -> dict:
    """Calculate DC for the 2-lot semi scenario (retained + severed)."""
    key = inp["service_key"]
    area = inp["regional_area"]
    muni_rates = MUNICIPAL_RES_RATES[key]
    reg_rates = REGIONAL_RES_RATES[area]

    ret_units = inp["retained_units"]
    ret_rebate = inp["retained_rebate"]
    sev_units = inp["severed_units"]
    sev_first3_single = inp["severed_first3_single"]
    multi_cat = inp["semi_regional_category"]  # "Townhouse" or "Apartment"

    # Retained lot — all chargeable units at Multiples rate
    if ret_units >= 5:
        ret_chargeable = ret_units
    elif ret_rebate:
        ret_chargeable = max(0, ret_units - 3)
    else:
        ret_chargeable = ret_units

    ret_muni = ret_chargeable * muni_rates["Multiples"]

    # Regional rate for multi-unit depends on category
    if multi_cat == "Apartment":
        reg_multi_rate = reg_rates["Apartments"]
    else:
        reg_multi_rate = reg_rates["Multiples"]
    ret_regional = ret_chargeable * reg_multi_rate
    ret_edu = ret_chargeable * EDUCATION_RES_RATE

    # Severed lot — 1 unit at Singles/Semi rate (as-of-right) + rest at Multiples
    if sev_units >= 5:
        sev_singles_count = 0
        sev_mult_count = sev_units
    elif sev_first3_single:
        sev_singles_count = 1 if sev_units > 0 else 0
        sev_mult_count = max(0, sev_units - 3)
    else:
        sev_singles_count = 0
        sev_mult_count = sev_units

    sev_muni = (sev_singles_count * muni_rates["Singles/Semi"]
                + sev_mult_count * muni_rates["Multiples"])
    sev_regional = (sev_singles_count * reg_rates["Singles/Semi"]
                    + sev_mult_count * reg_multi_rate)
    sev_edu = (sev_singles_count + sev_mult_count) * EDUCATION_RES_RATE

    return {
        "retained_municipal": ret_muni,
        "retained_regional": ret_regional,
        "retained_education": ret_edu,
        "severed_municipal": sev_muni,
        "severed_regional": sev_regional,
        "severed_education": sev_edu,
        "total": ret_muni + ret_regional + ret_edu + sev_muni + sev_regional + sev_edu,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# UI — HEADER
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown("""
<div class="header-banner">
    <div class="header-logo">
        <div class="logo-placeholder">WR</div>
        <div>
            <h1>Waterloo Region DC Calculator</h1>
            <p>Development Charges Estimate &mdash; Effective February 2026</p>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# UI — CORE INPUTS
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown('<div class="section-header">Project Details</div>', unsafe_allow_html=True)

col_m, col_d, col_s = st.columns(3)
with col_m:
    municipality = st.selectbox("Municipality", MUNICIPALITIES, help="Select the municipality where the development is located.")
with col_d:
    dev_type = st.selectbox("Development Type", ["Residential", "Non-Residential", "Mixed"], help="Residential, Non-Residential, or Mixed-use development.")
with col_s:
    if municipality == "Kitchener":
        service_level = st.selectbox("Kitchener Service Level", KITCHENER_SERVICE_LEVELS, help="Service level determines the applicable municipal rate.")
    else:
        st.text_input("Service Level", value="All (default)", disabled=True)
        service_level = "All"

service_key = get_service_key(municipality, service_level)
reg_area = regional_area(municipality)

show_residential = dev_type in ("Residential", "Mixed")
show_nonresidential = dev_type in ("Non-Residential", "Mixed")

# ═══════════════════════════════════════════════════════════════════════════════
# UI — RESIDENTIAL INPUTS
# ═══════════════════════════════════════════════════════════════════════════════

if show_residential:
    st.markdown('<div class="section-header">Residential Units</div>', unsafe_allow_html=True)

    r1a, r1b, r1c = st.columns(3)
    with r1a:
        single_detached = st.number_input("Single Detached units", min_value=0, value=0, step=1)
    with r1b:
        semi_buildings = st.number_input("Semi-Detached buildings", min_value=0, value=0, step=1,
                                         help="Enter number of semi-detached buildings. Units = buildings x 2.")
        if semi_buildings > 0:
            st.caption(f"= **{semi_buildings * 2}** units")
    with r1c:
        townhouse_units = st.number_input("Townhouse / Row / Multiples units", min_value=0, value=0, step=1,
                                          help="Excluding duplex/triplex/fourplex.")

    r2a, r2b, r2c = st.columns(3)
    with r2a:
        duplex_buildings = st.number_input("Duplex buildings", min_value=0, value=0, step=1,
                                           help="Enter buildings. Units = buildings x 2.")
        if duplex_buildings > 0:
            st.caption(f"= **{duplex_buildings * 2}** units")
    with r2b:
        triplex_buildings = st.number_input("Triplex buildings", min_value=0, value=0, step=1,
                                            help="Enter buildings. Units = buildings x 3.")
        if triplex_buildings > 0:
            st.caption(f"= **{triplex_buildings * 3}** units")
    with r2c:
        fourplex_buildings = st.number_input("Fourplex buildings", min_value=0, value=0, step=1,
                                             help="Enter buildings. Units = buildings x 4.")
        if fourplex_buildings > 0:
            st.caption(f"= **{fourplex_buildings * 4}** units")

    r3a, r3b, r3c, r3d = st.columns(4)
    with r3a:
        apt_bach1 = st.number_input("Apartments — Bachelor & 1 BR", min_value=0, value=0, step=1)
    with r3b:
        apt_23 = st.number_input(
            "Apartments — 2-3 BR",
            min_value=0, value=0, step=1,
        )
    with r3c:
        if municipality in ("Waterloo", "Cambridge"):
            apt_4p = st.number_input("Apartments — 4+ BR", min_value=0, value=0, step=1,
                                     help="Separate rate for 4+ bedroom apartments.")
        else:
            apt_4p = 0
    with r3d:
        lodging = st.number_input("Lodging bedrooms", min_value=0, value=0, step=1)

    # Rental discount & affordable housing
    res_opt1, res_opt2 = st.columns(2)
    with res_opt1:
        rental_discount = st.toggle("Apply Rental Discount?", value=False,
                                    help="Purpose-built rental with 4+ units. Applies to municipal DC only.")
    with res_opt2:
        affordable_housing = st.toggle("Qualifying Affordable / Non-Profit?", value=False,
                                       help="Full municipal DC exemption for qualifying affordable or non-profit housing.")

# ═══════════════════════════════════════════════════════════════════════════════
# UI — NON-RESIDENTIAL INPUTS
# ═══════════════════════════════════════════════════════════════════════════════

if show_nonresidential:
    st.markdown('<div class="section-header">Non-Residential</div>', unsafe_allow_html=True)
    nr1, nr2 = st.columns(2)
    with nr1:
        gfa_sqft = st.number_input("Gross Floor Area (sq ft)", min_value=0, value=0, step=100)
    with nr2:
        industrial = st.toggle("Industrial Building?", value=False,
                               help="60% Regional non-residential DC discount for industrial buildings.")

# ═══════════════════════════════════════════════════════════════════════════════
# UI — EXEMPTIONS & CREDITS (expandable)
# ═══════════════════════════════════════════════════════════════════════════════

if show_residential:
    with st.expander("Exemptions & Credits (optional)", expanded=False):
        st.markdown("##### ADU / Intensification Exemption")
        st.caption("Applies when adding units to an existing Single-Detached / Semi / Row dwelling.")
        ea1, ea2, ea3 = st.columns(3)
        with ea1:
            adu_exempt_units = st.number_input("ADU Exempt Units (0-2)", min_value=0, max_value=2, value=0, step=1)
        with ea2:
            adu_exempt_type = st.selectbox("ADU Exempt Unit Type", UNIT_TYPE_OPTIONS, index=1,
                                           help="What rate category the exempt units would normally be charged as.")
        with ea3:
            adu_applies_in = st.selectbox("ADU Exemption Applies In",
                                          ["Auto (use Municipality)", "All cities", "None"],
                                          help="Where the municipal ADU exemption applies.")

        st.divider()
        st.markdown("##### New-build ARU / ASU Exemption")
        st.caption("2nd/3rd unit in a new detached / semi / rowhouse.")
        eb1, eb2, eb3 = st.columns(3)
        with eb1:
            aru_exempt_units = st.number_input("ARU/ASU Exempt Units (0-2)", min_value=0, max_value=2, value=0, step=1)
        with eb2:
            aru_exempt_type = st.selectbox("ARU/ASU Exempt Unit Type", UNIT_TYPE_OPTIONS, index=1)
        with eb3:
            aru_conditions_met = st.toggle("ARU/ASU Conditions Met?", value=True,
                                           help="No extra ancillary units beyond limits.")
        aru_edu_exemption = st.toggle("Apply ARU/ASU Exemption to Education DC too?", value=True)

        st.divider()
        st.markdown("##### Redevelopment Credit")
        st.caption("Credit for existing units demolished or replaced on the same site.")
        ec1, ec2, ec3 = st.columns(3)
        with ec1:
            redev_credit_units = st.number_input("Redevelopment Credit Units", min_value=0, value=0, step=1)
        with ec2:
            redev_credit_type = st.selectbox("Redevelopment Credit Unit Type", UNIT_TYPE_OPTIONS, index=0)
        with ec3:
            redev_muni_credit = st.toggle("Apply Municipal Redev Credit?", value=True)
        redev_applies_in = st.selectbox("Redev Credit Applies In",
                                        ["Auto (use Municipality)", "All cities", "None"])

        st.divider()
        st.markdown("##### Missing Middle Rules")
        mm1, mm2 = st.columns(2)
        with mm1:
            mm_lowrise = st.toggle("Low-rise Missing Middle?", value=True,
                                   help="Units 1-3 charged at Singles/Semi rate; unit 4+ at Multiples rate.")
            mm_townhouse = st.toggle("Townhouse Missing Middle?", value=True,
                                     help="First 3 townhouse units exempt; unit 4+ at Multiples rate.")
        with mm2:
            mm_muni_reg = st.toggle("Apply Missing Middle to Municipal + Regional?", value=True)
            mm_education = st.toggle("Apply Missing Middle to Education DC?", value=True)

    # ── Semi-Lot Scenario ─────────────────────────────────────────────────
    with st.expander("Semi-Detached: Retained vs Severed Lot (Missing Middle)", expanded=False):
        st.caption("Specific to 2-lot semi-detached severance scenarios.")
        sl1, sl2 = st.columns(2)
        with sl1:
            retained_units = st.number_input("Retained Lot — total new units", min_value=0, value=0, step=1,
                                             help="E.g., 4 if one side is a 4-plex.")
            retained_rebate = st.toggle("Retained Lot: DC rebate for first 3 units?", value=True)
        with sl2:
            severed_units = st.number_input("Severed Lot — total new units", min_value=0, value=0, step=1,
                                            help="E.g., 4 if the other side is a 4-plex.")
            severed_first3_single = st.toggle("Severed Lot: first 3 at Single rate?", value=True)
        semi_regional_category = st.selectbox("Regional multi-unit category", ["Apartment", "Townhouse"],
                                              help="How multi-units on these lots are categorized for Regional DC.")

# ═══════════════════════════════════════════════════════════════════════════════
# GATHER INPUTS & CALCULATE
# ═══════════════════════════════════════════════════════════════════════════════

res_result = {"municipal": 0, "regional": 0, "education": 0, "grand_total": 0, "semi_units": 0, "lowrise_units": 0}
nonres_result = {"municipal": 0, "regional": 0, "education": 0, "grand_total": 0}
semi_result = None

if show_residential:
    res_inputs = {
        "municipality": municipality,
        "service_key": service_key,
        "regional_area": reg_area,
        "single_detached": single_detached,
        "semi_buildings": semi_buildings,
        "duplex_buildings": duplex_buildings,
        "triplex_buildings": triplex_buildings,
        "fourplex_buildings": fourplex_buildings,
        "townhouse_units": townhouse_units,
        "apt_bach1": apt_bach1,
        "apt_23": apt_23,
        "apt_4p": apt_4p,
        "lodging": lodging,
        "rental_discount": rental_discount,
        "affordable_housing": affordable_housing,
        "adu_exempt_units": adu_exempt_units,
        "adu_exempt_type": adu_exempt_type,
        "adu_exemption_applies_in": adu_applies_in,
        "aru_exempt_units": aru_exempt_units,
        "aru_exempt_type": aru_exempt_type,
        "aru_conditions_met": aru_conditions_met,
        "aru_edu_exemption": aru_edu_exemption,
        "redev_credit_units": redev_credit_units,
        "redev_credit_type": redev_credit_type,
        "redev_muni_credit": redev_muni_credit,
        "redev_credit_applies_in": redev_applies_in,
        "mm_lowrise": mm_lowrise,
        "mm_townhouse": mm_townhouse,
        "mm_muni_reg": mm_muni_reg,
        "mm_education": mm_education,
    }
    res_result = calculate_residential(res_inputs)

    # Semi-lot scenario
    if retained_units > 0 or severed_units > 0:
        semi_inputs = {
            "service_key": service_key,
            "regional_area": reg_area,
            "retained_units": retained_units,
            "retained_rebate": retained_rebate,
            "severed_units": severed_units,
            "severed_first3_single": severed_first3_single,
            "semi_regional_category": semi_regional_category,
        }
        semi_result = calculate_semi_lot(semi_inputs)

if show_nonresidential:
    nonres_inputs = {
        "service_key": service_key,
        "gfa_sqft": gfa_sqft,
        "industrial": industrial,
    }
    nonres_result = calculate_nonresidential(nonres_inputs)

# Combined totals
total_municipal = res_result["municipal"] + nonres_result["municipal"]
total_regional = res_result["regional"] + nonres_result["regional"]
total_education = res_result["education"] + nonres_result["education"]
grand_total = total_municipal + total_regional + total_education

# ═══════════════════════════════════════════════════════════════════════════════
# UI — RESULTS
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown('<div class="section-header">Estimated Development Charges</div>', unsafe_allow_html=True)

# Status badge
if show_residential:
    if affordable_housing:
        badge = '<span class="status-badge red">Full Municipal Exemption (Affordable/Non-Profit)</span>'
    elif mm_lowrise or mm_townhouse:
        badge = '<span class="status-badge blue">Missing Middle Rule Active</span>'
    elif aru_exempt_units > 0 and aru_conditions_met:
        badge = '<span class="status-badge blue">New-build ARU/ASU Exemption Applied</span>'
    elif rental_discount:
        badge = '<span class="status-badge amber">Rental Discount Applied (Municipal DC)</span>'
    else:
        badge = '<span class="status-badge green">Standard Rates</span>'
    st.markdown(badge, unsafe_allow_html=True)

# Summary metric cards
mc1, mc2, mc3, mc4 = st.columns(4)
with mc1:
    st.markdown(f"""
    <div class="metric-card grand">
        <div class="label">Grand Total</div>
        <div class="value">{fmt(grand_total)}</div>
    </div>""", unsafe_allow_html=True)
with mc2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="label">Municipal DC</div>
        <div class="value">{fmt(total_municipal)}</div>
    </div>""", unsafe_allow_html=True)
with mc3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="label">Regional DC</div>
        <div class="value">{fmt(total_regional)}</div>
    </div>""", unsafe_allow_html=True)
with mc4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="label">Education DC</div>
        <div class="value">{fmt(total_education)}</div>
    </div>""", unsafe_allow_html=True)

st.write("")  # spacer

# ── Pie Chart + Detail Table side by side ─────────────────────────────────
if grand_total > 0:
    chart_col, table_col = st.columns([1, 1.3])

    with chart_col:
        labels = ["Municipal DC", "Regional DC", "Education DC"]
        values = [total_municipal, total_regional, total_education]
        colors = ["#1a3a5c", "#2d6a9f", "#6db3d5"]

        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            hole=0.45,
            marker=dict(colors=colors),
            textinfo="label+percent",
            textposition="outside",
            textfont_size=13,
            hovertemplate="<b>%{label}</b><br>%{value:$,.2f}<br>%{percent}<extra></extra>",
        )])
        fig.update_layout(
            showlegend=False,
            margin=dict(t=30, b=20, l=20, r=20),
            height=350,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, use_container_width=True)

    with table_col:
        rows = []
        if show_residential:
            semi_u = res_result["semi_units"]
            lr_u = res_result["lowrise_units"]
            total_ss = single_detached + semi_u + lr_u
            rows.append({"Category": "Singles/Semi/Low-rise", "Units": total_ss,
                         "Municipal": res_result["municipal"], "Regional": res_result["regional"],
                         "Education": res_result["education"]})
            if townhouse_units > 0:
                rows.append({"Category": "Townhouse/Multiples", "Units": townhouse_units,
                             "Municipal": "—", "Regional": "—", "Education": "—"})
            apt_total = apt_bach1 + apt_23 + apt_4p
            if apt_total > 0:
                rows.append({"Category": "Apartments", "Units": apt_total,
                             "Municipal": "—", "Regional": "—", "Education": "—"})
            if lodging > 0:
                rows.append({"Category": "Lodging", "Units": lodging,
                             "Municipal": "—", "Regional": "—", "Education": "—"})

        if show_nonresidential and gfa_sqft > 0:
            rows.append({"Category": "Non-Residential", "Units": f"{gfa_sqft:,} sqft",
                         "Municipal": nonres_result["municipal"],
                         "Regional": nonres_result["regional"],
                         "Education": nonres_result["education"]})

        # Summary breakdown table
        summary_df = pd.DataFrame([
            {"Component": "Municipal DC", "Amount": fmt(total_municipal),
             "Share": f"{total_municipal/grand_total*100:.1f}%" if grand_total else "0%"},
            {"Component": "Regional DC", "Amount": fmt(total_regional),
             "Share": f"{total_regional/grand_total*100:.1f}%" if grand_total else "0%"},
            {"Component": "Education DC", "Amount": fmt(total_education),
             "Share": f"{total_education/grand_total*100:.1f}%" if grand_total else "0%"},
            {"Component": "Grand Total", "Amount": fmt(grand_total), "Share": "100%"},
        ])
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

        # Applicable rates reference
        with st.expander("Applicable Rates Reference"):
            if show_residential:
                st.markdown(f"**Municipal Residential Rates** ({service_key})")
                rates = MUNICIPAL_RES_RATES[service_key]
                rate_df = pd.DataFrame([{
                    "Singles/Semi": fmt(rates["Singles/Semi"]),
                    "Multiples": fmt(rates["Multiples"]),
                    "Apt (Small)": fmt(rates["AptSmall"]),
                    "Apt (4+ BR)": fmt(rates["Apt4p"]),
                    "Lodging": fmt(rates["Lodging"]),
                }])
                st.dataframe(rate_df, use_container_width=True, hide_index=True)

                st.markdown(f"**Regional Residential Rates** ({reg_area})")
                rr = REGIONAL_RES_RATES[reg_area]
                rr_df = pd.DataFrame([{
                    "Singles/Semi": fmt(rr["Singles/Semi"]),
                    "Multiples": fmt(rr["Multiples"]),
                    "Apartments": fmt(rr["Apartments"]),
                    "Lodging": fmt(rr["Lodging"]),
                }])
                st.dataframe(rr_df, use_container_width=True, hide_index=True)

                st.markdown(f"**Education Rate:** {fmt(EDUCATION_RES_RATE)} /unit")

            if show_nonresidential:
                st.markdown(f"**Municipal Non-Res Rate:** {fmt(MUNICIPAL_NONRES_RATES[service_key])} /sqft")
                st.markdown(f"**Regional Non-Res Rate:** {fmt(REGIONAL_NONRES_BASE)} /sqft"
                            + (f" x {REGIONAL_INDUSTRIAL_FACTOR} (industrial)" if show_nonresidential and 'industrial' in dir() and industrial else ""))
                st.markdown(f"**Education Non-Res Rate:** {fmt(EDUCATION_NONRES_RATE)} /sqft")

# ── Semi-lot results ──────────────────────────────────────────────────────
if semi_result and semi_result["total"] > 0:
    st.markdown('<div class="section-header">Semi-Detached Lot Scenario Results</div>', unsafe_allow_html=True)
    st.caption("This is calculated separately from the main residential charges above.")

    sl_df = pd.DataFrame([
        {"Lot": "Retained Lot", "Municipal DC": fmt(semi_result["retained_municipal"]),
         "Regional DC": fmt(semi_result["retained_regional"]),
         "Education DC": fmt(semi_result["retained_education"]),
         "Subtotal": fmt(semi_result["retained_municipal"] + semi_result["retained_regional"] + semi_result["retained_education"])},
        {"Lot": "Severed Lot", "Municipal DC": fmt(semi_result["severed_municipal"]),
         "Regional DC": fmt(semi_result["severed_regional"]),
         "Education DC": fmt(semi_result["severed_education"]),
         "Subtotal": fmt(semi_result["severed_municipal"] + semi_result["severed_regional"] + semi_result["severed_education"])},
        {"Lot": "Combined Total", "Municipal DC": fmt(semi_result["retained_municipal"] + semi_result["severed_municipal"]),
         "Regional DC": fmt(semi_result["retained_regional"] + semi_result["severed_regional"]),
         "Education DC": fmt(semi_result["retained_education"] + semi_result["severed_education"]),
         "Subtotal": fmt(semi_result["total"])},
    ])
    st.dataframe(sl_df, use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════════════════════════════════════
# DISCLAIMER
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown("""
<div class="disclaimer">
    <strong>Disclaimer:</strong> This calculator provides estimates based on the published DC rate schedules
    effective February 2026. Always verify with the latest official municipal brochure before relying on
    these figures for financial decisions. Rates, exemptions, and policies are subject to change.
</div>
""", unsafe_allow_html=True)
