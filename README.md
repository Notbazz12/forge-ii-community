# NBZ Forge II Community

![RC5 hoodie, cargo pants and Harbor backpack](docs/images/cover.png)

[**Download RC6 Polish ZIP**](https://github.com/Notbazz12/forge-ii-community/releases/download/v0.1.0-rc6/NBZ-Forge-II-RC6-polish.zip) · [**Download RC5 ZIP**](https://github.com/Notbazz12/forge-ii-community/releases/download/v0.1.0-rc5/NBZ-Forge-II-Community-v0.1.0-rc5.zip) · [**Quickstart**](QUICKSTART.md)

**RC6 Polish prerelease** · Local generation in Blender · Six civilian asset families

Turn a front silhouette into an editable 3D garment or bag. Choose the family yourself, then give Forge a single PNG. Open the BLEND to adjust seams, pockets and materials, or inspect the three levels of detail in a GLB viewer.

## RC6 Polish

Run locally on CPU with Blender. Start with one front-facing item, choose its family manually and check the assisted cutout before generation. The photo workflow needs separate Python dependencies listed in the quickstart.

In our hoodie test the sleeves sat closer to the torso and the hood sat lower. On the cargo reference the mask separated the door from the trousers and lower-leg alignment improved, while upper alignment regressed.

Expect manual editing. Busy backgrounds can break the mask. Hidden surfaces are estimated and open backpacks are unvalidated. This is an experimental template-based tool with no universal photo reconstruction or commercial quality guarantee.

## Optional photo input

Optional CPU GrabCut handles some complex backgrounds. Reviewed upper garments use the measured sleeve envelope. Use the [photo review workflow](QUICKSTART.md) to isolate one item from a JPEG or PNG before choosing a family. You must inspect the mask and confirm it. For a small decorative plaque on a utility pouch, you can opt into the local Sculta CLI. Neither option is required for the original PNG command. All illustrations below document RC5.

## Make your first hoodie

![Hoodie input on white, rendered front and side views](docs/images/start.png)

**1. Prepare the drawing.** Start with [hoodie.png](hoodie.png). For your own drawing, center one isolated front silhouette on white. Forge measures proportions, a 20-row width profile and median color. It estimates depth.

**2. Generate locally.** Install [Blender](https://www.blender.org/download/) separately. We tested 5.2.3. Extract the ZIP into a writable folder and run this command there with Blender on PATH. CPU works. Generation needs no pip packages, model weights, accounts or external services.

```sh

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P community.py -- hoodie_jacket hoodie.png output

```



**3. Check the side view.** Open `output/hoodie_jacket_reference.blend` and inspect sleeve fit and pocket depth. Import `output/hoodie_jacket_reference_lod0.glb` to check the detailed export. Use a fresh output folder for each run.

## Choose a family

![Six civilian garments and bags with their CLI family names](docs/images/collection.png)

Each caption gives the exact family argument. Pair it with the corresponding drawing in [examples](examples/). The blue backpack uses [harbor.png](examples/harbor.png) with `civil_backpack`. See the [quickstart](QUICKSTART.md) for the command and depth control.

## What changed in RC5

![Community RC4 on the left and RC5 on the right, matching shoulder and cargo pocket views](docs/images/comparison.png)

The hoodie sleeve now shares vertices with the torso at the armhole. The cargo pocket follows the thigh more closely, with a separate flap. The fabric sheen picks up the garment color. In these examples the detailed hoodie fell from 46,468 to 31,676 triangles. The cargo pants rose from 14,064 to 16,772.

All model views here are Blender renders of reimported Community LOD0 GLBs. The comparison uses the same camera and lighting for each pair.

## Where to expect manual edits

Forge uses procedural geometry and textile maps. It cannot recognize a family automatically, recover hidden details or reconstruct a photograph exactly. Check seams, overlaps and reduced meshes before use. These static art assets have no rig, cloth simulation or physical sewing patterns.

## Check your export

With Python 3.12, run the following from the extracted folder. The checks cover file integrity, geometry and packed materials. Inspect the result visually too.

```sh
python tests.py output
python verify.py output
```

[Architecture](ARCHITECTURE.md) · [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Support the project



[Support NBZ via PayPal.Me](https://paypal.me/FelipeGomex) if you would like to help maintain and develop the project. Donations are voluntary. No payment is required and no benefits are promised.



## License



GPL-3.0-or-later. See [LICENSE](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).

