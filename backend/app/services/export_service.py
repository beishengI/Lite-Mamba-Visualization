"""导出 Service"""

import csv
import io
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.experiment import Experiment


def _fetch_experiments(db: Session, experiment_ids: list[str]) -> list[Experiment]:
    return (
        db.query(Experiment)
        .filter(Experiment.exp_id.in_(experiment_ids))
        .order_by(Experiment.id)
        .all()
    )


def export_csv(db: Session, experiment_ids: list[str]) -> str:
    """导出实验数据为 CSV 格式"""
    experiments = _fetch_experiments(db, experiment_ids)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "exp_id", "model_name", "exp_group",
        "dice_tc", "dice_wt", "dice_et", "dice_avg",
        "hd95_tc", "hd95_wt", "hd95_et", "hd95_avg",
        "params_m", "flops_g", "inference_time_s", "fps", "gpu_memory_gb",
    ])

    for exp in experiments:
        m = exp.metric
        if m:
            writer.writerow([
                exp.exp_id, exp.model_name, exp.exp_group,
                m.dice_tc, m.dice_wt, m.dice_et, m.dice_avg,
                m.hd95_tc, m.hd95_wt, m.hd95_et, m.hd95_avg,
                m.params_m, m.flops_g, m.inference_time_s, m.fps, m.gpu_memory_gb,
            ])

    return output.getvalue()


def export_latex(db: Session, experiment_ids: list[str]) -> str:
    """导出实验数据为 LaTeX 表格格式"""
    experiments = _fetch_experiments(db, experiment_ids)

    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        "\\caption{实验对比结果}",
        "\\begin{tabular}{l|c|c|c|c|c}",
        "\\hline",
        "实验编号 & Avg Dice & Avg HD95 & Params(M) & FLOPs(G) & Time(s) \\\\",
        "\\hline",
    ]

    for exp in experiments:
        m = exp.metric
        if m:
            lines.append(
                f"{exp.exp_id} & {m.dice_avg:.4f} & {m.hd95_avg:.4f} & "
                f"{m.params_m:.3f} & {m.flops_g:.3f} & {m.inference_time_s:.4f} \\\\"
            )

    lines.extend([
        "\\hline",
        "\\end{tabular}",
        "\\end{table}",
    ])

    return "\n".join(lines)


