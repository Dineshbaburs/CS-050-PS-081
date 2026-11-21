"""
CS-050 PS-081 — Diagram 6b: Data Flow Diagram Level 1 (Rewritten)
Properly structured with orthogonal (right-angle) arrows, clear spacing,
and readable labels. No overlapping.
Source: docs/system-workflow.md, docs/architecture.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, FancyArrowPatch
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

# ── Colour palette ──────────────────────────────────────────────────
COL_EXT   = '#2C3E50'   # external entities
COL_P1    = '#3498DB'   # blue processes (registration, validation, net-metering)
COL_P2    = '#E74C3C'   # red processes (settlement, subsidy)
COL_P3    = '#C0392B'   # dark-red processes (payment, reporting)
COL_DS    = '#2C3E50'   # data-store border
COL_DS_BG = '#FDEBD0'   # data-store fill
COL_ARROW = '#34495E'   # arrow colour

# ── Helper drawing functions ────────────────────────────────────────
def ext_entity(ax, x, y, w, h, label):
    """External entity — rectangle."""
    r = FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0.06",
                       facecolor='#F0F3F4', edgecolor=COL_EXT, linewidth=2.2)
    ax.add_patch(r)
    ax.text(x + w/2, y + h/2, label, ha='center', va='center',
            fontsize=9, fontweight='bold', color=COL_EXT)

def process_circle(ax, cx, cy, rx, ry, label, num, color):
    """Process — ellipse with number and name."""
    e = Ellipse((cx, cy), rx*2, ry*2, facecolor=color,
                edgecolor='#1A252F', linewidth=1.8)
    ax.add_patch(e)
    ax.text(cx, cy + ry*0.35, num, ha='center', va='center',
            fontsize=9, color='white', fontweight='bold')
    ax.text(cx, cy - ry*0.25, label, ha='center', va='center',
            fontsize=7.5, color='white', fontweight='bold', linespacing=1.3)

def data_store(ax, x, y, w, h, label, num):
    """Data store — open-ended rectangle with ID divider."""
    r = FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0",
                       facecolor=COL_DS_BG, edgecolor=COL_DS, linewidth=1.4)
    ax.add_patch(r)
    # top and bottom lines only (open-ended look)
    ax.plot([x, x + w], [y + h, y + h], color=COL_DS, linewidth=1.4)
    ax.plot([x, x + w], [y, y], color=COL_DS, linewidth=1.4)
    # ID divider
    div_x = x + 0.55
    ax.plot([div_x, div_x], [y, y + h], color=COL_DS, linewidth=1.2)
    ax.text(x + 0.27, y + h/2, num, ha='center', va='center',
            fontsize=7, color=COL_DS, fontweight='bold')
    ax.text(div_x + (w - 0.55)/2, y + h/2, label, ha='center', va='center',
            fontsize=7.5, color=COL_DS, fontweight='bold')


def arrow_line(ax, points, label='', label_side='above', label_offset=0.2,
               color=COL_ARROW, fontsize=6.5):
    """
    Draw an orthogonal multi-segment arrow through a list of (x,y) waypoints.
    The arrowhead appears at the LAST point.
    """
    # draw line segments
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    ax.plot(xs, ys, color=color, linewidth=1.3, solid_capstyle='round')

    # arrowhead at the last segment
    x1, y1 = points[-2]
    x2, y2 = points[-1]
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=1.5))

    # label at midpoint of the whole path
    if label:
        # pick the longest segment for label placement
        best_seg = 0
        best_len = 0
        for i in range(len(points) - 1):
            dx = points[i+1][0] - points[i][0]
            dy = points[i+1][1] - points[i][1]
            seg_len = (dx**2 + dy**2) ** 0.5
            if seg_len > best_len:
                best_len = seg_len
                best_seg = i
        mx = (points[best_seg][0] + points[best_seg+1][0]) / 2
        my = (points[best_seg][1] + points[best_seg+1][1]) / 2

        va = 'bottom' if label_side == 'above' else 'top'
        off = label_offset if label_side == 'above' else -label_offset
        ax.text(mx, my + off, label, ha='center', va=va, fontsize=fontsize,
                color='#1A252F', style='italic',
                bbox=dict(boxstyle='round,pad=0.15', facecolor='white',
                          edgecolor='#BDC3C7', alpha=0.92, linewidth=0.5))


# ═══════════════════════════════════════════════════════════════════
#  LAYOUT — strict 5-row grid
#
#  Row 0 (y=16) : External entities (DISCOM Admin) + Processes 1.0, 2.0
#  Row 1 (y=12) : Data stores D1, D2, D3  + Process 3.0 + 6.0 + Inspection Agency
#  Row 2 (y= 8) : Process 4.0 (Billing) + 5.0 (Settlement) + 7.0 (Payment)
#  Row 3 (y= 4) : Data stores D4, D5, D6
#  Row 4 (y= 0) : Process 8.0 (Reporting) + Consumer entity
# ═══════════════════════════════════════════════════════════════════

fig, ax = plt.subplots(1, 1, figsize=(26, 20))
ax.set_xlim(-1, 25)
ax.set_ylim(-2, 19)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('Data Flow Diagram — Level 1 — CS-050 · PS-081\n'
             'Rooftop Solar Net-Metering and Subsidy Settlement Engine',
             fontsize=15, fontweight='bold', pad=25)

# ── Row 0 — External entity + Processes 1.0, 2.0 ───────────────
ext_entity(ax, 0, 15.5, 3, 1.2, 'DISCOM\nAdmin')

process_circle(ax, 7, 16, 1.6, 1.0,
               'Consumer &\nInstallation\nRegistration', '1.0', COL_P1)

process_circle(ax, 14, 16, 1.6, 1.0,
               'Meter Reading\nValidation &\nEstimation', '2.0', COL_P1)

ext_entity(ax, 20.5, 15.5, 3, 1.2, 'Inspection\nAgency')

# ── Row 1 — Data stores D1, D2, D3 + Process 3.0, 6.0 ─────────
data_store(ax, 1, 12.5, 4, 0.6, 'Consumer Registry', 'D1')
data_store(ax, 1, 11.5, 4, 0.6, 'Solar Installation Registry', 'D2')
data_store(ax, 9, 11.5, 4, 0.6, 'Meter Reading Store', 'D3')

process_circle(ax, 14, 12, 1.6, 1.0,
               'Net-Metering\nCapacity Cap\n& Banking', '3.0', COL_P1)

process_circle(ax, 21, 12, 1.6, 1.0,
               'Subsidy\nProcessing', '6.0', COL_P2)

# ── Row 2 — Processes 4.0, 5.0, 7.0 ────────────────────────────
process_circle(ax, 7, 8, 1.6, 1.0,
               'Monthly\nBilling\nEngine', '4.0', COL_P1)

process_circle(ax, 14, 8, 1.6, 1.0,
               'Annual\nSettlement', '5.0', COL_P2)

process_circle(ax, 21, 8, 1.6, 1.0,
               'Payment\nProcessing', '7.0', COL_P3)

# ── Row 3 — Data stores D4, D5, D6 ─────────────────────────────
data_store(ax, 3, 4.5, 4.5, 0.6, 'Energy Bank Store', 'D4')
data_store(ax, 10, 4.5, 4.5, 0.6, 'Bill & Payment Store', 'D5')
data_store(ax, 17, 4.5, 4.5, 0.6, 'Settlement & Subsidy Store', 'D6')

# ── Row 4 — Process 8.0 + Consumer ─────────────────────────────
process_circle(ax, 12, 1.5, 1.6, 1.0,
               'Ledger\nReporting', '8.0', COL_P3)

ext_entity(ax, 1, 0.8, 3, 1.2, 'Consumer')


# ═══════════════════════════════════════════════════════════════════
#  ARROWS — orthogonal routing with waypoints
# ═══════════════════════════════════════════════════════════════════

# A1: DISCOM Admin → 1.0 (Consumer & Solar Data)
arrow_line(ax,
    [(3, 16.1), (5.4, 16.1)],
    'Consumer &\nSolar Data', 'above', 0.25)

# A2: 1.0 → 2.0 (Consumer Specs)
arrow_line(ax,
    [(8.6, 16.3), (12.4, 16.3)],
    'Consumer Specs', 'above', 0.2)

# A3: 1.0 → D1 (Registered Consumers)
arrow_line(ax,
    [(5.5, 15.2), (5.5, 12.8), (5, 12.8)],
    'Registered\nConsumers', 'above', 0.2)

# A4: 1.0 → D2 (Solar Installations)
arrow_line(ax,
    [(5.6, 15.0), (5.6, 11.8), (5, 11.8)],
    'Solar\nInstallations', 'below', 0.3)

# A5: Consumer → 2.0 (Monthly Meter Readings)  — goes up-right
arrow_line(ax,
    [(2.5, 2.0), (2.5, 17.5), (14, 17.5), (14, 17.0)],
    'Monthly Meter\nReadings', 'above', 0.2)

# A6: 2.0 → D3 (Validated Readings)
arrow_line(ax,
    [(14, 15.0), (14, 14.5), (11, 14.5), (11, 12.1)],
    'Validated\nReadings', 'above', 0.2)

# A7: 2.0 → 3.0 (Validated Import & Export)
arrow_line(ax,
    [(14.6, 15.0), (14.6, 14.0), (14.6, 13.0)],
    'Validated\nImport & Export', 'above', 0.3, fontsize=6)

# A8: D1/D2 → 3.0 (Load & Capacity)
arrow_line(ax,
    [(5, 12.1), (8, 12.1), (8, 12.3), (12.4, 12.3)],
    'Load & Capacity', 'above', 0.2)

# A9: 3.0 → 4.0 (Net Billed Units, Bank State)
arrow_line(ax,
    [(12.5, 11.5), (10, 11.5), (10, 9.5), (8.5, 9.5), (8.5, 9.0)],
    'Net Billed Units,\nBank State', 'above', 0.2)

# A10: 3.0 → D4 (Bank Updates)
arrow_line(ax,
    [(13, 11.0), (13, 10), (5.5, 10), (5.5, 5.1)],
    'Bank Updates', 'above', 0.2)

# A11: 4.0 → 5.0 (March Bank Balance)
arrow_line(ax,
    [(8.6, 8.3), (12.4, 8.3)],
    'March Bank\nBalance', 'above', 0.2)

# A12: 4.0 → 7.0 (Bill Amounts)
arrow_line(ax,
    [(8.6, 7.7), (12, 7.7), (12, 7.3), (19.4, 7.3), (19.4, 7.5)],
    'Bill Amounts', 'below', 0.2)

# A13: 5.0 → 7.0 (Credit Note Balance)
arrow_line(ax,
    [(15.6, 8), (19.4, 8)],
    'Credit Note\nBalance', 'above', 0.2)

# A14: 5.0 → D6 (Credit Note Records)
arrow_line(ax,
    [(15, 7.0), (15, 6.5), (19.5, 6.5), (19.5, 5.1)],
    'Credit Note\nRecords', 'above', 0.2)

# A15: 1.0 → 6.0 (Solar Capacity & Dates)
arrow_line(ax,
    [(8.6, 16.6), (21, 16.6), (21, 13.0)],
    'Solar Capacity & Dates', 'above', 0.2)

# A16: Inspection Agency → 6.0 (Inspection Results)
arrow_line(ax,
    [(22, 15.5), (22, 13.0)],
    'Inspection\nResults', 'above', 0.3)

# A17: 6.0 → D6 (Subsidy Schedules)
arrow_line(ax,
    [(21, 11.0), (21, 5.1)],
    'Subsidy\nSchedules', 'above', 0.3)

# A18: 7.0 → D5 (Payment Records)
arrow_line(ax,
    [(19.5, 7.0), (19.5, 6.0), (14.5, 6.0), (14.5, 5.1)],
    'Payment Records', 'above', 0.2)

# A19: 4.0 → D4 (Billing → Energy Bank read/update)
arrow_line(ax,
    [(6, 7.0), (6, 5.1)],
    'Billing\nBank Read', 'above', 0.2)

# A20: 4.0 → D5 (Billing Results → Bill Store)
arrow_line(ax,
    [(7.5, 7.0), (7.5, 5.5), (10.5, 5.5), (10.5, 5.1)],
    'Billing\nResults', 'above', 0.2)

# A21: D4 → 8.0 (Settlement Data → Reporting)
arrow_line(ax,
    [(5.5, 4.5), (5.5, 3.5), (10.5, 3.5), (10.5, 2.0)],
    'Settlement\nData', 'below', 0.2)

# A22: D5 → 8.0 (Bill Data → Reporting)
arrow_line(ax,
    [(12.5, 4.5), (12.5, 2.5)],
    'Bill Data', 'above', 0.3)

# A23: D6 → 8.0 (Subsidy Data → Reporting)
arrow_line(ax,
    [(19.5, 4.5), (19.5, 3), (13.5, 3), (13.5, 2.0)],
    'Subsidy &\nSettlement Data', 'below', 0.2)

# A24: 8.0 → Consumer (Reports, Ledgers, Credit Notes)
arrow_line(ax,
    [(10.4, 1.5), (4, 1.5)],
    'Monthly Ledgers, Credit Notes,\nSubsidy Schedules', 'above', 0.2)


# ═══════════════════════════════════════════════════════════════════
#  SAVE
# ═══════════════════════════════════════════════════════════════════
plt.tight_layout()
fig.savefig(os.path.join(OUT, '06b_dfd_level1.png'), dpi=200,
            bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '06b_dfd_level1.svg'),
            bbox_inches='tight', facecolor='white')
plt.close()
print("DFD Level 1 (rewritten): DONE — saved to docs/diagrams/")
