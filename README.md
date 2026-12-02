# sky-blog-images

Featured images for skydesigners.lk blog articles. Public so the CMS and WhatsApp can load them.

- `images/<yyyy>/<mm>/<slug>-v<n>.png`: published images. Never overwrite or delete one; a revision is a new `-v<n>`.
- `render/<yyyy>-<mm>-<slug>-v<n>.json`: a spec dropped here (by n8n, from the Drive folder "Images to host") is rendered by the
  "Render featured images" GitHub Action with `tools/build_post.py` (the approved Sky design with five layouts: panel, stat, grid, split, center; 1200x675 @2x) into `images/`, then removed.
  A spec whose image already exists becomes `.exists`; a broken spec becomes `.error`.

## Josh's character poses
- `assets/character/<name>.png`: cut-out poses used by thumbnails (`"character": "<name>"`). Contact sheet: `previews/character-poses.jpg`.
- New poses are made unattended by the "Make character poses" Action (`tools/make_poses.py`, Nano Banana via the Gemini API and/or ChatGPT's GPT Image via the OpenAI API; needs the `GEMINI_API_KEY` or `OPENAI_API_KEY` repo secret) from `assets/character/poses.json` and from sheet Image Specs rows named `pose-<name>`. A pose is made once and never overwritten; a thumbnail that names a missing pose waits for it.
