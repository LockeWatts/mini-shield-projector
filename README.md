# Mini Shield Projector

A 2×2 shield projector for [Space Exploration](https://mods.factorio.com/mod/space-exploration), built on Earendel's
[Shield Projector](https://mods.factorio.com/mod/shield-projector).

The regular projector is a 4×4 building that throws a wide, curved shield 13 tiles ahead of itself. The mini is a
quarter of the size and projects a single shield segment, 5 tiles wide, 4 tiles in front of itself. That makes it a
tool for fitting shields to a ship: they can follow a hull, turn a corner and be stacked in layers.

## Building with it

- **Walls.** A row with one mini every 4 tiles makes a continuous wall, 3 tiles off the hull.
- **Corners.** Put a mini facing diagonally in the corner of the hull, with a wall mini directly beside it on each
  side. The three shields join into one smooth bend.
- **Diagonal edges.** Minis facing diagonally need to be closer together: one every 3 tiles.
- **Rings.** Eight minis in a 6×6 block, each facing outward, make a closed circle 12 tiles across.
- **Layers.** A second row directly behind the first adds a second wall 2 tiles inside the first. Two rows is the
  limit: a third row's shield would land on the front row.
- **With regular projectors.** A regular projector 9 tiles behind a row of minis puts its shield on the same line as
  theirs. Closer than that, its shield is an outer layer in front of theirs.

Like the regular projector, a mini is rotated before it is placed, and the toggle key (`R` by default) turns the
shield of the projector under the cursor off and on.

## Numbers

| | Regular projector | Mini projector |
|---|---|---|
| Size | 4×4 | 2×2 |
| Building health | 1,000 | 500 |
| Shield segments | 3 | 1 |
| Health per segment | 5,000 | 5,000 |
| Shield distance | 13 tiles | 4 tiles (about 3 when facing diagonally) |
| Energy buffer | 100 MJ | 30 MJ |
| Constant drain | 1 MW | 200 kW |
| Maximum input | 200 MW | 200 MW |

The shield follows the regular projector's rules. It goes up when the projector is 90% charged, repairs cost 40 kJ
per point of shield health, and it drops if the charge falls to 10% or the segment is destroyed. A mini has the whole
200 MW input for its one segment, so a badly damaged segment recovers quickly if the power is there. A wall of
minis can ask for a lot of power at once.

## Getting it

The **Mini shield projector** technology comes after the shield projector and the naquium tessaract, and needs
energy 4, material 4, astronomic 4 and deep space 2 science.

A mini costs what a regular shield projector costs, plus 1 naquium tessaract. If another mod changes the regular
projector's recipe, the mini's follows it.

## Requirements

- Factorio 2.1
- Space Exploration 0.7.64 or later
- Shield Projector 0.3.0 or later
