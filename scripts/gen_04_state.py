"""
CS-050 PS-081 — Diagram 4: State Diagrams
 (a) Energy Banking Lifecycle (b) Subsidy Processing Lifecycle
Generates state diagrams as PNG and SVG using matplotlib.
Source: docs/diagrams.md, docs/business-rules.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Circle
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

def state_box(ax, x, y, w, h, label, color='#3498DB'):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                       facecolor=color, edgecolor='#2C3E50', linewidth=1.5)
    ax.add_patch(r)
    ax.text(x + w/2, y + h/2, label, ha='center', va='center',
            fontsize=8, fontweight='bold', color='white')

def arrow(ax, x1, y1, x2, y2, label='', color='#2C3E50'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=1.3,
                               connectionstyle='arc3,rad=0.15'))
    if label:
        mx, my = (x1+x2)/2, (y1+y2)/2
        ax.text(mx, my+0.2, label, ha='center', va='bottom', fontsize=6.5,
                color='#2C3E50', style='italic')

def start_dot(ax, x, y):
    c = Circle((x, y), 0.15, facecolor='#2C3E50', edgecolor='#2C3E50')
    ax.add_patch(c)

def end_dot(ax, x, y):
    c1 = Circle((x, y), 0.2, facecolor='white', edgecolor='#2C3E50', linewidth=2)
    ax.add_patch(c1)
    c2 = Circle((x, y), 0.12, facecolor='#2C3E50', edgecolor='#2C3E50')
    ax.add_patch(c2)

# ===== DIAGRAM 4a: Energy Banking State Diagram =====
fig, ax = plt.subplots(1, 1, figsize=(16, 10))
ax.set_xlim(-1, 15)
ax.set_ylim(-8, 2)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('State Diagram: Energy Banking Lifecycle — CS-050 · PS-081\n(April–March Settlement Year)',
             fontsize=13, fontweight='bold', pad=20)

start_dot(ax, 0, 1)
arrow(ax, 0.15, 1, 1, 1, '1 April\n(Bank=0)')

state_box(ax, 1, 0.5, 3, 1, 'NEW FINANCIAL\nYEAR (Bank=0)', '#27AE60')
arrow(ax, 4, 1, 5.5, 1, 'Ingest Reading')

state_box(ax, 5.5, 0.5, 3, 1, 'EVALUATE\nNET ENERGY', '#3498DB')

# Surplus path
arrow(ax, 7, 0.5, 5, -1.5, 'Net < 0\n(Surplus)')
state_box(ax, 3.5, -2.5, 3, 1, 'SURPLUS\nBANK DEPOSIT', '#1ABC9C')
arrow(ax, 5, -2.5, 7, -0.2, 'Next Month')

# Zero net
arrow(ax, 8.5, 0.5, 10, -1.5, 'Net = 0\n(No Change)')
state_box(ax, 9, -2.5, 3, 1, 'BANK\nUNCHANGED', '#95A5A6')
arrow(ax, 10.5, -2.5, 8.5, 0.5, 'Next Month')

# Deficit with drawdown
arrow(ax, 8.5, 1, 11, 1, 'Net > 0\n(Deficit)')
state_box(ax, 11, 0.5, 3, 1, 'BANK\nDRAWDOWN\n(BR-03)', '#E67E22')
arrow(ax, 12.5, 0.5, 8.5, 0.6, 'Next Month')

# March settlement
arrow(ax, 7, 0.5, 7, -4.5, 'March\nBilling')
state_box(ax, 5.5, -5.5, 3, 1, 'MARCH\nSETTLEMENT\n(BR-06)', '#E74C3C')

arrow(ax, 8.5, -5, 11, -5, 'Bank>0:\nCredit Note\n= Bank×Rs 3')
state_box(ax, 11, -5.5, 3, 1, 'CREDIT NOTE\nISSUED\n(Non-Cash)', '#9B59B6')

arrow(ax, 5.5, -5, 3.5, -5, 'Bank=0:\nNo Credit Note')
state_box(ax, 1, -5.5, 2.5, 1, 'NO CREDIT\nNOTE', '#95A5A6')

# Reset
arrow(ax, 7, -5.5, 7, -7, '1 April:\nBank → 0')
state_box(ax, 5.5, -7.5, 3, 1, 'BANK RESET\nTO ZERO', '#2C3E50')

arrow(ax, 5.5, -7, 2.5, -1, 'Start\nNew Year')

plt.tight_layout()
fig.savefig(os.path.join(OUT, '04a_state_banking.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '04a_state_banking.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("Banking State Diagram: DONE")

# ===== DIAGRAM 4b: Subsidy Processing State Diagram =====
fig, ax = plt.subplots(1, 1, figsize=(16, 10))
ax.set_xlim(-1, 15)
ax.set_ylim(-8, 2)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('State Diagram: Subsidy Processing Lifecycle — CS-050 · PS-081\n(BR-08, BR-09)',
             fontsize=13, fontweight='bold', pad=20)

start_dot(ax, 0, 1)
arrow(ax, 0.15, 1, 1, 1, 'Commissioned')

state_box(ax, 1, 0.5, 3, 1, 'REGISTERED\n(Check Category)', '#3498DB')

# Commercial -> ineligible
arrow(ax, 2.5, 0.5, 2.5, -1, 'Category =\nCommercial')
state_box(ax, 1, -2, 3, 1, 'INELIGIBLE\n(Subsidy = Rs 0)', '#95A5A6')
end_dot(ax, 2.5, -3.5)
arrow(ax, 2.5, -2, 2.5, -3.35)

# Domestic eligible
arrow(ax, 4, 1, 6, 1, 'Category =\nDomestic')
state_box(ax, 6, 0.5, 3, 1, 'SUBSIDY\nCOMPUTED\n(BR-08)', '#27AE60')

# Awaiting inspection
arrow(ax, 9, 1, 11, 1, 'Await\nInspection')
state_box(ax, 11, 0.5, 3, 1, 'AWAITING\nINSPECTION', '#F39C12')

# Within 90 days
arrow(ax, 12.5, 0.5, 11.5, -1.5, '≤ 90 days')
state_box(ax, 10, -2.5, 3, 1, 'INSPECTION\nHELD (On-Time)', '#27AE60')

# > 90 days
arrow(ax, 14, 0.5, 14, -1.5, '> 90 days\n(Day 91+)')
state_box(ax, 13, -2.5, 2, 1, 'LAPSED', '#E74C3C')
arrow(ax, 13, -2, 12, -1.5, 'Re-file\n(-10%)')

# PASS / FAIL from inspection
arrow(ax, 11.5, -2.5, 10, -4.5, 'PASS')
state_box(ax, 8.5, -5.5, 3, 1, 'APPROVED\n(Full/Penalized)', '#27AE60')

arrow(ax, 13, -2.5, 13, -4.5, 'FAIL')
state_box(ax, 12, -5.5, 2.5, 1, 'REJECTED\n(No Subsidy)', '#E74C3C')
end_dot(ax, 13.25, -7)
arrow(ax, 13.25, -5.5, 13.25, -6.85)

# Disbursement
arrow(ax, 10, -5.5, 7, -5, 'Insp Date\n+ 30 days')
state_box(ax, 5, -5.5, 2, 1, 'SCHEDULED\nDISBURSEMENT', '#9B59B6')
arrow(ax, 6, -5.5, 4, -6.5, '30 days\nelapsed')
state_box(ax, 2.5, -7, 3, 1, 'DISBURSED', '#2C3E50')
end_dot(ax, 4, -8.5)
arrow(ax, 4, -7, 4, -8.35)

plt.tight_layout()
fig.savefig(os.path.join(OUT, '04b_state_subsidy.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '04b_state_subsidy.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("Subsidy State Diagram: DONE")
