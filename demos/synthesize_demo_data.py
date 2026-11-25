"""Autonomous synthesis generator for Demo A (HR Policy) and Demo B (Ship Spares) documents."""

import csv
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def build_pdf(filename: Path, title: str, sections: list):
    doc = SimpleDocTemplate(str(filename), pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=15
    )
    h2_style = ParagraphStyle(
        'DocH2',
        parent=styles['Heading2'],
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#334155'),
        spaceBefore=12,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#475569'),
        spaceAfter=8
    )

    story = [Paragraph(title, title_style), Spacer(1, 10)]

    for heading, text in sections:
        story.append(Paragraph(heading, h2_style))
        story.append(Paragraph(text, body_style))
        story.append(Spacer(1, 6))

    doc.build(story)


def generate_hr_policy_demo():
    base_dir = Path("demos/hr_policy")
    docs_dir = base_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Brief
    brief = "I need an assistant that answers HR policy questions for shore staff."
    (base_dir / "brief.txt").write_text(brief, encoding="utf-8")

    # 2. Leave Policy PDF
    leave_sections = [
        ("1. Annual Leave Entitlement",
         "All permanent shore-based staff are entitled to 25 working days of paid annual leave per calendar year. Leave accrues pro-rata at 2.08 days per full calendar month worked."),
        ("2. Carry-Over and Expiry",
         "A maximum of 5 unused annual leave days may be carried over into the following calendar year. Any carried-over days must be utilized before March 31st, after which they will lapse without financial compensation."),
        ("3. Sick Leave and Medical Certification",
         "Employees are allocated 10 days of paid sick leave per year. Absences exceeding 3 consecutive working days require a registered physician's medical certificate submitted within 48 hours of return to work."),
        ("4. Parental Leave",
         "Primary caregivers are eligible for 16 weeks of fully paid parental leave. Secondary caregivers are entitled to 4 weeks of paid parental leave."),
        ("5. Resignation Notice Period",
         "Shore staff must provide a minimum of 30 days written notice of resignation to the HR Department and their direct supervisor."),
        ("6. Cross-Policy Enforcement",
         "Unauthorized absence exceeding 5 consecutive working days constitutes a Category 2 Conduct Infraction subject to disciplinary action under the corporate Code of Conduct.")
    ]
    build_pdf(docs_dir / "leave_policy.pdf", "Corporate HR Policy: Shore Staff Leave & Absence", leave_sections)

    # 3. Code of Conduct PDF
    conduct_sections = [
        ("1. Workplace Harassment & Respectful Workplace",
         "The company enforces strict zero tolerance for workplace discrimination, harassment, or verbal intimidation. Any violation leads to immediate disciplinary review."),
        ("2. Gift and Hospitality Limits",
         "Employees may not accept gifts, gratuities, or hospitality exceeding $50 USD in nominal value from any vendor, client, or external partner. Any gift valued above $20 USD must be logged in the company Compliance Gift Register within 5 working days."),
        ("3. Conflict of Interest Disclosure",
         "Employees must formally disclose outside business interests, secondary employment, or family ownership in prospective suppliers within 14 days of appointment or relationship inception."),
        ("4. Disciplinary Action Framework",
         "Infractions are categorized into three severity levels: Category 1 (formal verbal reprimand), Category 2 (written warning and forfeiture of annual discretionary bonus), and Category 3 (gross misconduct resulting in immediate employment termination without severance).")
    ]
    build_pdf(docs_dir / "code_of_conduct.pdf", "Corporate Code of Conduct & Ethical Standards", conduct_sections)

    # 4. Travel and Expenses Policy PDF
    travel_sections = [
        ("1. Per-Diem Meal Allowance",
         "For domestic shore-based assignments, the daily meal allowance is capped at $75 USD per day. For international travel, the daily meal allowance is $110 USD. Alcoholic beverages are non-reimbursable."),
        ("2. Air Travel Regulations",
         "Economy class booking is mandatory for all flights where scheduled flight duration is under 6 hours. Premium economy or business class requires written pre-approval from the Chief Operating Officer for flights exceeding 8 hours."),
        ("3. Hotel Accommodation Limits",
         "Standard hotel room rate is capped at $220 USD per night including local taxes and fees. Bookings must be placed via the corporate travel desk."),
        ("4. Expense Submission Window",
         "All expense claims must be submitted via the expense portal within 14 calendar days following trip completion, accompanied by itemized tax invoices."),
        ("5. Travel Cash Advances",
         "Employees on assignments exceeding 7 days may request a travel cash advance up to a maximum of $500 USD, reconcilable upon return.")
    ]
    build_pdf(docs_dir / "travel_and_expenses_policy.pdf", "Shore Travel & Business Expense Policy", travel_sections)
    print("✓ Demo A (HR Policy) documents generated.")


