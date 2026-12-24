"""Cases of awslabs/palace#1393: writes them, and compares each one with its run on 1 process."""
import copy, csv, json, pathlib, sys

guide = json.load(open("guide2d.json"))
eigen = {
    "Problem": {"Type": "Eigenmode", "Verbose": 2, "Output": "postpro"},
    "Model": {"Mesh": "waveguide.mesh", "L0": 1.0, "Partitioning": "partition3d.txt"},
    "Domains": {"Materials": [{"Attributes": [1]}]},
    "Boundaries": {"PEC": {"Attributes": [1, 2, 3]}},
    "Solver": {"Order": 1, "Eigenmode": {"N": 2, "Target": 5.0, "Type": "ARPACK"}},
}
# name: (configuration, processes, partitioning file)
CASES = {
    "eigen_ref": (eigen, 1, None), "eigen_part": (eigen, 2, "partition3d.txt"),
    "eigen_np40": (eigen, 40, None),
    "guide2d_ref": (guide, 1, None), "guide2d_part": (guide, 2, "partition2d.txt"),
    "guide2d_np4": (guide, 4, None), "guide2d_np10": (guide, 10, None),
}
if sys.argv[1] == "write":
    for name, (config, np, part) in CASES.items():
        c = copy.deepcopy(config)
        c["Problem"]["Output"] = "out_" + name
        c["Model"].pop("Partitioning", None)
        if part:
            c["Model"]["Partitioning"] = part
        json.dump(c, open(name + ".json", "w"), indent=2)
    open("cases.txt", "w").writelines("%s %d\n" % (n, c[1]) for n, c in CASES.items())
else:
    def values(name):
        files = [p for p in pathlib.Path("out_" + name).rglob("*.csv")
                 if p.name in ("eig.csv", "mode-kn.csv")]
        assert len(files) == 1, (name, files)
        rows = list(csv.reader(files[0].open()))
        return [h.strip() for h in rows[0]], [[float(x) for x in r] for r in rows[1:]]
    bad = 0
    for name in CASES:
        header, rows = values(name)
        ref = values(name.split("_")[0] + "_ref")[1]
        # Column 1 is Re{f} for the eigenmodes; the boundary mode has kn and n_eff first.
        diff = max(abs(a[i] - b[i]) / max(abs(b[i]), 1e-30) for a, b in zip(rows, ref)
                   for i in range(1, 2))
        ok = len(rows) == len(ref) and diff < 1e-6
        bad += not ok
        print("%-14s %s %s difference %.1e %s" % (name, header[1], [r[1] for r in rows], diff, "ok" if ok else "BAD"))
    sys.exit(bool(bad))
