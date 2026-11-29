import streamlit as st
import sqlite3, pandas as pd
from datetime import date, datetime, timedelta
from pathlib import Path

DB=Path(__file__).resolve().parent/'smart_buy.db'

st.set_page_config(page_title='SMART BUY | Procurement',page_icon='🧭',layout='wide')

st.markdown('''<style>
.block-container{padding-top:1.25rem;padding-bottom:2rem;max-width:1500px}
[data-testid="stMetric"]{background:rgba(128,128,128,.08);padding:14px;border-radius:12px;border:1px solid rgba(128,128,128,.15)}
.sb-card{padding:14px 18px;border:1px solid rgba(128,128,128,.2);border-radius:14px;background:rgba(128,128,128,.045)}
</style>''',unsafe_allow_html=True)

def connect():
    c=sqlite3.connect(DB,check_same_thread=False)
    c.row_factory=sqlite3.Row
    return c

def init_db():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS suppliers(
            id INTEGER PRIMARY KEY,name TEXT NOT NULL,contact TEXT,email TEXT,
            phone TEXT,category TEXT,notes TEXT,active INTEGER DEFAULT 1);

        CREATE TABLE IF NOT EXISTS requests(
            id INTEGER PRIMARY KEY,req_no TEXT UNIQUE,request_date TEXT,
            department TEXT,requester TEXT,item TEXT,spec TEXT,qty REAL,
            unit TEXT,desired_date TEXT,purpose TEXT,priority TEXT,status TEXT,
            supplier_id INTEGER,estimated_price REAL,notes TEXT);

        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY,po_no TEXT UNIQUE,request_id INTEGER,
            supplier_id INTEGER,order_date TEXT,delivery_date TEXT,item TEXT,
            spec TEXT,qty REAL,unit TEXT,unit_price REAL,amount REAL,status TEXT,
            delivery_status TEXT,email_status TEXT,notes TEXT);

        CREATE TABLE IF NOT EXISTS quotes(
            id INTEGER PRIMARY KEY,request_id INTEGER,supplier_id INTEGER,
            quote_date TEXT,price REAL,delivery_days INTEGER,quote_note TEXT);

        CREATE TABLE IF NOT EXISTS logs(
            id INTEGER PRIMARY KEY,timestamp TEXT,user TEXT,action TEXT,details TEXT);
        ''')

        if c.execute('SELECT COUNT(*) FROM suppliers').fetchone()[0]==0:
            c.executemany(
                'INSERT INTO suppliers(name,contact,email,phone,category,notes) VALUES(?,?,?,?,?,?)',
                [
                    ('한빛산업','김정우','sales@hanbit.example','02-555-1000','필터','정기 거래처'),
                    ('세광케미칼','이수진','order@sekang.example','031-555-2000','화학품',''),
                    ('대명패키징','박민호','po@daemyung.example','032-555-3000','포장재',''),
                    ('유진테크','최은아','contact@yujin.example','041-555-4000','MRO','')
                ])

        if c.execute('SELECT COUNT(*) FROM requests').fetchone()[0]==0:
            t=date.today()
            data=[
                ('PR-202611-0001',(t-timedelta(days=3)).isoformat(),'생산팀','홍길동','산업용 필터','F-500 / 500mm',20,'EA',(t+timedelta(days=10)).isoformat(),'라인 정기 교체','높음','견적중',1,52000,'정기 교체'),
                ('PR-202611-0002',(t-timedelta(days=2)).isoformat(),'품질팀','김민지','세정액','QC-12 / 20L',8,'통',(t+timedelta(days=7)).isoformat(),'시험실 사용','보통','접수',2,78000,''),
                ('PR-202611-0003',(t-timedelta(days=1)).isoformat(),'물류팀','박준호','포장박스','600x400 / 5겹',500,'EA',(t+timedelta(days=14)).isoformat(),'제품 포장','보통','검토중',3,1200,''),
                ('PR-202611-0004',t.isoformat(),'설비팀','이서연','안전장갑','NBR / L',100,'EA',(t+timedelta(days=5)).isoformat(),'설비 정비','긴급','요청완료',4,3500,'긴급 보충')
            ]
            c.executemany(
                'INSERT INTO requests(req_no,request_date,department,requester,item,spec,qty,unit,desired_date,purpose,priority,status,supplier_id,estimated_price,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                data)

        if c.execute('SELECT COUNT(*) FROM orders').fetchone()[0]==0:
            t=date.today()
            data=[
                ('PO-202611-0001',1,1,(t-timedelta(days=5)).isoformat(),(t-timedelta(days=1)).isoformat(),'활성탄 필터','AF-100',12,'EA',45000,540000,'발송완료','지연','발송완료','납기 확인 필요'),
                ('PO-202611-0002',None,2,(t-timedelta(days=2)).isoformat(),(t+timedelta(days=4)).isoformat(),'세정액','QC-12 / 20L',5,'통',76000,380000,'승인완료','납기예정','발송완료','')
            ]
            c.executemany(
                'INSERT INTO orders(po_no,request_id,supplier_id,order_date,delivery_date,item,spec,qty,unit,unit_price,amount,status,delivery_status,email_status,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                data)

def read(t):
    with connect() as c:
        return pd.read_sql_query(f'SELECT * FROM {t}',c)

def log(action,details):
    with connect() as c:
        c.execute(
            'INSERT INTO logs(timestamp,user,action,details) VALUES(?,?,?,?)',
            (datetime.now().isoformat(timespec='seconds'),'Demo User',action,details))

def money(v):
    return f'₩{int(v or 0):,}'

def next_id(prefix,table):
    with connect() as c:
        n=c.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]+1
    return f'{prefix}-{date.today():%Y%m}-{n:04d}'

init_db()
rq=read('requests')
po=read('orders')
sup=read('suppliers')

st.sidebar.markdown('# 🧭 SMART BUY')
st.sidebar.caption('Procurement Workspace · Demo 2.0')

page=st.sidebar.radio(
    'WORKSPACE',
    ['대시보드','구매요청','견적 비교','발주 관리','납기 관리','거래처','구매 분석','시스템 이력'],
    label_visibility='collapsed')

st.sidebar.divider()
st.sidebar.caption('DEMO MODE')
st.sidebar.info('샘플 데이터 기반 프로토타입입니다. 실제 이메일·ERP·사내 인증은 연결되어 있지 않습니다.')

if page=='대시보드':

    st.title('구매 업무 대시보드')
    st.caption(f'구매 업무 현황 · {date.today().isoformat()}')

    rq=read('requests')
    po=read('orders')

    pending=rq.status.isin(['요청완료','접수','검토중','견적중','승인대기']).sum() if len(rq) else 0
    delay=po.delivery_status.eq('지연').sum() if len(po) else 0
    amount=po.amount.sum() if len(po) else 0

    a,b,c,d=st.columns(4)
    a.metric('구매요청 진행',int(pending))
    b.metric('발주 건수',len(po))
    c.metric('발주 금액',money(amount))
    d.metric('납기 지연',int(delay),delta='확인 필요' if delay else '정상',delta_color='inverse')

    st.divider()
    left,right=st.columns([1.4,1])

    with left:
        st.subheader('최근 구매요청')
        st.dataframe(
            rq.sort_values('id',ascending=False).head(8)[
                ['req_no','request_date','department','item','qty','unit','desired_date','priority','status']],
            hide_index=True,use_container_width=True) if len(rq) else st.info('요청 데이터 없음')

    with right:
        st.subheader('발주 상태')
        st.bar_chart(po.status.value_counts()) if len(po) else st.info('발주 데이터 없음')

    st.subheader('납기 확인 필요')
    over=po[po.delivery_status.isin(['지연','납기예정'])] if len(po) else po
    st.dataframe(
        over[['po_no','item','supplier_id','delivery_date','delivery_status','email_status']],
        hide_index=True,use_container_width=True) if len(over) else st.success('확인할 납기 항목이 없습니다.')

elif page=='구매요청':

    st.title('구매요청 관리')
    st.caption('요청 등록 · 상태 추적 · 구매팀 접수')

    with st.expander('＋ 신규 구매요청 등록'):

        with st.form('new_request'):

            a,b,c=st.columns(3)
            dept=a.text_input('요청부서')
            requester=b.text_input('요청자')
            item=c.text_input('품목명')

            a,b,c=st.columns(3)
            spec=a.text_input('규격')
            qty=b.number_input('수량',min_value=.01,value=1.)
            unit=c.text_input('단위',value='EA')

            a,b,c=st.columns(3)
            desired=a.date_input('희망납기',value=date.today()+timedelta(days=7))
            purpose=b.text_input('사용 목적')
            priority=c.selectbox('우선순위',['보통','높음','긴급'])

            notes=st.text_area('비고')
            submit=st.form_submit_button('구매요청 등록',type='primary')

        if submit:
            if not dept.strip() or not requester.strip() or not item.strip():
                st.error('부서, 요청자, 품목 필수')
            else:
                num=next_id('PR','requests')
                with connect() as con:
                    con.execute(
                        'INSERT INTO requests(req_no,request_date,department,requester,item,spec,qty,unit,desired_date,purpose,priority,status,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (num,date.today().isoformat(),dept,requester,item,spec,qty,unit,desired.isoformat(),purpose,priority,'요청완료',notes))
                log('구매요청 등록',num)
                st.success(num+' 등록 완료')
                st.rerun()

    df=read('requests')

    if len(df):

        a,b,c=st.columns(3)
        sf=a.selectbox('상태 필터',['전체']+sorted(df.status.unique()))
        search=b.text_input('검색 (품목/요청번호/부서)')
        pf=c.selectbox('우선순위',['전체']+sorted(df.priority.unique()))

        view=df.copy()
        view=view if sf=='전체' else view[view.status==sf]
        view=view if pf=='전체' else view[view.priority==pf]
        view=view if not search else view[view.apply(lambda r:search.lower() in str([r.req_no,r.item,r.department]).lower(),axis=1)]

        st.dataframe(
            view[['req_no','request_date','department','requester','item','spec','qty','unit','desired_date','priority','status']],
            hide_index=True,use_container_width=True)

        st.download_button(
            '⬇ CSV 내보내기',
            view.to_csv(index=False).encode('utf-8-sig'),
            'purchase_requests.csv','text/csv')

        st.subheader('요청 상태 변경')
        chosen=st.selectbox('요청 선택',df.req_no.tolist())
        row=df[df.req_no==chosen].iloc[0]

        statuses=['요청완료','접수','검토중','견적중','승인대기','승인완료','반려','발주완료','취소']
        a,b=st.columns([1,2])
        new=a.selectbox('변경 상태',statuses,index=statuses.index(row.status) if row.status in statuses else 0)
        memo=b.text_input('변경 메모')

        if st.button('상태 저장'):
            with connect() as con:
                con.execute('UPDATE requests SET status=? WHERE req_no=?',(new,chosen))
            log('요청 상태 변경',f'{chosen}: {row.status} → {new} / {memo}')
            st.success('저장')
            st.rerun()

    else:
        st.info('요청을 등록하세요.')

elif page=='견적 비교':

    st.title('견적 비교')
    st.caption('요청 건별 공급사 견적을 등록하고 가격·납기를 비교합니다.')

    rq=read('requests')
    sup=read('suppliers')
    q=read('quotes')

    if len(rq):

        with st.form('quote_add'):

            reqno=st.selectbox('구매요청',rq.req_no.tolist())
            reqrow=rq[rq.req_no==reqno].iloc[0]
            supplier=st.selectbox('거래처',sup[sup.active==1].name.tolist())
            price=st.number_input('견적 단가',min_value=0.)
            days=st.number_input('납기 소요일',min_value=0,value=7)
            note=st.text_input('견적 메모')
            submit=st.form_submit_button('견적 등록')

        if submit:
            sid=int(sup[sup.name==supplier].iloc[0].id)
            with connect() as con:
                con.execute(
                    'INSERT INTO quotes(request_id,supplier_id,quote_date,price,delivery_days,quote_note) VALUES(?,?,?,?,?,?)',
                    (int(reqrow.id),sid,date.today().isoformat(),price,days,note))
            log('견적 등록',reqno+' / '+supplier)
            st.success('견적 등록')
            st.rerun()

    if len(q):

        q=q.merge(rq[['id','req_no','item','qty']],left_on='request_id',right_on='id')
        q=q.merge(sup[['id','name']],left_on='supplier_id',right_on='id')

        reqf=st.selectbox('비교할 요청',q.req_no.unique())
        comp=q[q.req_no==reqf].copy()
        comp['총액']=comp.price*comp.qty
        comp=comp.sort_values(['price','delivery_days'])

        st.dataframe(
            comp[['name','price','delivery_days','총액','quote_date','quote_note']],
            hide_index=True,use_container_width=True)

        st.caption(f'최저 단가: {comp.iloc[0]["name"]} · {money(comp.iloc[0]["price"])} (품질·납기·조건도 함께 검토)')

    else:
        st.info('등록된 견적 없음')

elif page=='발주 관리':

    st.title('발주 관리')
    st.caption('발주 생성 · 승인 · 발주서 다운로드 · 발송 시뮬레이션')

    rq=read('requests')
    sup=read('suppliers')

    with st.expander('＋ 신규 발주 생성'):

        with st.form('new_po'):

            reqno=st.selectbox('구매요청 연결',['직접 발주']+rq.req_no.tolist())
            supplier=st.selectbox('거래처',sup[sup.active==1].name.tolist())
            item=st.text_input('품목')
            spec=st.text_input('규격')

            a,b,c=st.columns(3)
            qty=a.number_input('수량',min_value=.01,value=1.)
            unit=b.text_input('단위',value='EA')
            price=c.number_input('단가',min_value=0.)

            delivery=st.date_input('납기',value=date.today()+timedelta(days=7))
            note=st.text_input('비고')
            create=st.form_submit_button('발주 생성')

        if create:

            sid=int(sup[sup.name==supplier].iloc[0].id)
            rid=int(rq[rq.req_no==reqno].iloc[0].id) if reqno!='직접 발주' else None

            if not item.strip():
                st.error('품목명 필수')
            else:
                pno=next_id('PO','orders')
                amount=qty*price

                with connect() as con:
                    con.execute(
                        'INSERT INTO orders(po_no,request_id,supplier_id,order_date,delivery_date,item,spec,qty,unit,unit_price,amount,status,delivery_status,email_status,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (pno,rid,sid,date.today().isoformat(),delivery.isoformat(),item,spec,qty,unit,price,amount,'작성중','납기예정','미발송',note))

                log('발주 생성',pno)
                st.success(pno+' 생성 완료')
                st.rerun()

    po=read('orders')

    if len(po):

        po=po.merge(sup[['id','name','email']],left_on='supplier_id',right_on='id')

        st.dataframe(
            po[['po_no','order_date','name','item','qty','unit','unit_price','amount','delivery_date','status','delivery_status','email_status']],
            hide_index=True,use_container_width=True)

        chosen=st.selectbox('관리할 발주',po.po_no.tolist())
        row=po[po.po_no==chosen].iloc[0]

        st.markdown(f'### {chosen} · {row.item}')
        st.write(f'공급사: **{row["name"]}** | 수량: **{row.qty:g} {row.unit}** | 금액: **{money(row.amount)}** | 납기: **{row.delivery_date}**')

        a,b,c=st.columns(3)

        if a.button('승인 처리',disabled=row.status in ['승인완료','발송완료','입고완료']):
            with connect() as con:
                con.execute("UPDATE orders SET status='승인완료' WHERE po_no=?",(chosen,))
            log('발주 승인',chosen)
            st.success('승인 처리')
            st.rerun()

        if b.button('메일 발송 시뮬레이션',disabled=row.status not in ['승인완료','발송완료']):
            with connect() as con:
                con.execute("UPDATE orders SET status='발송완료',email_status='발송완료' WHERE po_no=?",(chosen,))
            log('메일 발송 시뮬레이션',chosen+' → '+str(row.email))
            st.success('시뮬레이션 완료 (실제 이메일은 전송되지 않음)')
            st.rerun()

        if c.button('입고 완료 처리',disabled=row.delivery_status=='입고완료'):
            with connect() as con:
                con.execute("UPDATE orders SET delivery_status='입고완료',status='입고완료' WHERE po_no=?",(chosen,))
            log('입고 완료',chosen)
            st.success('입고 완료')
            st.rerun()

        st.markdown('#### 발주서 미리보기')

        st.markdown(
            f'<div class="sb-card"><h3 style="text-align:center">PURCHASE ORDER</h3><hr/><b>발주번호:</b> {chosen}<br/><b>발주일:</b> {row.order_date}<br/><b>공급사:</b> {row["name"]}<br/><b>메일:</b> {row.email}<br/><b>납기:</b> {row.delivery_date}<hr/><b>품목:</b> {row.item}<br/><b>규격:</b> {row.spec}<br/><b>수량:</b> {row.qty:g} {row.unit}<br/><b>단가:</b> {money(row.unit_price)}<br/><b>금액:</b> {money(row.amount)}<hr/><b>비고:</b> {row.notes or "-"}</div>',
            unsafe_allow_html=True)

        html=f'''<!DOCTYPE html><html><meta charset="utf-8"><title>{chosen}</title>
        <body style="font-family:Arial;padding:40px">
        <h1 style="text-align:center">PURCHASE ORDER</h1><hr/>
        <p><b>PO No.</b> {chosen}</p>
        <p><b>Order Date</b> {row.order_date} &nbsp; <b>Delivery</b> {row.delivery_date}</p>
        <p><b>Supplier</b> {row["name"]} &nbsp; <b>Email</b> {row.email}</p>
        <table border="1" cellspacing="0" cellpadding="10" width="100%">
        <tr><th>Item</th><th>Spec</th><th>Qty</th><th>Unit</th><th>Unit Price</th><th>Amount</th></tr>
        <tr><td>{row.item}</td><td>{row.spec}</td><td>{row.qty}</td><td>{row.unit}</td><td>{money(row.unit_price)}</td><td>{money(row.amount)}</td></tr>
        </table><h3 style="text-align:right">Total: {money(row.amount)}</h3>
        <p>Notes: {row.notes or "-"}</p></body></html>'''

        st.download_button(
            '⬇ 발주서 HTML 다운로드 (브라우저에서 인쇄/PDF 가능)',
            html,chosen+'.html','text/html')

        st.download_button(
            '⬇ 발주 데이터 CSV',
            po[po.po_no==chosen].to_csv(index=False).encode('utf-8-sig'),
            chosen+'.csv','text/csv')

    else:
        st.info('발주가 없습니다. 신규 발주를 생성하세요.')

elif page=='납기 관리':

    st.title('납기 관리')
    st.caption('납기 상태 및 입고 진행')

    po=read('orders')
    sup=read('suppliers')

    if len(po):

        po=po.merge(sup[['id','name']],left_on='supplier_id',right_on='id')

        f=st.selectbox('상태',['전체']+po.delivery_status.unique().tolist())
        view=po if f=='전체' else po[po.delivery_status==f]

        st.dataframe(
            view[['po_no','name','item','qty','delivery_date','delivery_status','email_status','notes']],
            hide_index=True,use_container_width=True)

        chosen=st.selectbox('상태 업데이트 발주',po.po_no.tolist())
        current=po[po.po_no==chosen].iloc[0]

        opts=['납기예정','지연','부분입고','입고완료']
        new=st.selectbox('납기 상태',opts,index=opts.index(current.delivery_status) if current.delivery_status in opts else 0)

        if st.button('납기 상태 저장'):
            with connect() as con:
                con.execute('UPDATE orders SET delivery_status=?,status=? WHERE po_no=?',
                    (new,'입고완료' if new=='입고완료' else current.status,chosen))
            log('납기 상태 변경',chosen+' → '+new)
            st.success('저장')
            st.rerun()

        st.download_button(
            '⬇ 납기 현황 CSV',
            view.to_csv(index=False).encode('utf-8-sig'),
            'delivery_status.csv','text/csv')

    else:
        st.info('발주 데이터가 없습니다.')

elif page=='거래처':

    st.title('거래처 관리')
    st.caption('공급사 마스터')

    with st.expander('＋ 거래처 등록'):

        with st.form('supplier_add'):

            a,b,c=st.columns(3)
            name=a.text_input('업체명*')
            contact=b.text_input('담당자')
            email=c.text_input('이메일')

            a,b,c=st.columns(3)
            phone=a.text_input('전화번호')
            category=b.text_input('카테고리')
            notes=c.text_input('비고')

            submit=st.form_submit_button('등록')

        if submit:

            if not name.strip():
                st.error('업체명 필수')
            else:
                with connect() as con:
                    con.execute(
                        'INSERT INTO suppliers(name,contact,email,phone,category,notes) VALUES(?,?,?,?,?,?)',
                        (name,contact,email,phone,category,notes))

                log('거래처 등록',name)
                st.success('등록 완료')
                st.rerun()

    df=read('suppliers')
    st.dataframe(df,hide_index=True,use_container_width=True)

    st.download_button(
        '⬇ 거래처 CSV',
        df.to_csv(index=False).encode('utf-8-sig'),
        'suppliers.csv','text/csv')

    if len(df):

        chosen=st.selectbox('활성 변경 업체',df.name.tolist())
        row=df[df.name==chosen].iloc[0]
        active=st.toggle('활성 거래처',value=bool(row.active))

        if st.button('거래처 상태 저장'):
            with connect() as con:
                con.execute('UPDATE suppliers SET active=? WHERE id=?',(int(active),int(row.id)))
            log('거래처 상태 변경',chosen)
            st.success('저장')
            st.rerun()

elif page=='구매 분석':

    st.title('구매 분석')
    st.caption('발주 데이터 기반')

    po=read('orders')
    rq=read('requests')
    sup=read('suppliers')

    if len(po):

        po['month']=po.order_date.str[:7]
        po=po.merge(sup[['id','name']],left_on='supplier_id',right_on='id')

        a,b=st.columns(2)

        with a:
            st.subheader('월별 발주금액')
            st.bar_chart(po.groupby('month').amount.sum())

        with b:
            st.subheader('거래처별 발주금액')
            st.bar_chart(po.groupby('name').amount.sum().sort_values(ascending=False))

        st.subheader('발주 상세')

        st.dataframe(
            po[['po_no','month','name','item','qty','unit_price','amount','delivery_date','status']],
            hide_index=True,use_container_width=True)

        st.download_button(
            '⬇ 분석 CSV',
            po.to_csv(index=False).encode('utf-8-sig'),
            'procurement_analysis.csv','text/csv')

    else:
        st.info('분석할 발주가 없습니다.')

    if len(rq):
        st.subheader('요청 상태 분포')
        st.bar_chart(rq.status.value_counts())

elif page=='시스템 이력':

    st.title('시스템 이력')
    df=read('logs')
    st.caption('작업 로그')

    st.dataframe(
        df.sort_values('id',ascending=False),
        hide_index=True) if len(df) else st.info('기록 없음')

    if len(df):
        st.download_button(
            '⬇ 로그 CSV',
            df.to_csv(index=False).encode('utf-8-sig'),
            'system_logs.csv','text/csv')

st.sidebar.markdown('---')
st.sidebar.caption('SMART BUY · Internal prototype')
