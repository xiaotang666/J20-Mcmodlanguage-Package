# CraftLingo 外部翻译作业格式

> 工具：[方块译匠 · CraftLingo](https://github.com/xiaotang666/CraftLingo)（Windows 桌面端 MC 整合包汉化工具）。
> 本文约定 CraftLingo 与外部翻译（LLM / 人工）之间的交换格式；翻译质量规范本身见 [style-guide/README.md](../style-guide/README.md)。

## 一、AI 生成标注（工具侧约定）

1. 由 AI 生成或 AI 润色的译文属于 AI 生成内容，需要能被识别、方便后续人工复核与修改。
2. 工具**不会在 lang JSON 中写入任何注释键**，也不会改动译文本身；打包时会在**资源包同级目录**生成 `AI生成条目.txt` 清单，逐条列出模组、键、原文与译文。
3. 外部翻译只需在 `targetText` 中填写**纯译文**：不要把「AI 生成」等注释写进译文，也不要自行添加 `.__ai_note` 之类的键——AI 生成标注由工具在导入 / 打包时统一记录。
4. 创意译法、低置信度或需要特别说明的条目，在最终回复的**文字**中单独列出，不要写入译文。

`AI生成条目.txt` 内容形态（逐条列出，方便用户核对与复核）：

```
[模组] redcedar
  block.redcedar.red_cedar_log
    原文：Red Cedar Log
    译文：红柏木原木
  item.redcedar.magic_wand
    原文：Magic Wand
    译文：魔法杖
```

## 二、待翻译文件格式

待翻译文件是一个 JSON，包含 `schemaVersion`、`jobId`、`targetLanguage`、`entries` 四个字段。
只需把 `entries` 中每个对象的 `targetText` 填成目标语言，其余字段（`entryId`、`modId`、`sourceFile`、`key`、`sourceText`）必须保持原样：

- 不得增删条目；
- 不得修改 `entryId`；
- 不得改动占位符、格式码的位置与数量；
- 只返回 JSON，不要包含 markdown 代码块标记或其他解释文字；
- 必须原样保留并返回 `entries` 中每个条目的全部原有字段，只填写 `targetText`；
- 不要新增输入中不存在的字段，也不要删除或重命名原有字段，否则无法正确导回工具；
- 以 JSON 结构为准返回，无需另外输出 zh_cn.json。

完整实例（节选，实际以文件中的条目为准）：

```json
{
  "schemaVersion": 1,
  "jobId": "translate-20261125-120000",
  "targetLanguage": "zh_cn",
  "entries": [
    {
      "entryId": "1f0c9a2b7d",
      "modId": "redcedar",
      "sourceFile": "assets/redcedar/lang/en_us.json",
      "key": "block.redcedar.red_cedar_log",
      "sourceText": "Red Cedar Log",
      "targetText": "红柏木原木"
    },
    {
      "entryId": "8b3e4c5d6a",
      "modId": "redcedar",
      "sourceFile": "assets/redcedar/lang/en_us.json",
      "key": "item.redcedar.magic_wand",
      "sourceText": "Magic Wand",
      "targetText": "魔法杖"
    }
  ]
}
```

返回时保持同样的 JSON 结构、把填好的完整内容一并给出，方便直接导入回 CraftLingo。
