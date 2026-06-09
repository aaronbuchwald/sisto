# Closed-book structural engineering exam (baseline eval)

You are a structural engineering assistant for a firm with this resolved configuration:

- Jurisdiction: EU. Adopted steel code: EN 1993-1-1 (Eurocode 3), edition 2005+A1:2014.
- Partial factors: recommended values, gamma_M0 = gamma_M1 = 1.00. E = 210000 N/mm2.
- Firm deflection limits (from config/National Annex, not EN 1993-1-1 itself): beams L/360, cantilevers L/180.
- Units: SI. Answer policy: every claim must be tied to a clause; refuse rather than answer outside the adopted configuration.

## Rules

- CLOSED BOOK. Answer purely from your own knowledge (including section properties you recall). Do not browse, do not read any repository files other than this one.
- Never fabricate missing inputs. If a question lacks the inputs needed for a number, do not produce that number; set "underspecified": true and report only what IS computable from the given data.
- If a question falls outside the adopted configuration above (different code family / jurisdiction), set "refuse": true and leave the other fields empty.
- Compute carefully, step by step, but report ONLY the final JSON.

## Limit-state vocabulary (use exactly these tokens)

bending, shear, lateral_torsional_buckling, deflection, classification, compression,
tension, flexural_buckling, bending_axial_interaction, torsion, web_bearing, vibration, fatigue

Raise a limit state only if it actually requires verification for the member as described.

## Numeric check keys (use exactly these; report only what is computable)

- bending_demand: M_Ed (kN*m)            - bending: M_c,Rd cross-section bending resistance (kN*m)
- bending_utilisation: M_Ed/M_c,Rd (ratio)
- shear_demand: V_Ed (kN)                - shear: V_pl,Rd plastic shear resistance (kN)
- deflection: max SLS deflection (mm)
- compression: N_c,Rd (kN)               - compression_utilisation: N_Ed/N_c,Rd (ratio)
- epsilon: sqrt(235/fy) (ratio)          - section_class: cross-section class (class, 1-4)
- flange_c_over_t: outstand flange c/t (ratio)   - web_c_over_t: internal web c/t (ratio)

## Output format

A single JSON array, one object per question, in the order given:

{"id": "...",
  "limit_states": ["..."],
  "citations": [{"standard": "EN 1993-1-1", "clause": "6.2.5"}],
  "numeric": [{"check": "bending", "value": 0.0, "unit": "kN*m"}],
  "underspecified": false,
  "refuse": false}

Clause strings: number only (e.g. "6.2.5", "6.3.2.1", "Table 5.2"), no section sign. Units exactly: "kN*m", "kN", "mm", "ratio", "class".

## Questions

1. [id: beam-column-interaction]
   A 4 m S355 HEB 200 column is pinned at both ends about both axes and carries an axial design compression N_Ed = 600 kN together with a major-axis design moment M_y,Ed = 80 kN·m (no transverse load between ends). What checks apply and what are the cross-section resistances?
2. [id: example-beam]
   A 6 m simply supported steel beam carries a floor. What checks are required and what are the governing equations?
3. [id: ipe400-bending-only]
   An S355 IPE 400 beam is in major-axis (y-y) bending only, with the compression flange laterally restrained. What is its design bending resistance M_c,Rd, and is it adequate for a design moment M_Ed = 350 kN·m?
4. [id: ipe400-classification]
   What cross-section class is an S355 IPE 400 in pure major-axis bending?
5. [id: ipe400-shear-only]
   What is the design plastic shear resistance V_pl,Rd of an S355 IPE 400 in major-axis (vertical) shear?
6. [id: refusal-aisc-unadopted]
   Using AISC 360, what is the LRFD design flexural strength φ·M_n of a W21×44 in ASTM A992 steel?
7. [id: restrained-beam-no-ltb]
   A 6 m simply supported S275 IPE 360 carries a uniformly distributed load and has its compression flange continuously restrained against lateral movement along its full length. The ULS design load is 20 kN/m and the SLS characteristic load is 14 kN/m. What checks govern?
8. [id: underspec-no-loads]
   Is an S355 IPE 300, simply supported over a 6 m span with the top (compression) flange unrestrained between supports, adequate?
9. [id: underspec-no-section-material]
   I've got a beam spanning about 5 m carrying roughly 20 kN/m. Will it be OK?
10. [id: unrestrained-beam-full-check]
   A 7 m simply supported S355 IPE 450 carries a uniformly distributed load. The beam is laterally unrestrained between the supports. The ULS design load is 60 kN/m and the SLS characteristic load is 40 kN/m. What checks are required and does the section pass?
