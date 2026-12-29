import sqlite3
from pathlib import Path
from datetime import date
from io import BytesIO
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import IsolationForest
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

st.set_page_config(page_title="CARBONIQ", page_icon="🌿", layout="wide")
DB=Path(__file__).parent/"carboniq.db"
EF_E, EF_D = 0.82, 2.68  # Illustrative demo factors only

st.markdown("""

st.markdown("""
<style>
/* Main application */
.stApp {
    background-color: #f5f8f5;
    color: #26332b;
    color-scheme: light;
}

/* Main headings */
h1, h2, h3, h4 {
    color: #176b45 !important;
    font-weight: 700 !important;
}

/* Main page text */
.stApp p,
.stApp li,
.stApp label,
.stApp .stMarkdown {
    color: #26332b;
}

/* Streamlit widget labels */
div[data-testid="stWidgetLabel"] p,
div[data-testid="stWidgetLabel"] label,
.stTextInput label,
.stNumberInput label,
.stSelectbox label,
.stDateInput label {
    color: #26332b !important;
    font-weight: 600 !important;
}

/* Text input fields */
.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea {
    background-color: #ffffff !important;
    color: #26332b !important;
    border: 1px solid #b8cbbd !important;
    border-radius: 8px !important;
}

/* Dropdown fields */
div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #26332b !important;
    border-color: #b8cbbd !important;
}

div[data-baseweb="select"] span {
    color: #26332b !important;
}

/* Dropdown options */
div[role="listbox"],
div[role="option"] {
    background-color: #ffffff !important;
    color: #26332b !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #10452f !important;
}

section[data-testid="stSidebar"] * {
    color: #ffffff !important;
}

/* Sidebar navigation */
section[data-testid="stSidebar"] label {
    font-weight: 600 !important;
}

/* Information messages */
div[data-testid="stAlert"] {
    border-radius: 10px;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background-color: #ffffff !important;
    border: 1px solid #dce9df;
    padding: 14px;
    border-radius: 12px;
}

div[data-testid="stMetric"] label,
div[data-testid="stMetric"] label p {
    color: #475569 !important;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #176b45 !important;
}

/* Data tables */
div[data-testid="stDataFrame"] {
    color: #26332b !important;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button,
button[data-testid="stFormSubmitButton"] {
    background-color: #176b45 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background-color: #10452f !important;
    color: #ffffff !important;
}

/* Captions */
.stApp .stCaption,
.stApp [data-testid="stCaptionContainer"] {
    color: #64748b !important;
}

/* Horizontal separators */
hr {
    border-color: #dce9df !important;
}
</style>
""", unsafe_allow_html=True)

def db():
    return sqlite3.connect(DB)
def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS factories(id INTEGER PRIMARY KEY,name TEXT UNIQUE,location TEXT,sector TEXT);
        CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,factory_id INTEGER,month TEXT,
        electricity REAL CHECK(electricity>=0),diesel REAL CHECK(diesel>=0),
        production REAL CHECK(production>0),UNIQUE(factory_id,month),
        FOREIGN KEY(factory_id) REFERENCES factories(id));
        """)
        if c.execute("SELECT COUNT(*) FROM factories").fetchone()[0]==0:
            c.execute("INSERT INTO factories(name,location,sector) VALUES(?,?,?)",
                      ("GreenTech Manufacturing","Bengaluru, Karnataka","Manufacturing"))
            fid=c.execute("SELECT id FROM factories").fetchone()[0]
            sample=[("2025-01",4900,198,980),("2025-02",5010,200,1000),
            ("2025-03",5150,205,1020),("2025-04",4950,199,995),("2025-05",5100,204,1015),
            ("2025-06",9300,210,1100),("2025-07",5050,201,1010),("2025-08",5120,203,1020),
            ("2025-09",4980,200,1005),("2025-10",4900,196,1000),("2025-11",5200,208,1040),
            ("2025-12",5300,212,1050)]
            c.executemany("INSERT INTO activity(factory_id,month,electricity,diesel,production) VALUES(?,?,?,?,?)",
                          [(fid,*r) for r in sample])
def factories():
    with db() as c: return pd.read_sql_query("SELECT * FROM factories ORDER BY name",c)
