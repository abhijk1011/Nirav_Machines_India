# Machine pages: review of text and specifications

This review covers all 127 machine pages on the new website.

## What was changed

1. **Text.** Every machine page has been rewritten in simple, correct English.
   - The new text is in `website/scripts/product-copy.md`.
   - Every number from the old page was kept.
   - Claims we cannot prove were left out ("world's first", "best quality", years in business).
2. **Specification tables.** The old tables were copied from supplier PDFs and many were broken. Typical problems:
   - values under the wrong heading
   - lost header rows
   - rows copied twice
   - mixed or wrong units
   - spelling mistakes such as "storke", "capicity" and "T-sult"

   `website/scripts/spec_fixes.py` repairs each table. `website/scripts/copyedit.py` then tidies spelling, units and formats across all tables. Examples of the format rules:
   - "12 mm", "1.5 kW" and "1440 rpm"
   - × for sizes, as in 400 × 500 mm
   - – for ranges, as in 30–1500
3. **Features on the page.** The first five key features appear next to the photo. Before, features 6 and later were never shown. 109 machines had more than five, so those extra features were hidden. They now appear under "More features" in the Overview.
4. **Page names.** Nine pages got clearer names and web addresses. The old addresses redirect to the new ones (301), so old links and Google results still work.

   | Old address | New address |
   |---|---|
   | /product/cg-100-grinding-machine-2/ | /product/cg-100-centerless-grinding-machine/ |
   | /product/cnc-milling-machine-xk6325-xk6325d-2/ | /product/cnc-milling-machine-xk6325-xk6325d/ |
   | /product/ghs4228-automatic-cnc-horizontal-band-sawing-machine-copy/ | /product/ghs4235-cnc-double-column-metal-cutting-band-saw/ |
   | /product/heavy-duty-bus-bar/ | /product/heavy-duty-busbar-machine/ |
   | /product/heavy-duty-bus-bar-copy/ | /product/portable-busbar-machine/ |
   | /product/motorized-twin-decoiler-re-coiler/ | /product/motorised-twin-decoiler-recoiler/ |
   | /product/pedal-operated-spot-machine/ | /product/pedal-operated-spot-welding-machine/ |
   | /product/engine-lathe-machine-copy/ | /product/universal-mechanical-precision-lathe-cq6230a/ |
   | /product/wire-butt-machine/ | /product/micro-wire-butt-welding-machine/ |

5. **Home page carousel** (`website/src/data/site.js`):
   - The laser line said "1 – 3 kW". The laser page says 500 W to 3 kW, so the line now says that.
   - The screw compressor line said "60–72 dB". It now says "about 60–70 dB", which matches the page.
   - The screw compressor line also said "built for continuous duty". The machine page does not say this, so it was removed.
6. **Category descriptions** (`website/scripts/build_data.py`):
   - Hard words were replaced with simpler ones.
   - Three descriptions did not match the machines listed under them:
     - **Decoilers:** said "single and twin". Only a twin decoiler is listed.
     - **Knee milling:** said "vertical" only. The X6132 listed there is a universal machine.
     - **Imported radial drills:** said "hydraulic" only. The ZQ3040 listed there is not hydraulic.

## Please check these with the supplier

Each item below is a value that looked wrong but could not be proven from the page itself.

- **"Fixed"** means the reason was clear and the value was changed.
- **"Check"** means it was left as it was, or a best guess was made. Please confirm or correct it.

To change a value:
1. Edit the machine's function in `website/scripts/spec_fixes.py`, or its text in `product-copy.md`.
2. Run `python3 website/scripts/build_data.py`.

### Sheet metal

- **2-in-1 Uncoiler Leveller.** Check: this page and the 2-in-1 Straightener Feeder page disagree.
  - Coil OD: 1200 here, 1400 there.
  - Coil weight: 3000 here, 2000 there.
  - Thickness range also differs.
  - This page gives no speed.
- **CNC Press Brake.** Fixed: speeds were labelled mm/min. They are now mm/s, because values like 200 (approach) and 8 (bending) only make sense per second. Check.
- **Double Body Fly Press.** Check: flywheel diameters are missing for D6, D10 and D12 (shown as "–").
- **Hydraulic CNC Guillotine Shearing Machine.** Check:
  - The 8 × 2500 model had the wrong thickness. It was set to 8 mm from the model name.
  - A repeated 10 × 2500 / 3050 row was removed.
  - The 6 × 6000 weight of 1400 kg looks too low.
