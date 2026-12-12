"""asm 替换数据打包器：把 asm/<modid>/<mc版本组>/ 按版本回退链解析后打包为 asm-data-{版本组}.zip。

源结构（docs/ASM-DATA.md）：
    asm/<modid>/<mc版本组>/
        _meta.json              元信息（mod_version/mc_version/last_verified …）
        <类全路径>.json         逐类替换文件（路径即目标类）
        files/…                 可选；写入游戏根的文件树

版本回退链（pack-config.json 的 project_version_chain，与资源包同链）：
    目标版本组 G 的包为每个 modid 选一份来源：链内先命中先赢（G 自身优先，其次沿链复用低版本，
    如 26.3→26.2→26.1→1.21→1.20）。zip 内**归一到 <modid>/<G>/…**（自包含，壳按实例版本精确查找）。

用法：
    python src/packer/build_asm.py --output build/                    # 按 pack-config 的 asm_groups 全量产出
    python src/packer/build_asm.py --mc-version 1.21 --output build/  # 指定单个/逗号分隔多个版本组

zip 内部结构（冻结，解压到游戏根 j20/ 后为 j20/<modid>/<mc版本组>/…）：
    <modid>/<mc版本组>/_meta.json | <类全路径>.json | files/**
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import REPO_ROOT, fail, load_json  # noqa: E402


def resolve_source(asm_mod_dir: Path, chain: list[str]) -> Path | None:
    """按回退链为一个 modid 选来源目录：链内先命中先赢。"""
    for ver in chain:
        vdir = asm_mod_dir / ver
        if vdir.is_dir():
            return vdir
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="打包 asm 硬编码替换数据（版本回退链解析）")
    ap.add_argument("--mc-version", default=None,
                    help="版本组（可逗号分隔）；省略则按 pack-config 的 asm_groups 全量产出")
    ap.add_argument("--output", default="build/", help="输出目录")
    ap.add_argument("--asm-dir", default=str(REPO_ROOT / "asm"))
    ap.add_argument("--config", default=str(REPO_ROOT / "config" / "packer" / "pack-config.json"))
    args = ap.parse_args()

    cfg = load_json(args.config)
    chains = cfg.get("project_version_chain", {})
    if args.mc_version:
        versions = [v.strip() for v in args.mc_version.split(",") if v.strip()]
    else:
        versions = list(cfg.get("asm_groups") or [])
        if not versions:
            fail("pack-config 的 asm_groups 为空，且未指定 --mc-version")

    asm_dir = Path(args.asm_dir)
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    for version in versions:
        chain = chains.get(version) or [version]
        out_path = out_dir / f"asm-data-{version}.zip"
        n_mods = n_files = 0
        srcs = []
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
            if asm_dir.is_dir():
                for mod_dir in sorted(p for p in asm_dir.iterdir() if p.is_dir()):
                    src = resolve_source(mod_dir, chain)
                    if src is None:
                        continue
                    n_mods += 1
                    srcs.append(f"{mod_dir.name}<-{src.name}")
                    for f in sorted(src.rglob("*")):
                        if f.is_file():
                            rel = f.relative_to(src).as_posix()
                            zf.write(f, f"{mod_dir.name}/{version}/{rel}")
                            n_files += 1
        if n_mods == 0:
            print(f"[WARN] {asm_dir} 下无可解析的 mod 数据，生成空包 {out_path.name}", file=sys.stderr)
        print(f"[ASM] {out_path.name} mods={n_mods} files={n_files} "
              f"({out_path.stat().st_size} bytes) [{', '.join(srcs) or '(空)'}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
