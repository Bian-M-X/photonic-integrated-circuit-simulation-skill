"""Run an isolated, read-only JSON diagnostic. No project or solver required."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from pydantic import ValidationError

from .calibration import Calibration, Demodulation
from .receiver import Phase, Photons, Receiver
from .replay import Feedback, Quality
from .spectral import Aperture
from .system import Budget, Service

OPERATIONS = {
    "phase": Phase,
    "aperture": Aperture,
    "demodulate": Demodulation,
    "calibrate": Calibration,
    "receiver": Receiver,
    "photons": Photons,
    "budget": Budget,
    "feedback": Feedback,
    "quality": Quality,
    "service": Service,
}


def unique_object(items):
    data = {}
    for key, value in items:
        if key in data:
            raise ValueError("Duplicate JSON key")
        data[key] = value
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=(*tuple(OPERATIONS), "suite"))
    parser.add_argument("input", help="UTF-8 JSON path, - for stdin, or --schema alone", nargs="?")
    parser.add_argument("--schema", action="store_true", help="Print JSON input schema")
    args = parser.parse_args(argv)
    if args.schema:
        schemas = {k: v.model_json_schema() for k, v in OPERATIONS.items()}
        print(json.dumps(schemas if args.operation == "suite" else schemas[args.operation], indent=2))
        return 0
    if not args.input:
        parser.error("Supply an input document or use --schema")
    try:
        raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
        obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
        batch = obj if args.operation == "suite" else {args.operation: obj}
        if not isinstance(batch, dict) or not batch:
            raise ValueError("Expected a non-empty object")
        results = {}
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            for name, payload in batch.items():
                if name not in OPERATIONS or not isinstance(payload, dict):
                    raise ValueError("Unknown operation or missing input object")
                results[name] = OPERATIONS[name](**payload).run()
        print(
            json.dumps(
                dict(kind="diagnostic", input_sha256=hashlib.sha256(raw).hexdigest(), results=results),
                allow_nan=False,
                indent=2,
            )
        )
        return 0
    except ValidationError as exc:
        print(json.dumps(exc.errors(include_url=False, include_input=False, include_context=False)), file=sys.stderr)
    except (ValueError, OSError, ArithmeticError, np.linalg.LinAlgError) as exc:
        print(str(exc), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
