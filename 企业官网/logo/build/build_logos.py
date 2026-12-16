"""育苗智眼 Logo 资产生成器。

用法（在工作区根目录）：
    $env:PYTHONPATH='D:\\企业官网\\logo\\drafts\\pylib'
    .\\.venv\\Scripts\\python.exe logo\\build\\build_logos.py

依赖：fonttools、Pillow；中文字形轮廓取自系统字体 Noto Serif SC / Noto Sans SC，
导出后全部转为路径，不依赖查看设备安装字体。
"""
from __future__ import annotations

import html
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]          # .../logo
PROJECT = ROOT.parent                                # workspace root
RENDER_DIR = ROOT / "build" / "render"
RENDER_DIR.mkdir(parents=True, exist_ok=True)

SANS_PATH = Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
SERIF_PATH = Path(r"C:\Windows\Fonts\NotoSerifSC-VF.ttf")
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

# ---------------------------------------------------------------------------
# 品牌色
# ---------------------------------------------------------------------------
INK_DARK = "#082A22"
INK_LIGHT = "#F3FFF9"
DESC_DARK = "#2F5E52"
DESC_LIGHT = "#A8C6BC"
EN_DARK = "#6F8D84"
EN_LIGHT = "#6F9489"
MONO_DARK = "#0B3329"
MONO_LIGHT = "#EFFFF7"

# ---------------------------------------------------------------------------
# 字体与文字转曲
# ---------------------------------------------------------------------------
_FONT_CACHE: dict[tuple[str, int], TTFont] = {}


def get_font(kind: str, weight: int) -> TTFont:
    key = (kind, weight)
    if key not in _FONT_CACHE:
        path = SERIF_PATH if kind == "serif" else SANS_PATH
        font = TTFont(str(path))
        if "fvar" in font:
            font = instantiateVariableFont(font, {"wght": weight}, inplace=False)
        _FONT_CACHE[key] = font
    return _FONT_CACHE[key]


def measure_text(font: TTFont, text: str, size: float, tracking: float) -> float:
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    scale = size / font["head"].unitsPerEm
    width = 0.0
    for i, ch in enumerate(text):
        glyph = cmap.get(ord(ch))
        if glyph is None:
            raise KeyError(f"字体缺少字符: {ch!r}")
        width += hmtx[glyph][0] * scale
        if i < len(text) - 1:
            width += tracking
    return width


def text_outline(font: TTFont, text: str, size: float, x: float, baseline: float,
                 tracking: float = 0.0, align: str = "left") -> tuple[str, float, float]:
    """返回 (合并后的 path d, 起始 x, 宽度)，坐标已转换为 y 向下的 SVG 坐标。"""
    width = measure_text(font, text, size, tracking)
    if align == "center":
        x -= width / 2
    elif align == "right":
        x -= width
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"]
    scale = size / font["head"].unitsPerEm
    parts: list[str] = []
    cursor = x
    for i, ch in enumerate(text):
        glyph = cmap[ord(ch)]
        pen = SVGPathPen(glyph_set)
        tpen = TransformPen(pen, Transform(scale, 0, 0, -scale, cursor, baseline))
        glyph_set[glyph].draw(tpen)
        d = pen.getCommands().strip()
        if d:
            parts.append(d)
        cursor += hmtx[glyph][0] * scale + tracking
    return " ".join(parts), x, width


# ---------------------------------------------------------------------------
# 标识图形
# ---------------------------------------------------------------------------
# 96 × 96 圆角底板，标识居中并整体上扬 10°。
TILE_TRANSFORM = "translate(14.4 14.4) scale(1.05) rotate(-10 32 32)"


def mark_defs() -> str:
    return """
    <linearGradient id="tileBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#174E3E"/>
      <stop offset="0.52" stop-color="#0A2E25"/>
      <stop offset="1" stop-color="#03140F"/>
    </linearGradient>
    <radialGradient id="tileGlow" cx="0.2" cy="0.06" r="0.9">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.2"/>
      <stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.03"/>
      <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="tileEdge" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#EAFFF5" stop-opacity="0.42"/>
      <stop offset="0.48" stop-color="#EAFFF5" stop-opacity="0.08"/>
      <stop offset="1" stop-color="#76F2C1" stop-opacity="0.2"/>
    </linearGradient>
    <linearGradient id="leafTop" x1="0" y1="0" x2="1" y2="0.55">
      <stop offset="0" stop-color="#EEFFF6"/>
      <stop offset="0.44" stop-color="#80F3C8"/>
      <stop offset="1" stop-color="#2BC996"/>
    </linearGradient>
    <linearGradient id="leafBottom" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#68F3CE"/>
      <stop offset="1" stop-color="#26B7D9"/>
    </linearGradient>
    <linearGradient id="pupilFill" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FFFFFF"/>
      <stop offset="1" stop-color="#A6F6D3"/>
    </linearGradient>
    <linearGradient id="pupilEdge" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.35"/>
      <stop offset="1" stop-color="#0A2B21" stop-opacity="0.35"/>
    </linearGradient>
    <mask id="pupilGap" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64">
      <rect x="0" y="0" width="64" height="64" fill="#FFFFFF"/>
      <circle cx="32" cy="31.5" r="10.7" fill="#000000"/>
    </mask>"""


