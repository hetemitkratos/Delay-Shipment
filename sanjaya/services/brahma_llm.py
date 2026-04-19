"""
services/brahma_llm.py — BRAHMA Intelligence Service Layer

LLM Engine: Google Gemini 2.0 Flash (via google-genai)

Security contract:
  - All keys read from env / .env ONLY
  - Keys are NEVER logged, printed, or returned in any API response
"""
import os
import json
import re
import logging
from typing import Optional
from dotenv import load_dotenv

_env_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
load_dotenv(dotenv_path=_env_path, override=False)

logger = logging.getLogger("sanjaya.brahma_llm")

# ── Load and configure OpenAI ──────────────────────────────────────
_openai_client = None

def _configure_openai():
    global _openai_client
    if _openai_client:
        return True
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.warning("[BRAHMA-LLM] OPENAI_API_KEY not set")
        return False
        
    try:
        from openai import OpenAI
        _openai_client = OpenAI(api_key=api_key)
        # Smoke-test
        _openai_client.models.list()
        logger.info("[BRAHMA-LLM] OpenAI client ready (gpt-4o-mini)")
        return True
    except Exception as exc:
        logger.error(f"[BRAHMA-LLM] OpenAI init failed: {type(exc).__name__}")
        return False


def llm_available() -> bool:
    """Returns True if the primary LLM is configured."""
    return bool(os.getenv("OPENAI_API_KEY"))


def gemini_generate(prompt: str) -> Optional[str]:
    """
    Generic internal function using OpenAI.
    Kept the name gemini_generate to maintain seamless compatibility.
    """
    if not _configure_openai() or not _openai_client:
        return None
        
    try:
        response = _openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": "You are BRAHMA, logarithmic logistics intelligence executive. Answer exactly with the requested format."},
                      {"role": "user", "content": prompt}],
            max_tokens=8000,
            temperature=0.3
        )
        if response.choices:
            return response.choices[0].message.content
    except Exception as exc:
        logger.warning(f"[BRAHMA-LLM] OpenAI failed: {type(exc).__name__}: {exc}")
    return None


def clean_json(raw: str) -> dict:
    """Strip markdown fences and parse JSON. Returns error dict on failure."""
    if not raw:
        return {"error": "Empty response"}
    try:
        clean = raw.strip()
        if "```" in clean:
            clean = re.sub(r"```json?\n?", "", clean).replace("```", "")
        return json.loads(clean.strip())
    except Exception as exc:
        logger.warning(f"[BRAHMA-LLM] JSON parse error: {exc}")
        return {"error": str(exc), "raw": raw[:500]}


# ─────────────────────────────────────────────────────────────────
# BRAHMA Intelligence Functions
# ─────────────────────────────────────────────────────────────────

def brahma_reason(payload: dict, secondary_fallback=None) -> str:
    """Core strategic reasoning — plain text output."""
    prompt = f"""
You are BRAHMA, SANJAYA's supreme logistics intelligence strategist.
You are a senior supply chain risk analyst with deep expertise in maritime law,
customs regulations, geopolitical risk, and ML-driven supply chain intelligence.
Be precise, authoritative, and actionable.

Analyze the following multi-agent risk assessment:
{json.dumps(payload, indent=2, default=str)}

Provide a comprehensive strategic analysis covering:
1. Root cause analysis — WHY is the risk at this level?
2. Top 3 risk escalation factors (with quantified contribution)
3. Mitigation steps — specific, operational, time-bound
4. Route and customs recommendations
5. Human-readable executive summary (4-5 sentences, CEO-level)
"""
    result = gemini_generate(prompt)
    if result:
        return result
    if secondary_fallback:
        # Fallback expects (prompt, system) so we pass an empty system
        return secondary_fallback(prompt, "", max_tokens=1500) or ""
    return ""


