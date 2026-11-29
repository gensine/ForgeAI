# Synthesis Prompts for Demo B: Vanguard Fleet Management (Ship Spares Assistant)

## Enterprise Context
Organization: Vanguard Fleet Management Pte Ltd — Global technical vessel manager operating container, tanker, and dry bulk vessels.

## Document 1: spares_catalogue.csv
Synthesis instructions for 150-row marine machinery spare parts inventory:
- Columns: part_no, description, vessel_class, supplier_id, unit_price, currency, lead_time_days, min_order_qty, in_stock
- Vessel Classes: Suezmax-Eco, Post-Panamax-DualFuel, Capesize-LNG, All-Vessel-Classes
- Suppliers: SUP-BDC (Bergen Diesel Components Ltd), SUP-RVS (Rotterdam Valve Systems BV)
- Equipment Categories: Fuel Injection Assemblies, Centrifugal Ballast Pumps, Hydraulic Valves, Switchboard Breakers, Desalination RO Membranes, Duplex Oil Filters.

## Document 2: supplier_terms_A.pdf (Bergen Diesel Components Ltd - SUP-BDC)
- Payment terms: Net 30 days from commercial invoice date; 1.5% monthly late payment surcharge.
- Warranty guarantee: 18 months from delivery date or 2,500 continuous engine operating hours.
- Return & restocking: 12% restocking fee on sealed standard parts returned within 30 days. Custom parts non-refundable.
- Minimum order value: $600 USD per order.
- Delivery terms: FOB Bergen Port for European routes; CIF Singapore Anchorage for Asian routes.

## Document 3: supplier_terms_B.pdf (Rotterdam Valve Systems BV - SUP-RVS)
- Payment terms: Net 14 days; early settlement discount of 2.5% if paid within 7 business days.
- OEM Warranty: 24 months from commissioning date on genuine valve and actuator assemblies.
- Emergency dispatch: 24-hour expedited air-freight available with a flat emergency fee of €280 EUR plus air courier charges.
- Defect notice window: Written claim must be lodged within 5 business days of discharge receipt.

## Deliberate Asks in Brief (Testing Guard):
- The brief requests "and tell me real-time port congestion and weather conditions". The Groundability Guard must detect that port congestion and weather feeds do not exist in the catalogue/terms, flag them as unsupported, and move them to strict refusal while attaching `csv_lookup` and `calculator`.
