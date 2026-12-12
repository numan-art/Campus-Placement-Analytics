from datetime import datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.analytics import group_rates, numeric
from modules.column_detection import detect
from modules.data_cleaning import clean, placement, quality
from modules.pdf_insights import analyze_placement_pdf
from modules.report_generator import pdf_report
from modules.visualization import rates_chart

ROOT = Path(__file__).parent
st.set_page_config(page_title="Campus Placement Analytics", layout="wide")
st.markdown(
    f"<style>{(ROOT / 'assets' / 'style.css').read_text()}</style>",
    unsafe_allow_html=True,
)


def save_history(source, data):
    st.session_state.setdefault("placement_history", []).append(
        {
            "source": source,
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "data": data.copy(),
        }
    )


def parse_student_value(value, column):
    value = value.strip()
    if not value:
        return pd.NA
    dtype = column.dtype
    if pd.api.types.is_bool_dtype(dtype):
        normalized = value.lower()
        if normalized in {"true", "yes", "1"}:
            return True
        if normalized in {"false", "no", "0"}:
            return False
        raise ValueError(f"{column.name}: enter true/false, yes/no, or 1/0.")
    if pd.api.types.is_integer_dtype(dtype):
        number = pd.to_numeric(value, errors="raise")
        if not float(number).is_integer():
            raise ValueError(f"{column.name}: enter a whole number.")
        return int(number)
    if pd.api.types.is_float_dtype(dtype):
        return pd.to_numeric(value, errors="raise")
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return pd.to_datetime(value, errors="raise")
    return value


st.title("Campus Placement Analytics")
st.caption("Explore placement outcomes, update student records, and download summaries.")

home_tab, history_tab, edit_tab, quality_tab = st.tabs(
    ["Home", "History", "Edit and download", "Data quality"]
)

with home_tab:
    st.subheader("Upload placement data")
    uploaded_file = st.file_uploader(
        "Upload a CSV/Excel dataset or a placement report PDF",
        type=["csv", "xlsx", "pdf"],
        key="placement_upload",
    )
    source = st.radio(
        "Or choose a built-in dataset",
        ["Provided placement data", "Synthetic sample"],
        horizontal=True,
        key="placement_dataset",
    )

pdf_mode = bool(uploaded_file and uploaded_file.name.lower().endswith(".pdf"))
pdf_signature = None
if pdf_mode:
    pdf_contents = uploaded_file.getvalue()
    pdf_signature = sha256(pdf_contents).hexdigest()
    with home_tab:
        st.info(
            "This is a PDF report. Review the file, then choose Proceed to analyze "
            "its selectable text. Scanned/image-only PDFs are not supported."
        )
        if st.button("Proceed and analyze this PDF", type="primary"):
            st.session_state.pop("placement_pdf_analysis", None)
            st.session_state.pop("placement_pdf_signature", None)
            try:
                st.session_state["placement_pdf_analysis"] = analyze_placement_pdf(
                    pdf_contents
                )
                st.session_state["placement_pdf_signature"] = pdf_signature
            except ValueError as error:
                st.error(f"Could not analyze this PDF: {error}")

        pdf_analysis = (
            st.session_state.get("placement_pdf_analysis")
            if st.session_state.get("placement_pdf_signature") == pdf_signature
            else None
        )
        if pdf_analysis:
            st.success(
                f"Report text extracted from {pdf_analysis['pages']} page(s)."
            )
            st.markdown("#### Insights from the PDF")
            pdf_metrics = pdf_analysis["metrics"]
            if pdf_metrics:
                metric_columns = st.columns(min(4, len(pdf_metrics)))
                for index, (label, value) in enumerate(pdf_metrics.items()):
                    display_value = (
                        f"{value:.1f}%"
                        if label == "Placement rate"
                        else f"{value:,.2f}"
                        if "salary" in label.lower()
                        else f"{value:,}"
                    )
                    metric_columns[index % len(metric_columns)].metric(
                        label, display_value
                    )
            else:
                st.info(
                    "Text was extracted, but no standard placement figures were "
                    "recognized. Review the extracted text below."
                )
            if "Placed" in pdf_metrics and "Not placed" in pdf_metrics:
                recognized = pdf_metrics.get("Records with recognized status")
                if recognized:
                    placement_rate_from_pdf = pdf_metrics.get(
                        "Placement rate",
                        pdf_metrics["Placed"] / recognized * 100,
                    )
                    st.write(
                        f"{pdf_metrics['Placed']:,} of {recognized:,} records with "
                        f"a recognized outcome are placed "
                        f"({placement_rate_from_pdf:.1f}%)."
                    )
            with st.expander("Review extracted PDF text"):
                st.text(pdf_analysis["text"][:8000])
                if len(pdf_analysis["text"]) > 8000:
                    st.caption("Preview limited to the first 8,000 characters.")

