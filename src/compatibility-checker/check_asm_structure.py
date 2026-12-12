"""asm/ 替换数据结构检查。用法: python src/compatibility-checker/check_asm_structure.py asm/"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CLS_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*(\.[A-Za-z_$][A-Za-z0-9_$]*)+$")


def check_asm(asm_dir: Path) -> list[str]:
    errors: list[str] = []
    if not asm_dir.is_dir():
        return [f"{asm_dir}: 目录不存在"]
    for mod_dir in sorted(p for p in asm_dir.iterdir() if p.is_dir()):
        for ver_dir in sorted(p for p in mod_dir.iterdir() if p.is_dir()):
            meta_path = ver_dir / "_meta.json"
            if not meta_path.is_file():
                errors.append(f"{mod_dir.name}/{ver_dir.name}: 缺少 _meta.json")
            else:
                try:
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                    for field in ("mod_version", "mc_version", "last_verified"):
                        if not meta.get(field):
                            errors.append(f"{meta_path.name}: 缺少 _meta.{field}")
                except ValueError as e:
                    errors.append(f"{meta_path.name}: JSON 非法 {e}")
            for f in sorted(ver_dir.rglob("*.json")):
                rel = f.relative_to(ver_dir)
                if rel.parts[0] == "files" or rel.name == "_meta.json":
                    continue
                cls = ".".join(rel.with_suffix("").parts)
                if not CLS_RE.match(cls):
                    errors.append(f"{mod_dir.name}/{ver_dir.name}/{rel}: 路径不能推导出合法类名")
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                except ValueError as e:
                    errors.append(f"{rel}: JSON 非法 {e}")
                    continue
                pairs = data.get("pairs") if isinstance(data, dict) else None
                if not isinstance(pairs, list) or not pairs:
                    errors.append(f"{rel}: 缺少非空 pairs 数组")
                    continue
                seen: set[str] = set()
                for item in pairs:
                    if not isinstance(item, dict) or not isinstance(item.get("key"), str) \
                            or not isinstance(item.get("value"), str) or not item["key"]:
                        errors.append(f"{rel}: pairs 项必须是 {{key,value}} 非空字符串")
                        continue
                    if item["key"] in seen:
                        errors.append(f"{rel}: key 重复 {item['key'][:40]!r}")
                    seen.add(item["key"])
                    if item["key"].count("\u0001") != item["value"].count("\u0001"):
                        errors.append(f"{rel}: \u0001 占位符个数不一致 {item['key'][:40]!r}")
            files_dir = ver_dir / "files"
            if files_dir.is_dir():
                for p in files_dir.rglob("*"):
                    if ".." in p.parts or p.is_absolute():
                        errors.append(f"files/: 非法路径 {p}")
    return errors


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    errors = check_asm(Path(sys.argv[1]))
    for e in errors:
        print(f"[FAIL] {e}", file=sys.stderr)
    if not errors:
        print("[PASS] asm 替换数据结构检查通过")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
