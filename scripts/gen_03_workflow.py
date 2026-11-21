"""
CS-050 PS-081 — Diagram 3: System Workflow / Flowchart
Generates full processing pipeline flowchart as PNG and SVG.
Source: docs/system-workflow.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

fig, ax = plt.subplots(1, 1, figsize=(20, 28))
ax.set_xlim(-1, 19)
ax.set_ylim(-27, 2)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('System Workflow Flowchart — CS-050 · PS-081\nRooftop Solar Net-Metering and Subsidy Settlement Engine',
             fontsize=14, fontweight='bold', pad=20)

def process_box(ax, x, y, w, h, label, color='#3498DB'):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                       facecolor=color, edgecolor='#2C3E50', linewidth=1.3)
    ax.add_patch(r)
    ax.text(x + w/2, y + h/2, label, ha='center', va='center',
            fontsize=7.5, fontweight='bold', color='white', family='sans-serif',
            wrap=True)

def decision_diamond(ax, cx, cy, w, h, label, color='#F39C12'):
    diamond = plt.Polygon([(cx, cy+h/2), (cx+w/2, cy), (cx, cy-h/2), (cx-w/2, cy)],
                          facecolor=color, edgecolor='#2C3E50', linewidth=1.3)
    ax.add_patch(diamond)
    ax.text(cx, cy, label, ha='center', va='center',
            fontsize=6.5, fontweight='bold', color='#2C3E50', family='sans-serif')

def terminal(ax, cx, cy, w, h, label, color='#2ECC71'):
    e = Ellipse((cx, cy), w, h, facecolor=color, edgecolor='#2C3E50', linewidth=1.5)
    ax.add_patch(e)
    ax.text(cx, cy, label, ha='center', va='center',
            fontsize=8, fontweight='bold', color='white')

def arrow(ax, x1, y1, x2, y2, label=''):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color='#2C3E50', lw=1.2))
    if label:
        mx, my = (x1+x2)/2 + 0.15, (y1+y2)/2
        ax.text(mx, my, label, fontsize=6, color='#E74C3C', fontweight='bold')

def side_arrow(ax, x1, y1, x2, y2, label=''):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color='#2C3E50', lw=1.0,
                               connectionstyle='arc3,rad=0.1'))
    if label:
        mx, my = (x1+x2)/2, (y1+y2)/2
        ax.text(mx + 0.15, my, label, fontsize=6, color='#E74C3C', fontweight='bold')

CX = 9  # center column x
W = 5   # process box width
H = 0.7
DW = 3.5
DH = 0.9

# 1. START
terminal(ax, CX, 1, 3, 0.7, 'START')
arrow(ax, CX, 0.65, CX, 0.2)

# 2. Ingest consumers & solar
process_box(ax, CX-W/2, -0.5, W, H, 'Stage 1: Ingest Consumer &\nSolar Installation Data')
arrow(ax, CX, -0.5, CX, -0.2)
arrow(ax, CX, -1.2, CX, -1.6)

# 3. Ingest meter readings
process_box(ax, CX-W/2, -2.3, W, H, 'Stage 2: Ingest Monthly\nBidirectional Readings')
arrow(ax, CX, -3, CX, -3.4)

# 4. Plausibility decision
decision_diamond(ax, CX, -4, DW, DH, 'Export ≤ kWp×24×D×0.25?')
# Yes branch
arrow(ax, CX+DW/2, -4, CX+DW/2+2, -4, 'YES')
process_box(ax, CX+DW/2+2, -4.35, 3, H, 'Mark ACCEPTED', '#27AE60')
arrow(ax, CX+DW/2+2+1.5, -3.65, CX+1, -5)
# No branch
arrow(ax, CX-DW/2, -4, CX-DW/2-2, -4, 'NO')
process_box(ax, CX-DW/2-5, -4.35, 3, H, 'REJECTED_IMPLAUSIBLE\nEstimate from 3-mo avg', '#E74C3C')
arrow(ax, CX-DW/2-2, -4, CX-1, -5)

# 5. Capacity cap check
arrow(ax, CX, -4.45, CX, -5.3)
decision_diamond(ax, CX, -5.9, DW, DH, 'Solar kWp > Load kW?')
# Yes
arrow(ax, CX+DW/2, -5.9, CX+DW/2+2, -5.9, 'YES')
decision_diamond(ax, CX+DW/2+3.5, -5.9, 2.5, 0.7, 'Export > Import?')
arrow(ax, CX+DW/2+4.75, -5.9, CX+DW/2+6.5, -5.9, 'YES')
process_box(ax, CX+DW/2+5, -6.5, 2.5, 0.6, 'Cap Export at Import\nLog FORFEITED', '#E74C3C')
# No branch from cap
arrow(ax, CX-DW/2, -5.9, CX-3.5, -5.9, 'NO')
process_box(ax, CX-6, -6.2, 2.5, 0.6, 'Normal Export\n(No Cap)', '#27AE60')

# 6. Net calculation
arrow(ax, CX, -6.35, CX, -7.3)
process_box(ax, CX-W/2, -8, W, H, 'Net = Import - Effective Export\n(BR-01)')
arrow(ax, CX, -8.7, CX, -9.1)

# 7. Net direction decision
decision_diamond(ax, CX, -9.7, DW, DH, 'Net Direction?')
# Surplus
arrow(ax, CX-DW/2, -9.7, CX-DW/2-2, -9.7, 'Net<0')
process_box(ax, CX-DW/2-5, -10.05, 3, H, 'Add |Net| to Bank\nBilled Units = 0', '#1ABC9C')
# Zero
arrow(ax, CX, -10.15, CX, -10.9)
process_box(ax, CX-1.5, -11.4, 3, 0.5, 'No Change\nBilled = 0', '#95A5A6')
# Deficit
arrow(ax, CX+DW/2, -9.7, CX+DW/2+2, -9.7, 'Net>0')
process_box(ax, CX+DW/2+2, -10.05, 3.5, H, 'Draw Bank First (BR-03)\nBilled = Net - Drawn', '#E67E22')

# 8. Billing
arrow(ax, CX, -11.9, CX, -12.3)
process_box(ax, CX-W/2, -13, W, H, 'Fixed Charge: max(Load, kWp)×Rate\n(BR-04)')
arrow(ax, CX, -13.7, CX, -14.1)
process_box(ax, CX-W/2, -14.8, W, H, 'Energy Charge: Domestic Slabs\nor Commercial Flat Rs 9 (BR-02)')
arrow(ax, CX, -15.5, CX, -15.9)
process_box(ax, CX-W/2, -16.6, W, H, 'Electricity Duty: 9%/6%\non Energy Charge (BR-07)')
arrow(ax, CX, -17.3, CX, -17.7)
process_box(ax, CX-W/2, -18.4, W, H, 'Total Bill = Fixed + Energy + Duty', '#8E44AD')
arrow(ax, CX, -19.1, CX, -19.5)

# 9. Credit note check
decision_diamond(ax, CX, -20.1, DW, DH, 'Has Credit Note?')
arrow(ax, CX+DW/2, -20.1, CX+DW/2+2, -20.1, 'YES')
process_box(ax, CX+DW/2+2, -20.45, 3, H, 'Offset Bill (BR-12)\nCarry Forward Rest', '#9B59B6')
arrow(ax, CX, -20.55, CX, -21)

# 10. March check
decision_diamond(ax, CX, -21.6, DW, DH, 'Is March?')
arrow(ax, CX+DW/2, -21.6, CX+DW/2+2, -21.6, 'YES')
process_box(ax, CX+DW/2+2, -21.95, 3.5, H, 'Settle Bank @ Rs 3/kWh\nIssue Credit Note (BR-06)\nReset Bank → 0 on 1 Apr', '#E74C3C')
arrow(ax, CX-DW/2, -21.6, CX-DW/2-2, -21.6, 'NO')
process_box(ax, CX-DW/2-4.5, -21.95, 2.5, H, 'Carry Forward\nBank Balance', '#27AE60')

arrow(ax, CX, -22.05, CX, -22.6)
process_box(ax, CX-W/2, -23.3, W, H, 'Generate Monthly Ledger &\nAudit Reports (Stage 6)')
arrow(ax, CX, -24, CX, -24.4)

# Subsidy processing
process_box(ax, CX-W/2, -25.1, W, H, 'Process Subsidy Applications\n& Schedules (BR-08, BR-09)')
arrow(ax, CX, -25.8, CX, -26.2)

# END
terminal(ax, CX, -26.6, 3, 0.7, 'END', '#E74C3C')

plt.tight_layout()
fig.savefig(os.path.join(OUT, '03_system_workflow.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '03_system_workflow.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("Workflow Flowchart: DONE")