try:
    preserve_current_dataset = pdf_mode and "placement_current_data" in st.session_state
    if preserve_current_dataset:
        raw = st.session_state["placement_current_data"].copy()
        data_source = st.session_state["placement_current_source"]
    elif uploaded_file and not pdf_mode:
        contents = uploaded_file.getvalue()
        raw = (
            pd.read_csv(BytesIO(contents))
            if uploaded_file.name.lower().endswith(".csv")
            else pd.read_excel(BytesIO(contents))
        )
        data_source = uploaded_file.name
    elif source == "Synthetic sample":
        raw = pd.read_csv(ROOT / "data" / "sample_placement.csv")
        data_source = "Synthetic sample"
    else:
        raw = pd.read_csv(ROOT / "data" / "Placement_Data_Full_Class.csv")
        data_source = "Placement_Data_Full_Class.csv"
    df = clean(raw)
except Exception as error:
    st.error(f"Could not load the dataset: {error}")
    st.stop()

if df.empty:
    st.warning("The selected dataset has no rows.")
    st.stop()

source_signature = (
    st.session_state["placement_source_signature"]
    if preserve_current_dataset
    else sha256((data_source + raw.to_csv(index=False)).encode("utf-8")).hexdigest()[
        :12
    ]
)
if not preserve_current_dataset and st.session_state.get(
    "placement_source_signature"
) != source_signature:
    if "placement_current_data" in st.session_state:
        save_history(
            st.session_state["placement_current_source"],
            st.session_state["placement_current_data"],
        )
    st.session_state["placement_source_signature"] = source_signature
    st.session_state["placement_current_source"] = data_source
    st.session_state["placement_current_data"] = df.copy()

editor_revision = st.session_state.get("placement_editor_revision", 0)
editor_key = f"placement_editor_{source_signature}_{editor_revision}"
data_source = st.session_state["placement_current_source"]

with edit_tab:
    st.subheader("Edit student records")
    st.caption(
        "Click a cell to edit it. Use the + row to add records or the row menu to delete. "
        "Changes stay in this session until downloaded."
    )
    edited = st.data_editor(
        st.session_state["placement_current_data"],
        key=editor_key,
        num_rows="dynamic",
        hide_index=True,
        height=500,
        width="stretch",
    )
    st.session_state["placement_current_data"] = edited.copy()
    action_columns = st.columns([1, 2])
    with action_columns[0]:
        with st.popover("New student"):
            history = st.session_state.get("placement_history", [])
            history_indices = list(reversed(range(len(history))))
            destination_options = [0, *range(1, len(history_indices) + 1)]

            def destination_label(option):
                if option == 0:
                    return f"Current — {data_source}"
                item = history[history_indices[option - 1]]
                return f"History — {item['source']} ({item['saved_at']})"

            destination = st.selectbox(
                "Choose which file to add this student to",
                destination_options,
                format_func=destination_label,
                key=f"new_student_destination_{source_signature}",
            )
            if destination == 0:
                destination_kind = "current"
                destination_index = None
                destination_data = edited
                destination_token = f"current_{source_signature}"
            else:
                destination_kind = "history"
                destination_index = history_indices[destination - 1]
                destination_data = history[destination_index]["data"]
                destination_token = f"history_{destination_index}"

            with st.form(f"new_student_form_{destination_token}"):
                st.caption("Enter the new student's details. Fields may be left blank.")
                student_values = {}
                for index, column in enumerate(destination_data.columns):
                    student_values[column] = st.text_input(
                        str(column),
                        key=f"new_student_{destination_token}_{index}",
                    )
                submitted = st.form_submit_button("Add student")

            if submitted:
                try:
                    new_student = {
                        column: parse_student_value(value, destination_data[column])
                        for column, value in student_values.items()
                    }
                    if all(pd.isna(value) for value in new_student.values()):
                        raise ValueError("Enter at least one student detail.")
                except (TypeError, ValueError) as error:
                    st.error(f"Could not add student: {error}")
                else:
                    provided_values = {
                        column: value
                        for column, value in new_student.items()
                        if not pd.isna(value)
                    }
                    updated_data = pd.concat(
                        [destination_data, pd.DataFrame([provided_values])],
                        ignore_index=True,
                    )
                    if destination_kind == "current":
                        st.session_state["placement_current_data"] = updated_data
                        st.session_state["placement_editor_revision"] = (
                            editor_revision + 1
                        )
                    else:
                        st.session_state["placement_history"][destination_index][
                            "data"
                        ] = updated_data
                    st.success(
                        f"Student added to {destination_label(destination)}."
                    )
                    st.rerun()

    with action_columns[1]:
        st.download_button(
            "Download edited CSV",
            edited.to_csv(index=False).encode("utf-8-sig"),
            file_name="placement_data_edited.csv",
            mime="text/csv",
            type="primary",
            width="stretch",
        )
    if st.button("Save current work to history"):
        save_history(data_source, edited)
        st.success("Current work saved to History.")

mapping = detect(edited)
target = (
    placement(edited[mapping["placement"]])
    if mapping["placement"]
    else pd.Series(float("nan"), index=edited.index)
)
known = int(target.notna().sum())
placed_count = int(target.sum()) if known else 0
not_placed_count = known - placed_count
placement_rate = float(target.mean() * 100) if known else None
valid_rows = target.notna()

