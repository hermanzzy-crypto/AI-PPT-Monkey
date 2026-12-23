"""Native Office chart writer. Each chart has its own stand-alone XLSX."""
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO
import math, sys
A='http://schemas.openxmlformats.org/drawingml/2006/main'
C='http://schemas.openxmlformats.org/drawingml/2006/chart'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P='http://schemas.openxmlformats.org/presentationml/2006/main'
S='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
PK='http://schemas.openxmlformats.org/package/2006/'
PAL=['061F79','2251FF','00A9F4','14B8AB','99E6FF','9C217D','CC49C2','BFBFBF']
def check(ok,msg):
    if not ok:raise ValueError(msg)
def x(v):return escape(str(v),{'"':'&quot;'})
def rels(items):
    return f'<Relationships xmlns="{PK}relationships">'+''.join(f'<Relationship Id="rId{i}" Type="{R}/{k}" Target="{t}"/>' for i,(k,t) in enumerate(items,1))+'</Relationships>'
def pack(parts):
    b=BytesIO()
    with ZipFile(b,'w',compression=ZIP_DEFLATED) as z:
        for k,v in parts.items():z.writestr(k,v)
    return b.getvalue()
def book(cats,series):
    sheet=[]
    for i,row in enumerate([['']+[s['name'] for s in series]]+[[c]+[s['values'][j] for s in series] for j,c in enumerate(cats)],1):
        cells=[]
        for k,v in enumerate(row):
            addr=chr(65+k)+str(i)
            cells.append(f'<c r="{addr}" t="inlineStr"><is><t>{x(v)}</t></is></c>' if isinstance(v,str) else f'<c r="{addr}"><v>{v}</v></c>')
        sheet.append(f'<row r="{i}">{"".join(cells)}</row>')
    return pack({'[Content_Types].xml':f'<Types xmlns="{PK}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
    '_rels/.rels':rels([('officeDocument','xl/workbook.xml')]),
    'xl/workbook.xml':f'<workbook xmlns="{S}" xmlns:r="{R}"><sheets><sheet name="Data" sheetId="1" r:id="rId1"/></sheets></workbook>',
    'xl/_rels/workbook.xml.rels':rels([('worksheet','worksheets/sheet1.xml')]),
    'xl/worksheets/sheet1.xml':f'<worksheet xmlns="{S}"><dimension ref="A1:{chr(65+len(series))}{len(sheet)}"/><sheetData>{"".join(sheet)}</sheetData></worksheet>'})
def ref(kind,addr,vals):
    fmt='<c:formatCode>General</c:formatCode>' if kind=='num' else ''
    pts=''.join(f'<c:pt idx="{i}"><c:v>{x(v)}</c:v></c:pt>' for i,v in enumerate(vals))
    return f'<c:{kind}Ref><c:f>Data!{addr}</c:f><c:{kind}Cache>{fmt}<c:ptCount val="{len(vals)}"/>{pts}</c:{kind}Cache></c:{kind}Ref>'
def fill(color):return f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
def font(sz,bold=0,color='111111',serif=False):
    latin,ea=('Georgia','Songti SC') if serif else ('Arial','Heiti SC')
    if sys.platform.startswith('win'):ea='SimSun' if serif else 'Microsoft YaHei'
    elif sys.platform!='darwin':ea='Noto Serif CJK SC' if serif else 'Noto Sans CJK SC'
    return f'<a:defRPr sz="{round(sz*100)}" b="{int(bold)}">{fill(color)}<a:latin typeface="{latin}"/><a:ea typeface="{ea}"/></a:defRPr>'
def props(sz,bold=0,color='111111'):
    return f'<c:txPr><a:bodyPr rot="0"/><a:lstStyle/><a:p><a:pPr>{font(sz,bold,color)}</a:pPr></a:p></c:txPr>'
