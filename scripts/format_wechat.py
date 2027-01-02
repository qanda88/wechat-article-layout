#!/usr/bin/env python3
"""Markdown -> WeChat-compatible inline-styled HTML. Local only, no network."""
import argparse, html, re, sys
from html.parser import HTMLParser
from pathlib import Path

INDIGO="#1e2a4a"; RED="#c0392b"; CREAM="#f7f3ea"; GREY="#5b6472"; BODY="#3f3f3f"
SERIF="'Songti SC',STSong,SimSun,serif"
SANS="'PingFang SC','Microsoft YaHei',sans-serif"

def esc(t):
    t=html.escape(t)
    t=re.sub(r'\*\*(.+?)\*\*',r'<strong style="color:%s;">\1</strong>'%INDIGO,t)
    return t

def card(inner,bg=CREAM):
    return f'<section style="background:{bg};border-radius:14px;padding:16px 18px;margin:14px 0;">{inner}</section>'

def render_table(rows):
    trs=""
    for i,r in enumerate(rows):
        cells="".join(
            f'<td style="padding:8px 10px;font-size:14px;line-height:1.6;'
            f'{"font-weight:bold;color:%s;"%INDIGO if i==0 else "color:#333;"}'
            f'border-bottom:1px solid #e8e2d4;">{esc(c)}</td>' for c in r)
        trs+=f"<tr>{cells}</tr>"
    return card(f'<table style="width:100%;border-collapse:collapse;background:#fff;border-radius:10px;">{trs}</table>',"#fbf9f4")

def render_container(kind,lines):
    if kind=="formula":
        body="".join(f'<p style="text-align:center;font-family:{SERIF};font-size:20px;color:{INDIGO};margin:4px 0;">{esc(l)}</p>' for l in lines)
        return card(body)
    if kind=="quote":
        body="".join(f'<p style="margin:0 0 8px;font-family:{SERIF};font-size:17px;line-height:1.9;color:{INDIGO};">{esc(l)}</p>' for l in lines)
        return f'<section style="border-left:3px solid {RED};background:#fbf9f4;padding:14px 18px;margin:16px 0;">{body}</section>'
    if kind=="steps":
        parts=[]
        for i,l in enumerate(lines):
            if i: parts.append(f'<p style="text-align:center;color:{RED};margin:2px 0;">↓</p>')
            parts.append(f'<p style="margin:4px 0;font-size:15px;"><span style="color:{RED};font-weight:bold;">{i+1}</span>　{esc(l)}</p>')
        return card("".join(parts))
    if kind=="bars":
        parts=[f'<p style="font-weight:bold;color:{INDIGO};margin:0 0 6px;">定性示意（非数据）</p>']
        for l in lines:
            seg=[s.strip() for s in l.split("|")]
            label,pct,note=(seg+["","50",""])[:3]
            pct=max(0,min(100,int(pct))) if pct.isdigit() else 50
            parts.append(f'<p style="margin:8px 0 2px;font-size:14px;color:{INDIGO};">{esc(label)} <span style="color:{GREY};font-size:12px;">{esc(note)}</span></p>'
                         f'<section style="background:#ece7da;border-radius:6px;height:12px;"><section style="background:{RED};border-radius:6px;height:12px;width:{pct}%;"></section></section>')
        return card("".join(parts))
    if kind=="converge":
        # lines: 标签|文字 ... 最后一行 =|眉题|结论 -> 左列输入箭头汇聚到右侧结论卡
        items=[]; eyebrow=""; concl=""
        for l in lines:
            seg=[s.strip() for s in l.split("|")]
            if seg[0]=="=": eyebrow,concl=(seg+["",""]) [1:3]
            else: items.append((seg[0],seg[1] if len(seg)>1 else ""))
        rows=""
        for i,(q,txt) in enumerate(items):
            right=""
            if i==0:
                right=(f'<td rowspan="{len(items)}" style="width:30%;vertical-align:middle;padding-left:4px;">'
                       f'<section style="background:{INDIGO};border-radius:12px;padding:18px 12px;text-align:center;">'
                       f'<p style="margin:0 0 6px;color:#c9a86a;font-size:12px;letter-spacing:2px;">{esc(eyebrow)}</p>'
                       f'<p style="margin:0;color:{CREAM};font-family:{SERIF};font-size:17px;line-height:1.7;">{esc(concl)}</p>'
                       f'</section></td>')
            rows+=(f'<tr><td style="width:62%;padding:7px 0;font-size:14px;line-height:1.65;color:#333;">'
                   f'<span style="color:{RED};font-weight:bold;">{esc(q)}</span>　{esc(txt)}</td>'
                   f'<td style="width:8%;text-align:center;color:{RED};font-size:16px;">→</td>{right}</tr>')
        return card(f'<table style="width:100%;border-collapse:collapse;">{rows}</table>')
    return card("".join(f'<p style="margin:0 0 8px;">{esc(l)}</p>' for l in lines))