def generate_structured_recommendation(
    agent_results: dict,
    payload: dict,
    secondary_fallback=None,
) -> dict:
    breakdown = agent_results.get("breakdown", {})
    evidence  = agent_results.get("evidence", {})
    customs   = evidence.get("customs", {})
    weather   = evidence.get("weather", {})
    geo       = evidence.get("geopolitics", {})
    ml_ev     = evidence.get("ml", {})

    p_delay  = breakdown.get("p_delay", 0)
    s_weather= breakdown.get("s_weather", 0)
    s_geo    = breakdown.get("s_geo", 0)
    c_port   = breakdown.get("c_port", 0)
    c_risk   = breakdown.get("customs_risk", 0)
    risk_sc  = agent_results.get("risk_score", 0)
    risk_lv  = agent_results.get("risk_level", "LOW")
    route    = payload.get("origin", "?") + " → " + payload.get("destination", "?")

    prompt = f"""You are BRAHMA, SANJAYA's chief logistics risk strategist.
A CEO will read this. Be specific, data-driven, and authoritative.
Return ONLY valid JSON — no markdown, no extra text.

=== SHIPMENT PROFILE ===
Route: {route}
Mode: {payload.get('transport_mode', 'sea').upper()} | Vessel: {payload.get('vessel_id', 'N/A')}
Departure: {payload.get('departure_date', 'N/A')} | Qty: {payload.get('quantity', 'N/A')} units

=== LIVE AGENT READINGS ===
NIDHI  (ML XGBoost delay probability) : {p_delay:.4f}  ({round(p_delay*100,1)}% delay chance)
  Top SHAP drivers: {ml_ev.get('top_features', ['unknown'])[:3]}
VAYU   (Weather risk)                 : {s_weather:.4f} ({round(s_weather*100,1)}%)
  Condition: {weather.get('condition', 'unknown')} | Wind: {weather.get('wind_speed','?')}m/s | Visibility: {weather.get('visibility','?')}km
SANCHAR (Geopolitical risk)           : {s_geo:.4f}  ({round(s_geo*100,1)}%)
  Top headline: {geo.get('top_headline', 'No major events')[:120]}
  Alert level: {geo.get('alert_level', 'N/A')}
DARPANA (Port/Transport congestion)   : {c_port:.4f}  ({round(c_port*100,1)}%)
VIVEKA  (Customs & compliance)        : {c_risk:.4f}  ({round(c_risk*100,1)}%)
  Action: {customs.get('action', 'standard_check')}
  Expected customs delay: {customs.get('expected_customs_delay_hours', 0)}h
  Sanctions: {customs.get('sanctions_detail', 'None')}
  Dual-use flag: {customs.get('is_dual_use', False)}
  HS code risk: {customs.get('hs_risk_level', 'N/A')}

=== COMPOSITE RESULT ===
FINAL RISK SCORE : {risk_sc} / 100
RISK LEVEL       : {risk_lv}
RULE OVERRIDES   : {agent_results.get('rule_overrides', [])}

=== REQUIRED OUTPUT (strict JSON) ===
{{
  "executive_summary": "3-sentence CEO-level summary citing the actual risk score, dominant factors, and business consequence",
  "root_cause_analysis": "Detailed 4-5 sentence paragraph. Name exactly which agents are elevated (use actual numbers), why they are elevated (cite weather condition, geo headline, customs action), and how they interact to produce the final score",
  "business_impact": "2-3 sentences on operational, financial, and reputational consequences of this risk level for this specific route",
  "per_agent_intelligence": [
    {{
      "agent": "NIDHI",
      "risk": {round(p_delay*100,1)},
      "contribution": "detailed 2-sentence explanation of WHY this ML score is this number — cite SHAP drivers and what they mean for this route"
    }},
    {{
      "agent": "VAYU",
      "risk": {round(s_weather*100,1)},
      "contribution": "2-sentence explanation citing actual weather condition, wind speed, and maritime safety implication"
    }},
    {{
      "agent": "SANCHAR",
      "risk": {round(s_geo*100,1)},
      "contribution": "2-sentence explanation citing the actual geopolitical headline/alert level and its impact on this corridor"
    }},
    {{
      "agent": "DARPANA",
      "risk": {round(c_port*100,1)},
      "contribution": "2-sentence explanation of port congestion or transport mode risk for this specific route"
    }},
    {{
      "agent": "VIVEKA",
      "risk": {round(c_risk*100,1)},
      "contribution": "2-sentence explanation of customs action, expected delay, and HS code / sanctions implications"
    }}
  ],
  "alternative_scenarios": [
    "Specific rerouting option with named alternative corridor and projected risk reduction",
    "Mode upgrade option with cost/time tradeoff for this route",
    "Timing or hold recommendation with rationale based on current conditions"
  ],
  "recommended_actions": [
    "IMMEDIATE (within 2h): specific action based on dominant risk factor",
    "SHORT-TERM (24h): specific action tied to customs/weather forecast",
    "STRATEGIC (72h): contingency planning action for this corridor"
  ],
  "verdict": "One powerful paragraph (3-4 sentences) that names the key risk, cites the actual score, gives a clear PROCEED / HOLD / REROUTE directive, and states the tipping point that would change this assessment",
  "priority": "{('critical' if risk_sc >= 85 else 'high' if risk_sc >= 65 else 'medium' if risk_sc >= 45 else 'low')}"
}}"""

    raw = gemini_generate(prompt)
    if not raw and secondary_fallback:
        raw = secondary_fallback(prompt, "Return ONLY valid JSON.", max_tokens=1200)

    if raw:
        result = clean_json(raw)
        if "error" not in result:
            return result

    # ── Fully dynamic deterministic fallback ────────────────────────────────
    # (runs only if Gemini is completely unreachable)
    agents = [
        ("NIDHI",   p_delay,   "ML XGBoost"),
        ("VAYU",    s_weather, "Weather"),
        ("SANCHAR", s_geo,     "Geopolitics"),
        ("DARPANA", c_port,    "Port/Transport"),
        ("VIVEKA",  c_risk,    "Customs"),
    ]
    dominant_agent, dominant_val, dominant_label = max(agents, key=lambda x: x[1])

    priority = (
        "critical" if risk_sc >= 85 else
        "high"     if risk_sc >= 65 else
        "medium"   if risk_sc >= 45 else
        "low"
    )
    directive = "HOLD and reroute" if risk_sc >= 75 else "PROCEED with heightened monitoring" if risk_sc >= 45 else "PROCEED"

    # Build per-agent detailed descriptions from live data
    weather_cond = weather.get('condition', 'nominal')
    geo_headline = geo.get('top_headline', 'No major geopolitical events detected')[:100]
    customs_action = customs.get('action', 'standard_check')
    customs_delay  = customs.get('expected_customs_delay_hours', 0)
    shap_top       = ml_ev.get('top_features', ['shipping mode', 'route distance', 'season'])[:2]

    per_agent = [
        {
            "agent": "NIDHI",
            "risk": round(p_delay * 100, 1),
            "contribution": (
                f"XGBoost model predicts a {round(p_delay*100,1)}% delay probability for this {route} shipment. "
                f"Top contributing SHAP features are {shap_top}, indicating elevated structural route risk."
            )
        },
        {
            "agent": "VAYU",
            "risk": round(s_weather * 100, 1),
            "contribution": (
                f"Current weather along the {route} corridor is '{weather_cond}' with "
                f"wind at {weather.get('wind_speed','?')}m/s and visibility {weather.get('visibility','?')}km. "
                f"This yields a {round(s_weather*100,1)}% weather risk score — "
                + ("above safe maritime operating thresholds." if s_weather > 0.5 else "within acceptable operating limits.")
            )
        },
        {
            "agent": "SANCHAR",
            "risk": round(s_geo * 100, 1),
            "contribution": (
                f"Geopolitical monitoring returned alert level '{geo.get('alert_level','NORMAL')}' for this corridor. "
                f"Lead intelligence signal: '{geo_headline}'. "
                + (f"This elevates transit risk to {round(s_geo*100,1)}% — rerouting should be evaluated." if s_geo > 0.5
                   else f"Geopolitical score of {round(s_geo*100,1)}% is within normal operating parameters.")
            )
        },
        {
            "agent": "DARPANA",
            "risk": round(c_port * 100, 1),
            "contribution": (
                f"Port congestion and transport mode analysis for {payload.get('transport_mode','sea').upper()} "
                f"on the {route} route yields a {round(c_port*100,1)}% congestion risk. "
                + ("Significant berth wait times expected — consider pre-booking priority docking." if c_port > 0.5
                   else "Port conditions are currently within acceptable congestion thresholds.")
            )
        },
        {
            "agent": "VIVEKA",
            "risk": round(c_risk * 100, 1),
            "contribution": (
                f"Customs intelligence flags a '{customs_action}' protocol for this cargo, "
                f"with an expected clearance time of {customs_delay}h. "
                + (f"Sanctions check: {customs.get('sanctions_detail','None')}. Dual-use flag: {customs.get('is_dual_use', False)}. "
                   "Proactive customs broker engagement is strongly recommended." if c_risk > 0.3
                   else "Compliance profile is clean — standard processing expected.")
            )
        },
    ]

    alt_scenarios = [
        f"Reroute via alternative corridor bypassing primary {dominant_label} risk zone — projected score reduction of 15-25 points.",
        f"Upgrade to air freight for time-critical cargo — eliminates weather and port risk at +200-300% freight premium.",
        f"Hold departure for 24-72h to allow geopolitical conditions to stabilize — particularly if {geo_headline[:60]}... resolves.",
    ]

    actions = [
        f"IMMEDIATE (2h): Alert operations team — {dummy_agt(dominant_agent, dominant_val)} is the primary risk driver at {round(dominant_val*100,1)}%. Escalate to risk committee if score exceeds 80.",
        f"SHORT-TERM (24h): Engage customs broker for pre-clearance on HS code {payload.get('hs_code','N/A')} — expected delay {customs_delay}h can be reduced by 40%.",
        f"STRATEGIC (72h): Model alternate routing via low-risk corridor. Brief CEO if {dominant_label} index does not improve within 48h.",
    ]

    verdict = (
        f"BRAHMA assessment for {route} yields a composite risk score of {risk_sc}/100 ({risk_lv}). "
        f"The dominant driver is {dominant_agent} ({dominant_label}) at {round(dominant_val*100,1)}%, "
        f"compounded by customs action '{customs_action}' and geopolitical signal '{geo_headline[:60]}...'. "
        f"Directive: {directive}. "
        f"Reassess immediately if {dominant_label} score exceeds {round(dominant_val*100 + 15, 0)} or a new "
        f"geopolitical escalation is detected on this corridor."
    )

    return {
        "executive_summary": (
            f"BRAHMA risk assessment for {route} ({payload.get('transport_mode','sea').upper()}) "
            f"returns a composite score of {risk_sc}/100, classified as {risk_lv}. "
            f"The primary escalation factor is {dominant_agent} ({dominant_label}) at {round(dominant_val*100,1)}%, "
            f"compounded by a customs clearance protocol of '{customs_action}'. "
            f"Immediate operational action is {'required' if risk_sc >= 65 else 'recommended as a precaution'}."
        ),
        "root_cause_analysis": (
            f"The {risk_sc}/100 composite score on the {route} corridor is driven by {dominant_agent} ({dominant_label}) "
            f"scoring {round(dominant_val*100,1)}% — the single largest contributor to the non-linear risk formula. "
            f"VAYU reports '{weather_cond}' conditions at {weather.get('wind_speed','?')}m/s, contributing {round(s_weather*100,1)}% weather risk. "
            f"SANCHAR's geopolitical monitoring detected alert level '{geo.get('alert_level','NORMAL')}', driven by: {geo_headline[:80]}. "
            f"VIVEKA flags a '{customs_action}' customs protocol with {customs_delay}h expected processing, "
            f"adding friction that amplifies base delays already predicted by NIDHI's ML engine."
        ),
        "business_impact": (
            f"A {risk_lv} risk shipment on the {route} route carries significant operational exposure. "
            f"Delays of {max(customs_delay, round(p_delay*72, 0))}h+ are probable given current agent readings, "
            f"directly impacting downstream distribution and contractual SLAs. "
            f"Financial exposure includes demurrage, expediting costs, and potential SLA penalty clauses."
        ),
        "per_agent_intelligence": per_agent,
        "alternative_scenarios": alt_scenarios,
        "recommended_actions": actions,
        "verdict": verdict,
        "priority": priority,
    }


