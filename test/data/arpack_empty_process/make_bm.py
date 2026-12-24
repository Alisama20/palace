"""Writes a 2D BoundaryMode case where process 1 has an element but owns no unknowns.
Run: python3 make_bm.py && mpirun -np 2 palace guide2d.json
"""
import json

NX, NY, HX, HY = 3, 3, 0.01, 0.005


def v(i, j):
    return j * (NX + 1) + i


quads = [[v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)]
         for j in range(NY) for i in range(NX)]
bdr = [[v(i, 0), v(i + 1, 0)] for i in range(NX)]
bdr += [[v(i + 1, NY), v(i, NY)] for i in range(NX)]
bdr += [[v(NX, j), v(NX, j + 1)] for j in range(NY)]
bdr += [[v(0, j + 1), v(0, j)] for j in range(NY)]
with open("guide2d.mesh", "w") as f:
    f.write("MFEM mesh v1.0\n\ndimension\n2\n\nelements\n%d\n" % len(quads))
    f.writelines("1 3 %s\n" % " ".join(map(str, q)) for q in quads)
    f.write("\nboundary\n%d\n" % len(bdr))
    f.writelines("1 1 %d %d\n" % tuple(e) for e in bdr)
    f.write("\nvertices\n%d\n2\n" % ((NX + 1) * (NY + 1)))
    f.writelines("%.6e %.6e\n" % (i * HX, j * HY)
                 for j in range(NY + 1) for i in range(NX + 1))

part = [0] * len(quads)
part[1 * NX + 1] = 1  # The center quadrilateral
with open("partition2d.txt", "w") as f:
    f.write("number_of_elements %d\nnumber_of_processors 2\n" % len(quads))
    f.writelines("%d\n" % p for p in part)

config = {
    "Problem": {"Type": "BoundaryMode", "Verbose": 2, "Output": "postpro"},
    "Model": {"Mesh": "guide2d.mesh", "L0": 1.0, "Partitioning": "partition2d.txt"},
    "Domains": {"Materials": [{"Attributes": [1]}]},
    "Boundaries": {"PEC": {"Attributes": [1]}},
    "Solver": {"Order": 1, "BoundaryMode": {"Freq": 8.0, "N": 1, "Type": "ARPACK"}},
}
with open("guide2d.json", "w") as f:
    json.dump(config, f, indent=2)
