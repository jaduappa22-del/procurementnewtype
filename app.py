"""
PROCURE-X Enterprise : 구매 프로세스 통합 관리 시스템 (Streamlit)
로그인/권한 → 구매요청(예산통제) → 금액별 다단계 결재 → 발주(발주서 출력) → 입고검수
→ 거래처 평가 · 예산관리 · 프로세스 추적 · 감사로그
실행:  streamlit run app.py      (데모 계정은 로그인 화면에서 확인)
"""
import datetime as dt
import hashlib
import html
import math
import os
import random
import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="PROCURE-X Enterprise | 구매관리", page_icon="🏢", layout="wide")

DB_PATH = "procurex_v2.db"
TODAY = dt.date.today()
YEAR = TODAY.year

PAL = {"NAVY": "#0A1A33", "BLUE": "#1F6FEB", "GOLD": "#F5B301", "TEAL": "#12B886",
       "RED": "#E03131", "ORANGE": "#F76707", "VIOLET": "#7048E8", "SLATE": "#64748B"}
NAVY, BLUE, GOLD, TEAL, RED, ORANGE, VIOLET, SLATE = (PAL[k] for k in
    ("NAVY", "BLUE", "GOLD", "TEAL", "RED", "ORANGE", "VIOLET", "SLATE"))

DEPTS = ["생산1팀", "생산2팀", "물류팀", "총무팀", "품질팀", "연구소"]
MENUS = {"대시보드": "📊", "구매요청": "📝", "결재함": "✅", "발주관리": "📦", "입고검수": "🔍",
         "프로세스추적": "🧭", "거래처평가": "🏅", "예산관리": "💰", "감사로그": "🛡️", "기준정보": "⚙️"}
ROLE_MENU = {
    "요청자": ["대시보드", "구매요청", "프로세스추적"],
    "팀장": ["대시보드", "결재함", "프로세스추적"],
    "임원": ["대시보드", "결재함", "프로세스추적", "거래처평가", "예산관리"],
    "대표": ["대시보드", "결재함", "프로세스추적", "거래처평가", "예산관리", "감사로그"],
    "구매담당": ["대시보드", "구매요청", "발주관리", "프로세스추적", "거래처평가", "기준정보"],
    "검수담당": ["대시보드", "입고검수", "프로세스추적"],
    "관리자": list(MENUS.keys()),
}
STATUS_STYLE = {
    "결재중": ("#FFF4D6", "#B7791F"), "승인": ("#DFF7EA", "#1B7F4B"), "반려": ("#FDE8E8", "#C53030"),
    "발주완료": ("#E3EDFF", "#1F4FBF"), "발주": ("#E3EDFF", "#1F4FBF"), "부분입고": ("#FFEBD6", "#C05621"),
    "입고완료": ("#DFF7EA", "#1B7F4B"), "합격": ("#DFF7EA", "#1B7F4B"), "부분합격": ("#FFEBD6", "#C05621"),
    "불합격": ("#FDE8E8", "#C53030"), "일반": ("#EEF1F6", "#475569"), "긴급": ("#FFEBD6", "#C05621"),
    "매우긴급": ("#FDE8E8", "#C53030"), "A": ("#DFF7EA", "#1B7F4B"), "B": ("#E3EDFF", "#1F4FBF"),
    "C": ("#FDE8E8", "#C53030"), "지연": ("#FDE8E8", "#C53030"), "정상": ("#DFF7EA", "#1B7F4B"),
    "주의": ("#FFEBD6", "#C05621"), "팀장": ("#EEF1F6", "#475569"), "임원": ("#EDE7FF", "#5B3FC4"),
    "대표": ("#FFF4D6", "#B7791F"),
}

