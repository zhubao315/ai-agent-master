#!/usr/bin/env python3
"""校验 v2 产物是否符合 schemas/artifacts.schema.json。

用法：python3 scripts/schemas/validate_artifacts.py [file.json ...]
默认校验 evals/cases.json 与 examples/ 下的 *.json（若存在）。
未安装 jsonschema 时输出 BLOCKED，不伪造 PASS。
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCHEMA = os.path.join(ROOT, "schemas", "artifacts.schema.json")
DEFAULTS = [os.path.join(ROOT, "evals", "cases.json")] + sorted(
    glob.glob(os.path.join(ROOT, "examples", "*.json"))
)


def main():
    files = [os.path.abspath(f) for f in sys.argv[1:]] or DEFAULTS
    schema = json.load(open(SCHEMA, encoding="utf-8"))
    try:
        import jsonschema
    except ImportError:
        print("BLOCKED: jsonschema not installed; schema validation not executed")
        return 0
    validator = jsonschema.Draft202012Validator(schema)
    problems = []
    found = 0
    for fp in files:
        if not os.path.exists(fp):
            problems.append("missing: " + os.path.relpath(fp, ROOT))
            continue
        found += 1
        doc = json.load(open(fp, encoding="utf-8"))
        definition = doc.get("schema_def") if isinstance(doc, dict) else None
        if definition and definition in schema["$defs"]:
            sub = validator.evolve(
                schema={"$ref": "#/$defs/" + definition, "$defs": schema["$defs"]}
            )
            items = doc.get("cases", [doc]) if "cases" in doc else [doc]
            errors = []
            for item in items:
                clean = {k: v for k, v in item.items() if k != "schema_def"}
                errors.extend(list(sub.iter_errors(clean)))
        else:
            errors = list(validator.iter_errors(doc))
        for err in errors:
            problems.append("{0}: {1}".format(os.path.relpath(fp, ROOT), err.message[:160]))
    if problems:
        print("FAIL: " + "; ".join(problems[:10]))
        return 1
    print("PASS: {0} artifact(s) validated against schemas/artifacts.schema.json".format(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
