# NNA formal checks

Run from `formal/` with SymbiYosys, Yosys, Boolector and yosys-smtbmc:

```sh
sby -f nna_safety.sby regs
sby -f nna_safety.sby system
sby -f nna_safety.sby progress
sby -f nna_cover.sby
sby -f nna_run.sby
```

## Tasks and contracts

- `regs`: independent register proof, depth 3; busy/APB are unrestricted.
  Its only engine assumption is `finish => busy`.
- `system`: original integrated safety plus range/order assertions, depth 3.
  Memory may stall forever; soft reset is allowed.
- `progress`: integrated safety plus LP1/LP2 and LPH01-LPH14, depth 11.
  Only this prove task enables bounded memory and excludes soft reset.
  No MAX_HW/MAX_CH restrictions apply: all legal configurations are covered.
- `cover`: original illegal-start and legal one-byte-completion witnesses.
- `run`: original P1 monitor, BMC depth 80, dimensions/channels <= 2,
  MEM_BOUND=0, MAX_BUSY=46. This is a bounded cross-check, not the proof.

Engine starts assume legal dimensions and idle state; RH2/RH4 independently
discharge this contract in `regs`. Configuration is frozen after busy samples;
RH1 and the register model check the idle-only configuration-write guarantee.
The configuration history is 165 bits, including every source-address bit.

ER0 preserves legality; ER1/ER2 bound output dimensions and outer indices.
ER3 bounds inner indices outside S_BIAS; E4 retains the non-pooling sub bound.
S_BIAS holds stale inner indices until its response, including on legal
restarts with smaller dimensions. Unqualified inner ranges there are false.
EO1-EO4 check inner/outer strict advances and BIAS/POST phase transitions.

The formal-only engine parameters are f_LOCAL_PROGRESS=0 and f_MEM_BOUND=2.
The progress task overrides them to 1 and 2; bounds must be nonnegative.
To change its memory bound, edit that task's chparam and choose depth near
2*f_MEM_BOUND+7. The run task uses the separate harness MEM_BOUND parameter.
Wait/stall counters saturate beyond their asserted bounds instead of wrapping.
LPH helpers relate event-gap history to state, cache hits and request age.
LP2 bounds preceding non-event busy samples below L=2*f_MEM_BOUND+5.

## Termination argument

1. Legal frozen dimensions give finite positive output and inner loop bounds.
2. EO1 advances (kh,kw,ci), or ends that finite MAC loop at POST.
3. EO4 advances sub and restarts MAC, or proceeds to WRITE after the last sub.
4. EO2 advances (ph,pw,co), or returns to IDLE after the last output.
5. EO3 inserts exactly one BIAS completion before each output's MAC work.
6. Hence E=Hout*Wout*Cout*(2+(pool?4:1)*(Kh*Kw*Cin+1)) events suffice.
7. LP2 puts the first/each next event within L busy cycles; termination <= L*E.
