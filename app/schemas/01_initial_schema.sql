-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Users table is managed by Supabase Auth

-- Forest Rights table
CREATE TABLE IF NOT EXISTS forest_rights (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('individual', 'community')),
    area_hectares FLOAT NOT NULL,
    location JSONB NOT NULL,
    geom GEOMETRY(POINT, 4326), -- PostGIS geometry column
    applicant_id UUID NOT NULL REFERENCES auth.users(id),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Create index on geometry column
CREATE INDEX IF NOT EXISTS forest_rights_geom_idx ON forest_rights USING GIST (geom);

-- Schemes table
CREATE TABLE IF NOT EXISTS schemes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('financial', 'educational', 'healthcare', 'livelihood', 'infrastructure', 'other')),
    eligibility_criteria TEXT NOT NULL,
    benefits TEXT NOT NULL,
    application_process TEXT NOT NULL,
    documents_required TEXT[] NOT NULL,
    start_date TIMESTAMP WITH TIME ZONE NOT NULL,
    end_date TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Resources table
CREATE TABLE IF NOT EXISTS resources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('document', 'video', 'audio', 'link', 'other')),
    url TEXT NOT NULL,
    language TEXT NOT NULL,
    tags TEXT[] DEFAULT '{}',
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Feedback table
CREATE TABLE IF NOT EXISTS feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id),
    type TEXT NOT NULL CHECK (type IN ('bug', 'feature_request', 'general', 'question')),
    subject TEXT NOT NULL,
    message TEXT NOT NULL,
    email TEXT NOT NULL,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    is_resolved BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- LLM Queries table
CREATE TABLE IF NOT EXISTS llm_queries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id),
    query_text TEXT NOT NULL,
    context JSONB,
    response JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Trigger to update the geom column from location JSONB
CREATE OR REPLACE FUNCTION update_geom_from_location()
RETURNS TRIGGER AS $$
BEGIN
    NEW.geom = ST_SetSRID(
        ST_MakePoint(
            (NEW.location->>'longitude')::float,
            (NEW.location->>'latitude')::float
        ),
        4326
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_forest_rights_geom
BEFORE INSERT OR UPDATE ON forest_rights
FOR EACH ROW
EXECUTE FUNCTION update_geom_from_location();

-- Trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_forest_rights_modtime
BEFORE UPDATE ON forest_rights
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();

CREATE TRIGGER update_schemes_modtime
BEFORE UPDATE ON schemes
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();

CREATE TRIGGER update_resources_modtime
BEFORE UPDATE ON resources
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();

-- Function to sum area by type
CREATE OR REPLACE FUNCTION sum_area_by_type(type_filter TEXT)
RETURNS TABLE (sum FLOAT) AS $$
BEGIN
    RETURN QUERY
    SELECT COALESCE(SUM(area_hectares), 0)
    FROM forest_rights
    WHERE type = type_filter;
END;
$$ LANGUAGE plpgsql;

-- Function to count users
CREATE OR REPLACE FUNCTION count_users()
RETURNS TABLE (count BIGINT) AS $$
BEGIN
    RETURN QUERY
    SELECT COUNT(*)
    FROM auth.users;
END;
$$ LANGUAGE plpgsql;

-- Function to count active users
CREATE OR REPLACE FUNCTION count_active_users()
RETURNS TABLE (count BIGINT) AS $$
BEGIN
    RETURN QUERY
    SELECT COUNT(*)
    FROM auth.users
    WHERE raw_user_meta_data->>'is_active' = 'true';
END;
$$ LANGUAGE plpgsql;

-- Function to count inactive users
CREATE OR REPLACE FUNCTION count_inactive_users()
RETURNS TABLE (count BIGINT) AS $$
BEGIN
    RETURN QUERY
    SELECT COUNT(*)
    FROM auth.users
    WHERE raw_user_meta_data->>'is_active' = 'false';
END;
$$ LANGUAGE plpgsql;

-- Function to get recent users
CREATE OR REPLACE FUNCTION get_recent_users(limit_count INTEGER)
RETURNS TABLE (
    id UUID,
    email TEXT,
    created_at TIMESTAMP WITH TIME ZONE,
    full_name TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        u.id,
        u.email,
        u.created_at,
        u.raw_user_meta_data->>'full_name' as full_name
    FROM auth.users u
    ORDER BY u.created_at DESC
    LIMIT limit_count;
END;
$$ LANGUAGE plpgsql;

-- Function to get recommended schemes for a user
CREATE OR REPLACE FUNCTION get_recommended_schemes(user_id_param UUID)
RETURNS TABLE (
    id UUID,
    name TEXT,
    description TEXT,
    type TEXT,
    benefits TEXT
) AS $$
BEGIN
    -- This is a placeholder implementation
    -- In a real system, you would implement recommendation logic based on user data
    RETURN QUERY
    SELECT 
        s.id,
        s.name,
        s.description,
        s.type,
        s.benefits
    FROM schemes s
    WHERE s.is_active = TRUE
    ORDER BY s.created_at DESC
    LIMIT 5;
END;
$$ LANGUAGE plpgsql;

-- Function to get recommended resources for a user
CREATE OR REPLACE FUNCTION get_recommended_resources(user_id_param UUID)
RETURNS TABLE (
    id UUID,
    title TEXT,
    description TEXT,
    type TEXT,
    url TEXT
) AS $$
BEGIN
    -- This is a placeholder implementation
    -- In a real system, you would implement recommendation logic based on user data
    RETURN QUERY
    SELECT 
        r.id,
        r.title,
        r.description,
        r.type,
        r.url
    FROM resources r
    ORDER BY r.created_at DESC
    LIMIT 5;
END;
$$ LANGUAGE plpgsql;