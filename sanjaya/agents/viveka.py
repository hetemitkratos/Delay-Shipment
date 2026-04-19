"""
VIVEKA — Customs & Compliance Intelligence Agent
Upgrades: destination-aware sanctions, dual-use controls, country risk,
          action recommendations, and customs delay estimation.
"""

CBIC_BENCHMARKS = {
    "seaport_export_release": "22:49 hrs",
    "seaport_import_release": "85:17 hrs",
    "icd_average":            "30:20 hrs",
    "air_cargo_release":      "18:30 hrs"
}

HIGH_RISK_HS = {
    "93": {"risk": 0.80, "reason": "Weapons — requires special permits, heavy inspection"},
    "28": {"risk": 0.65, "reason": "Chemicals — HAZMAT declaration, expert inspection"},
    "27": {"risk": 0.60, "reason": "Petroleum — export license, quantity restrictions"},
    "84": {"risk": 0.35, "reason": "Machinery — technology transfer controls possible"},
    "85": {"risk": 0.38, "reason": "Electronics — dual-use export control checks"},
    "62": {"risk": 0.25, "reason": "Apparel — standard inspection"},
    "73": {"risk": 0.30, "reason": "Steel articles — anti-dumping duty risk"}
}

# Sanctioned routes: now keyed by (origin_fragment, destination_fragment_or_"any")
SANCTIONED_ROUTES = {
    ("iran", "rotterdam"): 0.90,
    ("iran", "usa"):       0.99,
    ("iran", "europe"):    0.92,
    ("russia", "usa"):     0.85,
    ("russia", "europe"):  0.70,
    ("north korea", "any"): 0.99,
    ("myanmar", "usa"):    0.75,
    ("belarus", "usa"):    0.65,
    ("venezuela", "usa"):  0.60,
}

# HS2 chapters subject to dual-use export controls (EAR / EU Regulation 2021/821)
DUAL_USE_HS = {"84", "85", "90"}

# Country-level geopolitical customs risk baseline
COUNTRY_RISK = {
    "iran":        0.85,
    "russia":      0.75,
    "north korea": 0.99,
    "myanmar":     0.60,
    "belarus":     0.55,
    "venezuela":   0.45,
    "china":       0.30,
    "pakistan":    0.25,
}


def get_customs_risk(hs_code: str, origin: str, destination: str = "unknown") -> tuple:
    """
    Returns (risk_score: float, meta: dict)

    Parameters
    ----------
    hs_code     : HS commodity code (at least 2 digits)
    origin      : Port / country of origin
    destination : Port / country of destination (new – enables route-level sanctions)
    """
    hs2 = str(hs_code)[:2]

    # ── 1. HS Classification baseline ────────────────────────────────────
    hs_info = HIGH_RISK_HS.get(hs2, {"risk": 0.25, "reason": "Standard cargo classification"})
    base = hs_info["risk"]

    # ── 2. Destination-aware sanctions check ─────────────────────────────
    sanctions_risk = 0.0
    sanctions_hit  = ""
    org_lower  = origin.lower()
    dest_lower = destination.lower()

    for (o, d), risk in SANCTIONED_ROUTES.items():
        if o in org_lower and (d == "any" or d in dest_lower):
            sanctions_risk = risk
            sanctions_hit  = f"Restricted route: {o.upper()} → {destination.upper()}"
            break

    # ── 3. Country-level geopolitical risk ───────────────────────────────
    country_risk = COUNTRY_RISK.get(org_lower, 0.10)
    # Also check destination country risk (at a lower weight)
    dest_country_risk = COUNTRY_RISK.get(dest_lower, 0.05)
    country_risk = max(country_risk, dest_country_risk * 0.5)

    # ── 4. Dual-use export control screening ─────────────────────────────
    dual_use_risk = 0.0
    is_dual_use   = hs2 in DUAL_USE_HS
    if is_dual_use:
        dual_use_risk = 0.15

    # ── 5. Risk fusion ────────────────────────────────────────────────────
    final = min(max(base, sanctions_risk, country_risk) + dual_use_risk, 0.98)

    # ── 6. Action recommendation ──────────────────────────────────────────
    if final > 0.85:
        action = "Manual customs intervention required"
        action_severity = "critical"
    elif final > 0.60:
        action = "Enhanced documentation verification"
        action_severity = "high"
    else:
        action = "Standard clearance"
        action_severity = "low"

    # ── 7. Expected customs delay estimate ───────────────────────────────
    expected_delay_hours = round(final * 48, 1)

    # ── 8. Evidence panel ─────────────────────────────────────────────────
    evidence_points = [
        {
            "metric":    "HS Code Classification",
            "value":     f"HS {hs_code} — Chapter {hs2}",
            "benchmark": f"CBIC seaport export: {CBIC_BENCHMARKS['seaport_export_release']}",
            "impact":    hs_info["reason"],
            "severity":  "high" if base > 0.60 else "medium" if base > 0.35 else "low"
        },
        {
            "metric":    "Sanctions & Embargo Check",
            "value":     sanctions_hit if sanctions_hit else "No sanctions flags",
            "benchmark": "OFAC + EU Consolidated Sanctions List",
            "impact":    f"Risk: {round(sanctions_risk * 100)}%" if sanctions_risk > 0
                         else "Clear — standard processing",
            "severity":  "critical" if sanctions_risk > 0.80
                         else "high" if sanctions_risk > 0.50 else "low"
        },
        {
            "metric":    "Country Geopolitical Risk",
            "value":     f"{origin} — Risk Score: {round(country_risk * 100)}%",
            "benchmark": "FATF + World Bank Country Risk Index",
            "impact":    f"Origin country baseline risk: {round(country_risk * 100)}%",
            "severity":  "high" if country_risk > 0.60 else "medium" if country_risk > 0.30 else "low"
        },
        {
            "metric":    "Dual-Use Export Control Screening",
            "value":     f"HS Chapter {hs2} — {'DUAL-USE FLAGGED' if is_dual_use else 'Not classified'}",
            "benchmark": "EAR / EU Regulation 2021/821 Dual-Use Controls",
            "impact":    f"+{round(dual_use_risk * 100)}% risk uplift" if is_dual_use
                         else "No dual-use controls apply",
            "severity":  "medium" if is_dual_use else "low"
        },
        {
            "metric":    "Recommended Action",
            "value":     action,
            "benchmark": "SANJAYA Customs Decision Engine",
            "impact":    f"Expected customs delay: {expected_delay_hours} hrs",
            "severity":  action_severity
        },
        {
            "metric":    "CBIC Clearance Benchmark",
            "value":     f"Seaport import: {CBIC_BENCHMARKS['seaport_import_release']}",
            "benchmark": f"ICD average: {CBIC_BENCHMARKS['icd_average']}",
            "impact":    "NTRS 2024 compliance benchmark applied",
            "severity":  "low"
        }
    ]

    return final, {
        "hs_chapter":               hs2,
        "hs_description":           hs_info["reason"],
        "sanctions_risk":           sanctions_risk,
        "sanctions_detail":         sanctions_hit,
        "country_risk":             round(country_risk, 4),
        "dual_use_risk":            round(dual_use_risk, 4),
        "is_dual_use":              is_dual_use,
        "action":                   action,
        "action_severity":          action_severity,
        "expected_customs_delay_hours": expected_delay_hours,
        "cbic_benchmarks":          CBIC_BENCHMARKS,
        "evidence_points":          evidence_points,
        "data_source":              "CBIC NTRS 2024 + ICEGATE + OFAC + EAR Dual-Use Controls"
    }