def export_markdown(db: Session, experiment_ids: list[str]) -> str:
    """导出完整 Markdown 报告：含标题、摘要、对比表、章节说明"""
    experiments = _fetch_experiments(db, experiment_ids)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = []
    # 报头
    lines.append("# Lite-Mamba 实验报告")
    lines.append("")
    lines.append(f"> **生成时间**：{now}  ")
    lines.append(f"> **实验数量**：{len(experiments)}  ")
    lines.append(f"> **数据集**：BraTS-2023-GLI  ")
    lines.append("> **任务**：Multimodal MRI Brain Tumor Segmentation")
    lines.append("")
    lines.append("---")
    lines.append("")

    # 摘要：找出最佳 Dice / 最少参数 / 最快推理
    valid = [e for e in experiments if e.metric]
    if valid:
        best_dice = max(valid, key=lambda e: e.metric.dice_avg)
        least_params = min(valid, key=lambda e: e.metric.params_m)
        fastest = min(valid, key=lambda e: e.metric.inference_time_s)

        lines.append("## 一、摘要")
        lines.append("")
        lines.append(f"- **最佳 Dice**：`{best_dice.exp_id}` {best_dice.model_name} — Dice = {best_dice.metric.dice_avg:.4f}")
        lines.append(f"- **最少参数**：`{least_params.exp_id}` {least_params.model_name} — Params = {least_params.metric.params_m:.3f}M")
        lines.append(f"- **最快推理**：`{fastest.exp_id}` {fastest.model_name} — Time = {fastest.metric.inference_time_s:.4f}s")
        lines.append("")

    # 综合对比表
    lines.append("## 二、综合指标对比")
    lines.append("")
    lines.append("| 实验编号 | 模型名称 | 分组 | Dice(TC/WT/ET/Avg) | HD95(TC/WT/ET/Avg) | Params(M) | FLOPs(G) | Time(s) | FPS |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for exp in experiments:
        m = exp.metric
        if not m:
            continue
        dice_str = f"{m.dice_tc:.4f} / {m.dice_wt:.4f} / {m.dice_et:.4f} / **{m.dice_avg:.4f}**"
        hd95_str = f"{m.hd95_tc:.2f} / {m.hd95_wt:.2f} / {m.hd95_et:.2f} / **{m.hd95_avg:.2f}**"
        lines.append(
            f"| `{exp.exp_id}` | {exp.model_name} | {exp.exp_group} | {dice_str} | {hd95_str} "
            f"| {m.params_m:.3f} | {m.flops_g:.3f} | {m.inference_time_s:.4f} | {m.fps:.2f} |"
        )
    lines.append("")

    # 肿瘤区域说明
    lines.append("## 三、肿瘤区域定义")
    lines.append("")
    lines.append("- **NCR/NET** (label 1)：坏死与非增强肿瘤核心")
    lines.append("- **Edema** (label 2)：瘤周水肿")
    lines.append("- **ET** (label 3)：增强肿瘤")
    lines.append("")
    lines.append("区域聚合公式：")
    lines.append("")
    lines.append("- `TC` (Tumor Core) = 1 + 3")
    lines.append("- `WT` (Whole Tumor) = 1 + 2 + 3")
    lines.append("- `ET` (Enhancing Tumor) = 3")
    lines.append("")

    # 复杂度与效率
    if valid:
        lines.append("## 四、复杂度与推理效率")
        lines.append("")
        lines.append("| 实验编号 | Params(M) | FLOPs(G) | Time(s) | FPS | GPU Memory(GB) |")
        lines.append("|---|---|---|---|---|---|")
        for exp in valid:
            m = exp.metric
            lines.append(
                f"| `{exp.exp_id}` | {m.params_m:.3f} | {m.flops_g:.3f} "
                f"| {m.inference_time_s:.4f} | {m.fps:.2f} | {m.gpu_memory_gb:.2f} |"
            )
        lines.append("")

    # 页脚
    lines.append("---")
    lines.append("")
    lines.append("*湖北医药学院 · Lite-Mamba Research Group*  ")
    lines.append("*Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation*")

    return "\n".join(lines)


def export_pdf(db: Session, experiment_ids: list[str]) -> bytes:
    """导出 PDF 报告：优先用 WeasyPrint，不可用时回退到 ReportLab，再不可用抛错"""
    markdown = export_markdown(db, experiment_ids)

    # 优先 WeasyPrint（HTML→PDF，支持 CSS，排版好）
    try:
        from weasyprint import HTML
        html = _markdown_to_html(markdown)
        return HTML(string=html).write_pdf()
    except ImportError:
        pass

    # 回退 ReportLab
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        )
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        import os

        # 注册中文字体（Windows 自带）
        font_path = r"C:\Windows\Fonts\msyh.ttc"
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont("MSYH", font_path))
                base_font = "MSYH"
            except Exception:
                base_font = "Helvetica"
        else:
            base_font = "Helvetica"

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                topMargin=2 * cm, bottomMargin=2 * cm,
                                leftMargin=2 * cm, rightMargin=2 * cm)

        styles = getSampleStyleSheet()
        h1 = ParagraphStyle("H1", parent=styles["Heading1"],
                            fontName=base_font, fontSize=18, spaceAfter=12)
        h2 = ParagraphStyle("H2", parent=styles["Heading2"],
                            fontName=base_font, fontSize=14, spaceAfter=8)
        body = ParagraphStyle("Body", parent=styles["BodyText"],
                              fontName=base_font, fontSize=10, leading=16)
        meta = ParagraphStyle("Meta", parent=body, textColor=colors.grey, fontSize=9)

        experiments = _fetch_experiments(db, experiment_ids)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        story = []
        story.append(Paragraph("Lite-Mamba 实验报告", h1))
        story.append(Paragraph(
            f"生成时间：{now}　|　实验数量：{len(experiments)}　|　数据集：BraTS-2023-GLI",
            meta
        ))
        story.append(Spacer(1, 0.5 * cm))

        # 摘要
        valid = [e for e in experiments if e.metric]
        if valid:
            best_dice = max(valid, key=lambda e: e.metric.dice_avg)
            least_params = min(valid, key=lambda e: e.metric.params_m)
            fastest = min(valid, key=lambda e: e.metric.inference_time_s)
            story.append(Paragraph("一、摘要", h2))
            story.append(Paragraph(
                f"最佳 Dice：{best_dice.exp_id} {best_dice.model_name} = {best_dice.metric.dice_avg:.4f}", body))
            story.append(Paragraph(
                f"最少参数：{least_params.exp_id} {least_params.model_name} = {least_params.metric.params_m:.3f}M", body))
            story.append(Paragraph(
                f"最快推理：{fastest.exp_id} {fastest.model_name} = {fastest.metric.inference_time_s:.4f}s", body))
            story.append(Spacer(1, 0.4 * cm))

        # 综合对比表
        story.append(Paragraph("二、综合指标对比", h2))
        header = ["编号", "模型", "分组", "Dice Avg", "HD95 Avg", "Params(M)", "FLOPs(G)", "Time(s)"]
        data = [header]
        for exp in valid:
            m = exp.metric
            data.append([
                exp.exp_id, exp.model_name[:18], exp.exp_group,
                f"{m.dice_avg:.4f}", f"{m.hd95_avg:.2f}",
                f"{m.params_m:.3f}", f"{m.flops_g:.3f}", f"{m.inference_time_s:.4f}"
            ])

        tbl = Table(data, repeatRows=1, colWidths=[
            1.4 * cm, 4 * cm, 1.6 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm
        ])
        tbl.setStyle(TableStyle([
            ("FONT", (0, 0), (-1, -1), base_font, 8),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#00857A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E8E4DC")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F2EC")]),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 0.4 * cm))

        # 页脚
        story.append(Paragraph("湖北医药学院 · Lite-Mamba Research Group", meta))

        doc.build(story)
        return buf.getvalue()

    except ImportError:
        raise RuntimeError(
            "PDF 导出需要 weasyprint 或 reportlab。请安装：pip install weasyprint"
            " 或 pip install reportlab"
        )


def _markdown_to_html(md: str) -> str:
    """简易 Markdown→HTML 转换（避免引入 markdown 依赖）"""
    import re
    lines = md.split("\n")
    html_lines = []
    in_table = False
    in_list = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            if in_table:
                html_lines.append("</tbody></table>")
                in_table = False
            html_lines.append("")
            continue

        # 标题
        if stripped.startswith("## "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f"<h2>{stripped[3:]}</h2>")
        elif stripped.startswith("# "):
            html_lines.append(f"<h1>{stripped[2:]}</h1>")
        elif stripped.startswith("> "):
            # 引用块
            content = stripped[2:]
            content = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", content)
            html_lines.append(f"<p class='meta'>{content}</p>")
        elif stripped.startswith("- "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            content = stripped[2:]
            content = re.sub(r"`(.+?)`", r"<code>\1</code>", content)
            html_lines.append(f"<li>{content}</li>")
        elif stripped.startswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if all(set(c) <= set("-: ") for c in cells):
                # 分隔行，跳过
                continue
            if not in_table:
                html_lines.append("<table><thead><tr>")
                for c in cells:
                    html_lines.append(f"<th>{c}</th>")
                html_lines.append("</tr></thead><tbody>")
                in_table = True
            else:
                html_lines.append("<tr>")
                for c in cells:
                    # 处理 **粗体**
                    c = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", c)
                    html_lines.append(f"<td>{c}</td>")
                html_lines.append("</tr>")
        elif stripped == "---":
            html_lines.append("<hr/>")
        else:
            html_lines.append(f"<p>{stripped}</p>")

    if in_list:
        html_lines.append("</ul>")
    if in_table:
        html_lines.append("</tbody></table>")

    body = "\n".join(html_lines)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4; margin: 2cm; }}
  body {{ font-family: 'Source Serif 4', 'Songti SC', 'Microsoft YaHei', serif; color: #1A1A1A; line-height: 1.6; }}
  h1 {{ font-size: 22pt; color: #00857A; border-bottom: 2px solid #00857A; padding-bottom: 8px; }}
  h2 {{ font-size: 14pt; color: #1A1A1A; margin-top: 18px; border-left: 3px solid #00857A; padding-left: 8px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 9pt; }}
  th {{ background: #00857A; color: white; padding: 6px 8px; text-align: left; }}
  td {{ padding: 6px 8px; border-bottom: 1px solid #E8E4DC; }}
  tr:nth-child(even) td {{ background: #F5F2EC; }}
  code {{ font-family: 'IBM Plex Mono', monospace; background: #F5F2EC; padding: 1px 4px; border-radius: 2px; font-size: 90%; }}
  .meta {{ color: #7A7A7A; font-size: 9pt; }}
  hr {{ border: none; border-top: 1px solid #E8E4DC; margin: 16px 0; }}
  ul {{ padding-left: 20px; }}
  li {{ margin: 4px 0; }}
</style>
</head>
<body>
{body}
</body>
</html>"""

