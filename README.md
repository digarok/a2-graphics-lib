# A2-GRAPHICS-LIB
Apple II Graphics Libraries -- mostly focused on conversion

## Programs

### hgr/png2hgr.py

Converts a 280x192 PNG image to Apple II HGR (High-Resolution Graphics) binary format.  
- **Input:** PNG file (must be exactly 280x192 pixels)
- **Output:** 8KB `.bin` file containing Apple II HGR screen data
- **Usage:**  
  ```
  python hgr/png2hgr.py input.png [output.bin]
  ```
  If `output.bin` is not specified, the output will be `input.png.bin`.

### hgr/hgr2png.py

Converts an Apple II HGR binary file back to a PNG image for viewing or editing.  
- **Input:** 8KB `.bin` file (Apple II HGR format)
- **Output:** PNG file
- **Usage:**  
  ```
  python hgr/hgr2png.py input.bin [output.png]
  ```
  If `output.png` is not specified, the output will be `input.bin.png`.

## Examples

See the `hgr/examples/` directory for sample images, such as this screenshot from Conan for the Apple II:
 ![Conan for the Apple II](/hgr/examples/conan.png)

It can be converted to the raw 8KB of Apple II pixel data with `png2hgr.py`:
```
python png2hgr.py examples/conan.png
```

And you can convert back to a PNG from raw HGR data with the inverse command `hgr2png.py`:
```
python hgr2png.py examples/conan.png.bin
```



## Requirements

- Python 3
- [Pillow](https://python-pillow.org/) (`pip install pillow`)


## Credits

- Most of the utilities in this repo are a near direct port of utilities from [Deater's hgr-utils](https://github.com/deater/dos33fsprogs/tree/master/utils/hgr-utils) so all credit to him.
