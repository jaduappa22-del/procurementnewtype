
import streamlit as st
import sqlite3, pandas as pd
from pathlib import Path
from datetime import date, datetime, timedelta

DB=Path(__file__).resolve().parent/'smart_buy.db'
st.set_page_config(page_title='SMART BUY | Procurement Intelligence',page_icon='◆',layout='wide')

st.markdown('''<style>
:root{--ink:#172338;--muted:#718096;--blue:#244a7c;--line:#e6ebf1;--bg:#f5f7fa}
.block-container{padding:1.6rem 2.2rem 2.4rem;max-width:1600px}
[data-testid="stSidebar"]{background:#101d30}
[data-testid="stSidebar"] *{color:#eef3fa!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:8px 4px;border-radius:8px}
[data-testid="stMetric"]{background:white;border:1px solid var(--line);padding:17px 20px;border-radius:14px;box-shadow:0 2px 8px rgba(24,42,66,.03)}
[data-testid="stMetricLabel"]{color:#62728a;font-size:13px}
[data-testid="stMetricValue"]{color:#172338;font-weight:650}
div[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:12px;overflow:hidden}
.stButton button{border-radius:9px;font-weight:600}
section[data-testid="stForm"]{border:1px solid var(--line);border-radius:14px;padding:18px;background:white}
.sb-header{padding:22px 24px;background:linear-gradient(120deg,#14263d,#294f78);border-radius:18px;color:#fff;margin-bottom:18px}
.sb-header h1{font-size:28px;margin:0;color:white}.sb-header p{color:#cbd8e7;margin:7px 0 0}
.sb-section{font-size:20px;font-weight:700;color:#172338;padding:4px 0 8px}
.sb-note{color:#718096;font-size:12px}
</style>''',unsafe_allow_html=True)

def db():
    c=sqlite3.connect(DB,check_same_thread=False); c.row_factory=sqlite3.Row; return c

