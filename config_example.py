"""
Island Advantage Realty - Configuration
IMPORTANT: Update these values before deploying!
"""

# Database
DATABASE_PATH = 'island_realty.db'

# Gmail API
GMAIL_SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',  # Read emails
    'https://www.googleapis.com/auth/gmail.send'       # Send/forward emails (NEW!)
]
GMAIL_CREDENTIALS_FILE = 'gmail_credentials.json'
GMAIL_TOKEN_FILE = 'gmail_token.json'

# Email filters - only process emails from these senders
EMAIL_FROM_FILTERS = [
    'noreply@onehome.com',
    'mls@onehome.com',
    '@iarny.com'  # Include internal emails
]

# Email polling interval (seconds)
EMAIL_POLL_INTERVAL = 300  # 5 minutes

# Claude AI
ANTHROPIC_API_KEY = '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'

# Agent information
TODD_AGENT_NAME = 'Todd Yovino'
TODD_AGENT_ID = '9048648'

# Email account
GMAIL_ACCOUNT = 'islandadvantage.status@gmail.com'

# Claude AI Model
CLAUDE_MODEL = 'claude-sonnet-4-20250514'
