-- Insights and Analytics Schema
-- This schema tracks statistical data for the Insights Dashboard

-- Monthly Statistics table
CREATE TABLE IF NOT EXISTS monthly_statistics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    state TEXT NOT NULL,
    district TEXT,
    month INTEGER NOT NULL CHECK (month >= 1 AND month <= 12),
    year INTEGER NOT NULL,
    claims_submitted INTEGER NOT NULL DEFAULT 0,
    claims_verified INTEGER NOT NULL DEFAULT 0,
    claims_granted INTEGER NOT NULL DEFAULT 0,
    claims_rejected INTEGER NOT NULL DEFAULT 0,
    avg_processing_days FLOAT,
    total_area_claimed_hectares FLOAT,
    total_area_granted_hectares FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE,
    UNIQUE(state, district, month, year)
);

-- District Performance table
CREATE TABLE IF NOT EXISTS district_performance (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    state TEXT NOT NULL,
    district TEXT NOT NULL,
    month INTEGER NOT NULL CHECK (month >= 1 AND month <= 12),
    year INTEGER NOT NULL,
    efficiency_score FLOAT CHECK (efficiency_score >= 0 AND efficiency_score <= 100),
    improvement_percentage FLOAT,
    total_villages INTEGER,
    villages_covered INTEGER,
    coverage_percentage FLOAT CHECK (coverage_percentage >= 0 AND coverage_percentage <= 100),
    claims_processed INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE,
    UNIQUE(state, district, month, year)
);

-- State Geo Data table for map visualization
CREATE TABLE IF NOT EXISTS state_geo_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    state_name TEXT UNIQUE NOT NULL,
    state_code TEXT UNIQUE NOT NULL,
    geojson JSONB NOT NULL,
    total_claims INTEGER NOT NULL DEFAULT 0,
    verified_claims INTEGER NOT NULL DEFAULT 0,
    granted_claims INTEGER NOT NULL DEFAULT 0,
    coverage_percentage FLOAT CHECK (coverage_percentage >= 0 AND coverage_percentage <= 100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_monthly_stats_state_date 
ON monthly_statistics(state, year, month);

CREATE INDEX IF NOT EXISTS idx_monthly_stats_district_date 
ON monthly_statistics(district, year, month);

CREATE INDEX IF NOT EXISTS idx_district_perf_state 
ON district_performance(state, year, month);

CREATE INDEX IF NOT EXISTS idx_district_perf_efficiency 
ON district_performance(efficiency_score DESC);

-- Trigger to update updated_at timestamp
CREATE TRIGGER update_monthly_statistics_modtime
BEFORE UPDATE ON monthly_statistics
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();

CREATE TRIGGER update_district_performance_modtime
BEFORE UPDATE ON district_performance
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();

CREATE TRIGGER update_state_geo_data_modtime
BEFORE UPDATE ON state_geo_data
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();

-- Function to get overall statistics
CREATE OR REPLACE FUNCTION get_overall_statistics()
RETURNS TABLE (
    total_claims_submitted BIGINT,
    total_claims_verified BIGINT,
    total_claims_granted BIGINT,
    avg_turnaround_time FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COALESCE(SUM(claims_submitted), 0)::BIGINT as total_claims_submitted,
        COALESCE(SUM(claims_verified), 0)::BIGINT as total_claims_verified,
        COALESCE(SUM(claims_granted), 0)::BIGINT as total_claims_granted,
        COALESCE(AVG(avg_processing_days), 0)::FLOAT as avg_turnaround_time
    FROM monthly_statistics
    WHERE year = EXTRACT(YEAR FROM CURRENT_DATE);
END;
$$ LANGUAGE plpgsql;

-- Function to get monthly trends for a specific timeframe
CREATE OR REPLACE FUNCTION get_monthly_trends(months_count INTEGER)
RETURNS TABLE (
    month_year TEXT,
    submitted INTEGER,
    verified INTEGER,
    granted INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        TO_CHAR(TO_DATE(ms.year || '-' || ms.month || '-01', 'YYYY-MM-DD'), 'Mon YYYY') as month_year,
        SUM(ms.claims_submitted)::INTEGER as submitted,
        SUM(ms.claims_verified)::INTEGER as verified,
        SUM(ms.claims_granted)::INTEGER as granted
    FROM monthly_statistics ms
    WHERE TO_DATE(ms.year || '-' || ms.month || '-01', 'YYYY-MM-DD') >= 
          CURRENT_DATE - INTERVAL '1 month' * months_count
    GROUP BY ms.year, ms.month
    ORDER BY ms.year, ms.month;
END;
$$ LANGUAGE plpgsql;

-- Function to get state-wise comparison
CREATE OR REPLACE FUNCTION get_state_comparison()
RETURNS TABLE (
    state_name TEXT,
    submitted BIGINT,
    verified BIGINT,
    granted BIGINT,
    efficiency FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        ms.state as state_name,
        SUM(ms.claims_submitted) as submitted,
        SUM(ms.claims_verified) as verified,
        SUM(ms.claims_granted) as granted,
        CASE 
            WHEN SUM(ms.claims_submitted) > 0 
            THEN ROUND((SUM(ms.claims_granted)::FLOAT / SUM(ms.claims_submitted)::FLOAT * 100)::NUMERIC, 2)::FLOAT
            ELSE 0.0
        END as efficiency
    FROM monthly_statistics ms
    WHERE ms.year = EXTRACT(YEAR FROM CURRENT_DATE)
    GROUP BY ms.state
    ORDER BY efficiency DESC;
END;
$$ LANGUAGE plpgsql;

-- Function to get top performing districts
CREATE OR REPLACE FUNCTION get_top_districts(limit_count INTEGER)
RETURNS TABLE (
    district_name TEXT,
    state_name TEXT,
    improvement_pct FLOAT,
    claims_count INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        dp.district as district_name,
        dp.state as state_name,
        COALESCE(dp.improvement_percentage, 0.0)::FLOAT as improvement_pct,
        dp.claims_processed as claims_count
    FROM district_performance dp
    WHERE dp.year = EXTRACT(YEAR FROM CURRENT_DATE)
    ORDER BY dp.improvement_percentage DESC NULLS LAST
    LIMIT limit_count;
END;
$$ LANGUAGE plpgsql;
