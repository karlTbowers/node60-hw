---
id: DEC-031
title: PHY wake and link-status pins to the MCU, and the PHY interrupt on a wake-up ball
status: accepted
date: 2026-12-07
revision: B
page: subsystems/network
requirements: [REQ-NET-001, REQ-PWR-001]
parts: [LAN8670D0-E/LMXVAO, S32K344EHT1MMMST]
gates: [GATE-MCU-01, GATE-NET-01]
rejected:
  - option: Leave the pins strapped (WAKE_IN to VSS, WAKE_OUT and GPIO0 open)
    reason: "Correct by the data sheet, but it gives no view of the pins during bring-up and no way to use them later without a new board."
  - option: Test points and pull-downs only, no MCU links
    reason: "That would give the bring-up value alone. The user chose the MCU links as well, so firmware can read the link status and wake behaviour can be developed on this board."
  - option: Keep T1S_IRQ_L on ball R4
    reason: "R4 (PTE8) has no wake-up function, so the PHY interrupt could not wake the MCU from standby. P3 (PTA30) is next to it, has WKPU[37] and uses the same interrupt line, EIRQ 7."
  - option: 0 Ω on WAKE_IN, like the other two links
    reason: "The user's first choice. With 0 Ω nothing limits the current into U401's pad if the WAKE_IN node is driven high while 3V3_MAIN is off. 2.2 kΩ in the same footprint is just as removable and holds that current near 1.4 mA, inside NXP's 3 mA limit (user, 2026-12-07)."
  - option: Link status on ball F2 (PTE5)
    reason: "The first choice, and the gate was signed off with it. On the board F2 cannot be reached: T1S_TERM_END and T1S_TERM_DROP fill the channels on both sides of it, a via beside it does not fit, and vias on balls were ruled out (fix-up F11). H1 has the same interrupt line and a wake-up input (user, 2026-12-07)."
  - option: Link status on pin 11 (TXER/ACMA/LINK)
    reason: "Pin 11 stays tied to VSS, as the data sheet asks for an unused ACMA input. GPIO0 was unused."
---

## Context

Rev A strapped the PHY's wake pins as unused, since the node wakes from the T1S bus only ([DEC-007](../dec-007/)): WAKE_IN to VSS, WAKE_OUT and GPIO0 unconnected. On 2026-12-07 the user asked for these pins to reach the MCU, each through a 0 Ω resistor that can be removed if the connection causes trouble (the same day the user took 2.2 kΩ for the one on WAKE_IN, see Why), with a pull-down position to strap the pin as before and a test point. The user also wants the MCU to know whether the link is up, and wants the option of running with the MCU in standby while the PHY stays awake.

## Decision

**U501's WAKE_IN, WAKE_OUT and GPIO0 pins each go to a U401 ball through a removable link (0 Ω; 2.2 kΩ on WAKE_IN), with a 10 kΩ pull-down position and a test point on the PHY side. GPIO0 carries the link status. `T1S_IRQ_L` moves from ball R4 to P3, which has a wake-up input.**

| PHY pin | PHY-side net | Link | MCU-side net | U401 ball | Function | Pull-down | Test point |
|---|---|---|---|---|---|---|---|
| 32 WAKE_IN/WAKE_IO | `T1S_WAKE_IN` | R523 2.2 kΩ | `T1S_WAKE_IN_MCU` | R1 (PTB18) | GPIO output, initially low | R524 10 kΩ, fitted | TP508 |
| 17 WAKE_OUT | `T1S_WAKE_OUT` | R525 0 Ω | `T1S_WAKE_OUT_MCU` | R2 (PTB19) | GPIO input; WKPU[38] | R526 10 kΩ, fitted | TP509 |
| 9 GPIO0 (LINK) | `T1S_LINK` | R527 0 Ω | `T1S_LINK_MCU` | H1 (PTA25), first F2 | GPIO input; EIRQ[5], WKPU[34] | R528 10 kΩ, not fitted | TP510 |
| 22 IRQ_N | `T1S_IRQ_L` | | | P3 (PTA30), was R4 | EIRQ[7] as before; WKPU[37] | R508 pull-up, unchanged | TP502 |

To take a pin off the MCU, remove its link; the 10 kΩ then holds the pin low, which is how it was strapped before (WAKE_IN) or harmless (WAKE_OUT and GPIO0, which were open). R528 has to be fitted for that on GPIO0.

## Why

**Pull-downs.** The data sheet requires a pull-up or pull-down on WAKE_IN when it is used and a pull-down on WAKE_OUT when it is used (Table 3-7), so R524 and R526 are fitted. GPIO0 is a push-pull output that the PHY drives low when unused, so R528 is a position only.

**WAKE_IN is active-high with a pull-down only.** The pin is in the VDDAU domain, which stays powered while the node is parked and the MCU is off. A pull-up would have to go to VDDAU (Table 3-7) and would feed the unpowered MCU pad, the same fault [DEC-029](../dec-029/) avoided on the power-good lines. Firmware sets the wake polarity to active-high.

**2.2 kΩ on WAKE_IN.** The `T1S_WAKE_IN` node can be high while `3V3_MAIN` is off: when TP508 is touched to `VDDAU_AON` on a parked node, or if firmware puts pin 32 in WAKE_IO mode, where the PHY drives a wake pulse from VDDAU. The current then flows into U401's unpowered pad. NXP's absolute limit is 3 mA into a pad (S32K3xx data sheet Rev. 14, I_INJPAD_DC_ABS), and its note 6 warns that injected current can lift VDD_HV_A in standby. R523 at 2.2 kΩ holds it near 1.4 mA. Driven from the MCU, the PHY pin still sees 3.3 V × 10 / 12.2 = 2.7 V, against a 2.0 V input-high threshold (LAN8670 data sheet, Table 7-8). The other two lines are in the 3V3_MAIN domain at both ends and keep 0 Ω.

