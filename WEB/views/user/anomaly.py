from src.admin_appearance import apply_admin_appearance
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.anomaly_detection import analyze_reading, classify_periods
from src.dataset_stats import get_anomaly_dataset
from src.security_utils import sanitize_csv_frame
import src.database as db

settings = db.get_all_settings()
if settings.get("maintenance_mode", "false").lower() == "true":
    st.info("Chức năng phân tích đang tạm dừng để bảo trì. Quản trị viên có thể tắt chế độ này trong Cài đặt.")
    st.stop()
night_threshold = float(settings.get("anomaly_night_threshold", 250))
surge_threshold = float(settings.get("anomaly_surge_threshold", 600))


LEVEL_NAMES = {"CRITICAL": "Bất thường ban đêm", "WARNING": "Tiêu thụ cao", "ALERT": "Tăng đột biến", "NORMAL": "Trong ngưỡng"}
LEVEL_COLORS = {"CRITICAL": "#dc2626", "WARNING": "#b45309", "ALERT": "#a16207", "NORMAL": "#07865f"}


def reset_inputs():
    for name, value in st.session_state["anomaly_defaults"].items():
        st.session_state[name] = value
    st.session_state.pop("anomaly_report", None)


try:
    source = get_anomaly_dataset()
except (OSError, ValueError, pd.errors.ParserError) as error:
    st.error(f"Không thể đọc dữ liệu điện hộ gia đình: {error}")
    st.stop()
records = classify_periods(source, night_threshold, surge_threshold)
if records.empty:
    st.warning("Chưa có hai chu kỳ 10 phút đầy đủ, liên tiếp để phân tích.")
    st.stop()

