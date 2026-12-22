# Flipper Zero AIO board v1.4 case

A 3D-printed case for the AIO v1.4 expansion board (ESP32, CC1101, NRF24). It is a remix of
[Victor's case](https://www.printables.com/model/1037397-case-for-the-flipper-zero-3-in-1-expansion-board).

**Status: not printed yet.** The board positions were checked against photos of a v1.4 board, not a real one.

![Exploded view](docs/exploded.png)
![Outside of both halves](docs/outside.png)

## Changes from the original

- Three screw posts take brass inserts (M3, 5 mm wide, 4 mm long).
- The post at the RF corner stays narrow, because the NRF24 module is right beside it. Its screw threads into the plastic.
- The floor is 1.2 mm thicker, so M3x12 screws fit. M3x10 works too. The closed case is 12.8 mm thick.
- The RX/TX button is 1.2 mm longer to match the floor.
- The labels are flush, in a second colour.

## Parts

- 3 brass heat-set inserts, M3 x 4 mm long x 5 mm wide
- 4 M3x12 socket head screws

## Print

Open `print/flipper-aio-case.3mf` in Bambu Studio. It is set up for a Bambu Lab A1 with a 0.4 mm nozzle and an AMS lite.

| Plate | Part | Filament | Time |
|---|---|---|---|
| 1 | Bottom | 1, labels in 2 | 36 min |
| 2 | Lid | 1, labels in 2 | 30 min |
| 3 | Buttons, with supports | 2 | 12 min |

Slot 1 is cream white matte PLA (Generic PLA profile), slot 2 is matte orange PLA (Bambu PLA Matte profile).

Print plate 1 first and lay the board in it. The mounting holes should be 71.5 x 30.1 mm apart, centre to centre.

## Assemble

1. Press the inserts into the three wide posts at about 200-220 °C, level with the top of the post or just below it.
2. Put the larger flat button (RX/TX) in the floor and the narrow one on the slide switch.
3. Lay the board in the bottom, component side up. Check that both buttons move their switches.
4. Close the lid and tighten the screws gently, most of all at the RF corner.

## Build

`model/case.scad` is the source. You need OpenSCAD, `uv` and Bambu Studio.

```sh
sh tools/build.sh
uv run --no-project --with trimesh --with numpy --with scipy --with networkx --with shapely --with manifold3d --with rtree --with mapbox_earcut python -I tools/check.py
uv run python -I tools/slice_mc.py print/flipper-aio-case.3mf
```

## License

[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), the same as the original by Victor.
The files in `model/original` are Victor's, unchanged apart from two file names.
