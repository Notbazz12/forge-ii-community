# Civil backpack review · RC7 experimental

For a photo of one civilian backpack, select an unobstructed view. Start from the extracted folder with Blender on PATH and the separate Python environment described below. Prefer JPEG or opaque PNG. Replace REVIEW_CODE with the code printed by prepare.

```sh
python photo.py prepare bag.jpg review --grabcut
python photo.py inspect-pack review
```

Inspect preview.png, cutout.png and the original. The optional CPU hint looks for a continuous bright return on three sides of a dark aperture. It can confuse a pocket or printed graphic with a lining. When offered, check opening-preview.png for the outline and sample dot. The hint never identifies a main compartment. If only a pocket is open or the view is unclear, obtain another view. Only use images you can adapt. Panel regions supply colors and proportions. Inspect and remove contents from the annotation where possible.

For an open main compartment, draw panels.png at cutout.png resolution on opaque black. Mark the visible mouth in pure red, displaced lid in pure green and visible outer gusset in pure blue. Use one contiguous, roughly star-shaped region for each of the first two. Exclude contents from the lid. Sample exposed lining inside red using fractions from the upper left. Replace X Y with those fractions.

```sh
python photo.py generate review civil_backpack result --confirm REVIEW_CODE --pack-state open --compartment main --panels panels.png --lining X Y
python tests.py result
python verify.py result
```

For confirmed closed bags use --pack-state closed alone after the code. Omitted state and pocket-only evidence stop generation. Direct PNG mode remains unchanged. For a closed bag with a visible pocket supply --pocket LEFT TOP RIGHT BOTTOM in normalized cutout coordinates. Use --front LEFT TOP RIGHT BOTTOM for the front face in the same coordinate space. Use --features with one or more observed elements (handle, pair for shoulder straps, drop for a loose strap, tab for a fabric retainer). Omitting pocket preserves the legacy closed route. Do not request hidden features.

Carbon uses approximate sections. Upward and right-hand covers only. The rear, wall thickness, depth, pose, seams, strap routing and hinge are estimates. These are nonfunctional art props. No photographic texture projection. Inspect all views for overlapping panels and stiff surfaces. This experiment is unsuitable for release.

# Quickstart

[Download public RC5 for the original PNG workflow](https://github.com/Notbazz12/forge-ii-community/releases/download/v0.1.0-rc5/NBZ-Forge-II-Community-v0.1.0-rc5.zip). Photo review and Sculta require this experimental RC6 source tree.

## Original PNG command

Run the README example with a new output directory. Change hoodie_jacket to field_jacket, civil_backpack, utility_pouch, cargo_pants or track_pants with a matching front PNG. Append --depth 0.35 to set depth/width. Run python tests.py output with Python 3.12. Inspect all meshes visually.


Backpack example

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P community.py -- civil_backpack examples/harbor.png harbor-output
python tests.py harbor-output
python verify.py harbor-output
```

## Optional local photo review

Use Python 3.12 with Pillow 13.0.0 and NumPy 2.5.5 in a separate environment. The original Blender command needs neither external package. From this folder, put a front-facing JPEG or opaque PNG of one object on a plain contrasting background in photo.jpg. Maximum 20 megapixels. Keep all edges inside the frame.

```sh
python photo.py prepare photo.jpg review
```

Open review/preview.png. Compare the original crop on the left with the white foreground mask and the cutout. Check cuffs, straps, gaps and shadows. If uncertain, stop. Use fresh folders to retry. Crop coordinates are left, top, right, bottom in upright pixels. Alternatively paint a full-size black PNG with only the intended object in white. The original stays unchanged.

```sh
python photo.py prepare photo.jpg retry --crop 30 20 720 920
python photo.py prepare photo.jpg corrected --mask manual.png
```

After visual approval, substitute the review folder you inspected and its printed code below. Select the matching family manually. Blender must be on PATH, or add --blender with the full path to your trusted executable.

```sh
python photo.py generate review hoodie_jacket output --confirm REVIEW_CODE
python tests.py output
python verify.py output
python test_photo.py
```

The code binds the preview to its files to catch accidental edits. It does not authenticate the reviewer. Keep reviews, originals and outputs private. This border-color heuristic rejects many crowded or cropped views. Touching objects, patterned backgrounds, light fabrics and shadows may confuse it. There is no semantic recognition. The cutout controls proportions and median color, not exact shape or fabric texture.

## Optional Sculta experiment

Use only the [official local v0.6.0 CLI](https://github.com/wrong-nebula/sculta/releases/tag/v0.6.0). Verify the vendor checksum before extraction. Supply the trusted executable path explicitly. The following example uses a separately reviewed pouch.

```sh
python photo.py generate pouch-review utility_pouch pouch-output --confirm REVIEW_CODE --sculta "C:/tools/sculta.exe"
```

A fixed, decorative 32 mm plaque is generated locally via OBJ. No material travels through OBJ. Blender seats the plaque, projects UVs and supplies polymer PBR before export. Check trace.component in result.json for carbon-only, carbon-fallback or sculta-0.6.0-obj+blender-pbr. If the CLI is unavailable, mismatched or geometry is rejected, the default pouch is used. On export failures or poor appearance discard that run and repeat without --sculta in a new folder. Prefer the standard route unless the decoration is wanted. No general quality improvement is claimed.


## RC6 polish preview

For centered items on a busy background, optionally install the [headless OpenCV wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) in the external Python environment used by photo.py. Use Python 3.12 and NumPy 2.x. The Windows x64 wheel is 40,070,414 bytes. No model download is needed.

```sh
python -m pip install opencv-python-headless==4.13.0.92
python photo.py prepare photo.jpg checked --grabcut
```

This chooses border separation for nearly uniform borders and CPU GrabCut otherwise. Inspect checked/preview.png. For multiple items, crop around just one using --crop X0 Y0 X1 Y1 together with --grabcut. For clipped garments use another complete photo. For other failures use --mask instead of --grabcut. Never accept a missing sleeve or attached background. Use a fresh directory on each attempt.

```sh
python photo.py generate checked hoodie_jacket model --confirm REVIEW_CODE
python tests.py model
python verify.py model
```

Use the printed code only after reviewing that specific mask. This route passes --fit-photo to community.py. It fits symmetric upper garments using 20 horizontal spans, limited sleeve reach, cuff angle, hem width, hood rise and overall height. It samples garment color and adjusts textile sheen. A pose is still a template. Hidden surfaces, asymmetric features, exact texture, dimensions and fit are unknown. The plain community.py command without --fit-photo retains legacy geometry. Sculta remains optional and unchanged. Avoid sharing local input files, logs or review folders.