def tile_frame(with_mark_defs: bool = True) -> str:
    return """
    <g id="tile">
      <rect width="96" height="96" rx="26" fill="url(#tileBg)"/>
      <rect width="96" height="96" rx="26" fill="url(#tileGlow)"/>
      <rect x="0.65" y="0.65" width="94.7" height="94.7" rx="25.35" fill="none"
            stroke="url(#tileEdge)" stroke-width="1.3"/>
      <path d="M25 2.2C13.7 3.9 5.2 12.6 3 24.8" fill="none" stroke="#FFFFFF"
            stroke-opacity="0.3" stroke-width="1.1" stroke-linecap="round"/>
    </g>"""


def mark_group(prefix: str = "", mask_gap: bool = False, mono: str | None = None) -> str:
    """标识主体（64 坐标系，不含底板）。

    mono 传入颜色时输出单色版本；mask_gap=True 时用蒙版镂空瞳孔外圈，
    以便透明背景下边缘干净。
    """
    top = mono or "url(#leafTop)"
    bottom = mono or "url(#leafBottom)"
    ring = mono or "#08231C"
    pupil = mono or "url(#pupilFill)"
    glint = "#FFFFFF" if not mono else mono
    glint_teal = "#17A57F" if not mono else mono
    vein_top = ("#FFFFFF" if not mono else mono)
    vein_bottom = ("#043B30" if not mono else mono)
    leaf_group_attr = ' mask="url(#pupilGap)"' if mask_gap else ""
    out = [f'<g transform="rotate(-10 32 32)">']
    out.append(f'  <g{leaf_group_attr}>')
    out.append(f'    <path d="M6 32C16 9 44 7 58 28C44 20 23 22 6 32Z" fill="{top}"/>')
    out.append('    <path d="M10 30.4C20 18.6 38 16.2 54.3 25.2" fill="none" stroke="%s" '
               'stroke-opacity="%s" stroke-width="0.9" stroke-linecap="round"/>'
               % (vein_top, "0.36" if not mono else "0"))
    out.append(f'    <path d="M6 32C22 54 44 55 58 28C42 43 21 43 6 32Z" fill="{bottom}"/>')
    out.append('    <path d="M10 34.6C22 41.3 38 42.8 54 32.6" fill="none" stroke="%s" '
               'stroke-opacity="%s" stroke-width="0.9" stroke-linecap="round"/>'
               % (vein_bottom, "0.34" if not mono else "0"))
    out.append('  </g>')
    if not mask_gap:
        out.append(f'  <circle cx="32" cy="31.5" r="10.7" fill="{ring}"/>')
    out.append(f'  <circle cx="32" cy="31.5" r="8.6" fill="{pupil}"/>')
    if not mono:
        out.append('  <circle cx="32" cy="31.5" r="8.35" fill="none" stroke="url(#pupilEdge)" stroke-width="0.5"/>')
        out.append('  <circle cx="28.75" cy="28.15" r="2.45" fill="#FFFFFF" opacity="0.95"/>')
        out.append('  <circle cx="35.65" cy="35.25" r="1.35" fill="#17A57F"/>')
    out.append('</g>')
    return "\n    ".join(out)


