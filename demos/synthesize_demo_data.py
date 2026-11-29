"""Autonomous synthesis generator for personalized enterprise demonstration datasets:
- Demo A: Nordic Marine Logistics AS (Shore Staff Operational Policies)
- Demo B: Vanguard Fleet Management Pte Ltd (Marine Spares Procurement & Catalog)
"""

import csv
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def build_pdf(filename: Path, title: str, subtitle: str, sections: list):
    doc = SimpleDocTemplate(str(filename), pagesize=letter, rightMargin=45, leftMargin=45, topMargin=45, bottomMargin=45)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=17,
        leading=21,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSub',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=14
    )
    h2_style = ParagraphStyle(
        'DocH2',
        parent=styles['Heading2'],
        fontSize=12,
        leading=15,
        textColor=colors.HexColor('#1E293B'),
        spaceBefore=10,
        spaceAfter=5
    )
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor('#334155'),
        spaceAfter=7
    )

    story = [
        Paragraph(title, title_style),
        Paragraph(subtitle, subtitle_style),
        Spacer(1, 8)
    ]

    for heading, text in sections:
        story.append(Paragraph(heading, h2_style))
        story.append(Paragraph(text, body_style))
        story.append(Spacer(1, 4))

    doc.build(story)


def generate_nordic_marine_hr_demo():
    base_dir = Path("demos/hr_policy")
    docs_dir = base_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Brief
    brief = "I need an assistant that answers HR policy questions for shore staff."
    (base_dir / "brief.txt").write_text(brief, encoding="utf-8")

    # 2. Leave Policy PDF
    leave_sections = [
        ("1. Annual Leave Entitlement",
         "All full-time shore-based personnel at Nordic Marine Logistics AS are allocated 28 working days of fully compensated annual leave per fiscal calendar year. Accrual is calculated pro-rata at 2.33 days per completed month of active service."),
        ("2. Annual Leave Carry-Over Protocol",
         "A maximum balance of 6 unused leave days may be transferred into the following operational year. All carried-over days must be scheduled and taken prior to April 15th, after which any remaining carry-over allowance lapses without financial buy-out."),
        ("3. Sick Leave & Medical Validation",
         "Shore staff receive up to 12 paid sick leave days annually. Any health-related absence exceeding 3 consecutive calendar days necessitates a signed physician's certificate submitted to HR operations within 48 hours of return to duty."),
        ("4. Parental Leave Provisions",
         "Primary caregivers are entitled to 18 weeks of continuous paid parental leave at full basic salary. Secondary caregivers are granted 6 weeks of fully paid leave."),
        ("5. Resignation & Notice Period",
         "Permanent shore employees must submit a minimum of 45 days formal written notice of resignation to their department head and corporate HR operations."),
        ("6. Disciplinary Enforcement for Unauthorized Absence",
         "Unexcused or unapproved absence extending past 5 consecutive business days triggers an automatic Category 2 Conduct Infraction governed by the corporate Ethics and Conduct Code.")
    ]
    build_pdf(
        docs_dir / "leave_policy.pdf",
        "Nordic Marine Logistics AS — Shore Staff Leave & Absence Policy",
        "Operational Standard Operating Procedure — Document Ref: NML-HR-SOP-2026-04",
        leave_sections
    )

    # 3. Code of Conduct PDF
    conduct_sections = [
        ("1. Workplace Conduct & Respectful Environment",
         "Nordic Marine Logistics enforces zero tolerance toward harassment, discriminatory practices, verbal intimidation, or unsafe behavior. Breaches result in immediate disciplinary suspension."),
        ("2. Corporate Gifts and Hospitality Ceiling",
         "Employees are prohibited from accepting gifts, entertainment, or vendor benefits with a fair market value exceeding €60 EUR. Any token gift valued over €25 EUR must be recorded in the NML Compliance Register within 5 working days of receipt."),
        ("3. External Interests and Conflict Disclosures",
         "Employees must formally notify the Compliance Committee within 14 calendar days regarding outside commercial directorships, secondary consulting, or familial interests in maritime suppliers."),
        ("4. Disciplinary Structure & Sanctions",
         "Violations are categorized into three distinct sanction tiers: Category 1 (formal written reprimand), Category 2 (written censure and forfeiture of annual performance bonus), and Category 3 (gross misconduct resulting in termination of employment contract without severance).")
    ]
    build_pdf(
        docs_dir / "code_of_conduct.pdf",
        "Nordic Marine Logistics AS — Corporate Code of Conduct & Ethical Standards",
        "Governance Directive — Document Ref: NML-GOV-ETH-01",
        conduct_sections
    )

    # 4. Travel and Expenses Policy PDF
    travel_sections = [
        ("1. Per-Diem Meal Allowances",
         "For domestic shore assignments within the operating country, the daily meal per-diem is capped at €85 EUR. For international assignments, the daily rate is €120 EUR. Alcoholic beverages and personal room charges are strictly non-reimbursable."),
        ("2. Air Travel Booking Standards",
         "Economy class reservations are mandatory for all flight legs under 6 hours total scheduled duration. Premium economy or business class bookings require written pre-authorization from the Chief Operating Officer for flights exceeding 7 hours."),
        ("3. Lodging Accommodation Cap",
         "Standard commercial hotel accommodations are capped at €240 EUR per night inclusive of mandatory city taxes and high-speed internet access. All reservations must flow through the central corporate travel portal."),
        ("4. Expense Filing & Audit Timeline",
         "All business expense reimbursement claims must be submitted with itemized VAT receipts through the enterprise portal within 15 calendar days following trip completion."),
        ("5. Cash Advances for Extended Assignments",
         "Staff assigned to operational port audits exceeding 7 days may request a pre-travel cash advance up to €500 EUR, subject to reconciliation within 10 days of return.")
    ]
    build_pdf(
        docs_dir / "travel_and_expenses_policy.pdf",
        "Nordic Marine Logistics AS — Business Travel & Expense Reimbursement Policy",
        "Finance Operations Policy — Document Ref: NML-FIN-TRV-09",
        travel_sections
    )
    print("✓ Demo A (Nordic Marine Logistics HR) customized documents generated.")


