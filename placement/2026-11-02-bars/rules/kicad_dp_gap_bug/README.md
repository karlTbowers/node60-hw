# KiCad's differential-pair gap check and rules limited to an area

A record of a KiCad behaviour found on 2026-12-08 (10.0.7 and 10.0.8; the same code is in the 10.0 branch and in
master), with a three-segment reproduction: `make.py` writes the boards `a/` and `b/`. It is why
`node60.kicad_dru` has "T1S pairs coupled" as two rules. **Not reported to KiCad: the user decided against
filing (2026-12-08).** No matching issue was found on KiCad's tracker that day. The text below was written as a
report and is kept as the description.

# Description

A custom rule that limits `diff_pair_gap` to a rule area is applied, or not applied at all, depending on which track segment of the differential pair DRC happens to visit first. When the first segment lies outside the area, a gap violation inside the area is not reported, and nothing tells the user that the rule was skipped.

The rule in the attached boards:

```
(rule "coupled gap"
	(condition "A.inDiffPair('DP') && A.intersectsArea('COUPLED')")
	(constraint diff_pair_gap (min 0.14mm) (opt 0.15mm) (max 0.16mm)))
```

Both boards hold the same copper:

- a 10 mm coupled stretch of `DP_P` / `DP_N` at a 0.30 mm gap inside the rule area `COUPLED`, which the rule should flag;
- one more `DP_P` segment far outside the area.

The only difference is the layers. In `a` the coupled stretch is on F.Cu and the extra segment on B.Cu; in `b` they are swapped. Tracks are saved sorted by net and layer, so in `a` the first `DP_P` segment is the one inside the area and in `b` it is the one outside.

Result:

- `a`: `Differential pair gap out of range (coupled gap maximum gap 0.1600 mm; actual 0.3000 mm)`, as expected.
- `b`: no differential-pair violation at all.

Expected: both boards report the gap violation.

The same rule with `track_width` in place of `diff_pair_gap` is applied to exactly the segments inside the area, so `intersectsArea` itself works; the difference is in the differential-pair test.

## Likely cause

From reading `pcbnew/drc/drc_test_provider_diff_pair_coupling.cpp` (10.0 branch and master, both the same here): matches are collected in a `std::map<DIFF_PAIR_KEY, DIFF_PAIR_ITEMS>`, and `DIFF_PAIR_KEY::operator<` ends with

```cpp
else if( gapRuleName.IsEmpty() )
    return gapRuleName < b.gapRuleName;
else
    return uncoupledRuleName < b.uncoupledRuleName;
```

so two keys with the same nets and different, non-empty `gapRuleName` compare equal whenever their `uncoupledRuleName` is the same (for example both empty). Segments that resolve to different gap rules, here the custom rule inside the area and the net class's gap outside it, therefore land in one map entry. The entry keeps the key of the first item inserted, and its `gapConstraint` is then used for every coupled pair in the group. Pairs are asked again one by one ("re-query for a constraint given the actual items, because there may be a location-based rule in play") only after they have failed the group's constraint, so when the group's constraint is the looser one, nothing is ever re-queried and nothing is reported.

Two further things in the same comparison, from reading the code only (not reproduced here):

- with an empty `gapRuleName` the uncoupled rule name is never compared, so pairs with different `diff_pair_uncoupled` rules and no gap rule can merge in the same way;
- with one key's `gapRuleName` empty and the other's not, `a < b` and `b < a` can both be true, which is not a strict weak ordering for `std::map`.

# Steps to reproduce

1. With KiCad's Python, `make.py .` in this folder writes `a/dp.kicad_pcb` and `b/dp.kicad_pcb`, each with its `dp.kicad_dru` (the boards are not in git: this run folder ignores board files; `a/drc.rpt` and `b/drc.rpt` are the reports from 10.0.8).
2. Run DRC on each board, in the PCB editor or with `kicad-cli pcb drc --severity-all dp.kicad_pcb`.
3. Compare: `a` reports "Differential pair gap out of range"; `b` reports no differential-pair violation.

A workaround that works here: give every segment of the pair the strict gap rule with no area condition, and add a second, later rule that relaxes the gap when either segment is outside the area and that names `B` in its condition, so that it only matches in the per-pair re-query.

# KiCad Version

```
Application: kicad-cli arm64 on arm64

Version: 10.0.8, release build

Libraries:
	wxWidgets 3.2.8
	FreeType 2.14.3
	HarfBuzz 14.1.0
	FontConfig 2.17.1
	libcurl/8.7.1 (SecureTransport) LibreSSL/3.3.6 zlib/1.2.12 nghttp2/1.68.0

Platform: macOS Version 26.3 (Build 25D125), 64 bit, Little endian, wxBase

Build Info:
	Date: Oct 29 2026 12:31:04
	wxWidgets: 3.2.8 (wchar_t,wx containers)
	Boost: 1.90.0
	OCC: 7.9.3
	Curl: 8.7.1
	ngspice: 45.2
	Compiler: Clang 16.0.0 with C++ ABI 1002
	KICAD_IPC_API=ON
	KICAD_USE_PCH=OFF
```

Also seen on 10.0.7 (same result on both boards).