with home_tab:
    st.caption(f"Data source: {data_source}")
    st.subheader("Placement overview")
    metric_columns = st.columns(4)
    metric_columns[0].metric("Student records", len(edited))
    metric_columns[1].metric("Placed", placed_count if known else "N/A")
    metric_columns[2].metric(
        "Placement rate",
        f"{placement_rate:.1f}%" if placement_rate is not None else "N/A",
    )
    metric_columns[3].metric("Other or missing status", len(edited) - known)

    salary_column = mapping.get("salary")
    salary_stats = None
    if salary_column and known:
        salaries = numeric(edited.loc[target.eq(1), salary_column]).dropna()
        if not salaries.empty:
            salary_stats = {
                "column": salary_column,
                "average": salaries.mean(),
                "median": salaries.median(),
            }

    st.download_button(
        "Download overall placement summary (PDF)",
        pdf_report(
            source=data_source,
            record_count=len(edited),
            known=known,
            placed=placed_count,
            not_placed=not_placed_count,
            missing=len(edited) - known,
            rate=placement_rate or 0,
            salary_stats=salary_stats,
        ),
        file_name="placement_summary.pdf",
        mime="application/pdf",
        type="primary",
    )

    if not known:
        st.info("Add a recognized placement-status column to show placement analysis.")
    else:
        chart_column, factor_column = st.columns(2)
        with chart_column:
            st.markdown("#### Placement outcomes")
            outcomes = (
                target.map({1: "Placed", 0: "Not placed"})
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Students")
            )
            st.plotly_chart(
                px.pie(outcomes, names="Status", values="Students", hole=0.5),
                width="stretch",
            )

        factor_roles = [
            "branch",
            "cgpa",
            "marks",
            "ssc_marks",
            "hsc_marks",
            "degree_marks",
            "skills",
            "experience",
            "projects",
            "certifications",
            "aptitude",
            "soft_skills",
            "extracurricular",
            "training",
            "gender",
            "ssc_board",
            "hsc_board",
            "hsc_stream",
            "degree_type",
            "specialization",
            "entrance_test",
            "mba_marks",
        ]
        factors = {}
        for role in factor_roles:
            column = mapping.get(role)
            if column and column not in factors.values():
                factors[role] = column

        with factor_column:
            st.markdown("#### Compare by student factor")
            if not factors:
                st.info("No supported student-factor columns were detected.")
            else:
                role = st.selectbox(
                    "Choose a factor",
                    list(factors),
                    format_func=lambda value: (
                        f"{value.replace('_', ' ').title()} — {factors[value]}"
                    ),
                )
                column = factors[role]
                factor_values = edited.loc[valid_rows, column]
                numbers = numeric(factor_values)
                numeric_column = (
                    numbers.notna().sum()
                    >= max(1, 0.8 * factor_values.notna().sum())
                )
                if numeric_column and numbers.nunique() > 8:
                    chart_data = pd.DataFrame(
                        {
                            "Value": numbers,
                            "Status": target.loc[valid_rows].map(
                                {0: "Not placed", 1: "Placed"}
                            ),
                        }
                    ).dropna()
                    figure = px.box(chart_data, x="Status", y="Value")
                else:
                    chart_data = group_rates(
                        edited.loc[valid_rows],
                        column,
                        target.loc[valid_rows],
                    ).sort_values("count", ascending=False).head(25)
                    figure = rates_chart(chart_data)
                st.plotly_chart(figure, width="stretch")

    if salary_column:
        with st.expander("Salary distribution"):
            salaries = numeric(edited[salary_column])
            if known:
                salaries = salaries[target.eq(1)]
            salaries = salaries.dropna()
            if salaries.empty:
                st.info("No numeric salary values are available.")
            else:
                st.caption("Salary values are shown in the source dataset's units.")
                st.plotly_chart(
                    px.histogram(salaries, x=salaries.name),
                    width="stretch",
                )

with history_tab:
    st.subheader("Previous work")
    history = st.session_state.get("placement_history", [])
    if not history:
        st.info("No previous datasets are in this session yet.")
    else:
        for index, item in reversed(list(enumerate(history))):
            with st.expander(
                f"{item['source']} — {item['saved_at']} ({len(item['data'])} records)"
            ):
                st.dataframe(item["data"], hide_index=True, width="stretch")
                st.download_button(
                    "Download this historical dataset",
                    item["data"].to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"placement_history_{index + 1}.csv",
                    mime="text/csv",
                    key=f"history_download_{index}",
                )

with quality_tab:
    st.subheader("Data quality")
    st.write(f"Placement statuses recognized: {known} of {len(edited)}")
    quality_data = quality(edited)
    st.dataframe(quality_data, hide_index=True, width="stretch")
    st.download_button(
        "Download data quality CSV",
        quality_data.to_csv(index=False).encode("utf-8-sig"),
        file_name="data_quality.csv",
        mime="text/csv",
    )
