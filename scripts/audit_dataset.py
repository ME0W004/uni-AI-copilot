"""Dataset audit script verifying physical asset integrity, hash digests, and schema conformance."""

import hashlib
import io
import json
import sys
from pathlib import Path

import jsonschema

if sys.platform == "win32" and isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path("d:/uni-AI-copilot")
MANIFEST_PATH = BASE_DIR / "knowledge_base" / "manifests" / "source_manifest.json"
SCHEMA_PATH = BASE_DIR / "docs" / "contracts" / "source-record.schema.json"
RAW_DIR = BASE_DIR / "knowledge_base" / "raw"


def audit() -> bool:
    print("==================================================")
    print("       University RAG Dataset Audit Protocol      ")
    print("==================================================")

    if not MANIFEST_PATH.exists():
        print(f"[FAIL] Manifest file not found: {MANIFEST_PATH}")
        return False

    with open(MANIFEST_PATH, encoding="utf-8") as f:
        records = json.load(f)

    with open(SCHEMA_PATH, encoding="utf-8") as f:
        schema = json.load(f)

    validator = jsonschema.Draft202012Validator(schema)

    total_records = len(records)
    print(f"Total Source Records Scanned: {total_records}")

    hash_to_sources: dict[str, list[str]] = {}
    missing_files = []
    hash_mismatches = []
    schema_errors = []

    for idx, r in enumerate(records, start=1):
        s_id = r.get("source_id", f"UNKNOWN_{idx}")
        loc_path = r.get("local_path", "")
        file_path = RAW_DIR / loc_path

        # 1. File existence
        if not file_path.exists():
            missing_files.append((s_id, loc_path))
            continue

        # 2. SHA-256 check
        with open(file_path, "rb") as f_data:
            content_bytes = f_data.read()
        calc_sha = hashlib.sha256(content_bytes).hexdigest()
        manifest_sha = r.get("sha256")

        if calc_sha.lower() != manifest_sha.lower():
            hash_mismatches.append((s_id, manifest_sha, calc_sha))

        hash_to_sources.setdefault(calc_sha, []).append(s_id)

        # 3. Schema conformance
        errors = list(validator.iter_errors(r))
        if errors:
            schema_errors.append((s_id, [e.message for e in errors]))

    # Report results
    print("\n[1] Physical Existence Check:")
    if missing_files:
        print(f"  [FAIL] {len(missing_files)} referenced files do not exist on disk!")
        for m in missing_files:
            print(f"    - {m[0]}: {m[1]}")
    else:
        print(f"  [OK] All {total_records} files physically exist on disk.")

    print("\n[2] Cryptographic SHA-256 Integrity Check:")
    if hash_mismatches:
        print(f"  [FAIL] {len(hash_mismatches)} hash mismatches detected!")
        for hm in hash_mismatches:
            print(f"    - {hm[0]}: expected {hm[1]}, actual {hm[2]}")
    else:
        print(f"  [OK] All {total_records} files match recorded SHA-256 digest exactly.")

    print("\n[3] Duplicate Content Detection:")
    duplicates = {h: srcs for h, srcs in hash_to_sources.items() if len(srcs) > 1}
    if duplicates:
        print(f"  [WARN] {len(duplicates)} duplicate content instances found:")
        for h, srcs in duplicates.items():
            print(f"    - SHA {h[:16]}... shared by: {', '.join(srcs)}")
    else:
        print(f"  [OK] Zero duplicates detected. All {total_records} sources are distinct.")

    print("\n[4] JSON Schema Conformance Check:")
    if schema_errors:
        print(f"  [FAIL] {len(schema_errors)} records violated the JSON Schema!")
        for se in schema_errors:
            print(f"    - {se[0]}: {', '.join(se[1])}")
    else:
        print(f"  [OK] All {total_records} records conform 100% to source-record.schema.json.")

    success = not (missing_files or hash_mismatches or schema_errors)
    print("\n--------------------------------------------------")
    if success:
        print("[SUCCESS] Dataset Audit Passed with Zero Errors!")
    else:
        print("[FAILURE] Dataset Audit Encountered Critical Issues!")
    print("--------------------------------------------------")
    return success


if __name__ == "__main__":
    if not audit():
        sys.exit(1)
