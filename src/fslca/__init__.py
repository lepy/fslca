"""fslca: interface package for screening LCA with parameter uncertainty."""

from fslca.model import BomItem, ItemResult, Kernel, Request, Result
from fslca.reference import ReferenceKernel
from fslca.triangle import Triangle

__version__ = "1.0.0"

# after __version__, because sdata_io reads the version for the kernel name
from fslca.examples import example_bom, example_factors  # noqa: E402
from fslca.sdata_io import (  # noqa: E402
    bom_from_sdata,
    factors_from_sdata,
    read,
    result_to_sdata,
    write,
)

__all__ = [
    "BomItem",
    "ItemResult",
    "Kernel",
    "ReferenceKernel",
    "Request",
    "Result",
    "Triangle",
    "__version__",
    "bom_from_sdata",
    "example_bom",
    "example_factors",
    "factors_from_sdata",
    "read",
    "result_to_sdata",
    "write",
]
