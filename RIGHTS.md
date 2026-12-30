# Rights and dependencies for the RC6 experiment

Source base is Notbazz12/forge-ii-community v0.1.0-rc5, commit b9c5944327132f395ca6f97450a8e892ac18efaf (GPL-3.0-or-later). Preserve LICENSE and THIRD_PARTY_NOTICES.md. Original RC5 images are unchanged. Local changes to community.py and parametric_runner.py, new photo.py, badge.py, test_photo.py and documentation are offered under the same terms for review. Supply corresponding source and keep notices when distributing. No external software is bundled.

| External software | Tested version | Source and terms | Use |
|---|---|---|---|
| Blender | 5.2.3 LTS | https://www.blender.org/about/license/ GPL-3.0-or-later | Carbon, UV, PBR, export and reimport |
| CPython | 3.12 | https://docs.python.org/3/license.html PSF license | Optional photo step and tests |
| Pillow | 13.0.0 | https://github.com/python-pillow/Pillow MIT-CMU | Image decoding and filters |
| NumPy | 2.5.5 | https://numpy.org/doc/stable/license.html BSD-3-Clause plus 0BSD, MIT, Zlib and CC0-1.0 notices per installed metadata | External image calculations |
| Sculta CLI | 0.6.0 | https://github.com/wrong-nebula/sculta/blob/v0.6.0/LICENSE MIT | Optional local OBJ geometry only |

If redistributing external packages separately retain their license and attribution files, including bundled library notices and applicable source obligations. This archive contains none of their binaries, model weights or training data. Sculta Windows x86-64 upstream ZIP SHA-256 0467e5962d864999de5ab58f8b05f6f985e385308d80cd35a3e6652e7548efba. The hosted workbench and MCP are not used.

## Evaluation only, outside the source ZIP

The following images and their modified versions in the local review (cropping, masks, resizing and comparison layouts) are credited under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Keep the same license, attribution, modification note and source links for adaptations. No endorsement implied.

- [Sudadera urban](https://commons.wikimedia.org/wiki/File:Sudadera_urban.jpg) by Davidcanogomez.
- [Cargo pants 001](https://commons.wikimedia.org/wiki/File:Cargo_pants_001.jpg) by Ocdp.

The two-object negative and rounded pouch test drawings are original geometric fixtures. psutil 7.2.2 (BSD-3-Clause) was used only by the external local measurement harness. No test photos, private harness, reviews or generated models are part of the code archive.

## Local polish changes

New isolate.py and adaptations to photo.py, community.py, parametric_runner.py, cloth.py and carbon_garment_v1_1.py use GPL-3.0-or-later. RC6 source ZIP SHA-256 03e5416833789ad4d2ed90d06e7885873601310f8504e903d0c8ebdbeb48148f.

Optional OpenCV 4.13.0 (Apache-2.0) through opencv-python-headless 4.13.0.92 (wrapper MIT, Olli-Pekka Heinisuo). External installation only. [Upstream](https://github.com/opencv/opencv/tree/4.13.0), [wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/), [GrabCut](https://docs.opencv.org/4.13.0/d8/d83/tutorial_py_grabcut.html). Verified Windows cp37-abi3 x64 wheel SHA-256 77a82fe35ddcec0f62c15f2ba8a12ecc2ed4207c17b0902c7a3151ae29f37fb6. Keep the Python distribution's LICENSE.txt and LICENSE-3RD-PARTY.txt, including all codec notices and corresponding source obligations if redistributing it. No wheel, DLL, OpenCV data or weights are redistributed here.

Additional local evaluation images from Wikimedia Commons, excluded from the code package. The evaluation sheets resize, crop, annotate and compare masks. Retain these credits, changes and source links. Adaptations are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) where applicable.
- [Blackpack-001](https://commons.wikimedia.org/wiki/File:Blackpack-001.jpg) by Kent Madsen, CC BY-SA 4.0.
- [Backpack-1](https://commons.wikimedia.org/wiki/File:Backpack-1.jpg) by Wikisafar, CC BY-SA 4.0.
- [Backpack 1 2013-08-04](https://commons.wikimedia.org/wiki/File:Backpack_1_2013-08-04.jpg) by FASTILY, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), oriented and resized.
- [Jean jacket](https://commons.wikimedia.org/wiki/File:Jean_jacket.jpg) by NikosLikomitros, [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## Local OpenPack experiment

Based on RC6 Polish SHA-256 72681d45052572625bb849075fb945041fe502a5b6835d4f3df659ad6f18866a. Changes to photo.py, community.py, parametric_runner.py and carbon_backpack_v1_1.py plus open_shell.py, pack_review.py and opening_hint.py are covered by GPL-3.0-or-later. Same dependencies, no new weights. Documentation and ignore rules updated. The existing brand images are RC5 only.

The local comparison uses resized, oriented and masked reference images. They are excluded from the software ZIP. Keep credits and links for any adaptations. The local comparison sheet uses [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), with source works under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) unless specified. No endorsement implied.

- [Kameraryggsäck](https://commons.wikimedia.org/wiki/File:Kameraryggs%C3%A4ck.jpg) by Tommy Halvarsson.
- [Peak Design Everyday Backpack 30 L 2](https://commons.wikimedia.org/wiki/File:Peak_Design_Everyday_Backpack_30_L_2.jpg) by Moktarama, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- [Benro Ranger Pro 400N 2](https://commons.wikimedia.org/wiki/File:Benro_Ranger_Pro_400N_2.jpg) and [rear view](https://commons.wikimedia.org/wiki/File:Benro_Ranger_Pro_400N_2b.jpg) by Dalibor Johánek.
- [Rucksack Lowepro DryZone 200 01 12](https://commons.wikimedia.org/wiki/File:Rucksack_Lowepro_DryZone_200_01_12.jpg) by Хрюша.
- Additional hanging backpack by FASTILY credited above.

## Fold experiment
Derived from OpenPack aea43748dbe11ea67e4bf4b7050abb17342be346fd826d81ff147119d14e187d. Same GPL-3.0-or-later terms and dependencies. Masked lid color is photo-derived. Preserve attribution and share-alike terms for adapted assets. No evaluation images or generated models included.

## RC7 Volume
Local experimental adaptation of Fold fbe28309d29bcc90c5ab44d316e7933bcf4878643c8466201622c47e6d829c92 under GPL-3.0-or-later. Same dependencies. Procedural textile maps replace photo projection. Harbor is an existing Community drawing. No evaluation assets included.
