"""词典增量合并：dictionary/pending/*.json → dictionary/latest/Dict.json。

约定（见 docs/FORMATS.md「dictionary/」节）：
- pending/ 由贡献者上传词条文件，**有则合并、没有就不动**；
- 合并按 `origin_name` 归并（忽略大小写），位置靠后的覆盖靠前的
  （latest 现有条目 < pending 按文件名排序的条目）；
- `origin_name` / `trans_name` 为空的条目直接丢弃；
- 合并成功后清空 pending/（保留 .gitkeep）；
- VM 增强词典的「VM 词条优先」由 CraftLingo 词典库侧处理，本脚本不涉及。

用法：
    python src/dict/merge_pending.py            # 有 pending 才合并；无则输出提示并原样退出
    python src/dict/merge_pending.py --check    # 只校验 latest/Dict.json（CI 用）
    python src/dict/merge_pending.py --dry-run  # 报告将发生什么，不写任何文件

输出文件：UTF-8 JSON 数组（无 BOM），2 空格缩进；条目统一补全六个字段：
origin_name / trans_name / modid / key / version / curseforge（缺失按约定默认值）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DICT_DIR = REPO / "dictionary"
LATEST_DIR = DICT_DIR / "latest"
PENDING_DIR = DICT_DIR / "pending"

FIELDS = ("origin_name", "trans_name", "modid", "key", "version", "curseforge")


def normalize(entry: dict) -> dict | None:
    """补全字段并检查必填值；无效条目返回 None。"""
    origin = str(entry.get("origin_name", "") or "").strip()
    trans = str(entry.get("trans_name", "") or "").strip()
    if not origin or not trans:
        return None
    return {
        "origin_name": origin,
        "trans_name": trans,
        "modid": str(entry.get("modid", "") or ""),
        "key": str(entry.get("key", "") or ""),
        "version": str(entry.get("version", "") or ""),
        "curseforge": str(entry.get("curseforge", "") or "Unknown"),
    }


def load_entries(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list):
        raise ValueError(f"{path.name}: 顶层必须是 JSON 数组")
    out = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"{path.name}: 第 {i + 1} 条不是对象")
        out.append(item)
    return out


def merged_dict() -> tuple[dict[str, dict], int]:
    """按归并规则合并 latest + pending，返回 (有序条目表, 丢弃条目数)。"""
    merged: dict[str, dict] = {}
    dropped = 0
    # latest 现有内容在前（约定只有 Dict.json，但按文件名序兼容多个）
    sources = sorted(LATEST_DIR.glob("*.json")) + sorted(PENDING_DIR.glob("*.json"))
    for path in sources:
        for item in load_entries(path):
            norm = normalize(item)
            if norm is None:
                dropped += 1
                continue
            merged[norm["origin_name"].lower()] = norm   # 后覆盖前
    return merged, dropped


def cmd_check() -> int:
    files = sorted(LATEST_DIR.glob("*.json"))
    if not files:
        print("[FAIL] dictionary/latest/ 下没有词典文件")
        return 1
    bad = 0
    total = 0
    for path in files:
        try:
            entries = load_entries(path)
        except (ValueError, json.JSONDecodeError) as e:
            print(f"[FAIL] {e}")
            return 1
        for item in entries:
            total += 1
            norm = normalize(item)
            if norm is None:
                bad += 1
                print(f"[FAIL] {path.name}: 空 origin_name/trans_name 条目: {item}")
    keys = set()
    for path in files:
        for item in load_entries(path):
            norm = normalize(item)
            if norm:
                keys.add(norm["origin_name"].lower())
    print(f"[OK] 词典校验通过：{total} 条目 / {len(keys)} 唯一原文" if bad == 0
          else f"[FAIL] 词典校验：{bad} 条缺字段")
    return 0 if bad == 0 else 1


def cmd_merge(dry_run: bool) -> int:
    pending = sorted(PENDING_DIR.glob("*.json"))
    if not pending:
        print("[OK] pending/ 无待合并词条，不动。")
        return 0
    merged, dropped = merged_dict()
    total_in = sum(len(load_entries(p)) for p in pending)
    print(f"pending: {len(pending)} 个文件 / {total_in} 条 → 合并后 {len(merged)} 条"
          f"（丢弃空值 {dropped} 条）")
    if dry_run:
        print("[DRY-RUN] 未写入任何文件。")
        return 0
    out = LATEST_DIR / "Dict.json"
    LATEST_DIR.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(list(merged.values()), ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    for p in pending:
        p.unlink()
    print(f"[OK] 已写入 {out.relative_to(REPO)} 并清空 pending/。")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="dictionary/pending → latest/Dict.json 增量合并")
    ap.add_argument("--check", action="store_true", help="只校验 latest/Dict.json")
    ap.add_argument("--dry-run", action="store_true", help="只报告，不写文件")
    args = ap.parse_args()
    if args.check:
        return cmd_check()
    return cmd_merge(args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
