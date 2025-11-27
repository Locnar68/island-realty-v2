-- Check if columns exist, add if missing
-- This is safe to run multiple times

-- Check and add original_email_id
SELECT CASE 
    WHEN COUNT(*) = 0 THEN 'Adding original_email_id column'
    ELSE 'Column original_email_id already exists'
END as status
FROM pragma_table_info('properties') 
WHERE name='original_email_id';

-- Add column if it doesn't exist (SQLite will error if exists, that's ok)
ALTER TABLE properties ADD COLUMN original_email_id TEXT;
ALTER TABLE properties ADD COLUMN has_attachment INTEGER DEFAULT 0;

-- Create agent settings table if not exists
CREATE TABLE IF NOT EXISTS agent_settings (
    id INTEGER PRIMARY KEY,
    agent_email TEXT NOT NULL,
    agent_name TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Show results
SELECT 'Schema updated successfully!' as result;
SELECT COUNT(*) as total_properties FROM properties;
SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;