def generate_vanguard_ship_spares_demo():
    base_dir = Path("demos/ship_spares")
    docs_dir = base_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Brief
    brief = "I need an assistant for the fleet procurement team that finds the right spare part, its supplier, price and lead time, and can total up an order, and tell me real-time port congestion and weather conditions."
    (base_dir / "brief.txt").write_text(brief, encoding="utf-8")

    # 2. Spares Catalogue CSV (150 parts)
    expanded_rows = []
    classes = ["Suezmax-Eco", "Post-Panamax-DualFuel", "Capesize-LNG", "All-Vessel-Classes"]
    suppliers = ["SUP-BDC", "SUP-RVS"]
    categories = [
        ("ENG", "Fuel Injection Valve Assembly"),
        ("PMP", "Centrifugal Ballast Pump Impeller"),
        ("VLV", "High-Pressure Hydraulic Safety Valve"),
        ("ELE", "Switchboard Circuit Breaker 630A"),
        ("AUX", "Desalination RO Membrane Cartridge"),
        ("FIL", "Heavy Fuel Oil Duplex Filter Element")
    ]

    for i in range(1, 151):
        cat_code, cat_name = categories[i % len(categories)]
        pno = f"VMS-{cat_code}-{100 + i}"
        desc = f"{cat_name} Grade-M{100 + (i % 25)}"
        vclass = classes[i % len(classes)]
        sup = suppliers[i % len(suppliers)]
        price = f"{(145 + (i * 43) % 2850):.2f}"
        lead = str(4 + (i * 6) % 32)
        moq = str(1 + (i % 3))
        stock = str(3 + (i * 8) % 50)
        expanded_rows.append((pno, desc, vclass, sup, price, "USD", lead, moq, stock))

    csv_path = docs_dir / "spares_catalogue.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["part_no", "description", "vessel_class", "supplier_id", "unit_price", "currency", "lead_time_days", "min_order_qty", "in_stock"])
        writer.writerows(expanded_rows)

    # 3. Supplier Terms A PDF (Bergen Diesel Components Ltd)
    terms_a_sections = [
        ("1. Commercial Settlement Terms",
         "All procurement orders placed with Bergen Diesel Components Ltd (SUP-BDC) are payable Net 30 days from the invoice date. Late payments incur a commercial interest surcharge of 1.5% per month."),
        ("2. Warranty Coverage Standard",
         "Bergen Diesel guarantees components against manufacturing defects for 18 months from delivery date or 2,500 continuous engine operating hours, whichever benchmark is reached first."),
        ("3. Restocking Charges on Returned Parts",
         "Standard stock parts returned within 30 days in sealed packaging are subject to a 12% restocking and inspection fee. Made-to-order components are strictly non-refundable."),
        ("4. Minimum Order Threshold & Freight",
         "The minimum accepted purchase order value is $600 USD. Delivery terms are FOB Bergen Port facility for European routes, or CIF Singapore Anchorage for Southeast Asian deliveries.")
    ]
    build_pdf(
        docs_dir / "supplier_terms_A.pdf",
        "Vanguard Fleet Management — Supplier Agreement: Bergen Diesel Components (SUP-BDC)",
        "Procurement Contract Schedule — Ref: VFM-SUP-AGR-01",
        terms_a_sections
    )

    # 4. Supplier Terms B PDF (Rotterdam Valve Systems BV)
    terms_b_sections = [
        ("1. Payment Terms & Early Settlement Incentive",
         "Standard commercial invoices issued by Rotterdam Valve Systems BV (SUP-RVS) carry Net 14-day terms. An early settlement discount of 2.5% applies if payment is finalized within 7 business days."),
        ("2. Comprehensive OEM Warranty",
         "All genuine valve systems and actuator components are warranted for 24 months from vessel commissioning date."),
        ("3. Expedited Emergency AOG Dispatch",
         "For vessel-delayed emergencies, Rotterdam Valve Systems provides 24-hour expedited international air-freight dispatch at a flat administrative fee of €280 EUR plus actual courier air bill charges."),
        ("4. Discrepancy & Transit Notice Window",
         "Any shortage, physical damage, or technical non-conformance must be formally lodged in writing within 5 business days following discharge receipt.")
    ]
    build_pdf(
        docs_dir / "supplier_terms_B.pdf",
        "Vanguard Fleet Management — Supplier Agreement: Rotterdam Valve Systems (SUP-RVS)",
        "Procurement Contract Schedule — Ref: VFM-SUP-AGR-02",
        terms_b_sections
    )
    print("✓ Demo B (Vanguard Fleet Ship Spares) customized documents generated.")


if __name__ == "__main__":
    generate_nordic_marine_hr_demo()
    generate_vanguard_ship_spares_demo()