def tile_mark(prefix: str = "", transform: str = TILE_TRANSFORM) -> str:
    return f"""
    <g transform="{transform}">
      <g transform="rotate(-10 32 32)">
        <path d="M6 32C16 9 44 7 58 28C44 20 23 22 6 32Z" fill="url(#leafTop)"/>
        <path d="M10 30.4C20 18.6 38 16.2 54.3 25.2" fill="none" stroke="#FFFFFF" stroke-opacity="0.36" stroke-width="0.9" stroke-linecap="round"/>
        <path d="M6 32C22 54 44 55 58 28C42 43 21 43 6 32Z" fill="url(#leafBottom)"/>
        <path d="M10 34.6C22 41.3 38 42.8 54 32.6" fill="none" stroke="#043B30" stroke-opacity="0.34" stroke-width="0.9" stroke-linecap="round"/>
        <circle cx="32" cy="31.5" r="10.7" fill="#08231C"/>
        <circle cx="32" cy="31.5" r="8.6" fill="url(#pupilFill)"/>
        <circle cx="32" cy="31.5" r="8.35" fill="none" stroke="url(#pupilEdge)" stroke-width="0.5"/>
        <circle cx="28.75" cy="28.15" r="2.45" fill="#FFFFFF" opacity="0.95"/>
        <circle cx="35.65" cy="35.25" r="1.35" fill="#17A57F"/>
      </g>
    </g>"""


