
import streamlit as st

st.set_page_config(
    page_title="BusinessOps360",
    page_icon="📊",
    layout="wide"
)

from views.dashboard import show_dashboard
from views.tickets import show_tickets
from views.sla import show_sla
from views.employees import show_employees
from views.reports import show_reports

st.sidebar.title("📊 BusinessOps360")
st.sidebar.caption("Enterprise Operations Platform")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Ticket Management",
        "SLA Monitoring",
        "Employees & Applications",
        "Reports"
    ]
)

st.sidebar.divider()
st.sidebar.caption("IT Service Management")
st.sidebar.caption("Business Intelligence & Analytics")
st.sidebar.divider()
st.sidebar.caption("BusinessOps360 | Version 1.0")

pages = {
    "Dashboard": show_dashboard,
    "Ticket Management": show_tickets,
    "SLA Monitoring": show_sla,
    "Employees & Applications": show_employees,
    "Reports": show_reports
}

pages[page]()
