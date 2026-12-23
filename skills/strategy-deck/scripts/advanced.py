"""Native combined, variance, schedule, paired and XY charts. No third-party runtime."""
from charts import (A,C,R,PAL,check,ref,fill,book,props,x,pack)
from xml.etree import ElementTree as ET
import io, zipfile, math
NOLINE='<a:ln><a:noFill/></a:ln>'
NONE='<c:spPr><a:noFill/>'+NOLINE+'</c:spPr>'
GRID='<c:majorGridlines><c:spPr><a:ln w="6350">'+fill('D7D7D7')+'</a:ln></c:spPr></c:majorGridlines>'
TICKS='<c:majorTickMark val="none"/><c:minorTickMark val="none"/>'
def numeric(v):
    check(type(v) in (float,int) and math.isfinite(v),'expected a finite number')
    return v
def label(v):
    check(isinstance(v,str) and v.strip(),'label required')
    return v
def axis(i,other,side,lo=None,hi=None,fmt='General',grid=False,step=None,secondary=False,fs=11):
    bounds=''
    if hi is not None:bounds+=f'<c:max val="{numeric(hi)}"/>'
    if lo is not None:bounds+=f'<c:min val="{numeric(lo)}"/>'
    if hi is not None and lo is not None:check(hi>lo,'invalid axis bounds')
    tick=f'<c:majorUnit val="{numeric(step)}"/>' if step else ''
    return f'<c:valAx><c:axId val="{i}"/><c:scaling><c:orientation val="minMax"/>{bounds}</c:scaling><c:delete val="0"/><c:axPos val="{side}"/>{GRID if grid else ""}<c:numFmt formatCode="{x(fmt)}" sourceLinked="0"/>{TICKS}<c:tickLblPos val="{"high" if side=="r" else "low"}"/>{NONE}{props(fs,0,"2251FF" if side=="r" else "333333")}<c:crossAx val="{other}"/><c:crosses val="{"max" if secondary else "autoZero"}"/><c:crossBetween val="between"/>{tick}</c:valAx>'
def category(i,other,horiz=False,hidden=False,fs=11):
    return f'<c:catAx><c:axId val="{i}"/><c:scaling><c:orientation val="{"maxMin" if horiz else "minMax"}"/></c:scaling><c:delete val="{int(hidden)}"/><c:axPos val="{"l" if horiz else "t" if hidden else "b"}"/>{TICKS}<c:tickLblPos val="{"none" if hidden else "low"}"/><c:spPr><a:ln w="9500">{fill("343434")}</a:ln></c:spPr>{props(fs)}<c:crossAx val="{other}"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="90"/><c:tickLblSkip val="1"/></c:catAx>'
def chart_xml(body,axes,legend=False,fs=11,layout=None):
    lg='<c:legend><c:legendPos val="t"/><c:overlay val="0"/>'+props(fs)+'</c:legend>' if legend else ''
    return f'<c:chartSpace xmlns:c="{C}" xmlns:a="{A}" xmlns:r="{R}"><c:lang val="en-US"/><c:roundedCorners val="0"/><c:chart><c:autoTitleDeleted val="1"/><c:plotArea>{layout or "<c:layout/>"}{body}{axes}{NONE}</c:plotArea>{lg}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>{NONE}<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>'
def labels(pos,fmt='General',color='111111',fs=11):
    return f'<c:dLbls><c:numFmt formatCode="{x(fmt)}" sourceLinked="0"/>{props(fs,1,color)}<c:dLblPos val="{pos}"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>'
def header(i,name,col=None,row=1):
    col=col or chr(66+i)
    return f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx>'+ref('str',f'${col}${row}',[label(name)])+'</c:tx>'
def rng(col,n):return f'${col}$2:${col}${n+1}'
def series(i,cats,data,colour,mode='bar',dlabels=''):
    s=header(i,data['name']);v=data['values']
    if mode=='line' or mode=='dot':
        stroke=f'<a:ln w="30480">{fill(colour)}</a:ln>' if mode=='line' else NOLINE
        s+=f'<c:spPr>{stroke}</c:spPr><c:marker><c:symbol val="circle"/><c:size val="{9 if mode=="dot" else 7}"/><c:spPr>{fill(colour)}{NOLINE}</c:spPr></c:marker>'
    else:s+=f'<c:spPr>{fill(colour)}{NOLINE}</c:spPr>' if colour else NONE
    return s+dlabels+'<c:cat>'+ref('str',rng('A',len(cats)),cats)+'</c:cat><c:val>'+ref('num',rng(chr(66+i),len(cats)),v)+'</c:val>'+('<c:smooth val="0"/>' if mode!='bar' else '')+'</c:ser>'
