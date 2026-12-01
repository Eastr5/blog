"""把思源宋体（Noto Serif SC）裁成只含本站用字的 WOFF2，供标题使用。

为什么要裁：
  访客电脑上大多没有装 Noto Serif SC，标题会回落成宋体（SimSun），
  大字号下笔画发虚。完整字体 25MB 不可能直接放进网页，
  所以只取首页、文章标题和文章小标题里真正出现的字，约 500 个，
  产物在 200KB 左右。

什么时候要重跑：
  新增或改了文章标题、副标题、正文里的 ## 小标题，或改了 index.html 的文案。
  不重跑也不会坏：缺的字会回落到访客本机的宋体，只是那几个字风格略有不同。

用法（在仓库根目录）：
  python scripts/build_font_subset.py                       # 默认读 Windows 已安装的字体
  python scripts/build_font_subset.py path/to/NotoSerifSC-VF.ttf

依赖：pip install fonttools brotli
字体许可：SIL Open Font License 1.1，见 assets/fonts/OFL.txt
"""

import glob
import os
import re
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SRC = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
OUT = os.path.join(ROOT, "assets", "fonts", "noto-serif-sc-subset.woff2")
# 页面只用到 400–700 这一段字重，裁掉两端能再省一些体积
WGHT_RANGE = (400, 700)


def collect_chars():
    chars = set()
    # 首页全部文案（中英两套 I18N 都在这个文件里）
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        chars |= set(f.read())
    # 文章元信息里的标题、副标题、系列名
    for path in glob.glob(os.path.join(ROOT, "posts", "meta", "*.yaml")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.startswith(("title:", "subtitle:", "series:", "kicker:")):
                    chars |= set(line)
    # 正文里的小标题（文章页的 h2/h3 也用宋体）
    for path in glob.glob(os.path.join(ROOT, "posts", "*.md")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if re.match(r"#{1,4} ", line):
                    chars |= set(line)
    # 常用 ASCII 和中文标点，保证零散的英文、数字、标点不回落
    chars |= {chr(c) for c in range(0x20, 0x7F)}
    chars |= set("，。、；：？！“”‘’（）《》〈〉【】—…·「」『』～％")
    return {c for c in chars if c.isprintable() and c not in "\n\r\t"}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC
    if not os.path.exists(src):
        sys.exit(f"找不到字体文件：{src}\n请把 Noto Serif SC 可变字体的路径作为参数传入。")

    chars = collect_chars()
    font = TTFont(src)

    # 先裁字（25MB → 几百 KB），再裁字重轴，顺序反过来会很慢
    options = subset.Options()
    options.layout_features = ["kern", "liga", "calt", "locl", "ccmp", "vert"]
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.hinting = False

    sub = subset.Subsetter(options=options)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    if "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": WGHT_RANGE})

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    font.flavor = "woff2"
    font.save(OUT)
    cjk = sum(1 for c in chars if ord(c) > 0x2E80)
    print(f"{len(chars)} 个字符（中文 {cjk} 个）→ {os.path.relpath(OUT, ROOT)}  "
          f"{os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
