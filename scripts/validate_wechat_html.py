#!/usr/bin/env python3
"""Validation gate for WeChat inline HTML. Exit nonzero on any hit."""
import re, sys
from pathlib import Path
def main():
    t=Path(sys.argv[1]).read_text(encoding="utf-8")
    checks={
      "style标签": len(re.findall(r"<style",t)),
      "class属性": len(re.findall(r'class=',t)),
      "script标签": len(re.findall(r"<script",t)),
      "外部http引用": len(re.findall(r'(?:src|href)="https?://',t)),
      "空段落": len(re.findall(r"<p[^>]*>\s*</p>",t)),
      "容器残留": t.count(":::"),
    }
    # orphan caption: caption-like grey centered p with no img before it in file
    if "<img" not in t and re.search(r'color:#5b6472;font-size:13px;margin:6px 0 0',t):
        checks["孤图注"]=1
    bad={k:v for k,v in checks.items() if v}
    print(checks)
    if bad:
        print("FAIL",bad); sys.exit(1)
    print("PASS")
if __name__=="__main__": main()
