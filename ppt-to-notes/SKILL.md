---
name: ppt-to-notes
description: This skill should be used when the user asks to organize PPT/PDF lecture slides into study notes, such as "整理PPT", "整理笔记", "把课件整理成PDF", "convert lecture to notes", or similar requests involving turning course lecture PDFs into a clean, organized PDF study guide.
version: 1.0.0
---

# PPT 课件整理为 PDF 笔记 (ppt-to-notes)

## 概述

将课程 PPT 课件 PDF 整理为结构清晰、排版精美的 PDF 复习笔记。完整流程：PDF 文本提取 → AI 结构化整理为 Markdown → 浏览器渲染为 PDF → 清理中间文件，**最终只保留整理后的 PDF**。

## 适用场景

- 用户有课程 PPT/课件 PDF，希望快速整理为复习笔记
- 用户希望最终只保留 PDF 文件，不保留中间 md/txt 文件
- 适用于包含文字为主的 PPT 课件（不支持扫描版图片 PDF）

## 完整工作流程

### Step 1: 确认输入文件

- 用户提供 `.pdf` 课件文件路径
- 输出 PDF 默认与源文件同目录，文件名加「笔记」后缀以避免覆盖原文
- 如果用户未提供路径，主动询问

### Step 2: 提取 PDF 文本

使用 `pdftotext -layout` 提取文本（需确认工具可用）：

```bash
pdftotext -layout "<input.pdf>" "<output.txt>"
```

### Step 3: 阅读并整理为 Markdown

AI 需仔细阅读提取的文本，按以下原则整理 Markdown：

#### 整理原则

| 原则 | 说明 |
|------|------|
| **保留课程信息** | 课程编号、名称、讲师信息放在标题区 |
| **层次清晰** | 按 PPT 的 Section 划分章节，用 H2/H3 标题层级组织 |
| **表格化** | 对比类、分类型内容优先用表格呈现 |
| **公式化** | 数学公式用 LaTeX `$$` 或 `$` 包裹 |
| **代码标注** | 程序代码用 ` ```cpp ` 等代码块标记 |
| **突出重点** | 关键定义用 `>` 引用块；重要术语用 `**加粗**` |
| **适当补充** | 对过于零散的内容，在不改变原意的前提下做结构化重组 |
| **去除水印** | 去除页码、页脚水印等无关信息 |

#### Markdown 模板结构

```markdown
# 课程编号/名称 — 讲座标题
**讲师**: 姓名 (邮箱)

---

## 目录
1. [章节1](#章节1)
2. [章节2](#章节2)
...

---

## 1. 章节1
...

## 2. 章节2
...
```

#### 文件命名

文件名格式：`<原文件名> 笔记.md`，保存在与源文件相同的目录下。

### Step 4: 转换为 PDF

调用 `md-to-pdf` 技能的脚本：

```bash
python "C:\Users\ASUS\.claude\skills\md-to-pdf\scripts\md_to_pdf.py" "<md文件路径>"
```

### Step 5: 清理中间文件

**重要**: 删除提取的 `.txt` 文件和生成的 `.md` 文件，只保留最终的 PDF：

```bash
rm "<提取的txt文件>"
rm "<生成的md文件>"
```

### Step 6: 报告结果

确认：
- PDF 文件生成成功，告知用户文件位置和大小
- 中间文件已清理
- 简要总结整理的内容要点

## 依赖项

| 依赖 | 说明 | 安装方式 |
|------|------|---------|
| `pdftotext` | PDF 文本提取 (Windows 下 Git Bash 自带) | 无需额外安装 |
| `markdown` | Python Markdown 库 | `pip install markdown` |
| Microsoft Edge (Windows) | 无头浏览器渲染 PDF | 系统自带 |

## 注意事项

- **图片不支持**: 此流程无法提取 PDF 中的图片，仅整理文字内容。如需图片需手动截图补充。
- **扫描版 PDF**: 如果 PDF 是扫描图片版，pdftotext 提取结果会为空，此技能不适用。
- **命名规范**: 输出文件名自动加「笔记」后缀（如 `Lecture 5_v4 笔记.pdf`），避免覆盖原始课件。
- **公式渲染**: 如果 Markdown 中包含 `$$` LaTeX 公式，浏览器渲染时会显示为纯文本格式，不影响阅读。
- **清理确认**: 删除中间文件前确认 PDF 已成功生成。
