"""Hero photos for the WhatsApp Channel News posts.

For every news/requests/<name>.json without a news/photos/<name>.jpg, make the photo:
  {"prompt": "...", "aspect": "1:1" | "3:4" | "16:9"}   -> generated (Gemini first, OpenAI fallback)
  {"url": "https://..."}                                  -> downloaded (e.g. a stock or ElevenLabs image)
An existing photo is never overwritten. Keys go only in request headers, never printed.
"""
import base64, io, json, os, pathlib, sys, time, urllib.error, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import make_poses as mp
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
REQ, OUT = ROOT / "news" / "requests", ROOT / "news" / "photos"
STYLE = (" Photorealistic editorial photo, real camera, natural light from one direction, believable depth of field, "
         "no text, no letters, no logos, no watermark.")


def todo():
    return [p for p in sorted(REQ.glob("*.json")) if not (OUT / f"{p.stem}.jpg").exists()]


def gemini(key, model, prompt, aspect):
    body = {"contents": [{"parts": [{"text": prompt + STYLE}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}}}
    for attempt in range(3):
        try:
            res = mp.call(f"models/{model}:generateContent", body, key)
            for c in res.get("candidates", []):
                for p in c.get("content", {}).get("parts", []):
                    d = p.get("inlineData") or p.get("inline_data")
                    if d and d.get("data"):
                        return base64.b64decode(d["data"])
            print("no image returned:", json.dumps(res)[:300])
        except urllib.error.HTTPError as e:
            print("Gemini error", e.code, e.read().decode()[:300])
            if e.code not in (429, 500, 503):
                return None
        time.sleep(20 * (attempt + 1))


def openai(key, model, prompt, aspect):
    size = {"1:1": "1024x1024", "3:4": "1024x1536", "16:9": "1536x1024"}.get(aspect, "1024x1024")
    body = json.dumps({"model": model, "prompt": prompt + STYLE, "size": size, "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=300).read())["data"][0]
        return base64.b64decode(d["b64_json"]) if d.get("b64_json") else urllib.request.urlopen(d["url"], timeout=120).read()
    except urllib.error.HTTPError as e:
        print("OpenAI error", e.code, e.read().decode()[:300])


def main():
    items = todo()
    if not items:
        print("nothing to make"); return
    OUT.mkdir(parents=True, exist_ok=True)
    key, okey = os.environ.get("GEMINI_API_KEY", ""), os.environ.get("OPENAI_API_KEY", "")
    model = omodel = None
    for p in items:
        spec = json.loads(p.read_text())
        raw = None
        try:
            if spec.get("url"):
                req = urllib.request.Request(spec["url"], headers={"User-Agent": "Mozilla/5.0"})
                raw = urllib.request.urlopen(req, timeout=120).read()
            else:
                if key and model is None:
                    model = mp.pick_model(key); print("gemini model", model)
                if key:
                    raw = gemini(key, model, spec["prompt"], spec.get("aspect", "1:1"))
                if not raw and okey:
                    omodel = omodel or mp.openai_model(okey)
                    raw = openai(okey, omodel, spec["prompt"], spec.get("aspect", "1:1"))
        except Exception as e:
            print("error", p.stem, repr(e)[:300])
        if not raw:
            print("FAILED", p.stem); continue
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.save(OUT / f"{p.stem}.jpg", "JPEG", quality=90)
        print("made", p.stem, im.size)


if __name__ == "__main__":
    main()