- **Hydraulic Press – C Type.** Check: the light curtain is listed as both a standard feature and an optional accessory.
- **Hydraulic Profile Bending Machine.** Check: the models were unnamed on the old page. They are shown as WYQ24-xx, taken from the drawing labels.
- **Hydraulic Pyramid 3 Roller / Mechanical Three Roller.** Check: W11-40X3000 bottom roller distance of 350 mm.
- **Hydraulic Shearing Machine – JHVR.** Check: the JHVR-19 4000 mm row had values shifted one column. They were moved back.
- **Hydraulic Swing Beam Shearing Machine.**
  - Fixed: rows were duplicated, and the 20 mm rows had lost their lengths. Lengths were set from the row labels.
  - Check: the overall dimensions were scrambled on the old page.
  - Check: the copy mentions both a servo back gauge and a Delta back gauge.
  - The EN 12622 and CE claims were removed. Add them back if you have the certificates.
- **Indian Hydraulic Press Brake – JHPB.** Check:
  - The ram speed sub-labels (approach, pressing, return) were rebuilt.
  - JHPB-19 pack length 1350.
  - JHPB-25 width 200.
  - JHPB-21 "1225 × 12".
  - JHPB-30 was listed twice (one copy removed).
  - "12030" was read as 2030.
- **Heavy Duty Swing Shear Cut-to-Length Line.** Check: DSL32-300 coil weight of 500 kg.
- **Motorised Twin Decoiler / Recoiler.** No open questions.
- **NCF Servo Roll Feeder.** Check: some labels had moved one row. They were put back by matching units.
- **Nirav C Type / Pillar Type / Ungeared Power Press.** Check:
  - The three pages share one table.
  - The rows marked "A" and "P" were read as standard and pillar-type versions.
  - The "P" weights should be confirmed.
  - A "motor stand" row was removed from the pillar page.
  - 3′ / 34′ / 44′ were read as inches (3″, 34″, 44″).
  - The Ungeared press page listed a standard accessory that belongs to another machine. It was removed.
- **Pedal Shearing Machine.**
  - Fixed: the 40″ model's bed length said 1181 mm (44″). 44″ is 1118 mm, so two digits had been swapped.
  - Check: a second table and a V-notch row seemed to belong to the V Notching machine, so they were removed.
- **V Notching Pedal Shearing Machine.**
  - Check: "Size of machine 6″ × 6″ × 9.5″" (kept as it was).
  - Check: a standard accessory copied from another page was removed.
- **Pneumatic Cross Shaft Power Press.** Check: the meaning of the SG, HG and NG types. The page does not say.
- **Portable Busbar Machine.** Check: "Input voltage / control voltage: 220 V / 380 V" looks the wrong way round. Input is usually 380 V.
- **Single Body Fly Press.** Check:
  - BFP-4 stroke (133 mm) is less than BFP-3 (152 mm).
  - BFP-5 base to guide (127 mm) is less than BFP-4 (184 mm).
- **Booster Air Compressor / Reciprocating Air Compressor.** Check: the same model codes appear on rows with different HP (for example PC-23-234, PC-23-2545, PC-23-7112 and PC-23-1512).
- **Pipe benders.**
  - Fixed: "FUZY" was read as Fuji.
  - Check: on the Manual Pipe Bending page, the ejector claim was removed because no spec supports it.
- **RFS High Speed Roller Feeder.** The A–H dimension columns were removed, because the drawing they refer to is not on the site. A note now says "Ask us for the dimension drawing". The unit "($)" was read as ton.
- **Electric / Hydraulic Section Pipe Roll Bending.** Check: capacity charts with no labels were removed.

### Machining

- **Bench Lathe CQ6230D.** Check: one column says 9 speeds and another says variable speed. The leadscrew and feed labels were swapped back.
- **Bench Lathe C0632E / Metal Bench Lathe.** Check: inch conversions such as 1.392.
- **BS-1018 Band Saw.** Check: BS-1018R weighs less than BS-1018.
- **CNC Lathe CK6130S / 36S / 40S.** Check: blank cells for CK6136S and CK6140S; spindle taper "40°".
- **GHS4228 / GHS4235 Band Saws.** Fixed: speed units set to m/min.
- **Hydraulic Control Hacksaw.** Check:
  - "5-1/2″".
  - "24″ length 5′-6″".
  - "qtl × 100" was read as kg.
