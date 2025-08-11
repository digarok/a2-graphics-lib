# hgr2png.py by Digarok
# adapted from hgr2png.c by Deater
# -> https://github.com/deater/dos33fsprogs/blob/master/utils/hgr-utils/hgr2png.c
from PIL import Image
import sys
import struct

PAL_LENGTH = 8

# Offset table
hgr_offset_table = [
    0x0000, 0x0080, 0x0100, 0x0180, 0x0200, 0x0280, 0x0300, 0x0380,
    0x0028, 0x00A8, 0x0128, 0x01A8, 0x0228, 0x02A8, 0x0328, 0x03A8,
    0x0050, 0x00D0, 0x0150, 0x01D0, 0x0250, 0x02D0, 0x0350, 0x03D0,
]

def hgr_offset(y):
    temp = y // 8
    temp2 = (y % 8) * 0x400
    return hgr_offset_table[temp] + temp2

# Color constants
COLOR_BLACK0 = 0
COLOR_GREEN  = 1
COLOR_PURPLE = 2
COLOR_WHITE0 = 3
COLOR_BLACK1 = 4
COLOR_ORANGE = 5
COLOR_BLUE   = 6
COLOR_WHITE1 = 7

def hgr_color_even(high, prev, one, two):
    if not high:
        if one == 0 and two == 0: return COLOR_BLACK0
        if one == 1 and two == 1: return COLOR_WHITE0
        if prev == 0 and one == 0: return COLOR_BLACK0
        if prev == 0 and one == 1: return COLOR_PURPLE
        if prev == 1 and one == 0: return COLOR_GREEN
        if prev == 1 and one == 1: return COLOR_WHITE0
    else:
        if one == 0 and two == 0: return COLOR_BLACK1
        if one == 1 and two == 1: return COLOR_WHITE1
        if prev == 0 and one == 0: return COLOR_BLACK1
        if prev == 0 and one == 1: return COLOR_BLUE
        if prev == 1 and one == 0: return COLOR_ORANGE
        if prev == 1 and one == 1: return COLOR_WHITE1
    return 0

def hgr_color_odd(high, one, two, nextb):
    if not high:
        if one == 0 and two == 0: return COLOR_BLACK0
        if one == 1 and two == 1: return COLOR_WHITE0
        if two == 0 and nextb == 0: return COLOR_BLACK0
        if two == 0 and nextb == 1: return COLOR_PURPLE
        if two == 1 and nextb == 0: return COLOR_GREEN
        if two == 1 and nextb == 1: return COLOR_WHITE0
    else:
        if one == 0 and two == 0: return COLOR_BLACK1
        if one == 1 and two == 1: return COLOR_WHITE1
        if two == 0 and nextb == 0: return COLOR_BLACK1
        if two == 0 and nextb == 1: return COLOR_BLUE
        if two == 1 and nextb == 0: return COLOR_ORANGE
        if two == 1 and nextb == 1: return COLOR_WHITE1
    return 0

