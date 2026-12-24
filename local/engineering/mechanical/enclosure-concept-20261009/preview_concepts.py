from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT = "C:/Windows/Fonts/msyh.ttc"
BOLD = "C:/Windows/Fonts/msyhbd.ttc"
regular = ImageFont.truetype(FONT, 24)
small = ImageFont.truetype(FONT, 21)
title = ImageFont.truetype(BOLD, 34)
caption = ImageFont.truetype(BOLD, 26)
sheet = Image.new("RGB", (1600, 1260), "#f5f6f5")
draw = ImageDraw.Draw(sheet)
draw.text((36, 23), "Record Companion · SolidWorks 结构粗模", font=title, fill="#202923")
draw.text((36, 77), "大唱片水平 · 左右前向出声 · 两种小挂件承接", font=regular, fill="#46534b")
panels = [
    ("flat_complete", "A 小挂件平放浅座", 24, 135),
    ("slot_complete", "B 小挂件无需扣紧插槽", 812, 135),
    ("flat_cutaway", "A 对应剖开布局", 24, 657),
    ("slot_cutaway", "B 对应剖开布局", 812, 657),
]
for basename, text, x, y in panels:
    source = ROOT / "evidence" / (basename + "_isometric.bmp")
    with Image.open(source) as image:
        image.convert("RGB").save(ROOT / (basename + ".png"))
        preview = image.convert("RGB").resize((764, 477), Image.Resampling.LANCZOS)
    draw.text((x + 10, y), text, font=caption, fill="#26332b")
    sheet.paste(preview, (x, y + 42))
draw.text((36, 1188), "壳体占位 320 × 170 × 100 mm；每侧几何腔约 1.233 L，尚未扣单元等排量。", font=small, fill="#3c4841")
draw.text((36, 1222), "绿色：电路占位   蓝色：电池参照   橙色：控件/USB预留区   所有尺寸可调整，非制造设计。", font=small, fill="#3c4841")
sheet.save(ROOT / "concept-comparison.png")
print(str(ROOT / "concept-comparison.png"))
orthos = Image.new("RGB", (1800, 1780), "#f5f6f5")
ortho_draw = ImageDraw.Draw(orthos)
ortho_draw.text((25, 15), "SolidWorks 粗模 · 前 / 上 / 右视图核对", font=title, fill="#202923")
for row, basename in enumerate(["flat_complete", "slot_complete", "flat_cutaway", "slot_cutaway"]):
    ortho_draw.text((25, 75 + row * 415), basename, font=caption, fill="#26332b")
    for col, view in enumerate(["front", "top", "right"]):
        with Image.open(ROOT / "evidence" / (basename + "_" + view + ".bmp")) as im:
            im = im.convert("RGB").resize((590, 369), Image.Resampling.LANCZOS)
        orthos.paste(im, (5 + col * 600, 112 + row * 415))
orthos.save(ROOT / "orthographic-review.png")
