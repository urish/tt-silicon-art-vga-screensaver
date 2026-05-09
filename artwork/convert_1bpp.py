#!/usr/bin/env python3
"""
Convert an image to 128x128 monochrome ROM data for the VGA screensaver.

The ROM macro uses an 8-bit-wide NOR layout where wordlines run along GDS X
and bitline groups run along GDS Y. Each VGA pixel (x, y) maps to:

  addr[11:5] = x[6:0]  (wordline, GDS X axis)
  addr[4:1]  = y[3:0]  (sub-bitline pair, GDS Y axis)
  addr[0]    = 0 or 1  (duplicated, same data for both)
  output_bit = y[6:4]  (bitline group, GDS Y axis)

X is flipped (127 - x) when stored, since the macro is placed at orientation
"S" (180-deg rotation) so the silicon art reads right-side up. The RTL
applies the matching ~x[6:0] inversion when forming the address.

Outputs:
  artwork/logo_1bpp.bin   raw binary (4096 bytes, one per ROM address)
  src/logo_1bpp.hex       Verilog $readmemh format (4096 hex lines)
"""

import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("Pillow not installed. Install with: pip install Pillow")
    sys.exit(1)

SIZE = 128


def image_to_bitmap(img_path):
    """Load image, resize to SIZE x SIZE, threshold to 1bpp.
    Returns a row-major list-of-lists where 1 = foreground (dark in source)
    and 0 = background (light in source)."""
    img = Image.open(img_path).convert("L").resize((SIZE, SIZE), Image.LANCZOS)
    pixels = img.load()
    return [[0 if pixels[x, y] >= 128 else 1 for x in range(SIZE)]
            for y in range(SIZE)]


def bitmap_to_rom(bitmap):
    """Pack a SIZE x SIZE bitmap into 4096 ROM bytes per the address mapping
    documented at the top of this file."""
    rom_data = bytearray(4096)
    for x in range(SIZE):
        for y_lo in range(16):
            byte_val = 0
            for bit in range(8):
                py = bit * 16 + y_lo
                pixel = bitmap[py][SIZE - 1 - x]
                byte_val |= (pixel << bit)
            addr = x * 32 + y_lo * 2
            rom_data[addr] = byte_val
            rom_data[addr + 1] = byte_val
    return rom_data


def write_outputs(rom_data, bin_path, hex_path):
    bin_path.write_bytes(bytes(rom_data))
    with open(hex_path, "w") as f:
        for byte in rom_data:
            f.write(f"{byte:02X}\n")


def save_preview(bitmap, preview_path):
    preview = Image.new("1", (SIZE, SIZE))
    pixels = preview.load()
    for y in range(SIZE):
        for x in range(SIZE):
            pixels[x, y] = bitmap[y][x]
    preview.save(str(preview_path))


def main():
    script_dir = Path(__file__).parent
    bin_path = script_dir / "logo_1bpp.bin"
    hex_path = script_dir.parent / "src" / "logo_1bpp.hex"
    preview_path = script_dir / "logo_1bpp_preview.png"

    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <image-path>")
        sys.exit(1)

    img_path = sys.argv[1]
    print(f"Converting {img_path} to {SIZE}x{SIZE} monochrome...")
    bitmap = image_to_bitmap(img_path)

    total_set = sum(sum(row) for row in bitmap)
    print(f"  Bitmap: {SIZE}x{SIZE}, {total_set}/{SIZE*SIZE} pixels set "
          f"({100*total_set/(SIZE*SIZE):.1f}%)")

    rom_data = bitmap_to_rom(bitmap)
    write_outputs(rom_data, bin_path, hex_path)
    save_preview(bitmap, preview_path)

    print(f"  Binary:  {bin_path} ({len(rom_data)} bytes)")
    print(f"  Hex:     {hex_path} ({len(rom_data)} lines)")
    print(f"  Preview: {preview_path}")


if __name__ == "__main__":
    main()
