from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageOps


@lru_cache(4)
def backdrop(palette):
    colors = {"sand": ("#93735c", "#ffead3"), "slate": ("#294b60", "#c3dfda")}
    top, bottom = colors[palette]
    gradient = Image.linear_gradient("L").resize((1080, 1080))
    bg = ImageOps.colorize(gradient, top, bottom)
    shadow = Image.new("L", bg.size)
    ImageDraw.Draw(shadow).ellipse((310, 970, 750, 1027), 100)
    bg.paste("#142331", (0, 0, *bg.size), shadow.filter(ImageFilter.GaussianBlur(24)))
    return bg


@lru_cache(49)
def plate(folder, k, palette, detail):
    path = folder / f"body{k:02}.png"
    with Image.open(path) as raw:
        if palette == "legacy":
            body = raw.convert("RGB")
        else:
            if raw.mode != "RGBA" or raw.getextrema()[3] != (0, 255):
                raise ValueError(f"Expected a transparent character in {path}")
            body = backdrop(palette).copy()
            body.paste(raw, mask=raw.getchannel("A"))
    if detail:
        with Image.open(folder / f"hand{k:02}.png") as raw:
            if palette != "legacy" and (raw.mode != "RGBA" or raw.getextrema()[3] != (0, 255)):
                raise ValueError(f"Empty or opaque detail at pose {k}")
            hand = Image.new("RGB", raw.size, "#b99b80" if palette == "sand" else "#7c999c")
            hand.paste(raw, mask=raw.getchannel("A") if "A" in raw.getbands() else None)
        hand = hand.resize((232, 232), Image.Resampling.LANCZOS)
        mask = Image.new("L", hand.size)
        ImageDraw.Draw(mask).ellipse((0, 0, 231, 231), 255)
        ImageDraw.Draw(body).ellipse((681, 78, 925, 322), fill="#102738")
        body.paste(hand, (687, 84), mask)
    return body
