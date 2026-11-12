# Third-party RTL

| File | Source | Commit | License | SHA-256 |
|---|---|---|---|---|
| `picorv32.v` | https://github.com/YosysHQ/picorv32 (file `picorv32.v`) | `ef203c2b0a3fb793280f5114941416c425c5b461` (2026-09-07) | ISC (license text is the header of the file) | `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622` |

The file is an unmodified copy. Check with `sha256sum rtl/third_party/picorv32.v`.
Only the module `picorv32` (native memory interface) is instantiated, from
`rtl/soc/soc_top.sv`. Its own lint warnings are waived in
`rtl/soc/soc_lint.vlt`; the file itself is never edited.
