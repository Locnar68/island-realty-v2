#!/usr/bin/env python3
"""
Apply Design Fixes to Templates
- Remove emojis
- Yellow notes section
- Simple image placeholder
- EMAIL button on all cards
- Simplified agent settings
"""

import re

print("=" * 70)
print("APPLYING DESIGN FIXES TO TEMPLATES")
print("=" * 70)

# Read index.html
with open('/home/ubuntu/island-realty-v2/templates/index.html', 'r') as f:
    index_content = f.read()

print("\n1. Updating CSS for yellow notes and placeholders...")

# Update property-notes CSS
index_content = re.sub(
    r'\.property-notes \{[^}]+\}',
    '''.property-notes {
        background: #fff3cd;
        border-left: 4px solid #ffc107;
        padding: 0.75rem;
        margin: 0.75rem 0;
        border-radius: 4px;
        font-size: 0.85rem;
        color: #856404;
        line-height: 1.4;
        font-weight: 500;
    }''',
    index_content
)

# Update placeholder CSS (no emoji)
index_content = re.sub(
    r'\.placeholder \{[^}]+\}',
    '''.placeholder {
        width: 100%;
        height: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        background: linear-gradient(135deg, #f0f0f0 0%, #e0e0e0 100%);
        color: #999;
        font-size: 0.9rem;
        font-weight: 500;
        cursor: pointer;
        border: 2px dashed #ccc;
    }''',
    index_content
)

# Update btn-email CSS
if '.btn-email {' not in index_content:
    # Add btn-email CSS after .btn definition
    btn_email_css = '''
    .btn-email {
        background: #c8102e;
        color: white;
        border: none;
        padding: 0.75rem 1.25rem;
        border-radius: 4px;
        font-weight: 600;
        cursor: pointer;
        transition: background 0.2s;
        font-size: 0.9rem;
    }

    .btn-email:hover {
        background: #a00d25;
    }'''
    index_content = index_content.replace('</style>', btn_email_css + '\n</style>')

# Update has-attachment-badge CSS (no emoji)
if '.has-attachment-badge {' in index_content:
    index_content = re.sub(
        r'\.has-attachment-badge \{[^}]+\}',
        '''.has-attachment-badge {
        position: absolute;
        top: 10px;
        right: 10px;
        background: #ffc107;
        color: #000;
        padding: 0.25rem 0.5rem;
        border-radius: 3px;
        font-size: 0.75rem;
        font-weight: 600;
    }''',
        index_content
    )

print("✅ CSS updated")

print("\n2. Updating JavaScript - remove emojis, fix placeholder...")

# Update placeholder text in onerror handler (remove emoji)
index_content = re.sub(
    r"onerror=\"this\.parentElement\.innerHTML='[^']*'\"",
    '''onerror="this.parentElement.innerHTML='<div class=\\\\'placeholder\\\\' onclick=\\\\'viewProperty(\\\\'${property.mls_number}\\\\')\\\\'>No Photo Available</div>'"''',
    index_content
)

# Update notesHTML section (remove emoji)
index_content = re.sub(
    r'📝 \$\{snippet\}',
    '${snippet}',
    index_content
)

# Update attachment badge text (remove emoji)
index_content = re.sub(
    r'📎 Attachment',
    'Attachment',
    index_content
)

# Update EMAIL button (remove emoji, ensure it's on all cards)
# Find the property actions section
actions_pattern = r'(<div class="property-actions">)(.*?)(</div>)'
def update_actions(match):
    return match.group(1) + '''
                <button class="btn btn-email" onclick="event.stopPropagation(); forwardEmailByAddress('${property.address}', '${property.city}', '${property.state}')">EMAIL</button>
                <button class="btn" onclick="viewProperty('${property.mls_number}')">View Details</button>
            ''' + match.group(3)

index_content = re.sub(actions_pattern, update_actions, index_content, flags=re.DOTALL)

print("✅ JavaScript updated")

print("\n3. Adding forwardEmailByAddress function...")

# Add new forward email function
forward_function = '''
async function forwardEmailByAddress(address, city, state) {
    // Get agent email from settings
    const agentResponse = await fetch('/api/agent-email');
    const agentData = await agentResponse.json();
    
    if (!agentData.email) {
        alert('Please set your agent email in Agent Settings first');
        return;
    }
    
    const fullAddress = `${address}, ${city}, ${state}`;
    
    if (!confirm(`Forward email for ${fullAddress} to ${agentData.email}?`)) {
        return;
    }
    
    try {
        const response = await fetch('/api/forward-email-by-address', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                address: fullAddress,
                agent_email: agentData.email
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            alert('Email forwarded successfully to ' + agentData.email);
        } else {
            alert('Error: ' + (data.error || 'Failed to forward email'));
        }
    } catch (error) {
        console.error('Error forwarding email:', error);
        alert('Error forwarding email. Please try again.');
    }
}
'''

# Insert before the existing forwardEmail function
if 'async function forwardEmail(' in index_content:
    index_content = index_content.replace(
        'async function forwardEmail(',
        forward_function + '\n\nasync function forwardEmail('
    )
elif 'function viewProperty(' in index_content:
    index_content = index_content.replace(
        'function viewProperty(',
        forward_function + '\n\nfunction viewProperty('
    )

print("✅ Forward function added")

# Write updated index.html
with open('/home/ubuntu/island-realty-v2/templates/index.html', 'w') as f:
    f.write(index_content)

print("\n4. Updating base.html - Agent Settings modal...")

# Read base.html
with open('/home/ubuntu/island-realty-v2/templates/base.html', 'r') as f:
    base_content = f.read()

# Simplify agent settings button text (remove emoji)
base_content = re.sub(r'⚙️ Agent Settings', 'Agent Settings', base_content)

# Update modal title (remove emoji)
base_content = re.sub(r'⚙️ Agent Email Settings', 'Agent Email Settings', base_content)

# Update header sync display (remove emoji)
base_content = re.sub(r'⚡', '', base_content)

# Write updated base.html
with open('/home/ubuntu/island-realty-v2/templates/base.html', 'w') as f:
    f.write(base_content)

print("✅ base.html updated")

print("\n" + "=" * 70)
print("✅ ALL DESIGN FIXES APPLIED!")
print("=" * 70)
print("\nChanges made:")
print("  ✓ Yellow background for notes (#fff3cd)")
print("  ✓ Simple 'No Photo Available' placeholder")
print("  ✓ All emojis removed")
print("  ✓ EMAIL button on every card")
print("  ✓ New forward function by address")
print("\nNow restart web service:")
print("  sudo systemctl restart island-realty-web")
