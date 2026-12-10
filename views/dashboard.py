
import streamlit as st
import pandas as pd
from sqlalchemy import text
from database import get_engine


def show_dashboard():

    st.title("BusinessOps360")
    st.caption("EXECUTIVE DASHBOARD | Enterprise Operations & ITSM")

    with get_engine().connect() as connection:
        tickets = pd.read_sql(
            text("""
                SELECT *
                FROM tickets
                WHERE is_archived = FALSE
                ORDER BY ticket_id DESC
            """),
            connection
        )

    total = len(tickets)

    open_count = int(
        (tickets["status"] == "Open").sum()
    )

    completed = tickets["status"].isin(
        ["Resolved", "Closed"]
    )

    resolved = int(completed.sum())

    resolution_rate = (
        resolved / total * 100 if total else 0
    )

    due_dates = pd.to_datetime(
        tickets["due_at"], errors="coerce", utc=True
    )

    now = pd.Timestamp.now(tz="UTC")

    overdue = int(
        (
            ~completed
            & due_dates.notna()
            & (due_dates < now)
        ).sum()
    )

    st.divider()

    st.subheader("Key Performance Indicators")

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        with st.container(border=True):
            st.metric("Total Tickets", total)

    with col2:
        with st.container(border=True):
            st.metric("Open Tickets", open_count)

    with col3:
        with st.container(border=True):
            st.metric("Resolved / Closed", resolved)

    with col4:
        with st.container(border=True):
            st.metric("Overdue SLA", overdue)

    with col5:
        with st.container(border=True):
            st.metric(
                "Resolution Rate",
                f"{resolution_rate:.1f}%"
            )

    st.divider()

    st.subheader("Operational Analytics")

    if tickets.empty:
        st.info("No active tickets available.")
        return

    left, right = st.columns(2)

    with left:
        with st.container(border=True):
            st.markdown("#### Tickets by Status")
            st.bar_chart(
                tickets["status"].value_counts(),
                color="#2563EB"
            )

    with right:
        with st.container(border=True):
            st.markdown("#### Tickets by Priority")
            st.bar_chart(
                tickets["priority"].value_counts(),
                color="#0D9488"
            )

    st.divider()

    st.subheader("Operational Health")

    if overdue > 0:
        st.warning(
            f"{overdue} unresolved tickets have exceeded their SLA deadline."
        )
    else:
        st.success("No overdue SLA tickets detected.")

    st.write("Ticket Resolution Progress")

    st.progress(resolution_rate / 100)

    st.caption(
        f"{resolved} of {total} tickets resolved or closed"
    )

    st.divider()

    st.subheader("Recent Ticket Activity")

    columns = [
        "ticket_id",
        "title",
        "priority",
        "status",
        "due_at"
    ]

    recent = tickets[columns].head(10).rename(
        columns={
            "ticket_id": "Ticket ID",
            "title": "Ticket Title",
            "priority": "Priority",
            "status": "Status",
            "due_at": "SLA Deadline"
        }
    )

    st.dataframe(
        recent,
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    st.caption(
        "BusinessOps360 | Enterprise Operations Intelligence | Version 1.0"
    )
