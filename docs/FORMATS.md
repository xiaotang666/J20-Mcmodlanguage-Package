# 目录与文件格式说明
## projects/ — J20 自有翻译（核心）

```
projects/assets/<mod_dir>/<mc_version>/<namespace>/lang/zh_cn.json
projects/assets/<mod_dir>/<mc_version>/<namespace>/lang/en_us.json   # 源文件（对照用，不打包）
projects/assets/<mod_dir>/<mc_version>/<namespace>/patchouli_books/<书>/zh_cn/**   # Patchouli 多语言目录（整文件进包）
projects/assets/<mod_dir>/<mc_version>/<namespace>/guide/en_us.json                # 同名覆盖白名单文件（整文件进包）
```

收集三类来源（`src/common.py:collect_zh_sources`）：`zh_cn.*` 语言文件、任意 `zh_cn/` 目录树（Patchouli 多语言目录）、`EXTRA_OVERRIDE_RELS` 白名单覆盖文件（如 guide 图鉴——其代码写死读 `guide/en_us.json`，只能同路径覆盖，副作用是该文件对所有语言生效）。
- **非 lang 文件整文件复制**：不参与跨模组按键合并（合并仅对 `<ns>/lang/zh_cn.*` 生效）；linter 也只检查 `zh_cn.*` 语言文件，Patchouli/覆盖文件不进 lint，需人工自查 JSON 合法性。

结构对齐 i18n 库（模组 → 版本 → 命名空间）：
- 打包时本目录文件**覆盖** i18n 拉取的同名文件（`overlay_j20.py`，按**版本回退链**取文件：
  构建某版本组时同一份文件沿链（26.3→26.2→26.1→1.21→1.20）查找，最先命中即用——
  写在低版本目录的翻译被高版本构建自动复用；仅当某版本译文内容不同时才在该版本目录另立一份）；
- 新增翻译放入对应路径，或经 待审核/ 工作流由 `approve.py` 自动入库；
- 提交前必须过 `python src/linter/run.py projects/`（错误清零）；
- `<mc_version>` 为**版本目录**（版本号前两段，如 `1.20`、`26.1`），必须在
  `config/packer/pack-config.json` 的 `pack_formats` 中有映射；组内小版本共用同一资源包。

## dictionary/ — 词典目录