# ---------------------------------------------------------------------------
# SVG 文档
# ---------------------------------------------------------------------------
def svg_doc(viewbox: str, width: int, height: int, body: str, title: str,
            desc: str, extra_defs: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" width="{width}" height="{height}" role="img" aria-labelledby="logoTitle logoDesc">
  <title id="logoTitle">{html.escape(title)}</title>
  <desc id="logoDesc">{html.escape(desc)}</desc>
  <defs>{mark_defs()}{extra_defs}
  </defs>
{body}
</svg>
"""


def build_mark_svg() -> str:
    body = f"""  {tile_frame()}
  {tile_mark()}"""
    return svg_doc("0 0 96 96", 96, 96, body,
                   "育苗智眼 Logo 图标",
                   "深绿色圆角底板中，两片叶构成一只上扬的眼睛，中央是带高光的种形瞳孔。")


def build_symbol_svg() -> str:
    body = f"""  <g transform="rotate(-10 32 32)">
    <g mask="url(#pupilGap)">
      <path d="M6 32C16 9 44 7 58 28C44 20 23 22 6 32Z" fill="url(#leafTop)"/>
      <path d="M10 30.4C20 18.6 38 16.2 54.3 25.2" fill="none" stroke="#FFFFFF" stroke-opacity="0.36" stroke-width="0.9" stroke-linecap="round"/>
      <path d="M6 32C22 54 44 55 58 28C42 43 21 43 6 32Z" fill="url(#leafBottom)"/>
      <path d="M10 34.6C22 41.3 38 42.8 54 32.6" fill="none" stroke="#043B30" stroke-opacity="0.34" stroke-width="0.9" stroke-linecap="round"/>
    </g>
    <circle cx="32" cy="31.5" r="8.6" fill="url(#pupilFill)"/>
    <circle cx="32" cy="31.5" r="8.35" fill="none" stroke="url(#pupilEdge)" stroke-width="0.5"/>
    <circle cx="28.75" cy="28.15" r="2.45" fill="#FFFFFF" opacity="0.95"/>
    <circle cx="35.65" cy="35.25" r="1.35" fill="#17A57F"/>
  </g>"""
    return svg_doc("0 0 64 64", 64, 64, body,
                   "育苗智眼 标识图形",
                   "两片叶相合为眼，种子为瞳；可独立用于深色或浅色背景。")


def build_symbol_mono_svg(color: str, label: str) -> str:
    body = f"""  <g transform="rotate(-10 32 32)" fill="{color}">
    <g mask="url(#pupilGap)">
      <path d="M6 32C16 9 44 7 58 28C44 20 23 22 6 32Z"/>
      <path d="M6 32C22 54 44 55 58 28C42 43 21 43 6 32Z"/>
    </g>
    <circle cx="32" cy="31.5" r="8.6"/>
  </g>"""
    return svg_doc("0 0 64 64", 64, 64, body, f"育苗智眼 标识图形（{label}）",
                   "单色版标识，用于印刷、雕刻、刺绣或单色界面。")


def build_horizontal_svg(mode: str, width: int = 480, height: int = 160) -> str:
    if mode == "dark":
        word, desc, en = INK_LIGHT, DESC_LIGHT, EN_LIGHT
    elif mode == "light":
        word, desc, en = INK_DARK, DESC_DARK, EN_DARK
    else:
        raise ValueError(mode)
    serif = get_font("serif", 700)
    sans = get_font("sans", 500)
    sans_bold = get_font("sans", 600)
    word_d, _, _ = text_outline(serif, "育苗智眼", 58, 166, 80, tracking=5.5)
    desc_d, _, _ = text_outline(sans, "AI 多模态育苗生长监测与分析平台", 15, 167, 112, tracking=2.25)
    en_d, _, _ = text_outline(sans_bold, "AI MULTIMODAL SEEDLING PLATFORM", 8.4, 167.6, 132, tracking=2.8)
    body = f"""  <g transform="translate(20 20) scale(1.25)">
  {tile_frame()}
  {tile_mark()}
  </g>
  <g fill="{word}" aria-label="育苗智眼">
    <path d="{word_d}"/>
  </g>
  <g fill="{desc}">
    <path d="{desc_d}"/>
  </g>
  <g fill="{en}">
    <path d="{en_d}"/>
  </g>"""
    return svg_doc(f"0 0 {width} {height}", width, height, body,
                   "育苗智眼 Logo 横版",
                   "左侧为圆角底板标识，右侧为宋体字标与平台中英文说明。")


def build_stacked_svg(mode: str, width: int = 400, height: int = 280) -> str:
    if mode == "dark":
        word, desc, en = INK_LIGHT, DESC_LIGHT, EN_LIGHT
    else:
        word, desc, en = INK_DARK, DESC_DARK, EN_DARK
    serif = get_font("serif", 700)
    sans = get_font("sans", 500)
    sans_bold = get_font("sans", 600)
    word_d, _, _ = text_outline(serif, "育苗智眼", 50, 200, 202, tracking=6, align="center")
    desc_d, _, _ = text_outline(sans, "AI 多模态育苗生长监测与分析平台", 13.5, 200, 231, tracking=2.1, align="center")
    en_d, _, _ = text_outline(sans_bold, "AI MULTIMODAL SEEDLING PLATFORM", 7.8, 200, 249, tracking=2.5, align="center")
    body = f"""  <g transform="translate(140 22) scale(1.25)">
  {tile_frame()}
  {tile_mark()}
  </g>
  <g fill="{word}" aria-label="育苗智眼">
    <path d="{word_d}"/>
  </g>
  <g fill="{desc}">
    <path d="{desc_d}"/>
  </g>
  <g fill="{en}">
    <path d="{en_d}"/>
  </g>"""
    return svg_doc(f"0 0 {width} {height}", width, height, body,
                   "育苗智眼 Logo 竖版",
                   "标识在上、字标与说明在下的居中组合，适合封面与展陈。")


def build_mono_horizontal_svg(color: str, label: str, width: int = 466, height: int = 152) -> str:
    serif = get_font("serif", 700)
    sans = get_font("sans", 500)
    sans_bold = get_font("sans", 600)
    word_d, _, _ = text_outline(serif, "育苗智眼", 56, 160, 77, tracking=5.5)
    desc_d, _, _ = text_outline(sans, "AI 多模态育苗生长监测与分析平台", 14.5, 161, 107, tracking=2.2)
    en_d, _, _ = text_outline(sans_bold, "AI MULTIMODAL SEEDLING PLATFORM", 8.2, 161.6, 127, tracking=2.7)
    body = f"""  <g transform="translate(28 22) scale(1.45)" fill="{color}">
    <g transform="rotate(-10 32 32)">
      <g mask="url(#pupilGap)">
        <path d="M6 32C16 9 44 7 58 28C44 20 23 22 6 32Z"/>
        <path d="M6 32C22 54 44 55 58 28C42 43 21 43 6 32Z"/>
      </g>
      <circle cx="32" cy="31.5" r="8.6"/>
    </g>
  </g>
  <g fill="{color}" aria-label="育苗智眼">
    <path d="{word_d}"/>
  </g>
  <g fill="{color}" opacity="0.78">
    <path d="{desc_d}"/>
  </g>
  <g fill="{color}" opacity="0.6">
    <path d="{en_d}"/>
  </g>"""
    return svg_doc(f"0 0 {width} {height}", width, height, body,
                   f"育苗智眼 Logo 单色横版（{label}）",
                   "单色版组合标识，适用于单色印刷、烫印、雕刻等场景。")


# ---------------------------------------------------------------------------
# 输出 SVG
# ---------------------------------------------------------------------------
def write_svg(name: str, content: str) -> Path:
    path = ROOT / name
    path.write_text(content, encoding="utf-8")
    return path


def build_all_svgs() -> None:
    write_svg("logo-mark.svg", build_mark_svg())
    write_svg("favicon.svg", build_mark_svg())
    write_svg("logo-symbol.svg", build_symbol_svg())
    write_svg("logo-symbol-mono-light-bg.svg", build_symbol_mono_svg(MONO_DARK, "浅底深绿"))
    write_svg("logo-symbol-mono-dark-bg.svg", build_symbol_mono_svg(MONO_LIGHT, "深底月白"))
    write_svg("logo-primary-dark.svg", build_horizontal_svg("dark"))
    write_svg("logo-primary-light.svg", build_horizontal_svg("light"))
    write_svg("logo-stacked-dark.svg", build_stacked_svg("dark"))
    write_svg("logo-stacked-light.svg", build_stacked_svg("light"))
    write_svg("logo-mono-dark-bg.svg", build_mono_horizontal_svg(MONO_LIGHT, "深底月白"))
    write_svg("logo-mono-light-bg.svg", build_mono_horizontal_svg(MONO_DARK, "浅底深绿"))


# ---------------------------------------------------------------------------
# Edge 无头渲染 PNG / ICO
# ---------------------------------------------------------------------------
def render_html(html_text: str, out_png: Path, width: int, height: int,
                transparent: bool = False) -> None:
    """用 Edge 无头模式把本地 HTML 渲染为 PNG。"""
    page = RENDER_DIR / (out_png.stem + ".html")
    page.write_text(html_text, encoding="utf-8")
    profile = RENDER_DIR / ".edge-profile"
    profile.mkdir(exist_ok=True)
    args = [
        str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
        f"--window-size={width},{height}", f"--user-data-dir={profile}",
        "--force-device-scale-factor=1",
        f"--screenshot={out_png}",
    ]
    if transparent:
        args.append("--default-background-color=00000000")
    args.append(page.resolve().as_uri())
    proc = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    if proc.returncode != 0 or not out_png.exists():
        raise RuntimeError(f"Edge 渲染失败: {out_png} (exit {proc.returncode})")


def wrapper_html(img_src: str, width: int, height: int, bg: str | None) -> str:
    bg_css = bg if bg else "transparent"
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:{bg_css};overflow:hidden}}
img{{display:block;width:{width}px;height:{height}px}}
</style></head><body><img src="{img_src}" width="{width}" height="{height}"></body></html>"""


def export_png_from_svg(svg_name: str, out_name: str, width: int, height: int,
                        bg: str | None = None) -> Path:
    svg_path = ROOT / svg_name
    out = ROOT / out_name
    html_text = wrapper_html(svg_path.as_uri(), width, height, bg)
    render_html(html_text, out, width, height, transparent=(bg is None))
    return out


def export_rasters() -> None:
    # 主组合高清 PNG（2x / 1x）
    export_png_from_svg("logo-primary-dark.svg", "logo-primary-dark.png", 960, 320, bg="#071C25")
    export_png_from_svg("logo-primary-light.svg", "logo-primary-light.png", 960, 320, bg="#F4F8F5")
    export_png_from_svg("logo-stacked-dark.svg", "logo-stacked-dark.png", 800, 560, bg="#071C25")
    export_png_from_svg("logo-mark.svg", "logo-mark-1024.png", 1024, 1024, bg=None)
    export_png_from_svg("logo-mark.svg", "logo-mark-512.png", 512, 512, bg=None)
    export_png_from_svg("logo-symbol.svg", "logo-symbol-1024.png", 1024, 1024, bg=None)

    # 网页图标：先取 1024 透明 PNG，再由 Pillow 缩放打包
    from PIL import Image

    base = ROOT / "logo-mark-1024.png"
    icon = Image.open(base).convert("RGBA")
    public_dir = PROJECT / "frontend" / "public"
    public_dir.mkdir(parents=True, exist_ok=True)

    # favicon.ico（16/32/48/64）
    ico_sizes = [16, 32, 48, 64]
    icon.save(public_dir / "favicon.ico", format="ICO", sizes=[(s, s) for s in ico_sizes])
    icon.save(ROOT / "favicon.ico", format="ICO", sizes=[(s, s) for s in ico_sizes])

    # 导出常用尺寸 PNG
    for size, name in [(180, "apple-touch-icon.png"), (32, "favicon-32x32.png"), (16, "favicon-16x16.png"), (512, "logo-mark-512.png")]:
        icon.resize((size, size), Image.LANCZOS).save(ROOT / name)

    icon.resize((180, 180), Image.LANCZOS).save(public_dir / "apple-touch-icon.png")
    icon.resize((32, 32), Image.LANCZOS).save(public_dir / "favicon-32x32.png")
    (public_dir / "favicon.svg").write_text((ROOT / "favicon.svg").read_text(encoding="utf-8"), encoding="utf-8")


def main() -> None:
    build_all_svgs()
    export_rasters()
    print("SVG 与 PNG 资产生成完成：", ROOT)


if __name__ == "__main__":
    main()
