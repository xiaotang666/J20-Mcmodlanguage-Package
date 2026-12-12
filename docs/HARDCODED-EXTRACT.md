# 硬编码文本提取方法论（零 AI 主干 + AI 仅判边界）
——从 mod jar 完整提取玩家可见硬编码的作业规范，2026-12-12
配套：产出按 [ASM-DATA.md](ASM-DATA.md) 落 `asm/<modid>/<mc版本组>/`。

## 1. 三层过滤架构
JAR → ①常量池提取+宽松过滤 → 候选A → ②调用点上下文判定+value反向匹配 → 候选B → ③AI二分类（仅边界） → 导出 asm 逐类文件 + 校验。

## 2. 第一层：提取面与过滤
- **提取面 = 常量池全量**（CONSTANT_String/UTF-8），禁止只扫 LDC/LDC_W：拼接模板（StringConcatFactory，`\u0001` 占位）挂在 BootstrapMethods 属性不经 LDC，HUD 属性行/图鉴整页文字全是这类（实测占比可观）。
- **过滤宁多勿漏**：全大写、单词、短词、含下划线/点号——一律不据此排除（实测误杀 `CHOOSE A PATH`/`Buy`/`Body`/`Earthroot` 等全是 UI）。技术性排除只认强证据：类名/包名形状、资源路径、翻译键形状（点分小写）、纯占位符模板、纯数字/布尔、长度<2。
- 类级排除：`*DataGen*`/`*Provider*`（datagen 语言源）、`*GameTests*`、`*Mixin*` 调试类。
- 数据结构：`map<string_value, list<use_site>>`——按值索引、按使用点区分（双使用点：一处走 i18n 一处写死，差集法必漏的场景）。

## 3. 第二层：上下文判定（核心）
- 消费方法分类：translatable 系 → 排除；literal/TextComponent/sendMessage 等直出 API → 硬编码确定；拼接/中转/反射/invokedynamic → 候选B。
- **value 反向匹配**：与语言文件 **value** 集合归一匹配（不是 key！）——命中 = "副本硬编码"（作者一处走 i18n 一处写死，最高优先级），译文**直接复用该 lang 键的既有译文**保证与物品名一字不差；未命中 = 纯硬编码。
- 碎片聚类：同一拼接链相邻 LDC 合并评估（`Shift-click stones` + `to deposit.`），译文按碎片镜像拆分。
- 模板串：`\u0001` 个数与位置入元数据，译文占位符必须对齐（导出校验硬约束）。

## 4. 第三层：AI 判定（仅候选B）
- 判据：显示 API（GUI/聊天/tooltip/标题）= 玩家可见；日志、异常、注册名、NBT 键、网络协议、反射目标、资源路径 = 内部。输出严格 JSON 枚举 + 理由，50 条/批。

## 5. 导出与校验
- 分组键 =（原文 × 译文 × 类集合）：同 key 不同译文按类拆条（实测 `Body` 一体魄一炼体、`Cultivation` 一修为一修炼）。
- **校验层（必须）**：①key 真实存在于每个目标类常量池（逐类字节审计）②`\u0001` 个数对齐 ③(key,class) 不重复 ④条目对账：提取=导出+排除（排除带理由落 REVIEW 侧车 JSON 供抽查）。
- 只导出玩家可见文本；运行时计算标签（id→TitleCase、toUpperCase、拼接结果）无常量可抓，属边界，走 Mixin/改包。

## 6. 已知边界
1. 拼接模板的替换依赖消费端（j20 汉化 mod 替换器已支持 BootstrapMethods 静态参数）。
2. key 必须逐字节一致（含空格/格式码），从常量池原样复制，禁止手敲。
