"""Offline display fixtures; row-major, MSB first, 1=white, top-left origin."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 296, 128  # Reference geometry, not yet a physical panel claim.


def pack(image):
    mono = image.convert("1", dither=Image.Dither.NONE)
    packed = mono.tobytes()
    if len(packed) != WIDTH * HEIGHT // 8:
        raise ValueError("Unexpected frame size")
    # Verify the exact bytes to be handed to the eventual panel adapter.
    restored = Image.frombytes("1", (WIDTH, HEIGHT), packed)
    if [bool(v) for v in restored.getdata()] != [bool(v) for v in mono.getdata()]:
        raise ValueError("Packing round trip failed")
    return mono, packed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", required=True, type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parents[1] / "assets")
    args = parser.parse_args()
    if not args.font.is_file():
        raise ValueError("Chinese font file is missing")
    args.output.mkdir(parents=True, exist_ok=True)

    pattern = Image.new("1", (WIDTH, HEIGHT), 1)
    d = ImageDraw.Draw(pattern)
    d.rectangle((0, 0, WIDTH - 1, HEIGHT - 1), outline=0)
    d.line((0, 0, WIDTH - 1, HEIGHT - 1), fill=0)
    d.line((0, HEIGHT - 1, WIDTH - 1, 0), fill=0)
    # Different corner marks reveal mirrored/rotated or incorrectly packed data.
    for box in [(4, 4, 13, 13), (WIDTH - 25, 4, WIDTH - 5, 13),
                (4, HEIGHT - 24, 13, HEIGHT - 5)]:
        d.rectangle(box, fill=0)
    for i in range(8):
        d.rectangle((30 + i * 30, 40, 53 + i * 30, 63), fill=i % 2)
    d.text((110, 82), "HXB 296x128", fill=0)

    chinese = Image.new("L", (WIDTH, HEIGHT), 255)
    d = ImageDraw.Draw(chinese)
    font = ImageFont.truetype(str(args.font), 21)
    for y, text in [(8, "墨水屏中文测试"), (42, "离线静态图 0123456789"),
                    (76, "你好，生日快乐！")]:
        d.text((8, y), text, font=font, fill=0)
    d.rectangle((0, 0, WIDTH - 1, HEIGHT - 1), outline=0)

    entries = []
    for name, image in [("pattern", pattern), ("chinese", chinese)]:
        mono, packed = pack(image)
        mono.save(args.output / f"{name}.png")
        (args.output / f"{name}.bin").write_bytes(packed)
        entries.append({"name": name, "width": WIDTH, "height": HEIGHT,
                        "bytes": len(packed), "sha256": hashlib.sha256(packed).hexdigest()})
    manifest = {"purpose": "reference fixtures; not a screen test result",
                "layout": "row-major, MSB first, 1=white, 0=black, top-left",
                "physical_panel_orientation": "unverified; driver must adapt",
                "font": args.font.name, "font_file_copied": False,
                "pillow": Image.__version__, "frames": entries}
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"fixture_count": len(entries), "bytes_per_frame": 4736,
                      "packing_round_trip": "PASS", "screen_result": "NOT_RUN"}))


if __name__ == "__main__":
    main()
