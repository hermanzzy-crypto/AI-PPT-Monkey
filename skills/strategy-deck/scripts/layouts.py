"""Editorial layouts. Coordinates are in slide points."""
from charts import check
from advanced import numeric,label
from copy import deepcopy
BLUE='2251FF';NAVY='061F79';BLACK='101010'
SPECIAL={'agenda','summary','quadrant','scenario','roadmap','ranking','qualitative','gantt'}
def tint(d,i,j,v):
    if not i:return None
    if '_colors' in d and (i,j) in d['_colors']:return d['_colors'][i,j]
    if d['type']!='heatmap':return None
    rules=d['rules'];check(rules,'need explicit heatmap rules')
    palette={'high':('061F79','FFFFFF'),'mid':('AFDFFC','061F79'),'low':('EBF3FA','193958'),'risk':('FDE6DF','992D25'),'good':('CCF4EF','046352'),'neutral':('EBEBEB','333333')}
    for rule in rules:
        cols=rule['columns']
        check(cols and all(type(c)==int and 0<=c<len(d['columns']) for c in cols),'invalid heatmap columns')
        if j not in cols:continue
        if 'map' in rule:
            key=rule['map'].get(str(v))
            check(key in palette,'unknown category or fill')
        else:
            if v in rule.get('missing',[]):return palette['neutral']
            limits=rule['breaks']; shades=rule['colors']
            check(all(numeric(q)==q for q in limits) and sorted(set(limits))==limits and len(shades)==len(limits)+1,'invalid heatmap thresholds')
            check(all(z in palette for z in shades),'unknown fill')
            key=shades[sum(numeric(v)>=k for k in limits)]
        return palette[key]
def prepare(s,en):
    d=deepcopy(s);m=s['layout']
    if m=='cover':d['layout']='hero'
    if m=='gantt':
        check(len(s['plots'])==1 and s['plots'][0]['type']=='gantt','gantt needs a schedule')
        d['layout']='rail' if 'readouts' in d else 'exhibit'
    if m in ('ranking','qualitative'):
        check(len(d['plots'])==1,'one table required');t=d['plots'][0]
        if m=='qualitative':
            check(t['type']=='heatmap' and all('map' in r for r in t['rules']),'qualitative needs categorical rules')
            d['layout']='rail' if 'readouts' in d else 'matrix'
        else:
            check(t['type']=='table' and 'emphasis' not in t,'ranking needs raw table and no manual emphasis')
            key=s['sortBy'];check(type(key)==int and 0<=key<len(t['columns']),'bad ranking column')
            rows=sorted(t['rows'],key=lambda row:numeric(row[key]),reverse=not s.get('ascending'))
            t['columns'].insert(0,'Rank' if en else '排名')
            t['widths']=[.55]+t.get('widths',[1]*(len(t['columns'])-1))
            t['right']=[i+1 for i in t.get('right',[key])]
            t['rows']=[]
            for i,r in enumerate(rows,1):
                if i==1 or r[key]!=rows[i-2][key]:rank=i
                if rank<=s.get('top',3):t.setdefault('emphasis',[]).append(i)
                t['rows'].append([str(rank)]+r)
            d['layout']='matrix'
    if m=='scenario':
        tt=d['assumptions']
        check(len(d['plots'])==1 and len(d['plots'][0]['series']) in (2,3,4),'2–4 scenarios')
        check(tt['type']=='table' and [r[0] for r in tt['rows']]==[g['name'] for g in d['plots'][0]['series']],'match assumptions to series order')
        d['plots'].append(tt); d['layout']='grid'
    return d

def special(pg,s,en):
    m=s['layout'];text=pg.text
    if m in ('agenda','summary'):
        items=s['items'];n=len(items)
        check(2<=n<=6 if m=='agenda' else n==3,'agenda 2–6 or summary exactly three')
        rh=360/n
        for i,item in enumerate(items):
            y=119+rh*i
            text('Row rule '+str(i+1),'',(44,y,872,.65),1,bg='9AAFC4')
            if m=='agenda':
                text('Order '+str(i+1),f'{i+1:02}',(44,y+3,85,rh-6),29,True,BLUE,True,'ctr')
                text('Topic '+str(i+1),label(item['topic']),(145,y+3,223,rh-6),18,True,NAVY,anchor='ctr')
                text('Decision '+str(i+1),label(item['question']),(375,y+3,464,rh-6),15,anchor='ctr')
                text('Destination '+str(i+1),('p. ' if en else '第 ')+str(item['page'])+('' if en else ' 页'),(841,y+3,75,rh-6),13,align='r',anchor='ctr')
            else:
                text('Metric '+str(i+1),label(item['value']),(44,y+4,220,rh-8),38,True,BLUE,True,'ctr',minimum=21)
                text('Takeaway '+str(i+1),label(item['claim']),(282,y+18,634,45),19,True,BLACK,minimum=15)
                text('Meaning '+str(i+1),label(item['why']),(282,y+65,634,48),14,minimum=11)
        return True
    if m=='roadmap':
        periods=s['periods'];check(3<=len(periods)<=5,'3–5 phases')
        n=len(periods); w=710/n
        for j,v in enumerate(periods):
            text('Phase '+str(j+1),label(v),(207+j*w,117,w-8,39),16,True,NAVY,anchor='ctr')
            text('Phase rule '+str(j+1),'',(207+j*w,158,w-7,3),1,bg=['061F79','1642C8','2251FF','00A9F4','14B8AB'][j])
        check(len(s['gates'])==n and 2<=len(s['lanes'])<=6,'invalid roadmap')
        t=dict(type='table',columns=['Workstream' if en else '工作项']+['']*n,rows=s['lanes']+[['Decision' if en else '决策条件']+s['gates']],widths=[162]+[w]*n,emphasis=[len(s['lanes'])+1],_header=False)
        pg.tableframe('Roadmap',(44,166,872,315),t)
        return True
    if m=='quadrant':
        quads=s['quadrants'];check(len(quads)==4,'quadrants ordered TL,TR,BL,BR')
        xt=label(s['xLabel']);yt=label(s['yLabel'])
        xlo,xhi=s['xLevels'];ylo,yhi=s['yLevels']
        text('Y dimension',yt,(44,125,102,80),15,True,NAVY)
        text('Y high',label(yhi),(44,207,100,40),13,True,align='r')
        text('Y low',label(ylo),(44,359,100,40),13,True,align='r')
        for i,(head,body) in enumerate(quads):
            a=163+(i%2)*378;b=118+(i//2)*148
            bg=['EDF3F8','D2EEFA','F4F4F4','E3F7F5'][i]
            text('Quadrant '+str(i+1),'',(a,b,375,145),1,bg=bg)
            text('Class '+str(i+1),label(head),(a+19,b+19,340,39),20,True,NAVY)
            text('Criteria '+str(i+1),label(body),(a+19,b+63,337,76),14)
        text('X low',label(xlo),(163,425,280,36),13,True)
        text('X high',label(xhi),(640,425,272,36),13,True,align='r')
        text('X dimension',xt,(367,451,340,35),15,True,NAVY,align='ctr')
        return True
    return False
