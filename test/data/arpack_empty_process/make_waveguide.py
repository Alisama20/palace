# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""Writes a reproducer for the ARPACK wave port mode solve failing when a process has
elements on the port but owns none of its unknowns:
- waveguide.mesh: a 3 cm x 1.5 cm x 4 cm PEC waveguide, 3 x 3 x 4 hexahedra, wave ports
  on z = 0 (attribute 1) and z = 4 cm (attribute 2), PEC walls (attribute 3).
- partition3d.txt: for 2 processes, the hexahedron on the centre face of port 1 on process
  1, all the others on process 0. All the port edges and vertices of process 1 are shared
  with process 0, which owns them (MFEM gives a shared dof to the lowest rank), so process 1
  has port unknowns but no true ones.
- waveguide.json: a driven simulation at 8 GHz (TE10 alone propagates), order 1, with the
  wave port modes solved by ARPACK.
Run: python3 make_case.py && palace -np 2 waveguide.json
(that is, mpirun -np 2 on the Palace executable: the palace script starts the MPI job).
"""
import json

NX, NY, NZ = 3, 3, 4
HX, HY, HZ = 0.01, 0.005, 0.01  # m


def v(i, j, k):
    return (k * (NY + 1) + j) * (NX + 1) + i


verts = [(i * HX, j * HY, k * HZ)
         for k in range(NZ + 1) for j in range(NY + 1) for i in range(NX + 1)]
hexes = [[v(i, j, k), v(i + 1, j, k), v(i + 1, j + 1, k), v(i, j + 1, k),
          v(i, j, k + 1), v(i + 1, j, k + 1), v(i + 1, j + 1, k + 1), v(i, j + 1, k + 1)]
         for k in range(NZ) for j in range(NY) for i in range(NX)]
bdr = []
for j in range(NY):
    for i in range(NX):
        bdr.append((1, [v(i, j, 0), v(i, j + 1, 0), v(i + 1, j + 1, 0), v(i + 1, j, 0)]))
        bdr.append((2, [v(i, j, NZ), v(i + 1, j, NZ), v(i + 1, j + 1, NZ), v(i, j + 1, NZ)]))
for k in range(NZ):
    for i in range(NX):
        bdr.append((3, [v(i, 0, k), v(i + 1, 0, k), v(i + 1, 0, k + 1), v(i, 0, k + 1)]))
        bdr.append((3, [v(i, NY, k), v(i, NY, k + 1), v(i + 1, NY, k + 1), v(i + 1, NY, k)]))
    for j in range(NY):
        bdr.append((3, [v(0, j, k), v(0, j, k + 1), v(0, j + 1, k + 1), v(0, j + 1, k)]))
        bdr.append((3, [v(NX, j, k), v(NX, j + 1, k), v(NX, j + 1, k + 1), v(NX, j, k + 1)]))
with open("waveguide.mesh", "w") as f:
    f.write("MFEM mesh v1.0\n\ndimension\n3\n\nelements\n%d\n" % len(hexes))
    f.writelines("1 5 %s\n" % " ".join(map(str, h)) for h in hexes)
    f.write("\nboundary\n%d\n" % len(bdr))
    f.writelines("%d 3 %s\n" % (a, " ".join(map(str, q))) for a, q in bdr)
    f.write("\nvertices\n%d\n3\n" % len(verts))
    f.writelines("%.6e %.6e %.6e\n" % p for p in verts)

part = [0] * len(hexes)
part[1 * NX + 1] = 1  # element (i, j, k) = (1, 1, 0), on the centre face of port 1
with open("partition3d.txt", "w") as f:
    f.write("number_of_elements %d\nnumber_of_processors 2\n" % len(hexes))
    f.writelines("%d\n" % p for p in part)

config = {
    "Problem": {"Type": "Driven", "Verbose": 2, "Output": "postpro"},
    "Model": {"Mesh": "waveguide.mesh", "L0": 1.0, "Partitioning": "partition3d.txt"},
    "Domains": {"Materials": [{"Attributes": [1]}]},
    "Boundaries": {
        "PEC": {"Attributes": [3]},
        "WavePort": [
            {"Index": 1, "Attributes": [1], "Excitation": True, "SolverType": "ARPACK"},
            {"Index": 2, "Attributes": [2], "SolverType": "ARPACK"},
        ],
    },
    "Solver": {"Order": 1, "Driven": {"MinFreq": 8.0, "MaxFreq": 8.0, "FreqStep": 1.0}},
}
with open("waveguide.json", "w") as f:
    json.dump(config, f, indent=2)