def extent(vals,provided=None):
    hi=max(vals)
    if provided is not None:
        check(numeric(provided)>=hi and provided>0,'axis clips data')
        return provided
    if hi<=0:return 1
    base=10**math.floor(math.log10(hi))
    return round(math.ceil(hi*1.18/base*5)*base/5,12)
def standard(d,n):
    cats=d['categories'];ss=d['series']
    check(len(ss)==n and all(len(z['values'])==len(cats) for z in ss),'series length mismatch')
    check(len({label(z['name']) for z in ss})==n,'duplicate series')
    for z in ss:
        for v in z['values']:numeric(v)
    return cats,ss
def xy(d,fs):
    pts=d['points'];bubble=d['type']=='bubble'
    check(1<=len(pts)<=20 and len({label(p['name']) for p in pts})==len(pts),'need 1–20 distinct point names')
    names=[p['name'] for p in pts]
    ss=[dict(name=label(d['xLabel']),values=[numeric(p['x']) for p in pts]),dict(name=label(d['yLabel']),values=[numeric(p['y']) for p in pts])]
    if bubble:
        ss.append(dict(name=label(d['sizeLabel']),values=[numeric(p['size']) for p in pts]))
        check(min(ss[-1]['values'])>0,'bubble area must be positive')
    tag='bubbleChart' if bubble else 'scatterChart'
    b='<c:'+tag+'>'+('' if bubble else '<c:scatterStyle val="marker"/>')+'<c:varyColors val="0"/>'
    for i,p in enumerate(pts):
        r=i+2;co=PAL[i%len(PAL)]
        b+=header(i,p['name'],'A',r)
        if bubble:b+='<c:spPr><a:solidFill><a:srgbClr val="'+co+'"><a:alpha val="80000"/></a:srgbClr></a:solidFill>'+NOLINE+'</c:spPr>'
        else:b+=NONE+'<c:marker><c:symbol val="circle"/><c:size val="10"/><c:spPr>'+fill(co)+NOLINE+'</c:spPr></c:marker>'
        for j,key in enumerate(['xVal','yVal','bubbleSize'][:len(ss)]):
            b+=f'<c:{key}>'+ref('num',f'${chr(66+j)}${r}',[ss[j]['values'][i]])+f'</c:{key}>'
        b+=('' if bubble else '<c:smooth val="0"/>')+'</c:ser>'
    if d.get('labels',True):
        b+='<c:dLbls>'+props(fs,1)+('' if bubble else '<c:dLblPos val="t"/>')+'<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="1"/><c:showBubbleSize val="0"/></c:dLbls>'
    if bubble:b+='<c:bubbleScale val="65"/><c:showNegBubbles val="0"/><c:sizeRepresents val="area"/>'
    b+='<c:axId val="10"/><c:axId val="20"/></c:'+tag+'>'
    axes=''
    for j,(k,side) in enumerate([('x','b'),('y','l')]):
        vs=ss[j]['values'];pad=max(max(vs)-min(vs),abs(max(vs))*.25,1)*.21
        lo,hi=d.get(k+'Range',[min(vs)-pad,max(vs)+pad])
        check(numeric(lo)<=min(vs) and numeric(hi)>=max(vs),'range clips points')
        axes+=axis(10+10*j,20-10*j,side,lo,hi,grid=bool(j),fs=fs)
    return chart_xml(b,axes,not d.get('labels',True),fs),book(names,ss)
def bridge(d,cats,en):
    # B:E are derived series. F is the signed, editable input.
    start=numeric(d['start']);delta=[numeric(v) for v in d['changes']]
    check(len(delta)==len(cats)-2 and delta,'need start, changes, end categories')
    total=start;cols=[[0],[start],[0],[0],[start]]
    check(start>=0,'negative starting total: use a signed reconciliation table')
    for v in delta:
        new=round(total+v,12)
        check(new>=0,'waterfall crosses below zero: use a signed reconciliation table')
        for row,value in zip(cols,[min(total,new),0,max(v,0),max(-v,0),v]):row.append(value)
        total=new
    if 'end' in d:check(math.isclose(total,numeric(d['end']),abs_tol=1e-8),'waterfall does not reconcile')
    for row,value in zip(cols,[0,total,0,0,total]):row.append(value)
    keys=['Offset','Total','Increase','Decrease','Signed input'] if en else ['偏移','合计','增加','减少','原始增减值']
    ss=[dict(name=k,values=v) for k,v in zip(keys,cols)]
    raw=book(cats,ss)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:files={k:z.read(k) for k in z.namelist()}
    key='xl/worksheets/sheet1.xml';xml=files[key].decode()
    def formula(addr,expr):
        nonlocal xml
        xml=xml.replace(f'<c r="{addr}"><v>',f'<c r="{addr}"><f>{expr}</f><v>')
    formula('C2','F2')
    for r in range(3,len(cats)+1):
        formula('B'+str(r),f'SUM(F$2:F{r-1})+MIN(0,F{r})')
        formula('D'+str(r),f'MAX(0,F{r})');formula('E'+str(r),f'MAX(0,-F{r})')
    formula('F'+str(len(cats)+1),f'SUM(F2:F{len(cats)})')
    formula('C'+str(len(cats)+1),'F'+str(len(cats)+1))
    files[key]=xml
    return ss[:4],pack(files)
