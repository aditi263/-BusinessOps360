
import streamlit as st
import pandas as pd
from database import get_engine
from sqlalchemy import text


def show_employees():
    st.title("Employees & Applications")
    st.caption("Enterprise Resource Management")

    with get_engine().connect() as connection:
        employees = pd.read_sql(
            text("SELECT * FROM employees ORDER BY employee_id"),
            connection
        )

        applications = pd.read_sql(
            text("SELECT * FROM applications ORDER BY application_id"),
            connection
        )

    col1, col2 = st.columns(2)

    col1.metric("Total Employees", len(employees))
    col2.metric("Business Applications", len(applications))

    st.divider()

    employee_tab, application_tab = st.tabs([
        "Employee Directory",
        "Business Applications"
    ])

    with employee_tab:
        st.subheader("Employee Directory")

        search = st.text_input(
            "Search Employees",
            placeholder="Search by name, department or email"
        )

        filtered = employees.copy()

        if search:
            filtered = employees[
                employees.astype(str).apply(
                    lambda col: col.str.contains(
                        search,
                        case=False,
                        regex=False,
                        na=False
                    )
                ).any(axis=1)
            ]

        st.metric("Matching Employees", len(filtered))

        st.dataframe(
            filtered,
            hide_index=True,
            use_container_width=True
        )

        if "department" in employees.columns:
            st.subheader("Employees by Department")
            st.bar_chart(
                employees["department"].value_counts()
            )

        st.download_button(
            "Download Employee Directory",
            data=filtered.to_csv(index=False).encode("utf-8"),
            file_name="employees.csv",
            mime="text/csv"
        )

    with application_tab:
        st.subheader("Business Applications Directory")

        search_app = st.text_input(
            "Search Applications",
            placeholder="Enter application name or keyword"
        )

        filtered_apps = applications.copy()

        if search_app:
            filtered_apps = applications[
                applications.astype(str).apply(
                    lambda col: col.str.contains(
                        search_app,
                        case=False,
                        regex=False,
                        na=False
                    )
                ).any(axis=1)
            ]

        st.metric("Matching Applications", len(filtered_apps))

        st.dataframe(
            filtered_apps,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download Application Directory",
            data=filtered_apps.to_csv(index=False).encode("utf-8"),
            file_name="applications.csv",
            mime="text/csv"
        )