def records(fid):
    with db() as c: d=pd.read_sql_query("SELECT * FROM activity WHERE factory_id=? ORDER BY month",c,params=(int(fid),))
    if not d.empty:
        d["electricity_kg"]=d.electricity*EF_E
        d["diesel_kg"]=d.diesel*EF_D
        d["co2e_kg"]=d.electricity_kg+d.diesel_kg
        d["intensity"]=d.co2e_kg/d.production
    return d
def pdf_report(d,name):
    b=BytesIO(); doc=SimpleDocTemplate(b,pagesize=A4); s=getSampleStyleSheet()
    story=[Paragraph("CARBONIQ - Emissions Summary",s["Title"]),Spacer(1,8),
    Paragraph(f"Factory: {name} | DEMONSTRATION DATA",s["Normal"]),Spacer(1,12),
    Paragraph(f"Total estimated emissions: {d.co2e_kg.sum():,.2f} kg CO2e",s["Heading2"])]
    rows=[["Month","Electricity kWh","Diesel L","Production","CO2e kg"]]
    rows += [[r.month,f"{r.electricity:,.0f}",f"{r.diesel:,.0f}",f"{r.production:,.0f}",f"{r.co2e_kg:,.2f}"] for r in d.itertuples()]
    t=Table(rows,repeatRows=1); t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#176b45")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.4,colors.grey),("FONTSIZE",(0,0),(-1,-1),8),("PADDING",(0,0),(-1,-1),6)]))
    story.append(t);doc.build(story);return b.getvalue()

init()
st.sidebar.markdown("# 🌿 CARBONIQ")
st.sidebar.caption("Measure. Analyse. Reduce.")
page=st.sidebar.radio("NAVIGATION",["Overview","Factory Management","Data Collection","Carbon Calculator","AI Insights","Reports"])
st.sidebar.caption("Academic demo · Sample records")
st.title("CARBONIQ")
st.caption("AI-Powered Industrial Carbon Intelligence Platform")
st.info("This prototype uses sample data and illustrative emission factors. It is not an audited inventory or regulatory filing.")

if page=="Factory Management":
    f=factories();st.header("Factory Management");st.dataframe(f,use_container_width=True,hide_index=True)
    with st.form("newfactory"):
        name=st.text_input("Factory name");loc=st.text_input("Location")
        sector=st.selectbox("Sector",["Manufacturing","Textile","Food processing","Automotive","Other"])
        ok=st.form_submit_button("Register factory")
        if ok:
            try:
                if not name.strip() or not loc.strip(): st.error("Enter name and location.")
                else:
                    with db() as c:c.execute("INSERT INTO factories(name,location,sector) VALUES(?,?,?)",(name.strip(),loc.strip(),sector))
                    st.success("Factory registered.");st.rerun()
            except sqlite3.IntegrityError: st.error("Factory name already exists.")
elif page=="Data Collection":
    f=factories();st.header("Monthly Data Collection")
    with st.form("activityform"):
        fn=st.selectbox("Factory",f.name.tolist());m=st.date_input("Reporting month",date.today().replace(day=1))
        e=st.number_input("Electricity (kWh)",min_value=0.0,value=5000.0)
        d=st.number_input("Diesel (litres)",min_value=0.0,value=200.0)
        p=st.number_input("Production (units)",min_value=0.1,value=1000.0)
        ok=st.form_submit_button("Validate and save")
        if ok:
            fid=int(f.loc[f.name==fn,"id"].iloc[0])
            try:
                with db() as c:c.execute("INSERT INTO activity(factory_id,month,electricity,diesel,production) VALUES(?,?,?,?,?)",(fid,m.strftime("%Y-%m"),e,d,p))
                st.success("Record saved.");st.rerun()
            except sqlite3.IntegrityError:st.error("A record for this factory and month already exists.")
    fid=st.selectbox("View factory records",f.id.tolist(),format_func=lambda x:f.loc[f.id==x,"name"].iloc[0])
    st.dataframe(records(fid),use_container_width=True,hide_index=True)
