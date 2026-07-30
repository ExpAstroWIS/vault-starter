#!/usr/bin/env python3
"""Build a themed pandoc reference.pptx from pandoc's built-in default.

Usage:
  python build_reference_pptx.py THEME [OUT.pptx]      # write one theme
  python build_reference_pptx.py --list                # list themes

Starts from `pandoc --print-default-data-file reference.pptx`, then rewrites
the theme colors/fonts, gives titles the accent color, installs a matching
table style, and adds shrink-text-on-overflow (normAutofit) to the title and
body placeholders so crowded slides never run into the slide edge.

The active export theme lives at scripts/export_pkg/templates/reference.pptx
(picked up automatically by export_pkg.render for --format pptx). To switch
themes:  python build_reference_pptx.py nord reference.pptx
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

# Each theme: background, panel (lt2), text, muted text (dk2), accent (titles,
# table header, hyperlinks get `link`), table band color, heading/body fonts.
THEMES = {
    "deep-space": dict(
        bg="0D1B2A", panel="152638", text="EAE6DC", muted="B8C4D4",
        accent="FFB454", accent2="64C7E8", accent3="9D8CFF", accent4="7FE0B2",
        accent5="F27A7A", accent6="F5D76E", link="7CC7FF",
        band="1B3049", border="2A3F58", header_text="0D1B2A",
        heading="Exo 2", body="Fira Sans",
    ),
    "metropolis": dict(  # light; matches the beamer metropolis look
        bg="FAFAF8", panel="EFEEE9", text="23373B", muted="5B7176",
        accent="EB811B", accent2="14B03D", accent3="604786", accent4="1F8FA6",
        accent5="C93A3A", accent6="B58900", link="1F6FB2",
        band="F2F1EB", border="D8D6CC", header_text="FAFAF8",
        heading="Fira Sans", body="Fira Sans",
    ),
    "nord": dict(  # arctic dark, cool and calm
        bg="2E3440", panel="3B4252", text="ECEFF4", muted="D8DEE9",
        accent="88C0D0", accent2="A3BE8C", accent3="B48EAD", accent4="EBCB8B",
        accent5="BF616A", accent6="D08770", link="8FBCBB",
        band="434C5E", border="4C566A", header_text="2E3440",
        heading="Barlow", body="Fira Sans",
    ),
    "nebula": dict(  # deep violet, vivid accents
        bg="171029", panel="221839", text="EDE7F6", muted="B4A7CC",
        accent="C792EA", accent2="64FFDA", accent3="82AAFF", accent4="FFCB6B",
        accent5="F07178", accent6="89DDFF", link="82AAFF",
        band="2A1E47", border="3A2C5C", header_text="171029",
        heading="Exo 2", body="Fira Sans",
    ),
}

TABLE_GUID = "{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"


def build(theme_name: str, out_path: Path) -> None:
    th = THEMES[theme_name]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        base = tmp / "base.pptx"
        base.write_bytes(subprocess.run(
            ["pandoc", "--print-default-data-file", "reference.pptx"],
            check=True, capture_output=True).stdout)
        x = tmp / "x"
        with zipfile.ZipFile(base) as z:
            z.extractall(x)

        _retheme(x / "ppt/theme/theme1.xml", th)
        _amber_titles(x / "ppt/slideMasters/slideMaster1.xml")
        _table_style(x / "ppt/tableStyles.xml", th)
        for f in [x / "ppt/slideMasters/slideMaster1.xml",
                  *sorted((x / "ppt/slideLayouts").glob("slideLayout*.xml"))]:
            _autofit(f)

        if out_path.exists():
            out_path.unlink()
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(x.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(x))


def _retheme(path: Path, th: dict) -> None:
    t = path.read_text(encoding="utf8")
    t = t.replace('<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>',
                  f'<a:dk1><a:srgbClr val="{th["text"]}"/></a:dk1>')
    t = t.replace('<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>',
                  f'<a:lt1><a:srgbClr val="{th["bg"]}"/></a:lt1>')
    for old, new in [("1F497D", th["muted"]), ("EEECE1", th["panel"]),
                     ("4F81BD", th["accent"]), ("C0504D", th["accent2"]),
                     ("9BBB59", th["accent3"]), ("8064A2", th["accent4"]),
                     ("4BACC6", th["accent5"]), ("F79646", th["accent6"]),
                     ("0000FF", th["link"]), ("800080", th["accent3"])]:
        t = t.replace(f'val="{old}"', f'val="{new}"')
    t = t.replace('<a:majorFont><a:latin typeface="Calibri"/>',
                  f'<a:majorFont><a:latin typeface="{th["heading"]}"/>')
    t = t.replace('<a:minorFont><a:latin typeface="Calibri"/>',
                  f'<a:minorFont><a:latin typeface="{th["body"]}"/>')
    t = t.replace('script="Hebr" typeface="Times New Roman"',
                  'script="Hebr" typeface="Noto Sans Hebrew"')
    path.write_text(t, encoding="utf8")


def _amber_titles(path: Path) -> None:
    """Give slide titles the accent color (replace inherited tx1)."""
    t = path.read_text(encoding="utf8")

    def add_fill(m: re.Match) -> str:
        s = m.group(0)
        s = re.sub(r'<a:solidFill>.*?</a:solidFill>', '', s, flags=re.S)
        return s.replace(
            '><a:latin typeface="+mj-lt"/>',
            '><a:solidFill><a:schemeClr val="accent1"/></a:solidFill>'
            '<a:latin typeface="+mj-lt"/>')

    t = re.sub(r'<p:titleStyle>.*?</p:titleStyle>', add_fill, t, flags=re.S)
    path.write_text(t, encoding="utf8")


def _table_style(path: Path, th: dict) -> None:
    border = (f'<a:ln w="6350" cmpd="sng"><a:solidFill>'
              f'<a:srgbClr val="{th["border"]}"/></a:solidFill></a:ln>')
    path.write_text(f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="{TABLE_GUID}">
<a:tblStyle styleId="{TABLE_GUID}" styleName="Export theme">
<a:wholeTbl>
<a:tcTxStyle><a:fontRef idx="minor"><a:schemeClr val="tx1"/></a:fontRef><a:schemeClr val="tx1"/></a:tcTxStyle>
<a:tcStyle>
<a:tcBdr><a:left>{border}</a:left><a:right>{border}</a:right><a:top>{border}</a:top><a:bottom>{border}</a:bottom><a:insideH>{border}</a:insideH><a:insideV>{border}</a:insideV></a:tcBdr>
<a:fill><a:solidFill><a:srgbClr val="{th["panel"]}"/></a:solidFill></a:fill>
</a:tcStyle>
</a:wholeTbl>
<a:band1H><a:tcStyle><a:tcBdr/><a:fill><a:solidFill><a:srgbClr val="{th["band"]}"/></a:solidFill></a:fill></a:tcStyle></a:band1H>
<a:firstRow>
<a:tcTxStyle b="on"><a:fontRef idx="minor"><a:srgbClr val="{th["header_text"]}"/></a:fontRef><a:srgbClr val="{th["header_text"]}"/></a:tcTxStyle>
<a:tcStyle><a:tcBdr/><a:fill><a:solidFill><a:schemeClr val="accent1"/></a:solidFill></a:fill></a:tcStyle>
</a:firstRow>
</a:tblStyle>
</a:tblStyleLst>''', encoding="utf8")


def _autofit(path: Path) -> None:
    """Shrink-text-on-overflow for title/body/content placeholders."""
    t = path.read_text(encoding="utf8")

    def fix_sp(m: re.Match) -> str:
        sp = m.group(0)
        if not re.search(r'<p:ph (?:type="(?:title|ctrTitle|subTitle|body)"|idx=)', sp):
            return sp
        if "normAutofit" in sp:
            return sp
        sp = re.sub(r'<a:bodyPr([^>]*)/>', r'<a:bodyPr\1><a:normAutofit/></a:bodyPr>', sp)
        sp = re.sub(r'<a:bodyPr([^>]*[^/])>(?!.*normAutofit)',
                    r'<a:bodyPr\1><a:normAutofit/>', sp, count=1)
        return sp

    t = re.sub(r'<p:sp>.*?</p:sp>', fix_sp, t, flags=re.S)
    path.write_text(t, encoding="utf8")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in ("--list", "-l"):
        print("\n".join(THEMES))
        sys.exit(0)
    name = args[0]
    if name not in THEMES:
        sys.exit(f"unknown theme {name!r}; use --list")
    out = Path(args[1]) if len(args) > 1 else Path(__file__).parent / "reference.pptx"
    build(name, out)
    print(out)
