#!/usr/bin/env python3
"""自检：正例通过、负例逐项拦截。纯本地，临时文件用后删除。"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATE = ROOT / "scripts" / "validate_wechat_html.py"
FORMAT = ROOT / "scripts" / "format_wechat.py"
TITLE = ROOT / "scripts" / "title_check.py"

GOOD = ('<section style="max-width:677px;">'
        '<p style="margin:0;"><span leaf="">正文一段，全角标点。</span></p></section>')

NEGATIVES = {
    "div标签": '<div><span leaf="">x</span></div>',
    "style标签": '<style>p{}</style><p><span leaf="">x</span></p>',
    "script标签": '<script>alert(1)</script><p><span leaf="">x</span></p>',
    "class属性": '<p class="a"><span leaf="">x</span></p>',
    "id属性": '<p id="a"><span leaf="">x</span></p>',
    "事件属性": '<p onclick="x()"><span leaf="">x</span></p>',
    "CSS position": '<p style="position:absolute;"><span leaf="">x</span></p>',
    "CSS float": '<p style="float:left;"><span leaf="">x</span></p>',
    "CSS grid": '<section style="display:grid;"><span leaf="">x</span></section>',
    "CSS变量": '<p style="color:var(--c);"><span leaf="">x</span></p>',
    "CSS url引用": '<p style="background:url(x.png);"><span leaf="">x</span></p>',
    "外部http引用": '<p><span leaf="">x</span></p><img src="https://example.com/a.png">',
    "空段落": '<p style="margin:0;"></p><p><span leaf="">x</span></p>',
    "容器残留": '<p><span leaf="">:::formula</span></p>',
    "半角标点混排": '<p><span leaf="">你好,世界。</span></p>',
    "标签未闭合": '<section><p><span leaf="">x</span>',
    "标签错位": '<section><p><span leaf="">x</section></p>',
    "孤图注": '<p style="color:#5b6472;font-size:13px;margin:6px 0 0;"><span leaf="">图注</span></p>',
}


def run(args):
    return subprocess.run([sys.executable] + args,
                          capture_output=True, text=True)


def main():
    failures = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        good = td / "good.html"
        good.write_text(GOOD, encoding="utf-8")
        for extra in ([], ["--strict-leaf"]):
            r = run([str(VALIDATE), str(good)] + extra)
            print("正例", extra or "默认", "->", r.stdout.strip().splitlines()[-1])
            if r.returncode != 0:
                failures.append(f"正例被误拦 {extra}: {r.stdout}")

        for name, html in NEGATIVES.items():
            f = td / "neg.html"
            f.write_text(html, encoding="utf-8")
            r = run([str(VALIDATE), str(f)])
            ok = r.returncode != 0
            print(f"负例 {name} -> {'拦截' if ok else '未拦截!'}")
            if not ok:
                failures.append(f"负例未拦截: {name}")

        # 裸文本：默认警告放行，严格模式拦截
        bare = td / "bare.html"
        bare.write_text('<p style="margin:0;">裸文本。</p>', encoding="utf-8")
        r1 = run([str(VALIDATE), str(bare)])
        r2 = run([str(VALIDATE), str(bare), "--strict-leaf"])
        print("裸文本 默认->", r1.returncode, "严格->", r2.returncode)
        if r1.returncode != 0 or r2.returncode == 0:
            failures.append("裸文本 leaf 模式行为不对")

        # 示例稿转换 + 严格校验 + 一键复制预览页
        out, prev = td / "demo.html", td / "preview.html"
        r = run([str(FORMAT), str(ROOT / "examples" / "demo.md"),
                 "-o", str(out), "--preview", str(prev)])
        print("示例转换 ->", r.stdout.strip(), r.stderr.strip())
        if r.returncode != 0:
            failures.append("示例转换失败")
        else:
            r = run([str(VALIDATE), str(out), "--strict-leaf"])
            print("示例严格校验 ->", r.stdout.strip().splitlines()[-1])
            if r.returncode != 0:
                failures.append(f"示例严格校验失败: {r.stdout}")
            p = prev.read_text(encoding="utf-8")
            if "一键复制全文" not in p or "ClipboardItem" not in p:
                failures.append("预览页缺一键复制")

        # 标题评分：合规标题通过，红线标题退出码 2
        r = run([str(TITLE), "--pillar", "财富",
                 "纳瓦尔：普通人致富，先找到特定知识，再把自己产品化"])
        print("标题正例 ->", r.stdout.strip().splitlines()[0])
        if r.returncode != 0:
            failures.append("标题正例被误拦")
        r = run([str(TITLE), "保证赚钱的稳赚方法，月入过万不是梦"])
        print("标题红线 -> 退出码", r.returncode)
        if r.returncode != 2:
            failures.append("标题红线未拦截")

    if failures:
        print("\nFAIL:", failures)
        sys.exit(1)
    print("\nALL PASS")


if __name__ == "__main__":
    main()
