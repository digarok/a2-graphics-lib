# png2hgr.py by Digarok
# adapted from png2hgr.c by Deater
# -> https://github.com/deater/dos33fsprogs/blob/master/utils/hgr-utils/png2hgr.c
import sys
import struct
import argparse
from PIL import Image
from math import sqrt

VERSION = "0.0.1"

OUTPUT_C   = 0
OUTPUT_ASM = 1
OUTPUT_RAW = 2

DEFAULT_BLACK = 1  # as in original #else

debug = False
color_warnings = 0

# Apple II HGR offset table
HGR_OFFSET_TABLE = [
    0x0000, 0x0080, 0x0100, 0x0180, 0x0200, 0x0280, 0x0300, 0x0380,
    0x0028, 0x00A8, 0x0128, 0x01A8, 0x0228, 0x02A8, 0x0328, 0x03A8,
    0x0050, 0x00D0, 0x0150, 0x01D0, 0x0250, 0x02D0, 0x0350, 0x03D0,
]

# # I'm not using this one
# def convert_color(rgb):
#     """Map RGB to Apple II color index."""
#     mapping = {
#         0x000000: 0,   # black1
#         0x1bcb01: 2,   # bright green
#         0x14f53c: 2,   # bright green
#         0xe434fe: 1,   # magenta
#         0xe31e60: 1,   # magenta
#         0xffffff: 3,   # white1
#         0xcd5b01: 6,   # orange
#         0xff6a3c: 6,   # orange
#         0x1b9afe: 5,   # medium blue
#         0x14cffd: 5,   # medium blue
#         0x010101: 4,   # black2
#         0xfefefe: 7,   # white2
#     }
#     if rgb in mapping:
#         return mapping[rgb]
#     else:
#         sys.stderr.write(f"Unknown color {rgb:x}\n")
#         return 0


def distance3d(xyz1, xyz2):
    x1 = (xyz1 >> 16) & 0xFF  # High byte
    y1 = (xyz1 >> 8) & 0xFF   # Middle byte
    z1 = xyz1 & 0xFF          # Low byte
    x2 = (xyz2 >> 16) & 0xFF  # High byte
    y2 = (xyz2 >> 8) & 0xFF   # Middle byte
    z2 = xyz2 & 0xFF          # Low byte
    return sqrt((x2 - x1)**2 + (y2 - y1)**2 + (z2 - z1)**2)

# Map RGB to closest Apple II color index
# I'm using IIgs palette colors but it's fine since 
# we only care about the closest match.
def convert_closest_color(rgb):
    map = {
    # IIGS colors 
    0x000000: 0, # black
    0xDD22DD: 1, # magenta
    0x10DD00: 2, # green
    0xFF6500: 6, # orange
    0x2222FF: 5, # blue
    0xFFFFFF: 3  # black
    }
    closest_rgb = min(map.keys(), key=lambda x: distance3d(x, rgb))
    return map[closest_rgb]


def loadpng(filename):
    """Load a PNG, map pixels to Apple II colors."""
    im = Image.open(filename).convert("RGB")
    width, height = im.size
    if width != 280 or height != 192:
        raise ValueError(f"Unexpected image size {width}x{height}")
    image_data = []
    for y in range(height):
        for x in range(width):
            r, g, b = im.getpixel((x, y))
            rgb = (r << 16) | (g << 8) | b
            a2_color = convert_closest_color(rgb)
            image_data.append(a2_color)
    return image_data, width, height

def hgr_offset(y):
    temp = y // 8
    temp2 = y % 8
    temp2 *= 0x400
    return HGR_OFFSET_TABLE[temp] + temp2

def color_high(c): return c > 3
def color_low(c):  return c < 4
def color_high_bw(c): return (c > 3) or (c in (0, 3))
def color_low_bw(c):  return (c < 4) or (c in (4, 7))

def colors_to_bytes(colors):
    """Convert 14 color values into two Apple II bytes."""
    highbit1 = sum(color_high(c) for c in colors[0:7])
    lowbit1  = sum(color_low(c)  for c in colors[0:7])
    bwhigh1  = sum(color_high_bw(c) for c in colors[0:7])
    bwlow1   = sum(color_low_bw(c)  for c in colors[0:7])

    highbit2 = sum(color_high(c) for c in colors[7:14])
    lowbit2  = sum(color_low(c)  for c in colors[7:14])
    bwhigh2  = sum(color_high_bw(c) for c in colors[7:14])
    bwlow2   = sum(color_low_bw(c)  for c in colors[7:14])

    error = 0
    if highbit1 == 7: hb1 = 1
    elif lowbit1 == 7: hb1 = 0
    elif bwhigh1 == 7: hb1 = 1
    elif bwlow1 == 7: hb1 = 0
    else:
        error = 1
        hb1 = 1 if bwhigh1 > bwlow1 else 0

    if highbit2 == 7: hb2 = 1
    elif lowbit2 == 7: hb2 = 0
    elif bwhigh2 == 7: hb2 = 1
    elif bwlow2 == 7: hb2 = 0
    else:
        error = 1
        hb2 = 1 if bwhigh2 > bwlow2 else 0

    byte1 = 0
    byte1 |= (colors[0] & 1) << 0
    byte1 |= (colors[1] & 2) << 0
    byte1 |= (colors[2] & 1) << 2
    byte1 |= (colors[3] & 2) << 2
    byte1 |= (colors[4] & 1) << 4
    byte1 |= (colors[5] & 2) << 4
    byte1 |= (colors[6] & 1) << 6
    byte1 |= hb1 << 7

    byte2 = 0
    byte2 |= (colors[7] & 2) >> 1
    byte2 |= (colors[8] & 1) << 1
    byte2 |= (colors[9] & 2) << 1
    byte2 |= (colors[10] & 1) << 3
    byte2 |= (colors[11] & 2) << 3
    byte2 |= (colors[12] & 1) << 5
    byte2 |= (colors[13] & 2) << 5
    byte2 |= hb2 << 7

    return byte1, byte2, error

def main():
    parser = argparse.ArgumentParser(description="Convert PNG to Apple II HGR")
    parser.add_argument("filename")
    parser.add_argument("-d", action="store_true", help="Debug")
    args = parser.parse_args()

    global debug, color_warnings
    debug = args.d

    apple2_image = bytearray(8192)
    image, xsize, ysize = loadpng(args.filename)
    sys.stderr.write(f"Loaded image {xsize} by {ysize}\n")

    for y in range(192):
        for x in range(20):
            colors = [image[y * 280 + x * 14 + z] for z in range(14)]
            byte1, byte2, error = colors_to_bytes(colors)
            if error:
                color_warnings += 1
                sys.stderr.write(f"Warning: mixing colors at {x*14} x {y}\n")
            offset = hgr_offset(y) + x * 2
            apple2_image[offset] = byte1
            apple2_image[offset + 1] = byte2

    outfile = sys.argv[2] if len(sys.argv) > 2 else args.filename + ".bin"
    # Save to binary file
    with open(outfile, "wb") as f:
        f.write(apple2_image) 
    
    # sys.stdout.buffer.write(apple2_image)
    sys.stderr.write(f"Total warnings: {color_warnings}\n")

if __name__ == "__main__":
    main()
