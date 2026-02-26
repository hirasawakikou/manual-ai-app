

def save_to_excel(content, filename="manual.xlsx", images=None):
    """
    Saves the markdown-like content to an Excel file with template-faithful layout.
    Includes images extracted from video if provided.
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.utils import get_column_letter
    from datetime import datetime
    import re
    import os
    
    wb = Workbook()
    ws = wb.active
    ws.title = "マニュアル"
    
    # カラム幅設定（テンプレートに近づける）
    ws.column_dimensions['A'].width = 8    # 番号
    ws.column_dimensions['B'].width = 55   # タイトル＋説明
    ws.column_dimensions['C'].width = 65   # 画像（大きく）
    
    # スタイル設定
    title_font = Font(bold=True, size=18)
    header_font = Font(size=10, color="666666")
    step_num_font = Font(bold=True, size=16, color="FFFFFF")
    step_num_fill = PatternFill(start_color="2B5797", end_color="2B5797", fill_type="solid")
    step_title_font = Font(bold=True, size=13)
    desc_font = Font(size=10)
    footer_fill = PatternFill(start_color="F0F0F0", end_color="F0F0F0", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center")
    left_align_top = Alignment(horizontal="left", vertical="top", wrap_text=True)
    left_align_center = Alignment(horizontal="left", vertical="center", wrap_text=True)
    
    # ボーダー定義
    thin_side = Side(style='thin', color='CCCCCC')
    thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    top_border = Border(left=thin_side, right=thin_side, top=thin_side)
    bottom_border = Border(left=thin_side, right=thin_side, bottom=thin_side)
    
    # パース
    lines = content.split('\n')
    title = "業務マニュアル"
    step_pattern = re.compile(r'^##\s*(\d+)\s+(.+)$')
    timestamp_pattern = re.compile(r'\[TIMESTAMP:\s*([^\]]+)\]')
    image_pattern = re.compile(r'!\[.*?\]\((.+?)\)')
    remarks = []
    caution_keywords = ['備考', '注意', 'ポイント', '警告', '> ⚠']
    
    # まずパースしてステップを収集
    steps = []
    current_step = None
    current_title = ""
    current_description = []
    current_image = None
    in_remarks_section = False
    
    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue
            
        # マニュアルタイトル
        if line_stripped.startswith('# ') and not line_stripped.startswith('## '):
            title = line_stripped[2:]
            continue
        
        # 備考・注意点セクションの開始検出
        # remove ** just in case model still outputs it, but mainly look for clean keywords
        clean_line_check = line_stripped.replace('**', '')
        is_caution_header = any(kw in clean_line_check for kw in caution_keywords)
        
        if is_caution_header:
            in_remarks_section = True
            clean_remark = line_stripped
            # Remove MD bold syntax if present
            for kw in ['**備考**:', '**備考:', '備考:', '**注意**:', '**注意:', '注意:', '**ポイント**:', '**ポイント:', 'ポイント:', '**警告**:', '**警告:', '警告:', '> ⚠', '> **注意']:
                clean_remark = clean_remark.replace(kw, '')
            clean_remark = clean_remark.replace('**', '') # remove residual stars
            clean_remark = clean_remark.strip().strip('*').strip()
            if clean_remark:
                remarks.append(clean_remark)
            continue
            
        if in_remarks_section:
            if step_pattern.match(line_stripped):
                in_remarks_section = False
            else:
                # タイムスタンプは備考から除外
                if timestamp_pattern.search(line_stripped):
                    continue

                clean_line = line_stripped.strip('- ').strip()
                if clean_line:
                    remarks.append(clean_line)
                continue
        
        # 画像タグ
        img_match = image_pattern.search(line_stripped)
        if img_match:
            current_image = img_match.group(1)
            continue
        
        # ステップ見出し
        step_match = step_pattern.match(line_stripped)
        if step_match:
            in_remarks_section = False
            
            if current_step is not None:
                steps.append({
                    'num': current_step,
                    'title': current_title,
                    'desc': '\n'.join(current_description).strip(),
                    'image': current_image
                })
            
            current_step = step_match.group(1)
            current_title = step_match.group(2)
            current_description = []
            current_image = None
            continue
        
        # タイムスタンプは説明から除外
        if timestamp_pattern.search(line_stripped):
            continue
        
        # 説明テキスト
        if current_step is not None and not line_stripped.startswith('---'):
            current_description.append(line_stripped)
    
    # 最後のステップを保存
    if current_step is not None:
        steps.append({
            'num': current_step,
            'title': current_title,
            'desc': '\n'.join(current_description).strip(),
            'image': current_image
        })
    
    # ==================== Excel出力 ====================
    
    # Row 1: ヘッダー（右上に日付）
    ws.merge_cells('A1:B1')
    ws['C1'] = f"社内用マニュアル\n{datetime.now().strftime('%Y年%m月%d日')}"
    ws['C1'].font = header_font
    ws['C1'].alignment = Alignment(horizontal="right", vertical="top")
    ws.row_dimensions[1].height = 35
    
    # Row 2: タイトル（中央）
    ws.merge_cells('A2:C2')
    ws['A2'] = title
    ws['A2'].font = title_font
    ws['A2'].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 50
    
    # Row 3: カラムヘッダー
    col_header_font = Font(bold=True, size=10, color="FFFFFF")
    col_header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    col_header_align = Alignment(horizontal="center", vertical="center")
    for col_idx, col_label in [(1, "No."), (2, "作業内容"), (3, "参考画像")]:
        cell = ws.cell(row=3, column=col_idx, value=col_label)
        cell.font = col_header_font
        cell.fill = col_header_fill
        cell.alignment = col_header_align
        cell.border = thin_border
    ws.row_dimensions[3].height = 25
    
    current_row = 4
    
    # 各ステップ（2行構成）
    for i, step in enumerate(steps):
        row1 = current_row       # タイトル行
        row2 = current_row + 1   # 説明行
        
        # 行の高さ
        ws.row_dimensions[row1].height = 30    # タイトル行
        ws.row_dimensions[row2].height = 250   # 説明＋画像行（大きく）
        
        # --- A列: ステップ番号（2行結合） ---
        ws.merge_cells(f'A{row1}:A{row2}')
        cell_num = ws.cell(row=row1, column=1, value=step['num'])
        cell_num.font = step_num_font
        cell_num.fill = step_num_fill
        cell_num.alignment = center_align
        cell_num.border = top_border
        # 結合下セルにもボーダーを設定
        ws.cell(row=row2, column=1).border = bottom_border
        
        # --- B列 row1: タイトル（太字） ---
        cell_title = ws.cell(row=row1, column=2, value=step['title'])
        cell_title.font = step_title_font
        cell_title.alignment = left_align_center
        cell_title.border = top_border
        
        # --- B列 row2: 説明テキスト ---
        cell_desc = ws.cell(row=row2, column=2, value=step['desc'])
        cell_desc.font = desc_font
        cell_desc.alignment = left_align_top
        cell_desc.border = bottom_border
        
        # --- C列: 画像（2行結合） ---
        ws.merge_cells(f'C{row1}:C{row2}')
        ws.cell(row=row1, column=3).border = top_border
        ws.cell(row=row2, column=3).border = bottom_border
        
        # 画像挿入（imagesリストから or パースした画像パスから）
        img_path = None
        if images and i < len(images):
            if os.path.exists(images[i]):
                img_path = images[i]
        if img_path is None and step['image'] and os.path.exists(step['image']):
            img_path = step['image']
        
        if img_path:
            try:
                from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
                
                img = XLImage(img_path)
                
                # TwoCellAnchor: C列(index=2)の row1 から D列(index=3)の row2+1 まで
                padding_emu = 5 * 9525  # 5px padding (1px = 9525 EMU)
                
                _from = AnchorMarker(col=2, colOff=padding_emu, row=row1 - 1, rowOff=padding_emu)
                to = AnchorMarker(col=3, colOff=-padding_emu, row=row2, rowOff=-padding_emu)
                
                img.anchor = TwoCellAnchor(_from=_from, to=to)
                ws.add_image(img)
            except Exception:
                pass
        
        # 次のステップへ（2行使ったので +2）
        current_row += 2
    
    # 空行
    ws.row_dimensions[current_row].height = 15
    current_row += 1
    
    # フッター: 備考欄ヘッダー
    ws.row_dimensions[current_row].height = 28
    ws.merge_cells(f'A{current_row}:C{current_row}')
    cell_header = ws.cell(row=current_row, column=1, value="【 備考・注意事項 】")
    cell_header.font = Font(bold=True, size=11, color="FFFFFF")
    cell_header.fill = PatternFill(start_color="2B5797", end_color="2B5797", fill_type="solid")
    cell_header.alignment = Alignment(horizontal="center", vertical="center")
    cell_header.border = thin_border
    current_row += 1
    
    # フッター: 備考欄内容
    if remarks:
        remarks_text = "\n".join([f"• {r}" for r in remarks])
        ws.merge_cells(f'A{current_row}:C{current_row}')
        cell_footer = ws.cell(row=current_row, column=1, value=remarks_text)
        cell_footer.fill = footer_fill
        cell_footer.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        cell_footer.border = thin_border
        ws.row_dimensions[current_row].height = max(50, len(remarks) * 25)
    else:
        ws.merge_cells(f'A{current_row}:C{current_row}')
        cell_footer = ws.cell(row=current_row, column=1, 
            value="• 何かご不明な点やエラーがございましたら、サポート担当までご連絡ください。")
        cell_footer.fill = footer_fill
        cell_footer.alignment = Alignment(horizontal="left", vertical="center")
        cell_footer.border = thin_border
        ws.row_dimensions[current_row].height = 40
    
    wb.save(filename)
    return filename
