import streamlit as st
import pandas as pd
from datetime import date

def show(conn,user):
    st.title("Death Report Management")
    if user["role"]!="Admin": st.error("Only Admin can create and review death reports."); return
    patients=conn.execute("SELECT id,full_name FROM patients ORDER BY full_name").fetchall()
    if not patients: st.info("No patient records are available."); return
    pmap={f"{p['full_name']} (ID {p['id']})":p["id"] for p in patients}
    with st.form("death_report_form"):
        patient=st.selectbox("Patient",list(pmap)); event_date=st.date_input("Date of event",value=date.today()); details=st.text_area("Report details")
        submitted=st.form_submit_button("Save death report")
    if submitted:
        if details.strip(): conn.execute("INSERT INTO death_reports(patient_id,reported_by_user_id,event_date,report_details) VALUES(?,?,?,?)",(pmap[patient],user["id"],str(event_date),details.strip())); conn.commit(); st.success("Death report saved.")
        else: st.error("Report details are required.")
    rows=conn.execute("SELECT d.id,p.full_name AS patient,d.event_date,d.report_details,d.status,d.created_at FROM death_reports d JOIN patients p ON p.id=d.patient_id ORDER BY d.id DESC").fetchall()
    st.subheader("Saved reports"); st.dataframe(pd.DataFrame([dict(r) for r in rows]),use_container_width=True,hide_index=True)