**Link status on GPIO0.** On the LAN8670 the link status can go to pin 9 (GPIO0) or pin 11 only (LSCTL register, LSPSEL field); revision D0 is required ([DEC-030](../dec-030/)). A multidrop segment has no real link, so the PHY builds a substitute indication whose rule is chosen in the same register (data sheet 4.21). With GPIO0 on the link status the pin cannot also be the transmit packet indication used for time synchronisation; RXPI on pin 12 stays unconnected.

**Ball choice.** All four balls were unconnected and are on the west side of U401, towards the PHY.

| Ball | Port | IBIS port | BSDL cell | Zephyr `nxp_s32k344_m7.dtsi` (main, read 2026-12-07) |
|---|---|---|---|---|
| P3 | PTA30 | PTA30 | GPIO_30 | `gpioa_h` pin 14: EIRQ 7, wake-up source 41 |
| H1 | PTA25 | PTA25 | GPIO_25 | `gpioa_h` pin 9: EIRQ 5, wake-up source 38 |
| R2 | PTB19 | PTB19 | GPIO_51 | `gpiob_h` pin 3: wake-up source 42, no EIRQ |
| R1 | PTB18 | PTB18 | GPIO_50 | plain GPIO |

Zephyr numbers the wake-up sources four higher than NXP's WKPU[n], so 41, 38 and 42 are WKPU[37], [34] and [38]. H1 is an input-only pad (it is also OSC32K_EXTAL), which suits a status input. The link status was first put on F2 (PTE5: EIRQ 5, WKPU[32]); the PCB work the same day showed that F2 cannot be reached, and the user moved it to H1 (`placement/2026-12-07-phy-wake-pins/REPORT.md`). EIRQ 5 is not used by any other interrupt line; the lines in use are 0, 1, 2, 4, 6, 7 and 23, and 5 is available for the link status if firmware wants an edge.

**Standby with the PHY awake.** With the PHY awake INH stays high and both bucks stay on, so the MCU keeps its supply and can enter its standby mode. The PHY interrupt (P3), the link status (H1) and WAKE_OUT (R2) are then all on wake-up inputs. None of the RMII receive balls has a wake-up function, so bus traffic itself cannot wake the MCU; a PHY event has to. NXP gives the S32K344's standby current on VDD_HV_A as 50 µA typical at 25 °C and 315 µA typical at 85 °C with all clocks off, with no current through V15 (S32K3xx data sheet Rev. 14, Table 15).

## Limits

- **Standby is an option kept open, not a designed mode.** DEC-004 chose the cold boot partly because Zephyr has no S32K3 standby support. Nothing here checks what standby needs of the 1.5 V supply, the reset supervisor or the watchdog, and no gate covers it.
- **The MCU's links to WAKE_IN and WAKE_OUT have no use in normal operation.** While the PHY sleeps, INH is low and the MCU has no power ([DEC-004](../dec-004/)), so it can neither drive WAKE_IN nor see WAKE_OUT. They can be exercised on the bench with INH held high at TP501, and they are there for firmware work and for a later power tree. WAKE_OUT is in the VDDP domain and pulses only once that supply is up.
- **Bus wake remains the only wake source** ([DEC-007](../dec-007/)). TP508 lets a parked node be woken on the bench by touching it to `VDDAU_AON`, if firmware enabled WAKE_IN as a wake source before sleeping.
- **WAKE_IO mode is not checked.** R523 keeps the pad current inside NXP's limit, but whether a wake pulse into the unpowered MCU disturbs its start-up was not looked at.
- **COL (pin 2) is tied to GND through R529, a 0 Ω link (user, 2026-12-07; on the board 2026-12-08).** The data sheet says COL should be tied to VSS in RMII mode, where it is unused and floating. TXD2 and TXD3 (pins 3, 4) are still unconnected: the data sheet says they are pulled down inside the chip in RMII mode, though Microchip's reference schematic grounds them. Not part of this decision.

## Consequences

- Nine parts are added on page 5: R523 (2.2 kΩ 0402, as R419), R525, R527 (0 Ω 0402, as R309), R524, R526, R528 (10 kΩ 0402, as R513; R528 not fitted) and the pad test points TP508 to TP510.
- The PCB was updated the same day (`placement/2026-12-07-phy-wake-pins/`): nine footprints, three lines of 31 to 42 mm from the parts to U401, and U401's north-west corner re-laid so that R1, R2 and P3 can be reached (`T1S_IRQ_L` hops 6.6 mm on the top layer to a via between the balls).
- GATE-MCU-01 was re-run for P3, F2, R2 and R1; R4 leaves the list. The IOMUX, IBIS, BSDL and Zephyr map checks passed on 2026-12-07 and the user signed the gate off the same day. H1 then took the place of F2: its checks passed too, and the user signed the gate off for H1 that day as well.
- Firmware: `T1S_WAKE_IN_MCU` is driven low from start-up; `T1S_LINK_MCU` is read as a GPIO once the PHY's link-status output is enabled on GPIO0; `T1S_WAKE_OUT_MCU` is an input.