def chart(d,small=False):
    kind=d['type']; cats=d['categories']; ss=d['series']; n=len(cats)
    check(2<=n<=24 and all(isinstance(c,str) and c.strip() for c in cats) and len(set(cats))==n,'2–24 distinct category strings required')
    check(1<=len(ss)<=8 and len(set(s['name'] for s in ss))==len(ss),'1–8 uniquely named series required')
    check(all(len(s['values'])==n and all(type(v) in (float,int) and math.isfinite(v) for v in s['values']) for s in ss),'missing or non-numeric chart values')
    line=kind=='line'; horiz=kind=='bar'; stacked=kind in ('stack','share')
    check(line or horiz or stacked or kind=='column','unknown chart')
    if stacked:
        check(min(min(s['values']) for s in ss)>=0,'negative component')
        if kind=='share':check(all(abs(sum(vals)-100)<.25 for vals in zip(*(s['values'] for s in ss))),'share totals must equal 100')
    tag='lineChart' if line else 'barChart'
    group='standard' if line else ('stacked' if stacked else 'clustered')
    style='' if line else '<c:barDir val="'+('bar' if horiz else 'col')+'"/>'
    fs=10 if small else 12
    block=f'<c:{tag}>{style}<c:grouping val="{group}"/><c:varyColors val="0"/>'
    for i,s in enumerate(ss):
        k=chr(i+66);col=PAL[i]; vals=s['values']
        tx=ref('str',f'${k}$1',[s['name']]); cat=ref('str',f'$A$2:$A${n+1}',cats); val=ref('num',f'${k}$2:${k}${n+1}',vals)
        shape=f'<a:ln w="28575">{fill(col)}</a:ln>' if line else fill(col)+'<a:ln><a:noFill/></a:ln>'
        block+=f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx>{tx}</c:tx><c:spPr>{shape}</c:spPr>'
        if line:block+='<c:marker><c:symbol val="circle"/><c:size val="5"/><c:spPr>'+fill(col)+'<a:ln><a:noFill/></a:ln></c:spPr></c:marker>'
        if 'highlight' in d:
            idx=d['highlight']
            check(not line and len(ss)==1 and type(idx)==int and 0<=idx<n,'highlight needs a single bar/column series and zero-based index')
            block+=f'<c:dPt><c:idx val="{idx}"/><c:spPr>{fill(PAL[2])}</c:spPr></c:dPt>'
        block+=f'<c:cat>{cat}</c:cat><c:val>{val}</c:val>'+('<c:smooth val="0"/>' if line else '')+'</c:ser>'
    dec=d.get('decimals',max((len(str(v).split('.')[1].rstrip('0')) if '.' in str(v) else 0 for s in ss for v in s['values']),default=0))
    check(type(dec)==int and 0<=dec<=8,'use a suitable display unit')
    fmt='#,##0'+('.'+'0'*dec if dec else '')+('&quot;%&quot;' if d['unit']=='%' else '')
    fmt=f'<c:numFmt formatCode="{fmt}" sourceLinked="0"/>'
    show=d.get('labels',not stacked and (not line or len(ss)==1))
    pos='t' if line else ('ctr' if stacked else 'outEnd')
    if show:
        block+=f'<c:dLbls>{fmt}{props(fs,1,"FFFFFF" if stacked else "101010")}<c:dLblPos val="{pos}"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>'
    if not line:block+=f'<c:gapWidth val="{65 if n>3 else 105}"/><c:overlap val="{100 if stacked else 0}"/>'
    block+=f'<c:axId val="10"/><c:axId val="20"/></c:{tag}>'
    invisible='<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
    ticks='<c:majorTickMark val="none"/><c:minorTickMark val="none"/>'
    ax=f'<c:catAx><c:axId val="10"/><c:scaling><c:orientation val="{"maxMin" if horiz else "minMax"}"/></c:scaling><c:delete val="0"/><c:axPos val="{"l" if horiz else "b"}"/>{ticks}<c:tickLblPos val="low"/><c:spPr><a:ln w="9500">{fill("252525")}</a:ln></c:spPr>{props(fs)}<c:crossAx val="20"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="80"/><c:tickLblSkip val="1"/></c:catAx>'
    values=[v for s in ss for v in s['values']]
    if stacked:values=list(map(sum,zip(*(s['values'] for s in ss))))
    high=max(values); low=min(values)
    limits=''
    if 'max' in d:
        check(d['max']>=high and d['max']>0,'axis clips values')
        limits+=f'<c:max val="{d["max"]}"/>'
    elif kind=='share':limits+='<c:max val="100"/>'
    elif line and show and high>0:limits+=f'<c:max val="{high*1.27:g}"/>'
    if low>=0:limits+='<c:min val="0"/>'
    grid='' if show else '<c:majorGridlines><c:spPr><a:ln w="6350">'+fill("D7D7D7")+'</a:ln></c:spPr></c:majorGridlines>'
    ax+=f'<c:valAx><c:axId val="20"/><c:scaling><c:orientation val="minMax"/>{limits}</c:scaling><c:delete val="0"/><c:axPos val="{"b" if horiz else "l"}"/>{grid}{fmt}{ticks}<c:tickLblPos val="{"none" if show else "low"}"/>{invisible}{props(fs-1)}<c:crossAx val="10"/><c:crosses val="{"max" if horiz else "autoZero"}"/><c:crossBetween val="between"/></c:valAx>'
    legend='' if len(ss)==1 else '<c:legend><c:legendPos val="t"/><c:overlay val="0"/>'+props(fs-1)+'</c:legend>'
    xml=f'<c:chartSpace xmlns:c="{C}" xmlns:a="{A}" xmlns:r="{R}"><c:lang val="en-US"/><c:roundedCorners val="0"/><c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/>{block}{ax}{invisible}</c:plotArea>{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>{invisible}<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>'
    return xml,book(cats,ss)
