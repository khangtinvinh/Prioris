"""Prioris · Xếp hạng khách hàng cho chiến dịch tiền gửi kỳ hạn."""
from base64 import b64encode
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ranking import (
    columns, csv_bytes, demo_store, evaluate, linear_search, loans, outcomes,
    priority, read_profiles, score_profiles, statuses, train, update_status, validate,
)

ASSETS = Path(__file__).parent / "assets"
blue, teal, orange = "#4266df", "#1aa793", "#f19c58"


@st.cache_data(show_spinner=False)
def asset_url(name):
    mime = "font/woff2" if name.endswith(".woff2") else "image/webp"
    data = (ASSETS / name).read_bytes()
    return f"data:{mime};base64," + b64encode(data).decode()


@st.cache_data(show_spinner=False)
def stylesheet():
    css = (ASSETS / "prioris.css").read_text(encoding="utf-8")
    for name in ("latin.woff2", "vietnamese.woff2", "tools.webp"):
        css = css.replace(f"asset:{name}", asset_url(name))
    return css


def plot(fig, height=235):
    show_legend = bool(fig.layout.showlegend)
    fig.update_layout(
        height=height, showlegend=show_legend,
        margin=dict(l=46 if show_legend else 34, r=14, b=72 if show_legend else 30, t=16),
        font=dict(color="#495578", family="Montserrat, sans-serif", size=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False, "scrollZoom": False})


def inputs():
    # Tên cột dữ liệu giữ theo UCI, nhãn hiển thị bằng tiếng Việt.
    left, right = st.columns(2)
    balance = left.number_input("Số dư bình quân năm (€)", value=1500, step=100)
    previous = right.number_input("Số lần liên hệ trước", min_value=0, value=1)
    outcome = st.selectbox("Kết quả chiến dịch trước", outcomes.keys(), format_func=outcomes.get)
    left, right = st.columns(2)
    housing = left.radio("Vay mua nhà", loans.keys(), format_func=loans.get, horizontal=True)
    loan = right.radio("Vay cá nhân", loans.keys(), format_func=loans.get, horizontal=True)
    return dict(zip(columns[1:6], [balance, previous, outcome, housing, loan]))


def table(frame, compact=False):
    if compact:
        preview_table(frame)
        return
    data = frame.copy()
    for field, mapping in [("poutcome", outcomes), ("contact_status", statuses),
                           ("housing", loans), ("loan", loans)]:
        data[field] = data[field].map(mapping)
    data["score"] = data.score * 100
    order = ["record_id", "score", "balance", "poutcome", "contact_status"]
    if "rank" in data:
        order.insert(0, "rank")
    order.extend(["previous", "housing", "loan"])
    st.dataframe(data[order], hide_index=True, width="stretch", height=min(520, 40 + 42 * len(data)), row_height=42,
                 column_config={"rank": "Hạng", "record_id": "Mã KH", "balance": "Số dư (€)",
                                "previous": "Lần liên hệ trước", "housing": "Vay mua nhà",
                                "loan": "Vay cá nhân", "poutcome": "Chiến dịch trước",
                                "contact_status": "Trạng thái",
                                "score": st.column_config.ProgressColumn("Điểm tiềm năng", format="%.2f%%",
                                                                         min_value=0, max_value=100, width="medium")})


def download(frame, label, filename):
    st.download_button(label, csv_bytes(frame), filename, "text/csv", icon=":material/download:")


def brand():
    return '<button class="brand" data-go="1" aria-label="Prioris · Trang chủ"><i aria-hidden="true"></i>PRIORIS</button>'


def page_header(title, subtitle):
    icon = {2: "people", 3: "score", 4: "rank", 5: "chart"}[active_index]
    st.html(f"""
        <section class="page-head">
          <div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>
          <i class="tool-icon {icon}" aria-hidden="true"></i>
        </section>""")


