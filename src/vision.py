"""Helpers for sending images to a vision model."""

import base64
import io

from PIL import Image, ImageOps

# Larger images cost more tokens and take longer to upload. 1280 pixels on the longest side
# is still sharp enough to read the text on a boarding pass.
MAX_SIDE = 1280


def prepare_image(path, max_side=MAX_SIDE):
    """Open an image, fix its rotation, remove transparency and shrink it if it is large.

    path can be a file path or a PIL image (Gradio can give either).
    """
    image = path if isinstance(path, Image.Image) else Image.open(path)

    # Phone photos often store the rotation in the EXIF data instead of rotating the pixels
    image = ImageOps.exif_transpose(image)

    # JPEG has no transparency, so transparent areas are placed on a white background
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, "white")
        background.paste(image, mask=image.split()[-1])
        image = background
    else:
        image = image.convert("RGB")

    if max(image.size) > max_side:
        image.thumbnail((max_side, max_side))  # keeps the aspect ratio
    return image


def image_to_data_url(path, max_side=MAX_SIDE, quality=90):
    """Turn an image into a base64 'data URL' that can be put inside the chat message."""
    image = prepare_image(path, max_side)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


# Used when the vision model cannot call tools (for example the one I use on Ollama).
# The vision model only copies what it sees, and the chat model does the rest.
READ_IMAGE_PROMPT = (
    "Copy all text and codes that you can see in this image, exactly as they are printed: "
    "names, booking reference, flight number, route, date, times, seat, gate. "
    "After that, write one line that starts with 'Document type:' and says what kind of "
    "document or picture this is. Do not add anything that is not in the image."
)


def read_image_text(client, model, image_paths, prompt=READ_IMAGE_PROMPT):
    """Ask a vision model to write out the text of one or more images, without tools."""
    content = [{"type": "text", "text": prompt}]
    for image_path in image_paths:
        content.append({"type": "image_url", "image_url": {"url": image_to_data_url(image_path)}})

    response = client.chat.completions.create(model=model, messages=[{"role": "user", "content": content}])
    return (response.choices[0].message.content or "").strip()
