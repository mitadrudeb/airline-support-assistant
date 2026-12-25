"""Preparing images before they are sent to a model."""

from PIL import Image

from src.vision import image_to_data_url, prepare_image


def test_large_image_is_made_smaller():
    image = prepare_image(Image.new("RGB", (4000, 2000)))
    assert image.size == (1280, 640)


def test_transparent_areas_become_white():
    image = prepare_image(Image.new("RGBA", (10, 10), (0, 0, 0, 0)))
    assert image.mode == "RGB" and image.getpixel((0, 0)) == (255, 255, 255)


def test_data_url():
    assert image_to_data_url(Image.new("RGB", (10, 10))).startswith("data:image/jpeg;base64,")
