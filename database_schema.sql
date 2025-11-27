-- ================================================================
-- ISLAND ADVANTAGE REALTY - DATABASE SCHEMA
-- Property Management System with Email Integration
-- ================================================================

-- Main properties table - stores all listing data
CREATE TABLE IF NOT EXISTS properties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mls_number VARCHAR(50) UNIQUE NOT NULL,
    
    -- Address Information
    address VARCHAR(255) NOT NULL,
    city VARCHAR(100),
    state VARCHAR(2) DEFAULT 'NY',
    zip VARCHAR(10),
    
    -- Current Status
    status VARCHAR(20) NOT NULL,  -- Active, Pending, Closed, Withdrawn, Expired
    
    -- Pricing
    list_price DECIMAL(12,2),
    original_price DECIMAL(12,2),  -- Track original list price
    sold_price DECIMAL(12,2),      -- Final sale price if closed
    
    -- Property Details
    property_type VARCHAR(50),     -- Single Family, Condo, Multi-Family, Land, etc.
    bedrooms INTEGER,
    bathrooms DECIMAL(3,1),
    half_baths INTEGER,
    square_feet INTEGER,
    lot_size VARCHAR(50),
    year_built INTEGER,
    
    -- Additional Features
    garage_spaces INTEGER,
    basement VARCHAR(50),
    heating_type VARCHAR(50),
    cooling_type VARCHAR(50),
    
    -- Financial Terms
    financing_type VARCHAR(100),   -- Cash, Conventional, FHA, VA, etc.
    tax_amount DECIMAL(10,2),
    hoa_fee DECIMAL(10,2),
    
    -- Agent Information
    listing_agent_name VARCHAR(100),
    listing_agent_id VARCHAR(50),
    listing_office VARCHAR(200),
    
    -- Important Dates
    listing_date DATE,
    pending_date DATE,
    close_date DATE,
    expiration_date DATE,
    
    -- Metrics
    days_on_market INTEGER,
    
    -- Descriptions
    public_remarks TEXT,
    private_remarks TEXT,
    
    -- Links
    mls_link VARCHAR(500),         -- Link back to OneHome portal
    
    -- Metadata
    data_source VARCHAR(50) DEFAULT 'manual_import',  -- manual_import, email, api
    last_verified DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Status history - track all changes over time
CREATE TABLE IF NOT EXISTS status_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mls_number VARCHAR(50) NOT NULL,
    old_status VARCHAR(20),
    new_status VARCHAR(20) NOT NULL,
    old_price DECIMAL(12,2),
    new_price DECIMAL(12,2),
    price_change DECIMAL(12,2),    -- Calculated: new_price - old_price
    change_type VARCHAR(50),        -- Status Change, Price Reduction, Price Increase, etc.
    notes TEXT,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source VARCHAR(50),             -- email, manual_import, weekly_export, api
    FOREIGN KEY (mls_number) REFERENCES properties(mls_number) ON DELETE CASCADE
);

-- Email tracking - prevent duplicate processing
CREATE TABLE IF NOT EXISTS processed_emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email_id VARCHAR(255) UNIQUE NOT NULL,
    gmail_message_id VARCHAR(255),
    subject VARCHAR(500),
    from_address VARCHAR(255),
    received_date TIMESTAMP,
    mls_numbers_found TEXT,         -- JSON array of MLS numbers found in email
    extraction_success BOOLEAN DEFAULT 1,
    claude_response TEXT,           -- Store Claude's raw extraction for debugging
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Agents table - store agent contact information
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(20),
    office VARCHAR(200),
    license_number VARCHAR(50),
    is_active BOOLEAN DEFAULT 1,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Attachments table - store email attachments (PDFs, images)
CREATE TABLE IF NOT EXISTS attachments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email_id VARCHAR(255) NOT NULL,
    mls_number VARCHAR(50),
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(50),          -- pdf, jpg, png, etc.
    file_size INTEGER,
    file_path VARCHAR(500),         -- Local storage path
    attachment_type VARCHAR(50),    -- listing_sheet, contract, photo, flyer, etc.
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (email_id) REFERENCES processed_emails(email_id) ON DELETE CASCADE,
    FOREIGN KEY (mls_number) REFERENCES properties(mls_number) ON DELETE SET NULL
);