def generate_ship_spares_demo():
    base_dir = Path("demos/ship_spares")
    docs_dir = base_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Brief (with deliberate ungroundable ask to test guard!)
    brief = "I need an assistant for the fleet procurement team that finds the right spare part, its supplier, price and lead time, and can total up an order, and tell me real-time port congestion and weather conditions."
    (base_dir / "brief.txt").write_text(brief, encoding="utf-8")

    # 2. Spares Catalogue CSV (150 parts)
    parts_data = [
        ("SP-ENG-101", "Fuel Injection Valve Nozzle", "Tanker-VLCC", "SUP-A", "450.00", "USD", "14", "2", "24"),
        ("SP-ENG-102", "Turbocharger Bearing Assembly", "Container-Panamax", "SUP-B", "1850.00", "USD", "21", "1", "6"),
        ("SP-ENG-103", "Main Engine Cylinder Liner 800mm", "Bulk-Capesize", "SUP-A", "4200.00", "USD", "35", "1", "3"),
        ("SP-ENG-104", "Exhaust Valve Spindle Nimonic", "Tanker-VLCC", "SUP-B", "920.00", "USD", "10", "4", "16"),
        ("SP-ENG-105", "Piston Ring Set (Set of 4)", "Container-Panamax", "SUP-A", "380.00", "USD", "7", "2", "40"),
        ("SP-PMP-201", "Bilge Water Centrifugal Pump Impeller", "Bulk-Capesize", "SUP-A", "320.00", "USD", "7", "1", "12"),
        ("SP-PMP-202", "Heavy Fuel Oil Booster Pump Seal Kit", "Tanker-VLCC", "SUP-B", "190.00", "USD", "5", "3", "30"),
        ("SP-PMP-203", "Seawater Ballast Pump Mechanical Seal", "Container-Panamax", "SUP-A", "510.00", "USD", "12", "1", "8"),
        ("SP-VLV-301", "High Pressure Safety Relief Valve 50bar", "Tanker-VLCC", "SUP-B", "680.00", "USD", "10", "1", "15"),
        ("SP-VLV-302", "Quick Closing Fuel Shutoff Valve", "Bulk-Capesize", "SUP-A", "740.00", "USD", "15", "1", "9"),
        ("SP-ELE-401", "24V Emergency Backup Battery Bank", "All-Classes", "SUP-B", "890.00", "USD", "8", "1", "14"),
        ("SP-ELE-402", "Main Switchboard Circuit Breaker 630A", "Container-Panamax", "SUP-B", "2100.00", "USD", "28", "1", "4"),
        ("SP-NAV-501", "X-Band Radar Magnetron Tube", "All-Classes", "SUP-A", "1450.00", "USD", "14", "1", "7"),
        ("SP-AUX-601", "Auxiliary Boiler Burner Flame Detector", "Tanker-VLCC", "SUP-B", "310.00", "USD", "4", "2", "20"),
        ("SP-AUX-602", "Reverse Osmosis Fresh Water Membrane", "Bulk-Capesize", "SUP-A", "640.00", "USD", "10", "2", "18")
    ]
    # Expand to 150 diverse rows
    expanded_rows = []
    classes = ["Tanker-VLCC", "Container-Panamax", "Bulk-Capesize", "All-Classes"]
    suppliers = ["SUP-A", "SUP-B"]
    categories = [("ENG", "Engine"), ("PMP", "Pump"), ("VLV", "Valve"), ("ELE", "Electrical"), ("AUX", "Auxiliary"), ("FIL", "Filter")]

    for i in range(1, 151):
        cat_code, cat_name = categories[i % len(categories)]
        pno = f"SP-{cat_code}-{100 + i}"
        desc = f"{cat_name} Component Model Series-{100 + (i % 20)}"
        vclass = classes[i % len(classes)]
        sup = suppliers[i % len(suppliers)]
        price = f"{(120 + (i * 37) % 2500):.2f}"
        lead = str(3 + (i * 5) % 30)
        moq = str(1 + (i % 4))
        stock = str(2 + (i * 7) % 45)
        expanded_rows.append((pno, desc, vclass, sup, price, "USD", lead, moq, stock))

    csv_path = docs_dir / "spares_catalogue.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["part_no", "description", "vessel_class", "supplier_id", "unit_price", "currency", "lead_time_days", "min_order_qty", "in_stock"])
        writer.writerows(expanded_rows)

    # 3. Supplier Terms A PDF (Vessel Marine Supplies)
    terms_a_sections = [
        ("1. Commercial Payment Terms",
         "All purchase orders issued to Vessel Marine Supplies Ltd (SUP-A) are payable Net 30 days from the date of commercial invoice issuance. Interest of 1.5% per month applies to overdue balances."),
        ("2. Warranty Coverage",
         "Standard manufacturer warranty covers defects in material and workmanship for a period of 12 months from delivery or 2,000 running hours, whichever occurs first."),
        ("3. Restocking and Return Policy",
         "Authorized returns of unused standard stock parts in original packaging are subject to a 15% restocking fee. Custom fabricated parts are strictly non-returnable."),
        ("4. Minimum Order Threshold",
         "The minimum accepted purchase order value is $500 USD per order. Orders below this threshold incur an administrative handling fee of $75 USD."),
        ("5. Shipping Terms & Incoterms",
         "Shipments are delivered FOB Singapore Port warehouse for Asia-Pacific orders, or CIF Rotterdam for European discharge ports.")
    ]
    build_pdf(docs_dir / "supplier_terms_A.pdf", "Supplier Agreement: Vessel Marine Supplies Ltd (SUP-A)", terms_a_sections)

    # 4. Supplier Terms B PDF (Apex Engine Components)
    terms_b_sections = [
        ("1. Payment Terms & Early Settlement",
         "Standard payment terms for Apex Engine Components GmbH (SUP-B) are Net 15 days. A prompt settlement discount of 2% is deductible if full payment is received within 7 days of invoice date."),
        ("2. OEM Warranty Guarantee",
         "Apex guarantees genuine OEM parts for 24 months from installation, covering all critical engine and valve components."),
        ("3. Emergency Aircraft Dispatch Option",
         "For vessel-delayed emergency breakdown (AOG/Vessel Off-Hire), Apex provides 24-hour expedited air-freight dispatch at a flat emergency fee of $250 USD plus actual air courier freight charges."),
        ("4. Claims & Defect Notice Window",
         "Notice of any transit damage, shortage, or part defect must be formally submitted in writing within 5 business days of delivery at destination.")
    ]
    build_pdf(docs_dir / "supplier_terms_B.pdf", "Supplier Agreement: Apex Engine Components GmbH (SUP-B)", terms_b_sections)
    print("✓ Demo B (Ship Spares) documents generated.")


if __name__ == "__main__":
    generate_hr_policy_demo()
    generate_ship_spares_demo()
