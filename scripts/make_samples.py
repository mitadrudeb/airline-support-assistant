"""Draws the sample documents for notebook 03 into data/samples/.

Run it with:  uv run python scripts/make_samples.py

All three documents are fictional. The boarding pass and the e-ticket use records from
data/airline_data.json, so the tools can find the same booking and flight. The third image
(a cafe receipt) has nothing to do with the airline and is used to test how the assistant
reacts to an unrelated picture.
"""

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "samples"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = (16, 42, 94)
GREY = (110, 110, 110)
DARK = (30, 30, 30)
LIGHT = (235, 240, 250)

FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(path, size):
    """Load a TrueType font, or the default Pillow font if the file is missing."""
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default(size=size)


def field(draw, x, y, label, value, value_size=30):
    """A small grey label with a larger value under it (like on a real boarding pass)."""
    draw.text((x, y), label, font=font(FONT_REGULAR, 14), fill=GREY)
    draw.text((x, y + 20), value, font=font(FONT_BOLD, value_size), fill=DARK)


def barcode(draw, x, y, width, height, seed):
    """Random vertical bars that look like a barcode. It encodes nothing."""
    rng = random.Random(seed)
    position = x
    while position < x + width:
        bar = rng.choice([2, 2, 3, 4, 6])
        gap = rng.choice([2, 3, 4])
        draw.rectangle([position, y, position + bar, y + height], fill=(0, 0, 0))
        position += bar + gap


def footer(draw, x, y):
    draw.text((x, y), "FICTIONAL SAMPLE DOCUMENT - DemoAir demo project - not valid for travel",
              font=font(FONT_REGULAR, 13), fill=GREY)


# ------------------------------------------------------------------ boarding pass (Priya Sharma, DA7K2M)
def make_boarding_pass():
    image = Image.new("RGB", (1100, 450), "white")
    draw = ImageDraw.Draw(image)

    draw.rectangle([0, 0, 1100, 80], fill=NAVY)
    draw.text((30, 16), "DemoAir", font=font(FONT_BOLD, 42), fill="white")
    draw.text((780, 28), "BOARDING PASS", font=font(FONT_BOLD, 26), fill="white")

    # main part (left) and stub (right), separated by a dashed line
    for y in range(95, 440, 14):
        draw.line([(760, y), (760, y + 7)], fill=GREY, width=2)

    field(draw, 30, 105, "PASSENGER", "SHARMA/PRIYA")
    field(draw, 400, 105, "BOOKING REF", "DA7K2M")
    field(draw, 30, 185, "FROM", "DELHI (DEL)")
    field(draw, 400, 185, "TO", "DUBAI (DXB)")
    field(draw, 30, 265, "FLIGHT", "DA410")
    field(draw, 200, 265, "DATE", "05 DEC 2026")
    field(draw, 470, 265, "CLASS", "ECONOMY")
    field(draw, 30, 345, "GATE", "15")
    field(draw, 200, 345, "TERMINAL", "T3")
    field(draw, 400, 345, "BOARDING", "20:25")
    field(draw, 570, 345, "DEPARTURE", "21:05")

    # stub
    draw.text((800, 105), "SEAT", font=font(FONT_REGULAR, 14), fill=GREY)
    draw.text((800, 125), "22B", font=font(FONT_BOLD, 80), fill=NAVY)
    field(draw, 800, 235, "FLIGHT", "DA410", 24)
    field(draw, 940, 235, "GATE", "15", 24)
    draw.text((800, 295), "SHARMA/PRIYA", font=font(FONT_BOLD, 18), fill=DARK)
    barcode(draw, 800, 335, 260, 70, seed=410)

    footer(draw, 30, 420)
    image.save(OUT_DIR / "boarding_pass_DA410.png")