-- System logs - track system operations and errors
CREATE TABLE IF NOT EXISTS system_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_level VARCHAR(20),          -- INFO, WARNING, ERROR, CRITICAL
    component VARCHAR(50),          -- email_poller, csv_import, api, dashboard
    message TEXT NOT NULL,
    details TEXT,                   -- JSON with additional context
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Weekly exports - track manual CSV exports for verification
CREATE TABLE IF NOT EXISTS weekly_exports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    export_date DATE NOT NULL,
    total_active INTEGER,
    total_pending INTEGER,
    total_closed INTEGER,
    discrepancies_found INTEGER DEFAULT 0,
    notes TEXT,
    file_path VARCHAR(500),
    imported_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ================================================================
-- INDEXES for fast queries
-- ================================================================

CREATE INDEX IF NOT EXISTS idx_mls_number ON properties(mls_number);
CREATE INDEX IF NOT EXISTS idx_status ON properties(status);
CREATE INDEX IF NOT EXISTS idx_listing_agent ON properties(listing_agent_id);
CREATE INDEX IF NOT EXISTS idx_listing_date ON properties(listing_date);
CREATE INDEX IF NOT EXISTS idx_price ON properties(list_price);
CREATE INDEX IF NOT EXISTS idx_city ON properties(city);
CREATE INDEX IF NOT EXISTS idx_property_type ON properties(property_type);
CREATE INDEX IF NOT EXISTS idx_updated_at ON properties(updated_at);

CREATE INDEX IF NOT EXISTS idx_status_history_mls ON status_history(mls_number);
CREATE INDEX IF NOT EXISTS idx_status_history_date ON status_history(changed_at);

CREATE INDEX IF NOT EXISTS idx_email_received ON processed_emails(received_date);
CREATE INDEX IF NOT EXISTS idx_email_mls ON processed_emails(mls_numbers_found);

CREATE INDEX IF NOT EXISTS idx_agent_id ON agents(agent_id);
CREATE INDEX IF NOT EXISTS idx_agent_name ON agents(name);

-- ================================================================
-- VIEWS for common queries
-- ================================================================

-- Active listings summary
CREATE VIEW IF NOT EXISTS v_active_listings AS
SELECT 
    mls_number,
    address,
    city,
    list_price,
    property_type,
    bedrooms,
    bathrooms,
    square_feet,
    days_on_market,
    listing_agent_name,
    listing_date,
    mls_link
FROM properties
WHERE status = 'Active'
ORDER BY listing_date DESC;

-- Recent status changes
CREATE VIEW IF NOT EXISTS v_recent_changes AS
SELECT 
    sh.mls_number,
    p.address,
    sh.old_status,
    sh.new_status,
    sh.old_price,
    sh.new_price,
    sh.price_change,
    sh.changed_at,
    sh.source
FROM status_history sh
JOIN properties p ON sh.mls_number = p.mls_number
ORDER BY sh.changed_at DESC
LIMIT 50;

-- Agent statistics
CREATE VIEW IF NOT EXISTS v_agent_stats AS
SELECT 
    listing_agent_id,
    listing_agent_name,
    COUNT(*) as total_listings,
    SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) as active_count,
    SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) as pending_count,
    SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END) as closed_count,
    AVG(CASE WHEN status = 'Closed' THEN sold_price END) as avg_sold_price,
    AVG(CASE WHEN status = 'Closed' THEN days_on_market END) as avg_days_to_close
FROM properties
GROUP BY listing_agent_id, listing_agent_name;

-- ================================================================
-- TRIGGERS for automatic timestamp updates
-- ================================================================

CREATE TRIGGER IF NOT EXISTS update_property_timestamp 
AFTER UPDATE ON properties
BEGIN
    UPDATE properties SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- ================================================================
-- SAMPLE DATA QUERIES
-- ================================================================

-- To view all tables:
-- SELECT name FROM sqlite_master WHERE type='table';

-- To check record counts:
-- SELECT 
--     (SELECT COUNT(*) FROM properties WHERE status='Active') as active,
--     (SELECT COUNT(*) FROM properties WHERE status='Pending') as pending,
--     (SELECT COUNT(*) FROM properties WHERE status='Closed') as closed,
--     (SELECT COUNT(*) FROM properties) as total;

-- To see recent changes:
-- SELECT * FROM v_recent_changes LIMIT 10;

-- To verify data integrity:
-- SELECT mls_number, COUNT(*) as duplicates 
-- FROM properties 
-- GROUP BY mls_number 
-- HAVING COUNT(*) > 1;
