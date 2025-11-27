#!/usr/bin/env python3
"""
Website Improvements:
1. Move stats to header (right side)
2. Restore house icon for placeholder
3. Other recommendations
"""

print("=" * 70)
print("APPLYING WEBSITE IMPROVEMENTS")
print("=" * 70)

# Read index.html
with open('/home/ubuntu/island-realty-v2/templates/index.html', 'r')as f:
    index_content = f.read()

print("\n1. Removing inline stats from main content area...")

# Remove the stats-compact section from main content
# Find and remove the entire stats section
stats_section_pattern = r'<!-- Stats -->\s*<div class="stats-compact">.*?</div>\s*<!-- /Stats -->'
import re
index_content = re.sub(stats_section_pattern, '', index_content, flags=re.DOTALL)

# Also remove if not wrapped in comments
stats_pattern = r'<div class="stats-compact">.*?</div>'
if '<div class="stats-compact">' in index_content:
    index_content = re.sub(stats_pattern, '', index_content, flags=re.DOTALL)

print("✅ Inline stats removed from main content")

print("\n2. Updating placeholder to show house icon...")

# Update placeholder to include house emoji
placeholder_pattern = r"onerror=\"this\.parentElement\.innerHTML='<div class=\\\\'placeholder\\\\' onclick=\\\\'viewProperty\(\\\\'\\$\{property\.mls_number\}\\\\'\\)\\\\'>No Photo Available</div>'\""

new_placeholder = '''onerror="this.parentElement.innerHTML='<div class=\\\\'placeholder\\\\' onclick=\\\\'viewProperty(\\\\'${property.mls_number}\\\\')\\\\'>🏠<br><span style=\\\\'font-size: 0.8rem; margin-top: 0.5rem; display: block;\\\\'>No Photo Available</span></div>'"'''

index_content = re.sub(placeholder_pattern, new_placeholder, index_content)

print("✅ House icon restored to placeholder")

# Write updated index.html
with open('/home/ubuntu/island-realty-v2/templates/index.html', 'w') as f:
    f.write(index_content)

print("\n3. Updating base.html - Add stats to header...")

with open('/home/ubuntu/island-realty-v2/templates/base.html', 'r') as f:
    base_content = f.read()

# Find the header-right section and add stats there
# Look for the header-right div
if '<div id="headerLastSync">' in base_content:
    # Add stats before the last sync
    stats_html = '''
            <div class="header-stats">
                <div class="stat-mini active">
                    <span class="stat-label">Active:</span>
                    <span class="stat-value" id="headerActiveCount">-</span>
                </div>
                <div class="stat-mini pending">
                    <span class="stat-label">Pending:</span>
                    <span class="stat-value" id="headerPendingCount">-</span>
                </div>
                <div class="stat-mini closed">
                    <span class="stat-label">Closed:</span>
                    <span class="stat-value" id="headerClosedCount">-</span>
                </div>
                <div class="stat-mini total">
                    <span class="stat-label">Total:</span>
                    <span class="stat-value" id="headerTotalCount">-</span>
                </div>
            </div>
'''
    base_content = base_content.replace(
        '<div id="headerLastSync">',
        stats_html + '\n            <div id="headerLastSync">'
    )

# Add CSS for header stats
header_stats_css = '''
    .header-stats {
        display: flex;
        gap: 1rem;
        align-items: center;
        margin-bottom: 0.5rem;
    }
    
    .header-right .stat-mini {
        background: rgba(255,255,255,0.15);
        padding: 0.4rem 0.8rem;
        border-radius: 4px;
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 0.85rem;
    }
    
    .header-right .stat-mini .stat-label {
        color: rgba(255,255,255,0.9);
        font-weight: 500;
    }
    
    .header-right .stat-mini .stat-value {
        font-weight: 700;
        color: white;
    }
    
    .header-right .stat-mini.active .stat-value { color: #4ade80; }
    .header-right .stat-mini.pending .stat-value { color: #fbbf24; }
    .header-right .stat-mini.closed .stat-value { color: #cbd5e1; }
    .header-right .stat-mini.total .stat-value { color: #f87171; }
'''

# Insert CSS before </style>
if '</style>' in base_content:
    base_content = base_content.replace('</style>', header_stats_css + '\n    </style>')

# Add JavaScript to populate header stats
header_stats_js = '''
// Update header stats
async function loadHeaderStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        let active = 0, pending = 0, closed = 0;
        data.stats.forEach(stat => {
            if (stat.status === 'Active') active = stat.count;
            if (stat.status === 'Pending') pending = stat.count;
            if (stat.status === 'Closed') closed = stat.count;
        });
        
        document.getElementById('headerActiveCount').textContent = active;
        document.getElementById('headerPendingCount').textContent = pending;
        document.getElementById('headerClosedCount').textContent = closed;
        document.getElementById('headerTotalCount').textContent = active + pending + closed;
    } catch (error) {
        console.error('Error loading header stats:', error);
    }
}

// Call on page load
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadHeaderStats);
} else {
    loadHeaderStats();
}

// Refresh every 5 minutes
setInterval(loadHeaderStats, 300000);
'''

# Add JS before </body>
if '</body>' in base_content:
    base_content = base_content.replace('</body>', f'<script>{header_stats_js}</script>\n</body>')

print("✅ Stats added to header")

# Write updated base.html
with open('/home/ubuntu/island-realty-v2/templates/base.html', 'w') as f:
    f.write(base_content)

print("\n" + "=" * 70)
print("✅ IMPROVEMENTS APPLIED!")
print("=" * 70)
print("\nChanges:")
print("  ✓ Stats moved to header (right side)")
print("  ✓ House icon 🏠 restored to placeholder")
print("  ✓ Cleaner main content area")
print("\nRestart: sudo systemctl restart island-realty-web")
