-- Update database schema for email forwarding feature
-- Run this on the server to add new columns

-- Add columns to properties table
ALTER TABLE properties ADD COLUMN original_email_id TEXT;
ALTER TABLE properties ADD COLUMN has_attachment INTEGER DEFAULT 0;

-- Create agent settings table
CREATE TABLE IF NOT EXISTS agent_settings (
    id INTEGER PRIMARY KEY,
    agent_email TEXT NOT NULL,
    agent_name TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default agent
INSERT INTO agent_settings (agent_email, agent_name) 
VALUES ('todd@iarny.com', 'Todd Yovino');
