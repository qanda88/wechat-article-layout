#!/usr/bin/env python3
"""标题候选评分清单（原创启发式，只作检查表，最终由用户拍板）。

方法借鉴公开公众号工具的通用思路（多角度候选+评分），
维度与词表均为自写。纯本地、零网络。

用法：
  python3 title_check.py "标题一" "标题二" ...
  python3 title_check.py -f titles.txt        # 每行一个候选
  python3 title_check.py --pillar 财富 "标题"  # 财富/人生/AI杠杆

评分（满分 100，启发式）：
  定位贴合 30：命中支柱关键词
  具体方法 25：数字/步骤/方法词，拒绝空泛
  结果承诺合规 25：出现收益保证/夸大词直接扣至 0 并标红
  字数 20：14–28 字最佳，过短过长扣分
"""
import argparse
import re
import sys
from pathlib import Path

PILLARS = {
    "财富": ["财富", "赚钱", "收入", "资产", "投资", "杠杆", "特定知识",
             "产品化", "复利", "现金流", "纳瓦尔", "芒格", "巴菲特", "段永平"],
    "人生": ["人生", "成长", "习惯", "系统", "反馈", "选择", "长期",
             "精力", "专注", "自由", "幸福", "判断力"],
    "AI杠杆": ["AI", "智能体", "工具", "自动化", "提示词", "效率",
               "杠杆", "工作流", "模型"],
}
METHOD_WORDS = ["方法", "步骤", "清单", "框架", "公式", "三步", "四步", "五步",
                "如何", "怎么", "先", "再", "从", "到", "拆解", "实操"]
VAGUE_WORDS = ["浅谈", "浅析", "漫谈", "杂谈", "感悟", "随想", "一些", "关于"]
# 合规红线：收益保证与夸大承诺（公众号审核与广告法风险）
RED_FLAGS = ["保证赚钱", "稳赚", "暴富", "躺赚", "月入过万", "月入十万",
             "年入百万", "包赚", "无风险", "翻倍收益", "内幕", "必看",
             "震惊", "不看后悔", "最后机会", "限时免费"]


def score(title, pillar=None):
    notes = []
    # 定位贴合 30
    pools = [PILLARS[pillar]] if pillar in PILLARS else list(PILLARS.values())
    hits = [w for pool in pools for w in pool if w in title]
    fit = min(30, 15 + 8 * len(set(hits))) if hits else 5
    if not hits:
        notes.append("未命中支柱关键词，定位贴合弱")
    # 具体方法 25
    method = 0
    if re.search(r"\d", title):
        method += 10
    method += min(15, 5 * sum(1 for w in METHOD_WORDS if w in title))
    vague = [w for w in VAGUE_WORDS if w in title]
    if vague:
        method = max(0, method - 8)
        notes.append(f"空泛词：{'、'.join(vague)}")
    if method < 10:
        notes.append("缺数字/方法词，具体性不足")
    # 合规 25
    red = [w for w in RED_FLAGS if w in title]
    compliance = 0 if red else 25
    if red:
        notes.append(f"合规红线：{'、'.join(red)}，必须改")
    # 字数 20（按字符计，公众号标题列表约显示前 20 余字）
    n = len(title)
    if 14 <= n <= 28:
        length = 20
    elif 10 <= n <= 34:
        length = 14
        notes.append(f"字数 {n}，建议 14–28")
    else:
        length = 6
        notes.append(f"字数 {n}，明显过{'短' if n < 10 else '长'}")
    total = fit + method + compliance + length
    return total, {"定位贴合": fit, "具体方法": method,
                   "承诺合规": compliance, "字数": length}, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("titles", nargs="*")
    ap.add_argument("-f", "--file", help="每行一个候选标题")
    ap.add_argument("--pillar", choices=list(PILLARS), help="所属支柱")
    a = ap.parse_args()
    titles = list(a.titles)
    if a.file:
        titles += [ln.strip() for ln in Path(a.file).read_text(
            encoding="utf-8").splitlines() if ln.strip()]
    if not titles:
        ap.error("至少给一个候选标题")
    ranked = sorted(((score(t, a.pillar), t) for t in titles),
                    key=lambda x: -x[0][0])
    for (total, parts, notes), t in ranked:
        detail = " ".join(f"{k}{v}" for k, v in parts.items())
        print(f"{total:3d}分  {t}\n      {detail}"
              + (f"\n      注意：{'；'.join(notes)}" if notes else ""))
    if any(score(t, a.pillar)[1]["承诺合规"] == 0 for t in titles):
        print("\n有候选触碰合规红线，改掉再进成稿确认节点。")
        sys.exit(2)


if __name__ == "__main__":
    main()