供 [方块译匠 · CraftLingo](https://github.com/xiaotang666/CraftLingo) 等工具读取的**已定稿词条全集**：

```
dictionary/
├─ latest/            # 完整词典，构建时只读这里
│  └─ Dict.json       # 唯一最终文件
└─ pending/           # 待处理暂存区，构建时不读取
   └─ *.json          # 贡献者上传的增量词条
```

- `Dict.json` 为 UTF-8 JSON **数组**（允许 BOM），条目字段：

  | 字段 | 必填 | 说明 |
  | --- | --- | --- |
  | `origin_name` | 是 | 原文（英文），空值条目会被丢弃 |
  | `trans_name` | 是 | 简体中文译文，空值条目会被丢弃 |
  | `modid` | 否 | 所属模组 ID |
  | `key` | 否 | 语言键，如 `item.minecraft.apple` |
  | `version` | 否 | 适用游戏/模组版本 |
  | `curseforge` | 否 | CurseForge 链接或项目 ID，可填 `Unknown` |

- **增量合并**：贡献者把新词条放进 `dictionary/pending/`（与 Dict.json 同格式的数组），CI 构建时 `python src/dict/merge_pending.py` 增量合并进 `latest/Dict.json` 后清空 `pending/`——**有则合并、没有就不动**；手动跑同命令，`--check` 只校验、`--dry-run` 只预演；
- **归并规则**：按 `origin_name` 归并（忽略大小写），位置靠后的覆盖靠前的；`origin_name`/`trans_name` 为空的条目直接丢弃；VM 增强词典「VM 词条优先、自有库只补缺」由 CraftLingo 词典库侧处理，本仓库只管自己 pending→latest 的增量合并；
- 书写要求：统一双引号、译文内 `"` 转义 `\"`、`\` 转义 `\\`；保留 `%s`/`%1$s`/`{0}`/`\n` 等占位符原样；不加原文没有的书名号/括号；文件结尾无多余逗号；
- **术语表 ≠ 词典**：`glossary/` 是术语规范（term→translation），`dictionary/` 是定稿译文全集（origin_name→trans_name 带定位字段）；两者互不替代。

## asm/ — 硬编码替换数据（j20 汉化 mod 消费）

> **权威规范见 [docs/ASM-DATA.md](ASM-DATA.md)**。统一由 j20 汉化 mod 内置 ASM 替换器消费 `asm/` 数据（历史遗留的旧命名资产存量只增不删、不再新增，详见 CHANGELOG 2026-12-12 条目）。

`asm/<modid>/<mc版本组>/` 下：

- `_meta.json`：name/authors/desc/mod_version/mc_version/**last_verified**（入库强制）；
- `files/`：写入游戏根的文件树，内部镜像目标路径（无写入需求则无此目录）；
- `<类全路径>.json`：逐类替换文件，路径即目标类（`com/foo/Bar.json` → `com.foo.Bar`）：

```json
{ "pairs": [ { "key": "This text is hardcoded", "value": "这段文本是硬编码的" } ] }
```

- `key` 与类常量池字面量**逐字节一致**（含空格、格式码、`\u0001`）；`value` 的 `\u0001` 个数必须与 `key` 对齐——拼接模板（含 BootstrapMethods 静态参数）一并支持；同一文件 `key` 不重复；
- **只放硬编码**：资源包可汉化内容（lang 键、patchouli zh_cn 目录、guide 同名覆盖）不进 asm；
- 发布资产 `asm-data-{mc_version}.zip`（命名冻结），内部 = `asm/` 子树；j20UpdateMod 解压到游戏根 `j20/`；壳按 `mods/` 交集拉取、软失败（未命中记日志跳过，不崩）；
- 同一 mod 同时需要替换与写入时，`files/` 与类路径目录**同级**。

## 资源包固定内容

- `pack.png` — 资源包图标（打包器自动从 `branding/pack.png` 置入包根，游戏内资源包列表显示）；重新生成用 `branding/gen_pack_logo.ps1`。

## glossary/ — 三级术语库

条目格式（文档 4.4.1.2）：

```json
{
  "term": "chunk",
  "translation": "区块",
  "context": "调试命令中译为「区块（16×16×256格）」",
  "source": "vanilla",
  "modid": null,
  "priority": "high",
  "notes": "不要与「区域」「范围」混淆"
}
```

层级与查询优先级：`<modid>.json`（模组专属）→ `mods.json`（模组通用）→ `vanilla.json`（原版标准译名）。

## manifest.json — 版本清单（对外冻结接口）

由 CI 自动生成，j20UpdateMod 读取。冻结字段：`schema_version`、`latest.version`（`YYYY.MM.DD-NNN`）、`latest.packages[]` 的 `mc_version` / `loader` / `asset_name` / `release_url` / `md5` / `size`。`loader` 仅限 forge/fabric/neoforge；asm 数据包只进可选字段 `asm_packages`（本轮 asm 接入中更名，已列入 j20UpdateMod 改动清单）。只增不删，禁止改名/改含义。

版本号语义：`YYYY.MM.DD` 为发布日期（UTC），`NNN` 为**全局发布序号**——自 001 起每次发布 +1，不随日期重置（只冻结格式，序号连续递增便于比对新旧）。

## sources.example.json — 下载渠道清单（权威模板）

仓库根 `sources.example.json` 是 j20UpdateMod 内置 `sources.json` 的权威来源，渠道变更以本文件为准同步：

- `manifest_url` / `manifest_mirrors[]` — manifest.json 下载地址（jsdelivr 只能镜像 manifest 等**仓库内文件**，不能镜像 Release 资产）；
- `channels[]` — Release 资产下载渠道，资产 URL 拼法：`{channel.base_url}/{YYYY.MM.DD-NNN}/{asset_name}`，按 `priority` 升序依次回退；
- 一致性要求（模组侧断言，两侧共同遵守）：**先资产后 manifest** 下载；镜像资产必须与 GitHub Release **字节一致**（按 manifest 内 `md5` 校验），不一致即弃用该镜像。
