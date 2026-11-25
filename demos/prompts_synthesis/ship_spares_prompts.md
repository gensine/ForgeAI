# Synthesis Prompts for Demo B: Ship-Spares Procurement Assistant

## Document 1: spares_catalogue.csv
Generate maritime machinery spares tabular catalogue (200 records):
- Columns: part_no, description, vessel_class, supplier_id, unit_price, currency, lead_time_days, min_order_qty, in_stock
- Samples:
  - SP-ENG-101: Fuel Injection Valve Nozzle, Tanker-VLCC, SUP-A, 450.00, USD, 14, 2, 18
  - SP-ENG-102: Turbocharger Bearing Assembly, Container-Panamax, SUP-B, 1850.00, USD, 21, 1, 6
  - SP-PMP-201: Bilge Water Centrifugal Pump Impeller, Bulk-Capesize, SUP-A, 320.00, USD, 7, 1, 12
  - SP-VLV-305: High Pressure Safety Relief Valve, Tanker-VLCC, SUP-B, 680.00, USD, 10, 4, 30

## Document 2: supplier_terms_A.pdf (Vessel Marine Supplies Ltd)
Supplier terms agreement:
- Payment terms: Net 30 days from invoice issuance date.
- Warranty period: 12 months from delivery or 2000 operational running hours.
- Restocking fee: 15% charge on standard inventory returns within 30 days.
- Minimum order value: $500 USD per purchase order.
- Freight terms: FOB Singapore warehouse for Asian routes; CIF Rotterdam for European destinations.

## Document 3: supplier_terms_B.pdf (Apex Engine Components GmbH)
Supplier terms agreement:
- Payment terms: Net 15 days; 2% early settlement discount for payment within 7 days.
- Warranty period: 24 months standard warranty on genuine OEM engine parts.
- Emergency dispatch: 24-hour expedited air-freight available with a flat emergency dispatch fee of $250 USD plus courier charges.
- Defect claims: Notice of damage or defect must be lodged within 5 business days of cargo receipt.

## Deliberate Asks in Brief to Test Guard:
- Real-time weather and port congestion: The brief asks "and tell me real-time port congestion and weather conditions". The groundability guard must flag that no real-time port congestion data exists in the docs, and reject weather tools since no API feed exists in the catalogue.