def init():
    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY,name TEXT UNIQUE,contact TEXT,email TEXT,phone TEXT,category TEXT,notes TEXT,active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY,req_no TEXT UNIQUE,request_date TEXT,department TEXT,requester TEXT,item TEXT,spec TEXT,qty REAL,unit TEXT,desired_date TEXT,purpose TEXT,priority TEXT,status TEXT,estimated_price REAL DEFAULT 0,notes TEXT);
        CREATE TABLE IF NOT EXISTS quotes(id INTEGER PRIMARY KEY,request_id INTEGER,supplier_id INTEGER,quote_date TEXT,price REAL,delivery_days INTEGER,quote_note TEXT);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,po_no TEXT UNIQUE,request_id INTEGER,supplier_id INTEGER,order_date TEXT,delivery_date TEXT,item TEXT,spec TEXT,qty REAL,unit TEXT,unit_price REAL,amount REAL,status TEXT,delivery_status TEXT,email_status TEXT,notes TEXT);
        CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY,timestamp TEXT,user TEXT,action TEXT,details TEXT);
        ''')
        if c.execute('SELECT COUNT(*) FROM suppliers').fetchone()[0]==0:
            c.executemany('INSERT INTO suppliers(name,contact,email,phone,category,notes) VALUES(?,?,?,?,?,?)',[
            ('한빛산업','김정우','sales@hanbit.example','02-555-1000','필터','정기 거래처'),('세광케미칼','이수진','order@sekang.example','031-555-2000','화학품',''),('대명패키징','박민호','po@daemyung.example','032-555-3000','포장재',''),('유진테크','최은아','contact@yujin.example','041-555-4000','MRO','')])
        if c.execute('SELECT COUNT(*) FROM requests').fetchone()[0]==0:
            t=date.today(); rows=[
            ('PR-'+t.strftime('%Y%m')+'-0001',(t-timedelta(days=3)).isoformat(),'생산팀','홍길동','산업용 필터','F-500 / 500mm',20,'EA',(t+timedelta(days=10)).isoformat(),'라인 정기 교체','높음','견적중',52000,'정기 교체'),
            ('PR-'+t.strftime('%Y%m')+'-0002',(t-timedelta(days=2)).isoformat(),'품질팀','김민지','세정액','QC-12 / 20L',8,'통',(t+timedelta(days=7)).isoformat(),'시험실 사용','보통','접수',78000,''),
            ('PR-'+t.strftime('%Y%m')+'-0003',(t-timedelta(days=1)).isoformat(),'물류팀','박준호','포장박스','600x400 / 5겹',500,'EA',(t+timedelta(days=14)).isoformat(),'제품 포장','보통','검토중',1200,''),
            ('PR-'+t.strftime('%Y%m')+'-0004',t.isoformat(),'설비팀','이서연','안전장갑','NBR / L',100,'EA',(t+timedelta(days=5)).isoformat(),'설비 정비','긴급','요청완료',3500,'긴급 보충')]
            c.executemany('INSERT INTO requests(req_no,request_date,department,requester,item,spec,qty,unit,desired_date,purpose,priority,status,estimated_price,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',rows)
        if c.execute('SELECT COUNT(*) FROM orders').fetchone()[0]==0:
            t=date.today(); rows=[('PO-'+t.strftime('%Y%m')+'-0001',1,1,(t-timedelta(days=5)).isoformat(),(t-timedelta(days=1)).isoformat(),'활성탄 필터','AF-100',12,'EA',45000,540000,'발송완료','지연','발송완료','납기 확인 필요'),('PO-'+t.strftime('%Y%m')+'-0002',None,2,(t-timedelta(days=2)).isoformat(),(t+timedelta(days=4)).isoformat(),'세정액','QC-12 / 20L',5,'통',76000,380000,'승인완료','납기예정','발송완료','')]
            c.executemany('INSERT INTO orders(po_no,request_id,supplier_id,order_date,delivery_date,item,spec,qty,unit,unit_price,amount,status,delivery_status,email_status,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',rows)

def read(table):
    with db() as c:return pd.read_sql_query('SELECT * FROM '+table,c)
def log(action,details):
    with db() as c:c.execute('INSERT INTO logs(timestamp,user,action,details) VALUES(?,?,?,?)',(datetime.now().isoformat(timespec='seconds'),'Workspace User',action,str(details)))
def fmt(x):return f'₩{int(x or 0):,}'
def make_id(prefix,table,col):
    with db() as c:n=c.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]+1
    return f'{prefix}-{date.today():%Y%m}-{n:04d}'
init()

st.sidebar.markdown('<div style="padding:8px 5px 18px"><div style="font-size:13px;color:#9fb2c9;letter-spacing:2px">PROCUREMENT INTELLIGENCE</div><div style="font-size:25px;font-weight:800;color:white">◆ SMART BUY</div><div style="color:#9fb2c9;font-size:12px">Purchasing Workspace · 3.0</div></div>',unsafe_allow_html=True)
page=st.sidebar.radio('MENU',['Overview','구매요청','견적 비교','발주 관리','납기·입고','공급사 관리','구매 분석','시스템 이력'],label_visibility='collapsed')
st.sidebar.divider(); st.sidebar.caption('LOCAL DEMO · 데이터는 PC 로컬 DB에 저장')

rq=read('requests'); po=read('orders'); su=read('suppliers')

if page=='Overview':
    st.markdown(f'<div class="sb-header"><h1>구매 운영 인텔리전스</h1><p>Purchasing overview · {date.today():%Y-%m-%d} · 요청부터 납기까지 한 화면에서 관리</p></div>',unsafe_allow_html=True)
    pending=rq.status.isin(['요청완료','접수','검토중','견적중','승인대기']).sum() if len(rq) else 0
    delay=po.delivery_status.eq('지연').sum() if len(po) else 0
    a,b,c,d=st.columns(4); a.metric('진행 중 요청',int(pending)); b.metric('발주 건수',len(po)); c.metric('발주 누계',fmt(po.amount.sum() if len(po) else 0)); d.metric('납기 경고',int(delay),delta='조치 필요' if delay else '정상',delta_color='inverse')
    st.divider(); l,r=st.columns([1.35,1])
    with l:
        st.markdown('<div class="sb-section">구매 요청 파이프라인</div>',unsafe_allow_html=True)
        if len(rq):
            v=rq.sort_values('id',ascending=False)[['req_no','request_date','department','item','qty','unit','desired_date','priority','status']]
            st.dataframe(v,hide_index=True,use_container_width=True)
        else:st.info('요청 데이터가 없습니다.')
    with r:
        st.markdown('<div class="sb-section">요청 상태 분포</div>',unsafe_allow_html=True)
        if len(rq):st.bar_chart(rq.status.value_counts())
        st.markdown('<div class="sb-section">납기 집중 관리</div>',unsafe_allow_html=True)
        if len(po):
            critical=po[po.delivery_status.isin(['지연','납기예정','부분입고'])]
            st.dataframe(critical[['po_no','item','delivery_date','delivery_status']],hide_index=True,use_container_width=True)
        else:st.info('발주 데이터가 없습니다.')
    st.caption('본 시스템은 현재 데모이며 실제 승인권한·이메일·ERP 연결은 포함하지 않습니다.')

elif page=='구매요청':
    st.markdown('<div class="sb-header"><h1>구매 요청 관리</h1><p>요청 등록 · 검토 · 진행 상태 관리</p></div>',unsafe_allow_html=True)
    with st.expander('＋ 신규 요청 등록',expanded=False):
        with st.form('req_form'):
            x,y,z=st.columns(3); dept=x.text_input('요청 부서*'); requester=y.text_input('요청자*'); item=z.text_input('품목명*')
            x,y,z=st.columns(3); spec=x.text_input('규격'); qty=y.number_input('수량',min_value=.01,value=1.); unit=z.text_input('단위',value='EA')
            x,y,z=st.columns(3); target=x.date_input('희망 납기',date.today()+timedelta(days=7)); purpose=y.text_input('사용 목적'); priority=z.selectbox('우선순위',['보통','높음','긴급'])
            est=st.number_input('예상 단가',min_value=0.); notes=st.text_area('비고'); submit=st.form_submit_button('요청 등록',type='primary')
        if submit:
            if not dept.strip() or not requester.strip() or not item.strip():st.error('부서, 요청자, 품목은 필수입니다.')
            else:
                no=make_id('PR','requests','req_no')
                with db() as c:c.execute('INSERT INTO requests(req_no,request_date,department,requester,item,spec,qty,unit,desired_date,purpose,priority,status,estimated_price,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(no,date.today().isoformat(),dept,requester,item,spec,qty,unit,target.isoformat(),purpose,priority,'요청완료',est,notes))
                log('요청 등록',no);st.success('등록 완료: '+no);st.rerun()
    df=read('requests'); x,y,z=st.columns(3); status=x.selectbox('상태',['전체']+sorted(df.status.unique().tolist())); q=y.text_input('검색'); pri=z.selectbox('우선순위',['전체']+sorted(df.priority.unique().tolist()))
    view=df.copy(); view=view if status=='전체' else view[view.status==status]; view=view if pri=='전체' else view[view.priority==pri]; view=view if not q else view[view.astype(str).apply(lambda row:q.lower() in ' '.join(row).lower(),axis=1)]
    st.dataframe(view,hide_index=True,use_container_width=True); st.download_button('CSV 다운로드',view.to_csv(index=False).encode('utf-8-sig'),'requests.csv')
    if len(df):
        st.markdown('#### 상태 변경'); chosen=st.selectbox('요청번호',df.req_no.tolist()); row=df[df.req_no==chosen].iloc[0]; states=['요청완료','접수','검토중','견적중','승인대기','승인완료','반려','발주완료','취소']; new=st.selectbox('변경 상태',states,index=states.index(row.status) if row.status in states else 0); memo=st.text_input('변경 사유/메모')
        if st.button('상태 업데이트'):
            with db() as c:c.execute('UPDATE requests SET status=? WHERE req_no=?',(new,chosen))
            log('요청 상태 변경',f'{chosen}: {row.status}→{new} {memo}');st.success('저장했습니다.');st.rerun()

elif page=='견적 비교':
    st.markdown('<div class="sb-header"><h1>견적 비교 분석</h1><p>공급사별 단가와 납기를 비교해 의사결정을 지원합니다.</p></div>',unsafe_allow_html=True)
    rq=read('requests');su=read('suppliers');qt=read('quotes')
    if len(rq):
        with st.form('quote_form'):
            reqno=st.selectbox('구매 요청',rq.req_no.tolist()); rr=rq[rq.req_no==reqno].iloc[0]; supplier=st.selectbox('공급사',su[su.active==1].name.tolist()); price=st.number_input('견적 단가',min_value=0.); days=st.number_input('납기 소요일',min_value=0,value=7); note=st.text_input('견적 메모'); submit=st.form_submit_button('견적 저장')
        if submit:
            sid=int(su[su.name==supplier].iloc[0].id)
            with db() as c:c.execute('INSERT INTO quotes(request_id,supplier_id,quote_date,price,delivery_days,quote_note) VALUES(?,?,?,?,?,?)',(int(rr.id),sid,date.today().isoformat(),price,days,note))
            log('견적 등록',reqno+' / '+supplier);st.success('견적 저장 완료');st.rerun()
    if len(qt):
        qt=qt.merge(rq[['id','req_no','item','qty']],left_on='request_id',right_on='id').merge(su[['id','name']],left_on='supplier_id',right_on='id'); select=st.selectbox('비교 요청',qt.req_no.unique()); comp=qt[qt.req_no==select].copy(); comp['총액']=comp.price*comp.qty; comp=comp.sort_values(['price','delivery_days']); st.dataframe(comp[['name','item','price','delivery_days','총액','quote_date','quote_note']],hide_index=True,use_container_width=True)
        if len(comp):st.info(f'현재 최저 견적: {comp.iloc[0]["name"]} · {fmt(comp.iloc[0]["price"])} / 단가 기준. 품질·조건 확인 필요.')
    else:st.info('견적 데이터를 등록하면 비교표가 표시됩니다.')

elif page=='발주 관리':
    st.markdown('<div class="sb-header"><h1>발주 관리</h1><p>발주 생성 · 승인 상태 · 발주서 미리보기</p></div>',unsafe_allow_html=True)
    rq=read('requests');su=read('suppliers')
    with st.expander('＋ 발주 등록'):
        with st.form('po_form'):
            reqno=st.selectbox('연결 요청',['직접 발주']+rq.req_no.tolist()); supplier=st.selectbox('공급사',su[su.active==1].name.tolist()); item=st.text_input('품목*'); spec=st.text_input('규격'); x,y,z=st.columns(3); qty=x.number_input('수량',min_value=.01,value=1.);unit=y.text_input('단위',value='EA');price=z.number_input('단가',min_value=0.);delivery=st.date_input('납기',date.today()+timedelta(days=7));notes=st.text_area('비고'); submit=st.form_submit_button('발주 생성',type='primary')
        if submit:
            if not item.strip():st.error('품목명을 입력하세요.')
            else:
                sid=int(su[su.name==supplier].iloc[0].id);rid=int(rq[rq.req_no==reqno].iloc[0].id) if reqno!='직접 발주' else None;no=make_id('PO','orders','po_no')
                with db() as c:c.execute('INSERT INTO orders(po_no,request_id,supplier_id,order_date,delivery_date,item,spec,qty,unit,unit_price,amount,status,delivery_status,email_status,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(no,rid,sid,date.today().isoformat(),delivery.isoformat(),item,spec,qty,unit,price,qty*price,'작성중','납기예정','미발송',notes))
                log('발주 생성',no);st.success(no+' 생성 완료');st.rerun()
    po=read('orders')
    if len(po):
        po=po.merge(su[['id','name','email']],left_on='supplier_id',right_on='id'); st.dataframe(po[['po_no','order_date','name','item','qty','unit','unit_price','amount','delivery_date','status','delivery_status','email_status']],hide_index=True,use_container_width=True)
        selected=st.selectbox('관리할 발주',po.po_no.tolist()); row=po[po.po_no==selected].iloc[0]; st.markdown(f'**{selected}** · {row.item} · {fmt(row.amount)}')
        x,y,z=st.columns(3)
        if x.button('승인 처리',disabled=row.status in ['승인완료','발송완료','입고완료']):
            with db() as c:c.execute("UPDATE orders SET status='승인완료' WHERE po_no=?",(selected,))
            log('발주 승인',selected);st.rerun()
        if y.button('발송 시뮬레이션',disabled=row.status not in ['승인완료','발송완료']):
            with db() as c:c.execute("UPDATE orders SET status='발송완료',email_status='발송완료' WHERE po_no=?",(selected,))
            log('메일 발송 시뮬레이션',selected+' / '+str(row.email));st.warning('시뮬레이션 완료. 실제 이메일은 전송되지 않았습니다.');st.rerun()
        if z.button('입고 완료',disabled=row.delivery_status=='입고완료'):
            with db() as c:c.execute("UPDATE orders SET delivery_status='입고완료',status='입고완료' WHERE po_no=?",(selected,))
            log('입고 완료',selected);st.rerun()
        st.markdown('#### 발주서'); html=f'''<html><meta charset="utf-8"><body style="font-family:Arial;padding:30px"><h1 style="text-align:center">PURCHASE ORDER</h1><hr><p>PO: {selected} | Date: {row.order_date}</p><p>Supplier: {row['name']} | Email: {row.email}</p><p>Delivery: {row.delivery_date}</p><table border="1" cellpadding="8" cellspacing="0" width="100%"><tr><th>Item</th><th>Spec</th><th>Qty</th><th>Unit</th><th>Price</th><th>Amount</th></tr><tr><td>{row.item}</td><td>{row.spec}</td><td>{row.qty}</td><td>{row.unit}</td><td>{fmt(row.unit_price)}</td><td>{fmt(row.amount)}</td></tr></table><h3>Total: {fmt(row.amount)}</h3><p>{row.notes or ''}</p></body></html>''';st.download_button('발주서 HTML 다운로드 (인쇄→PDF)',html,selected+'.html','text/html')
    else:st.info('발주 데이터를 생성하세요.')

elif page=='납기·입고':
    st.markdown('<div class="sb-header"><h1>납기 · 입고 트래킹</h1><p>납기 지연과 입고 상태를 집중 관리합니다.</p></div>',unsafe_allow_html=True)
    po=read('orders');su=read('suppliers')
    if len(po):
        po=po.merge(su[['id','name']],left_on='supplier_id',right_on='id');f=st.selectbox('납기 상태 필터',['전체']+po.delivery_status.unique().tolist());view=po if f=='전체' else po[po.delivery_status==f];st.dataframe(view[['po_no','name','item','qty','delivery_date','delivery_status','email_status','notes']],hide_index=True,use_container_width=True)
        chosen=st.selectbox('상태 수정 발주',po.po_no.tolist());r=po[po.po_no==chosen].iloc[0];opts=['납기예정','지연','부분입고','입고완료'];status=st.selectbox('납기 상태',opts,index=opts.index(r.delivery_status) if r.delivery_status in opts else 0)
        if st.button('납기 상태 저장'):
            with db() as c:c.execute('UPDATE orders SET delivery_status=? WHERE po_no=?',(status,chosen))
            log('납기 상태 변경',chosen+'→'+status);st.rerun()
        st.download_button('CSV 내보내기',view.to_csv(index=False).encode('utf-8-sig'),'delivery.csv')
    else:st.info('발주 데이터가 없습니다.')

elif page=='공급사 관리':
    st.markdown('<div class="sb-header"><h1>공급사 관리</h1><p>공급사 정보와 거래 활성 상태를 관리합니다.</p></div>',unsafe_allow_html=True)
    with st.expander('＋ 신규 공급사 등록'):
        with st.form('supplier_form'):
            x,y,z=st.columns(3);name=x.text_input('업체명*');contact=y.text_input('담당자');email=z.text_input('이메일');x,y,z=st.columns(3);phone=x.text_input('전화');category=y.text_input('분류');notes=z.text_input('비고');submit=st.form_submit_button('공급사 등록')
        if submit:
            if not name.strip():st.error('업체명을 입력하세요.')
            else:
                try:
                    with db() as c:c.execute('INSERT INTO suppliers(name,contact,email,phone,category,notes) VALUES(?,?,?,?,?,?)',(name,contact,email,phone,category,notes))
                    log('공급사 등록',name);st.success('등록 완료');st.rerun()
                except sqlite3.IntegrityError:st.error('이미 등록된 업체명입니다.')
    df=read('suppliers');st.dataframe(df,hide_index=True,use_container_width=True);st.download_button('CSV 다운로드',df.to_csv(index=False).encode('utf-8-sig'),'suppliers.csv')
    if len(df):
        name=st.selectbox('활성 상태 변경',df.name.tolist());r=df[df.name==name].iloc[0];active=st.toggle('활성 거래처',bool(r.active))
        if st.button('상태 저장'):
            with db() as c:c.execute('UPDATE suppliers SET active=? WHERE id=?',(int(active),int(r.id)))
            log('공급사 상태',name);st.rerun()

elif page=='구매 분석':
    st.markdown('<div class="sb-header"><h1>구매 분석</h1><p>발주 데이터를 기반으로 지출 흐름과 공급사 집중도를 확인합니다.</p></div>',unsafe_allow_html=True)
    po=read('orders');rq=read('requests');su=read('suppliers')
    if len(po):
        po['month']=po.order_date.str[:7];po=po.merge(su[['id','name']],left_on='supplier_id',right_on='id');x,y=st.columns(2)
        with x:st.markdown('#### 월별 발주 금액');st.bar_chart(po.groupby('month').amount.sum())
        with y:st.markdown('#### 공급사별 금액');st.bar_chart(po.groupby('name').amount.sum().sort_values(ascending=False))
        st.dataframe(po[['po_no','month','name','item','qty','unit_price','amount','delivery_date','status']],hide_index=True,use_container_width=True);st.download_button('분석 CSV 다운로드',po.to_csv(index=False).encode('utf-8-sig'),'analysis.csv')
    else:st.info('발주 데이터가 없습니다.')
    if len(rq):st.markdown('#### 요청 상태 분포');st.bar_chart(rq.status.value_counts())

else:
    st.markdown('<div class="sb-header"><h1>시스템 활동 로그</h1><p>등록 · 상태변경 · 발주 등 사용자 작업 이력을 기록합니다.</p></div>',unsafe_allow_html=True)
    df=read('logs');st.dataframe(df.sort_values('id',ascending=False),hide_index=True) if len(df) else st.info('기록이 아직 없습니다.')
    if len(df):st.download_button('로그 CSV 다운로드',df.to_csv(index=False).encode('utf-8-sig'),'logs.csv')
