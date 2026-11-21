"""
CS-050 PS-081 — Diagram 1: Entity Relationship Diagram
Generates ER diagram as PNG and SVG using matplotlib.
Source: docs/data-dictionary.md
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'diagrams')

def draw_entity(ax, x, y, name, fields, pk_fields, fk_fields, w=2.8, header_h=0.4, row_h=0.28):
    total_h = header_h + len(fields) * row_h + 0.1
    # Entity box
    rect = FancyBboxPatch((x, y - total_h), w, total_h,
                          boxstyle="round,pad=0.05", facecolor='#E8F4FD',
                          edgecolor='#2C3E50', linewidth=1.5)
    ax.add_patch(rect)
    # Header
    header = FancyBboxPatch((x, y - header_h), w, header_h,
                            boxstyle="round,pad=0.05", facecolor='#2980B9',
                            edgecolor='#2C3E50', linewidth=1.5)
    ax.add_patch(header)
    ax.text(x + w/2, y - header_h/2, name, ha='center', va='center',
            fontsize=9, fontweight='bold', color='white', family='monospace')
    # Fields
    for i, f in enumerate(fields):
        fy = y - header_h - (i + 0.5) * row_h - 0.05
        prefix = ''
        color = '#2C3E50'
        if f in pk_fields:
            prefix = 'PK '
            color = '#E74C3C'
        elif f in fk_fields:
            prefix = 'FK '
            color = '#8E44AD'
        ax.text(x + 0.15, fy, f"{prefix}{f}", ha='left', va='center',
                fontsize=6.5, color=color, family='monospace')
    return (x, y, x + w, y - total_h, w, total_h)

def draw_relationship(ax, x1, y1, x2, y2, label, card_near, card_far):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color='#7F8C8D', lw=1.2))
    mx, my = (x1 + x2)/2, (y1 + y2)/2
    ax.text(mx, my + 0.15, label, ha='center', va='bottom',
            fontsize=6, color='#2C3E50', style='italic')
    ax.text(x1 + (x2-x1)*0.15, y1 + (y2-y1)*0.15 + 0.1, card_near,
            ha='center', va='bottom', fontsize=6, color='#E74C3C', fontweight='bold')
    ax.text(x1 + (x2-x1)*0.85, y1 + (y2-y1)*0.85 + 0.1, card_far,
            ha='center', va='bottom', fontsize=6, color='#E74C3C', fontweight='bold')

fig, ax = plt.subplots(1, 1, figsize=(22, 16))
ax.set_xlim(-1, 21)
ax.set_ylim(-14, 2)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('Entity Relationship Diagram — CS-050 · PS-081\nRooftop Solar Net-Metering and Subsidy Settlement Engine',
             fontsize=14, fontweight='bold', pad=20)

# Draw entities
consumer_fields = ['consumer_id', 'consumer_name', 'category', 'sanctioned_load_kw', 'connection_date']
draw_entity(ax, 0, 1, 'CONSUMER', consumer_fields, ['consumer_id'], [])

solar_fields = ['installation_id', 'consumer_id', 'capacity_kwp', 'commissioning_date', 'subsidy_eligible']
draw_entity(ax, 7, 1, 'SOLAR_INSTALLATION', solar_fields, ['installation_id'], ['consumer_id'])

meter_fields = ['reading_id', 'consumer_id', 'billing_year', 'billing_month', 'import_kwh', 'export_kwh', 'is_valid', 'is_estimated', 'effective_export_kwh', 'forfeited_kwh']
draw_entity(ax, 0, -4, 'METER_READING', meter_fields, ['reading_id'], ['consumer_id'])

ledger_fields = ['ledger_id', 'consumer_id', 'reading_id', 'billing_month', 'billing_year', 'opening_bank_kwh', 'net_units_kwh', 'bank_drawn_kwh', 'surplus_banked_kwh', 'closing_bank_kwh', 'net_billed_units', 'fixed_charge_rs', 'energy_charge_rs', 'duty_rs', 'total_bill_rs', 'credit_offset_rs', 'net_payable_rs', 'bill_date', 'due_date']
draw_entity(ax, 7, -4, 'MONTHLY_BILL_LEDGER', ledger_fields, ['ledger_id'], ['consumer_id', 'reading_id'])

settlement_fields = ['settlement_id', 'consumer_id', 'settlement_year', 'march_bank_kwh', 'feed_in_tariff_rate', 'credit_note_amount', 'credit_balance_remaining', 'settlement_date']
draw_entity(ax, 14, 1, 'ANNUAL_SETTLEMENT', settlement_fields, ['settlement_id'], ['consumer_id'])

subsidy_fields = ['subsidy_id', 'installation_id', 'consumer_id', 'solar_capacity_kwp', 'base_subsidy_rs', 'commissioning_date', 'inspection_date', 'inspection_result', 'days_to_inspection', 'is_lapsed', 'penalty_deduction_rs', 'final_subsidy_rs', 'disbursement_date', 'disbursement_status']
draw_entity(ax, 14, -4, 'SUBSIDY_RECORD', subsidy_fields, ['subsidy_id'], ['installation_id', 'consumer_id'])

payment_fields = ['payment_id', 'ledger_id', 'consumer_id', 'payment_date', 'amount_paid', 'days_late', 'late_interest_rs', 'credit_applied_rs']
draw_entity(ax, 7, -12, 'PAYMENT_RECORD', payment_fields, ['payment_id'], ['ledger_id', 'consumer_id'])

# Relationships — using connection points
# Consumer -> Solar Installation (1:0..1)
draw_relationship(ax, 2.8, 0.5, 7, 0.5, 'owns', '1', '0..1')
# Consumer -> Meter Reading (1:N)
draw_relationship(ax, 1.4, -1.3, 1.4, -4, 'records', '1', '0..*')
# Consumer -> Annual Settlement (1:N)
draw_relationship(ax, 2.8, 0, 14, 0, 'receives', '1', '0..*')
# Consumer -> Subsidy (1:N)
draw_relationship(ax, 2.8, -0.5, 14, -4.5, 'claims', '1', '0..*')
# Solar Installation -> Subsidy (1:0..1)
draw_relationship(ax, 9.8, -1.3, 14, -5, 'qualifies', '1', '0..1')
# Meter Reading -> Monthly Bill (1:1)
draw_relationship(ax, 2.8, -6, 7, -6, 'generates', '1', '1')
# Monthly Bill -> Payment (1:N)
draw_relationship(ax, 8.4, -10.5, 8.4, -12, 'settled_by', '1', '0..*')
# Annual Settlement -> Monthly Bill (offsets)
draw_relationship(ax, 14, -1.5, 9.8, -4.5, 'offsets', '0..*', '0..*')

# Legend
legend_elements = [
    mpatches.Patch(facecolor='#E74C3C', label='PK = Primary Key'),
    mpatches.Patch(facecolor='#8E44AD', label='FK = Foreign Key'),
    mpatches.Patch(facecolor='#2980B9', label='Entity Header'),
]
ax.legend(handles=legend_elements, loc='lower right', fontsize=8, framealpha=0.9)

plt.tight_layout()
fig.savefig(os.path.join(OUT, '01_er_diagram.png'), dpi=200, bbox_inches='tight', facecolor='white')
fig.savefig(os.path.join(OUT, '01_er_diagram.svg'), bbox_inches='tight', facecolor='white')
plt.close()
print("ER Diagram: DONE")
