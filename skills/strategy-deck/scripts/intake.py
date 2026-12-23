"""Read an explicit public URL or local document. No cookies or credentials."""
import argparse, csv, ipaddress, json, re, socket, shutil, subprocess, zipfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

def public(u):
    x=urlsplit(u)
    if x.scheme not in ('https','http') or not x.hostname or x.username is not None or x.port not in (None,80,443):
        raise ValueError('Only public HTTP(S) links without credentials.')
    for a in socket.getaddrinfo(x.hostname,x.port or 443):
        if not ipaddress.ip_address(a[4][0]).is_global: raise ValueError('Use host reader for private resources.')

class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,url):
        public(url)
        return super().redirect_request(req,fp,code,msg,headers,url)

class Article(HTMLParser):
    skip={'script','style','noscript','svg','nav','footer','form','aside','template','iframe'}
    breaks={'p','section','li','div','tr','article','figcaption','br','h1','h2','h3','h4','title','blockquote'}
    def __init__(self):
        super().__init__(); self.hidden=[]; self.lines=[]; self.buf=[]; self.meta={}
    def flush(self):
        t=' '.join(''.join(self.buf).split()); self.buf=[]
        if t: self.lines.append(t)
    def handle_starttag(self,k,attrs):
        if k in self.skip: self.hidden.append(k)
        if self.hidden:return
        a=dict(attrs)
        if k=='meta' and (a.get('property') or a.get('name')) in ('article:published_time','date','author','og:title'):
            self.meta[a.get('property') or a.get('name')]=a.get('content')
        if k in self.breaks:self.flush()
        if k in ('td','th'):self.buf.append(' | ')
    def handle_endtag(self,k):
        if self.hidden and self.hidden[-1]==k:self.hidden.pop()
        if not self.hidden and k in self.breaks:self.flush()
    def handle_data(self,t):
        if not self.hidden:self.buf.append(t)

def pdf(path,out):
    try:import pymupdf as pm
    except ImportError:
        if shutil.which('pdftotext'):
            return subprocess.check_output(['pdftotext','-layout',str(path.resolve()),'-']).decode().rstrip('\f').split('\f')
        from pypdf import PdfReader
        return [p.extract_text() or '' for p in PdfReader(path).pages]
    with pm.open(path) as doc:
        rows=[]
        for i,p in enumerate(doc,1):
            rows.append(p.get_text(sort=True))
            if p.get_images() or p.get_drawings() or len(rows[-1])<60:
                p.get_pixmap(matrix=pm.Matrix(1.4,1.4)).save(str(out/f'p{i}.png'))
        return rows

def read(src,out):
    out.mkdir(exist_ok=False,parents=True)
    record={'source':src,'warnings':[]}; unit='L'
    if src.startswith(('https://','http://')):
        public(src)
        with build_opener(Redirect()).open(Request(src,headers={'User-Agent':'StrategyDeck/1.0 (article reader)','Accept-Encoding':'identity'}),timeout=20) as r:
            raw=r.read(32*1024*1024+1)
            if len(raw)>32*1024*1024:raise ValueError('Over 32 MiB, use host reader')
            record['url']=r.geturl()
            if raw.startswith(b'%PDF'):ext='.pdf'
            elif raw.startswith(b'PK') and urlsplit(r.geturl()).path.lower().endswith('.docx'):ext='.docx'
            else:
                enc=r.headers.get_content_charset() or 'utf-8'
                if enc.lower() not in ('utf-8','utf8','gbk','gb2312','gb18030','big5','iso-8859-1','windows-1252'):enc='utf-8'
                raw=raw.decode(enc,errors='replace').encode()
                ext='.html' if r.headers.get_content_type()=='text/html' or b'<html' in raw[:2000].lower() else '.txt'
            f=out/('article'+ext); f.write_bytes(raw)
    else:
        f=Path(src); ext=f.suffix.lower(); record['source']=f.name
    if ext=='.pdf':
        unit='p.'; lines=pdf(f,out)
        record['warnings'].append('核对原页的图、单位与脚注。短文本页需视觉复核或 OCR。')
        record['scan_candidates']=[i for i,t in enumerate(lines,1) if len(t.strip())<45]
    elif ext=='.docx':
        with zipfile.ZipFile(f) as z:
            if sum(a.file_size for a in z.infolist())>250*1024**2:raise ValueError('Use host reader for large DOCX.')
            unit='block '; lines=[]; w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
            def txt(b):return ''.join(t.text or '' for t in b.iter(w+'t'))
            for b in ET.fromstring(z.read('word/document.xml')).find(w+'body'):
                if b.tag==w+'tbl':lines.append([[txt(c) for c in row.findall(w+'tc')] for row in b.findall(w+'tr')])
                elif b.tag==w+'p':lines.append(txt(b))
            for n in ['word/footnotes.xml','word/endnotes.xml']:
                if n in z.namelist():lines.extend(n+' '+txt(b) for b in ET.fromstring(z.read(n)) if txt(b))
            if any(n.startswith(('word/media/','word/charts/')) for n in z.namelist()):record['warnings'].append('另用宿主核对内嵌图像或图表。')
    elif ext in ('.html','.htm'):
        parser=Article(); parser.feed(f.read_text(encoding='utf-8-sig')); parser.flush()
        lines=parser.lines; record['metadata']=parser.meta
        record['warnings'].append('请核实正文完整性，排除导航、登录提示、推荐文章与广告。')
    elif ext in ('.csv','.tsv'):
        with f.open(encoding='utf-8-sig',newline='') as s:lines=list(csv.reader(s,delimiter=',' if ext=='.csv' else '\t'))
    elif ext in ('.txt','.md'):lines=f.read_text(encoding='utf-8-sig').splitlines()
    else:raise ValueError('Open this format in the host reader.')
    record['blocks']=[{'at':unit+str(i),'content':t} for i,t in enumerate(lines,1) if isinstance(t,list) or t.strip()]
    (out/'source.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    if not record['blocks']:raise ValueError('No readable text. Inspect original visually.')
    print(len(record['blocks']),'blocks',record['warnings'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('new_folder',type=Path);a=p.parse_args()
    try:read(a.source,a.new_folder)
    except (OSError,ImportError,ValueError,zipfile.BadZipFile,ET.ParseError,KeyError) as e:p.error(str(e)+' Use host reader or a fresh folder.')
