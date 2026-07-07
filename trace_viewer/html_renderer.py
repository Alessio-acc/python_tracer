import html
import json
from pathlib import Path


TEMPLATE_PATH = Path(__file__).with_name("template.html")


def render_html_document(blocks, edges, function_names, class_defs):
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    svg = _render_svg(blocks, edges, class_defs)
    legend = _render_legend(function_names, class_defs)
    blocks_json = json.dumps(blocks, ensure_ascii=True)

    return (
        template
        .replace("__SVG__", svg)
        .replace("__LEGEND__", legend)
        .replace("__BLOCKS_JSON__", blocks_json)
    )


def _render_svg(blocks, edges, class_defs):
    node_width = 520
    node_height = 100
    row_gap = 38
    left_margin = 32
    top_margin = 40
    svg_width = 900
    svg_height = top_margin * 2 + len(blocks) * (node_height + row_gap)
    rendered_width = int(svg_width * 0.8)
    rendered_height = int(svg_height * 0.8)
    node_positions = {}
    svg = [
        f'<svg width="{rendered_width}" height="{rendered_height}" '
        f'viewBox="0 0 {svg_width} {svg_height}" xmlns="http://www.w3.org/2000/svg">',
        "<defs>",
        '<marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#6b7280" />',
        "</marker>",
        "</defs>",
    ]

    for index, block in enumerate(blocks):
        x = left_margin + min(block["depth"], 5) * 46
        y = top_margin + index * (node_height + row_gap)
        node_positions[block["id"]] = (x, y)

    for left, right in edges:
        x1, y1 = node_positions[left]
        x2, y2 = node_positions[right]
        svg.append(
            f'<path d="M {x1 + node_width / 2} {y1 + node_height} '
            f'L {x2 + node_width / 2} {y2 - 8}" '
            'stroke="#6b7280" stroke-width="1.5" fill="none" marker-end="url(#arrow)" />'
        )

    for block in blocks:
        x, y = node_positions[block["id"]]
        style = class_defs[block["function"]]
        dash_attr = (
            f' stroke-dasharray="{style["dasharray"]}"'
            if style["dasharray"]
            else ""
        )
        label_lines = _block_label(block)
        svg.append(
            f'<g class="node" data-block-id="{block["id"]}" tabindex="0">'
            f'<rect x="{x}" y="{y}" width="{node_width}" height="{node_height}" '
            f'rx="8" fill="{style["fill"]}" stroke="{style["stroke"]}" '
            f'stroke-width="2"{dash_attr} />'
        )

        for line_index, label_line in enumerate(label_lines[:3]):
            if not label_line:
                continue

            weight = "700" if line_index == 0 else "400"
            font_size = "21" if line_index == 0 else "17"
            svg.append(
                f'<text x="{x + 20}" y="{y + 34 + line_index * 23}" '
                f'font-family="Segoe UI, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="{weight}" fill="#111827">'
                f'{html.escape(label_line)}</text>'
            )

        svg.append("</g>")

    svg.append("</svg>")
    return "".join(svg)


def _render_legend(function_names, class_defs):
    legend_items = []

    for function in function_names:
        style = class_defs[function]
        dash_attr = (
            f' stroke-dasharray="{style["dasharray"]}"'
            if style["dasharray"]
            else ""
        )
        legend_items.append(
            '<div class="legend-item">'
            '<svg class="legend-swatch" viewBox="0 0 22 16" aria-hidden="true">'
            f'<rect x="2" y="2" width="18" height="12" rx="3" '
            f'fill="{style["fill"]}" stroke="{style["stroke"]}" '
            f'stroke-width="2"{dash_attr} /></svg>'
            f'{html.escape(function)}</div>'
        )

    return "".join(legend_items)


def _block_label(block):
    extras = []

    if block["loops"]:
        extras.append("loop")

    if block["return_value"]:
        extras.append("return")

    if block["exception"]:
        extras.append("exception")

    flags = " - ".join(extras)
    return [
        f"{block['function']} #{block['number']}",
        f"{block['file']}:{block['start_line']}",
        flags,
    ]
