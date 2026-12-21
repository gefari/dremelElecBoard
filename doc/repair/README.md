# Repair notes: Dremel runs only at full speed

> **Mains safety.** The control board is not isolated from the mains: every node on it, including
> the IC ground and the speed-pot terminals, can sit at mains voltage relative to earth. Make all
> connections with the tool **unplugged**. For any powered test, feed the tool through an
> isolation transformer or a dim-bulb tester (60–100 W incandescent lamp in series), measure
> from IC1 pin 4 (GND), and never connect an earthed scope ground clip.

## The tool and the fault

- **Tool:** Dremel 4000-class rotary tool, 230 V, brushed universal (series) motor, TRIAC
  phase-angle speed control.
- **Symptom:** the motor runs only at full speed; the speed dial has no effect.

The reverse-engineered schematic is in [`../../schematics/`](../../schematics/), the board photos
in [`../imgs/`](../imgs/) and the datasheets in [`../datasheet/`](../datasheet/).
[`block-schematic.html`](block-schematic.html) is the interactive block-level schematic with the
troubleshooting tables; download it and open it in a browser.

## The board

| Ref | Part / marking | Role |
|---|---|---|
| IC1 | WL2008B 6B0700 (U2008B type) | Phase-control IC: mains sync on pin 7, current sense on pin 1, power set by pin 3, gate pulses on pin 8 |
| IC2 | ST 062I MZ742 (TL062) | Dual op-amp; most likely the speed loop that compares the dial with the motor feedback and drives IC1 pin 3 |
| V1 | ST T435-600 (DPAK) | TRIAC switching the motor: 4 A, 600 V, snubberless |
| R1 | R020 | 0.020 Ω current-sense shunt |
| R35, R11 | 203 (2512) | 20 kΩ mains dropper for the IC supply |
| R15 | 39R2 | 39.2 Ω TRIAC gate resistor |
| R7 | 30E | 2 MΩ, probably part of the high-voltage feedback divider |
| R9 | 2003 | 200 kΩ |
| R6 | 1242 | 12.4 kΩ |
| Speed pot | Piher 10 kΩ (already replaced) | Speed set point, via a 4-wire ribbon |

**IC1 pin 3 sets the power**, measured from pin 4 (GND): about −9 V gives minimum power, about
−1 to −2 V gives full power. If pin 3 sits near −1 V or near GND, the tool runs flat out.

## The motor's third wire

The motor has three wires: red feeds the field, black returns through the TRIAC and the shunt,
and the **third wire (blue) is a tap at one brush**, the junction between field and armature.

The armature voltage is V<sub>arm</sub> = E + I·R<sub>a</sub>, and the back-EMF E is
proportional to speed. The board most likely uses this tap, through a megohm divider (R7 and
neighbours) into the TL062, as **speed feedback**. The U2008B has no speed input of its own,
which is why the op-amp is there.

## What has been tested

| Test | Result |
|---|---|
| TRIAC V1 | Tests good |
| Speed pot | Replaced with a new Piher 10 kΩ; still full speed |
| Pot disconnected (open) | Full speed; 12–13 V across the pot terminals |
| 10 kΩ resistor across the pot terminals | Still full speed; 0–20 mV across it |
| 10 kΩ pot swept 0 → 10 kΩ | Only about 20 mV of variation |

**What the readings mean.** 20 mV across 10 kΩ is about 2 µA. The 12–13 V at the open
terminals was the meter's 10 MΩ input reading through several megohms, not a real supply. The
pot therefore sees almost no current and cannot change anything. Either the feed to the pot is
open or cracked (R3, a joint or a track), or the pot is fed through megohms by design and the
set point is being overridden further on.

## Leading hypothesis

**The speed-feedback path is open.** If the brush-tap signal is lost (wire, brush-holder joint,
or a cracked megohm SMD resistor in the divider), the controller reads "no back-EMF", concludes
the motor is stalled, and drives it at full power regardless of the dial. Brushes and
commutator are also common failure points on these tools, and a worn brush or a bad contact at
the tap kills the same signal.

## Next checks (unplugged)

1. **Trace the blue brush wire** to its pad on the board and to the first component. Expect a
   high-value resistor (around 2 MΩ) leading towards a TL062 input (pin 2, 3, 5 or 6).
2. **Measure the divider resistors** against their codes (R7 should read about 2 MΩ, R9 about
   200 kΩ). An open or much-too-high reading on a megohm part is a classic failure.
3. **Blue wire continuity**, from its board pad to its brush-holder terminal: about 0 Ω. Also
   check the discoloured axial part on the brush holder, which should read about 0 Ω if it is a
   choke or a thermal fuse.
4. **Motor, assembled:**
   - between the three wires, two readings should add up to the third; the middle wire is the tap;
   - field: a few Ω;
   - armature through the brushes: a few Ω, steady while turning the shaft slowly;
   - brushes long enough, sliding freely, with a clean contact face.
5. **Pot feed:** R3's code and its resistance, C1 not shorted, and the resistance from the pot
   terminal on the R3 side to IC1 pin 5 (−VS), to GND, and to IC2 pins 3, 5 and 6.

## Powered checks (isolation transformer or dim-bulb only)

All measured from IC1 pin 4 (GND), turning the dial from end to end:

| Measure | Expect | If not |
|---|---|---|
| IC1 pin 5 | About −13 to −15 V | Supply fault: R35/R11, D5/D6 |
| IC2 pins 1 and 7 (outputs) | One of them moves by volts with the dial | Stuck at a rail: feedback signal missing or IC2 dead |
| IC1 pin 3 | Moves between about −9 V and −2 V | Stuck near −1 V or 0 V: this is why it runs flat out |

- IC1 pin 3 moves but the speed doesn't: suspect IC1 or the TRIAC.
- An IC2 output moves but pin 3 doesn't: the link from IC2 to IC1 is broken.
- Nothing moves: the problem is at the inputs (pot feed or feedback divider).

## Still unknown

- Where exactly the blue wire lands on the board, and the full feedback divider
- Which IC2 pins the pot, R32 and C1 connect to, and what the 4th ribbon wire does
- The pinout of the 7-pin header between the two boards
- R3's marking, and what the discoloured axial part on the brush holder is
