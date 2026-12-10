"""Make Josh's thumbnail character poses with Nano Banana (Gemini API), unattended, in the GitHub Action.

Where pose requests come from (a pose is only made once; an existing file is never overwritten):
  1. assets/character/poses.json  - the standing library: {"<name>": {"expression": "...", "gesture": "..."}}
  2. the sheet's Image Specs tab  - column A "pose-<name>", column B
     {"type":"pose","expression":"...","gesture":"..."}   (written by the 07:56 article run)

For each missing pose it sends the prompt pattern from thumbnail-style-kit.md plus Josh's existing
pose PNGs as identity references, then: upscale to 1100 px wide, light sharpen, +10% brightness,
slightly warmer, cut out with rembg isnet-general-use (alpha ramp 60-200), crop, and save
assets/character/<name>.png (+ the raw render in assets/character/raw/<name>.jpg for review).
It finally rebuilds previews/character-poses.jpg (a contact sheet of every pose).

Needs one repo secret: GEMINI_API_KEY (Nano Banana) or OPENAI_API_KEY (ChatGPT's GPT Image model). If both are set,
Gemini is used first and OpenAI is the fallback for any pose Gemini fails. Optional GEMINI_IMAGE_MODEL /
OPENAI_IMAGE_MODEL (default: the newest image model the key can use). Keys go only in request headers, never printed.
"""
import base64, csv, io, json, os, pathlib, re, sys, time, urllib.error, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
CHAR = ROOT / "assets" / "character"
API = "https://generativelanguage.googleapis.com/v1beta"
REFS = ["sceptical-phone", "pointing", "surprised-phone"]   # identity anchors (approved by Josh)
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")

PROMPT = ("Realistic high-resolution photo of this exact same man as in the reference photos (same face, same curly hair, "
          "moustache and short beard, same skin tone), chest-up, {expression}, {gesture}, plain black t-shirt, clean dark navy "
          "studio background, bright soft key light from the front-left, warm healthy glowing skin tone, cool blue rim light, "
          "natural skin texture, sharp focus, 85mm lens. Head and both shoulders fully in frame with space above the hair; "
          "both shoulders, both arms, hands and any prop fully inside the frame with empty background beyond them on both sides. No text, no logos, no watermark. One person only.")


def wanted():
    poses = json.loads((CHAR / "poses.json").read_text()) if (CHAR / "poses.json").exists() else {}
    url_file = ROOT / "tools" / "specs_url.txt"
    url = url_file.read_text().strip() if url_file.exists() else ""
    if url.startswith("https://"):
        try:
            rows = list(csv.reader(io.StringIO(urllib.request.urlopen(url, timeout=30).read().decode("utf-8"))))[1:]
            for r in rows:
                if len(r) >= 2 and r[0].strip().startswith("pose-"):
                    try:
                        spec = json.loads(r[1])
                        poses[r[0].strip()[5:]] = spec
                    except Exception as e:
                        print("bad pose spec", r[0], e)
        except Exception as e:
            print("sheet not read:", e)
    out = {}
    for n, p in poses.items():
        if not NAME.match(n) or not p.get("expression"):
            print("skipped pose", n); continue
        if not (CHAR / f"{n}.png").exists():
            out[n] = p
    return out


def call(path, body=None, key=""):
    req = urllib.request.Request(f"{API}/{path}", data=json.dumps(body).encode() if body else None,
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.loads(r.read())


def pick_model(key):
    if os.environ.get("GEMINI_IMAGE_MODEL"):
        return os.environ["GEMINI_IMAGE_MODEL"]
    models = call("models?pageSize=200", key=key).get("models", [])
    names = [m["name"].split("/")[-1] for m in models
             if "image" in m["name"] and "imagen" not in m["name"]
             and "generateContent" in m.get("supportedGenerationMethods", [])]
    if not names:
        raise SystemExit("no Gemini image model available for this key")
    def score(n):
        v = [int(x) for x in re.findall(r"\d+", n)]
        return ("pro" in n, "preview" not in n, v)
    return sorted(names, key=score)[-1]


def ref_parts():
    from PIL import Image
    parts = []
    for n in REFS:
        im = Image.open(CHAR / f"{n}.png").convert("RGBA")
        bg = Image.new("RGB", im.size, (22, 32, 72)); bg.paste(im, (0, 0), im)
        b = io.BytesIO(); bg.save(b, "JPEG", quality=90)
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}})
    return parts


def generate(key, model, prompt, refs):
    body = {"contents": [{"parts": [{"text": prompt}] + refs}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "3:2"}}}
    for attempt in range(3):
        try:
            res = call(f"models/{model}:generateContent", body, key)
            for c in res.get("candidates", []):
                for p in c.get("content", {}).get("parts", []):
                    d = p.get("inlineData") or p.get("inline_data")
                    if d and d.get("data"):
                        return base64.b64decode(d["data"])
            print("no image returned:", json.dumps(res)[:300])
        except urllib.error.HTTPError as e:
            print("API error", e.code, e.read().decode()[:300])
            if e.code not in (429, 500, 503):
                return None
        time.sleep(20 * (attempt + 1))
    return None


def openai_model(key):
    if os.environ.get("OPENAI_IMAGE_MODEL"):
        return os.environ["OPENAI_IMAGE_MODEL"]
    req = urllib.request.Request("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {key}"})
    ids = [m["id"] for m in json.loads(urllib.request.urlopen(req, timeout=60).read()).get("data", [])
           if m["id"].startswith("gpt-image") and not re.search(r"mini|\d{4}-\d{2}-\d{2}", m["id"])]
    if not ids:
        raise RuntimeError("no OpenAI image model available for this key")
    return sorted(ids, key=lambda n: [int(x) for x in re.findall(r"\d+", n)])[-1]


