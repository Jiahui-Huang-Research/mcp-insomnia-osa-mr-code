from pathlib import Path
from collections import defaultdict
import csv, math
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from docx import Document
from docx.shared import Inches, Pt
import pypdfium2 as pdfium
from PIL import Image

HERE=Path(__file__).parent
ROOT=HERE.parent
SRC=HERE/'s12_stratified_removal.csv'
if not SRC.exists():
    SRC=ROOT/'GitHub_public_code_draft_2026-12-03'/'results'/'sensitivity'/'s12_stratified_removal.csv'
FIG_DOC=HERE/'Supplementary_Figures_S1-S17_input.docx'
PDF=HERE/'Figure_S8_corrected.pdf'
PNG=HERE/'Figure_S8_corrected.png'
TIFF=HERE/'Figure_S8_corrected.tiff'
DOC=HERE/'Supplementary_Figures_S1-S17_S8_corrected.docx'

rows=list(csv.DictReader(SRC.open(encoding='utf-8-sig',newline='')))
assert len(rows)==16
by=defaultdict(dict)
for r in rows:
    by[r['direction']][r['analysis']]=r
labels={
 'jansen_to_mcp':'Jansen insomnia to MCP',
 'mcp_to_osa':'MCP to OSA',
 'osa_to_mcp':'OSA to MCP',
 'mcp_to_neale':'MCP to Neale insomnia',
}
limits={
 'jansen_to_mcp':(0.105,0.155),
 'mcp_to_osa':(0.42,1.06),
 'osa_to_mcp':(-0.005,0.105),
 'mcp_to_neale':(-0.015,0.205),
}
W,H=540,530
pdfmetrics.registerFont(TTFont('Arial',r'C:\Windows\Fonts\arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold',r'C:\Windows\Fonts\arialbd.ttf'))
c=canvas.Canvas(str(PDF),pagesize=(W,H))
blue=HexColor('#17608B'); orange=HexColor('#C65A12'); ink=HexColor('#203246'); light=HexColor('#D8E1E8')

def txt(x,y,s,size=8,color=ink,font='Arial'):
    c.setFillColor(color); c.setFont(font,size); c.drawString(x,y,s)
def centered(x,y,s,size=8,color=ink,font='Arial-Bold'):
    c.setFillColor(color); c.setFont(font,size); c.drawCentredString(x,y,s)
def line(x1,y1,x2,y2,color=light,width=.65):
    c.setStrokeColor(color); c.setLineWidth(width); c.line(x1,y1,x2,y2)

txt(24,H-35,'A   IVW estimates before and after BMI-variant exclusion',9,ink,'Arial-Bold')
txt(24,H-49,'Horizontal lines are 95% confidence intervals; axes use outcome-specific scales.',7.1,ink)

order=['jansen_to_mcp','mcp_to_osa','osa_to_mcp','mcp_to_neale']
panels=[(24,270),(282,270),(24,91),(282,91)]
pw=234; ph=161
for direction,(x,y) in zip(order,panels):
    c.setStrokeColor(light); c.setLineWidth(.7); c.roundRect(x,y,pw,ph,5,stroke=1,fill=0)
    txt(x+10,y+ph-18,labels[direction],8.1,ink,'Arial-Bold')
    left=x+55; right=x+pw-12; base=y+43
    low,high=limits[direction]
    mapx=lambda v: left+(float(v)-low)/(high-low)*(right-left)
    for j in range(5):
        v=low+(high-low)*j/4
        xx=mapx(v)
        line(xx,base,xx,y+ph-35,light,.45)
        centered(xx,base-13,f'{v:.3f}' if direction=='jansen_to_mcp' else f'{v:.2f}',6.4)
    if low<0<high:
        line(mapx(0),base,mapx(0),y+ph-35,HexColor('#9BA8B4'),.8)
    configs=[('original','Original',blue,y+ph-62),('仅剔除BMI相关位点','BMI excluded',orange,y+ph-99)]
    for key,name,color,yy in configs:
        r=by[direction][key]
        lo=float(r['ci_lo']); hi=float(r['ci_hi']); b=float(r['beta'])
        assert low<=lo<b<hi<=high, (direction,key,lo,b,hi,limits[direction])
        txt(x+9,yy-2,name,6.5)
        line(mapx(lo),yy,mapx(hi),yy,color,1.65)
        line(mapx(lo),yy-3,mapx(lo),yy+3,color,1.1)
        line(mapx(hi),yy-3,mapx(hi),yy+3,color,1.1)
        c.setFillColor(color); c.circle(mapx(b),yy,3,stroke=0,fill=1)
        txt(x+9,yy-14,f"n={r['retained_n']}",6.2,color)
    txt(x+pw-44,y+15,'IVW beta',6.8)

txt(24,75,'B   Number of variants excluded by direction',9,ink,'Arial-Bold')
txt(24,61,'BMI-associated variants: 4 / 0 / 2 / 0. Waist or body-fat matches: 0 in all directions.',7.1,ink)
for i,d in enumerate(order):
    x=24+i*129; v=int(by[d]['仅剔除BMI相关位点']['removed_n'])
    txt(x,43,['Jansen to MCP','MCP to OSA','OSA to MCP','MCP to Neale'][i],6.8)
    line(x,30,x+97,30,light,1)
    if v:
        c.setFillColor(orange); c.roundRect(x,27,v/4*97,6,2,stroke=0,fill=1)
    txt(x+101,27,str(v),7,orange if v else ink,'Arial-Bold')
c.showPage(); c.save()

# Python-only PDF rasterization for Word embedding and a high-resolution TIFF.
pdf=pdfium.PdfDocument(str(PDF))
page=pdf[0]
im=page.render(scale=3).to_pil().convert('RGB')
im.save(PNG,optimize=True)
page.render(scale=600/72).to_pil().convert('RGB').save(TIFF,compression='tiff_lzw',dpi=(600,600))

if FIG_DOC.exists():
    d=Document(FIG_DOC)
    assert 'Supplementary Fig. S8' in d.paragraphs[21].text
    p=d.paragraphs[22]
    p.clear()
    p.add_run().add_picture(str(PNG),width=Inches(6.0))
    d.paragraphs[23].text=(
     'Note: (A) Inverse-variance weighted (IVW) effect estimates (points) and 95% confidence intervals (horizontal lines) before and after excluding BMI-associated instruments. The four directions use separate horizontal effect scales because the outcome traits differ. Original and post-exclusion instrument counts were 158/154 for Jansen insomnia→MCP, 28/28 for MCP→OSA, 22/20 for OSA→MCP, and 43/43 for MCP→Neale insomnia proxy. (B) Four BMI-associated instruments were excluded for Jansen insomnia→MCP, two for OSA→MCP and none for the other directions. The prespecified waist/body-fat screen identified no additional matches in any direction. No matching variant under this screen does not exclude all possible adiposity-related pleiotropy. Full estimates, confidence intervals, P values and excluded rsIDs are in Supplementary Table S12.'
    )
    d.paragraphs[23].style='Normal'
    for run in d.paragraphs[23].runs:
        run.font.size=Pt(8.5)
    d.save(DOC)
print(PDF,PNG,TIFF,DOC,sep='\n')