def convert(md):
    lines=md.splitlines(); out=[]; i=0
    out.append(f'<section style="max-width:677px;margin:0 auto;padding:8px 4px;font-family:{SANS};color:{BODY};line-height:1.85;font-size:16px;letter-spacing:0.5px;">')
    while i<len(lines):
        ln=lines[i].strip(); i+=1
        if not ln: continue
        if ln.startswith(":::"):
            kind=ln[3:].strip(); buf=[]
            while i<len(lines) and lines[i].strip()!=":::":
                if lines[i].strip(): buf.append(lines[i].strip())
                i+=1
            i+=1; out.append(render_container(kind,buf)); continue
        if ln.startswith("|"):
            rows=[]
            while ln.startswith("|"):
                cells=[c.strip() for c in ln.strip("|").split("|")]
                if not all(set(c)<=set("-: ") for c in cells): rows.append(cells)
                if i>=len(lines) or not lines[i].strip().startswith("|"): break
                ln=lines[i].strip(); i+=1
            out.append(render_table(rows)); continue
        if ln.startswith("# "):
            out.append(f'<h1 style="font-family:{SERIF};font-size:24px;line-height:1.5;color:{INDIGO};margin:12px 0 6px;">{esc(ln[2:])}</h1>')
        elif ln.startswith("## "):
            out.append(f'<h2 style="font-family:{SERIF};font-size:19px;color:{INDIGO};margin:30px 0 10px;border-left:4px solid {RED};padding-left:10px;">{esc(ln[3:])}</h2>')
        elif ln.startswith("### "):
            out.append(f'<h3 style="font-family:{SERIF};font-size:17px;color:{INDIGO};margin:22px 0 8px;">{esc(ln[4:])}</h3>')
        elif ln=="---":
            out.append('<hr style="border:none;border-top:1px solid #e5e0d5;margin:28px 0;">')
        elif ln.startswith("> "):
            out.append(render_container("quote",[ln[2:]]))
        elif re.match(r'^(-|\d+\.)\s',ln):
            items=[re.sub(r'^(-|\d+\.)\s','',ln)]
            while i<len(lines) and re.match(r'^(-|\d+\.)\s',lines[i].strip()):
                items.append(re.sub(r'^(-|\d+\.)\s','',lines[i].strip())); i+=1
            body="".join(f'<p style="background:{CREAM};border-radius:10px;padding:8px 14px;margin:6px 0;font-size:15px;">{esc(x)}</p>' for x in items)
            out.append(body)
        elif ln.startswith("!["):
            m=re.match(r'!\[(.*?)\]\((.*?)\)',ln)
            if m:
                out.append(f'<section style="margin:14px 0;text-align:center;"><img src="{html.escape(m.group(2))}" style="width:100%;border-radius:14px;"><p style="color:{GREY};font-size:13px;margin:6px 0 0;">{esc(m.group(1))}</p></section>')
        elif ln.startswith("出处："):
            out.append(f'<p style="color:{GREY};font-size:13px;line-height:1.7;">{esc(ln)}</p>')
        else:
            out.append(f'<p style="margin:0 0 14px;text-align:left;">{esc(ln)}</p>')
    out.append(f'<p style="text-align:right;color:{RED};font-family:{SERIF};font-size:15px;margin-top:24px;">格物致知</p></section>')
    return "\n".join(out)