elif page=="Carbon Calculator":
    st.header("Carbon Emission Calculator");a,b=st.columns(2)
    e=a.number_input("Electricity (kWh)",min_value=0.0,value=5000.0);ef1=a.number_input("Electricity factor",min_value=0.0,value=EF_E)
    d=b.number_input("Diesel (litres)",min_value=0.0,value=200.0);ef2=b.number_input("Diesel factor",min_value=0.0,value=EF_D)
    p=st.number_input("Production units",min_value=0.1,value=1000.0)
    ee=e*ef1;dd=d*ef2
    x,y,z=st.columns(3);x.metric("Electricity emissions",f"{ee:,.2f} kg");y.metric("Diesel emissions",f"{dd:,.2f} kg");z.metric("Total CO2e",f"{ee+dd:,.2f} kg")
    st.metric("Emission intensity",f"{(ee+dd)/p:.3f} kg CO2e/unit")
    st.latex(r"E = A \times EF")
else:
    f=factories()
    fid=st.selectbox("Select factory",f.id.tolist(),format_func=lambda x:f.loc[f.id==x,"name"].iloc[0])
    name=f.loc[f.id==fid,"name"].iloc[0];df=records(fid)
    if page=="Overview":
        st.header("Dashboard Overview")
        if df.empty:st.warning("Add activity data to see dashboard.")
        else:
            a,b,c,d=st.columns(4);a.metric("Total emissions",f"{df.co2e_kg.sum():,.0f} kg CO2e");b.metric("Monthly records",len(df));c.metric("Electricity use",f"{df.electricity.sum():,.0f} kWh");d.metric("Latest intensity",f"{df.iloc[-1].intensity:.2f} kg/unit")
            l,r=st.columns(2)
            l.subheader("Monthly emissions trend");l.plotly_chart(px.line(df,x="month",y="co2e_kg",markers=True,color_discrete_sequence=["#218653"]),use_container_width=True)
            r.subheader("Emissions by source");src=pd.DataFrame({"Source":["Electricity","Diesel"],"kg CO2e":[df.electricity_kg.sum(),df.diesel_kg.sum()]})
            r.plotly_chart(px.pie(src,names="Source",values="kg CO2e",hole=.5,color_discrete_sequence=["#176b45","#9bc8a8"]),use_container_width=True)
            st.subheader("Recent records");st.dataframe(df.tail(8).iloc[::-1],use_container_width=True,hide_index=True)
    elif page=="AI Insights":
        st.header("AI Insights")
        if len(df)<3:st.warning("At least three months are required for analysis.")
        else:
            model=LinearRegression().fit(np.arange(len(df)).reshape(-1,1),df.co2e_kg)
            st.metric("Linear trend", "Increasing" if model.coef_[0]>0 else "Decreasing",f"{model.coef_[0]:+.2f} kg CO2e/month")
            iso=IsolationForest(contamination=min(.2,max(.05,1/len(df))),random_state=42)
            out=iso.fit_predict(df[["electricity","diesel","production"]])
            shown=df[["month","electricity","diesel","production","co2e_kg"]].copy()
            shown["AI screening"]=np.where(out==-1,"Unusual - review","Within pattern")
            st.subheader("Unusual activity screening");st.dataframe(shown,use_container_width=True,hide_index=True)
            st.warning("An anomaly flag means a record deserves human review; it does not prove an error.")
            st.subheader("Suggested actions")
            st.write("• Review high electricity-use months against meter readings and production.")
            st.write("• Compare emission intensity across months.")
            st.write("• Investigate energy-intensive equipment and operating schedules.")
            st.caption("Linear Regression and Isolation Forest are run on the selected factory's records; small datasets can produce unstable results.")
    elif page=="Reports":
        st.header("Reports and Downloads")
        if df.empty:st.warning("No records available.")
        else:
            st.metric("Total estimated emissions",f"{df.co2e_kg.sum():,.2f} kg CO2e")
            st.dataframe(df,use_container_width=True,hide_index=True)
            st.download_button("Download CSV",df.to_csv(index=False).encode(), "CARBONIQ_report.csv","text/csv")
            st.download_button("Download PDF",pdf_report(df,name),"CARBONIQ_report.pdf","application/pdf")
