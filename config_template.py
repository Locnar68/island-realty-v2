# Island Advantage Realty - Configuration File
# Copy this to config.py and fill in your actual values
# DO NOT commit config.py to git (add to .gitignore)

# Database
DATABASE_PATH = 'island_realty.db'

# Gmail API
# Get credentials from: https://console.cloud.google.com/
GMAIL_CREDENTIALS_FILE = 'gmail_credentials.json'
GMAIL_TOKEN_FILE = 'gmail_token.json'
GMAIL_SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# Which Gmail account to monitor
GMAIL_ACCOUNT = 'your-email@gmail.com'

# Email polling interval (seconds)
EMAIL_POLL_INTERVAL = 300  # 5 minutes

# Claude AI API
# Get from: https://console.anthropic.com/
ANTHROPIC_API_KEY = 'your-api-key-here'

# Claude model to use
CLAUDE_MODEL = 'claude-sonnet-4-20250514'

# Agent Information
TODD_AGENT_ID = '9048648'
TODD_AGENT_NAME = 'Todd Yovino'

# MLS Information
MLS_NAME = 'MLS Stratus / OneHome'
MLS_PORTAL_URL = 'https://portal.onehome.com'

# Email filters - which emails to process
EMAIL_FROM_FILTERS = [
    'noreply@onehome.com',
    'notifications@mlsstratus.com',
    'mls@onehome.com',
    # Add more as you discover them
]

# Email subject keywords (helps filter relevant emails)
EMAIL_SUBJECT_KEYWORDS = [
    'listing',
    'status change',
    'price change',
    'new listing',
    'pending',
    'sold',
    'withdrawn',
    # Add more as you discover them
]

# Web Dashboard
FLASK_HOST = '0.0.0.0'
FLASK_PORT = 5000
FLASK_DEBUG = True  # Set to False in production

# Logging
LOG_FILE = 'island_realty.log'
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR, CRITICAL

# Backup settings
BACKUP_ENABLED = True
BACKUP_INTERVAL_HOURS = 24
BACKUP_DIRECTORY = 'backups'
BACKUP_RETENTION_DAYS = 30
