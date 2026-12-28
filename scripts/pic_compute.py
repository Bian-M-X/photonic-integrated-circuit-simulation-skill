"""Run the compute diagnostics from an unpacked skill without installing a package."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from photonic_workflow.compute.__main__ import main

    raise SystemExit(main())