def dummy_agt(agent, val):
    """Small helper for readable action strings."""
    labels = {"NIDHI":"ML delay model","VAYU":"weather system","SANCHAR":"geopolitical monitor","DARPANA":"port congestion tracker","VIVEKA":"customs compliance engine"}
    return labels.get(agent, agent)


def generate_scenario_analysis(
    agent_results: dict,
    payload: dict,
    secondary_fallback=None,
) -> dict:
    breakdown = agent_results.get("breakdown", {})
    prompt = f"""
You are BRAHMA's scenario simulation engine.
Return ONLY valid JSON.

CURRENT SHIPMENT STATE:
Route: {payload.get('origin')} → {payload.get('destination')} ({payload.get('transport_mode','sea').upper()})
Current Risk Score: {agent_results.get('risk_score')} / 100 ({agent_results.get('risk_level')})

Agent Breakdown:
- ML Delay (NIDHI):      {breakdown.get('p_delay', 0):.3f}
- Weather (VAYU):        {breakdown.get('s_weather', 0):.3f}
- Geopolitics (SANCHAR): {breakdown.get('s_geo', 0):.3f}
- Transport (DARPANA):   {breakdown.get('c_port', 0):.3f}
- Customs (VIVEKA):      {breakdown.get('customs_risk', 0):.3f}

Simulate 4 mitigation scenarios and estimate the new risk score for each:
1. "Reroute Shipment"
2. "Upgrade Shipping Mode"
3. "Expedite Customs Documentation"
4. "Hold Shipment"

Format ONLY as JSON:
{{
  "scenarios": [
    {{
      "scenario": "scenario name",
      "assumption": "what changes / what is assumed",
      "projected_risk_score": number (0-100),
      "projected_risk_level": "LOW" or "MEDIUM" or "HIGH" or "CRITICAL",
      "benefit": "specific benefit description",
      "cost_estimate": "$X or X days extra",
      "recommendation": "PROCEED" or "EVALUATE" or "NOT ADVISED" or "LAST RESORT"
    }}
  ],
  "best_scenario": "name of best scenario",
  "simulation_confidence": "HIGH" or "MEDIUM" or "LOW"
}}
"""
    raw = gemini_generate(prompt)
    if not raw and secondary_fallback:
        raw = secondary_fallback(prompt, "Return ONLY valid JSON.", max_tokens=1000)

    if raw:
        result = clean_json(raw)
        if "error" not in result:
            return result

    # Deterministic fallback
    base = agent_results.get("risk_score", 50)
    return {
        "scenarios": [
            {
                "scenario": "Reroute Shipment",
                "assumption": "Alternative route avoiding high-risk zones",
                "projected_risk_score": round(max(base - 20.0, 10.0), 1),
                "projected_risk_level": "MEDIUM" if base >= 65 else "LOW",
                "benefit": "Avoids primary risk corridor",
                "cost_estimate": "+$80,000 / +7 days",
                "recommendation": "EVALUATE",
            },
            {
                "scenario": "Upgrade Shipping Mode",
                "assumption": "Switch to air freight for critical cargo",
                "projected_risk_score": round(max(base - 15.0, 15.0), 1),
                "projected_risk_level": "MEDIUM" if base >= 65 else "LOW",
                "benefit": "Reduces transit time and weather exposure",
                "cost_estimate": "+300% freight cost",
                "recommendation": "EVALUATE",
            },
            {
                "scenario": "Expedite Customs Documentation",
                "assumption": "Pre-clearance + customs broker engagement",
                "projected_risk_score": round(max(base - 10.0, 20.0), 1),
                "projected_risk_level": "HIGH" if base >= 75 else "MEDIUM",
                "benefit": "Reduces customs delay risk by 30-40%",
                "cost_estimate": "+$5,000 broker fees",
                "recommendation": "PROCEED",
            },
            {
                "scenario": "Hold Shipment",
                "assumption": "Delay departure by 7-14 days",
                "projected_risk_score": round(max(base - 25.0, 10.0), 1),
                "projected_risk_level": "LOW" if base < 75 else "MEDIUM",
                "benefit": "Allows geopolitical / weather conditions to improve",
                "cost_estimate": "$15,000/day storage",
                "recommendation": "LAST RESORT",
            },
        ],
        "best_scenario": "Expedite Customs Documentation",
        "simulation_confidence": "MEDIUM",
    }


