"""
CS-050 PS-081 — Diagram 6: Data Flow Diagrams (DFD)
 (a) Level 0 — Context Diagram
 (b) Level 1 — Detailed DFD
Generates DFD diagrams as PNG and SVG using matplotlib.
Source: docs/system-workflow.md, docs/architecture.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle
import numpy as np
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

def ext_entity(ax, x, y, w, h, label, color='#2C3E50'):
    r = FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0.05",
                       facecolor='#F8F9FA', edgecolor=color, linewidth=2)
    ax.add_patch(r)
    ax.text(x + w/2, y + h/2, label, ha='center', va='center',
            fontsize=8, fontweight='bold', color=color)

def process_circle(ax, cx, cy, r, label, num, color='#3498DB'):
    c = Ellipse((cx, cy), r*2, r*1.3, facecolor=color, edgecolor='#2C3E50', linewidth=1.5)
    ax.add_patch(c)
    ax.text(cx, cy + 0.15, f"{num}", ha='center', va='center', fontsize=7, color='white', fontweight='bold')
    ax.text(cx, cy - 0.2, label, ha='center', va='center', fontsize=6.5, color='white', fontweight='bold')

def data_store(ax, x, y, w, h, label, num, color='#2C3E50'):
    r = FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0",
                       facecolor='#FDEBD0', edgecolor=color, linewidth=1.3)
    ax.add_patch(r)
    # Divider line
    ax.plot([x + 0.4, x + 0.4], [y, y + h], color=color, linewidth=1)
    ax.text(x + 0.2, y + h/2, num, ha='center', va='center', fontsize=6, color=color, fontweight='bold')
    ax.text(x + 0.4 + (w-0.4)/2, y + h/2, label, ha='center', va='center',
            fontsize=6.5, color=color, fontweight='bold')

def flow_arrow(ax, x1, y1, x2, y2, label='', color='#2C3E50'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=1.3))
    if label:
        mx, my = (x1+x2)/2, (y1+y2)/2
        ax.text(mx, my + 0.15, label, ha='center', va='bottom', fontsize=6,
                color='#2C3E50', style='italic',
                bbox=dict(boxstyle='round,pad=0.1', facecolor='white', edgecolor='none', alpha=0.8))

# ===== DFD Level 0 — Context Diagram =====
fig, ax = plt.subplots(1, 1, figsize=(16, 10))
ax.set_xlim(-2, 14)
ax.set_ylim(-6, 4)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('Data Flow Diagram — Level 0 (Context Diagram) — CS-050 · PS-081\nRooftop Solar Net-Metering and Subsidy Settlement Engine',
             fontsize=13, fontweight='bold', pad=20)

# Central process
process_circle(ax, 6, -1, 2.5, 'Solar Net-Metering\n& Subsidy Engine', '0', '#2980B9')

# External entities
ext_entity(ax, -1.5, 1, 3, 1.2, 'DISCOM\nAdministrator')
ext_entity(ax, 10.5, 1, 3, 1.2, 'Central Govt\n(Subsidy Authority)')
ext_entity(ax, -1.5, -4, 3, 1.2, 'Consumer /\nProsumer')
ext_entity(ax, 10.5, -4, 3, 1.2, 'Inspection\nAgency')

# Flows
flow_arrow(ax, 1.5, 1, 4.5, 0, 'Consumer Data,\nSolar Installation\nRecords, Tariff Rules')
flow_arrow(ax, 10.5, 1.6, 7.5, 0, 'Subsidy Rates,\nEligibility Criteria')
flow_arrow(ax, 1.5, -2.8, 4, -1.5, 'Monthly Meter\nReadings (Import/Export),\nPayments')
flow_arrow(ax, 7.5, -1.5, 10.5, -2.8, 'Inspection\nRequests')
flow_arrow(ax, 10.5, -3.4, 7.5, -1.8, 'Inspection\nResults (PASS/FAIL)')
flow_arrow(ax, 4.5, -2, 1.5, -3, 'Monthly Bills,\nCredit Notes,\nSubsidy Schedules')
flow_arrow(ax, 7, 0.5, 10.5, 1.3, 'Subsidy\nDisbursement Schedules')

plt.tight_layout()
fig.savefig(os.path.join(OUT, '06a_dfd_level0.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '06a_dfd_level0.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("DFD Level 0: DONE")

# ===== DFD Level 1 =====
fig, ax = plt.subplots(1, 1, figsize=(22, 16))
ax.set_xlim(-2, 20)
ax.set_ylim(-14, 3)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('Data Flow Diagram — Level 1 — CS-050 · PS-081\nRooftop Solar Net-Metering and Subsidy Settlement Engine',
             fontsize=13, fontweight='bold', pad=20)

# External entities
ext_entity(ax, -1, 1, 2.5, 1, 'DISCOM\nAdmin')
ext_entity(ax, 17, 1, 2.5, 1, 'Inspection\nAgency')
ext_entity(ax, -1, -12, 2.5, 1, 'Consumer')

# Processes
process_circle(ax, 4, 1.5, 1.5, 'Consumer &\nInstallation\nRegistration', '1.0', '#3498DB')
process_circle(ax, 9, 1.5, 1.5, 'Meter Reading\nValidation &\nEstimation', '2.0', '#3498DB')
process_circle(ax, 9, -2.5, 1.5, 'Net-Metering\nCapacity Cap\n& Banking', '3.0', '#2980B9')
process_circle(ax, 9, -6, 1.5, 'Monthly\nBilling\nEngine', '4.0', '#2980B9')
process_circle(ax, 4, -6, 1.5, 'Annual\nSettlement', '5.0', '#E74C3C')
process_circle(ax, 15, -2.5, 1.5, 'Subsidy\nProcessing', '6.0', '#E74C3C')
process_circle(ax, 15, -6, 1.5, 'Payment\nProcessing', '7.0', '#C0392B')
process_circle(ax, 9, -10, 1.5, 'Ledger\nReporting', '8.0', '#C0392B')

# Data stores
data_store(ax, 0.5, -3, 3, 0.5, 'Consumer Registry', 'D1')
data_store(ax, 0.5, -4, 3, 0.5, 'Solar Installation Registry', 'D2')
data_store(ax, 5, -4, 3, 0.5, 'Meter Reading Store', 'D3')
data_store(ax, 5, -9, 3.5, 0.5, 'Energy Bank Store', 'D4')
data_store(ax, 12, -9, 3.5, 0.5, 'Bill & Payment Store', 'D5')
data_store(ax, 12, -10, 3.5, 0.5, 'Settlement & Subsidy Store', 'D6')

# Flows from external entities
flow_arrow(ax, 1.5, 1, 2.5, 1.5, 'Consumer &\nSolar Data')
flow_arrow(ax, 17, 1.5, 16.5, -1, 'Inspection\nResults')

# 1.0 -> Data stores
flow_arrow(ax, 4, 0, 2, -2.5, 'Registered\nConsumers')
flow_arrow(ax, 4.5, 0, 2.5, -3.5, 'Solar\nInstallations')

# 1.0 -> 2.0
flow_arrow(ax, 5.5, 1.5, 7.5, 1.5, 'Consumer\nSpecs')

# ext -> 2.0 (meter readings)
flow_arrow(ax, 1, -11, 7.5, 1, 'Monthly Meter\nReadings')

# 2.0 -> D3
flow_arrow(ax, 8, 0, 6.5, -3.5, 'Validated\nReadings')

# 2.0 -> 3.0
flow_arrow(ax, 9, 0, 9, -1, 'Validated\nImport & Export')

# D1,D2 -> 3.0
flow_arrow(ax, 3.5, -3, 7.5, -2.5, 'Load & Capacity')

# 3.0 -> 4.0
flow_arrow(ax, 9, -4, 9, -4.5, 'Net Billed Units,\nBank State')

# 3.0 -> D4
flow_arrow(ax, 7.5, -3, 6.5, -8.5, 'Bank\nUpdates')

# 4.0 -> 5.0
flow_arrow(ax, 7.5, -6, 5.5, -6, 'March\nBank Balance')

# 4.0 -> 7.0
flow_arrow(ax, 10.5, -6, 13.5, -6, 'Bill\nAmounts')

# 5.0 -> D6
flow_arrow(ax, 5.5, -6.5, 12, -9.5, 'Credit Note\nRecords')

# 6.0 -> D6
flow_arrow(ax, 15, -4, 14, -9.5, 'Subsidy\nSchedules')

# 1.0 -> 6.0
flow_arrow(ax, 5.5, 1, 13.5, -1.5, 'Solar\nCapacity & Dates')

# 7.0 -> D5
flow_arrow(ax, 14, -7, 13.5, -8.5, 'Payment\nRecords')

# 5.0 -> 7.0
flow_arrow(ax, 5.5, -7, 13.5, -6.5, 'Credit Note\nBalance')

# All -> 8.0 Reporting
flow_arrow(ax, 4, -7.5, 7.5, -10, 'Settlement\nData')
flow_arrow(ax, 10.5, -6.5, 9.5, -8.5, 'Billing\nResults')
flow_arrow(ax, 15, -7.5, 10.5, -10, 'Payment &\nSubsidy')

# 8.0 -> Consumer
flow_arrow(ax, 7.5, -10.5, 1.5, -11.5, 'Monthly Ledgers,\nCredit Notes,\nSubsidy Schedules')

plt.tight_layout()
fig.savefig(os.path.join(OUT, '06b_dfd_level1.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '06b_dfd_level1.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("DFD Level 1: DONE")
