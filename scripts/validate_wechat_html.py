#!/usr/bin/env python3
"""校验门：微信公众号内联 HTML 片段。任一硬检查命中退出码非零。

原创实现。方法借鉴公开排版工具的通用思路（平台禁用清单、双关卡），
代码与清单均为自写。纯本地、零网络、零凭证。

用法：
  python3 validate_wechat_html.py article.html [--strict-leaf]

硬拦截（FAIL）：
  禁用标签 style/script/div/iframe/form/input/button/link/meta/head/body/html
  禁用属性 class/id/on* 事件/javascript: 链接
  禁用 CSS：position/float/display:grid|flex/CSS 变量 var(--/@font-face/url(
  外部 http(s) src/href、空段落、孤图注、容器残留、标签未闭合/错位
  中文语境半角标点（汉字与 ,.;:?!() 相邻）
警告（WARN，不拦截）：
  未用 span leaf 包裹的裸文本节点数（旧稿兼容）；--strict-leaf 时升级为拦截，
  新稿由 format_wechat.py 自动包裹，应使用严格模式。
注意：校验对象是文章片段，不是带复制按钮的预览页。
"""
import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

BANNED_TAGS = ["style", "script", "div", "iframe", "form", "input",
               "button", "link", "meta", "head", "body", "html"]
VOID_TAGS = {"br", "hr", "img", "meta", "link", "input"}
CSS_BANNED = {
    "CSS position": r"position\s*:",
    "CSS float": r"float\s*:",
    "CSS grid/flex": r"display\s*:\s*(grid|flex)",
    "CSS变量": r"var\(\s*--",
    "外部字体@font-face": r"@font-face",
    "CSS url()引用": r"url\s*\(",
}


class Structure(HTMLParser):
    """标签闭合检查 + 裸文本节点统计。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, has_leaf)
        self.errors = []
        self.bare_text = 0

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS:
            self.stack.append((tag, any(k == "leaf" for k, _ in attrs)))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append(f"多余闭合 </{tag}>")
            return
        if self.stack[-1][0] == tag:
            self.stack.pop()
            return
        names = [t for t, _ in self.stack]
        if tag in names:  # 错位闭合
            self.errors.append(f"标签错位 </{tag}>，当前栈顶 <{self.stack[-1][0]}>")
            while self.stack and self.stack[-1][0] != tag:
                self.stack.pop()
            if self.stack:
                self.stack.pop()
        else:
            self.errors.append(f"无对应开标签 </{tag}>")

    def handle_data(self, data):
        if data.strip() and not any(leaf for _, leaf in self.stack):
            self.bare_text += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--strict-leaf", action="store_true",
                    help="裸文本节点未用 span leaf 包裹时拦截（新稿用）")
    a = ap.parse_args()
    t = Path(a.file).read_text(encoding="utf-8")

    checks = {}
    for tag in BANNED_TAGS:
        checks[f"禁用标签<{tag}>"] = len(re.findall(rf"<{tag}[\s>]", t, re.I))
    checks["class属性"] = len(re.findall(r"\sclass\s*=", t, re.I))
    checks["id属性"] = len(re.findall(r"\sid\s*=", t, re.I))
    checks["事件属性on*"] = len(re.findall(r"\son\w+\s*=", t, re.I))
    checks["javascript链接"] = len(re.findall(r"javascript\s*:", t, re.I))
    for name, pat in CSS_BANNED.items():
        checks[name] = len(re.findall(pat, t, re.I))
    checks["外部http引用"] = len(re.findall(r'(?:src|href)\s*=\s*"https?://', t, re.I))
    checks["空段落"] = len(re.findall(r"<p[^>]*>\s*</p>", t))
    checks["容器残留"] = t.count(":::")

    text = re.sub(r"<[^>]+>", "", t)
    checks["半角标点混排"] = len(re.findall(
        r"[\u4e00-\u9fff][,.;:?!()]|[,.;:?!()][\u4e00-\u9fff]", text))

    if "<img" not in t and re.search(r"color:#5b6472;font-size:13px;margin:6px 0 0", t):
        checks["孤图注"] = 1

    st = Structure()
    st.feed(t)
    st.close()
    unclosed = [tag for tag, _ in st.stack]
    checks["标签未闭合/错位"] = len(st.errors) + len(unclosed)
    for e in st.errors:
        print("结构错误:", e)
    if unclosed:
        print("未闭合标签:", unclosed)

    bad = {k: v for k, v in checks.items() if v}
    print(checks)
    if st.bare_text:
        level = "FAIL" if a.strict_leaf else "WARN"
        print(f"{level} 裸文本节点未用 span leaf 包裹: {st.bare_text} 处"
              + ("" if a.strict_leaf else "（旧稿兼容警告，新稿请加 --strict-leaf）"))
        if a.strict_leaf:
            bad["裸文本未包裹leaf"] = st.bare_text
    if bad:
        print("FAIL", bad)
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
