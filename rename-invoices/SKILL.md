---
name: rename-invoices
description: This skill should be used when the user asks to "rename invoices", "rename invoice PDFs", "rename PDF by invoice number", "batch rename invoices", "按发票号重命名", "发票重命名", "发票改名", or wants to extract invoice numbers from Chinese VAT invoice PDFs and rename files accordingly.
version: 1.0.0
---

# 发票PDF重命名技能 (Rename Invoices by Number)

## 概述

从中国增值税发票PDF文件中自动提取发票号码（20位数字），并将文件重命名为 `{发票号码}.pdf`。

## 适用场景

- 用户有一批文件名混乱的发票PDF需要整理
- 发票类型：中国增值税专用发票、增值税普通发票（电子发票）
- 发票号码特征：20位纯数字，通常位于票面右上角"发票号码"旁

## 使用方法

当用户请求重命名发票时：

### Step 1: 确认路径

询问用户发票PDF所在的文件夹路径。如果用户未提供，要求用户提供。

### Step 2: 安装依赖

确认 PyMuPDF 已安装：
```bash
pip install PyMuPDF
```

### Step 3: 写入脚本并运行

将 `scripts/rename_invoices.py` 中的脚本内容写入用户工作目录（如 `C:\Users\ASUS\rename_invoices.py`），然后修改 `INVOICE_DIR` 为用户提供的路径。

先用模拟模式运行验证：
```bash
python rename_invoices.py
```

模拟模式（`DRY_RUN = True`）只会打印将要执行的操作而不实际重命名文件。确认无误后，将 `DRY_RUN` 改为 `False` 再运行一次即可实际执行。

### Step 4: 报告结果

向用户报告处理统计：成功重命名、跳过、失败的数量。对于未能提取发票号的文件，建议用户手动处理（可能是扫描件，需要OCR）。

## 脚本关键配置项

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `INVOICE_DIR` | 发票PDF所在文件夹 | 需用户提供 |
| `RECURSIVE` | 是否递归子文件夹 | `False` |
| `SKIP_ALREADY_NAMED` | 跳过已命名的文件 | `True` |
| `DRY_RUN` | 模拟运行（不实际改名） | `True`（首次） |

## 提取策略

脚本按以下优先级提取发票号码：

1. **标签匹配**：查找"发票号码"标签后紧跟的20位数字
2. **No. 匹配**：查找 "No." 后的20位数字
3. **全局搜索**：在文本中找第一个20位连续数字
4. **降级匹配**：10位发票号（旧版发票）
5. **宽松匹配**：8-12位数字且有"发票"上下文

## 安全特性

- 重复发票号检测并自动加后缀
- 目标文件已存在时跳过并报警
- 已按发票号命名的文件默认跳过
- 模拟运行模式防止误操作

## 注意事项

- **扫描件PDF**：如果是图片扫描件而非电子发票，文字提取可能失败，需要使用OCR（如 Tesseract + pdf2image）另行处理
- **加密PDF**：需要先解密
- **非标准格式**：某些特殊格式的发票可能无法自动识别
