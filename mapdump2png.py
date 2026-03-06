#!/usr/bin/env python3
"""
Render a png from a mapdump text file
"""
from pathlib import Path
from typing import List
from argparse import ArgumentParser
from io import StringIO
from PIL import Image, ImageDraw, ImageFont

parser = ArgumentParser(description=__doc__)
parser.add_argument("--file", type=Path, help="Map dump file")

COLORS = {
    0: "red",
    1: "blue",
    2: "yellow",
    3: "green",
    4: "purple",
}

ICONS = {
    "Air": "map_icon_factory_chassis_air.png",
    "Barge": "map_icon_factory_barge.png",
    "Fuel": "map_icon_factory_fuel.png",
    "Large": "map_icon_factory_large_munitions.png",
    "Small": "map_icon_factory_small_munitions.png",
    "Surface": "map_icon_factory_chassis_land.png",
    "Turrets": "map_icon_factory_turrets.png",
    "Utility": "map_icon_factory_utility.png",
    "Warehouse": "map_icon_warehouse.png",
}


class Map:
    def __init__(self, tiles: List["Island"], scale = 0.01):
        self.scale = scale
        self.font = ImageFont.truetype("lanapixel.ttf", size=24)
        self.tiles: List[Island] = tiles
        self.margin = 10000  # 10km buffer around edges
        self.origin = (self.west, self.south)

        self.canvas = Image.new("RGBA",
                                (
                                    int(self.width * self.scale),
                                    int(self.height * self.scale)
                                ),
                                color="black"
                                )

    def m2i(self, mpos) -> tuple[int, int]:
        mx, my = mpos

        mx -= self.origin[0]
        my -= self.origin[1]

        my *= -1
        my += self.height

        ix = int(mx * self.scale)
        iy = int(my * self.scale)

        return ix, iy

    def draw_tile(self, drw, tile: "Island"):
        tw = tile.x - tile.size / 2
        tn = tile.y + tile.size / 2
        ts = tn - tile.size
        te = tw + tile.size
        inw = self.m2i((tw, tn))
        ine = self.m2i((te, tn))
        ise = self.m2i((te, ts))
        isw = self.m2i((tw, ts))
        color = COLORS[tile.team]
        drw.rounded_rectangle([inw, ise], fill=color, radius=16)
        drw.text(isw, f"{tile.name}", fill="white", font=self.font)
        drw.text((isw[0], isw[1] + 18), f"({tile.diff})", fill="white", font=self.font)
        icon_pos = (isw[0] - 24, isw[1])
        icon = Image.open(ICONS[tile.type])
        icon = icon.resize((20, 20), resample=Image.Resampling.NEAREST)
        self.canvas.paste(icon, box=icon_pos, mask=icon)


    def render(self):
        # draw the map
        drw = ImageDraw.Draw(self.canvas, "RGBA")
        mh = self.height
        mw = self.width
        s = self.south
        w = self.west
        print(mh * self.scale)
        for x in range(int(self.origin[0]), int(mw), 10000):
            drw.line(
                [
                    self.m2i((x, s)),
                    self.m2i((x, mh + self.margin)),
                ],
                width=1,
                fill="blue"
            )
        for y in range(int(self.origin[1]), int(mh), 10000):
            drw.line(
                [
                    self.m2i((w, y)),
                    self.m2i((mw, y)),
                ],
                width=1,
                fill="blue"
            )

        for tile in self.tiles:
            print(tile.name)
            self.draw_tile(drw, tile)

        self.canvas.show()

    @property
    def west(self) -> float:
        # find most west island
        v = [t.x for t in self.tiles]
        return min(*v) - self.margin

    @property
    def east(self) -> float:
        # find most east island
        v = [t.x for t in self.tiles]
        return max(*v) + self.margin

    @property
    def north(self) -> float:
        # find most east island
        v = [t.y for t in self.tiles]
        return max(*v) + self.margin

    @property
    def south(self) -> float:
        # find most east island
        v = [t.y for t in self.tiles]
        return min(*v) - self.margin

    @property
    def width(self):
        return self.east - self.west

    @property
    def height(self):
        return self.north - self.south

    @property
    def area(self):
        return self.height * self.width


class Island:
    def __init__(self):
        self.id = 0
        self.x = 0.0
        self.y = 0.0
        self.name = ""
        self.type = ""
        self.team = 0
        self.diff = 0
        self.size = 0.0


    @staticmethod
    def parse(fd) -> List["Island"]:
        tiles = []
        tile = Island()
        for line in fd:
            line = line.strip()
            words = line.split()
            word = words[0]
            args = words[1:]
            if "=" in word:
                arg, num = word.split("=", 1)
                if arg in ["tile", "unlock"]:
                    num = int(num)
                    if num > tile.id:
                        tiles.append(tile)
                        tile = Island()
                        tile.id = num

                if arg == "tile":
                    data = args[0]
                    if "=" in data:
                        p, v = data.split("=", 1)
                        if hasattr(tile, p):
                            value = v
                            if isinstance(getattr(tile, p), int):
                                value = int(v)
                            elif isinstance(getattr(tile, p), float):
                                value = float(v)
                            setattr(tile, p, value)
        tiles.append(tile)
        return tiles


def tk_clipboard_get():
    from tkinter import Tk
    win = Tk()
    print("Reading map from clipboard..")
    win.geometry("10x10")
    # Get the data from the clipboard
    cliptext = win.clipboard_get()
    win.destroy()
    return cliptext



def main():
    opts = parser.parse_args()

    if opts.file:
        with opts.file.open("r") as fd:
            tiles = Island.parse(fd)
    else:
        string = StringIO(tk_clipboard_get())
        tiles = Island.parse(string)

    m = Map(tiles)

    print(f"w = {m.west}")
    print(f"e = {m.east}")
    print(f"width = {m.east - m.west}")
    print(f"height = {m.north - m.south}")
    print(f"area = {int(m.area / 1000)} km^2")

    m.render()

if __name__ == "__main__":
    main()