VOID={"br","hr","img"}
class LeafWrapper(HTMLParser):
    """把裸文本节点包进 <span leaf="">，降低微信编辑器粘贴时丢样式/改结构的概率。原创实现。"""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out=[]; self.stack=[]
    def _attrs(self,attrs):
        return "".join(f' {k}="{html.escape(v,quote=True)}"' if v is not None else f" {k}" for k,v in attrs)
    def handle_starttag(self,tag,attrs):
        self.out.append(f"<{tag}{self._attrs(attrs)}>")
        if tag not in VOID: self.stack.append((tag,any(k=="leaf" for k,_ in attrs)))
    def handle_startendtag(self,tag,attrs):
        self.out.append(f"<{tag}{self._attrs(attrs)}>")
    def handle_endtag(self,tag):
        if tag in VOID: return
        self.out.append(f"</{tag}>")
        if self.stack and self.stack[-1][0]==tag: self.stack.pop()
    def handle_data(self,data):
        if data.strip() and not any(leaf for _,leaf in self.stack):
            self.out.append(f'<span leaf="">{data}</span>')
        else:
            self.out.append(data)
    def handle_entityref(self,name): self.out.append(f"&{name};")
    def handle_charref(self,name): self.out.append(f"&#{name};")

def wrap_leaf(fragment):
    w=LeafWrapper(); w.feed(fragment); w.close()
    return "".join(w.out)

PREVIEW_TMPL='''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>公众号预览</title></head>
<body style="margin:0;background:#f5f5f5;">
<div style="position:sticky;top:0;background:#1e2a4a;padding:10px 16px;display:flex;gap:12px;align-items:center;">
<button id="copyBtn" style="background:#c0392b;color:#fff;border:none;border-radius:8px;padding:8px 18px;font-size:15px;cursor:pointer;">一键复制全文</button>
<span id="tip" style="color:#f7f3ea;font-size:13px;">复制后粘贴到公众号编辑器；图片需在编辑器内单独上传替换</span></div>
<div id="article" style="background:#fff;max-width:760px;margin:16px auto;padding:24px 20px;">__FRAGMENT__</div>
<script>
document.getElementById('copyBtn').addEventListener('click',async()=>{
  const node=document.getElementById('article');
  const tip=document.getElementById('tip');
  try{
    const item=new ClipboardItem({'text/html':new Blob([node.innerHTML],{type:'text/html'}),
                                  'text/plain':new Blob([node.innerText],{type:'text/plain'})});
    await navigator.clipboard.write([item]);
    tip.textContent='已复制，去公众号编辑器粘贴';
  }catch(e){
    const range=document.createRange(); range.selectNodeContents(node);
    const sel=window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
    document.execCommand('copy'); sel.removeAllRanges();
    tip.textContent='已复制（兼容模式），去公众号编辑器粘贴';
  }
});
</script></body></html>'''

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("input"); ap.add_argument("-o","--out",required=True); ap.add_argument("--preview")
    a=ap.parse_args()
    frag=wrap_leaf(convert(Path(a.input).read_text(encoding="utf-8")))
    Path(a.out).write_text(frag,encoding="utf-8")
    if a.preview:
        # 预览页仅供本地打开复制，含按钮与脚本；校验门校验的是文章片段，不要校验预览页
        Path(a.preview).write_text(PREVIEW_TMPL.replace("__FRAGMENT__",frag),encoding="utf-8")
    print(f"ok {a.out} {len(frag)} chars")
if __name__=="__main__": main()