def hgr_to_png(input_file, output_file=None):
    with open(input_file, "rb") as f:
        screen = f.read(8192)
    if len(screen) != 8192:
        raise ValueError("File is not exactly 8KB HGR data")

    width, height = 280, 192

    # Output image (palette mode)
    img = Image.new("P", (width, height))

    # Set palette
    palette = [
        (0x00, 0x00, 0x00),  # black0
        (0x1b, 0xcb, 0x01),  # green
        (0xe4, 0x34, 0xff),  # purple
        (0xff, 0xff, 0xff),  # white0
        (0x00, 0x00, 0x00),  # black1
        (0xcd, 0x5b, 0x01),  # orange
        (0x1b, 0x9a, 0xff),  # blue
        (0xff, 0xff, 0xff),  # white1
    ]
    flat_palette = []
    for r, g, b in palette:
        flat_palette.extend([r, g, b])
    img.putpalette(flat_palette)

    pixels = img.load()

    for y in range(height):
        out_ptr = 0
        last_bit = 0
        for x in range(20):
            byte1 = screen[hgr_offset(y) + x*2]
            byte2 = screen[hgr_offset(y) + x*2 + 1]
            if isinstance(byte1, str):  # Python2 safeguard
                byte1 = ord(byte1)
                byte2 = ord(byte2)
            if x == 19:
                next_bit = 0
            else:
                next_bit = screen[hgr_offset(y) + x*2 + 2] & 0x1

            # bit group 10
            pixels[out_ptr, y] = hgr_color_even(byte1 & 0x80, last_bit,
                                                (byte1 >> 0) & 1, (byte1 >> 1) & 1)
            out_ptr += 1
            pixels[out_ptr, y] = hgr_color_odd(byte1 & 0x80,
                                               (byte1 >> 0) & 1, (byte1 >> 1) & 1, (byte1 >> 2) & 1)
            out_ptr += 1

            # bit group 32
            pixels[out_ptr, y] = hgr_color_even(byte1 & 0x80, (byte1 >> 1) & 1,
                                                (byte1 >> 2) & 1, (byte1 >> 3) & 1)
            out_ptr += 1
            pixels[out_ptr, y] = hgr_color_odd(byte1 & 0x80,
                                               (byte1 >> 2) & 1, (byte1 >> 3) & 1, (byte1 >> 4) & 1)
            out_ptr += 1

            # bit group 54
            pixels[out_ptr, y] = hgr_color_even(byte1 & 0x80, (byte1 >> 3) & 1,
                                                (byte1 >> 4) & 1, (byte1 >> 5) & 1)
            out_ptr += 1
            pixels[out_ptr, y] = hgr_color_odd(byte1 & 0x80,
                                               (byte1 >> 4) & 1, (byte1 >> 5) & 1, (byte1 >> 6) & 1)
            out_ptr += 1

            # bit group 06
            pixels[out_ptr, y] = hgr_color_even(byte1 & 0x80, (byte1 >> 5) & 1,
                                                (byte1 >> 6) & 1, (byte2 >> 0) & 1)
            out_ptr += 1
            pixels[out_ptr, y] = hgr_color_odd(byte2 & 0x80,
                                               (byte1 >> 6) & 1, (byte2 >> 0) & 1, (byte2 >> 1) & 1)
            out_ptr += 1

            # bit group 21
            pixels[out_ptr, y] = hgr_color_even(byte2 & 0x80, (byte2 >> 0) & 1,
                                                (byte2 >> 1) & 1, (byte2 >> 2) & 1)
            out_ptr += 1
            pixels[out_ptr, y] = hgr_color_odd(byte2 & 0x80,
                                               (byte2 >> 1) & 1, (byte2 >> 2) & 1, (byte2 >> 3) & 1)
            out_ptr += 1

            # bit group 43
            pixels[out_ptr, y] = hgr_color_even(byte2 & 0x80, (byte2 >> 2) & 1,
                                                (byte2 >> 3) & 1, (byte2 >> 4) & 1)
            out_ptr += 1
            pixels[out_ptr, y] = hgr_color_odd(byte2 & 0x80,
                                               (byte2 >> 3) & 1, (byte2 >> 4) & 1, (byte2 >> 5) & 1)
            out_ptr += 1

            # bit group 65
            pixels[out_ptr, y] = hgr_color_even(byte2 & 0x80, (byte2 >> 4) & 1,
                                                (byte2 >> 5) & 1, (byte2 >> 6) & 1)
            out_ptr += 1
            pixels[out_ptr, y] = hgr_color_odd(byte2 & 0x80,
                                               (byte2 >> 5) & 1, (byte2 >> 6) & 1, next_bit)
            out_ptr += 1

            last_bit = (byte2 >> 6) & 1

    if not output_file:
        output_file = input_file + ".png"
    img.save(output_file, "PNG")
    print(f"Saved {output_file}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} input.hgr [output.png]")
        sys.exit(1)
    infile = sys.argv[1]
    outfile = sys.argv[2] if len(sys.argv) > 2 else None
    hgr_to_png(infile, outfile)
