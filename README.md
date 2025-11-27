cat > README.md << 'EOF'
# Island Advantage Realty – Intelligent Email & Property Dashboard

This project is a small web dashboard and backend used by Island Advantage Realty to manage ~200–250 actively managed properties. It combines:

- A **Flask** web app (`app.py`) serving a simple dashboard and JSON APIs
- A **SQLite** database (`island_realty.db`) storing properties, notes, and email metadata
- Background **email ingestion + LLM processing** to keep property cards up to date

The goal is to let agents see the current status of each property, plus the latest emails/notes, and easily have those emails forwarded to themselves with attachments.

---

## High-Level Architecture

- **Backend**
  - `app.py`  
    - Flask app exposing:
      - `GET /api/properties` – list properties
      - `GET /api/properties/<id>` – detail for a single property
      - `GET /api/stats` – simple stats (totals, counts, etc.)
      - `GET /api/last-sync` – last email/LLM sync timestamp
  - `email_poller.py`
    - Periodically polls Gmail for new emails
    - Hands them off to the intelligent processor
  - `intelligent_email_processor.py`
    - Uses an LLM (Claude) to:
      - Parse raw email bodies
      - Extract property addresses / identifiers
      - Match to an existing property card by address (not just MLS)
      - Attach notes, flags, and attachment info to the property
      - Create a new property record if no match is found
  - `reprocess_emails.py`, `smart_reprocess.py`, `test_mls_matching.py`
    - Utility scripts for re-running or testing LLM parsing and matching

- **Database**
  - `island_realty.db`
  - Main tables (conceptually):
    - `properties` – one row per property (address, agent, status, notes, last_email_at, etc.)
    - `processed_emails` – optional log of processed email metadata
  - Schema upgrades are handled via:
    - `update_schema.sql`
    - Automatic migrations in the deploy / processor scripts

- **Frontend**
  - Templates in `templates/`
    - `index.html` – main dashboard view (cards list)
    - `property_detail.html` / `property_details.html` – detail views
    - `base.html` – shared layout
    - `404.html` – custom not-found page
  - Static assets in `static/`
    - `logo.png` – site branding

---

## Core Behavior

1. **Property Data Load**
   - An initial CSV (e.g. `todd_listings_active.csv`, `todd_listings_pending.csv`, `todd_listings_closed.csv`) is used to populate the `properties` table with ~200–250 actively managed properties.
   - The focus is **only** on these managed properties – *not* the full MLS (~5000+).

2. **Intelligent Email Processing**
   - There are about ~241 historical emails in Gmail.
   - For each email:
     - The LLM reads the email content (subject + body, sometimes signatures/FOIL requests, etc.).
     - Extracts:
       - Property address (e.g. `"195 Clayton Street, Central Islip, NY"`)
       - Any status notes, requests, or special instructions
       - Attachment metadata
     - Tries to find a matching property in the database by address.
       - If a match is found:
         - Appends a new note to that property
         - Updates `last_email_at`
         - Updates the attachment badge / flags
       - If no match is found:
         - Optionally creates a new property card (for “orphan” listings referenced only in email)

   - Example:
     - Email: `"Can I get the FOIL for 195 Clayton Street Central Islip please"`
     - LLM maps this to the `195 Clayton Street` record
     - Adds a note like “FOIL requested” and updates attachments if present.

3. **Agent Workflow**
   - Agents browse property cards in the dashboard.
   - Each card shows:
     - Status (e.g. `Active`, `Accepted Offer`, `New Listing`, `Price Reduction`)
     - Key details (list price, financing type, notes, special instructions)
     - Email/attachment indicators.
   - When an agent clicks **Email** on a card:
     - Backend finds the last relevant email for that property in Gmail.
     - Forwards that email (with attachments) to the agent’s email address.

---

## Running the Web App (Local / Server)

Assuming you’re on the server (Ubuntu) and using a virtualenv:

```bash
cd /home/ubuntu/island-realty-v2

# Optionally create a venv if it doesn't exist
python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

# Run the Flask app
python app.py
# or, explicitly:
python app.py --host 0.0.0.0 --port 5000

