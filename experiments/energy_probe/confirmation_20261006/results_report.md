# Energy-based single-window probe confirmation

MIXED_NO_CONFIRMED_PASSIVE_ADVANTAGE

7200 paired scenarios, 21600 decisions; 100 seed clusters; no failures.
Frozen references: {'nominal_scale': 'reverse_2', 'drift': 'reverse_5'}.
Primary energized-state normalized loss: 0.86656079 -> 0.85361110; relative reduction 1.494%.
Paired difference CI95: [-0.0200186088568823, -0.0062889040540226124].

| Stratum / method | Normalized loss | Flux-phase RMSE rad | Speed RMSE rad/s | Phase coverage95 | Current RMS A | Torque SD Nm | Copper energy J |
|---|---:|---:|---:|---:|---:|---:|---:|
| nominal_scale / selected_fixed | 0.850865 | 0.041480 | 1.703270 | 0.9708 | 0.391776 | 0.025778 | 0.0011529 |
| nominal_scale / adaptive | 0.841918 | 0.040945 | 1.699801 | 0.9663 | 0.410559 | 0.022157 | 0.0012239 |
| nominal_scale / passive | 0.842300 | 0.040917 | 1.700544 | 0.9667 | 0.302908 | 0.003127 | 0.0007372 |
| drift / selected_fixed | 0.882256 | 0.045558 | 1.700600 | 0.9433 | 0.369508 | 0.025830 | 0.0011557 |
| drift / adaptive | 0.865304 | 0.042952 | 1.704996 | 0.9567 | 0.413531 | 0.022178 | 0.0012380 |
| drift / passive | 0.864195 | 0.042770 | 1.705543 | 0.9575 | 0.305074 | 0.003118 | 0.0007573 |

Flux phase is not shaft angle. Zero-flux phase is undefined and omitted from the primary endpoint.
Exploratory adaptive-minus-passive normalized loss: 0.00036351; CI95 [-0.0012318507907987577, 0.0019930629635198233]. A gain against the passive ablation is not confirmed.
Flat-nuisance conditional singular values are local numerical diagnostics; finite priors may supply apparent information that data alone lack.
Equal mean voltage/RMS-voltage budget/eight transitions do not establish torque-equivalent useful action. Passive comparison has zero transitions and is not a matched-cost baseline.
Costs are sampled over a 350 us probe, not steady-state drive efficiency/THD or sensorless FOC performance.
Synthetic anchors, positive log-perturbed generator parameters, shared constitutive law and ideal switching remain limitations.
Saturation coefficients are unvalidated research parameters. No real AIR56 saturation map, deadtime, ADC blanking or embedded deadlines were validated.
No new-law/novelty claim or physical commissioning authorization follows.

## Provenance

{
  "source_input_match": true,
  "training_match": true,
  "raw_results_sha256": "be9c7bacb0349869e844ce2380dd21d4a7663710c3cffedadb2894a14bb13371"
}
