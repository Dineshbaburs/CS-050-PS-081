"""
CS-050 PS-081 — Diagram 5: Module Ownership Diagram
Shows team responsibilities and module assignments.
Source: docs/module-ownership.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

fig, ax = plt.subplots(1, 1, figsize=(18, 12))
ax.set_xlim(-1, 17)
ax.set_ylim(-10, 2)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('Module Ownership Diagram — CS-050 · PS-081\nTeam CS-050 (2 Members)',
             fontsize=14, fontweight='bold', pad=20)

def member_zone(ax, x, y, w, h, name, student_id, color, border_color):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15",
                       facecolor=color, edgecolor=border_color, linewidth=2.5)
    ax.add_patch(r)
    ax.text(x + w/2, y + h - 0.4, name, ha='center', va='center',
            fontsize=11, fontweight='bold', color=border_color)
    ax.text(x + w/2, y + h - 0.75, f"Register No. {student_id}", ha='center', va='center',
            fontsize=8, color='#555555')

def module_box(ax, x, y, w, h, name, desc, color):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                       facecolor=color, edgecolor='#2C3E50', linewidth=1.3)
    ax.add_patch(r)
    ax.text(x + w/2, y + h/2 + 0.12, name, ha='center', va='center',
            fontsize=8, fontweight='bold', color='white', family='monospace')
    ax.text(x + w/2, y + h/2 - 0.15, desc, ha='center', va='center',
            fontsize=6.5, color='#ECF0F1', style='italic')

# Dinesh zone
member_zone(ax, 0, -4.5, 7.5, 6, 'Dinesh Babu R S', '2460360', '#EBF5FB', '#2980B9')

module_box(ax, 0.5, 0.2, 3, 0.65, 'models', 'Core Data Types', '#2980B9')
module_box(ax, 4, 0.2, 3, 0.65, 'consumer_installation', 'Consumer & Solar Reg.', '#2980B9')
module_box(ax, 0.5, -0.8, 3, 0.65, 'meter_reading', 'Validation & Estimation', '#3498DB')
module_box(ax, 4, -0.8, 3, 0.65, 'net_metering', 'Cap, Net & Banking', '#3498DB')
module_box(ax, 2, -1.8, 3.5, 0.65, 'billing', 'Slabs, Fixed & Duty', '#2471A3')

# Business rules badge for Dinesh
ax.text(3.75, -2.8, 'Business Rules: BR-01, BR-02, BR-03,\nBR-04, BR-05, BR-07, BR-10',
        ha='center', va='center', fontsize=7, color='#2980B9',
        bbox=dict(boxstyle='round,pad=0.2', facecolor='#D6EAF8', edgecolor='#2980B9'))

# Edwin zone
member_zone(ax, 8.5, -4.5, 7.5, 6, 'Edwin Sam Liju', '2460362', '#FDEDEC', '#E74C3C')

module_box(ax, 9, 0.2, 3, 0.65, 'annual_settlement', 'March Settlement & Credit', '#E74C3C')
module_box(ax, 12.5, 0.2, 3, 0.65, 'subsidy', 'Subsidy & Inspection', '#E74C3C')
module_box(ax, 9, -0.8, 3, 0.65, 'payment', 'Late Interest & Offset', '#C0392B')
module_box(ax, 12.5, -0.8, 3, 0.65, 'ledger_reporting', 'Ledgers & Reports', '#C0392B')

# Business rules badge for Edwin
ax.text(12.25, -2.8, 'Business Rules: BR-06, BR-08, BR-09,\nBR-11, BR-12',
        ha='center', va='center', fontsize=7, color='#E74C3C',
        bbox=dict(boxstyle='round,pad=0.2', facecolor='#FADBD8', edgecolor='#E74C3C'))

# Shared zone
shared_zone = FancyBboxPatch((2, -7.5), 12, 2.5, boxstyle="round,pad=0.15",
                              facecolor='#FEF9E7', edgecolor='#F39C12', linewidth=2.5)
ax.add_patch(shared_zone)
ax.text(8, -5.4, 'SHARED RESPONSIBILITIES', ha='center', va='center',
        fontsize=11, fontweight='bold', color='#F39C12')
ax.text(8, -5.75, '(Dinesh Babu R S & Edwin Sam Liju)', ha='center', va='center',
        fontsize=8, color='#555555')

shared_items = [
    'Architecture & Design Review',
    'Integration Contract Planning',
    'Test Suite Planning (pytest)',
    'Git Commits & Code Review',
    'Final Viva Preparation'
]
for i, item in enumerate(shared_items):
    col = i % 3
    row = i // 3
    bx = 3 + col * 3.5
    by = -6.4 - row * 0.6
    module_box(ax, bx - 1.3, by, 2.6, 0.5, item, '', '#F39C12')

# Removal notice
ax.text(8, -8.5, '⚠ Evan Devanand P A (2460365) — OFFICIALLY REMOVED from Team CS-050.\n'
        'No modules, tasks, or responsibilities assigned.',
        ha='center', va='center', fontsize=8, color='#E74C3C', fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='#FADBD8', edgecolor='#E74C3C', linewidth=2))

plt.tight_layout()
fig.savefig(os.path.join(OUT, '05_module_ownership.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '05_module_ownership.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("Module Ownership Diagram: DONE")