def campaign_banner(data, counts):
    # Các số liệu là trạng thái thực tế của phiên hiện tại.
    stats = [
        ("Tổng hồ sơ", len(data), "group", "all"),
        ("Chưa liên hệ", counts["not_contacted"], "schedule", "waiting"),
        ("Đã liên hệ", counts["contacted"], "phone_in_talk", "done"),
        ("Từ chối", counts["declined"], "phone_disabled", "declined"),
    ]
    cells = "".join(
        f'<div><i class="symbol {color}" aria-hidden="true">{icon}</i>'
        f'<div><span>{label}</span><strong>{number:,}</strong></div></div>'
        for label, number, icon, color in stats
    )
    st.html(f"""
        <section class="hero">
          <div class="intro">
            <h1>Xếp hạng<br>khách hàng</h1>
            <p>Ước tính khả năng đăng ký tiền gửi kỳ hạn và chọn khách hàng nên liên hệ trước.</p>
            <button class="cta" data-go="4">Danh sách ưu tiên <span aria-hidden="true">→</span></button>
          </div>
          <div class="portrait" aria-hidden="true">
            <img src="{asset_url('advisor.webp')}" alt="">
          </div>
          <div class="shelf"><div class="totals">{cells}</div></div>
        </section>""")


def quick_actions():
    actions = [
        ("people", "Tra cứu hồ sơ", 2, ""),
        ("add", "Thêm hồ sơ", 2, "add"),
        ("upload", "Nhập CSV", 2, "import"),
        ("score", "Chấm điểm", 3, ""),
        ("rank", "Xếp hạng Top-K", 4, ""),
        ("chart", "Đánh giá mô hình", 5, ""),
    ]
    buttons = "".join(
        f'<button data-go="{page}" data-task="{task}"><i class="tool-icon {icon}" '
        f'aria-hidden="true"></i>{label}</button>'
        for icon, label, page, task in actions
    )
    st.html(f"""
        <section class="shortcuts">
          <div><h2>Thao tác<br>nhanh</h2>
            <button class="text-link" data-go="1" data-task="stats">Xem thống kê ↓</button>
          </div>
          <div class="quick-grid">{buttons}</div>
        </section>""")


def model_intro():
    st.html(f"""
        <section class="method">
          <div class="method-photo"><img src="{asset_url('analysis.webp')}" loading="lazy"
                   alt="Máy tính hiển thị bảng phân tích dữ liệu"></div>
          <div class="explain">
            <h2>Điểm tiềm năng được tính thế nào?</h2>
            <p>Prioris dùng hồi quy logistic để ước tính xác suất đăng ký tiền gửi kỳ hạn.
            Điểm càng cao, hồ sơ càng được ưu tiên trong nhóm chưa liên hệ.</p>
            <details><summary>Mô hình sử dụng thông tin nào?</summary>
              <p>Số dư bình quân năm, số lần liên hệ trước đây, kết quả chiến dịch trước,
              tình trạng vay mua nhà và vay cá nhân.</p></details>
            <details><summary>Top-K chọn khách hàng ra sao?</summary>
              <p>K là số lượt gọi bạn có thể thực hiện. Prioris loại các hồ sơ đã liên hệ
              hoặc từ chối, rồi lấy tối đa K hồ sơ có điểm cao nhất bằng Heap hoặc sắp xếp.</p></details>
            <button class="text-link" data-go="5">Xem kết quả kiểm thử →</button>
          </div>
        </section>""")


def show_dashboard():
    data = st.session_state.scored
    counts = data.contact_status.value_counts().reindex(list(statuses), fill_value=0)
    campaign_banner(data, counts)
    quick_actions()
    st.html(f"""<div class="section-heading"><h2>Thống kê chiến dịch</h2>
        <span>{escape(st.session_state.origin)} · {len(data):,} hồ sơ</span></div>""")
    dashboard_charts(data, counts, counts["not_contacted"])
    model_intro()