def advanced(d,small=False,en=False):
    kind=d['type'];fs=10 if small else 12
    if kind in ('scatter','bubble'):return xy(d,fs)
    cats=d['categories'];n=len(cats)
    check(2<=n<=24 and len({label(c) for c in cats})==n,'2–24 distinct category strings required')
    ids='<c:axId val="10"/><c:axId val="20"/>'
    if kind in ('waterfall','gantt'):
        horiz=kind=='gantt';seq=''
        if horiz:
            _,ss=standard(d,2)
            check(min(ss[0]['values'])>=0 and min(ss[1]['values'])>0,'offset >= 0; duration > 0')
            raw=book(cats,ss)
            seq=series(0,cats,ss[0],None)+series(1,cats,ss[1],PAL[1],dlabels=labels('ctr','General','FFFFFF',fs) if d.get('labels',False) else '')
        else:
            ss,raw=bridge(d,cats,en)
            for i,(co,fmt) in enumerate(zip([None,PAL[0],PAL[3],'C84152'],['','0.##;-0.##;;','+0.##;-0.##;;','"-"0.##;0.##;;'])):
                if all(float(v).is_integer() for v in ss[i]['values']):fmt=fmt.replace('.##','')
                seq+=series(i,cats,ss[i],co,dlabels=labels('ctr',fmt,'FFFFFF',fs) if i and d.get('labels',True) else '')
        maxima=[sum(v) for v in zip(*(s['values'] for s in ss))]
        high=extent(maxima,d.get('max')) if not horiz or 'max' in d else max(maxima)
        body=f'<c:barChart><c:barDir val="{"bar" if horiz else "col"}"/><c:grouping val="stacked"/><c:varyColors val="0"/>{seq}<c:gapWidth val="{58 if horiz else 38}"/><c:overlap val="100"/>{ids}</c:barChart>'
        step=d.get('step');check(step is None or numeric(step)>0,'invalid schedule step')
        axes=category(10,20,horiz,fs=fs)+axis(20,10,'t' if horiz else 'l',0,high,grid=True,step=step,secondary=False,fs=fs)
        return chart_xml(body,axes),raw
    _,ss=standard(d,2)
    vals=[v for s in ss for v in s['values']]
    if kind=='combo':
        label(d['unit2'])
        b1=series(0,cats,ss[0],PAL[0]);b2=series(1,cats,ss[1],PAL[2],'line')
        body=f'<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/>{b1}<c:gapWidth val="95"/>{ids}</c:barChart><c:lineChart><c:grouping val="standard"/>{b2}<c:axId val="30"/><c:axId val="40"/></c:lineChart>'
        axes=''
        for j,(a,side) in enumerate([(10,'l'),(30,'r')]):
            vs=ss[j]['values']; hi=extent(vs,d.get('max2' if j else 'max'))
            axes+=category(a,a+10,hidden=bool(j),fs=fs)+axis(a+10,a,side,min(0,min(vs)*1.12),hi,grid=not j,secondary=bool(j),fs=fs)
    elif kind=='dumbbell':
        check(numeric(d.get('min',min(vals)))<=min(vals),'axis clips endpoints')
        body='<c:lineChart><c:grouping val="standard"/>'
        for i,v in enumerate(ss):
            before=all(a<=b for a,b in zip(ss[0]['values'],ss[1]['values']))
            pos=('b','t')[i] if before else ('l','r')[i]
            body+=series(i,cats,v,[PAL[0],PAL[2]][i],'dot',labels(pos,fs=fs) if d.get('labels',True) else '')
        body+='<c:hiLowLines><c:spPr><a:ln w="28575">'+fill('8CA2B9')+'</a:ln></c:spPr></c:hiLowLines><c:marker val="1"/>'+ids+'</c:lineChart>'
        axes=category(10,20,fs=fs)+axis(20,10,'l',d.get('min',min(0,min(vals)*1.25)),extent(vals,d.get('max')),grid=True,fs=fs)
    else:raise ValueError('unknown chart type')
    return chart_xml(body,axes,True,fs),book(cats,ss)
