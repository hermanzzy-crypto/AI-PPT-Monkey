"""Check the native parts, workbook bindings and the notes of a deck.py file."""
import io, sys, re, zipfile, posixpath
from xml.etree import ElementTree as E
sys.dont_write_bytecode=True
from charts import P,A,C,S,R,check
def inspect(path):
    ns={'p':P,'a':A,'c':C,'s':S}; used=set(); books=set()
    with zipfile.ZipFile(path) as z:
        check(z.testzip() is None,'broken ZIP')
        xml={k:E.fromstring(z.read(k)) for k in z.namelist() if k.endswith(('.xml','.rels'))}
        links={}
        for k,r in xml.items():
            if not k.endswith('.rels'):continue
            base=posixpath.dirname(posixpath.dirname(k)); lookup={}
            for item in r:
                check(item.get('TargetMode')!='External','unexpected external relationship')
                t=posixpath.normpath(posixpath.join(base,item.get('Target'))).lstrip('/')
                check(t in z.namelist(),'missing '+t); lookup[item.get('Id')]=t
            links[posixpath.join(base,posixpath.basename(k)[:-5])]=lookup
        slides=xml['ppt/presentation.xml'].findall('p:sldIdLst/p:sldId',ns)
        check(slides,'empty deck')
        for page,rel in enumerate(slides,1):
            target=links['ppt/presentation.xml'][rel.get('{'+R+'}id')]; s=xml[target]
            txt=s.findall('.//p:sp/p:txBody//a:t',ns); tbl=s.findall('.//a:tbl',ns); charts=s.findall('.//c:chart',ns)
            for t in tbl:
                check(any(t is v[0] and v.get('uri')==A.rsplit('/',1)[0]+'/table' for v in s.findall('.//a:graphicData',ns) if len(v)),'invalid table binding')
            check(txt and any(t.text for t in txt),'no editable text')
            note=next(v for v in links[target].values() if v.startswith('ppt/notesSlides/'))
            check(xml[note].findall('.//a:t',ns),'missing source notes')
            supernums={r.findtext('a:t',namespaces=ns) for r in s.findall('.//a:r',ns) if r.find('a:rPr',ns) is not None and r.find('a:rPr',ns).get('baseline')}
            foot=set()
            for sp in s.findall('.//p:sp',ns):
                if sp.find('p:nvSpPr/p:cNvPr',ns).get('name')=='Footnotes':
                    foot.update(re.findall(r'(?:^|     )(\d+)\. ',''.join(t.text or '' for t in sp.findall('.//a:t',ns))))
            check(foot==supernums,'superscript mismatch on page '+str(page))
            for c in charts:
                loc=links[target][c.get('{'+R+'}id')]; root=xml[loc]
                source=links[loc][root.find('c:externalData',ns).get('{'+R+'}id')]
                check(source not in books and loc not in used,'unexpected shared chart or workbook')
                used.add(loc); books.add(source)
                with zipfile.ZipFile(io.BytesIO(z.read(source))) as wb:
                    sh=E.fromstring(wb.read('xl/worksheets/sheet1.xml'))
                    cells={e.get('r'):(e.findtext('s:v',namespaces=ns) if e.find('s:v',ns) is not None else ''.join(e.itertext())) for e in sh.findall('.//s:c',ns)}
                for series in root.findall('.//c:ser',ns):
                    keys=['tx','cat','val']
                    if series.find('c:xVal',ns) is not None:
                        keys=['tx','xVal','yVal']
                        if series.find('c:bubbleSize',ns) is not None:keys.append('bubbleSize')
                    for key in keys:
                        ref=series.find('c:'+key,ns)[0]
                        addr=ref.find('c:f',ns).text.replace('$','')
                        m=re.fullmatch(r'Data!([A-Z])(\d+)(?::\1(\d+))?',addr)
                        check(m,'unexpected reference '+addr)
                        actual=[cells[m[1]+str(j)] for j in range(int(m[2]),int(m[3] or m[2])+1)]
                        pts=ref.findall('.//c:pt',ns)
                        check([int(e.get('idx')) for e in pts]==list(range(len(actual))) and actual==[e.find('c:v',ns).text for e in pts],loc+' cache mismatch '+key)
            print(f'Page {page}: {len(charts)} charts, {len(tbl)} tables, {len(txt)} text runs')
        check(len(books)==sum(k.endswith('.xlsx') for k in z.namelist()),'orphan workbook')
        print('PASS:',len(slides),'slides,',len(books),'independent workbook(s). Check visible formatting and evidence separately.')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python check.py output.pptx')
    inspect(sys.argv[1])
