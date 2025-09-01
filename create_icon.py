from PIL import Image, ImageDraw

def create_icon():
    width, height = 64, 64
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Draw a simple network symbol (a circle with lines)
    draw.ellipse((10, 10, 54, 54), outline="white", width=4)
    draw.line((32, 10, 32, 54), fill="white", width=4)
    draw.line((10, 32, 54, 32), fill="white", width=4)

    image.save("icon.png")

if __name__ == "__main__":
    create_icon()
