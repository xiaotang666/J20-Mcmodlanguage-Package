"""asm-data zip 结构校验。用法: python src/compatibility-checker/check_asm_zip.py build/asm-data-*.zip

校验（冻结契约，对 j20UpdateMod）：
    zip 内路径必须是 <modid>/<mc版本组>/(_meta.json | <类全路径>.json | files/…)，
    禁路径穿越/绝对路径/反斜杠；每个 <modid>/<版本组> 必有 _meta.json；
    逐类文件为 {"pairs":[{"key","value"}…]} 形态、key 不重复、\\u0001 占位符对齐。
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

ENTRY_RE = re.compile(r"^[^/]+/[^/]+/(.+)$")


def check_asm_zip_structure(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        zf = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as e:
        return [f"{path.name}: 无法读取 {e}"]
    groups: dict[str, list[str]] = {}
    with zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            parts = name.split("/")
            if ".." in parts or "\\" in name or name.startswith("/") or len(parts) < 3:
                errors.append(f"{path.name}: 非法路径 {name}")
                continue
            m = ENTRY_RE.match(name)
            if not m:
                errors.append(f"{path.name}: 路径不符合 <modid>/<版本组>/… 形态 {name}")
                continue
            rel = m.group(1)
            groups.setdefault(f"{parts[0]}/{parts[1]}", []).append(rel)
            if rel == "_meta.json" or rel.startswith("files/"):
                continue
            try:
                data = json.loads(zf.read(name))
            except ValueError as e:
                errors.append(f"{path.name}:{name}: JSON 非法 {e}")
                continue
            pairs = data.get("pairs") if isinstance(data, dict) else None
            if not isinstance(pairs, list) or not pairs:
                errors.append(f"{path.name}:{name}: 缺少非空 pairs 数组")
                continue
            seen: set[str] = set()
            for item in pairs:
                if not isinstance(item, dict) or not isinstance(item.get("key"), str) \
                        or not isinstance(item.get("value"), str) or not item["key"]:
                    errors.append(f"{path.name}:{name}: pairs 项必须是 {{key,value}} 非空字符串")
                    continue
                if item["key"] in seen:
                    errors.append(f"{path.name}:{name}: key 重复 {item['key'][:40]!r}")
                seen.add(item["key"])
                if item["key"].count("\u0001") != item["value"].count("\u0001"):
                    errors.append(f"{path.name}:{name}: \u0001 占位符个数不一致 {item['key'][:40]!r}")
    for g, rels in groups.items():
        if "_meta.json" not in rels:
            errors.append(f"{path.name}: {g} 缺少 _meta.json")
    return errors


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    all_errors: list[str] = []
    for arg in sys.argv[1:]:
        all_errors += check_asm_zip_structure(Path(arg))
    for e in all_errors:
        print(f"[FAIL] {e}", file=sys.stderr)
    if not all_errors:
        print(f"[PASS] asm-data zip 结构检查通过（{len(sys.argv) - 1} 个包）")
    return 1 if all_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
