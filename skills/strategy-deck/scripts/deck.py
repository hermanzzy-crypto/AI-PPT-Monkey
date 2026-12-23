"""Portable, two-stage presentation compiler. Python 3.9+ standard library."""
import argparse, datetime, json, math, os, re, sys, unicodedata, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
sys.dont_write_bytecode=True
from charts import A,C,P,R,PK,chart,check,fill,font,pack,rels,x
from advanced import advanced
from layouts import prepare, special, tint
from marks import annotate, endnotes, prep, superscript, MARK
ASSETS=Path(__file__).resolve().parents[1]/'assets'
U=lambda v:round(v*12700)
def width(s):
    return sum(1 if unicodedata.east_asian_width(c) in 'FW' else .32 if c in " .ilI'()1," else .62 for c in MARK.sub('1',str(s)))
def fit(s,w,h,size,minimum):
    while size>=minimum:
        lines=sum(max(1,math.ceil(width(t)*size*1.025/w)) for t in str(s).split('\n'))
        if lines*size*1.26<=h:return size
        size-=.5
    raise ValueError(f'Shorten or split this text: {s}')
def para(s,size,bold=False,color='111111',serif=False,align='l'):
    r=font(size,bold,color,serif).replace('a:defRPr','a:rPr').replace('<a:rPr ','<a:rPr lang="en-US" altLang="zh-CN" ')
    return ''.join(f'<a:p><a:pPr algn="{align}"><a:lnSpc><a:spcPct val="100000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="0"/></a:spcAft><a:buNone/></a:pPr>{superscript(t,r,size)}</a:p>' for t in str(s).split('\n'))
def geom(b,frame=False):
    a,b0,w,h=b
    check(a>=0 and b0>=0 and w>0 and h>0 and a+w<=960.01 and b0+h<=540.01,'out of slide')
    t='p:xfrm' if frame else 'a:xfrm'
    return f'<{t}><a:off x="{U(a)}" y="{U(b0)}"/><a:ext cx="{U(w)}" cy="{U(h)}"/></{t}>'
def table(d,w,h):
    cols=d['columns'];rows=d['rows']; n=len(cols); m=len(rows)
    check(2<=n<=10 and 1<=m<=16 and all(len(r)==n for r in rows),'invalid table shape')
    ww=d.get('widths',[1]*n);check(len(ww)==n and min(ww)>0,'bad widths')
    ww=[v*w/sum(ww) for v in ww]; rh=h/(m+int(d.get("_header",True)))
    grid=''.join(f'<a:gridCol w="{U(v)}"/>' for v in ww)
    xml=f'<a:tbl><a:tblPr firstRow="1" bandRow="0"/><a:tblGrid>{grid}</a:tblGrid>'
    for i,row in enumerate([cols]+rows):
        if not i and not d.get("_header",True):continue
        xml+=f'<a:tr h="{U(rh)}">'
        for j,t in enumerate(row):
            high=i in d.get('emphasis',[])
            bg='E3FAF9' if high else 'FFFFFF'
            line='2251FF' if not i else 'BFBFBF'
            edges=''.join(f'<a:ln{k} w="10160">'+(fill(line) if k=='B' else '<a:noFill/>')+f'</a:ln{k}>' for k in 'LRTB')
            sz=fit(t,ww[j]-10,rh-3,min(14 if not i else 13,round(rh*.62,1)),8)
            cell=tint(d,i,j,t)
            ink='061F79' if high else '101010'
            if cell:bg,ink=cell
            body=para(t,sz,not i or not j or high or bool(cell),ink,False,'ctr' if cell else 'r' if j in d.get('right',[]) else 'l')
            xml+=f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>{body}</a:txBody><a:tcPr marL="50800" marR="50800" marT="12700" marB="12700" anchor="ctr">{edges}{fill(bg)}</a:tcPr></a:tc>'
        xml+='</a:tr>'
    return xml+'</a:tbl>'
