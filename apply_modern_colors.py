#!/usr/bin/env python3
"""
MODERN COLOR REDESIGN
Fresh, contemporary look for Island Advantage Realty
"""

import re

print("=" * 70)
print("APPLYING MODERN COLOR REDESIGN")
print("=" * 70)

# Color scheme
COLORS = {
    'header_dark': '#0f172a',
    'header_gradient': '#1e293b',
    'accent_cyan': '#06b6d4',
    'accent_cyan_hover': '#0891b2',
    'card_bg': '#ffffff',
    'body_bg': '#f8fafc',
    'text_primary': '#0f172a',
    'text_secondary': '#64748b',
    'notes_gradient_start': '#dbeafe',
    'notes_gradient_end': '#e0e7ff',
    'notes_border': '#06b6d4',
    'notes_text': '#1e40af',
    'status_active': '#10b981',
    'status_pending': '#f59e0b',
    'status_closed': '#6b7280',
    'shadow': '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)'
}

print("\n📝 Updating base.html with modern colors...")

# Read base.html
with open('/home/ubuntu/island-realty-v2/templates/base.html', 'r') as f:
    base_content = f.read()

# Update header gradient
base_content = re.sub(
    r'background: linear-gradient\(135deg, #[0-9a-fA-F]{6} 0%, #[0-9a-fA-F]{6} 100%\);',
    f"background: linear-gradient(135deg, {COLORS['header_dark']} 0%, {COLORS['header_gradient']} 100%);",
    base_content
)

# Update body background
base_content = re.sub(
    r'background: #f5f5f5;',
    f"background: {COLORS['body_bg']};",
    base_content
)

# Update button colors
base_content = re.sub(
    r'\.btn-agent-settings \{\s*background: #c8102e;',
    f".btn-agent-settings {{\n            background: {COLORS['accent_cyan']};",
    base_content
)
base_content = re.sub(
    r'\.btn-agent-settings:hover \{\s*background: #a00d25;',
    f".btn-agent-settings:hover {{\n            background: {COLORS['accent_cyan_hover']};",
    base_content
)

# Update modal colors
base_content = re.sub(
    r'color: #1a3a52;',
    f"color: {COLORS['text_primary']};",
    base_content
)

base_content = re.sub(
    r'\.btn-save \{\s*background: #1a3a52;',
    f".btn-save {{\n            background: {COLORS['accent_cyan']};",
    base_content
)
base_content = re.sub(
    r'\.btn-save:hover \{\s*background: #2d5a7b;',
    f".btn-save:hover {{\n            background: {COLORS['accent_cyan_hover']};",
    base_content
)

# Write updated base.html
with open('/home/ubuntu/island-realty-v2/templates/base.html', 'w') as f:
    f.write(base_content)

print("✅ base.html updated")

print("\n📝 Updating index.html with modern colors...")

# Read index.html
with open('/home/ubuntu/island-realty-v2/templates/index.html', 'r') as f:
    index_content = f.read()

# Update card colors
index_content = re.sub(
    r'\.property-card \{([^}]*?)background: #fff;',
    f".property-card {{\\1background: {COLORS['card_bg']};",
    index_content
)

# Update property notes to gradient
index_content = re.sub(
    r'\.property-notes \{[^}]+\}',
    f'''.property-notes {{
        background: linear-gradient(135deg, {COLORS['notes_gradient_start']} 0%, {COLORS['notes_gradient_end']} 100%);
        border-left: 4px solid {COLORS['notes_border']};
        padding: 0.75rem;
        margin: 0.75rem 0;
        border-radius: 6px;
        font-size: 0.85rem;
        color: {COLORS['notes_text']};
        line-height: 1.5;
        font-weight: 500;
        box-shadow: {COLORS['shadow']};
    }}''',
    index_content
)

# Update EMAIL button
index_content = re.sub(
    r'\.btn-email \{[^}]+\}',
    f'''.btn-email {{
        background: {COLORS['accent_cyan']};
        color: white;
        border: none;
        padding: 0.75rem 1.25rem;
        border-radius: 6px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.2s;
        font-size: 0.9rem;
        box-shadow: {COLORS['shadow']};
    }}''',
    index_content
)

index_content = re.sub(
    r'\.btn-email:hover \{[^}]+\}',
    f'''.btn-email:hover {{
        background: {COLORS['accent_cyan_hover']};
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    }}''',
    index_content
)

# Update search button
if '.btn-search' in index_content:
    index_content = re.sub(
        r'\.btn-search \{[^}]+\}',
        f'''.btn-search {{
            background: {COLORS['accent_cyan']};
            color: white;
            transition: all 0.2s;
        }}''',
        index_content
    )
    index_content = re.sub(
        r'\.btn-search:hover \{[^}]+\}',
        f'''.btn-search:hover {{
            background: {COLORS['accent_cyan_hover']};
        }}''',
        index_content
    )

# Add modern card hover effect if not present
if '.property-card:hover {' not in index_content:
    index_content = index_content.replace(
        '.property-card {',
        f'''.property-card {{
        transition: all 0.3s ease;
    }}
    
    .property-card:hover {{
        transform: translateY(-4px);
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
    }}
    
    .property-card {{'''
    )

# Write updated index.html
with open('/home/ubuntu/island-realty-v2/templates/index.html', 'w') as f:
    f.write(index_content)

print("✅ index.html updated")

print("\n" + "=" * 70)
print("✅ MODERN COLOR REDESIGN COMPLETE!")
print("=" * 70)
print("\nNew color scheme:")
for name, color in COLORS.items():
    print(f"  {name}: {color}")