# ─────────────────────────────────────────────────────────────
# 스타일
# ─────────────────────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap');
html, body, [class*="css"] { font-family: 'Noto Sans KR', sans-serif; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 1.3rem; padding-bottom: 2.5rem; max-width: 1560px; }
[data-testid="stAppViewContainer"] { background: #EEF2F8; }

[data-testid="stSidebar"] { background: linear-gradient(195deg, __NAVY__ 0%, #10284D 60%, #163766 100%); }
[data-testid="stSidebar"] * { color: #E8EEF7 !important; }
[data-testid="stSidebar"] .stRadio label { padding: 10px 14px; border-radius: 10px; margin-bottom: 3px; width: 100%; }
[data-testid="stSidebar"] .stRadio label:hover { background: rgba(255,255,255,.09); }
[data-testid="stSidebar"] .stRadio label:has(input:checked) { background: rgba(255,255,255,.16); box-shadow: inset 3px 0 0 __GOLD__; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.14); }
[data-testid="stSidebar"] .stButton > button { background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.22); width: 100%; }
.brand { font-size: 23px; font-weight: 900; letter-spacing: 1px; }
.brand span { color: __GOLD__; }
.brand-sub { font-size: 10px; opacity: .6; margin-top: -2px; letter-spacing: 2.5px; }
.profile { display: flex; gap: 12px; align-items: center; background: rgba(255,255,255,.08); border-radius: 14px; padding: 12px 14px; margin: 6px 0 4px; }
.avatar { width: 40px; height: 40px; border-radius: 50%; background: linear-gradient(135deg, __GOLD__, #FF922B); color: __NAVY__ !important; font-weight: 900; font-size: 17px; display: flex; align-items: center; justify-content: center; }
.profile .nm { font-weight: 700; font-size: 14px; }
.profile .rl { font-size: 11px; opacity: .7; }

.hero { background: linear-gradient(120deg, __NAVY__ 0%, #17408B 55%, #2B6BE0 100%); border-radius: 18px; padding: 26px 32px; color: #fff; box-shadow: 0 10px 30px rgba(11,31,58,.25); position: relative; overflow: hidden; margin-bottom: 18px; }
.hero:after { content: ""; position: absolute; right: -60px; top: -90px; width: 340px; height: 340px; border-radius: 50%; background: radial-gradient(circle, rgba(245,179,1,.38), transparent 65%); }
.hero .h1 { font-size: 26px; font-weight: 900; }
.hero .p { margin-top: 6px; opacity: .82; font-size: 14px; }
.hero .chips span { display: inline-block; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.24); padding: 5px 13px; border-radius: 999px; font-size: 12px; margin: 14px 8px 0 0; }

.page-head { background: #fff; border-radius: 16px; padding: 18px 24px; margin-bottom: 16px; box-shadow: 0 4px 16px rgba(11,31,58,.07); display: flex; justify-content: space-between; align-items: center; border-left: 6px solid __BLUE__; }
.page-head .crumb { font-size: 12px; color: #94A3B8; }
.page-head .ph-title { font-size: 22px; font-weight: 900; color: __NAVY__; }
.page-head .ph-desc { font-size: 13px; color: #64748B; margin-top: 2px; }
.page-head .ph-user { text-align: right; font-size: 12px; color: #94A3B8; line-height: 1.6; }
.page-head .ph-user b { color: __NAVY__; font-size: 14px; }

.kpi { background: #fff; border-radius: 16px; padding: 16px 18px; box-shadow: 0 4px 16px rgba(11,31,58,.07); position: relative; overflow: hidden; min-height: 116px; }
.kpi .lbl { font-size: 12px; color: #64748B; font-weight: 500; }
.kpi .val { font-size: 25px; font-weight: 900; color: __NAVY__; margin-top: 4px; letter-spacing: -.5px; }
.kpi .sub { font-size: 12px; color: #94A3B8; margin-top: 4px; }
.kpi .ico { position: absolute; right: 14px; top: 12px; font-size: 28px; opacity: .14; }
.chip { display: inline-block; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; margin-left: 6px; vertical-align: middle; }
.chip.up { background: #DFF7EA; color: #1B7F4B; } .chip.down { background: #FDE8E8; color: #C53030; } .chip.flat { background: #EEF1F6; color: #64748B; }

.card-title { font-size: 15px; font-weight: 700; color: __NAVY__; margin: 8px 0 10px; }
[data-testid="stPlotlyChart"] { background: #fff; border-radius: 16px; box-shadow: 0 4px 16px rgba(11,31,58,.07); padding: 8px; }
div[data-testid="stForm"] { background: #fff; border-radius: 16px; border: none; box-shadow: 0 4px 16px rgba(11,31,58,.07); padding: 22px; }
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button { background: linear-gradient(135deg, #2B6BE0, __BLUE__); color: #fff; border: none; border-radius: 10px; font-weight: 700; padding: 8px 22px; }
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover { background: #1558BF; color: #fff; }

.steps { display: flex; gap: 8px; margin-bottom: 16px; }
.step { flex: 1; background: #fff; border-radius: 10px; padding: 10px 12px; text-align: center; font-size: 13px; font-weight: 700; color: #94A3B8; box-shadow: 0 1px 6px rgba(11,31,58,.05); }
.step.on { background: __NAVY__; color: #fff; }

.tbl-wrap { background: #fff; border-radius: 16px; box-shadow: 0 4px 16px rgba(11,31,58,.07); overflow: auto; max-height: 440px; margin-bottom: 14px; }
.tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
.tbl th { position: sticky; top: 0; background: #F5F8FC; color: #64748B; font-weight: 700; font-size: 12px; text-align: left; padding: 11px 14px; border-bottom: 1px solid #E5EAF2; white-space: nowrap; }
.tbl td { padding: 10px 14px; border-bottom: 1px solid #EFF3F8; color: #1E293B; white-space: nowrap; }
.tbl tr:hover td { background: #F8FAFD; }
.tbl .num { display: block; text-align: right; font-variant-numeric: tabular-nums; }
.empty { background: #fff; border-radius: 16px; padding: 30px; text-align: center; color: #94A3B8; box-shadow: 0 4px 16px rgba(11,31,58,.07); }
.pill { padding: 3px 11px; border-radius: 999px; font-size: 12px; font-weight: 700; display: inline-block; }
.pbar { display: inline-block; width: 130px; height: 8px; border-radius: 99px; background: #E2E8F0; vertical-align: middle; margin-right: 8px; }
.pbar i { display: block; height: 8px; border-radius: 99px; }

.pipe { display: flex; gap: 10px; align-items: stretch; margin-bottom: 18px; }
.pipe .st { flex: 1; background: #fff; border-radius: 16px; padding: 16px 18px; box-shadow: 0 4px 16px rgba(11,31,58,.07); }
.pipe .n { font-size: 30px; font-weight: 900; color: __NAVY__; }
.pipe .t { font-size: 13px; font-weight: 700; color: #475569; }
.pipe .s { font-size: 12px; color: #94A3B8; margin-top: 2px; }
.pipe .arr { display: flex; align-items: center; color: #94A3B8; font-size: 24px; }

.ins { background: #fff; border-radius: 16px; padding: 10px 20px; box-shadow: 0 4px 16px rgba(11,31,58,.07); margin-bottom: 14px; }
.ins .row { display: flex; gap: 12px; padding: 11px 0; border-bottom: 1px dashed #E2E8F0; font-size: 13.5px; color: #334155; line-height: 1.5; }
.ins .row:last-child { border: none; }
.ins .ic { font-size: 18px; }
.mini { display: flex; gap: 10px; margin: 6px 0 14px; flex-wrap: wrap; }
.mini div { flex: 1; min-width: 150px; background: #fff; border-radius: 14px; padding: 12px 16px; box-shadow: 0 4px 16px rgba(11,31,58,.07); }
.mini small { color: #94A3B8; font-size: 11px; display: block; }
.mini b { font-size: 17px; color: __NAVY__; }

.tl { display: flex; margin: 14px 0 22px; background: #fff; border-radius: 16px; padding: 20px 10px; box-shadow: 0 4px 16px rgba(11,31,58,.07); }
.tl .s { flex: 1; text-align: center; position: relative; }
.tl .dot { width: 34px; height: 34px; border-radius: 50%; margin: 0 auto; display: flex; align-items: center; justify-content: center; font-weight: 900; background: #E2E8F0; color: #64748B; position: relative; z-index: 2; }
.tl .s.done .dot { background: __TEAL__; color: #fff; }
.tl .s.now .dot { background: __GOLD__; color: #fff; box-shadow: 0 0 0 6px rgba(245,179,1,.25); }
.tl .s.bad .dot { background: __RED__; color: #fff; }
.tl .lbl { font-size: 12px; font-weight: 700; margin-top: 7px; color: #334155; }
.tl .dt { font-size: 11px; color: #94A3B8; }
.tl .s:not(:last-child):after { content: ""; position: absolute; top: 16px; left: 50%; width: 100%; height: 3px; background: #E2E8F0; z-index: 1; }
.tl .s.done:not(:last-child):after { background: __TEAL__; }
</style>
"""
for _k, _v in PAL.items():
    CSS = CSS.replace(f"__{_k}__", _v)
st.markdown(CSS, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# DB 유틸
# ─────────────────────────────────────────────────────────────
def conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def q(sql, params=()):
    with conn() as c:
        return pd.read_sql_query(sql, c, params=params)


def run(sql, params=()):
    with conn() as c:
        c.execute(sql, params)
        c.commit()


def run_many(stmts):
    with conn() as c:
        for s, p in stmts:
            c.execute(s, p)
        c.commit()


def hp(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, pw TEXT, name TEXT, role TEXT, dept TEXT);
CREATE TABLE IF NOT EXISTS vendors(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, manager TEXT, phone TEXT, email TEXT, category TEXT);
CREATE TABLE IF NOT EXISTS items(code TEXT PRIMARY KEY, name TEXT, category TEXT, unit TEXT, price REAL, vendor TEXT);
CREATE TABLE IF NOT EXISTS budgets(dept TEXT, year INTEGER, amount REAL, PRIMARY KEY(dept, year));
CREATE TABLE IF NOT EXISTS pr(pr_no TEXT PRIMARY KEY, req_date TEXT, requester TEXT, dept TEXT, item_code TEXT, item_name TEXT,
    category TEXT, qty REAL, unit TEXT, est_price REAL, amount REAL, need_date TEXT, urgency TEXT, reason TEXT,
    status TEXT, cur_step INTEGER, total_steps INTEGER);
CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY AUTOINCREMENT, pr_no TEXT, step INTEGER, role TEXT, approver TEXT,
    decision TEXT, decided_at TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS po(po_no TEXT PRIMARY KEY, pr_no TEXT, po_date TEXT, vendor TEXT, item_code TEXT, item_name TEXT,
    category TEXT, qty REAL, unit TEXT, unit_price REAL, amount REAL, delivery_date TEXT, status TEXT, buyer TEXT);
CREATE TABLE IF NOT EXISTS gr(id INTEGER PRIMARY KEY AUTOINCREMENT, po_no TEXT, gr_date TEXT, recv_qty REAL, pass_qty REAL,
    fail_qty REAL, inspector TEXT, result TEXT, defect TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, user TEXT, role TEXT, action TEXT, ref TEXT, detail TEXT);
"""

USERS = [
    ("hong", "홍길동", "요청자", "생산1팀"), ("kim", "김철수", "팀장", "생산1팀"), ("lee", "이영희", "임원", "경영지원"),
    ("park", "박대표", "대표", "경영지원"), ("jung", "정구매", "구매담당", "구매팀"), ("choi", "최검수", "검수담당", "품질팀"),
    ("admin", "관리자", "관리자", "IT"),
]
APPROVER = {"팀장": "김철수", "임원": "이영희", "대표": "박대표"}
VENDORS = [
    ("대한전자부품", "김영수", "02-1234-5678", "kim@daehan.co.kr", "전자부품"),
    ("한빛산업", "이지은", "031-222-3333", "lee@hanbit.co.kr", "설비소모품"),
    ("스마트오피스", "박민준", "02-777-8888", "park@smartoffice.kr", "사무용품"),
    ("글로벌패키징", "최서연", "032-555-1212", "choi@gpack.co.kr", "포장재"),
    ("에이스메카", "정우성", "051-909-1004", "jung@acemeca.co.kr", "설비부품"),
]
ITEMS = [
    ("ITM-001", "PCB 기판 (4Layer)", "전자부품", "EA", 3200, "대한전자부품"),
    ("ITM-002", "커넥터 케이블 A형", "전자부품", "EA", 850, "대한전자부품"),
    ("ITM-003", "산업용 윤활유 20L", "설비소모품", "CAN", 78000, "한빛산업"),
    ("ITM-004", "안전장갑 (L)", "안전용품", "BOX", 12500, "한빛산업"),
    ("ITM-005", "A4 복사용지 (박스)", "사무용품", "BOX", 24000, "스마트오피스"),
    ("ITM-006", "골판지 박스 5호", "포장재", "EA", 650, "글로벌패키징"),
    ("ITM-007", "서보모터 400W", "설비부품", "EA", 385000, "에이스메카"),
    ("ITM-008", "LED 조명 모듈", "전자부품", "EA", 18500, "대한전자부품"),
    ("ITM-009", "산업용 PC", "설비부품", "EA", 1450000, "에이스메카"),
    ("ITM-010", "스트레치 필름", "포장재", "ROLL", 9800, "글로벌패키징"),
]
QR = {"ITM-001": (500, 5000), "ITM-002": (500, 8000), "ITM-003": (3, 20), "ITM-004": (10, 80), "ITM-005": (10, 60),
      "ITM-006": (1000, 8000), "ITM-007": (2, 20), "ITM-008": (100, 1500), "ITM-009": (1, 6), "ITM-010": (50, 400)}
REL = {"대한전자부품": 0.90, "한빛산업": 0.80, "스마트오피스": 0.96, "글로벌패키징": 0.68, "에이스메카": 0.84}
DEF = {"대한전자부품": 0.012, "한빛산업": 0.02, "스마트오피스": 0.004, "글로벌패키징": 0.03, "에이스메카": 0.015}
REQ = {"홍길동": "생산1팀", "김민지": "총무팀", "이철수": "생산2팀", "박지훈": "물류팀", "오세진": "품질팀", "한소영": "연구소"}
REASONS = ["신규 라인 증설", "정기 재고 보충", "설비 정기 정비", "분기 소모품 구매", "출하 포장재 확보", "품질 개선 과제", "연구 개발용"]
DEFECTS = ["치수불량", "외관불량", "수량부족", "파손", "기능불량"]


def approval_line(amount):
    if amount < 1_000_000:
        return ["팀장"]
    if amount < 10_000_000:
        return ["팀장", "임원"]
    return ["팀장", "임원", "대표"]


def seed(c):
    rnd = random.Random(2026)
    seq = {}
    D = lambda n: dt.timedelta(days=n)

    def sno(prefix, d):
        seq[(prefix, d)] = seq.get((prefix, d), 0) + 1
        return f"{prefix}-{d.strftime('%Y%m%d')}-{seq[(prefix, d)]:03d}"

    def aud(d, user, role, action, ref, detail=""):
        d = min(d, TODAY)
        ts = f"{d} {rnd.randint(8, 18):02d}:{rnd.randint(0, 59):02d}:{rnd.randint(0, 59):02d}"
        c.execute("INSERT INTO audit(ts,user,role,action,ref,detail) VALUES(?,?,?,?,?,?)", (ts, user, role, action, ref, detail))

    def mk_pr(d, requester, dept, it, qty, urgency, reason, approved, reject=False, note=""):
        code, name, cat, unit, price, _v = it
        amount = qty * price
        line = approval_line(amount)
        no = sno("PR", d)
        status = "반려" if reject else ("승인" if approved >= len(line) else "결재중")
        cur = min(approved + 1, len(line))
        c.execute("INSERT INTO pr VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (no, str(d), requester, dept, code, name, cat, qty, unit, price, amount, str(d + D(14)), urgency, reason,
                   status, cur, len(line)))
        aud(d, requester, "요청자", "구매요청 등록", no, f"{name} x{int(qty):,}")
        last = d
        for i, role in enumerate(line, start=1):
            dd = min(d + D(i), TODAY)
            if i <= approved:
                c.execute("INSERT INTO approvals(pr_no,step,role,approver,decision,decided_at,note) VALUES(?,?,?,?,?,?,?)",
                          (no, i, role, APPROVER[role], "승인", str(dd), ""))
                aud(dd, APPROVER[role], role, "결재 승인", no)
                last = dd
            elif reject and i == approved + 1:
                c.execute("INSERT INTO approvals(pr_no,step,role,approver,decision,decided_at,note) VALUES(?,?,?,?,?,?,?)",
                          (no, i, role, APPROVER[role], "반려", str(dd), note))
                aud(dd, APPROVER[role], role, "결재 반려", no, note)
            else:
                c.execute("INSERT INTO approvals(pr_no,step,role,approver,decision,decided_at,note) VALUES(?,?,?,?,?,?,?)",
                          (no, i, role, None, "대기", None, ""))
        return no, amount, last

    def mk_po(pr_no, d, it, qty, delivery, status, factor=1.0):
        code, name, cat, unit, price, vendor = it
        up = int(round(price * factor))
        no = sno("PO", d)
        c.execute("INSERT INTO po VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (no, pr_no, str(d), vendor, code, name, cat, qty, unit, up, qty * up, str(delivery), status, "정구매"))
        c.execute("UPDATE pr SET status='발주완료' WHERE pr_no=?", (pr_no,))
        aud(d, "정구매", "구매담당", "발주 확정", no, vendor)
        return no

    def mk_gr(po_no, d, recv, pas, fail, defect="", note=""):
        result = "합격" if fail == 0 else ("불합격" if pas == 0 else "부분합격")
        c.execute("INSERT INTO gr(po_no,gr_date,recv_qty,pass_qty,fail_qty,inspector,result,defect,note) VALUES(?,?,?,?,?,?,?,?,?)",
                  (po_no, str(min(d, TODAY)), recv, pas, fail, "최검수", result, defect, note))
        aud(d, "최검수", "검수담당", "입고검수", po_no, f"{result} (합격 {int(pas):,}/{int(recv):,})")

    c.executemany("INSERT INTO users(username,pw,name,role,dept) VALUES(?,?,?,?,?)",
                  [(u, hp("1234"), n, r, d) for u, n, r, d in USERS])
    c.executemany("INSERT INTO vendors(name,manager,phone,email,category) VALUES(?,?,?,?,?)", VENDORS)
    c.executemany("INSERT INTO items VALUES(?,?,?,?,?,?)", ITEMS)
    I = {it[0]: it for it in ITEMS}

    # 과거 완료 건 (차트/평가용)
    for _ in range(46):
        requester = rnd.choice(list(REQ))
        it = rnd.choice(ITEMS)
        qty = rnd.randint(*QR[it[0]])
        d = TODAY - D(rnd.randint(45, 200))
        urg = rnd.choices(["일반", "긴급", "매우긴급"], [80, 15, 5])[0]
        no, amount, last = mk_pr(d, requester, REQ[requester], it, qty, urg, rnd.choice(REASONS), len(approval_line(qty * it[4])))
        pod = last + D(1)
        delivery = pod + D(rnd.randint(7, 21))
        pno = mk_po(no, pod, it, qty, delivery, "입고완료", rnd.uniform(0.95, 1.04))
        vendor = it[5]
        first = delivery - D(rnd.randint(0, 3)) if rnd.random() < REL[vendor] else delivery + D(rnd.randint(1, 7))
        fail = int(round(qty * DEF[vendor] * rnd.uniform(0, 2.5)))
        if fail >= qty:
            fail = 0
        if fail > 0:
            mk_gr(pno, first, qty, qty - fail, fail, rnd.choice(DEFECTS), "불량 반품 처리")
            mk_gr(pno, first + D(rnd.randint(2, 5)), fail, fail, 0, "", "재납품 검수 완료")
        else:
            mk_gr(pno, first, qty, qty, 0)

    # 진행 중 건
    for ago, rq, code, qty in [(0, "홍길동", "ITM-005", 20), (1, "김민지", "ITM-004", 30), (2, "박지훈", "ITM-006", 800)]:
        mk_pr(TODAY - D(ago), rq, REQ[rq], I[code], qty, "일반", rnd.choice(REASONS), 0)
    mk_pr(TODAY - D(3), "이철수", "생산2팀", I["ITM-008"], 400, "긴급", "라인 조명 교체", 1)
    mk_pr(TODAY - D(4), "오세진", "품질팀", I["ITM-003"], 40, "일반", "설비 정기 정비", 1)
    mk_pr(TODAY - D(5), "한소영", "연구소", I["ITM-009"], 12, "매우긴급", "실험동 서버 구축", 2)
    mk_pr(TODAY - D(6), "박지훈", "물류팀", I["ITM-010"], 600, "일반", "출하 포장재 확보", 1, reject=True, note="예산 재검토 후 재요청 바랍니다")
    mk_pr(TODAY - D(7), "홍길동", "생산1팀", I["ITM-002"], 6000, "긴급", "재고 보충", 2)
    mk_pr(TODAY - D(8), "이철수", "생산2팀", I["ITM-007"], 4, "일반", "설비 예비품 확보", 2)
    for ago, code, qty, dl in [(14, "ITM-001", 3000, 5), (12, "ITM-003", 12, 9)]:
        d = TODAY - D(ago)
        it = I[code]
        no, amount, last = mk_pr(d, "홍길동", "생산1팀", it, qty, "일반", rnd.choice(REASONS), len(approval_line(qty * it[4])))
        mk_po(no, last + D(1), it, qty, TODAY + D(dl), "발주")
    d = TODAY - D(20)
    no, amount, last = mk_pr(d, "한소영", "연구소", I["ITM-008"], 800, "일반", "연구 개발용", 2)
    pno = mk_po(no, last + D(1), I["ITM-008"], 800, TODAY + D(2), "부분입고")
    mk_gr(pno, TODAY - D(1), 400, 400, 0, "", "1차 분할 입고")
    for ago, dly, code, qty in [(30, 8, "ITM-006", 5000), (28, 3, "ITM-007", 6)]:
        d = TODAY - D(ago)
        it = I[code]
        no, amount, last = mk_pr(d, "박지훈", "물류팀", it, qty, "긴급", rnd.choice(REASONS), len(approval_line(qty * it[4])))
        mk_po(no, last + D(1), it, qty, TODAY - D(dly), "발주")

    # 예산: 집행액 기준으로 소진율 55~90%가 되도록 설정
    used = {r[0]: r[1] for r in c.execute(
        "SELECT dept, SUM(amount) FROM pr WHERE substr(req_date,1,4)=? AND status!='반려' GROUP BY dept", (str(YEAR),))}
    for dept in DEPTS:
        u = used.get(dept) or 0
        b = max(10_000_000, math.ceil(u / rnd.uniform(0.55, 0.90) / 1_000_000) * 1_000_000)
        c.execute("INSERT INTO budgets VALUES(?,?,?)", (dept, YEAR, b))


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)
        if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            seed(c)
        c.commit()


# ─────────────────────────────────────────────────────────────
# 공통 유틸 / UI 컴포넌트
# ─────────────────────────────────────────────────────────────
def won(v):
    return f"₩{float(v):,.0f}"


def won_s(v):
    v = float(v)
    if abs(v) >= 1e8:
        return f"₩{v / 1e8:.1f}억"
    if abs(v) >= 1e4:
        return f"₩{v / 1e4:,.0f}만"
    return f"₩{v:,.0f}"


def me():
    return st.session_state["auth"]


def flash(msg):
    st.session_state["flash"] = msg


def show_flash():
    if "flash" in st.session_state:
        st.toast(st.session_state.pop("flash"), icon="✅")


def log(action, ref="", detail=""):
    u = st.session_state.get("auth", {})
    run("INSERT INTO audit(ts,user,role,action,ref,detail) VALUES(?,?,?,?,?,?)",
        (dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), u.get("name", "system"), u.get("role", ""), action, ref, detail))


def next_no(prefix, table, col):
    d = TODAY.strftime("%Y%m%d")
    n = int(q(f"SELECT COUNT(*) AS n FROM {table} WHERE {col} LIKE ?", (f"{prefix}-{d}-%",))["n"][0])
    return f"{prefix}-{d}-{n + 1:03d}"


def pill(t):
    bg, fg = STATUS_STYLE.get(str(t), ("#EEF1F6", "#475569"))
    return f'<span class="pill" style="background:{bg};color:{fg}">{html.escape(str(t))}</span>'


def pbar(rate):
    col = RED if rate >= 90 else (ORANGE if rate >= 75 else BLUE)
    return f'<span class="pbar"><i style="width:{min(rate, 100):.0f}%;background:{col}"></i></span><b>{rate:.0f}%</b>'


def html_table(df, rename=None, pills=(), money=(), num=(), raw=(), maxrows=200, empty="표시할 데이터가 없습니다."):
    if df is None or len(df) == 0:
        return f'<div class="empty">{empty}</div>'
    rename = rename or {}
    d = df.head(maxrows)
    head = "".join(f"<th>{html.escape(str(rename.get(c, c)))}</th>" for c in d.columns)
    rows = []
    for _, r in d.iterrows():
        tds = []
        for c in d.columns:
            v = r[c]
            if v is None or (not isinstance(v, str) and pd.isna(v)):
                s = "-"
            elif c in raw:
                s = str(v)
            elif c in pills:
                s = pill(v)
            elif c in money:
                s = f'<span class="num">{won(v)}</span>'
            elif c in num:
                s = f'<span class="num">{float(v):,.0f}</span>'
            else:
                s = html.escape(str(v))
            tds.append(f"<td>{s}</td>")
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def show(df, **kw):
    st.markdown(html_table(df, **kw), unsafe_allow_html=True)


def header(title, desc, step=None):
    u = st.session_state.get("auth", {})
    st.markdown(
        f'<div class="page-head"><div><div class="crumb">PROCURE-X › {title}</div>'
        f'<div class="ph-title">{MENUS.get(title, "")} {title}</div><div class="ph-desc">{desc}</div></div>'
        f'<div class="ph-user"><b>{html.escape(u.get("name", ""))}</b><br>{html.escape(u.get("role", ""))} · {TODAY.strftime("%Y.%m.%d")}</div></div>',
        unsafe_allow_html=True)
    if step is not None:
        names = ["① 구매요청", "② 결재", "③ 발주", "④ 입고·검수", "⑤ 완료"]
        st.markdown('<div class="steps">' + "".join(
            f'<div class="step {"on" if i == step else ""}">{n}</div>' for i, n in enumerate(names)) + "</div>",
            unsafe_allow_html=True)


def card_title(t):
    st.markdown(f'<div class="card-title">{t}</div>', unsafe_allow_html=True)


def delta_chip(cur, prev, higher_good=True):
    if not prev:
        return ""
    pct = (cur / prev - 1) * 100
    cls = "flat" if abs(pct) < 0.5 else (("up" if pct > 0 else "down") if higher_good else ("down" if pct > 0 else "up"))
    arrow = "▲" if pct > 0 else ("▼" if pct < 0 else "–")
    return f'<span class="chip {cls}">{arrow} {abs(pct):.1f}%</span>'


def kpi(col, color, label, value, sub, icon, chip=""):
    col.markdown(
        f'<div class="kpi" style="border-top:4px solid {color}"><div class="ico">{icon}</div><div class="lbl">{label}</div>'
        f'<div class="val">{value}{chip}</div><div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def style_fig(fig, h=330):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(family="Noto Sans KR, sans-serif", size=12, color="#334155"),
                      legend=dict(orientation="h", y=-0.18))
    fig.update_xaxes(gridcolor="#EEF2F7", zeroline=False)
    fig.update_yaxes(gridcolor="#EEF2F7", zeroline=False)
    return fig


def chart(fig):
    st.plotly_chart(fig, config={"displayModeBar": False})


# ─────────────────────────────────────────────────────────────
# 데이터 로직
# ─────────────────────────────────────────────────────────────
def dept_budget_table():
    b = q("SELECT dept, amount AS budget FROM budgets WHERE year=?", (YEAR,))
    u = q("SELECT dept, SUM(amount) AS used FROM pr WHERE substr(req_date,1,4)=? AND status!='반려' GROUP BY dept", (str(YEAR),))
    t = b.merge(u, on="dept", how="left")
    t["used"] = t["used"].fillna(0.0)
    t["remain"] = t["budget"] - t["used"]
    t["rate"] = t["used"] / t["budget"] * 100
    return t


def dept_remaining(dept):
    t = dept_budget_table()
    r = t[t["dept"] == dept]
    return float(r["remain"].iloc[0]) if len(r) else 0.0


def vendor_scores():
    po = q("SELECT po_no, vendor, amount, delivery_date FROM po")
    if po.empty:
        return pd.DataFrame(columns=["vendor", "n_po", "amount", "on_time", "quality", "score", "grade"])
    gr = q("SELECT po_no, MIN(gr_date) AS first_gr, SUM(recv_qty) AS recv, SUM(pass_qty) AS pas FROM gr GROUP BY po_no")
    m = po.merge(gr, on="po_no", how="left")
    today = str(TODAY)
    rows = []
    for v, g in m.groupby("vendor"):
        due = g[(g["first_gr"].notna()) | (g["delivery_date"] < today)]
        late = ((due["first_gr"].notna()) & (due["first_gr"] > due["delivery_date"])) | \
               ((due["first_gr"].isna()) & (due["delivery_date"] < today))
        on_time = 100.0 * (1 - late.sum() / len(due)) if len(due) else 100.0
        recv = g["recv"].sum()
        quality = 100.0 * g["pas"].sum() / recv if recv else 100.0
        score = on_time * 0.5 + quality * 0.5
        grade = "A" if score >= 95 else ("B" if score >= 88 else "C")
        rows.append((v, len(g), float(g["amount"].sum()), on_time, quality, score, grade))
    return pd.DataFrame(rows, columns=["vendor", "n_po", "amount", "on_time", "quality", "score", "grade"]).sort_values("score", ascending=False)


def pend_count(role=None):
    sql = ("SELECT COUNT(*) AS n FROM pr p JOIN approvals a ON a.pr_no=p.pr_no AND a.step=p.cur_step "
           "WHERE p.status='결재중' AND a.decision='대기'")
    if role:
        return int(q(sql + " AND a.role=?", (role,))["n"][0])
    return int(q(sql)["n"][0])


def todo_counts(u):
    role, b = u["role"], {}
    if role in ("팀장", "임원", "대표"):
        b["결재함"] = pend_count(role)
    if role in ("구매담당", "관리자"):
        b["발주관리"] = int(q("SELECT COUNT(*) AS n FROM pr WHERE status='승인'")["n"][0])
    if role in ("검수담당", "관리자"):
        b["입고검수"] = int(q("SELECT COUNT(*) AS n FROM po WHERE status!='입고완료'")["n"][0])
    if role == "관리자":
        b["결재함"] = pend_count()
    return b


def overdue_po():
    d = q("SELECT po_no, vendor, item_name, delivery_date FROM po WHERE status!='입고완료' AND delivery_date < ? ORDER BY delivery_date", (str(TODAY),))
    if len(d):
        d["days"] = d["delivery_date"].map(lambda s: (TODAY - dt.date.fromisoformat(s)).days)
    return d


def monthly_spend(po, n=8):
    keys, y, mn = [], TODAY.year, TODAY.month
    for _ in range(n):
        keys.append(f"{y}-{mn:02d}")
        mn -= 1
        if mn == 0:
            mn, y = 12, y - 1
    keys.reverse()
    if po.empty:
        m = pd.DataFrame({"month": keys, "amount": 0.0})
    else:
        g = po.assign(month=po["po_date"].str[:7]).groupby("month")["amount"].sum()
        m = pd.DataFrame({"month": keys, "amount": [float(g.get(k, 0.0)) for k in keys]})
    m["cum"] = m["amount"].cumsum()
    return m


def line_strings(pr_nos):
    if not pr_nos:
        return {}
    ph = ",".join("?" * len(pr_nos))
    a = q(f"SELECT pr_no, step, role, decision FROM approvals WHERE pr_no IN ({ph}) ORDER BY pr_no, step", tuple(pr_nos))
    mark = {"승인": "✔", "반려": "✖", "대기": "○"}
    return {k: " → ".join(f'{r["role"]}{mark[r["decision"]]}' for _, r in g.iterrows()) for k, g in a.groupby("pr_no")}


def decide(pr_no, approve, note, u):
    row = q("SELECT * FROM pr WHERE pr_no=?", (pr_no,)).iloc[0]
    cur = int(row["cur_step"])
    a = q("SELECT id FROM approvals WHERE pr_no=? AND step=?", (pr_no, cur)).iloc[0]
    stmts = [("UPDATE approvals SET decision=?, approver=?, decided_at=?, note=? WHERE id=?",
              ("승인" if approve else "반려", u["name"], str(TODAY), note, int(a["id"])))]
    if approve:
        if cur >= int(row["total_steps"]):
            stmts.append(("UPDATE pr SET status='승인' WHERE pr_no=?", (pr_no,)))
        else:
            stmts.append(("UPDATE pr SET cur_step=cur_step+1 WHERE pr_no=?", (pr_no,)))
    else:
        stmts.append(("UPDATE pr SET status='반려' WHERE pr_no=?", (pr_no,)))
    run_many(stmts)
    log("결재 승인" if approve else "결재 반려", pr_no, note)


def po_document(po_no):
    po = q("SELECT * FROM po WHERE po_no=?", (po_no,)).iloc[0]
    v = q("SELECT * FROM vendors WHERE name=?", (po["vendor"],))
    vm = v.iloc[0] if len(v) else None
    supply = float(po["amount"])
    tax = round(supply * 0.1)
    th = 'style="background:#0A1A33;color:#fff;padding:9px;font-size:13px;text-align:center"'
    td = 'style="border-bottom:1px solid #D9E0EA;padding:10px;font-size:13px"'
    return (
        '<div style="font-family:Noto Sans KR,Malgun Gothic,sans-serif;background:#fff;padding:34px 40px;max-width:820px;margin:auto;border:1px solid #D9E0EA;border-radius:6px;color:#1E293B">'
        '<div style="display:flex;justify-content:space-between;align-items:flex-end;border-bottom:3px solid #0A1A33;padding-bottom:14px">'
        '<div style="font-size:30px;font-weight:900;letter-spacing:6px;color:#0A1A33">발 주 서</div>'
        f'<div style="text-align:right;font-size:13px">발주번호 <b>{html.escape(po_no)}</b><br>발주일자 {po["po_date"]}</div></div>'
        '<div style="display:flex;gap:30px;margin:22px 0;font-size:13px;line-height:1.9">'
        f'<div style="flex:1"><b style="color:#1F6FEB">수신 (공급자)</b><br>{html.escape(po["vendor"])} 귀중<br>담당: {html.escape(vm["manager"]) if vm is not None else "-"}<br>연락처: {html.escape(vm["phone"]) if vm is not None else "-"}</div>'
        f'<div style="flex:1"><b style="color:#1F6FEB">발신 (구매자)</b><br>PROCURE-X 주식회사<br>담당: {html.escape(str(po["buyer"]))}<br>납기일: <b>{po["delivery_date"]}</b></div></div>'
        f'<table style="width:100%;border-collapse:collapse"><tr><th {th}>품목코드</th><th {th}>품목명</th><th {th}>수량</th><th {th}>단위</th><th {th}>단가</th><th {th}>금액</th></tr>'
        f'<tr><td {td}>{po["item_code"]}</td><td {td}>{html.escape(po["item_name"])}</td><td {td} align="right">{float(po["qty"]):,.0f}</td>'
        f'<td {td} align="center">{po["unit"]}</td><td {td} align="right">{won(po["unit_price"])}</td><td {td} align="right">{won(supply)}</td></tr></table>'
        '<div style="text-align:right;margin-top:16px;font-size:14px;line-height:2">'
        f'공급가액 {won(supply)}<br>부가세(10%) {won(tax)}<br><b style="font-size:18px;color:#0A1A33">합계 {won(supply + tax)}</b></div>'
        '<div style="display:flex;justify-content:space-between;margin-top:40px;font-size:12px;color:#64748B">'
        '<div>※ 납기 준수 및 검수 기준 충족 부탁드립니다.</div><div>담당 (인) ________ &nbsp;&nbsp; 승인 (인) ________</div></div></div>')


# ─────────────────────────────────────────────────────────────
# 로그인
# ─────────────────────────────────────────────────────────────
def login_view():
    st.markdown("""<style>
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
    [data-testid="stAppViewContainer"] { background: radial-gradient(1100px 600px at 15% 10%, #1F4FA8 0%, transparent 60%), radial-gradient(900px 500px at 90% 95%, #7048E8 0%, transparent 55%), #0A1A33; }
    [data-testid="stHeader"] { background: transparent; }
    .lg-brand { font-size: 40px; font-weight: 900; color: #fff; letter-spacing: 2px; text-align: center; margin-top: 40px; }
    .lg-brand span { color: #F5B301; }
    .lg-sub { text-align: center; color: rgba(255,255,255,.65); letter-spacing: 4px; font-size: 11px; margin-bottom: 22px; }
    div[data-testid="stForm"] label p { color: #0A1A33 !important; font-weight: 700; }
    [data-testid="stExpander"] { background: rgba(255,255,255,.96); border-radius: 14px; border: none; }
    </style>""", unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1.1, 1])
    with mid:
        st.markdown('<div class="lg-brand">PROCURE<span>-X</span></div><div class="lg-sub">ENTERPRISE PROCUREMENT SUITE</div>', unsafe_allow_html=True)
        with st.form("login"):
            uid = st.text_input("아이디", placeholder="예: admin")
            pw = st.text_input("비밀번호", type="password", placeholder="데모 비밀번호: 1234")
            ok = st.form_submit_button("로그인")
        if ok:
            r = q("SELECT * FROM users WHERE username=? AND pw=?", (uid.strip(), hp(pw)))
            if r.empty:
                st.error("아이디 또는 비밀번호가 올바르지 않습니다.")
            else:
                st.session_state["auth"] = {k: (v if isinstance(v, str) else int(v)) for k, v in r.iloc[0].to_dict().items()}
                log("로그인", detail=r.iloc[0]["role"])
                st.rerun()
        with st.expander("🔑 데모 계정 안내 (비밀번호는 모두 1234)"):
            demo = pd.DataFrame([(u, n, r, d) for u, n, r, d in USERS], columns=["아이디", "이름", "역할", "부서"])
            show(demo)


# ─────────────────────────────────────────────────────────────
# 페이지: 대시보드
# ─────────────────────────────────────────────────────────────
def page_dashboard():
    u = me()
    pr, po, gr = q("SELECT * FROM pr"), q("SELECT * FROM po"), q("SELECT * FROM gr")
    bt = dept_budget_table()
    vs = vendor_scores()
    od = overdue_po()
    ym = TODAY.strftime("%Y-%m")
    pm = (TODAY.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    ytd = po[po["po_date"].str[:4] == str(YEAR)]["amount"].sum() if len(po) else 0
    mamt = po[po["po_date"].str[:7] == ym]["amount"].sum() if len(po) else 0
    pamt = po[po["po_date"].str[:7] == pm]["amount"].sum() if len(po) else 0
    pending = pr[pr["status"] == "결재중"]
    oldest = max([(TODAY - dt.date.fromisoformat(s)).days for s in pending["req_date"]] or [0])
    rate = gr["pass_qty"].sum() / gr["recv_qty"].sum() * 100 if len(gr) and gr["recv_qty"].sum() else 0
    bu = bt["used"].sum() / bt["budget"].sum() * 100 if len(bt) else 0
    todo = todo_counts(u)

    st.markdown(
        f'<div class="hero"><div class="h1">안녕하세요, {html.escape(u["name"])}님 👋</div>'
        f'<div class="p">오늘의 구매 현황을 한눈에 확인하세요. 모든 처리 내역은 감사로그에 기록됩니다.</div>'
        f'<div class="chips"><span>📅 {TODAY.strftime("%Y년 %m월 %d일")}</span><span>👤 {html.escape(u["role"])} · {html.escape(u["dept"])}</span>'
        f'<span>⏳ 결재 대기 {len(pending)}건</span><span>🚨 납기 지연 {len(od)}건</span>'
        + (f'<span>🔔 내 처리 대기 {sum(todo.values())}건</span>' if todo else "") + "</div></div>", unsafe_allow_html=True)

    c = st.columns(6)
    kpi(c[0], BLUE, "연간 발주금액 (YTD)", won_s(ytd), f"발주 {int((po['po_date'].str[:4] == str(YEAR)).sum()) if len(po) else 0}건", "💰")
    kpi(c[1], VIOLET, "이번 달 발주", won_s(mamt), "전월 대비", "📦", delta_chip(mamt, pamt))
    kpi(c[2], GOLD, "결재 대기", f"{len(pending)}건", f"최장 대기 {oldest}일", "⏳")
    kpi(c[3], RED, "납기 지연", f"{len(od)}건", "입고 미완료 · 납기 초과", "🚨")
    kpi(c[4], TEAL, "검수 합격률", f"{rate:.1f}%", "수량 기준", "✅")
    kpi(c[5], ORANGE, "예산 소진율", f"{bu:.0f}%", f"총예산 {won_s(bt['budget'].sum())}", "📊")
    st.write("")

    n_ap = int((pr["status"] == "승인").sum())
    open_po = po[po["status"] != "입고완료"]
    done_ytd = int(((po["status"] == "입고완료") & (po["po_date"].str[:4] == str(YEAR))).sum()) if len(po) else 0
    st.markdown(
        '<div class="pipe">'
        f'<div class="st"><div class="t">① 결재 진행</div><div class="n">{len(pending)}</div><div class="s">{won_s(pending["amount"].sum())} 대기</div></div><div class="arr">›</div>'
        f'<div class="st"><div class="t">② 발주 대기</div><div class="n">{n_ap}</div><div class="s">결재 완료 · 발주 전</div></div><div class="arr">›</div>'
        f'<div class="st"><div class="t">③ 입고 대기</div><div class="n">{len(open_po)}</div><div class="s">{won_s(open_po["amount"].sum() if len(open_po) else 0)} 진행</div></div><div class="arr">›</div>'
        f'<div class="st"><div class="t">④ 입고 완료 (YTD)</div><div class="n">{done_ytd}</div><div class="s">검수까지 종료</div></div></div>',
        unsafe_allow_html=True)

    l, r = st.columns([3, 2])
    with l:
        card_title("📈 월별 발주금액 · 누적 추이")
        m = monthly_spend(po)
        fig = go.Figure()
        fig.add_bar(x=m["month"], y=m["amount"] / 1e6, name="월 발주금액(백만원)", marker_color=BLUE)
        fig.add_scatter(x=m["month"], y=m["cum"] / 1e6, name="누적(백만원)", yaxis="y2", mode="lines+markers", line=dict(color=GOLD, width=3))
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
        chart(style_fig(fig))
    with r:
        card_title("🧩 품목 분류별 발주 비중")
        if len(po):
            cat = po.groupby("category", as_index=False)["amount"].sum()
            fig = px.pie(cat, names="category", values="amount", hole=0.6,
                         color_discrete_sequence=[NAVY, BLUE, GOLD, TEAL, VIOLET, ORANGE])
            chart(style_fig(fig))

    l, r = st.columns([3, 2])
    with l:
        card_title("💰 부서별 예산 집행 현황")
        t = bt.sort_values("rate")
        colors = [RED if x >= 90 else (ORANGE if x >= 75 else BLUE) for x in t["rate"]]
        fig = go.Figure()
        fig.add_bar(y=t["dept"], x=t["used"] / 1e6, orientation="h", name="집행(백만원)", marker_color=colors,
                    text=[f"{x:.0f}%" for x in t["rate"]], textposition="inside")
        fig.add_bar(y=t["dept"], x=t["remain"].clip(lower=0) / 1e6, orientation="h", name="잔여(백만원)", marker_color="#E2E8F0")
        fig.update_layout(barmode="stack")
        chart(style_fig(fig))
    with r:
        card_title("🏅 거래처 종합점수 (납기 50% + 품질 50%)")
        if len(vs):
            gc = {"A": TEAL, "B": BLUE, "C": RED}
            fig = go.Figure(go.Bar(x=vs["vendor"], y=vs["score"], marker_color=[gc[g] for g in vs["grade"]],
                                   text=[f"{s:.1f}" for s in vs["score"]], textposition="outside"))
            fig.update_yaxes(range=[max(0, vs["score"].min() - 12), 104])
            chart(style_fig(fig))

    l, r = st.columns([3, 2])
    with l:
        card_title("🚨 납기 지연 발주 (즉시 조치 필요)")
        if len(od):
            v = od.assign(지연일=od["days"].map(lambda d: f"D+{d}"), 상태="지연")[["po_no", "vendor", "item_name", "delivery_date", "지연일", "상태"]]
            show(v, rename={"po_no": "발주번호", "vendor": "거래처", "item_name": "품목", "delivery_date": "납기일"}, pills=("상태",))
        else:
            st.success("납기 지연 건이 없습니다. 🎉")
        card_title("💡 Smart Insights")
        rows = []
        if pamt:
            rows.append(("📈", f"이번 달 발주금액은 전월 대비 <b>{(mamt / pamt - 1) * 100:+.1f}%</b> ({won_s(mamt)}) 입니다."))
        if len(od):
            worst = od["vendor"].value_counts().idxmax()
            rows.append(("🚨", f"납기 지연 <b>{len(od)}건</b> 중 <b>{html.escape(worst)}</b> 건이 가장 많습니다. 독촉 및 대체 소싱을 검토하세요."))
        hot = bt.sort_values("rate", ascending=False).iloc[0]
        rows.append(("💰", f"<b>{html.escape(hot['dept'])}</b> 예산 소진율이 <b>{hot['rate']:.0f}%</b> 입니다 (잔여 {won_s(hot['remain'])})."))
        if len(vs):
            lo = vs.sort_values("score").iloc[0]
            rows.append(("🏅", f"거래처 평가 최하위는 <b>{html.escape(lo['vendor'])}</b> (점수 {lo['score']:.1f}, 등급 {lo['grade']}) 입니다."))
        if oldest >= 3:
            rows.append(("⏳", f"결재 최장 대기 <b>{oldest}일</b> — 결재 지연이 리드타임에 영향을 줄 수 있습니다."))
        st.markdown('<div class="ins">' + "".join(f'<div class="row"><div class="ic">{i}</div><div>{t}</div></div>' for i, t in rows) + "</div>",
                    unsafe_allow_html=True)
    with r:
        card_title("🕘 최근 활동")
        a = q("SELECT ts, user, action, ref FROM audit ORDER BY ts DESC, id DESC LIMIT 9")
        a["ts"] = a["ts"].str[5:16]
        show(a, rename={"ts": "일시", "user": "사용자", "action": "활동", "ref": "문서"})


# ─────────────────────────────────────────────────────────────
# 페이지: 구매요청
# ─────────────────────────────────────────────────────────────
def page_pr():
    header("구매요청", "품목을 요청하면 금액에 따라 결재선이 자동 지정되고 부서 예산이 실시간 점검됩니다.", step=0)
    u = me()
    items = q("SELECT * FROM items ORDER BY code")
    ver = st.session_state.setdefault("pr_ver", 0)
    k = lambda s: f"{s}_{ver}"
    c1, c2, c3, c4 = st.columns(4)
    requester = c1.text_input("요청자", value=u["name"], key=k("pr_req"))
    dept = c2.selectbox("요청부서", DEPTS, index=DEPTS.index(u["dept"]) if u["dept"] in DEPTS else 0, key=k("pr_dept"))
    need = c3.date_input("필요일", value=TODAY + dt.timedelta(days=14), min_value=TODAY, key=k("pr_need"))
    urgency = c4.selectbox("긴급도", ["일반", "긴급", "매우긴급"], key=k("pr_urg"))
    c5, c6, c7 = st.columns([2, 1, 2])
    label = c5.selectbox("품목", items["code"] + " | " + items["name"], key=k("pr_item"))
    qty = c6.number_input("수량", min_value=1, value=1, step=1, key=k("pr_qty"))
    reason = c7.text_input("요청사유 (필수)", key=k("pr_reason"))

    code = label.split(" | ")[0]
    it = items[items["code"] == code].iloc[0]
    amount = float(qty) * float(it["price"])
    line = approval_line(amount)
    remain = dept_remaining(dept)
    over = amount > remain
    st.markdown(
        '<div class="mini">'
        f'<div><small>단가 · 주거래처</small><b>{won(it["price"])}</b> · {html.escape(it["vendor"])}</div>'
        f'<div><small>예상금액</small><b>{won(amount)}</b></div>'
        f'<div><small>자동 결재선</small><b>{" → ".join(line)}</b></div>'
        f'<div style="border-top:3px solid {RED if over else TEAL}"><small>{html.escape(dept)} 잔여예산</small><b style="color:{RED if over else TEAL}">{won(remain)}</b>{" · 예산 초과" if over else ""}</div></div>',
        unsafe_allow_html=True)

    if st.button("📨 구매요청 등록"):
        if not reason.strip():
            st.error("요청사유를 입력해 주세요.")
        elif over:
            st.error("부서 잔여예산을 초과하여 요청할 수 없습니다. 수량을 조정하거나 예산 조정을 요청하세요.")
        else:
            no = next_no("PR", "pr", "pr_no")
            stmts = [("INSERT INTO pr VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (no, str(TODAY), requester, dept, code, str(it["name"]), str(it["category"]), float(qty), str(it["unit"]),
                       float(it["price"]), amount, str(need), urgency, reason.strip(), "결재중", 1, len(line)))]
            for i, role in enumerate(line, start=1):
                stmts.append(("INSERT INTO approvals(pr_no,step,role,approver,decision,decided_at,note) VALUES(?,?,?,?,?,?,?)",
                              (no, i, role, None, "대기", None, "")))
            run_many(stmts)
            log("구매요청 등록", no, f"{it['name']} x{int(qty):,} / {won(amount)}")
            st.session_state["pr_ver"] = ver + 1
            flash(f"구매요청 {no} 등록 완료 · 결재선: {' → '.join(line)}")
            st.rerun()

    card_title("구매요청 현황")
    where = "WHERE requester=?" if u["role"] == "요청자" else ""
    df = q("SELECT pr_no, req_date, requester, dept, item_name, qty, amount, urgency, status, "
           "(SELECT role FROM approvals a WHERE a.pr_no=pr.pr_no AND a.step=pr.cur_step) AS cur_role "
           f"FROM pr {where} ORDER BY pr_no DESC LIMIT 60", (u["name"],) if where else ())
    df["cur_role"] = [("대기: " + r) if s == "결재중" else "-" for r, s in zip(df["cur_role"], df["status"])]
    show(df, rename={"pr_no": "요청번호", "req_date": "요청일", "requester": "요청자", "dept": "부서", "item_name": "품목", "qty": "수량",
                     "amount": "예상금액", "urgency": "긴급도", "status": "상태", "cur_role": "결재현황"},
         pills=("urgency", "status"), money=("amount",), num=("qty",))


# ─────────────────────────────────────────────────────────────
# 페이지: 결재함
# ─────────────────────────────────────────────────────────────
def page_approval():
    header("결재함", "금액별 다단계 결재선에 따라 요청을 승인하거나 반려합니다.", step=1)
    u = me()
    role = u["role"]
    t1, t2 = st.tabs(["⏳ 결재 대기", "📜 처리 내역"])
    with t1:
        sql = ("SELECT p.pr_no, p.req_date, p.requester, p.dept, p.item_name, p.qty, p.amount, p.urgency, p.reason, p.cur_step, p.total_steps, a.role AS need_role "
               "FROM pr p JOIN approvals a ON a.pr_no=p.pr_no AND a.step=p.cur_step WHERE p.status='결재중' AND a.decision='대기'")
        df = q(sql + (" AND a.role=?" if role != "관리자" else "") + " ORDER BY p.req_date", (role,) if role != "관리자" else ())
        if df.empty:
            st.success("결재 대기 중인 요청이 없습니다. 🎉")
        else:
            ls = line_strings(df["pr_no"].tolist())
            v = df.assign(line=df["pr_no"].map(ls))[["pr_no", "req_date", "requester", "dept", "item_name", "qty", "amount", "urgency", "line", "need_role"]]
            show(v, rename={"pr_no": "요청번호", "req_date": "요청일", "requester": "요청자", "dept": "부서", "item_name": "품목", "qty": "수량",
                            "amount": "예상금액", "urgency": "긴급도", "line": "결재선", "need_role": "현재단계"},
                 pills=("urgency", "need_role"), money=("amount",), num=("qty",))
            sel = st.selectbox("결재할 요청", df["pr_no"] + " | " + df["item_name"] + " (" + df["requester"] + ")")
            r = df[df["pr_no"] == sel.split(" | ")[0]].iloc[0]
            st.markdown(
                '<div class="mini">'
                f'<div><small>요청자 · 부서</small><b>{html.escape(r["requester"])}</b> · {html.escape(r["dept"])}</div>'
                f'<div><small>품목 / 수량</small><b>{html.escape(r["item_name"])}</b> × {float(r["qty"]):,.0f}</div>'
                f'<div><small>예상금액</small><b>{won(r["amount"])}</b></div>'
                f'<div><small>요청사유</small><b>{html.escape(str(r["reason"]))}</b></div></div>', unsafe_allow_html=True)
            note = st.text_input("결재 의견 (반려 시 필수)")
            b1, b2, _ = st.columns([1, 1, 4])
            ap, rj = b1.button("✔️ 승인"), b2.button("✖️ 반려")
            if ap or rj:
                if r["requester"] == u["name"]:
                    st.error("본인이 요청한 건은 결재할 수 없습니다.")
                elif rj and not note.strip():
                    st.error("반려 사유를 입력해 주세요.")
                else:
                    decide(r["pr_no"], ap, note.strip(), u)
                    flash(f"{r['pr_no']} {'승인' if ap else '반려'} 처리되었습니다.")
                    st.rerun()
    with t2:
        h = q("SELECT a.decided_at, a.pr_no, a.role, a.approver, a.decision, a.note, p.item_name, p.amount FROM approvals a JOIN pr p ON p.pr_no=a.pr_no "
              "WHERE a.decision!='대기'" + ("" if role == "관리자" else " AND a.approver=?") + " ORDER BY a.decided_at DESC, a.id DESC LIMIT 60",
              () if role == "관리자" else (u["name"],))
        show(h, rename={"decided_at": "처리일", "pr_no": "요청번호", "role": "단계", "approver": "결재자", "decision": "결과", "note": "의견",
                        "item_name": "품목", "amount": "금액"}, pills=("decision", "role"), money=("amount",))


# ─────────────────────────────────────────────────────────────
# 페이지: 발주관리
# ─────────────────────────────────────────────────────────────
def page_po():
    header("발주관리", "결재가 완료된 요청을 발주하고, 발주서를 출력합니다.", step=2)
    u = me()
    t1, t2, t3 = st.tabs(["📦 발주 등록", "📋 발주 내역", "🖨️ 발주서 출력"])
    with t1:
        ready = q("SELECT * FROM pr WHERE status='승인' ORDER BY pr_no")
        if ready.empty:
            st.info("발주 대기 중인 요청이 없습니다.")
        else:
            vendors = q("SELECT name FROM vendors ORDER BY name")["name"].tolist()
            items = q("SELECT code, vendor FROM items").set_index("code")
            sel = st.selectbox("결재 완료 요청", ready["pr_no"] + " | " + ready["item_name"] + " (" + ready["dept"] + ")")
            pr_no = sel.split(" | ")[0]
            row = ready[ready["pr_no"] == pr_no].iloc[0]
            dv = items["vendor"].get(row["item_code"], vendors[0])
            c1, c2, c3 = st.columns(3)
            vendor = c1.selectbox("거래처", vendors, index=vendors.index(dv) if dv in vendors else 0, key=f"po_v_{pr_no}")
            deliv = c2.date_input("납기일", value=max(dt.date.fromisoformat(row["need_date"]), TODAY), min_value=TODAY, key=f"po_d_{pr_no}")
            qty = c3.number_input("발주수량", min_value=1.0, value=float(row["qty"]), key=f"po_q_{pr_no}")
            c4, c5, c6 = st.columns(3)
            price = c4.number_input("발주단가(₩)", min_value=0.0, value=float(row["est_price"]), key=f"po_p_{pr_no}")
            amt = qty * price
            var = (amt / float(row["amount"]) - 1) * 100 if float(row["amount"]) else 0
            c5.metric("발주금액", won(amt))
            c6.metric("요청 대비 차이", f"{var:+.1f}%")
            if var > 10:
                st.warning("발주금액이 요청 예상금액보다 10% 이상 높습니다. 재결재 또는 사유 기록을 검토하세요.")
            if st.button("📦 발주 확정"):
                no = next_no("PO", "po", "po_no")
                run_many([("INSERT INTO po VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (no, pr_no, str(TODAY), vendor, row["item_code"], row["item_name"], row["category"], float(qty), row["unit"],
                            float(price), float(amt), str(deliv), "발주", u["name"])),
                          ("UPDATE pr SET status='발주완료' WHERE pr_no=?", (pr_no,))])
                log("발주 확정", no, f"{vendor} / {won(amt)}")
                flash(f"발주서 {no} 생성 완료")
                st.rerun()
    with t2:
        po = q("SELECT po_no, po_date, vendor, item_name, qty, unit_price, amount, delivery_date, status FROM po ORDER BY po_no DESC")
        flt = st.multiselect("상태 필터", ["발주", "부분입고", "입고완료"], default=["발주", "부분입고"])
        v = po[po["status"].isin(flt)] if flt else po
        show(v, rename={"po_no": "발주번호", "po_date": "발주일", "vendor": "거래처", "item_name": "품목", "qty": "수량",
                        "unit_price": "단가", "amount": "금액", "delivery_date": "납기일", "status": "상태"},
             pills=("status",), money=("unit_price", "amount"), num=("qty",))
        st.download_button("⬇️ 발주내역 CSV", po.to_csv(index=False).encode("utf-8-sig"), "po_list.csv", "text/csv")
    with t3:
        po = q("SELECT po_no, vendor, item_name FROM po ORDER BY po_no DESC LIMIT 60")
        if po.empty:
            st.info("출력할 발주가 없습니다.")
        else:
            sel = st.selectbox("발주서 선택", po["po_no"] + " | " + po["vendor"] + " | " + po["item_name"])
            no = sel.split(" | ")[0]
            doc = po_document(no)
            st.markdown(doc, unsafe_allow_html=True)
            full = f'<!doctype html><html><head><meta charset="utf-8"><title>{no}</title></head><body style="background:#fff;margin:20px">{doc}</body></html>'
            st.download_button("⬇️ 발주서 다운로드 (HTML → 인쇄/PDF 저장)", full.encode("utf-8"), f"{no}.html", "text/html")


# ─────────────────────────────────────────────────────────────
# 페이지: 입고검수
# ─────────────────────────────────────────────────────────────
def page_gr():
    header("입고검수", "납품 물품의 수량·품질을 검수하고 입고 처리합니다. 분할 입고와 불량 유형을 기록합니다.", step=3)
    u = me()
    po = q("SELECT p.*, COALESCE((SELECT SUM(pass_qty) FROM gr WHERE gr.po_no=p.po_no),0) AS got FROM po p WHERE p.status!='입고완료' ORDER BY p.delivery_date")
    if po.empty:
        st.success("입고 대기 중인 발주가 없습니다. 🎉")
    else:
        po["remain"] = po["qty"] - po["got"]
        po["dday"] = po["delivery_date"].map(lambda s: (dt.date.fromisoformat(s) - TODAY).days)
        po["납기"] = po["dday"].map(lambda d: "지연" if d < 0 else ("주의" if d <= 3 else "정상"))
        card_title("입고 대기 발주")
        show(po[["po_no", "vendor", "item_name", "qty", "got", "remain", "delivery_date", "납기", "status"]],
             rename={"po_no": "발주번호", "vendor": "거래처", "item_name": "품목", "qty": "발주수량", "got": "합격입고", "remain": "잔량",
                     "delivery_date": "납기일", "status": "상태"}, pills=("납기", "status"), num=("qty", "got", "remain"))
        ver = st.session_state.setdefault("gr_ver", 0)
        sel = st.selectbox("검수할 발주", po["po_no"] + " | " + po["vendor"] + " | " + po["item_name"])
        po_no = sel.split(" | ")[0]
        row = po[po["po_no"] == po_no].iloc[0]
        k = lambda s: f"{s}_{po_no}_{ver}"
        remain = float(row["remain"])
        c1, c2, c3 = st.columns(3)
        recv = c1.number_input("납품(수령) 수량", min_value=0.0, value=remain, key=k("recv"))
        passq = c2.number_input("합격 수량", min_value=0.0, value=remain, key=k("pass"))
        failq = c3.number_input("불합격 수량", min_value=0.0, value=0.0, key=k("fail"))
        c4, c5, c6 = st.columns([1, 1, 2])
        insp = c4.text_input("검수자", value=u["name"], key=k("insp"))
        defect = c5.selectbox("불량 유형", ["해당없음"] + DEFECTS, key=k("def"))
        note = c6.text_input("검수 의견", key=k("note"))
        if st.button("🔍 검수 완료 처리"):
            if abs(recv - (passq + failq)) > 1e-9:
                st.error("납품수량 = 합격수량 + 불합격수량 이어야 합니다.")
            elif passq > remain:
                st.error(f"합격수량이 발주 잔량({remain:,.0f})을 초과할 수 없습니다.")
            elif failq > 0 and defect == "해당없음":
                st.error("불합격 수량이 있으면 불량 유형을 선택해 주세요.")
            else:
                result = "합격" if failq == 0 else ("불합격" if passq == 0 else "부분합격")
                total = float(row["got"]) + passq
                new = "입고완료" if total >= float(row["qty"]) else ("부분입고" if total > 0 else "발주")
                run_many([("INSERT INTO gr(po_no,gr_date,recv_qty,pass_qty,fail_qty,inspector,result,defect,note) VALUES(?,?,?,?,?,?,?,?,?)",
                           (po_no, str(TODAY), recv, passq, failq, insp, result, "" if defect == "해당없음" else defect, note)),
                          ("UPDATE po SET status=? WHERE po_no=?", (new, po_no))])
                log("입고검수", po_no, f"{result} (합격 {passq:,.0f}/{recv:,.0f}) → {new}")
                st.session_state["gr_ver"] = ver + 1
                flash(f"{po_no} 검수 {result} → 발주상태 [{new}]")
                st.rerun()
    card_title("검수 이력")
    g = q("SELECT gr_date, po_no, recv_qty, pass_qty, fail_qty, result, defect, inspector, note FROM gr ORDER BY gr_date DESC, id DESC LIMIT 60")
    show(g, rename={"gr_date": "검수일", "po_no": "발주번호", "recv_qty": "납품", "pass_qty": "합격", "fail_qty": "불합격", "result": "결과",
                    "defect": "불량유형", "inspector": "검수자", "note": "비고"}, pills=("result",), num=("recv_qty", "pass_qty", "fail_qty"))


# ─────────────────────────────────────────────────────────────
# 페이지: 프로세스추적
# ─────────────────────────────────────────────────────────────
def page_trace():
    header("프로세스추적", "요청 → 결재 → 발주 → 입고까지 문서 한 건의 전 과정을 타임라인으로 추적합니다.", step=4)
    prs = q("SELECT pr_no, item_name, requester FROM pr ORDER BY pr_no DESC LIMIT 150")
    sel = st.selectbox("추적할 구매요청", prs["pr_no"] + " | " + prs["item_name"] + " (" + prs["requester"] + ")")
    no = sel.split(" | ")[0]
    pr = q("SELECT * FROM pr WHERE pr_no=?", (no,)).iloc[0]
    ap = q("SELECT * FROM approvals WHERE pr_no=? ORDER BY step", (no,))
    po = q("SELECT * FROM po WHERE pr_no=?", (no,))
    steps, now_set = [("요청", str(pr["req_date"]), "done")], False
    for _, a in ap.iterrows():
        if a["decision"] == "승인":
            steps.append((f'{a["role"]} 승인', str(a["decided_at"]), "done"))
        elif a["decision"] == "반려":
            steps.append((f'{a["role"]} 반려', str(a["decided_at"]), "bad"))
        else:
            st_ = "now" if (pr["status"] == "결재중" and not now_set) else "todo"
            now_set = now_set or st_ == "now"
            steps.append((f'{a["role"]} 결재', "대기 중" if st_ == "now" else "", st_))
    if len(po):
        p = po.iloc[0]
        gr = q("SELECT MAX(gr_date) AS d FROM gr WHERE po_no=?", (p["po_no"],))
        last = gr["d"][0] if gr["d"][0] else ""
        steps.append(("발주", str(p["po_date"]), "done"))
        steps.append(("입고·검수", last if p["status"] == "입고완료" else "진행 중", "done" if p["status"] == "입고완료" else "now"))
        steps.append(("완료", last if p["status"] == "입고완료" else "", "done" if p["status"] == "입고완료" else "todo"))
    else:
        steps.append(("발주", "대기 중" if pr["status"] == "승인" else "", "now" if pr["status"] == "승인" else "todo"))
        steps.append(("입고·검수", "", "todo"))
        steps.append(("완료", "", "todo"))
    icon = {"done": "✓", "now": "●", "bad": "✕", "todo": "·"}
    st.markdown('<div class="tl">' + "".join(
        f'<div class="s {s}"><div class="dot">{icon[s]}</div><div class="lbl">{html.escape(l)}</div><div class="dt">{html.escape(d)}</div></div>'
        for l, d, s in steps) + "</div>", unsafe_allow_html=True)
    st.markdown(
        '<div class="mini">'
        f'<div><small>품목 / 수량</small><b>{html.escape(pr["item_name"])}</b> × {float(pr["qty"]):,.0f}</div>'
        f'<div><small>예상금액</small><b>{won(pr["amount"])}</b></div>'
        f'<div><small>요청부서</small><b>{html.escape(pr["dept"])}</b></div>'
        f'<div><small>현재 상태</small>{pill(pr["status"])}</div></div>', unsafe_allow_html=True)
    card_title("결재 이력")
    show(ap[["step", "role", "approver", "decision", "decided_at", "note"]],
         rename={"step": "단계", "role": "역할", "approver": "결재자", "decision": "결과", "decided_at": "처리일", "note": "의견"}, pills=("decision", "role"))
    if len(po):
        card_title("발주 · 입고 이력")
        show(po[["po_no", "vendor", "qty", "unit_price", "amount", "delivery_date", "status"]],
             rename={"po_no": "발주번호", "vendor": "거래처", "qty": "수량", "unit_price": "단가", "amount": "금액", "delivery_date": "납기일", "status": "상태"},
             pills=("status",), money=("unit_price", "amount"), num=("qty",))
        g = q("SELECT gr_date, recv_qty, pass_qty, fail_qty, result, defect, note FROM gr WHERE po_no=? ORDER BY id", (po.iloc[0]["po_no"],))
        show(g, rename={"gr_date": "검수일", "recv_qty": "납품", "pass_qty": "합격", "fail_qty": "불합격", "result": "결과", "defect": "불량유형", "note": "비고"},
             pills=("result",), num=("recv_qty", "pass_qty", "fail_qty"), empty="아직 입고된 내역이 없습니다.")


# ─────────────────────────────────────────────────────────────
# 페이지: 거래처평가
# ─────────────────────────────────────────────────────────────
def page_vendor():
    header("거래처평가", "납기 준수율과 품질(합격률)을 기반으로 거래처를 자동 평가합니다. (A ≥ 95 · B ≥ 88 · C < 88)")
    vs = vendor_scores()
    if vs.empty:
        st.info("평가할 데이터가 없습니다.")
        return
    l, r = st.columns([3, 2])
    with l:
        card_title("납기 준수율 × 품질 매트릭스 (버블 크기 = 발주금액)")
        fig = px.scatter(vs, x="on_time", y="quality", size="amount", color="grade", text="vendor", size_max=60,
                         color_discrete_map={"A": TEAL, "B": BLUE, "C": RED})
        fig.update_traces(textposition="top center")
        fig.update_xaxes(title="납기 준수율(%)")
        fig.update_yaxes(title="품질 합격률(%)")
        chart(style_fig(fig, 380))
    with r:
        card_title("등급 분포")
        cnt = vs["grade"].value_counts().reindex(["A", "B", "C"]).fillna(0)
        fig = go.Figure(go.Bar(x=cnt.index, y=cnt.values, marker_color=[TEAL, BLUE, RED], text=cnt.values.astype(int), textposition="outside"))
        chart(style_fig(fig, 380))
    card_title("거래처 평가표")
    v = vs.assign(on_time=vs["on_time"].map(lambda x: f"{x:.1f}%"), quality=vs["quality"].map(lambda x: f"{x:.1f}%"),
                  score=vs["score"].map(lambda x: f"{x:.1f}"))
    show(v, rename={"vendor": "거래처", "n_po": "발주건수", "amount": "발주금액", "on_time": "납기준수율", "quality": "품질합격률", "score": "종합점수", "grade": "등급"},
         pills=("grade",), money=("amount",), num=("n_po",))


# ─────────────────────────────────────────────────────────────
# 페이지: 예산관리
# ─────────────────────────────────────────────────────────────
def page_budget():
    header("예산관리", f"{YEAR}년 부서별 예산 편성·집행 현황을 관리합니다. 구매요청 시 잔여예산이 자동 통제됩니다.")
    u = me()
    t1, t2, t3 = st.tabs(["💰 예산 현황", "🔥 월별 집행 히트맵", "✏️ 예산 조정"])
    bt = dept_budget_table()
    with t1:
        v = bt.assign(bar=bt["rate"].map(pbar))[["dept", "budget", "used", "remain", "bar"]]
        show(v, rename={"dept": "부서", "budget": "편성예산", "used": "집행(요청 포함)", "remain": "잔여예산", "bar": "소진율"},
             money=("budget", "used", "remain"), raw=("bar",))
        st.markdown(
            f'<div class="mini"><div><small>총 편성예산</small><b>{won(bt["budget"].sum())}</b></div>'
            f'<div><small>총 집행</small><b>{won(bt["used"].sum())}</b></div>'
            f'<div><small>총 잔여</small><b>{won(bt["remain"].sum())}</b></div></div>', unsafe_allow_html=True)
    with t2:
        pr = q("SELECT dept, substr(req_date,1,7) AS m, SUM(amount) AS a FROM pr WHERE substr(req_date,1,4)=? AND status!='반려' GROUP BY dept, m", (str(YEAR),))
        if pr.empty:
            st.info("집행 데이터가 없습니다.")
        else:
            pv = pr.pivot_table(index="dept", columns="m", values="a", aggfunc="sum").fillna(0)
            fig = go.Figure(go.Heatmap(z=(pv.values / 1e6), x=list(pv.columns), y=list(pv.index), colorscale="Blues",
                                       colorbar=dict(title="백만원")))
            chart(style_fig(fig, 360))
    with t3:
        if u["role"] not in ("대표", "관리자"):
            st.info("예산 조정은 대표 또는 관리자만 할 수 있습니다.")
        else:
            c1, c2 = st.columns(2)
            dept = c1.selectbox("부서", bt["dept"].tolist())
            cur = bt[bt["dept"] == dept].iloc[0]
            new = c2.number_input("변경 예산(₩)", min_value=0.0, value=float(cur["budget"]), step=1_000_000.0)
            if st.button("💾 예산 변경 저장"):
                if new < float(cur["used"]):
                    st.error(f"변경 예산이 이미 집행된 금액({won(cur['used'])})보다 작을 수 없습니다.")
                else:
                    run("UPDATE budgets SET amount=? WHERE dept=? AND year=?", (float(new), dept, YEAR))
                    log("예산 조정", dept, f"{won(cur['budget'])} → {won(new)}")
                    flash(f"{dept} 예산이 조정되었습니다.")
                    st.rerun()


# ─────────────────────────────────────────────────────────────
# 페이지: 감사로그
# ─────────────────────────────────────────────────────────────
def page_audit():
    header("감사로그", "모든 업무 처리 내역이 사용자·일시와 함께 자동 기록됩니다. (내부통제 · 감사 대응)")
    c1, c2 = st.columns([2, 1])
    kw = c1.text_input("🔎 검색 (사용자/활동/문서번호)")
    n = c2.selectbox("표시 건수", [100, 300, 1000], index=0)
    a = q("SELECT ts, user, role, action, ref, detail FROM audit ORDER BY ts DESC, id DESC LIMIT ?", (n,))
    if kw:
        a = a[a.astype(str).apply(lambda s: s.str.contains(kw, case=False, na=False)).any(axis=1)]
    show(a, rename={"ts": "일시", "user": "사용자", "role": "역할", "action": "활동", "ref": "문서", "detail": "상세"}, pills=("role",), maxrows=1000)
    st.download_button("⬇️ 감사로그 CSV", a.to_csv(index=False).encode("utf-8-sig"), "audit_log.csv", "text/csv")


# ─────────────────────────────────────────────────────────────
# 페이지: 기준정보
# ─────────────────────────────────────────────────────────────
def page_master():
    header("기준정보", "거래처·품목 마스터를 관리합니다.")
    u = me()
    tabs = st.tabs(["🏭 거래처", "📦 품목"] + (["🛠️ 시스템"] if u["role"] == "관리자" else []))
    with tabs[0]:
        with st.form("v_form", clear_on_submit=True):
            c = st.columns(5)
            n, m, p, e, cat = c[0].text_input("거래처명"), c[1].text_input("담당자"), c[2].text_input("연락처"), c[3].text_input("이메일"), c[4].text_input("분류")
            if st.form_submit_button("➕ 거래처 추가") and n:
                try:
                    run("INSERT INTO vendors(name,manager,phone,email,category) VALUES(?,?,?,?,?)", (n, m, p, e, cat))
                    log("거래처 등록", n)
                    flash("거래처 등록 완료")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("이미 등록된 거래처입니다.")
        show(q("SELECT name, manager, phone, email, category FROM vendors"),
             rename={"name": "거래처명", "manager": "담당자", "phone": "연락처", "email": "이메일", "category": "분류"})
    with tabs[1]:
        vs = q("SELECT name FROM vendors")["name"].tolist()
        with st.form("i_form", clear_on_submit=True):
            c = st.columns(6)
            code, name, cat = c[0].text_input("품목코드"), c[1].text_input("품목명"), c[2].text_input("분류")
            unit, price, ven = c[3].text_input("단위", value="EA"), c[4].number_input("기준단가", min_value=0.0, step=100.0), c[5].selectbox("주거래처", vs)
            if st.form_submit_button("➕ 품목 추가") and code and name:
                try:
                    run("INSERT INTO items VALUES(?,?,?,?,?,?)", (code, name, cat or "기타", unit, float(price), ven))
                    log("품목 등록", code, name)
                    flash("품목 등록 완료")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("이미 존재하는 품목코드입니다.")
        show(q("SELECT code, name, category, unit, price, vendor FROM items"),
             rename={"code": "코드", "name": "품목명", "category": "분류", "unit": "단위", "price": "기준단가", "vendor": "주거래처"}, money=("price",))
    if u["role"] == "관리자":
        with tabs[2]:
            st.warning("데모 데이터를 초기 상태로 되돌립니다. 모든 입력 내역이 삭제됩니다.")
            if st.checkbox("초기화에 동의합니다") and st.button("♻️ 데모 데이터 초기화"):
                if os.path.exists(DB_PATH):
                    os.remove(DB_PATH)
                init_db()
                flash("데모 데이터가 초기화되었습니다.")
                st.rerun()


PAGES = {"대시보드": page_dashboard, "구매요청": page_pr, "결재함": page_approval, "발주관리": page_po, "입고검수": page_gr,
         "프로세스추적": page_trace, "거래처평가": page_vendor, "예산관리": page_budget, "감사로그": page_audit, "기준정보": page_master}


def main():
    init_db()
    if "auth" not in st.session_state:
        login_view()
        return
    u = me()
    todo = todo_counts(u)
    with st.sidebar:
        st.markdown('<div class="brand">PROCURE<span>-X</span></div><div class="brand-sub">ENTERPRISE SUITE</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="profile"><div class="avatar">{html.escape(u["name"][:1])}</div><div><div class="nm">{html.escape(u["name"])}</div>'
                    f'<div class="rl">{html.escape(u["role"])} · {html.escape(u["dept"])}</div></div></div>', unsafe_allow_html=True)
        st.divider()
        menu = st.radio("메뉴", ROLE_MENU[u["role"]], label_visibility="collapsed",
                        format_func=lambda m: f"{MENUS[m]}  {m}" + (f"   🔴 {todo[m]}" if todo.get(m) else ""))
        st.divider()
        if st.button("로그아웃"):
            log("로그아웃")
            st.session_state.clear()
            st.rerun()
        st.caption("© 2026 PROCURE-X Enterprise · v2.0")
    show_flash()
    PAGES[menu]()


if __name__ == "__main__":
    main()
