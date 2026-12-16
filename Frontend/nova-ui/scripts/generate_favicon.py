"""Rasterize the simple NOVOCAINE emblem for legacy browser icon sizes."""

from pathlib import Path

from PIL import Image, ImageDraw


OUTPUT = Path(__file__).resolve().parents[1] / "public"
SCALE = 16
SIZE = 64 * SCALE


def point(x, y):
    return round(x * SCALE), round(y * SCALE)


def curve(start, control1, control2, end):
    points = []
    for i in range(161):
        t = i / 160
        u = 1 - t
        x = u**3 * start[0] + 3 * u * u * t * control1[0] + 3 * u * t * t * control2[0] + t**3 * end[0]
        y = u**3 * start[1] + 3 * u * u * t * control1[1] + 3 * u * t * t * control2[1] + t**3 * end[1]
        points.append(point(x, y))
    return points


def stroke(draw, points, color, radius):
    width = round(radius * 2 * SCALE)
    draw.line(points, fill=color, width=width, joint="curve")
    for x, y in (points[0], points[-1]):
        r = radius * SCALE
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color)


def main():
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    background = Image.new("RGBA", (SIZE, SIZE))
    background_pixels = background.load()
    for y in range(SIZE):
        for x in range(SIZE):
            t = (x + y) / (2 * (SIZE - 1))
            background_pixels[x, y] = (
                round(29 * (1 - t) + 9 * t),
                round(13 * (1 - t) + 6 * t),
                round(43 * (1 - t) + 16 * t),
                255,
            )
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=13 * SCALE, fill=255)
    canvas.paste(background, (0, 0), mask)

    draw = ImageDraw.Draw(canvas)
    stroke(draw, curve((8, 39), (15, 21), (48, 13), (57, 22)), (139, 74, 200), 1.7)

    letter = [(17, 47), (17, 18), (24, 18), (41, 37), (41, 18), (48, 18), (48, 47), (41, 47), (24, 28), (24, 47)]
    letter_mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(letter_mask).polygon([point(x, y) for x, y in letter], fill=255)
    letter_image = Image.new("RGBA", (SIZE, SIZE))
    letter_pixels = letter_image.load()
    for y in range(SIZE):
        for x in range(SIZE):
            t = y / (SIZE - 1)
            letter_pixels[x, y] = (
                round(248 * (1 - t) + 185 * t),
                round(243 * (1 - t) + 150 * t),
                round(255 * (1 - t) + 229 * t),
                255,
            )
    canvas.paste(letter_image, (0, 0), letter_mask)

    stroke(ImageDraw.Draw(canvas), curve((7, 43), (18, 55), (46, 45), (58, 27)), (180, 92, 240), 2.1)

    for edge in (16, 32, 180):
        canvas.resize((edge, edge), Image.Resampling.LANCZOS).save(OUTPUT / f"favicon-{edge}.png", optimize=True)
    canvas.save(OUTPUT / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])


if __name__ == "__main__":
    main()
