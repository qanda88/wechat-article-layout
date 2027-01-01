# wechat-article-layout

公众号文章排版技能（格物致知定版）：Markdown 转微信兼容内联 HTML，靛蓝/朱红/奶油编辑风格，每章视觉块（公式卡、对照表、步骤流程、定性条形、引言容器），附校验门。

纯本地、零网络、零凭证，不含发布功能。

```bash
python3 scripts/format_wechat.py article.md -o article.html --preview preview.html
python3 scripts/validate_wechat_html.py article.html
```

容器语法见 SKILL.md，示例见 examples/demo.md。
