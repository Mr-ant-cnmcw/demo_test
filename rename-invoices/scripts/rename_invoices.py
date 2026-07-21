#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
发票PDF重命名工具
功能：读取文件夹中的PDF发票，提取发票号码，并将文件重命名为发票号码.pdf

适用场景：中国增值税发票（增值税专用发票、增值税普通发票）
发票号码特征：20位数字，通常位于票面右上角"发票号码"旁

用法：
    python rename_invoices.py <发票文件夹路径> [--recursive] [--dry-run] [--ocr]

    python rename_invoices.py "C:/Users/ASUS/Desktop/invoices"
    python rename_invoices.py "C:/Users/ASUS/Desktop/invoices" --ocr
    python rename_invoices.py "C:/Users/ASUS/Desktop/invoices" --recursive --dry-run --ocr
"""

import os
import re
import sys
import argparse
import fitz  # PyMuPDF


# 全局 OCR 实例（延迟加载，避免非 OCR 场景下的开销）
_ocr_reader = None


def _get_ocr_reader():
    """延迟初始化 easyocr Reader（首次调用时加载模型，较慢）"""
    global _ocr_reader
    if _ocr_reader is None:
        print("  [OCR] 正在加载 easyocr 模型（首次较慢，约10-30秒）...")
        import easyocr
        _ocr_reader = easyocr.Reader(['ch_sim', 'en'], gpu=False, verbose=False)
        print("  [OCR] 模型加载完成")
    return _ocr_reader


def _extract_text_via_ocr(doc: fitz.Document, max_pages: int = 1) -> str:
    """通过 OCR 从 PDF 页面图片中提取文字"""
    reader = _get_ocr_reader()
    all_text_parts = []

    for page_num in range(min(len(doc), max_pages)):
        page = doc[page_num]
        # 将页面渲染为图片（150 DPI 平衡速度与精度）
        pix = page.get_pixmap(dpi=150)
        # easyocr 直接接受 numpy 数组
        import numpy as np
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, pix.n
        )
        # 只取 RGB 通道
        if pix.n >= 3:
            img = img[:, :, :3]
        elif pix.n == 4:
            img = img[:, :, :3]  # 去 alpha

        result = reader.readtext(img, detail=0)
        all_text_parts.extend(result)

    return "\n".join(all_text_parts)


def extract_invoice_number_from_pdf(pdf_path: str, use_ocr: bool = False) -> str | None:
    """
    从PDF文件中提取发票号码。
    优先策略：
    1. 直接提取文字层（电子发票）
    2. 如果无文字层且 use_ocr=True，用 OCR 识别扫描件
    """
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        print(f"  [错误] 无法打开PDF: {pdf_path} - {e}")
        return None

    full_text_parts = []

    for page_num in range(min(len(doc), 3)):
        page = doc[page_num]
        text = page.get_text("text")
        full_text_parts.append(text)

    full_text = "\n".join(full_text_parts)

    # 如果文字提取为空且启用了 OCR，尝试 OCR
    if not full_text.strip():
        if use_ocr:
            print(f"  [OCR] 正在识别扫描件: {os.path.basename(pdf_path)}")
            try:
                full_text = _extract_text_via_ocr(doc, max_pages=1)
                if not full_text.strip():
                    print(f"  [OCR] OCR 也未识别出文字")
                    doc.close()
                    return None
                print(f"  [OCR] 识别到 {len(full_text)} 个字符")
            except Exception as e:
                print(f"  [OCR] OCR 失败: {e}")
                doc.close()
                return None
        else:
            print(f"  [警告] PDF中未提取到文字，可能是扫描件。使用 --ocr 参数启用 OCR: {os.path.basename(pdf_path)}")
            doc.close()
            return None

    doc.close()

    # 策略1：查找"发票号码"标签后面的数字
    patterns_label = [
        r'发票号码[：:\s]*(\d{20})',
        r'发票号码.*?[Nn][Oo][.]?\s*(\d{20})',
        r'发票号码.{0,20}?(\d{20})',
        r'[Nn][Oo][.]?\s*(\d{20})',
    ]

    for pattern in patterns_label:
        match = re.search(pattern, full_text, re.DOTALL)
        if match:
            return match.group(1)

    # 策略2：找文本中第一个20位连续数字
    match = re.search(r'(\d{20})', full_text)
    if match:
        return match.group(1)

    # 策略3：尝试找10位发票号（旧版/特殊发票）
    match = re.search(r'发票号码[：:\s]*(\d{10})', full_text)
    if match:
        return match.group(1)

    # 策略4：找8-12位数字串（有"发票"上下文）
    match = re.search(r'发票号码[：:\s]*(\d{8,12})', full_text)
    if match:
        return match.group(1)

    return None


def is_already_named(filename: str) -> bool:
    """检查文件名是否已经是纯数字发票号格式"""
    name_no_ext = os.path.splitext(filename)[0]
    return name_no_ext.isdigit() and len(name_no_ext) in (8, 10, 12, 20)


def collect_pdf_files(directory: str, recursive: bool = False) -> list[str]:
    """收集目录下所有PDF文件"""
    pdf_files = []
    if recursive:
        for root, dirs, files in os.walk(directory):
            for f in files:
                if f.lower().endswith('.pdf'):
                    pdf_files.append(os.path.join(root, f))
    else:
        for f in os.listdir(directory):
            if f.lower().endswith('.pdf'):
                pdf_files.append(os.path.join(directory, f))
    return sorted(pdf_files)


def main():
    parser = argparse.ArgumentParser(
        description="从中国增值税发票PDF中提取发票号并重命名文件"
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=None,
        help="发票PDF所在文件夹路径",
    )
    parser.add_argument(
        "--recursive", "-r",
        action="store_true",
        help="递归处理子文件夹",
    )
    parser.add_argument(
        "--dry-run", "-n",
        action="store_true",
        help="模拟运行，不实际重命名文件",
    )
    parser.add_argument(
        "--no-skip-named",
        action="store_true",
        help="不跳过已按发票号命名的文件（默认会跳过）",
    )
    parser.add_argument(
        "--ocr",
        action="store_true",
        help="对扫描件/图片PDF启用 OCR 识别（需要安装 easyocr）",
    )
    args = parser.parse_args()

    # 如果命令行未提供路径，尝试使用环境变量或交互输入
    invoice_dir = args.directory
    if not invoice_dir:
        invoice_dir = os.environ.get("INVOICE_DIR", "")
    if not invoice_dir:
        invoice_dir = input("请输入发票PDF所在文件夹路径: ").strip().strip('"').strip("'")

    invoice_dir = os.path.abspath(invoice_dir)

    if not os.path.isdir(invoice_dir):
        print(f"错误：文件夹不存在 - {invoice_dir}")
        sys.exit(1)

    skip_named = not args.no_skip_named

    mode_str = "【模拟运行】" if args.dry_run else ""
    ocr_str = " [OCR已启用]" if args.ocr else ""
    print(f"{mode_str} 开始处理发票文件夹: {invoice_dir}{ocr_str}")
    print("-" * 60)

    pdf_files = collect_pdf_files(invoice_dir, args.recursive)
    print(f"共找到 {len(pdf_files)} 个PDF文件\n")
    if not pdf_files:
        print("没有找到PDF文件，请检查路径是否正确。")
        return

    renamed_count = 0
    skipped_count = 0
    failed_count = 0
    ocr_count = 0
    seen_numbers = {}

    for i, pdf_path in enumerate(pdf_files, 1):
        filename = os.path.basename(pdf_path)
        print(f"[{i}/{len(pdf_files)}] 处理: {filename}")

        if skip_named and is_already_named(filename):
            print(f"  跳过（已按发票号命名）")
            skipped_count += 1
            continue

        invoice_no = extract_invoice_number_from_pdf(pdf_path, use_ocr=args.ocr)

        if not invoice_no:
            print(f"  失败：未找到发票号码")
            failed_count += 1
            continue

        if invoice_no in seen_numbers:
            print(f"  警告：发票号 {invoice_no} 与文件 {seen_numbers[invoice_no]} 重复！")
            invoice_no = invoice_no + f"_{i}"

        seen_numbers[invoice_no] = filename

        new_name = f"{invoice_no}.pdf"
        new_path = os.path.join(os.path.dirname(pdf_path), new_name)

        if os.path.exists(new_path):
            print(f"  警告：目标文件已存在 {new_name}，跳过")
            failed_count += 1
            continue

        if args.dry_run:
            print(f"  [模拟] 重命名: {filename} → {new_name}")
        else:
            try:
                os.rename(pdf_path, new_path)
                print(f"  成功: {filename} → {new_name}")
            except Exception as e:
                print(f"  错误: 重命名失败 - {e}")
                failed_count += 1
                continue

        renamed_count += 1

    print("\n" + "=" * 60)
    print("处理完成！")
    print(f"  成功重命名: {renamed_count} 个")
    print(f"  跳过: {skipped_count} 个")
    print(f"  失败: {failed_count} 个")
    if args.dry_run:
        print("  （以上为模拟运行，未实际修改任何文件）")
        print("  确认无误后，去掉 --dry-run 参数再次运行。")
    print("=" * 60)


if __name__ == "__main__":
    main()