def generate_fusion_reasoning(
    agent_results: dict,
    secondary_fallback=None,
) -> dict:
    breakdown = agent_results.get("breakdown", {})
    p   = breakdown.get("p_delay", 0)
    w   = breakdown.get("s_weather", 0)
    g   = breakdown.get("s_geo", 0)
    cp  = breakdown.get("c_port", 0)
    cv  = breakdown.get("customs_risk", 0)

    contrib_delay   = round(0.50 * (p ** 1.8) * 100, 2)
    contrib_weather = round(0.18 * w * 100, 2)
    contrib_geo     = round(0.20 * (g ** 1.8) * 100, 2)
    contrib_port    = round(0.12 * cp * 100, 2)
    rs_raw = contrib_delay + contrib_weather + contrib_geo + contrib_port

    agents_data = [
        {"agent": "NIDHI",   "weight": 0.50, "score": p,  "contribution": contrib_delay,   "label": "ML Delay Probability"},
        {"agent": "VAYU",    "weight": 0.18, "score": w,  "contribution": contrib_weather, "label": "Weather Risk"},
        {"agent": "SANCHAR", "weight": 0.20, "score": g,  "contribution": contrib_geo,     "label": "Geopolitical Risk"},
        {"agent": "DARPANA", "weight": 0.12, "score": cp, "contribution": contrib_port,    "label": "Transport Risk"},
    ]
    dominant = max(agents_data, key=lambda x: x["contribution"])

    prompt = f"""
You are BRAHMA's mathematical validation engine.
Explain risk score computation in plain English.
Return ONLY valid JSON.

RISK SCORE COMPUTATION for {agent_results.get('route', 'Unknown Route')}:

Formula: RS = (0.50 × P^1.8) + (0.18 × W) + (0.20 × G^1.8) + (0.12 × C)

Step-by-step:
1. NIDHI   (ML, w=0.50): 0.50 × {p}^1.8 × 100 = {contrib_delay}
2. VAYU    (Weather, w=0.18): 0.18 × {w} × 100 = {contrib_weather}
3. SANCHAR (Geo, w=0.20): 0.20 × {g}^1.8 × 100 = {contrib_geo}
4. DARPANA (Port, w=0.12): 0.12 × {cp} × 100 = {contrib_port}
Raw RS = {rs_raw:.1f} → Final (after overrides): {agent_results.get('risk_score')}

VIVEKA (Customs, standalone): {cv:.4f} | Action: {breakdown.get('customs_action','N/A')}
Dominant factor: {dominant['agent']} contributing {dominant['contribution']} points

Format ONLY as JSON:
{{
  "formula_narrative": "2-3 sentence plain-English explanation... (e.g., 'The final risk score of X is driven primarily by Y...')",
  "agent_contributions": [
    {{
      "agent": "agent name",
      "weight": number,
      "score": number,
      "contribution": number,
      "narrative": "1 sentence explanation of this agent's contribution"
    }}
  ],
  "dominant_factor": "AGENT NAME (e.g. SANCHAR)",
  "sensitivity": "HIGH or MEDIUM or LOW"
}}
"""
    raw = gemini_generate(prompt)
    if not raw and secondary_fallback:
        raw = secondary_fallback(prompt, "Return ONLY valid JSON.", max_tokens=700)

    if raw:
        result = clean_json(raw)
        if "error" not in result:
            return result

    # Deterministic fallback
    return {
        "formula_narrative": (
            f"The final risk score of {agent_results.get('risk_score')} is driven primarily by "
            f"{dominant['agent']} ({dominant['label']}) contributing {dominant['contribution']:.1f} points. "
            f"The non-linear formula amplifies high-scoring factors via squaring."
        ),
        "agent_contributions": [
            {
                "agent": a["agent"],
                "weight": a["weight"],
                "score": round(a["score"], 4),
                "contribution": a["contribution"],
                "narrative": f"{a['label']} scored {a['score']*100:.1f}%, contributing {a['contribution']} risk points.",
            }
            for a in agents_data
        ],
        "dominant_factor": dominant['agent'],
        "sensitivity": "HIGH" if dominant['contribution'] > 30 else "MEDIUM",
    }
