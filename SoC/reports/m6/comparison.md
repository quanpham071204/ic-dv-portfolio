# M6 post-route comparison

Regenerate: `python3 openlane/compare_reports.py > reports/m6/comparison.md`

| Metric / corner | m6-50mhz-01 | m6-50mhz-02 | m6-50mhz-03 |
|---|---:|---:|---:|
| command_exit_code | 127 | 2 | 2 |
| final_directory_present | True | False | False |
| clock_period_ns | 20 | 20 | 20 |
| signoff_metrics_clean | False | False | False |
| sta_fmax_estimate_mhz | 47.133856000507045 | 59.44427254581622 | 59.7385270538384 |
| cell_area_um2 | 63674.8 | 79177.2 | 79253.5 |
| core_area_um2 | 170974 | 204584 | 204584 |
| die_area_um2 | 184957 | 220533 | 220533 |
| cell_count_metric | 9376 | 11040 | 11154 |
| magic__drc_error__count | 0 | 0 | 0 |
| klayout__drc_error__count | 0 | 0 | 0 |
| design__lvs_error__count | 0 | 0 | 0 |
| route__drc_errors | 0 | 0 | 0 |
| antenna__violating__nets | 3 | 6 | 9 |
| antenna__violating__pins | 3 | 6 | 11 |
| timing__setup_vio__count | 24 | 0 | 0 |
| timing__hold_vio__count | 0 | 0 | 0 |
| design__max_cap_violation__count | 1 | 1 | 1 |
| design__max_slew_violation__count | 41 | 52 | 26 |

STA estimate is not a frequency sweep. Run-01 exit 127 is an inherited wrapper status; its container status is unknown.


## timing__setup__ws (ns)

| Metric / corner | m6-50mhz-01 | m6-50mhz-02 | m6-50mhz-03 |
|---|---:|---:|---:|
| nom_tt_025C_1v80 | 8.680654663009 | 8.38423576519182 | 8.408956435846482 |
| nom_ss_100C_1v60 | -0.9672352081929132 | 3.442280335984583 | 3.5213939427784378 |
| nom_ff_n40C_1v95 | 9.823882430042902 | 9.666907548062388 | 9.681555386974352 |
| min_tt_025C_1v80 | 8.766615237433967 | 8.474952535188796 | 8.501045441540706 |
| min_ss_100C_1v60 | -0.7121556879114139 | 3.6868180663045194 | 3.7606203659983533 |
| min_ff_n40C_1v95 | 9.879912279055898 | 9.728603087374887 | 9.744026306069179 |
| max_tt_025C_1v80 | 8.55111916590274 | 8.28980285658172 | 8.30884362608176 |
| max_ss_100C_1v60 | -1.2161720863500407 | 3.1775214470114403 | 3.2603840550208782 |
| max_ff_n40C_1v95 | 9.765454499228895 | 9.603941913573799 | 9.615758239603677 |

## timing__hold__ws (ns)

| Metric / corner | m6-50mhz-01 | m6-50mhz-02 | m6-50mhz-03 |
|---|---:|---:|---:|
| nom_tt_025C_1v80 | 0.3027042036042503 | 0.3250998451349859 | 0.3277230801717604 |
| nom_ss_100C_1v60 | 0.8430041348037276 | 0.868516616541946 | 0.8658756179362752 |
| nom_ff_n40C_1v95 | 0.11350054550809857 | 0.10969292451515726 | 0.10818152235783844 |
| min_tt_025C_1v80 | 0.2993728683023435 | 0.32125270020125013 | 0.32350356642503403 |
| min_ss_100C_1v60 | 0.8379661646201 | 0.8618555002504108 | 0.859692563692664 |
| min_ff_n40C_1v95 | 0.11135126469394092 | 0.10761641882232201 | 0.10612605539191484 |
| max_tt_025C_1v80 | 0.305263156726081 | 0.3285827258840401 | 0.33119485869025433 |
| max_ss_100C_1v60 | 0.8475633768055973 | 0.8762080198294719 | 0.873543040405791 |
| max_ff_n40C_1v95 | 0.11574497243815753 | 0.11188061904705336 | 0.11065515483781362 |

## timing__setup_vio__count

| Metric / corner | m6-50mhz-01 | m6-50mhz-02 | m6-50mhz-03 |
|---|---:|---:|---:|
| nom_tt_025C_1v80 | 0 | 0 | 0 |
| nom_ss_100C_1v60 | 8 | 0 | 0 |
| nom_ff_n40C_1v95 | 0 | 0 | 0 |
| min_tt_025C_1v80 | 0 | 0 | 0 |
| min_ss_100C_1v60 | 8 | 0 | 0 |
| min_ff_n40C_1v95 | 0 | 0 | 0 |
| max_tt_025C_1v80 | 0 | 0 | 0 |
| max_ss_100C_1v60 | 8 | 0 | 0 |
| max_ff_n40C_1v95 | 0 | 0 | 0 |

## design__max_slew_violation__count

| Metric / corner | m6-50mhz-01 | m6-50mhz-02 | m6-50mhz-03 |
|---|---:|---:|---:|
| nom_tt_025C_1v80 | 0 | 0 | 0 |
| nom_ss_100C_1v60 | 23 | 33 | 22 |
| nom_ff_n40C_1v95 | 0 | 0 | 0 |
| min_tt_025C_1v80 | 0 | 0 | 0 |
| min_ss_100C_1v60 | 23 | 16 | 14 |
| min_ff_n40C_1v95 | 0 | 0 | 0 |
| max_tt_025C_1v80 | 0 | 0 | 0 |
| max_ss_100C_1v60 | 41 | 52 | 26 |
| max_ff_n40C_1v95 | 0 | 0 | 0 |

## design__max_cap_violation__count

| Metric / corner | m6-50mhz-01 | m6-50mhz-02 | m6-50mhz-03 |
|---|---:|---:|---:|
| nom_tt_025C_1v80 | 0 | 1 | 1 |
| nom_ss_100C_1v60 | 0 | 1 | 1 |
| nom_ff_n40C_1v95 | 0 | 1 | 1 |
| min_tt_025C_1v80 | 0 | 0 | 0 |
| min_ss_100C_1v60 | 0 | 0 | 0 |
| min_ff_n40C_1v95 | 0 | 0 | 0 |
| max_tt_025C_1v80 | 1 | 1 | 1 |
| max_ss_100C_1v60 | 1 | 1 | 1 |
| max_ff_n40C_1v95 | 1 | 1 | 1 |
