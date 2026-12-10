import os
import streamlit as st
import pandas as pd
from database import get_engine
from sqlalchemy import text


def show_tickets():
    read_only = os.getenv("DEMO_MODE", "false").lower() == "true"
    if read_only:
        st.info("Public demo: ticket modifications are disabled.")
    st.title("🎫 Ticket Management")
    st.caption("Create, assign, track and manage IT support tickets.")

    st.subheader("IT Support Tickets")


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


    st.dataframe(tickets, use_container_width=True)
    st.subheader("Ticket Status Analysis")

    status_counts = tickets["status"].value_counts()

    st.bar_chart(status_counts)
    st.subheader("Interactive Ticket Explorer")

    col1, col2 = st.columns(2)

    with col1:
        selected_status = st.selectbox(
            "Filter by Status",
            ["All"] + sorted(tickets["status"].dropna().unique().tolist())
        )

    with col2:
        selected_priority = st.selectbox(
            "Filter by Priority",
            ["All"] + sorted(tickets["priority"].dropna().unique().tolist())
        )

    filtered_tickets = tickets.copy()

    if selected_status != "All":
        filtered_tickets = filtered_tickets[
            filtered_tickets["status"] == selected_status
        ]

    if selected_priority != "All":
        filtered_tickets = filtered_tickets[
            filtered_tickets["priority"] == selected_priority
        ]

    st.metric("Matching Tickets", len(filtered_tickets))

    st.dataframe(filtered_tickets, use_container_width=True)

    # DAY 7: Ticket Assignment Management

    st.divider()
    st.header("Ticket Assignment Management")

    with get_engine().connect() as connection:
        available_tickets = pd.read_sql(
            text("""
                SELECT ticket_id, title
                FROM tickets
            
    WHERE status NOT IN ('Resolved', 'Closed')
      AND is_archived = FALSE
    ORDER BY ticket_id

            """),
            connection
        )

        support_employees = pd.read_sql(
            text("""
                SELECT employee_id, full_name
                FROM employees
                WHERE department = 'IT'
                ORDER BY full_name
            """),
            connection
        )

    if available_tickets.empty or support_employees.empty:
        st.info("No active tickets or IT employees available.")
    else:
        ticket_options = dict(
            zip(
                available_tickets["ticket_id"],
                available_tickets["title"]
            )
        )

        employee_options = dict(
            zip(
                support_employees["employee_id"],
                support_employees["full_name"]
            )
        )

        with st.form("assign_ticket_form"):
            selected_ticket = st.selectbox(
                "Select Support Ticket",
                options=list(ticket_options.keys()),
                format_func=lambda x: f"#{x} - {ticket_options[x]}"
            )

            selected_employee = st.selectbox(
                "Assign to IT Employee",
                options=list(employee_options.keys()),
                format_func=lambda x: employee_options[x]
            )

            assign_clicked = st.form_submit_button(disabled=read_only, label="Assign Ticket")

 
        if assign_clicked:
            try:
                with get_engine().begin() as connection:
                    result = connection.execute(
                        text("""
                            UPDATE tickets
                            SET assigned_to = :employee_id
                            WHERE ticket_id = :ticket_id
                            AND status NOT IN ('Resolved', 'Closed')
                            AND is_archived = FALSE
                        """),
                        {
                            "employee_id": int(selected_employee),
                            "ticket_id": int(selected_ticket)
                        }
                    )

                st.write("Rows updated:", result.rowcount)

                if result.rowcount == 1:
                    st.success(
                        f"Ticket #{selected_ticket} assigned to "
                        f"{employee_options[selected_employee]}!"
                    )
                    st.rerun()

                else:
                    st.warning("No ticket was updated.")

            except Exception as e:
                st.error(f"Assignment failed: {e}")

    st.subheader("Create New Support Ticket")


    with st.form("new_ticket_form"):
        employee_id = st.number_input(
            "Employee ID",
            min_value=1,
            step=1
        )

        application_id = st.number_input(
            "Application ID",
            min_value=1,
            step=1
        )

        ticket_title = st.text_input("Ticket Title")

        description = st.text_area(
            "Describe the Issue"
        )

        priority = st.selectbox(
            "Priority",
            ["Low", "Medium", "High", "Critical"]
        )

        status = st.selectbox(
            "Status",
            ["Open", "In Progress", "Resolved"]
        )

        submitted = st.form_submit_button(disabled=read_only, label=
            "Create Ticket"
        )

    
        if submitted:
            if ticket_title.strip() and description.strip():
                try:
                    with get_engine().begin() as connection:
                        new_ticket_id = connection.execute(
                            text("""
                                INSERT INTO tickets (
                                    employee_id,
                                    application_id,
                                    title,
                                    description,
                                    priority,
                                    status,
                                    due_at
                                )
                                VALUES (
                                    :employee_id,
                                    :application_id,
                                    :title,
                                    :description,
                                    :priority,
                                    :status,
                                    CASE
        WHEN :priority = 'Critical' THEN CURRENT_TIMESTAMP + INTERVAL '4 hours'
        WHEN :priority = 'High' THEN CURRENT_TIMESTAMP + INTERVAL '8 hours'
        WHEN :priority = 'Medium' THEN CURRENT_TIMESTAMP + INTERVAL '24 hours'
        WHEN :priority = 'Low' THEN CURRENT_TIMESTAMP + INTERVAL '72 hours'
    END
                                )
                                RETURNING ticket_id
                            """),
                            {
                                "employee_id": int(employee_id),
                                "application_id": int(application_id),
                                "title": ticket_title.strip(),
                                "description": description.strip(),
                                "priority": priority,
                                "status": status
                            }
                        ).scalar_one()

                    st.success(
                        f"Ticket #{new_ticket_id} created successfully!"
                    )
                    st.rerun()
                except Exception as e:
                    st.error(f"Unable to create ticket: {e}")
            else:
                st.error("Please enter a title and description.")


    # DAY 3: Update Existing Ticket Status

    st.divider()
    st.header("Update Ticket Status")

    if tickets.empty:
        st.info("No tickets available to update.")
    else:
        selected_ticket_id = st.selectbox(
            "Select Ticket ID",
            tickets["ticket_id"].tolist()
        )

        new_status = st.selectbox(
            "Choose New Status",
            ["Open", "In Progress", "Resolved", "Closed"]
        )
        if st.button("Update Ticket", disabled=read_only):
            try:
                with get_engine().begin() as connection:

                    # Get current ticket status
                    old_status = connection.execute(
                        text("""
                        
    SELECT status
    FROM tickets
    WHERE ticket_id = :ticket_id
      AND is_archived = FALSE
    FOR UPDATE

                        """),
                        {"ticket_id": int(selected_ticket_id)}
                    ).scalar_one_or_none()

                    if old_status is None:
                       st.warning("Ticket not found or has been archived.")

                    elif old_status == new_status:
                        st.info("Ticket already has this status.")

                    else:
                        # Update ticket
                        connection.execute(
                            text("""
                                UPDATE tickets
    SET
        status = :new_status,
        resolved_at = CASE
            WHEN :new_status IN ('Resolved', 'Closed')
                THEN COALESCE(resolved_at, CURRENT_TIMESTAMP)
            ELSE NULL
        END
    WHERE ticket_id = :ticket_id
                            """),
                            {
                                "new_status": new_status,
                                "ticket_id": int(selected_ticket_id)
                            }
                        )

                        # Record the change
                        connection.execute(
                            text("""
                                INSERT INTO ticket_history
                                (ticket_id, old_status, new_status)
                                VALUES
                                (:ticket_id, :old_status, :new_status)
                            """),
                            {
                                "ticket_id": int(selected_ticket_id),
                                "old_status": old_status,
                                "new_status": new_status
                            }
                        )

                if old_status is not None and old_status != new_status:
                    st.rerun()

            except Exception as e:
                st.error(f"Unable to update ticket: {e}")

    # DAY 3: Ticket Activity History

    st.divider()
    st.header("Ticket Activity History")

    with get_engine().connect() as connection:
        history = pd.read_sql(
            text("""
                SELECT
                    h.history_id,
                    h.ticket_id,
                    t.title AS ticket_title,
                    h.old_status,
                    h.new_status,
                    h.changed_at
                FROM ticket_history h
                JOIN tickets t
                    ON h.ticket_id = t.ticket_id
                ORDER BY h.changed_at DESC, h.history_id DESC
            """),
            connection
        )

    if history.empty:
        st.info("No ticket activity recorded yet.")
    else:
        st.metric("Total Status Changes", len(history))

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

    st.header("📦 Archive Ticket Management")

    st.write(
        "Archive old or test tickets without permanently "
        "deleting their records."
    )

    with get_engine().connect() as connection:
        archive_options = pd.read_sql(
            text("""
                SELECT ticket_id, title, status
                FROM tickets
                WHERE is_archived = FALSE
                ORDER BY ticket_id
            """),
            connection
        )

    if archive_options.empty:
        st.info("No tickets available to archive.")

    else:
        ticket_ids = archive_options["ticket_id"].tolist()

        ticket_labels = {
            int(row.ticket_id):
            f"#{row.ticket_id} - {row.title} ({row.status})"
            for row in archive_options.itertuples()
        }

        with st.form("archive_ticket_form"):
            archive_ticket_id = st.selectbox(
                "Select Ticket to Archive",
                options=ticket_ids,
                format_func=lambda x: ticket_labels[x]
            )

            confirm_archive = st.checkbox(
                "I confirm that I want to archive this ticket."
            )

            archive_clicked = st.form_submit_button(disabled=read_only, label=
                "📦 Archive Selected Ticket"
            )

        if archive_clicked:
            if not confirm_archive:
                st.warning("Please confirm before archiving.")

            else:
                try:
                    with get_engine().begin() as connection:
                        result = connection.execute(
                            text("""
                                UPDATE tickets
                                SET is_archived = TRUE
                                WHERE ticket_id = :ticket_id
                                  AND is_archived = FALSE
                            """),
                            {"ticket_id": int(archive_ticket_id)}
                        )

                    if result.rowcount == 1:
                        st.success(
                            f"Ticket #{archive_ticket_id} archived!"
                        )
                        st.rerun()
                    else:
                        st.warning("Ticket was already archived.")

                except Exception as e:
                    st.error(f"Unable to archive ticket: {e}")


    # -----------------------------------
    # Restore Archived Tickets
    # -----------------------------------

    st.divider()
    st.header("♻️ Restore Archived Tickets")

    with get_engine().connect() as connection:
        archived_tickets = pd.read_sql(
            text("""
                SELECT ticket_id, title, status
                FROM tickets
                WHERE is_archived = TRUE
                ORDER BY ticket_id
            """),
            connection
        )

    if archived_tickets.empty:
        st.info("No archived tickets found.")

    else:
        st.dataframe(
            archived_tickets,
            hide_index=True
        )

        ticket_options = {
            int(row.ticket_id): row.title
            for row in archived_tickets.itertuples()
        }

        with st.form("restore_ticket_form"):
            restore_id = st.selectbox(
                "Select Ticket to Restore",
                options=list(ticket_options.keys()),
                format_func=lambda x: f"#{x} - {ticket_options[x]}"
            )

            restore_clicked = st.form_submit_button(disabled=read_only, label=
                "♻️ Restore Selected Ticket"
            )

        if restore_clicked:
            with get_engine().begin() as connection:
                result = connection.execute(
                    text("""
                        UPDATE tickets
                        SET is_archived = FALSE
                        WHERE ticket_id = :ticket_id
                          AND is_archived = TRUE
                    """),
                    {"ticket_id": int(restore_id)}
                )

            if result.rowcount == 1:
                st.success("Ticket restored successfully!")
                st.rerun()
            else:
                st.warning("Ticket could not be restored.")