st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-anomaly_page) {
    padding-top: 1rem !important; margin-top: 0 !important; max-width: none !important;
    padding-left: 1rem !important; padding-right: 1rem !important;
}
.st-key-anomaly_page { gap: 8px !important; color: #10201c; }
.st-key-anomaly_page h3 { font-size: 1.05rem; padding: 0 0 12px; color: #10201c; }
.anomaly-heading { padding: 16px 20px; border-radius: 18px;
    background: linear-gradient(110deg, #fff 30%, #e0f3e6); border: 1px solid #dbece3; }
.anomaly-heading h1 { font-size: clamp(1.5rem, 2.4vw, 2.15rem); color: #10201c; margin: 0 0 4px; line-height: 1.25; }
.anomaly-heading p { color: #263c35; font-size: .9rem; margin: 0; }
.anomaly-kpi { min-height: 108px; height: 100%; padding: 16px; border: 1px solid #dce9e5;
    border-radius: 16px; background: #fff; box-shadow: 0 3px 12px #163e2910;
    display: flex; gap: 12px; align-items: center; box-sizing: border-box; }
.anomaly-kpi .symbol { font: 30px "Material Symbols Rounded"; font-feature-settings: "liga";
    background: #e3f6eb; color: #07865f; border-radius: 50%; padding: 10px; }
.anomaly-kpi small { display: block; font-size: .8rem; color: #263c35; }
.anomaly-kpi strong { display: block; font-size: 1.3rem; color: #10201c; line-height: 1.4; }
.anomaly-kpi .detail { font-size: .75rem; color: #263c35; }
.st-key-anomaly_page [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {
    background: linear-gradient(110deg, #20bc37, #008b23) !important;
    color: white !important; border: none; min-height: 46px; border-radius: 10px;
}
.st-key-anomaly_advice { background: linear-gradient(120deg, #fff, #edfbed) !important; }
.st-key-anomaly_page [data-testid="stAlert"] {
    border-radius: 12px;
    padding: 10px 14px;
    margin-block: 0 !important;
}
.anomaly-kpi:nth-child(1) { border-radius: 18px; }
.anomaly-kpi .status-value { display: inline-block; padding: 5px 12px; border-radius: 8px; font-size: 1.1rem; }
.st-key-anomaly_controls, .st-key-anomaly_chart, .st-key-anomaly_advice, .st-key-anomaly_history {
    border-radius: 16px !important; border: 1px solid #dce9e5 !important;
    background: #fff; box-shadow: 0 3px 12px #163e2910;
}
.st-key-anomaly_page [data-testid="stForm"] { border: 0; padding: 0; }
.anomaly-recommendation { display: flex; gap: 9px; margin-bottom: 10px; font-size: .88rem; color: #10201c; }
.anomaly-recommendation span { color: #059669; font-weight: 800; }
</style>
""")

apply_admin_appearance()

with st.container(key="anomaly_page"):
    st.html("""<div class="anomaly-heading">
    <h1>Phân tích &amp; cảnh báo tiêu thụ bất thường</h1>
    <p>Theo dõi dữ liệu thực tế, so sánh với kỳ liền trước và kiểm tra các tình huống sử dụng điện.</p>
    </div>""")
    kpi_slot = st.container()
    left, right = st.columns([1, 1.45], gap="small")
    with left:
        with st.container(border=True, height="stretch", key="anomaly_controls"):
            st.subheader(":material/science: Thử nghiệm kiểm tra bất thường")
            mode = st.radio("Chế độ phân tích", ["Dữ liệu trong source", "Thử nghiệm tùy chỉnh"], key="anomaly_mode", horizontal=True)
            dates = sorted(set(records.index.date))
            date_column, time_column = st.columns([1.2, 1])
            with date_column:
                day = st.selectbox("Ngày dữ liệu", dates, index=len(dates)-1, format_func=lambda d: d.strftime("%d/%m/%Y"), key="anomaly_day")
            day_records = records.loc[records.index.date == day]
            if st.session_state.get("anomaly_period") not in day_records.index:
                st.session_state["anomaly_period"] = day_records.index[-1]
            with time_column:
                period = st.selectbox("Chu kỳ 10 phút", list(day_records.index), index=None,
                                      format_func=lambda t: t.strftime("%H:%M"), key="anomaly_period")
            reading = day_records.loc[period]
            defaults = {"anomaly_actual": float(reading["actual_wh"]),
                        "anomaly_expected": float(reading["expected_wh"]),
                        "anomaly_hour": int(period.hour), "anomaly_lights": 0.0}
            presets = {
                "Theo chu kỳ đang chọn": None,
                "Ban đêm · 02:00 · 380 Wh": (380.0, 52.0, 2),
                "Tải cao · 18:00 · 720 Wh": (720.0, 190.0, 18),
                "Thông thường · 10:00 · 110 Wh": (110.0, 105.0, 10),
            }
            scenario = "Theo chu kỳ đang chọn"
            if mode == "Thử nghiệm tùy chỉnh":
                scenario = st.selectbox("Kịch bản kiểm tra nhanh", list(presets), key="anomaly_scenario")
                if presets[scenario] is not None:
                    actual, expected, scenario_hour = presets[scenario]
                    defaults.update(anomaly_actual=actual, anomaly_expected=expected, anomaly_hour=scenario_hour)
            selection = (str(period), mode, scenario)
            st.session_state["anomaly_defaults"] = defaults
            if st.session_state.get("anomaly_selection") != selection:
                st.session_state["anomaly_selection"] = selection
                reset_inputs()
            manual = mode == "Thử nghiệm tùy chỉnh"
            with st.form("anomaly_input_form", border=False):
                st.slider("Khung giờ (giờ)", 0, 23, key="anomaly_hour", disabled=not manual)
                actual_column, expected_column = st.columns(2)
                with actual_column:
                    st.number_input("Thực tế (Wh/10 phút)", min_value=0.0, step=10.0, key="anomaly_actual", disabled=not manual)
                with expected_column:
                    st.number_input("Kỳ vọng (Wh/10 phút)", min_value=0.0, step=10.0, key="anomaly_expected", disabled=not manual)
                if manual:
                    st.number_input("Đèn chiếu sáng (Wh/10 phút)", min_value=0.0, step=5.0, key="anomaly_lights")
                buttons = st.columns(2)
                with buttons[0]:
                    submitted = st.form_submit_button("Phân tích ngay", type="primary", width="stretch")
                with buttons[1]:
                    st.form_submit_button("Đặt lại", on_click=reset_inputs, width="stretch")
            if submitted or "anomaly_report" not in st.session_state:
                st.session_state["anomaly_report"] = {
                    "actual": st.session_state["anomaly_actual"], "expected": st.session_state["anomaly_expected"],
                    "hour": st.session_state["anomaly_hour"], "lights": st.session_state["anomaly_lights"]}
            report = st.session_state["anomaly_report"]
            res = analyze_reading(report["actual"], report["expected"], report["hour"], report["lights"], night_threshold, surge_threshold)
            st.caption("Source không có cột đèn. Kỳ vọng lấy từ chu kỳ liền trước, không dùng Random Forest. Đặt lại khôi phục số liệu của chu kỳ hoặc kịch bản đang chọn.")

    with kpi_slot:
        delta = res["delta_wh"]
        percent = res["delta_percent"]
        difference = f"{percent:+.2f}% so với kỳ vọng" if percent is not None else "Không tính % vì kỳ vọng bằng 0"
        cards = [
            ("bolt", "Tiêu thụ đang phân tích", f"{report['actual']:.2f} Wh", "Trong chu kỳ 10 phút"),
            ("bar_chart", "Mức kỳ vọng", f"{report['expected']:.2f} Wh", "Nhập thử" if manual else "Chu kỳ đầy đủ liền trước"),
            ("difference", "Độ lệch", f"{delta:+.2f} Wh", difference),
            ("verified_user", "Trạng thái", LEVEL_NAMES[res["level"]], "Kịch bản tùy chỉnh" if manual else period.strftime("%d/%m/%Y %H:%M")),
        ]
        for column, (icon, title, value, detail) in zip(st.columns(4, gap="small"), cards):
            with column:
                is_status = title == "Trạng thái"
                color = LEVEL_COLORS[res["level"]] if is_status or title == "Độ lệch" else "#10201c"
                backgrounds = {"bolt": "#e9fae9", "bar_chart": "#e5f3ff", "difference": "#fff4da", "verified_user": "#e9fae9"}
                card_backgrounds = {"bolt": "#e4f6e9", "bar_chart": "#e4f2ff", "difference": "#fff4d8", "verified_user": "#e1f4ed"}
                card_borders = {"bolt": "#b5dfbf", "bar_chart": "#b9d9f4", "difference": "#ecd69b", "verified_user": "#afd8c8"}
                value_class = ' class="status-value"' if is_status else ""
                value_background = f"background:{color}18;" if is_status else ""
                st.html(f'<div class="anomaly-kpi" style="background:linear-gradient(120deg,#fff,{card_backgrounds[icon]});border-color:{card_borders[icon]}"><span class="symbol" style="background:{backgrounds[icon]}" aria-hidden="true">{icon}</span><div><small>{title}</small><strong{value_class} style="color:{color};{value_background}">{escape(value)}</strong><div class="detail">{escape(detail)}</div></div></div>')

    with right:
        with st.container(border=True, height="stretch", key="anomaly_chart"):
            st.subheader(":material/monitoring: Tiêu thụ thực tế và mức kỳ vọng")
            window = pd.date_range(end=period, periods=12, freq="10min")
            chart = source.reindex(window).copy()
            if manual:
                chart.loc[period, ["actual_wh", "expected_wh"]] = [report["actual"], report["expected"]]
            figure = go.Figure()
            figure.add_scatter(x=chart.index, y=chart["actual_wh"], name="Thực tế" if not manual else "Thực tế / Điểm thử",
                               mode="lines+markers", line=dict(color="#079647", width=2.5),
                               fill="tozeroy", fillcolor="rgba(34,197,94,.10)", connectgaps=False)
            figure.add_scatter(x=chart.index, y=chart["expected_wh"], name="Kỳ vọng (kỳ trước)",
                               mode="lines+markers", line=dict(color="#2196f3", width=2, dash="dash"), connectgaps=False)
            figure.add_scatter(x=[period], y=[report["actual"]], name="Đang phân tích", mode="markers",
                               marker=dict(size=12, color=LEVEL_COLORS[res["level"]], line=dict(color="white", width=2)), showlegend=False)
            figure.update_layout(height=400, margin=dict(l=66, r=16, t=16, b=65),
                                 font=dict(family="Segoe UI, Arial, sans-serif", size=12, color="#10201c"),
                                 paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                 yaxis=dict(title="Wh / 10 phút", rangemode="tozero", gridcolor="#e1e9ed", automargin=True),
                                 xaxis=dict(tickformat="%H:%M", title=None, showgrid=False),
                                 legend=dict(orientation="h", x=.5, xanchor="center", y=-.18), hovermode="x unified")
            st.plotly_chart(figure, width="stretch", theme=None, config={"displayModeBar": False})
            st.caption("12 chu kỳ gần thời điểm chọn. Khoảng trống biểu thị chu kỳ không đủ dữ liệu." +
                       (" Điểm cuối là kịch bản nhập thử, các điểm trước lấy từ source." if manual else " Kỳ vọng được cập nhật sau từng chu kỳ."))

    alert_text = f"**{res['status']}** — {res['explanation']}"
    if res["level"] == "CRITICAL":
        st.error(alert_text, icon=":material/notification_important:")
    elif res["level"] in ("WARNING", "ALERT"):
        st.warning(alert_text, icon=":material/warning:")
    else:
        st.success(alert_text, icon=":material/check_circle:")

    advice, history = st.columns([1, 1.45], gap="small")
    with advice:
        with st.container(border=True, height="stretch", key="anomaly_advice"):
            st.subheader(":material/lightbulb: Khuyến nghị xử lý")
            for item in (res["recommendation"], res["cause"], "Theo dõi các chu kỳ tiếp theo và kiểm tra tính đầy đủ của số liệu đo."):
                st.html(f'<div class="anomaly-recommendation"><span>✓</span><div>{escape(item)}</div></div>')
            st.caption("Đây là cảnh báo theo ngưỡng tiêu thụ, chưa phải chẩn đoán rò rỉ điện hoặc sự cố thiết bị.")
    with history:
        with st.container(border=True, height="stretch", key="anomaly_history"):
            st.subheader(":material/history: Lịch sử cảnh báo từ source")
            level = st.selectbox("Lọc trạng thái", ["Tất cả", "Chỉ cảnh báo", *LEVEL_NAMES.values()], key="anomaly_history_level")
            history_rows = day_records.loc[:period].copy()
            if level == "Chỉ cảnh báo":
                history_rows = history_rows[history_rows["level"] != "NORMAL"]
            elif level != "Tất cả":
                history_rows = history_rows[history_rows["level"].map(LEVEL_NAMES) == level]
            history_rows = history_rows.sort_index(ascending=False)
            display = history_rows.reset_index().rename(columns={"period": "Thời điểm", "actual_wh": "Thực tế (Wh)", "expected_wh": "Kỳ vọng (Wh)", "delta_wh": "Lệch (Wh)", "delta_percent": "Lệch (%)", "level": "Trạng thái"})
            display["Trạng thái"] = display["Trạng thái"].map(LEVEL_NAMES)
            display = display[["Thời điểm", "Thực tế (Wh)", "Kỳ vọng (Wh)", "Lệch (Wh)", "Lệch (%)", "Trạng thái"]]
            show_all = st.toggle("Xem tất cả chu kỳ trong ngày đến thời điểm chọn", key="anomaly_show_all")
            if display.empty:
                st.info("Không có chu kỳ khớp bộ lọc trong khoảng đã chọn.")
            else:
                st.dataframe(display if show_all else display.head(5), hide_index=True, width="stretch",
                             column_config={"Thời điểm": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm"),
                                            **{name: st.column_config.NumberColumn(format="%.2f") for name in display.columns[1:5]}})
                st.download_button("Tải kết quả ngày (CSV)", sanitize_csv_frame(display).to_csv(index=False).encode("utf-8-sig"),
                                   f"canh_bao_{day}.csv", "text/csv", key="anomaly_export")
            st.caption("Kết quả tính từ bản ghi nguồn trong ngày được chọn. Kịch bản nhập thử không ghi vào lịch sử nguồn.")

    st.caption("Chu kỳ chỉ hợp lệ khi có đủ 10 giá trị đo theo phút và kỳ trước đầy đủ, liên tiếp. "
               f"Quy đổi Wh = kW × 1000/60 rồi cộng 10 phút. Quy tắc hiện tại: từ {night_threshold:g} Wh lúc 00:00–05:59, "
               f"từ {surge_threshold:g} Wh vào giờ khác, hoặc tăng trên 100 Wh so với kỳ trước. Đây là dữ liệu lịch sử, không phải giám sát trực tiếp.")
