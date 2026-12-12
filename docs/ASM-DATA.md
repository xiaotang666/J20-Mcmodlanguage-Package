# asm/ 硬编码替换数据规范（j20 汉化 mod 消费）
——j20 汉化 mod 内置 ASM 替换器的数据规范，2026-12-12

## 0. 定位
`asm/` 是**纯数据**：通用壳（j20 汉化 mod）内置轻量 ASM 替换器，按目录拉取消费。
开发一次的是壳，持续维护的是本目录内容。

## 1. 目录结构
```
asm/<modid>/<mc版本组>/
├── _meta.json          元信息：name/authors/desc/mod_version/mc_version/last_verified
├── files/              写入游戏根的文件树，内部镜像目标路径（无写入需求则无此目录）
│   └── <写入目录的路径>/...
└── <类全路径>.json     逐类替换文件（路径即目标类：com/foo/Bar.json → com.foo.Bar）
```
- 版本组命名与资源包一致（1.20 / 1.21 / 26.1 / 26.2 / 26.3），沿回退链复用。
- 同一 mod 同时需要替换与写入时，`files/` 与类路径目录**同级**（例：`eternal_cultivation/1.21/{_meta.json, files/, com/…}`）。

## 2. 逐类替换文件格式
```json
{ "pairs": [ { "key": "原文", "value": "译文" } ] }
```
- `key` 与目标类常量池字面量**逐字节一致**（含空格、格式码、`\u0001`）。
- `value` 含 `\u0001` 占位符时，个数必须与 `key` 对齐——拼接模板照常替换（含 BootstrapMethods 静态参数，这是 VP 够不到的部分）。
- 同一文件内 `key` 不重复；同 key 需不同译文时本就该在不同类文件里，天然支持。
- 类名由路径推导，文件内不写类名。

## 3. 处理规则（壳的行为约定）
- **只替换硬编码**：语言机制/资源包可汉化的内容（lang 键、patchouli zh_cn 目录、guide 同名覆盖）一律不进 asm——资源包管资源包，asm 管代码。
- **软失败**：key 未命中 → 记日志 + 跳过该条，绝不让游戏崩溃；mod 更新后未命中即自动失效，等库目录更新即可（"维护内容=库目录"闭环）。
- **按需拉取**：扫描 `mods/` 与部署目录 `j20/<modid>/` 求交集，有交集才消费，无则跳过。
- 时机：类替换在类加载期（常量池 / BootstrapMethods 重写）；`files/` 写入在启动早期，带版本戳防覆盖用户手改。

## 4. 发布与部署
- 发布资产：`asm-data-{mc_version}.zip`，内部 = `asm/` 子树（`<modid>/<mcver>/…`）。
- j20UpdateMod 解压到游戏根 `j20/`；壳读 `j20/<modid>/<mcver>/`。

## 5. 入库门禁
`src/compatibility-checker/check_asm_structure.py`：每 `<modid>/<mcver>/` 必有 `_meta.json`（含 last_verified）；逐类文件 pairs 形态合法、key/value 均为非空字符串、`\u0001` 个数对齐、key 不重复；路径推导类名合法（点分小驼峰形态）。

## 6. 与资源包的分界速查
| 内容 | 归属 |
|---|---|
| lang 键（物品/实体/消息） | 资源包 zh_cn.json（合并管线） |
| Patchouli 图鉴 | 资源包 zh_cn/ 目录 |
| 写死读取的非 lang 资源（如 guide/en_us.json） | 资源包同名覆盖白名单 |
| 类常量池硬编码文本（含拼接模板） | **asm/** |
| 游戏根文件写入（任务/配置文件等） | **asm/<modid>/<mcver>/files/** |
