from pathlib import Path
import sys, re, html

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.tmp/pdf-deps'))
import pymupdf as fitz

OUT = ROOT / 'output/pdf'
TMP = ROOT / 'tmp/pdfs'
TMP.mkdir(parents=True, exist_ok=True)
source = (OUT / 'forest-of-patience-report.md').read_text(encoding='utf-8')

def inline(text):
    text = html.escape(text)
    text = re.sub(r'`([^`]+)`', r'<span class="code">\1</span>', text)
    return re.sub(r'\[([^]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)

parts=[]
lines=source.splitlines()
i=0
while i < len(lines):
    line=lines[i]
    if not line.strip():
        i+=1; continue
    if line.startswith('|'):
        rows=[]
        while i < len(lines) and lines[i].startswith('|'):
            row=lines[i]
            if not re.match(r'^\|[\s:|\-]+$',row):
                cells=row.strip('|').split('|')
                tag='th' if not rows else 'td'
                rows.append('<tr>'+''.join(f'<{tag}>{inline(c.strip())}</{tag}>' for c in cells)+'</tr>')
            i+=1
        parts.append('<table>'+''.join(rows)+'</table>'); continue
    match=re.match(r'^(#{1,3}) (.*)',line)
    if match:
        level=len(match[1]); parts.append(f'<h{level}>{inline(match[2])}</h{level}>')
    elif re.match(r'^(- |\d+\. )',line):
        parts.append('<p class="item">'+inline(line)+'</p>')
    else:
        parts.append('<p>'+inline(line)+'</p>')
    i+=1

parts.append('<h2>부록. 구현 화면</h2><p>저장소의 기존 검증 캡처이다. 캡처 당시의 장면이며 이후 발판 크기 등 미세조정과 차이가 있을 수 있다.</p>')
for title,path in [('1스테이지: 연속 로프와 투사체 회피','docs/stage-validation/stage1.png'),('2스테이지: 가시 반동 학습 구간','docs/stage-validation/stage2.png')]:
    parts.append(f'<h3>{title}</h3><img src="{path}" width="490"><p class="caption">출처: {path} (기존 검증 자료)</p>')

css='''
@font-face {font-family: Report; src:url(malgun.ttf);}
@font-face {font-family: Report; src:url(malgunbd.ttf); font-weight:bold;}
body {font-family:Report; font-size:10pt; line-height:1.6; color:#24332e;}
h1 {font-size:25pt; color:#174c3c; margin-top:10pt; margin-bottom:12pt;}
h2 {font-size:17pt; color:#174c3c; margin-top:22pt; margin-bottom:10pt; page-break-after:avoid;}
h3 {font-size:12pt; color:#28604b; margin-top:16pt; margin-bottom:6pt; page-break-after:avoid;}
p {margin:0 0 9pt;}
.item {margin-left:9pt; margin-bottom:5pt;}
.code {font-size:9pt; color:#435a70;}
table {border-collapse:collapse; width:100%; margin:9pt 0 15pt; font-size:8.3pt;}
th {background:#e0ece5; font-weight:bold;}
td,th {border:0.5pt solid #bacbc1; padding:6pt; vertical-align:top;}
a {color:#21624f;}
.caption {font-size:8pt; color:#66766d;}
img {margin:5pt 0;}
'''
body=''.join(parts)
(OUT/'forest-of-patience-report.html').write_text('<html><head><meta charset="utf-8"><style>'+css+'</style></head><body>'+body+'</body></html>',encoding='utf-8')
story=fitz.Story(html=body,user_css=css,archive=fitz.Archive([str(ROOT),'C:/Windows/Fonts']))
writer=fitz.DocumentWriter(str(TMP/'body.pdf'))
page_rect=fitz.paper_rect('a4')
frame=page_rect+(45,44,-45,-44)
while True:
    device=writer.begin_page(page_rect)
    more,_=story.place(frame)
    story.draw(device)
    writer.end_page()
    if not more: break
writer.close()
doc=fitz.open(TMP/'body.pdf')
for n,page in enumerate(doc):
    page.insert_text((45,page.rect.height-23),f'FOREST OF PATIENCE  |  PROJECT REPORT                                         {n+1} / {len(doc)}',fontsize=8,color=(.35,.45,.40))
doc.save(OUT/'forest-of-patience-report.pdf',deflate=True,garbage=4)
doc.close()
doc=fitz.open(OUT/'forest-of-patience-report.pdf')
for n,page in enumerate(doc):
    page.get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(TMP/f'page-{n+1:02}.png')
    text=page.get_text()
    print(f'page {n+1}: {len(text)} characters')
print('PDF pages:',len(doc))
print('Korean text verified:', '3D 인내의 숲' in doc[0].get_text())
