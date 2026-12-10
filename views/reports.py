
import streamlit as st
import pandas as pd
from database import get_engine
from sqlalchemy import text


def show_reports():
    st.title("Operations Reports")
    st.caption("Business Intelligence and Operational Reporting")

    with get_engine().connect() as connection:
        tickets = pd.read_sql(
            text("SELECT * FROM tickets ORDER BY ticket_id"),
            connection
        )

    active = tickets[tickets["is_archived"] == False].copy()
    archived = tickets[tickets["is_archived"] == True].copy()

    resolved = active["status"].isin(["Resolved", "Closed"]).sum()

    resolution_rate = (
        resolved / len(active) * 100
        if len(active) > 0 else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Active Records", len(active))
    col2.metric("Resolved / Closed", int(resolved))
    col3.metric("Archived Tickets", len(archived))
    col4.metric("Resolution Rate", f"{resolution_rate:.1f}%")

    st.divider()

    st.subheader("Generate Custom Report")

    report_type = st.selectbox(
        "Report Type",
        ["Active Tickets", "Archived Tickets", "All Tickets"]
    )

    if report_type == "Active Tickets":
        report = active.copy()
    elif report_type == "Archived Tickets":
        report = archived.copy()
    else:
        report = tickets.copy()

    col1, col2 = st.columns(2)

    with col1:
        status = st.selectbox(
            "Filter by Status",
            ["All"] + sorted(
                report["status"].dropna().unique().tolist()
            )
        )

    with col2:
        priority = st.selectbox(
            "Filter by Priority",
            ["All"] + sorted(
                report["priority"].dropna().unique().tolist()
            )
        )

    if status != "All":
        report = report[report["status"] == status]

    if priority != "All":
        report = report[report["priority"] == priority]

    st.metric("Matching Records", len(report))

    st.dataframe(
        report,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        label="Download Operations Report (CSV)",
        data=report.to_csv(index=False).encode("utf-8"),
        file_name="BusinessOps360_Operations_Report.csv",
        mime="text/csv"
    )

    st.divider()

    st.subheader("Report Analytics")

    if report.empty:
        st.info("No records match the selected filters.")
    else:
        chart1, chart2 = st.columns(2)

        with chart1:
            st.write("Tickets by Status")
            st.bar_chart(report["status"].value_counts())

        with chart2:
            st.write("Tickets by Priority")
            st.bar_chart(report["priority"].value_counts())

    st.caption("BusinessOps360 | Enterprise Operations Reporting")