def req(t):
    check(isinstance(t,str) and t.strip() and not re.search(r'[\x00-\x09\x0b-\x1f]',t),'missing or invalid text')
    return t
def evidence(s,refs,en):
    ids=s['refs'];check(isinstance(ids,list) and ids and len(set(ids))==len(ids),'refs required')
    footer=[];notes=[req(s['note'])]
    for key in ids:
        v=refs[key]; src=req(v['source']);dt=req(v['date']);at=req(v['at']);fact=req(v['fact'])
        if v.get('external') or 'url' in v:
            check(re.match(r'https?://[^/\s]+',v['url']) and re.fullmatch(r'\d{4}(-\d\d){0,2}',dt),'external source needs URL and publication date')
            datetime.date.fromisoformat(req(v['accessed']))
        footer.append(f'[{key}] {src}  {dt}  {at}')
        notes.append(footer[-1]+'\n'+fact+'\n'+v.get('url','')+' '+v.get('accessed',''))
    return ('Sources  ' if en else '资料来源  ')+'     '.join(footer),notes
class Page:
    def __init__(self,num,idx,s,refs,db,en,folder):
        self.num=num;self.db=db;self.objs=[];self.frames={};self.expected=0
        s=prepare(prep(s),en)
        self.render(num,idx,s,refs,db,en,folder)
        annotate(self,s)
        et=ET.fromstring(self.xml())
        ids=[int(r.find('{'+A+'}t').text) for r in et.iter('{'+A+'}r') if r.find('{'+A+'}rPr').get('baseline')]
        check(set(ids)==set(range(1,self.expected+1)),'missing, duplicate definition or orphan footnote number')
    def tableframe(self,name,b,t):
        self.frame(name,b,A.rsplit('/',1)[0]+'/table',table(t,b[2],b[3]))
    def render(self,num,idx,s,refs,db,en,folder):
        self.links=[('slideLayout','../slideLayouts/slideLayout6.xml'),('notesSlide',f'../notesSlides/notesSlide{idx}.xml')]
        foot,self.notes=evidence(s,refs,en)
        title=req(s['title']); sub=s.get('sub',''); mode=s['layout']
        if mode in ('hero','divider','closing'):
            img=ASSETS/'cover.png'
            if 'image' in s:
                img=(folder/s['image']).resolve()
                check(folder in img.parents and img.is_file() and img.suffix.lower() in ('.png','.jpg','.jpeg'),'use local image under plan folder')
                self.notes.append(req(s['credit']))
            else:self.notes.append('AI-generated abstract background' if en else '背景为 AI 生成的抽象建筑图。')
            raw=img.read_bytes(); ext='png' if raw.startswith(b'\x89PNG') else 'jpg'
            check(ext=='png' or raw.startswith(b'\xff\xd8'),'invalid image')
            name=f'hero{idx}.{ext}';db['ppt/media/'+name]=raw;self.links.append(('image','../media/'+name))
            self.objs.append(f'<p:pic><p:nvPicPr><p:cNvPr id="2" name="Hero"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId3"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>{geom((0,0,960,540))}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
            color='101010' if s.get('light') else 'FFFFFF'
            if mode=='divider':
                self.text('Chapter',req(s['chapter']),(43,55,505,100),66,True,'99E6FF' if not s.get('light') else '2251FF',True,minimum=26)
                self.text('Title',title,(43,168,515,167),33,True,color,True,minimum=24)
                self.text('Context',sub,(44,355,440,83),16,False,color)
                endnotes(self,s,foot,435,color,True);return
            if mode=='closing':
                self.text('Title',title,(43,66,523,177),34,True,color,True,'b',minimum=24)
                self.text('Closing decision',req(s['decision']),(44,280,486,90),20,True,'99E6FF' if not s.get('light') else '2251FF')
                self.text('Context',sub,(44,389,455,80),15,False,color)
                endnotes(self,s,foot,435,color,True);return
            self.text('Title',title,(43,95,535,175),38,True,color,True,'b',minimum=29)
            self.text('Context',sub,(44,298,485,88),17,False,color,minimum=14)
            endnotes(self,s,foot,435,color,True)
            return
        check(mode in ('grid','exhibit','matrix','rail','agenda','summary','roadmap','quadrant'),'invalid layout')
        rail=mode=='rail'; W=612 if rail else 872
        if rail:
            reads=s['readouts'];check(1<=len(reads)<=3,'1–3 readouts')
            self.text('Commentary background','',(680,0,280,540),10,bg='E6E6E6')
            h=362/len(reads)
            for i,(key,body) in enumerate(reads):
                y=112+i*h
                self.text('Finding '+str(i+1),req(key),(703,y,233,48),29,True,'2251FF',True,minimum=16)
                self.text('Interpretation '+str(i+1),req(body),(703,y+51,233,h-54),14,minimum=11)
        self.text('Title',title,(44,11,W,67),25,True,'080808',True,minimum=21)
        self.text('Scope',sub,(44,80,W,31),16,minimum=11)
        endnotes(self,s,foot,W if rail else 833)
        self.text('Folio',num,(912,501,24,19),9,align='r')
        if special(self,s,en):return
        plots=s['plots']; n=len(plots)
        if mode=='grid':check(n in (2,3,4,6,8),'grid count')
        else:check(n==1,'one exhibit required')
        if mode=='matrix':check(plots[0]['type'] in ('table','heatmap'),'matrix requires table')
        if s.get('shared'):
            check(len(set(d['unit'] for d in plots))==1 and len(set(d['max'] for d in plots))==1 and all(min(t['values'])>=0 for d in plots for t in d['series']),'shared axes require same unit, max and nonnegative values')
        band=s.get('detail')
        if band:
            check(mode=='grid' and n in (2,3) and band['type']=='table' and 1<=len(band['rows'])<=4,'detail requires 2–3 exhibits and a short table')
            check(band['refs'] and set(band['refs'])<=set(s['refs']),'table references missing')
            heading=req(band['heading'])+' '+''.join('['+k+']' for k in band['refs'])
            self.text('Detail measure',heading,(44,351,872,20),13,True,minimum=11)
            self.frame('Detail table',(44,373,872,114),A.rsplit('/',1)[0]+'/table',table(band,872,114))
        cols=n if n<=3 else n//2
        w=(W-(cols-1)*20)/cols; h=226 if band else 370 if n<=3 else 179
        common_w=w
        scenario='assumptions' in s
        for j,d in enumerate(plots):
            w=common_w;xx=44+(j%cols)*(w+20); yy=117+(j//cols)*191
            if scenario:xx,w=(44,482) if j==0 else (545,371)
            tab=d['type'] in ('table','heatmap'); code=str(j+1)
            ids=d['refs'];check(ids and set(ids)<=set(s['refs']),'exhibit references missing on page')
            lab=req(d['heading'])+('' if tab or d['type'] in ('scatter','bubble') else '，'+req(d['unit']) if not en else ', '+req(d['unit']))
            if d['type']=='combo':
                lab=req(d['heading'])+('    Left: ' if en else '    左轴 ')+req(d['unit'])+('    Right: ' if en else '    右轴 ')+req(d['unit2'])
            if d['type'] in ('scatter','bubble'):
                lab=req(d['heading'])+('    X  ' if en else '    横轴 ')+req(d['xLabel'])+('    Y  ' if en else '    纵轴 ')+req(d['yLabel'])
                if d['type']=='bubble':lab+=('    Area  ' if en else '    面积 ')+req(d['sizeLabel'])
            if len(s['refs'])>1:lab+=' '+''.join('['+k+']' for k in ids)
            hd=25 if n<4 else 21
            self.text('Measure '+code,lab,(xx,yy,w,hd),14 if n<4 else 12,True,minimum=9)
            self.text('Rule '+code,'',(xx,yy+hd,w,.7),1,bg='151515')
            ft=0
            if 'insight' in d:
                ft=(85 if 'callout' in d else 59 if n in (2,3) else 42) if n<4 else 26
                if 'callout' in d:
                    check(n<=3 and not band,'callout requires one row without a detail table')
                    self.text('Delta '+code,req(d['callout']),(xx,yy+h-ft+4,w,35),23,True,'2251FF',True,minimum=16)
                if band:ft=28
                off=39 if 'callout' in d else 3
                self.text('Readout '+code,req(d['insight']),(xx,yy+h-ft+off,w,ft-off),12 if band else 13 if n<4 else 11, bool(band),'061F79' if band else '111111',minimum=9)
            b=(xx,yy+hd+7,w,h-hd-ft-8)
            self.frames[j+1]=(b,d)
            if tab:self.frame('Table '+code,b,A.rsplit('/',1)[0]+'/table',table(d,b[2],b[3]))
            else:
                if d['type'] in ('combo','waterfall','gantt','dumbbell','scatter','bubble'):
                    data,book=advanced(d,n>=4,en)
                else:
                    data,book=chart(d,n>=4)
                    if any(z['anchor'].get('plot')==j+1 and 'point' in z['anchor'] for z in s.get('annotations',[])):
                        a,b0,c0,h0=(.18,.10,.73,.79) if d['type']=='bar' else (.08,.10,.84,.74)
                        manual=f'<c:layout><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:wMode val="factor"/><c:hMode val="factor"/><c:x val="{a}"/><c:y val="{b0}"/><c:w val="{c0}"/><c:h val="{h0}"/></c:manualLayout></c:layout>'
                        data=data.replace('<c:layout/>',manual)
                k=f'{idx}_{j+1}';name=f'chart{k}.xml'
                db['ppt/charts/'+name]=data;db[f'ppt/embeddings/data{k}.xlsx']=book
                db['ppt/charts/_rels/'+name+'.rels']=rels([('package',f'../embeddings/data{k}.xlsx')])
                self.links.append(('chart','../charts/'+name))
                self.frame('Chart '+code,b,C,f'<c:chart r:id="rId{len(self.links)}"/>')
    def text(self,name,t,b,size,bold=False,color='111111',serif=False,anchor='t',align='l',bg='',minimum=9):
        if not t and not bg:return
        i=len(self.objs)+2
        body=''
        if t:
            sz=fit(t,b[2],b[3],size,minimum)
            body=f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>{para(t,sz,bold,color,serif,align)}</p:txBody>'
        shade=fill(bg) if bg else '<a:noFill/>'
        self.objs.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>{geom(b)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{shade}<a:ln><a:noFill/></a:ln></p:spPr>{body}</p:sp>')
    def frame(self,name,b,uri,body):
        self.objs.append(f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{len(self.objs)+2}" name="{name}"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>{geom(b,True)}<a:graphic><a:graphicData uri="{uri}">{body}</a:graphicData></a:graphic></p:graphicFrame>')
    def xml(self):
        return f'<p:sld xmlns:p="{P}" xmlns:a="{A}" xmlns:c="{C}" xmlns:r="{R}"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{"".join(self.objs)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
def build(plan,out,approved=False):
    data=json.loads(plan.read_text(encoding='utf-8-sig')); story=data['story']; pages=data['pages']
    check(data.get('lang','zh') in ('en','zh'),'lang zh/en')
    check(story and len(set(req(s) for s in story))==len(story),'need distinct action titles')
    nums=[s['page'] for s in pages]
    check(nums==sorted(set(nums)) and all(type(i)==int and 1<=i<=len(story) for i in nums),'invalid page numbers')
    if approved:check(nums==list(range(1,len(story)+1)),'full plan missing pages')
    else:check(len(nums)==min(len(story),2),'proof requires exactly two pages, or one for a one-page story')
    with zipfile.ZipFile(ASSETS/'base.pptx') as z:db={k:z.read(k) for k in z.namelist()}
    ct=db['[Content_Types].xml'].decode('utf-8-sig').split('</Types>')[0]
    ct=re.sub('<Override PartName="/ppt/(?:notesSlides|slides)/[^>]+>','',ct)
    for ext,typ in [('png','image/png'),('jpg','image/jpeg'),('xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')]:
        ct+=f'<Default Extension="{ext}" ContentType="{typ}"/>'
    note=db['ppt/notesSlides/notesSlide1.xml'].decode()
    pres=db['ppt/presentation.xml'].decode()
    links=db['ppt/_rels/presentation.xml.rels'].decode('utf-8-sig')
    links=re.sub('<Relationship Type="[^"]+/slide" [^>]+>','',links).split('</Relationships>')[0]
    ids=''
    for i,s in enumerate(pages,1):
        n=s['page']
        if s['layout']=='agenda':
            dest=[t['page'] for t in s['items']]
            check(all(type(j)==int and 1<=j<=len(story) for j in dest) and dest==sorted(set(dest)),'invalid agenda destinations')
        try:pg=Page(n,i,dict(s,title=story[n-1]),data['sources'],db,data.get('lang')=='en',plan.resolve().parent)
        except Exception as e:raise ValueError(f'Page {n}: {e}') from e
        db[f'ppt/slides/slide{i}.xml']=pg.xml()
        db[f'ppt/slides/_rels/slide{i}.xml.rels']=rels(pg.links)
        note_text=''.join(para(t,11) for t in pg.notes)
        db[f'ppt/notesSlides/notesSlide{i}.xml']=re.sub(r'<a:p xmlns:a="[^"]+" />',lambda _:f'<a:p xmlns:a="{A}"/>'+note_text,note,count=1).replace('<p:notes xmlns:p=',f'<p:notes xmlns:a="{A}" xmlns:p=')
        db[f'ppt/notesSlides/_rels/notesSlide{i}.xml.rels']=rels([('slide',f'../slides/slide{i}.xml'),('notesMaster','../notesMasters/notesMaster1.xml')])
        ids+=f'<p:sldId id="{255+i}" r:id="pg{i}" xmlns:r="{R}"/>'
        links+=f'<Relationship Type="{R}/slide" Target="slides/slide{i}.xml" Id="pg{i}"/>'
        for t in ('slide','notesSlide'):
            ct+=f'<Override PartName="/ppt/{t}s/{t}{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.{t}+xml"/>'
    for k in db:
        if k.startswith('ppt/charts/chart') and k.endswith('.xml'):
            ct+=f'<Override PartName="/{k}" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>'
    db['[Content_Types].xml']=ct+'</Types>'
    db['ppt/_rels/presentation.xml.rels']=links+'</Relationships>'
    db['ppt/presentation.xml']=re.sub(r'<p:sldIdLst>.*?</p:sldIdLst>',lambda _:'<p:sldIdLst>'+ids+'</p:sldIdLst>',pres)
    db['docProps/app.xml']=db['docProps/app.xml'].decode().replace('>0</ap:Slides>',f'>{len(nums)}</ap:Slides>').replace('>0</ap:Notes>',f'>{len(nums)}</ap:Notes>')
    for k,v in db.items():
        if k.endswith(('.xml','.rels')):ET.fromstring(v)
    check(out.suffix.lower()=='.pptx','output must be .pptx')
    raw=pack(db)
    with out.open('xb') as fh:fh.write(raw)
    print(out,'pages',nums,'charts',sum(k.endswith('.xlsx') for k in db))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('plan',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--approved',action='store_true',help='Only after explicit user approval of the story and proof.')
    a=parser.parse_args()
    try:build(a.plan,a.output,a.approved)
    except (ValueError,KeyError,TypeError,OSError,ET.ParseError,IndexError) as e:parser.error(str(e))
