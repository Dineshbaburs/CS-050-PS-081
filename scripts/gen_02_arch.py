"""
CS-050 PS-081 — Diagram 2: Updated System Architecture & Integration Diagram
Shows:
  - Data Layer (data/input/, data/output/)
  - Application Orchestrator Layer (application/)
  - Module 1: modules/module_1_metering_billing/ (Dinesh Babu R S)
  - Module 2: modules/module_2_settlement_subsidy/ (Edwin Sam Liju)
  - Inter-Module Integration Contract Channel (docs/integration-contract.md)
  - Shared Contract Foundation (shared/ — Decimal DTOs, Enums, Protocols, Exceptions)
  - Independent Unit & Integration Test Suites (tests/)
Generates 02_system_architecture.png and 02_system_architecture.svg.
Source: docs/module-division.md, docs/integration-contract.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

fig, ax = plt.subplots(1, 1, figsize=(22, 16))
ax.set_xlim(0, 22)
ax.set_ylim(-15.5, 2.5)
ax.set_aspect('equal')
ax.axis('off')

ax.text(11, 2.05, 'System Architecture & Module Integration Diagram — CS-050 · PS-081',
        ha='center', va='center', fontsize=15, fontweight='bold', color='#1A252F')
ax.text(11, 1.48, 'Rooftop Solar Net-Metering and Subsidy Settlement Engine  |  10 SECONDS Placement Training Team',
        ha='center', va='center', fontsize=10, color='#566573')


def draw_box(x, y, w, h, title, subtitle='', bg='#3498DB', edge='#1A252F',
             fg='white', sub_fg='#F4F6F7', title_size=9.5, sub_size=7.3, lw=1.6, pad=0.06):
    r = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad={pad}",
                       facecolor=bg, edgecolor=edge, linewidth=lw)
    ax.add_patch(r)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.65, title, ha='center', va='center',
                fontsize=title_size, fontweight='bold', color=fg, family='sans-serif')
        ax.text(x + w / 2, y + h * 0.28, subtitle, ha='center', va='center',
                fontsize=sub_size, color=sub_fg, style='italic', family='sans-serif')
    else:
        ax.text(x + w / 2, y + h / 2, title, ha='center', va='center',
                fontsize=title_size, fontweight='bold', color=fg, family='sans-serif')


def draw_zone(x, y, w, h, title, owner_line, bg, edge, title_color, owner_size=8.2):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12",
                       facecolor=bg, edgecolor=edge, linewidth=2.2, linestyle='--')
    ax.add_patch(r)
    ax.text(x + w / 2, y + h - 0.30, title, ha='center', va='center',
            fontsize=10.5, fontweight='bold', color=title_color)
    ax.text(x + w / 2, y + h - 0.72, owner_line, ha='center', va='center',
            fontsize=owner_size, fontweight='bold', color='#34495E', linespacing=1.25)


def ortho_arrow(points, label='', color='#2C3E50', lw=1.6, ls='-', label_xy=None,
                fontsize=7.2, label_bg='white'):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    if len(points) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, linewidth=lw, linestyle=ls, solid_capstyle='round')
    ax.annotate('', xy=points[-1], xytext=points[-2],
                arrowprops=dict(arrowstyle='->', color=color, lw=lw, linestyle=ls,
                                shrinkA=0, shrinkB=0))
    if label:
        if label_xy is None:
            lx = (points[0][0] + points[-1][0]) / 2
            ly = (points[0][1] + points[-1][1]) / 2
        else:
            lx, ly = label_xy
        ax.text(lx, ly, label, ha='center', va='center', fontsize=fontsize,
                color='#1A252F', fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.18', facecolor=label_bg,
                          edgecolor=color, linewidth=0.8, alpha=0.95))


# ── ROW 1: DATA INPUT LAYER ──────────────────────────────────────────────────
draw_box(1.0, 0.0, 20.0, 0.95,
         'INPUT COMMAND LAYER  (data/input/ — Zero UI)',
         'Command Files: Consumers · Solar Installations · Monthly Bidirectional Readings · Technical Inspections · Payment Events',
         bg='#16A085', edge='#0E6251', title_size=10, sub_size=8)

# ── ROW 2: APPLICATION ORCHESTRATOR ─────────────────────────────────────────
draw_box(2.0, -1.75, 18.0, 1.0,
         'MAIN APPLICATION LAYER  (application/ — Shared Orchestration, Zero Domain Duplication)',
         'cli.py  |  command_parser.py  |  orchestrator.py  (Module 1 -> Shared DTOs -> Module 2)  |  report_formatter.py',
         bg='#34495E', edge='#1A252F', title_size=10, sub_size=8)

# Arrow Input -> Application (stops cleanly at box padding edges)
ortho_arrow([(11.0, -0.06), (11.0, -0.69)], label='Command Streams',
            color='#0E6251', label_xy=(12.6, -0.38))

# ── ROW 3: TWO INDEPENDENT MODULES + CENTER INTEGRATION CHANNEL ─────────────
# Module 1 Zone (Left) — outer x: 0.48..8.32, outer top: -2.58, outer bottom: -9.92
draw_zone(0.6, -9.8, 7.6, 7.1,
          'MODULE 1: Solar Metering & Billing Engine',
          'modules/module_1_metering_billing/  |  Owner: Dinesh Babu R S (2460360)',
          bg='#EBF5FB', edge='#2471A3', title_color='#1B4F72')

draw_box(1.1, -4.75, 6.6, 0.80,
         'consumer/ & installation/ — Registration & Links',
         'Validates Category, Load kW, Solar kWp, 1:0..1 Link, Non-Solar (BR-04)',
         bg='#2E86C1', edge='#1B4F72', title_size=8.5, sub_size=6.7)

draw_box(1.1, -5.85, 6.6, 0.80,
         'meter_readings/ — Plausibility, Dups & Estimation',
         'Missing/Invalid/Dup Guards · 0.25 PF Check · 3-Mo Accepted Avg (BR-10)',
         bg='#2E86C1', edge='#1B4F72', title_size=8.4, sub_size=6.6)

draw_box(1.1, -6.95, 6.6, 0.80,
         'net_metering/ — Capacity Cap & Energy Bank',
         'C > L Cap (FORFEITED) · Netting · Priority Bank Drawdown (BR-01, 03, 05)',
         bg='#2471A3', edge='#154360', title_size=8.5, sub_size=6.7)

draw_box(1.1, -8.05, 6.6, 0.80,
         'billing/ — Tariffs, Fixed Charges & Duty',
         'max(Load, Solar) Fixed · Domestic Slabs / Comm Flat · Duty (BR-02, 04, 07)',
         bg='#1F618D', edge='#154360', title_size=8.5, sub_size=6.7)

draw_box(1.1, -9.10, 6.6, 0.65,
         'services/ (Facade + History Store) | README.md | module_1/tests/',
         bg='#D6EAF8', edge='#2471A3', fg='#1B4F72', title_size=7.6)

# Internal M1 flow arrows
ortho_arrow([(4.4, -4.81), (4.4, -4.99)], color='#1B4F72', lw=1.2)
ortho_arrow([(4.4, -5.91), (4.4, -6.09)], color='#1B4F72', lw=1.2)
ortho_arrow([(4.4, -7.01), (4.4, -7.19)], color='#1B4F72', lw=1.2)
ortho_arrow([(4.4, -8.11), (4.4, -8.39)], color='#1B4F72', lw=1.2)

# Integration Contract Center Column — outer top: -2.58, outer bottom: -9.92 (matches M1/M2 symmetrically)
draw_zone(8.9, -9.8, 4.2, 7.1,
          'INTEGRATION CONTRACT',
          'docs/integration-contract.md\n(Acyclic · Zero Cross-Import)',
          bg='#F8F9F9', edge='#7F8C8D', title_color='#2C3E50', owner_size=7.3)

draw_box(9.2, -4.75, 3.6, 0.80,
         'ConsumerRecord &\nSolarInstallationRecord',
         'ID, Category, Load, kWp, Comm. Date',
         bg='#FFFFFF', edge='#566573', fg='#1A252F', sub_fg='#566573', title_size=7.9, sub_size=6.6)

draw_box(9.2, -6.95, 3.6, 1.40,
         'MonthlyBillRecord\n(Immutable Decimal DTO)',
         'energy_charge_rs · fixed_charge_rs\nduty_rs · gross_bill_rs · due_date\nclosing_bank_kwh · is_march_month',
         bg='#FFFFFF', edge='#566573', fg='#1A252F', sub_fg='#566573', title_size=7.9, sub_size=6.6)

draw_box(9.2, -9.10, 3.6, 1.35,
         'ValidatedReadingRecord &\nSettlement / Payment Outputs',
         'Credit Notes · Bank Reset Confirm\nSubsidy Schedule · Late Interest',
         bg='#FFFFFF', edge='#566573', fg='#1A252F', sub_fg='#566573', title_size=7.7, sub_size=6.6)

# Module 2 Zone (Right) — outer x: 13.68..21.52
draw_zone(13.8, -9.8, 7.6, 7.1,
          'MODULE 2: Annual Settlement, Subsidy & Payment',
          'modules/module_2_settlement_subsidy/  |  Owner: Edwin Sam Liju (2460362)',
          bg='#FDEDEC', edge='#C0392B', title_color='#78281F')

draw_box(14.3, -4.75, 6.6, 0.80,
         'subsidy/ — Eligibility, Tiers & 90d/30d Schedule',
         '30k/18k/78k Cap · 90d Window · 10% Lapse · +30d Tranche (BR-08, 09)',
         bg='#E74C3C', edge='#78281F', title_size=8.4, sub_size=6.6)

draw_box(14.3, -5.85, 6.6, 0.80,
         'annual_settlement/ & credits/ — Settlement & Rollover',
         'March Bank x Rs 3/kWh · Non-Cash Note · 1 Apr Reset · Carryover (BR-06, 12)',
         bg='#CB4335', edge='#78281F', title_size=8.2, sub_size=6.5)

draw_box(14.3, -6.95, 6.6, 0.80,
         'payments/ — Validation, Dup Guard & Late Interest',
         'Link Bill & Settlement · 15d Grace · 1.5%/mo Int. (Excl. Credit/Duty) (BR-11)',
         bg='#B03A2E', edge='#641E16', title_size=8.2, sub_size=6.5)

draw_box(14.3, -8.05, 6.6, 0.80,
         'reports/ — Credit Notes & Subsidy Schedules',
         'Calculation-Free Output Formatting · Verified Decimal Financial Totals',
         bg='#922B21', edge='#641E16', title_size=8.4, sub_size=6.6)

draw_box(14.3, -9.10, 6.6, 0.65,
         'services/ (Validator + Facade) | README.md | module_2/tests/',
         bg='#FADBD8', edge='#C0392B', fg='#78281F', title_size=7.6)

# Internal M2 flow arrows
ortho_arrow([(17.6, -5.91), (17.6, -6.09)], color='#78281F', lw=1.2)
ortho_arrow([(17.6, -7.01), (17.6, -7.19)], color='#78281F', lw=1.2)
ortho_arrow([(17.6, -8.11), (17.6, -8.39)], color='#78281F', lw=1.2)

# Arrows Application <-> M1, Contract, M2
ortho_arrow([(4.4, -1.81), (4.4, -2.58)], label='Invoke Protocol',
            color='#1B4F72', label_xy=(2.9, -2.18))
ortho_arrow([(17.6, -1.81), (17.6, -2.58)], label='Invoke Protocol',
            color='#78281F', label_xy=(19.1, -2.18))
ortho_arrow([(11.0, -2.58), (11.0, -1.81)], label='Consolidated DTOs to Formatter',
            color='#34495E', ls='--', label_xy=(11.0, -2.18), fontsize=7.0)

# Strictly Orthogonal Data-Flow Arrows: M1 <-> Contract <-> M2
ortho_arrow([(7.76, -4.35), (9.14, -4.35)], color='#2471A3', lw=1.5)
ortho_arrow([(12.86, -4.35), (14.24, -4.35)], color='#C0392B', lw=1.5)

ortho_arrow([(7.76, -7.65), (8.42, -7.65), (8.42, -6.25), (9.14, -6.25)], color='#2471A3', lw=1.6)
ortho_arrow([(12.86, -5.90), (13.45, -5.90), (13.45, -5.45), (14.24, -5.45)], color='#C0392B', lw=1.6)
ortho_arrow([(12.86, -6.55), (14.24, -6.55)], color='#C0392B', lw=1.6)

# Outputs from M1 & M2 into Consolidated Contract Box
ortho_arrow([(7.76, -5.45), (8.65, -5.45), (8.65, -8.425), (9.14, -8.425)], color='#2471A3', lw=1.4)
ortho_arrow([(14.24, -7.65), (13.55, -7.65), (13.55, -8.425), (12.86, -8.425)], color='#78281F', lw=1.4)

# ── ROW 4: SHARED FOUNDATION LAYER (shared/) ─────────────────────────────────
draw_box(1.0, -12.15, 20.0, 1.25,
         'SHARED CONTRACT & CONFIGURATION LAYER  (shared/ — Single Source of Truth)',
         'models.py (Frozen DTOs) | validators.py | config.py & rates.py | precision.py (Decimal) | enums.py | interfaces.py | exceptions.py',
         bg='#F39C12', edge='#9A7D0A', fg='#1A252F', sub_fg='#2C3E50', title_size=10, sub_size=7.7)

# Dashed dependency arrows showing Modules depend ONLY on shared/
ortho_arrow([(4.4, -9.92), (4.4, -10.84)], label='imports only shared/',
            color='#9A7D0A', ls='--', label_xy=(6.15, -10.38))
ortho_arrow([(17.6, -9.92), (17.6, -10.84)], label='imports only shared/',
            color='#9A7D0A', ls='--', label_xy=(19.35, -10.38))

# ── ROW 5: OUTPUT & INTEGRATION VERIFICATION LAYER ──────────────────────────
draw_box(1.0, -13.95, 12.6, 1.15,
         'OUTPUT LAYER  (data/output/ & CLI Print)',
         'Monthly Consumer Ledgers  ·  March Settlement Credit Notes  ·  Subsidy Schedules  ·  Plausibility & FORFEITED Audit Logs',
         bg='#27AE60', edge='#145A32', title_size=9.5, sub_size=7.6)

draw_box(14.2, -13.95, 6.8, 1.15,
         'INTEGRATION & E2E VERIFICATION  (tests/)',
         'tests/integration/ (IT-01..IT-08) · module_1/tests/ · module_2/tests/ · tests/unit/',
         bg='#8E44AD', edge='#4A235A', title_size=9.2, sub_size=6.8)

# Arrow Application -> Output (outer left route clear of all boxes and borders)
ortho_arrow([(1.94, -1.25), (0.2, -1.25), (0.2, -13.38), (0.94, -13.38)],
            label='Print & Export Outputs',
            color='#145A32', label_xy=(1.75, -12.48))

# Footer note
ax.text(11, -14.85,
        'Strict Architecture Rules: (1) Module 1 and Module 2 never import each other directly; '
        '(2) Financial values use Python Decimal; (3) Team CS-050: Dinesh Babu R S (2460360) & Edwin Sam Liju (2460362) only — Evan Devanand P A removed.',
        ha='center', va='center', fontsize=8.5, color='#566573', style='italic')

plt.tight_layout()
fig.savefig(os.path.join(OUT, '02_system_architecture.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '02_system_architecture.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("Updated System Architecture Diagram: DONE")
