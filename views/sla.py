
import streamlit as st
import pandas as pd
from database import get_engine
from sqlalchemy import text


def show_sla():
    st.title("SLA Monitoring")
    st.caption("Service Level Agreement and Escalation Management")

    with get_engine().connect() as connection:
        tickets = pd.read_sql(
            text("""
                SELECT *
                FROM tickets
                WHERE is_archived = FALSE
                ORDER BY ticket_id
            """),
            connection
        )

    tickets["due_at"] = pd.to_datetime(tickets["due_at"])
    current_time = pd.Timestamp.now(tz=tickets["due_at"].dt.tz)

    completed = tickets["status"].isin(["Resolved", "Closed"])

    overdue = (
        ~completed
        & tickets["due_at"].notna()
        & (tickets["due_at"] < current_time)
    )

    approaching = (
        ~completed
        & ~overdue
        & tickets["due_at"].notna()
        & (tickets["due_at"] <= current_time + pd.Timedelta(hours=24))
    )

    tickets["sla_status"] = "On Track"
    tickets.loc[tickets["due_at"].isna(), "sla_status"] = "No Deadline"
    tickets.loc[completed, "sla_status"] = "Completed"
    tickets.loc[overdue, "sla_status"] = "Overdue"
    tickets.loc[approaching, "sla_status"] = "Approaching Deadline"

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Tickets", len(tickets))
    col2.metric("Overdue Tickets", int(overdue.sum()))
    col3.metric("Due Within 24 Hours", int(approaching.sum()))
    col4.metric("Completed Tickets", int(completed.sum()))

    st.divider()

    st.subheader("SLA Status Overview")
    st.bar_chart(tickets["sla_status"].value_counts())

    st.subheader("Ticket Escalation Monitor")

    urgent = tickets[overdue | approaching].copy()

    if urgent.empty:
        st.success("No tickets require immediate attention.")
    else:
        st.warning(f"{len(urgent)} tickets require attention.")

        urgent["escalation_level"] = urgent["sla_status"].map({
            "Overdue": "Escalate Immediately",
            "Approaching Deadline": "Escalation Warning"
        })

        st.dataframe(
            urgent[[
                "ticket_id", "title", "priority",
                "status", "due_at", "escalation_level"
            ]],
            hide_index=True,
            use_container_width=True
        )

    st.divider()
    st.subheader("Complete SLA Overview")

    st.dataframe(
        tickets[[
            "ticket_id", "title", "priority",
            "status", "due_at", "sla_status"
        ]],
        hide_index=True,
        use_container_width=True
    )