def openai_generate(key, model, prompt):
    import uuid
    from PIL import Image
    bnd = uuid.uuid4().hex
    body = io.BytesIO()
    def field(name, val):
        body.write(f'--{bnd}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode())
    for k, v in (("model", model), ("prompt", prompt), ("size", "1536x1024"), ("quality", "high"), ("n", "1")):
        field(k, v)
    for n in REFS:
        im = Image.open(CHAR / f"{n}.png").convert("RGBA")
        bg = Image.new("RGB", im.size, (22, 32, 72)); bg.paste(im, (0, 0), im)
        b = io.BytesIO(); bg.save(b, "PNG")
        body.write(f'--{bnd}\r\nContent-Disposition: form-data; name="image[]"; filename="{n}.png"\r\nContent-Type: image/png\r\n\r\n'.encode())
        body.write(b.getvalue()); body.write(b"\r\n")
    body.write(f"--{bnd}--\r\n".encode())
    req = urllib.request.Request("https://api.openai.com/v1/images/edits", data=body.getvalue(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": f"multipart/form-data; boundary={bnd}"})
    for attempt in range(3):
        try:
            res = json.loads(urllib.request.urlopen(req, timeout=300).read())
            d = (res.get("data") or [{}])[0]
            if d.get("b64_json"):
                return base64.b64decode(d["b64_json"])
            if d.get("url"):
                return urllib.request.urlopen(d["url"], timeout=120).read()
            print("no image returned:", json.dumps(res)[:300])
        except urllib.error.HTTPError as e:
            print("OpenAI error", e.code, e.read().decode()[:300])
            if e.code not in (429, 500, 503):
                return None
        time.sleep(20 * (attempt + 1))
    return None


def finish(raw_bytes, name):
    from PIL import Image, ImageEnhance, ImageFilter
    from rembg import new_session, remove
    global _session
    try:
        _session
    except NameError:
        _session = new_session("isnet-general-use")
    (CHAR / "raw").mkdir(exist_ok=True)
    im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    im.save(CHAR / "raw" / f"{name}.jpg", quality=92)
    w = 1100
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    im = ImageEnhance.Brightness(im).enhance(1.10)
    r, g, b = im.split()
    im = Image.merge("RGB", (r.point(lambda v: min(255, int(v * 1.03))), g, b.point(lambda v: int(v * 0.97))))
    cut = remove(im, session=_session)
    a = cut.getchannel("A").point(lambda v: 0 if v < 60 else 255 if v > 200 else int((v - 60) * 255 / 140))
    cut.putalpha(a)
    box = a.getbbox()
    if box:
        cut = cut.crop((0, box[1], cut.width, cut.height))   # keep full width, trim empty space above the hair
    cut.save(CHAR / f"{name}.png", optimize=True)


def contact_sheet():
    from PIL import Image, ImageDraw
    files = sorted(p for p in CHAR.glob("*.png"))
    if not files:
        return
    cw, ch, cols = 300, 330, 6
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, ch * rows), (16, 24, 56))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA"); im.thumbnail((cw - 20, ch - 40))
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(im, (x + (cw - im.width) // 2, y + ch - 30 - im.height), im)
        d.text((x + 10, y + ch - 24), f.stem, fill=(255, 212, 59))
    (ROOT / "previews").mkdir(exist_ok=True)
    sheet.save(ROOT / "previews" / "character-poses.jpg", quality=85)


def incoming():
    """Raw pose images dropped in assets/character/incoming/<name>.png|jpg (e.g. made in ChatGPT by hand).
    An upload with the name of an existing pose replaces it (a deliberate redo, e.g. the wider versions)."""
    d = CHAR / "incoming"
    return {f.stem: f for f in sorted(d.glob("*")) if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            and NAME.match(f.stem)} if d.exists() else {}


def main():
    inc = incoming()
    for name, f in inc.items():
        finish(f.read_bytes(), name); print("processed incoming", name)
    for f in inc.values():
        f.unlink()
    if inc:
        contact_sheet()
    todo = wanted()
    if not todo:
        print("no new poses"); return
    key = os.environ.get("GEMINI_API_KEY", "")
    okey = os.environ.get("OPENAI_API_KEY", "")
    if not key and not okey:
        print("no GEMINI_API_KEY or OPENAI_API_KEY secret; waiting poses:", ", ".join(todo)); return
    model = refs = omodel = None
    if key:
        model = pick_model(key); refs = ref_parts(); print("gemini model", model)
    if okey:
        try:
            omodel = openai_model(okey); print("openai model", omodel)
        except Exception as e:
            print("openai not usable:", e)
    print("poses to make:", len(todo))
    limit = int(os.environ.get("POSE_LIMIT", "60"))
    made = 0
    for name, p in list(todo.items())[:limit]:
        prompt = PROMPT.format(expression=p["expression"], gesture=p.get("gesture", "relaxed hands"))
        raw = generate(key, model, prompt, refs) if model else None
        if not raw and omodel:
            raw = openai_generate(okey, omodel, prompt)
        if raw:
            finish(raw, name); made += 1; print("made", name)
        else:
            print("failed", name)
    if made:
        contact_sheet()


if __name__ == "__main__":
    main()
