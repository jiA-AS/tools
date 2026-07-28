# Board Profiles

Board information must be registered, not hard-coded into this skill.

The fastflow skill may consume a board profile to choose constraints, explain wiring, or check programming safety, but it must not assume one fixed board. A physical board is selected by `board_id` from a registry.

## Registry Shape

Recommended location:

```text
boards/
  hx7a75a.json
  nexys4ddr.json
```

Minimum profile fields:

```json
{
  "schema": "vivado-board-profile/v1",
  "board_id": "hx7a75a",
  "display_name": "HX7A75A Artix-7 board",
  "vendor": "xilinx",
  "part": "xc7a75tfgg484-2",
  "default_programming": "sram",
  "clocks": [],
  "resets": [],
  "buttons": [],
  "switches": [],
  "leds": [],
  "seven_segment": {},
  "connectors": {},
  "debug": {},
  "forbidden_io": [],
  "xdc_sources": [],
  "notes": []
}
```

## Rules

- A board profile records board facts, not business logic.
- The profile may list known XDC sources and pin resources; it must not decide CPU, DSP, communication, or data-acquisition behavior.
- Treat configuration/JTAG/Flash pins as unavailable business IO unless the profile explicitly marks a safe use.
- Default programming mode is volatile SRAM. Flash programming requires a separate explicit high-risk route.
- If two boards share the same FPGA family, do not merge their profiles. Register both and let the project handoff choose.

## Use In Routing

When hardware resources matter:

```text
project/handoff board_id -> load board profile -> check XDC/resource claims -> run Vivado route
```

If no profile exists, continue with Vivado project inspection, but report that board-level wiring and display/button behavior are not certified by a registered profile.

## Profile Notes

Board notes are also living notes. When a pin mapping, polarity, display digit order, key debounce behavior, or connector power rule is verified, record the evidence and date. When a mismatch is found, keep the old note as a pitfall and add the corrected note.
