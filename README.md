# fslca

Open-source interface package for screening LCA (fuzzy screening LCA).
Screening estimate of the global warming potential from cradle to gate with parameter uncertainty: masses from a BOM (Bill of Materials) are combined with factors in the form of triangular numbers (min / mode / max). The package provides a screening estimate, not an ISO-compliant life cycle assessment.

fslca is a screening estimate, not a product carbon footprint according to ISO 14067. A footprint study under ISO 14067 would additionally require verified emission factors, documented data quality, a defined functional unit and system boundary, and a full report.

Developed in the DigiPRO²green project (work package 8.1), funded by the German Federal Ministry for Economic Affairs and Energy (BMWE) on the basis of a decision by the German Bundestag.

**Note on the example data:** The bundled example factors only serve to try out the package; they are not verified emission factors.

Units: mass in kg, factor in kg CO2e/kg, result in kg CO2e.

## Installation

```bash
pip install git+https://github.com/lepy/fslca.git
# or from the source tree
uv sync
```

Python 3.10 or newer is required. Optionally, `pip install "fslca[phuzzy] @ git+https://github.com/lepy/fslca.git"` converts triangular numbers into phuzzy numbers.

## Example: battery tray on the command line

```bash
fslca example bom -o battery_tray.json
fslca compute battery_tray.json -o result.json
```

Without `--factors` the example factors are used; the message on stderr points this out. Output (the first line appears on stderr, the second on stdout):

```text
Note: Example data for trying out the package, not verified emission factors
Total global warming potential: 11.19 / 15.83 / 24.08 kg CO2e (min / mode / max)
```

| Item | Material | Mass in kg | min in kg CO2e | mode in kg CO2e | max in kg CO2e |
|---|---|---:|---:|---:|---:|
| 1 | PP-GF30 | 1.525 | 2.90 | 3.66 | 4.73 |
| 2 | CF-Tape | 0.553 | 8.29 | 12.17 | 19.36 |
| total | | 2.078 | 11.19 | 15.83 | 24.08 |

Pass your own factors with `fslca compute BOM.json --factors FACTORS.json -o RESULT.json`; a template is written by `fslca example factors -o factors.json`. On invalid input (broken JSON, negative mass, missing column) the program exits with code 2 and a message on stderr.

## Example in Python

```bash
fslca example bom -o battery_tray.json
fslca example factors -o factors.json
```

```python
from pathlib import Path

from fslca import (
    ReferenceKernel, Request, bom_from_sdata, factors_from_sdata,
    read, result_to_sdata, write,
)

bom = read(Path("battery_tray.json"))
factors = read(Path("factors.json"))
request = Request(bom_from_sdata(bom), factors_from_sdata(factors))

result = ReferenceKernel().compute(request)
print(result.total)  # Triangle(min=..., mode=..., max=...) in kg CO2e

write(result_to_sdata(result, bom.sname, factors.sname), Path("result.json"))
```

## Custom kernel

Every computation kernel fulfils the protocol `Kernel`: one method `compute(request) -> Result`. `Request` contains the BOM items (`BomItem` with identifier, material, mass in kg) and the factors (material mapped to `Triangle` in kg CO2e/kg). The `Result` contains one `ItemResult` per item (`gwp` is `None` if no factor is available), the total and the materials without a factor (`unmatched`, sorted and unique).

```python
from fslca import ItemResult, Kernel, Request, Result, Triangle


class MyKernel:
    def compute(self, request: Request) -> Result:
        items = []
        total = Triangle.zero()
        missing = []
        for p in request.items:
            f = request.factors.get(p.material)
            gwp = None if f is None else f.scaled(p.mass_kg)
            if gwp is None:
                missing.append(p.material)
            else:
                total = total + gwp
            items.append(ItemResult(p.id, p.material, p.mass_kg, gwp))
        return Result(tuple(items), total, tuple(sorted(set(missing))))


assert isinstance(MyKernel(), Kernel)
```

## Data format (sdata)

Input and output are sdata DataFrames stored as JSON files (`read`, `write`).

**BOM** (`bom_from_sdata`)

| Column | Meaning | Unit |
|---|---|---|
| `material` | material, required | |
| `mass_kg` | mass, required, finite and non-negative | kg |
| `position` | item identifier, optional (otherwise a running number) | |

The column unit of `mass_kg`, if set, must be `kg`.

**Factors** (`factors_from_sdata`)

| Column | Meaning | Unit |
|---|---|---|
| `material` | material, required, exactly one row per material | |
| `gwp_min`, `gwp_mode`, `gwp_max` | triangular number, required | kg CO2e/kg |

The column unit `kg CO2e/kg` is mandatory; other units are rejected. The example objects additionally carry the metadata `example_data` (bool) and `note`.

**Result** (`result_to_sdata`)

| Column | Meaning | Unit |
|---|---|---|
| `position`, `material` | as in the BOM | |
| `mass_kg` | mass | kg |
| `gwp_min`, `gwp_mode`, `gwp_max` | result of the item, empty without a factor | kg CO2e |

Result metadata: `gwp_total_min`, `gwp_total_mode`, `gwp_total_max` (kg CO2e), `unmatched_materials` (materials without a factor, joined with semicolons), `kernel` (computation kernel and version), `bom_sname` and `factors_sname` (provenance of the inputs).

## License

MIT, see `LICENSE`.