# ------------------------------------------------------------------ e-ticket (Arnab Das, QX4P9L)
def make_eticket():
    image = Image.new("RGB", (900, 620), "white")
    draw = ImageDraw.Draw(image)

    draw.rectangle([0, 0, 900, 80], fill=NAVY)
    draw.text((30, 16), "DemoAir", font=font(FONT_BOLD, 42), fill="white")
    draw.text((470, 30), "E-TICKET ITINERARY RECEIPT", font=font(FONT_BOLD, 22), fill="white")

    field(draw, 30, 105, "BOOKING REFERENCE", "QX4P9L")
    field(draw, 330, 105, "PASSENGER", "DAS/ARNAB")
    field(draw, 650, 105, "STATUS", "CONFIRMED", 26)

    draw.rectangle([30, 190, 870, 235], fill=LIGHT)
    for x, title in [(40, "FLIGHT"), (160, "FROM"), (380, "TO"), (600, "DATE"), (770, "DEP.")]:
        draw.text((x, 202), title, font=font(FONT_BOLD, 16), fill=NAVY)

    row_font = font(FONT_REGULAR, 22)
    draw.text((40, 255), "DA102", font=font(FONT_BOLD, 22), fill=DARK)
    draw.text((160, 255), "Delhi (DEL)", font=row_font, fill=DARK)
    draw.text((380, 255), "Kolkata (CCU)", font=row_font, fill=DARK)
    draw.text((600, 255), "05 Dec 2026", font=row_font, fill=DARK)
    draw.text((770, 255), "11:15", font=row_font, fill=DARK)

    field(draw, 30, 340, "CABIN", "Economy", 26)
    field(draw, 230, 340, "SEAT", "17C", 26)
    field(draw, 400, 340, "CHECKED BAGGAGE", "1 x 15 kg", 26)
    field(draw, 680, 340, "TERMINAL", "T3", 26)

    draw.line([(30, 440), (870, 440)], fill=GREY, width=1)
    draw.text((30, 455), "Online check-in opens 48 hours before departure.", font=font(FONT_REGULAR, 16), fill=DARK)
    draw.text((30, 482), "Please arrive at the airport at least 90 minutes before departure.", font=font(FONT_REGULAR, 16), fill=DARK)
    barcode(draw, 560, 520, 300, 55, seed=102)

    footer(draw, 30, 590)
    image.save(OUT_DIR / "eticket_DA102.png")


# ------------------------------------------------------------------ unrelated image (cafe receipt)
def make_receipt():
    image = Image.new("RGB", (460, 640), (250, 248, 240))
    draw = ImageDraw.Draw(image)
    mono = font(FONT_MONO, 20)

    draw.text((95, 25), "CHAI CORNER", font=font(FONT_BOLD, 34), fill=DARK)
    draw.text((115, 70), "Main Street, Sample Town", font=font(FONT_REGULAR, 15), fill=GREY)
    draw.line([(30, 110), (430, 110)], fill=GREY, width=1)

    lines = [
        ("Masala chai", "2 x 40", "80.00"),
        ("Veg sandwich", "1 x 90", "90.00"),
        ("Samosa", "2 x 25", "50.00"),
    ]
    y = 130
    for name, quantity, amount in lines:
        draw.text((30, y), name, font=mono, fill=DARK)
        draw.text((30, y + 26), f"  {quantity}", font=font(FONT_MONO, 16), fill=GREY)
        draw.text((330, y), amount, font=mono, fill=DARK)
        y += 70

    draw.line([(30, y + 5), (430, y + 5)], fill=GREY, width=1)
    draw.text((30, y + 20), "TOTAL", font=font(FONT_MONO, 24), fill=DARK)
    draw.text((310, y + 20), "220.00", font=font(FONT_MONO, 24), fill=DARK)
    draw.text((30, y + 70), "Paid by UPI", font=mono, fill=GREY)
    draw.text((120, y + 130), "Thank you! Visit again", font=font(FONT_REGULAR, 16), fill=GREY)
    draw.text((30, 610), "FICTIONAL SAMPLE - demo project", font=font(FONT_REGULAR, 12), fill=GREY)
    image.save(OUT_DIR / "receipt_unrelated.png")


if __name__ == "__main__":
    make_boarding_pass()
    make_eticket()
    make_receipt()
    for path in sorted(OUT_DIR.glob("*.png")):
        with Image.open(path) as img:
            print(f"{path.name}: {img.size[0]}x{img.size[1]}")
