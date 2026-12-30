joins.py connects the upper panels before smoothing, then fits trim and cargo panels after draping. The generator fits procedural geometry to a relaxed pose. UV bands remain on the first layer and PBR material nodes use their own texture coordinates. The glTF exporter stores a material-specific sheen tint.

panels.py joins the two leg grids at their shared crotch and shapes the pelvis. The fitting step runs before mesh reduction. The Carbon geometry kit welds shared boundaries and recalculates normals. Topstitching is fitted last. Counts in reimport_all_lods refer to the actual GLBs.

community.py measures the silhouette and supplies editable colors. parametric_spec creates a recipe. parametric_runner invokes Carbon V1.1 builders and the shared bmesh kit, then exports and reopens three GLBs and a BLEND.

cloth.py generates deterministic material maps locally and projects a second UV layer by dominant face axis. The Carbon layer remains available. Filters, shadows and seams may look different across viewers.

Tailoring runs after smoothing and before the second UV projection. It tests multiple reduction ratios, retaining the detailed piece if all candidates exceed the surface limits. Thread geometry is generated last by front-facing ray casts and retained across all LODs.
