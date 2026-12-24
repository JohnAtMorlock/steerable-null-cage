
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np

BASE = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
KCLI = "/workspace/pcb-magnetics/bin/kicad-cli"
PCB = os.path.join(BASE, "kicad/steerable_null_consolidated_8l.kicad_pcb")
LAYERS_DIR = os.path.join(BASE, "renders/layers")
os.makedirs(LAYERS_DIR, exist_ok=True)

LAYERS = [
    ("F.Cu",    "L1 — F.Cu (Top Bore, 2 oz Coil)",      (255,  88,  88)),
    ("In1.Cu",  "L2 — In1.Cu (2 oz Coil + Signal)",     (255, 168,  60)),
    ("In2.Cu",  "L3 — In2.Cu (2 oz Coil + VREF/I2C)",   (245, 224,  76)),
    ("In3.Cu",  "L4 — In3.Cu (2 oz Coil + 3V3 Zone)",   ( 88, 224, 130)),
    ("In4.Cu",  "L5 — In4.Cu (2 oz Coil + 5V/VDD)",     ( 72, 212, 232)),
    ("In5.Cu",  "L6 — In5.Cu (2 oz Coil + 48V Bus)",    (112, 152, 255)),
    ("In6.Cu",  "L7 — In6.Cu (2 oz Trimmed PGND)",      (192, 128, 255)),
    ("B.Cu",    "L8 — B.Cu (GaN Heatsink + Wing)",      (255, 112, 200)),
    ("F.SilkS", "F.SilkS (4-Edge Perimeter Ruler)",    (242, 246, 252)),
    ("B.SilkS", "B.SilkS (Boxes + Badges + QR)",        (215, 240, 255)),
]

png_paths = []
for lname, title, rgb in LAYERS:
    safe = lname.replace(".", "_")
    pdf_p = os.path.join(LAYERS_DIR, f"{safe}.pdf")
    raw_p = os.path.join(LAYERS_DIR, f"{safe}_raw")
    out_p = os.path.join(LAYERS_DIR, f"{safe}.png")
    subprocess.run([
        KCLI, "pcb", "export", "pdf",
        "--layers", f"{lname},Edge.Cuts",
        "--black-and-white",
        "--mode-single",
        "--output", pdf_p,
        PCB
    ], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", pdf_p, raw_p], check=True)
    im = Image.open(raw_p + ".png").convert("L")
    arr = np.array(im)
    # Crop to board bounding box (dark pixels < 245)
    ys, xs = np.where(arr < 245)
    pad = 24
    y0, y1 = max(0, ys.min() - pad), min(arr.shape[0], ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(arr.shape[1], xs.max() + pad)
    crop = arr[y0:y1, x0:x1]
    # Invert & tint onto deep charcoal (#0E1117) background
    alpha = (255.0 - crop.astype(np.float32)) / 255.0
    bg = np.array([14, 17, 23], dtype=np.float32)
    fg = np.array(rgb, dtype=np.float32)
    out = (bg[None, None, :] * (1.0 - alpha[:, :, None]) + fg[None, None, :] * alpha[:, :, None]).clip(0, 255).astype(np.uint8)
    res_im = Image.fromarray(out, mode="RGB")
    res_im.save(out_p)
    os.remove(pdf_p)
    os.remove(raw_p + ".png")
    png_paths.append((lname, title, rgb, out_p))
    print(f"Exported {out_p} ({res_im.size[0]}x{res_im.size[1]})")

# Build 2x5 high-res composite contact sheet (fig02_all_layers_art.png)
cols, rows = 5, 2
tile_w, tile_h = 620, 540
hdr_h = 96
lbl_h = 54
gap = 24
W = cols * tile_w + (cols + 1) * gap
H = hdr_h + rows * (tile_h + lbl_h) + (rows + 1) * gap
sheet = Image.new("RGB", (W, H), (10, 12, 17))
draw = ImageDraw.Draw(sheet)

try:
    f_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
except Exception:
    f_big = f_sub = f_lbl = ImageFont.load_default()

draw.text((gap, 18), "STEERABLE-NULL 8-LAYER 2 oz WALL+GAN PCB — REV 2.2 COPPER & SILKSCREEN ARTWORK", fill=(240, 244, 250), font=f_big)
draw.text((gap, 60), "280 x 238 mm | 16x Rounded-Square 6L 2 oz Coils | 32x LMG2104R044 GaN | 48V Pi-Filter | GaN VDD Fail-Safe | 0 ERC / 0 DRC", fill=(155, 168, 188), font=f_sub)

for idx, (lname, title, rgb, p) in enumerate(png_paths):
    r, c = divmod(idx, cols)
    x = gap + c * (tile_w + gap)
    y = hdr_h + gap + r * (tile_h + lbl_h + gap)
    # Card border
    draw.rounded_rectangle([x - 4, y - 4, x + tile_w + 4, y + tile_h + lbl_h + 4], radius=10, fill=(18, 22, 30), outline=(45, 54, 70), width=2)
    im = Image.open(p)
    im.thumbnail((tile_w - 12, tile_h - 12), Image.Resampling.LANCZOS)
    ox = x + (tile_w - im.size[0]) // 2
    oy = y + (tile_h - im.size[1]) // 2
    sheet.paste(im, (ox, oy))
    # Color swatch + label
    draw.rectangle([x + 12, y + tile_h + 12, x + 28, y + tile_h + 28], fill=rgb)
    draw.text((x + 38, y + tile_h + 10), title, fill=(235, 240, 248), font=f_lbl)

sheet_path = os.path.join(BASE, "renders/fig02_all_layers_art.png")
sheet.save(sheet_path)
print(f"Saved composite contact sheet: {sheet_path} ({sheet.size[0]}x{sheet.size[1]})")