def preview_table(frame):
    """Bảng ngắn cho trang tổng quan. Mã đầu vào đã qua kiểm tra và được thoát HTML."""
    rows = []
    for row in frame.itertuples():
        rows.append(f"""
            <tr><td>{row.rank:02d}</td><td><b>{escape(row.record_id)}</b></td>
            <td><div class="score-bar"><strong>{row.score:.2%}</strong>
            <span class="track" aria-hidden="true"><span style="width:{row.score:.3%}"></span></span></div></td>
            <td>{row.balance:,} €</td><td>{outcomes[row.poutcome]}</td>
            <td><span class="pending">Chưa liên hệ</span></td></tr>""")
    st.html(f"""
        <div class="short-list"><table><thead><tr>
        <th>Hạng</th><th>Mã khách hàng</th><th>Điểm tiềm năng</th><th>Số dư</th>
        <th>Chiến dịch trước</th><th>Trạng thái</th></tr></thead>
        <tbody>{''.join(rows)}</tbody></table></div>""")


def dashboard_charts(data, counts, available):
    left, right = st.columns([1.35, 1], gap="medium")
    with left.container(border=True, key="glass_distribution"):
        st.html('<h2 class="chart-title">Phân bố điểm tiềm năng</h2><div class="chart-note">Số hồ sơ theo khoảng xác suất đăng ký</div>')
        edges = [0, 2, 4, 6, 8, 10, 20, 100]
        bins = pd.cut(data.score * 100, edges, include_lowest=True).value_counts(sort=False)
        labels = [f"{a}–{b}%" for a,b in zip(edges,edges[1:])]
        bars = go.Figure(go.Bar(x=labels, y=bins.tolist(), text=bins.tolist(),
                                textposition="outside", cliponaxis=False,
                                marker_color=["#3f62e6" if n == bins.max() else "#aabefa" for n in bins],
                                hovertemplate="%{x} · %{y} hồ sơ<extra></extra>"))
        bars.update_layout(bargap=.37, barcornerradius=5)
        bars.update_yaxes(gridcolor="#e6ecf5", range=[0, bins.max()*1.24], nticks=5,
                          tickformat=",.0f", dtick=1 if bins.max()<5 else None)
        bars.update_xaxes(automargin=True, tickfont_size=11)
        plot(bars, 222)

    with right.container(border=True, key="glass_status"):
        st.html('<h2 class="chart-title">Trạng thái liên hệ</h2><div class="chart-note">Tỷ trọng trên tổng số hồ sơ</div>')
        # Vòng tròn và chú giải lấy dữ liệu từ cùng một bảng đếm.
        shares = counts / len(data) * 100
        first, second = shares.cumsum().iloc[:2]
        items = "".join(
            f'<div><i style="background:{color}"></i>{label}<b>{share:.1f}%</b></div>'
            for color, label, share in zip([blue, teal, orange], statuses.values(), shares)
        )
        st.html(f"""
            <div class="breakdown">
              <div class="ring" style="background:conic-gradient({blue} {first}%,{teal} 0 {second}%,{orange} 0)">
                 <div><strong>{available:,}</strong>Chờ gọi</div>
              </div>
              <div class="legend">{items}</div>
            </div>
        """)

    with st.container(border=True, key="glass_next"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.html('<h2 class="chart-title">Hồ sơ ưu tiên tiếp theo</h2>',width="content")
            st.page_link(pages[3], label="Xem danh sách →", width="content")
        if available:
            table(priority(data, 5), compact=True)
        else:
            st.info("Đã xử lý tất cả hồ sơ.")


def show_customers():
    state = st.session_state
    data = state.scored
    page_header("Hồ sơ khách hàng", f"{len(state.store):,} hồ sơ trong phiên. Xuất CSV để lưu các thay đổi.")


    def finish(message):
        state.notice = message
        st.rerun()


    @st.dialog("Thêm hồ sơ")
    def add():
        with st.form("add"):
            code = st.text_input("Mã khách hàng", placeholder="KH90001")
            row = inputs()
            if st.form_submit_button("Lưu hồ sơ", type="primary"):
                try:
                    row.update(record_id=code, contact_status="not_contacted")
                    customer = validate(pd.DataFrame([row])).to_dict("records")[0]
                    key = customer["record_id"]
                    if key in state.store:
                        raise ValueError("Mã này đã có trong danh sách.")
                    state.store[key] = customer
                    finish(f"Đã thêm {key}")
                except ValueError as error:
                    st.error(str(error))


    @st.dialog("Nhập danh sách từ CSV")
    def upload():
        st.write("Dùng tệp UTF-8, phân cách bằng dấu phẩy hoặc chấm phẩy. Tối đa 5 MB.")
        st.caption("Nếu thiếu contact_status, các hồ sơ sẽ được đánh dấu chưa liên hệ.")
        download(state.scored[columns].head(3), "Tải mẫu 3 dòng", "mau_ho_so.csv")
        file = st.file_uploader("Chọn CSV", type="csv", max_upload_size=5)
        if file:
            try:
                frame = read_profiles(file.getvalue())
            except (ValueError, pd.errors.ParserError) as error:
                st.error(f"Không thể nhập tệp. {error}")
                return
            st.write(f"{len(frame)} hồ sơ hợp lệ")
            st.dataframe(frame.head(3), hide_index=True)
            confirm = st.checkbox("Thay thế toàn bộ danh sách trong phiên", key=f"confirm_{file.file_id}")
            if st.button("Nhập hồ sơ", disabled=not confirm, type="primary"):
                state.store = {row["record_id"]: row for row in frame.to_dict("records")}
                state.origin = "CSV đã nhập"
                finish("Đã nhập danh sách mới")


    @st.dialog("Cập nhật liên hệ")
    def change(ids):
        code = st.selectbox("Mã khách hàng", ids)
        current = state.store[code]["contact_status"]
        choice = st.radio("Trạng thái", list(statuses), index=list(statuses).index(current),
                          format_func=statuses.get, key="status_" + code)
        if st.button("Lưu trạng thái", type="primary"):
            update_status(state.store, code, choice)
            finish(f"{code} · {statuses[choice]}")


    with st.container(border=True, key="glass_filters"):
        a, b, c = st.columns([1,1,1])
        query = a.text_input("Tìm theo mã", icon=":material/search:", placeholder=f"VD: {next(iter(state.store), 'KH00001')}").strip().upper()
        status = b.selectbox("Trạng thái", ["Tất cả", *statuses.values()])
        sort = c.selectbox("Sắp xếp", ["Theo thứ tự nhập", "Điểm cao nhất", "Số dư cao nhất", "Số dư thấp nhất"])
        if query:
            match = linear_search(state.store.values(), query)
            data = data[data.record_id == query] if match else data[data.record_id.str.contains(query, regex=False)]
        if status != "Tất cả":
            data = data[data.contact_status.map(statuses) == status]
        if sort != "Theo thứ tự nhập":
            field = "score" if sort == "Điểm cao nhất" else "balance"
            data = data.sort_values([field, "record_id"], ascending=[sort == "Số dư thấp nhất", True])
        with st.container(horizontal=True):
            if st.button("Thêm hồ sơ", key="add_profile", type="primary", icon=":material/add:"):
                add()
            if st.button("Cập nhật liên hệ", key="contact_status", icon=":material/phone_in_talk:", disabled=data.empty):
                change(data.record_id.tolist())
            if st.button("Nhập CSV", key="import_csv", icon=":material/upload:"):
                upload()
            download(state.scored[columns], "Xuất toàn bộ CSV", "ho_so.csv")
    st.caption(f"Hiển thị {len(data):,} / {len(state.store):,} hồ sơ")
    if data.empty:
        st.info("Không tìm thấy hồ sơ phù hợp.")
    else:
        table(data)


def show_scoring():
    page_header("Chấm điểm khách hàng", "Thử với một hồ sơ hoặc xem điểm của toàn bộ danh sách.")
    single, batch = st.tabs(["Một hồ sơ", "Toàn bộ danh sách"])
    with single:
        left, right = st.columns([1.4,1])
        with left.form("simulate"):
            st.subheader("Thông tin giả định")
            row = inputs()
            submit = st.form_submit_button("Tính điểm", type="primary")
        with right.container(border=True, key="glass_result"):
            st.subheader("Xác suất đăng ký")
            if submit:
                model, _, _ = train()
                st.session_state.last_score = score_profiles(model, pd.DataFrame([row])).score.iloc[0]

            average = st.session_state.scored.score.mean()
            if "last_score" in st.session_state:
                score = st.session_state.last_score
                st.metric("Lần tính gần nhất", f"{score:.2%}",
                          delta=f"{(score - average) * 100:+.2f} điểm % so với trung bình")
                st.progress(float(score))
                st.caption("Điểm ước lượng dùng để so sánh thứ tự ưu tiên. Hồ sơ giả định chỉ dùng để thử.")
            else:
                st.write("Nhập thông tin ở biểu mẫu rồi chọn Tính điểm.")
            st.divider()
            st.metric("Điểm trung bình của các hồ sơ trong phiên", f"{average:.2%}")
            st.caption("Mô hình gộp các kết quả thất bại, khác và chưa rõ vào nhóm chưa ghi nhận thành công.")
    with batch:
        scored = st.session_state.scored.sort_values(["score", "record_id"], ascending=[False, True])
        st.caption("Điểm được cập nhật tự động từ tất cả hồ sơ trong phiên, kể cả hồ sơ đã liên hệ.")
        download(scored, "Tải bảng điểm", "diem.csv")
        table(scored)


def show_priority():
    state = st.session_state
    count = int(state.scored.contact_status.eq("not_contacted").sum())
    page_header("Danh sách ưu tiên", f"{count:,} hồ sơ chưa liên hệ. Khi điểm bằng nhau, mã nhỏ hơn được ưu tiên.")
    if not count:
        st.info("Đã hết hồ sơ đủ điều kiện.")
        return
    with st.container(border=True, key="glass_selection"):
        a, b = st.columns(2)
        k = a.number_input("Số lượt gọi (K)", 1, 50000, 10, key="limit")
        method = b.radio("Giải thuật", ["Heap", "Sorting"], horizontal=True)
        selected = priority(state.scored, k, method)
        if k > count:
            st.caption(f"Chỉ còn {count} hồ sơ đủ điều kiện nên danh sách có {count} dòng.")
        a, b, c = st.columns(3)
        a.metric("Được chọn", len(selected))
        b.metric("Điểm trung bình", f"{selected.score.mean():.2%}")
        c.metric("Điểm thấp nhất", f"{selected.score.min():.2%}")
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.html('<h2 class="chart-title">Thứ tự liên hệ</h2>', width="content")
        download(selected, "Xuất danh sách ưu tiên", "top_k.csv")
    table(selected)
    with st.form("call"):
        st.subheader("Ghi nhận kết quả liên hệ")
        left, right = st.columns(2)
        code = left.selectbox("Mã trong danh sách", selected.record_id.tolist())
        result = right.selectbox("Kết quả", ["Đã liên hệ", "Từ chối"])
        if st.form_submit_button("Cập nhật và xếp lại", type="primary"):
            update_status(state.store, code, "contacted" if result == "Đã liên hệ" else "declined")
            state.notice = f"Đã cập nhật {code}"
            st.rerun()


def show_evaluation():
    page_header("Đánh giá mô hình", "Chia ngẫu nhiên phân tầng · 70% huấn luyện, 15% xác thực, 15% kiểm thử")
    results = evaluate()
    random_rate = results["Ngẫu nhiên kỳ vọng"].iloc[0]
    left, right = st.columns(2)
    for panel, fields, title, note, unit in [
        (left, ["Logistic", "Thứ tự nguồn"], "Tỷ lệ đăng ký trong Top-K", f"6.782 hồ sơ kiểm thử · Đường đỏ là mức kỳ vọng khi chọn ngẫu nhiên ({random_rate:.2f}%)", "%"),
        (right, ["Heap", "Sorting"], "Thời gian chọn Top-K", "6.782 hồ sơ xác thực · Trung bình 10 lần chạy", " ms"),
    ]:
        with panel.container(border=True, key=f"glass_{fields[0]}"):
            st.subheader(title)
            st.caption(note)
            fig = go.Figure()
            for field, color in zip(fields, [blue, teal]):
                fig.add_bar(x=["Top " + str(k) for k in results.K], y=results[field].tolist(),
                            name=field, marker_color=color, text=[f"{v:.2f}{unit}" for v in results[field]])
            if unit == "%":
                fig.add_hline(y=random_rate, line_dash="dash", line_color="#b64040", line_width=1.6)
                fig.update_yaxes(range=[0, 100])
            fig.update_yaxes(ticksuffix=unit, gridcolor="#E2EBF1", rangemode="tozero")
            fig.update_layout(barcornerradius=5, showlegend=True, legend=dict(orientation="h", y=-.15))
            plot(fig, 310)
    sample = results.iloc[0]
    gap = sample["Logistic"] - random_rate
    st.subheader("So sánh theo quy mô danh sách")
    st.write(f'Với {int(sample.K)} hồ sơ đầu tiên, tỷ lệ đăng ký khi xếp theo điểm là '
             f'{sample["Logistic"]:.2f}%, chênh lệch {gap:+.2f} điểm phần trăm so với mức kỳ vọng khi chọn ngẫu nhiên.')
    st.dataframe(results.rename(columns={"Logistic":"Logistic (%)","Thứ tự nguồn":"Thứ tự nguồn (%)",
                                        "Ngẫu nhiên kỳ vọng": "Ngẫu nhiên kỳ vọng (%)",
                                        "Heap":"Heap (ms)","Sorting":"Sorting (ms)"}).round({"Logistic (%)": 2, "Thứ tự nguồn (%)": 2, "Ngẫu nhiên kỳ vọng (%)": 2,
                                                  "Heap (ms)": 3, "Sorting (ms)": 3}), hide_index=True)
    st.write("Precision@K là tỷ lệ hồ sơ thực sự đăng ký trong K hồ sơ được chọn. Thứ tự nguồn lấy K hồ sơ đầu sau khi sắp tập kiểm thử theo chỉ mục gốc. Mức kỳ vọng khi chọn ngẫu nhiên bằng tỷ lệ đăng ký của cả tập kiểm thử.")
    st.caption("Hai thuật toán được đối chiếu để bảo đảm cùng kết quả. Thời gian phụ thuộc máy chủ. Dữ liệu nhập trong phiên chỉ phục vụ mô phỏng chiến dịch.")
    st.markdown("[Bank Marketing · UCI](https://doi.org/10.24432/C5K306) · Moro, Rita & Cortez (2014) · CC BY 4.0")


def header():
    # Dùng liên kết của Streamlit để chuyển trang mà vẫn giữ được dữ liệu trong phiên.
    menus = {
        1: [("Thống kê chiến dịch", "stats"), ("Top 5 khách hàng", "top"), ("Cách tính điểm", "method")],
        2: [("Tra cứu hồ sơ", ""), ("Thêm hồ sơ", "add"), ("Nhập CSV", "import")],
    }
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        st.html(brand(), width="content")
        with st.container(key="navigation", horizontal=True, vertical_alignment="center"):
            for index, item in enumerate(pages, 1):
                with st.container(key=f"item_{index}", horizontal=True, width="content", gap=None):
                    st.page_link(item, width="content")
                    if index in menus:
                        buttons = "".join(
                            f'<button data-go="{index}" data-task="{task}">{label}</button>'
                            for label, task in menus[index]
                        )
                        st.html(f"""<div class="submenu">
                            <button class="chevron" aria-expanded="false"
                            aria-label="Mở mục {item.title}"></button>
                            <div class="choices">{buttons}</div></div>""", width="content")
        enabled = st.toggle("Tuyết rơi", value=True, key="snow")
        st.html('<button id="toggle-menu" aria-label="Menu" aria-expanded="false"><i></i></button>', width="content")
    return enabled


def footer():
    st.html(f"""
        <footer class="bottom">
          <div>{brand()}<p>Chiến dịch tiền gửi kỳ hạn</p></div>
          <div><b>Khách hàng</b><button data-go="2">Hồ sơ khách hàng</button>
            <button data-go="3">Chấm điểm</button></div>
          <div><b>Chiến dịch</b><button data-go="4">Danh sách ưu tiên</button>
            <button data-go="1" data-task="stats">Thống kê liên hệ</button></div>
          <div><b>Mô hình</b><button data-go="1" data-task="method">Cách tính điểm</button>
            <button data-go="5">Đánh giá mô hình</button></div>
          <button class="up" data-go="{active_index}" aria-label="Về đầu trang">↑</button>
        </footer>
        <div class="credits"><span>Prioris · N5 DSA · HUB</span>
          <a href="https://doi.org/10.24432/C5K306" target="_blank" rel="noopener">Bank Marketing · UCI · CC BY 4.0 ↗</a></div>""")


st.set_page_config(page_title="Prioris · Tiền gửi kỳ hạn", page_icon=":material/finance:",
                   layout="wide", initial_sidebar_state="collapsed")
pages = [
    st.Page(show_dashboard, url_path="dashboard", title="Tổng quan"),
    st.Page(show_customers, url_path="customers", title="Hồ sơ khách hàng"),
    st.Page(show_scoring, url_path="scoring", title="Chấm điểm"),
    st.Page(show_priority, url_path="priority", title="Danh sách ưu tiên"),
    st.Page(show_evaluation, url_path="evaluation", title="Đánh giá mô hình"),
]
page = st.navigation(pages, position="hidden")
active_index = next(i for i, item in enumerate(pages, 1) if item.url_path == page.url_path)
style = stylesheet().replace("ACTIVE_INDEX", str(active_index))
st.html(f"<style>{style}</style>")

state = st.session_state
loader = st.empty()
if "store" not in state:
    loader.html(f"""<div class="startup" role="status">{brand()}
                   <span>Đang chuẩn bị hồ sơ và mô hình…</span><i></i></div>""")
try:
    model, validation, _ = train()
    if "store" not in state:
        state.store = demo_store(validation)
        state.origin = "Dữ liệu minh họa"
    state.scored = score_profiles(model, pd.DataFrame(state.store.values(), columns=columns))
finally:
    loader.empty()

snow_enabled = header()
if "notice" in state:
    st.toast(state.pop("notice"), icon=":material/check_circle:")
with st.container(key=f"view_{active_index}"):
    page.run()
footer()

# Hiệu ứng nằm trong tệp riêng để không trộn mã chuyển động vào thuật toán.
navigation = st.components.v2.component(
    "prioris_menu", js=(ASSETS / "prioris.js").read_text(encoding="utf-8")
)
navigation(key=f"navigation_{active_index}", data=active_index, height=1)
if snow_enabled:
    winter = st.components.v2.component("prioris_winter", js=(ASSETS / "snow.js").read_text(encoding="utf-8"))
    winter(key="snow_scene", data=active_index, height=1)
