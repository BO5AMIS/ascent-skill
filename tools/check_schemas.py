"""CI-only standards validation. The installed skill itself uses the stdlib."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator


assets = Path(__file__).resolve().parents[1] / "skills/ascent/assets"
for path in sorted(assets.glob("*.schema.json")):
    schema = json.loads(path.read_bytes())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    examples = {"contract": ["example-contract.json"], "result": ["example-result.json", "example-candidate-result.json"]}
    for name in examples.get(path.name.split(".")[0], []):
        validator.validate(json.loads((assets / name).read_bytes()))
    if path.name == "experiment.schema.json":
        receipt = Path(__file__).resolve().parents[1] / "docs/research/demo-experiment.json"
        validator.validate(json.loads(receipt.read_bytes()))
print("Draft 2020-12 schemas and supplied executable examples validated.")
