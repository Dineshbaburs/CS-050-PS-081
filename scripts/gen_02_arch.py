"""
CS-050 PS-081 — Diagram 2: System Architecture Diagram
Generates architecture diagram as PNG and SVG using matplotlib.
Source: docs/architecture.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

fig, ax = plt.subplots(1, 1, figsize=(18, 14))
ax.set_xlim(-1, 17)
ax.set_ylim(-13, 2)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('System Architecture Diagram — CS-050 · PS-081\nRooftop Solar Net-Metering and Subsidy Settlement Engine',
             fontsize=14, fontweight='bold', pad=20)

def box(ax, x, y, w, h, label, color, text_color='white', fontsize=9, sublabel=None):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                       facecolor=color, edgecolor='#2C3E50', linewidth=1.5)
    ax.add_patch(r)
    if sublabel:
        ax.text(x + w/2, y + h/2 + 0.15, label, ha='center', va='center',
                fontsize=fontsize, fontweight='bold', color=text_color, family='sans-serif')
        ax.text(x + w/2, y + h/2 - 0.2, sublabel, ha='center', va='center',
                fontsize=7, color=text_color, family='sans-serif', style='italic')
    else:
        ax.text(x + w/2, y + h/2, label, ha='center', va='center',
                fontsize=fontsize, fontweight='bold', color=text_color, family='sans-serif')
    return (x + w/2, y, x + w/2, y + h)  # bottom_center, top_center

def arrow(ax, x1, y1, x2, y2, label='', color='#7F8C8D'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=1.5))
    if label:
        mx, my = (x1+x2)/2, (y1+y2)/2
        ax.text(mx + 0.1, my, label, fontsize=6.5, color='#2C3E50', style='italic', va='center')

# Layer 1: Input Layer
box(ax, 1, 1, 14, 0.8, 'INPUT LAYER — Command Files (Consumers, Installations, Readings, Inspections, Payments)', '#1ABC9C', fontsize=9)

# Layer 2: Dinesh's modules
ax.add_patch(FancyBboxPatch((0.5, -5.5), 7.5, 6, boxstyle="round,pad=0.15",
             facecolor='#EBF5FB', edgecolor='#2980B9', linewidth=2, linestyle='--'))
ax.text(4.25, 0.3, "Dinesh Babu R S — Modules", ha='center', fontsize=8, color='#2980B9', fontweight='bold')

box(ax, 1, -0.6, 3, 0.7, 'consumer_installation', '#3498DB', sublabel='Consumer & Solar Reg.')
box(ax, 4.5, -0.6, 3, 0.7, 'meter_reading', '#3498DB', sublabel='Validation & Estimation')
box(ax, 2.5, -1.9, 3.5, 0.7, 'net_metering', '#2980B9', sublabel='Capacity Cap & Banking')
box(ax, 2.5, -3.1, 3.5, 0.7, 'billing', '#2980B9', sublabel='Tariffs, Fixed & Duty')

# Layer 3: Edwin's modules
ax.add_patch(FancyBboxPatch((8.5, -5.5), 7.5, 6, boxstyle="round,pad=0.15",
             facecolor='#FDEDEC', edgecolor='#E74C3C', linewidth=2, linestyle='--'))
ax.text(12.25, 0.3, "Edwin Sam Liju — Modules", ha='center', fontsize=8, color='#E74C3C', fontweight='bold')

box(ax, 9, -0.6, 3, 0.7, 'annual_settlement', '#E74C3C', sublabel='March Settlement & Credit')
box(ax, 12.5, -0.6, 3, 0.7, 'subsidy', '#E74C3C', sublabel='Subsidy & Inspection')
box(ax, 9, -1.9, 3, 0.7, 'payment', '#C0392B', sublabel='Late Interest & Offset')
box(ax, 9, -3.1, 6.5, 0.7, 'ledger_reporting', '#C0392B', sublabel='Ledgers, Credit Notes & Schedules')

# Shared layer
box(ax, 2, -4.8, 12.5, 0.7, 'SHARED: models (Core Data Types & Entities)', '#F39C12', text_color='#2C3E50', fontsize=9)

# Layer 4: Output
box(ax, 1, -6.5, 14, 0.8, 'OUTPUT LAYER — Monthly Ledgers · Annual Credit Notes · Subsidy Schedules · Audit Logs', '#27AE60', fontsize=9)

# Arrows: input -> modules
arrow(ax, 2.5, 1, 2.5, 0.1)
arrow(ax, 6, 1, 6, 0.1)
# consumer -> net_metering
arrow(ax, 2.5, -0.6, 3, -1.2)
# meter_reading -> net_metering
arrow(ax, 6, -0.6, 5.5, -1.2)
# net_metering -> billing
arrow(ax, 4.25, -1.9, 4.25, -2.4)
# billing -> payment
arrow(ax, 6, -3.1, 9, -1.9)
# net_metering -> annual_settlement
arrow(ax, 6, -1.5, 9, -0.3)
# annual_settlement -> payment
arrow(ax, 10.5, -0.6, 10.5, -1.2)
# consumer -> subsidy
arrow(ax, 4, 0.1, 14, 0.1)
# payment -> ledger_reporting
arrow(ax, 10.5, -1.9, 10.5, -2.4)
# billing -> ledger_reporting
arrow(ax, 6, -3.5, 9, -3.5)
# subsidy -> ledger_reporting
arrow(ax, 14, -0.6, 14, -2.4)
# ledger_reporting -> output
arrow(ax, 12.25, -3.8, 8, -5.7)

plt.tight_layout()
fig.savefig(os.path.join(OUT, '02_system_architecture.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '02_system_architecture.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("Architecture Diagram: DONE")
