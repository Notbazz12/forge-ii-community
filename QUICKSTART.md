Run the README example with a new output directory. Change hoodie_jacket to field_jacket, civil_backpack, utility_pouch, cargo_pants or track_pants with a matching front PNG. Append --depth 0.35 to set depth/width. Run python tests.py output with Python 3.12. Inspect all meshes visually.


Backpack example

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P community.py -- civil_backpack examples/harbor.png harbor-output
python tests.py harbor-output
python verify.py harbor-output
```