- **Horizontal Band Saw – SH Series.** Check: overall size is given in metres.
- **KGS Hydraulic Surface Grinder.** Check: some wheel and spindle values on KGS1024SD look odd.
- **KGS620AHR / AHD.** The page has no specification table. Please send the data.
- **Surface Grinder KGS1224 / KGS1024.**
  - Fixed: a row had swallowed the rows after it.
  - Check: KGS1024 uses a 200 × 25 × 32 (or 31.75) mm wheel at 2850 rpm, unusual next to the KGS1224.
- **Surface Grinder KGS1640 / KGS1632.** Check: vertical handwheel is 0.001 mm per graduation on KGS1640 but 0.01 mm on KGS1632.
- **Lathe Machine GH1440K.** Check: inch feed conversions.
- **Lathe Machine C0636A / C0636D Metal Bench Lathe.** Check: both show 95 mm, but with different inch values (3-5/8″ on one, 3-9/16″ on the other). Neither matches: 95 mm is 3-3/4″. Is the mm or the inch value right?
- **Light Duty SKL Lathe.** Fixed: SKL-1 distance between centres said 29″ (705 mm). 29″ is 737 mm. The models go up in 9″ (229 mm) steps (737, 965, 1194 mm), so 705 was a typing error.
- **Metal Turning Machine.** Check:
  - Inch feeds were dropped (they did not match the mm values).
  - The number of weights does not match the number of models.
  - Is the model CQ6280 or CS6280?
- **Universal Lathe Machine (GH-1640 to GH-1860).**
  - Fixed: values in the capacity block sat one row too high. Swing over bed is now 400 / 460 mm. Swing over cross slide is now 222 / 285 mm. Swing in gap is now 651 / 696 mm.
  - Check: the leftover 320 mm is shown as "Length of gap". Please confirm.
  - Check: weights "2200 / 2600 kg". Is that per model (1000 / 1500 mm centres), or net / gross?
  - A CE claim was removed.
- **Universal Mechanical Precision Lathe CQ6230A.** Check: "65–1810 (1400) rpm". What is 1400? The word "Localizer" on the old page was also unclear.
- **Radial Drill ZQ3040X10/1.** Fixed: Z3032X8/1 and Z3040X8/1 shared one capacity cell (32 mm). Z3040 is now 40 mm, from its model name. Check.
- **Radial Drilling Machine (25/650, 40/900).** Check: what "Width of cast side 15" means.
- **Pillar Drilling Machine.** Check: 25/250 HD capacity.
- **Pitch Control Tapping – DM Series.** Check: DM-13TD-F has a second speed range. It is shown as "355, 630, 1120, 2000 or 1250, 3000, 4500, 8000".
- **PR Servo Electric Tapping – T2.** Check: the 600 W and 1200 W tables use the same model codes (PR-E201S to PR-E701S).
- **SGI 1500 mm Cylindrical Grinder.** Check:
  - "Wheel with hand wheel 250 mm" is shown as "Travel with handwheel".
  - Table swivel "6 + 3" has no unit.
  - The text mentions "2 microns". Please confirm.
- **Vertical Knee-Type Milling X5032 / X5040.**
  - Check: X5032B and X5032BH vertical travel was blank. It was filled with the X5032 and X5032H values, since these are the same machines with a longer table.
  - Check: the title names X5040, but the page has no X5040 data.
- **Vertical Milling Machine.** Check: the old page called cross travel "Z", vertical "Y" and longitudinal "X". The letters were removed from the travel rows.
- **WM250V Lathe.** Check: WM250V cross feed is 0.03–0.075 mm/rev, much narrower than the other two models.
- **Olympic Slotting Machine.** Check: the A, B and C drawing dimensions were dropped (no drawing on the site).
- **Shimoga Lathe / others.** No open questions.

### Laser

- **Laser Marking Machine.** Check: the old text listed "garments" as a material.

### Welding

- **Pedal Operated / Pneumatic Spot Welding.** Fixed: the SP-40 and SP-50 kVA ratings were wrong. They were set to 40 and 50 from the model names.
- **Projection Welding.** Fixed: the inch values for the air cylinders were repeated from the column next to them. They were recalculated from mm: 100 mm = 3.94″, 150 mm = 5.91″ (5-29/32″).
- **Micro Wire Butt Welding.** Fixed: three rows were labelled "solid flat". Their areas match round wire of the sizes above (0.3 mm wire = 0.07 mm²), so they are now labelled as wire.
- **Bandsaw Butt Welding.** Check: FBW-2754PN inch thickness (0.0354″–0.0630″).
