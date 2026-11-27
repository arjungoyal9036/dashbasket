import argparse
import base64
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIRECTORY = PROJECT_ROOT / "frontend" / "public" / "images"
load_dotenv(PROJECT_ROOT / ".env")

IMAGES = {
    "hero-groceries": (
        "Premium editorial food photograph for a friendly Indian quick-commerce grocery "
        "brand. A reusable sage-green market tote filled with fresh golden mangoes, avocado, "
        "leafy greens, artisan sourdough and a clear glass milk bottle. Compose the tote and "
        "produce on the RIGHT half of a wide landscape frame, leaving clean pale-lime negative "
        "space on the LEFT. Soft morning sunshine, refined natural shadows, a subtle peach "
        "accent, modern art direction, realistic high-quality food photography. No text, logo, "
        "watermark, border, collage, or lettering."
    ),
    "alphonso-mangoes": (
        "Square studio food photograph of two ripe golden Alphonso mangoes with a soft blush, "
        "one cut open to reveal rich orange flesh. Warm pale cream backdrop, soft natural "
        "window light, beautiful realistic detail, gentle shadow, centered composition. No "
        "text, logo, watermark, label, or packaging."
    ),
    "avocado": (
        "Square studio food photograph of one ripe Hass avocado and one half with a round "
        "brown pit, deep green pebbled skin and pale-green flesh. Muted sage backdrop, soft "
        "natural daylight, realistic detail, gentle shadow, centered composition. No text, "
        "logo, watermark, label, or packaging."
    ),
    "farm-milk": (
        "Square premium grocery product photograph of a clear glass bottle filled with fresh "
        "white milk beside a small glass of milk. Cool pale blue-white backdrop, clean soft "
        "morning light, realistic reflections, centered composition. No text, logo, watermark, "
        "label, or packaging."
    ),
    "sourdough": (
        "Square bakery product photograph of a rustic golden sourdough loaf with a crisp "
        "flour-dusted crust and one slice showing its airy crumb. Warm light-beige backdrop, "
        "soft morning bakery light, realistic detail, gentle shadow, centered composition. No "
        "text, logo, watermark, label, or packaging."
    ),
    "blueberries": (
        "Square studio food photograph of a small cluster of fresh deep-blue blueberries with "
        "natural bloom and a few green leaves. Muted lavender-cream backdrop, soft daylight, "
        "realistic delicate detail, gentle shadow, centered composition. No text, logo, "
        "watermark, label, or packaging."
    ),
    "spinach": (
        "Square studio food photograph of a neat bunch of vivid fresh baby spinach leaves, "
        "visible natural texture and tiny water droplets. Pale sage backdrop, soft daylight, "
        "realistic detail, gentle shadow, centered composition. No text, logo, watermark, "
        "label, or packaging."
    ),
    "free-range-eggs": (
        "Square premium farm-grocery photograph of six clean brown free-range eggs in a simple "
        "natural cardboard carton. Warm pale cream surface, soft morning window light, "
        "realistic shell detail and gentle shadow, centered composition. No text, logo, "
        "watermark, label, or lettering."
    ),
    "chocolate-cookies": (
        "Square bakery food photograph of three golden chocolate-chip cookies, one broken open "
        "to reveal rich chocolate chips. Warm light-cocoa backdrop, soft natural light, "
        "realistic baked texture, gentle shadow, centered composition. No text, logo, "
        "watermark, label, or packaging."
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate DashBasket website images using the OpenAI Images API."
    )
    parser.add_argument(
        "--only",
        nargs="+",
        choices=sorted(IMAGES),
        help="Generate selected images instead of the full set.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace generated images that already exist.",
    )
    args = parser.parse_args()

    if not os.environ.get("OPENAI_API_KEY", "").strip():
        parser.error(
            "OPENAI_API_KEY is empty. Add a valid, rotated key to the project .env file."
        )

    from openai import OpenAI, RateLimitError

    client = OpenAI()
    model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    for name in args.only or IMAGES:
        image_path = OUTPUT_DIRECTORY / f"{name}.png"
        if image_path.exists() and not args.overwrite:
            print(f"Keeping existing {image_path.name}; use --overwrite to replace it.")
            continue

        print(f"Generating {image_path.name} with {model}...")
        try:
            result = client.images.generate(
                model=model,
                prompt=IMAGES[name],
                size="1536x1024" if name == "hero-groceries" else "1024x1024",
                quality="medium",
                output_format="png",
            )
        except RateLimitError as error:
            raise SystemExit(
                f"Image generation stopped at {name}: the OpenAI API has no "
                "remaining image credits. Add API credits and rerun this script; "
                "already generated PNGs will be skipped."
            ) from error
        image_data = result.data[0].b64_json
        if not image_data:
            raise RuntimeError(f"Image generation returned no image data for {name}.")
        image_path.write_bytes(base64.b64decode(image_data))
        print(f"Saved {image_path}")


if __name__ == "__main__":
    main()
