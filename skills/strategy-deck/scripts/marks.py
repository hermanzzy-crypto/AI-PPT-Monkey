"""Editable slide annotations and footnote validation."""
import re
from charts import check,fill,x
from advanced import numeric,label
from copy import deepcopy
MARK=re.compile(r'\[\^(\d+)\]')
def prep(s):
    s=deepcopy(s);notes=s.get('footnotes',[]);check(isinstance(notes,list) and len(notes)<=3,'use up to 3 footnotes')
    for k,v in enumerate(notes,1):
        check(type(v.get('id',k))==int and v.get('id',k)==k,'footnote IDs must start at 1 in order')
        label(v['text']);check(not MARK.search(v['text']),'nested footnote')
        if 'target' in v:
            obj=s
            fields=v['target'].split('.')
            for f in fields[:-1]:obj=obj[int(f)] if isinstance(obj,list) else obj[f]
            field=int(fields[-1]) if isinstance(obj,list) else fields[-1]
            obj[field]=label(obj[field])+f'[^{k}]'
    return s
def superscript(t,r,size):
    pos=0;buf=''
    for m in MARK.finditer(t):
        if m.start()>pos:buf+=f'<a:r>{r}<a:t>{x(t[pos:m.start()])}</a:t></a:r>'
        pr=r.replace('<a:rPr ', '<a:rPr baseline="33000" ').replace('sz="'+str(round(100*size))+'"','sz="'+str(round(68*size))+'"')
        buf+=f'<a:r>{pr}<a:t>{m[1]}</a:t></a:r>';pos=m.end()
    if pos<len(t) or not buf:buf+=f'<a:r>{r}<a:t>{x(t[pos:])}</a:t></a:r>'
    return buf
def endnotes(pg,s,foot,width,color='111111',hero=False):
    notes=s.get('footnotes',[])
    pg.expected=len(notes)
    if not notes:
        pg.text('Source',foot,(44,490 if hero else 494,width,37 if hero else 34),8,False,color,minimum=7);return
    data='     '.join(f"{i}. "+v['text'] for i,v in enumerate(notes,1))
    pg.text('Footnotes',data,(44,487,width,23),8,False,color,minimum=7)
    pg.text('Source',foot,(44,512,width,23),8,False,color,minimum=7)
    pg.notes.append(data)
def connector(pg,no,x1,y1,x2,y2,color):
    check(all(0<=z<=n for z,n in [(x1,960),(x2,960),(y1,540),(y2,540)]),'invalid leader endpoints')
    a,b,w,h=[round(v*12700) for v in (min(x1,x2),min(y1,y2),abs(x1-x2),abs(y1-y2))]
    pg.objs.append(f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{len(pg.objs)+2}" name="Leader {no}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr><a:xfrm flipH="{int(x1>x2)}" flipV="{int(y1>y2)}"><a:off x="{a}" y="{b}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="13970">{fill(color)}<a:tailEnd type="triangle" w="sm" len="sm"/></a:ln></p:spPr></p:cxnSp>')
def annotate(pg,s):
    marks=s.get('annotations',[]);check(isinstance(marks,list) and len(marks)<=5,'up to five annotations')
    boxes=[]
    for no,m in enumerate(marks,1):
        a=m['anchor'];key=a.get('plot')
        if key is not None:
            check(type(key)==int and key in pg.frames,'unknown annotation plot')
            (xx,yy,w,h),d=pg.frames[key]
        else:xx,yy,w,h=0,0,960,540;d={}
        if 'cell' in a:
            check(d.get('type') in ('table','heatmap'),'cell needs a table plot')
            r,c=a['cell'];weights=d.get('widths',[1]*len(d['columns']))
            check(0<=r<=len(d['rows']) and 0<=c<len(weights),'invalid table cell')
            u=(sum(weights[:c])+.92*weights[c])/sum(weights);v=(r+.5)/(len(d['rows'])+1)
        elif 'point' in a:
            check(d.get('type') in ('column','bar','line') and len(d['series'])==1 and 'max' in d and min(d['series'][0]['values'])>=0,'point requires one nonnegative bar/column/line series and fixed max')
            j=a['point'];n=len(d['categories']);check(type(j)==int and 0<=j<n,'point index')
            t=(j+.5)/n;q=d['series'][0]['values'][j]/d['max']
            if d['type']=='bar':u,v=.18+.73*q,.10+.79*t
            else:u,v=.08+.84*t,.10+.74*(1-q)
        else:u,v=numeric(a['x']),numeric(a['y'])
        check(0<=u<=1 and 0<=v<=1,'anchor coordinates must be fractions')
        px=xx+u*w;py=yy+v*h
        if 'box' in m:box=m['box']
        else:
            dx,dy=m.get('offset',[-170 if px>530 else 28,-60 if py>215 else 30])
            box=[px+dx,py+dy,m.get('width',149),m.get('height',34)]
        l,t,bw,bh=map(numeric,box)
        check(t+bh<=486 and not (l<=px<=l+bw and t<=py<=t+bh),'annotation covers footer or anchor')
        check(all(l>=b[0]+b[2] or b[0]>=l+bw or t>=b[1]+b[3] or b[1]>=t+bh for b in boxes),'overlapping annotation boxes')
        boxes.append(box)
        co='FFFFFF' if m.get('light') else '061F79'
        if m.get('leader',True):connector(pg,no,max(l,min(px,l+bw)),max(t,min(py,t+bh)),px,py,co)
        pg.text('Annotation '+str(no),label(m['text']),box,12,True,co,anchor='ctr',align='ctr',bg='061F79' if m.get('light') else 'FFFFFF',minimum=10)
