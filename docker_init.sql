-- Main risk assessments table
CREATE TABLE IF NOT EXISTS risk_assessments (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    vessel_id VARCHAR(100),
    origin VARCHAR(200),
    destination VARCHAR(200),
    route VARCHAR(400),
    risk_score DECIMAL(5,2),
    risk_level VARCHAR(20),
    recommendation TEXT,
    p_delay DECIMAL(6,4),
    s_weather DECIMAL(6,4),
    s_geo DECIMAL(6,4),
    c_port DECIMAL(6,4),
    customs_risk DECIMAL(6,4),
    weather_condition VARCHAR(200),
    geo_headline TEXT,
    days_scheduled INTEGER,
    transport_mode VARCHAR(50) DEFAULT 'sea',
    shap_top_factor VARCHAR(200),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Rerouting options table
CREATE TABLE IF NOT EXISTS rerouting_options (
    id SERIAL PRIMARY KEY,
    assessment_id INTEGER REFERENCES risk_assessments(id),
    route_name VARCHAR(200),
    extra_days INTEGER,
    on_time_probability VARCHAR(10),
    extra_cost VARCHAR(50),
    verdict VARCHAR(100)
);

-- Index for fast risk level queries
CREATE INDEX IF NOT EXISTS idx_risk_level ON risk_assessments(risk_level);
CREATE INDEX IF NOT EXISTS idx_timestamp ON risk_assessments(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_route ON risk_assessments(origin, destination);
