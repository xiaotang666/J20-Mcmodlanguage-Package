# 目录与文件格式说明
## projects/ — J20 自有翻译（核心）

```
projects/assets/<mod_dir>/<mc_version>/<namespace>/lang/zh_cn.json
projects/assets/<mod_dir>/<mc_version>/<namespace>/lang/en_us.json   # 源文件（对照用，不打包）
```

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

## vaultpatcher/modules/ — VP 硬编码补丁

> **制作教程（从零到可用，含 DangoMusic 实战案例）见 [docs/VP-GUIDE.md](VP-GUIDE.md)**。本节只列格式约定。

模块分两层存放（与 `projects/` 同一条版本回退链）：

- **通用层** `modules/<模块名>.json`：所有版本共用（日常放这里）；
- **版本差异层** `modules/<版本组>/<模块名>.json`：仅当某版本 mod 的类名/硬编码字符串不同时才放，同名整体覆盖（非按键合并）。

打包时按回退链（26.3→26.2→26.1→1.21→1.20）解析：同名模块链内先命中先赢（写在低版本目录的被高版本构建自动复用），通用层兜底；**zip 内恒为一层平铺** `vaultpatcher/modules/*.json`（冻结契约不变）。

每个模块一个 `<模块名>.json`，格式（冻结）：

```json
[
  {
    "name": "模组名称汉化补丁",
    "authors": "翻译者",
    "mods": "example-mod",
    "_meta": {
      "mod_version": "1.2.3",
      "mc_version": "1.20.1",
      "last_verified": "2026-10-04"
    }
  },
  {
    "target_classes": ["com.example.ExampleClass"],
    "pairs": [
      { "key": "This text is hardcoded", "value": "这段文本是硬编码的" },
      { "key": "Hardcoded GUI Title", "value": "硬编码界面标题" }
    ]
  }
]
```

- `pairs` **必须是数组形态** `[{"key": 原文, "value": 译文}, ...]`（VP 1.5.3 源码 `Pairs.readJson` 强制 `beginArray()`，对象形态 `{"原文":"译文"}` 会导致 VP 加载模块时抛 `Expected BEGIN_ARRAY but was BEGIN_OBJECT`，整个模块失效；`check_vp_modules` 会拒绝对象形态）；
- `pairs` 的键必须与代码中的硬编码字符串**完全一致**（含空格、格式码）；
- **必须**含 `_meta`（`mod_version` / `mc_version` / `last_verified`）：`last_verified` 为最近一次反编译核对日期，入库强制（`check_vp_modules` 会拒绝缺失的模块）。模组更新后必须重新反编译核对并更新；
- 打包为 `vp-modules-{mc_version}.zip`（命名冻结），内部路径必须是 `vaultpatcher/modules/*.json`（仅一层、无子目录、无路径穿越字符，打包与 CI 双重校验）；
- **此包不是资源包**：Vault Patcher 模组只从文件夹加载模块——新版读游戏根目录下 `vaultpatcher/modules/`（旧版为 `config/vaultpatcher_asm/`，VP 会自动迁移），**不读 resourcepacks**。j20UpdateMod 下载后须把包内 `vaultpatcher/modules/` 解压到游戏根目录 `.minecraft/`（使 `.minecraft/vaultpatcher/modules/` 就位），直接丢进 `resourcepacks/` 不会生效；
- 条目仅放真实补丁文件，示例模板不入库。

### Vault Patcher config.json（VP 配置，结构实证自 VP 源码 VaultPatcherConfig.java / VaultPatcher.java）

配置文件位置固定为 **`config/vaultpatcher_asm/config.json`**（游戏目录下，**不随模块迁移**——只有模块文件从旧 `config/vaultpatcher_asm/*.json` 迁到 `vaultpatcher/modules/*.json`，配置仍留在原目录）。完整结构：

```json
{
  "modules": ["j20-create", "j20-mekanism"],
  "default_language": "en_us",
  "class_patch": false,
  "load_all_modules": false,
  "debug_mode": {
    "is_enable": false,
    "output_mode": 0,
    "output_node_debug": false,
    "pairs_hide_limit": 7,
    "export_class": false,
    "use_cache": true
  }
}
```

- **字段名是 `modules`（数组）**——`mods` 只是 VP 源码中的 Java 内部变量名，不是 JSON 字段；数组元素是**模块名，不带 `.json` 后缀**（VP 按 `模块名 + ".json"` 到 `vaultpatcher/modules/` 加载：`"j20-create"` → `j20-create.json`）；
- `load_all_modules: true` 时忽略 `modules` 列表，直接加载 `vaultpatcher/modules/` 下全部 `*.json`（j20UpdateMod 注入模块后二选一：写入 `modules` 数组，或开启 `load_all_modules`）；
- `default_language` 默认 `en_us`；`class_patch` 控制类补丁（读 `vaultpatcher/patch/`）；`debug_mode` 为调试子对象，字段如上，普通用户保持默认即可。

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

由 CI 自动生成，j20UpdateMod 读取。冻结字段：`schema_version`、`latest.version`（`YYYY.MM.DD-NNN`）、`latest.packages[]` 的 `mc_version` / `loader` / `asset_name` / `release_url` / `md5` / `size`。`loader` 仅限 forge/fabric/neoforge；VP 包只进可选字段 `vp_packages`。只增不删，禁止改名/改含义。

版本号语义：`YYYY.MM.DD` 为发布日期（UTC），`NNN` 为**全局发布序号**——自 001 起每次发布 +1，不随日期重置（只冻结格式，序号连续递增便于比对新旧）。

## sources.example.json — 下载渠道清单（权威模板）

仓库根 `sources.example.json` 是 j20UpdateMod 内置 `sources.json` 的权威来源，渠道变更以本文件为准同步：

- `manifest_url` / `manifest_mirrors[]` — manifest.json 下载地址（jsdelivr 只能镜像 manifest 等**仓库内文件**，不能镜像 Release 资产）；
- `channels[]` — Release 资产下载渠道，资产 URL 拼法：`{channel.base_url}/{YYYY.MM.DD-NNN}/{asset_name}`，按 `priority` 升序依次回退；
- 一致性要求（模组侧断言，两侧共同遵守）：**先资产后 manifest** 下载；镜像资产必须与 GitHub Release **字节一致**（按 manifest 内 `md5` 校验），不一致即弃用该镜像。
