---
name: md-to-pdf
description: This skill should be used when the user asks to convert a Markdown file to PDF, such as "convert md to pdf", "md转pdf", "markdown to pdf", "把md转成pdf", "把markdown转成pdf", or wants to export a .md file as a formatted PDF document.
version: 1.0.0
---

# Markdown 转 PDF 技能 (md-to-pdf)

## 概述

将 Markdown 文件（含 LaTeX 数学公式）转换为格式精美的 PDF 文档。LaTeX 公式（`$...$` 和 `$$...$$`）会被自动转换为可读的 Unicode 数学符号（如 `½`、`²`、`∫`、`θ`、`ω` 等），无需浏览器端 JS 渲染。通过 Python `markdown` 库将 MD 解析为 HTML，再由浏览器无头模式渲染为 PDF。

## 适用场景

- 用户想把 `.md` 文件导出为 PDF 以便分享、打印或演示
- 支持中文内容，自动使用系统自带中文字体

## 使用方法

当用户请求转换 Markdown 为 PDF 时：

### Step 1: 确认输入输出路径

- 输入：用户指定的 `.md` 文件路径
- 输出：默认与源文件同目录同名（`.pdf` 扩展名），或用户指定的输出路径

如果用户未提供文件路径，要求用户提供。

### Step 2: 安装依赖

确认 Python `markdown` 包已安装：
```bash
pip install markdown
```

### Step 3: 运行脚本

将 `scripts/md_to_pdf.py` 写入工作目录（如 `C:\Users\ASUS\md_to_pdf.py`），然后运行：

```bash
python md_to_pdf.py "<md文件路径>" [--output "<输出pdf路径>"]
```

脚本会自动：
1. 将 Markdown 转为带样式的 HTML
2. 调用系统浏览器（Windows: Edge，其他: Chromium/Chrome）无头打印为 PDF
3. 清理中间 HTML 文件
4. 报告结果

### Step 4: 验证并报告

确认 PDF 生成成功，告知用户文件位置和大小。

## 支持的 Markdown 特性

| 特性 | 说明 |
|------|------|
| 标题 (H1-H6) | 层级样式，H1 带底部分割线 |
| LaTeX 数学公式 | `$...$` 行内 / `$$...$$` 块级公式 → Unicode 数学符号 |
| 希腊字母 | `\alpha \beta \theta \omega` 等 → `α β θ ω` |
| 上下标 | `x^2` `v_0` → `x²` `v₀` |
| 分数 | `\frac{a}{b}` → `½`、`(a)/(b)` 等 |
| 根号 | `\sqrt{x}` → `√(x)` |
| 积分/求和 | `\int \sum` → `∫ Σ` |
| 加粗 / 斜体 | 保留强调样式 |
| 引用块 (Blockquote) | 左侧蓝色边框 + 浅蓝背景 |
| 代码块 / 行内代码 | 灰底等宽字体（自动保护不被数学转换影响） |
| 列表 (有序/无序) | 标准缩进 |
| 分割线 (HR) | 细线分隔 |
| 表格 | 标准表格样式 |

## 渲染策略

### Windows
优先使用 Microsoft Edge 无头模式（系统自带，无需额外安装）：
```
msedge.exe --headless --disable-gpu --print-to-pdf=<output> --no-pdf-header-footer file:///<html>
```

### macOS / Linux
- 优先查找 `google-chrome` 或 `chromium`
- 均不可用时降级为 `fpdf2` 纯文本 PDF（会丢失部分格式）

## 脚本关键配置项

脚本顶部可调整的变量：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `CSS_STYLE` | PDF 内嵌样式表 | 针对 A4 纸优化，含中文字体栈 |
| `PAGE_SIZE` | 页面尺寸 | `A4` |
| `MARGIN` | 页边距 | `20mm` |

## 注意事项

- **中文支持**：字体栈优先使用 `Microsoft YaHei`（Windows）、`PingFang SC`（macOS），无需额外安装字体
- **图片**：MD 中的本地图片需使用绝对路径或相对于 MD 文件所在目录的路径
- **复杂表格**：过宽的表格可能在 A4 纸上被截断，建议拆分
- **代码高亮**：如需语法高亮，可额外安装 `pygments` 并在脚本中启用 `codehilite` 扩展
