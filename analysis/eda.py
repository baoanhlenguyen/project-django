import pandas as pd
import matplotlib

matplotlib.use("Agg")  # Backend không cần giao diện GUI

import matplotlib.pyplot as plt
import numpy as np
import matplotlib.ticker as ticker




# =====================================================
# VẼ TỪ CHÍNH BẢNG bang_phibhg_dn
# Tổng phí BH gốc toàn thị trường theo năm
# =====================================================
def eda(  bang_btbhg,
    bang_btbhg_nv,
    bang_phibhg_dn,
    bang_phibhg_nv,
    reports_id):
    bang_phibhg_dn.to_csv("raw3.csv")
    def chuan_hoa_text(series):
        return (
            series
            .astype(str)
            .str.replace("\n", " ", regex=False)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )


    def lay_nam_tu_ten_cot(col):
        nam = (
            pd.Series([str(col)])
            .str.extract(r"(20\d{2})")
            .iloc[0, 0]
        )
        return nam


    def dinh_dang_so_truc_y(x, pos):
        return f"{x:,.0f}"


    def chuyen_cot_tien_sang_so(df, cot_tien):
        df = df.copy()

        for col in cot_tien:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
            )

            df[col] = pd.to_numeric(df[col], errors="coerce")

        return df


    def xoa_dong_tong_cu(df, cot_ten):
        df = df.copy()

        df[cot_ten] = chuan_hoa_text(df[cot_ten])

        df = df[
            ~df[cot_ten]
            .str.upper()
            .isin(["TGCI", "TCGI", "TỔNG", "TONG", "TOTAL"])
        ].copy()

        return df


    def tao_bang_tong_theo_nam(df, cot_ten, ten_gia_tri):
        """
        Tạo bảng tổng theo năm.

        Input dạng rộng:
        Doanh nghiệp | Phí bảo hiểm gốc/Năm 2025 | Phí bảo hiểm gốc/Năm 2024 ...

        Output:
        Năm | Tổng phí BH gốc
        """

        df = xoa_dong_tong_cu(df, cot_ten)

        cot_nam = [
            col for col in df.columns
            if col != cot_ten
            and lay_nam_tu_ten_cot(col) is not np.nan
        ]

        # bỏ cột không có năm thật sự
        cot_nam = [
            col for col in cot_nam
            if pd.notna(lay_nam_tu_ten_cot(col))
        ]

        df = chuyen_cot_tien_sang_so(df, cot_nam)

        bang_tong = []

        for col in cot_nam:
            nam = lay_nam_tu_ten_cot(col)

            bang_tong.append({
                "Năm": nam,
                ten_gia_tri: df[col].sum()
            })

        bang_tong = pd.DataFrame(bang_tong)

        bang_tong["Năm"] = pd.to_numeric(
            bang_tong["Năm"],
            errors="coerce"
        )

        bang_tong = (
            bang_tong
            .dropna(subset=["Năm"])
            .groupby("Năm", as_index=False)[ten_gia_tri]
            .sum()
            .sort_values("Năm")
            .reset_index(drop=True)
        )

        bang_tong["Năm"] = bang_tong["Năm"].astype(int).astype(str)

        return bang_tong, df


    def them_label_bar(x, y, text, fontsize=8):
        plt.text(
            x,
            y,
            text,
            ha="center",
            va="bottom",
            fontsize=fontsize
        )


    # =====================================================
    # 1. TỔNG PHÍ BH GỐC THEO DOANH NGHIỆP
    # =====================================================

    bang_phi_plot, bang_phibhg_dn_sach = tao_bang_tong_theo_nam(
        df=bang_phibhg_dn,
        cot_ten="Doanh nghiệp",
        ten_gia_tri="Tổng phí BH gốc"
    )
    

    # Tạo dòng Tổng để xuất file pbhg.xlsx
    dong_tong_phi = {"Doanh nghiệp": "Tổng"}

    cot_phi_xuat = [
        col for col in bang_phibhg_dn_sach.columns
        if col != "Doanh nghiệp"
        and pd.notna(lay_nam_tu_ten_cot(col))
    ]

    for col in cot_phi_xuat:
        dong_tong_phi[col] = bang_phibhg_dn_sach[col].sum()

    bang_phibhg_dn_xuat = pd.concat(
        [bang_phibhg_dn_sach, pd.DataFrame([dong_tong_phi])],
        ignore_index=True
    )



    # =====================================================
    # 2. TỔNG BỒI THƯỜNG BH GỐC THEO DOANH NGHIỆP
    # =====================================================

    bang_bt_plot, bang_btbhg_sach = tao_bang_tong_theo_nam(
        df=bang_btbhg,
        cot_ten="Doanh nghiệp",
        ten_gia_tri="Tổng bồi thường BH gốc"
    )

    # Tạo dòng Tổng để xuất file btbhg.xlsx
    dong_tong_bt = {"Doanh nghiệp": "Tổng"}

    cot_bt_xuat = [
        col for col in bang_btbhg_sach.columns
        if col != "Doanh nghiệp"
        and pd.notna(lay_nam_tu_ten_cot(col))
    ]

    for col in cot_bt_xuat:
        dong_tong_bt[col] = bang_btbhg_sach[col].sum()

    bang_btbhg_xuat = pd.concat(
        [bang_btbhg_sach, pd.DataFrame([dong_tong_bt])],
        ignore_index=True
    )

    bang_btbhg_xuat.to_excel("btbhg.xlsx", index=False)



    bang_so_sanh_tong = pd.merge(
        bang_phi_plot,
        bang_bt_plot,
        on="Năm",
        how="inner"
    )

    x = np.arange(len(bang_so_sanh_tong["Năm"]))
    width = 0.35

    plt.figure(figsize=(10, 6))

    plt.bar(
        x - width / 2,
        bang_so_sanh_tong["Tổng phí BH gốc"],
        width=width,
        label="Tổng phí BH gốc"
    )

    plt.bar(
        x + width / 2,
        bang_so_sanh_tong["Tổng bồi thường BH gốc"],
        width=width,
        label="Tổng bồi thường BH gốc"
    )

    plt.xticks(x, bang_so_sanh_tong["Năm"])

    plt.title("So sánh tổng phí BH gốc và bồi thường BH gốc theo năm")
    plt.xlabel("Năm")
    plt.ylabel("Giá trị (tỷ đồng)")

    plt.gca().yaxis.set_major_formatter(
        ticker.FuncFormatter(dinh_dang_so_truc_y)
    )

    for i, value in enumerate(bang_so_sanh_tong["Tổng phí BH gốc"]):
        plt.text(
            x[i] - width / 2,
            value,
            f"{value:,.0f}",
            ha="center",
            va="bottom",
            fontsize=8
        )

    for i, value in enumerate(bang_so_sanh_tong["Tổng bồi thường BH gốc"]):
        plt.text(
            x[i] + width / 2,
            value,
            f"{value:,.0f}",
            ha="center",
            va="bottom",
            fontsize=8
        )

    plt.legend()
    plt.tight_layout()
    plt.savefig(f"analysis/media/reports/{reports_id}/side_by_side_tong_phi_va_btbhg.png", dpi=300)
  


    # =====================================================
    # 6. XUẤT BẢNG SO SÁNH TỔNG
    # =====================================================

    bang_so_sanh_tong["Tỷ lệ bồi thường"] = (
        bang_so_sanh_tong["Tổng bồi thường BH gốc"] /
        bang_so_sanh_tong["Tổng phí BH gốc"]
    )

    bang_so_sanh_tong["Tỷ lệ bồi thường (%)"] = (
        bang_so_sanh_tong["Tỷ lệ bồi thường"] * 100
    ).round(2)



    # =====================================================
    # 7. LINE PLOT: PHÍ BH GỐC CỦA 12 NGHIỆP VỤ QUA CÁC NĂM
    # =====================================================

    bang_phibhg_nv = xoa_dong_tong_cu(
        bang_phibhg_nv,
        cot_ten="Nghiệp vụ bảo hiểm"
    )

    cot_nam_phi_nv = [
        col for col in bang_phibhg_nv.columns
        if col != "Nghiệp vụ bảo hiểm"
        and "phí bảo hiểm gốc" in str(col).lower()
        and pd.notna(lay_nam_tu_ten_cot(col))
    ]

    bang_phibhg_nv = chuyen_cot_tien_sang_so(
        bang_phibhg_nv,
        cot_nam_phi_nv
    )

    bang_phibhg_nv_long = bang_phibhg_nv.melt(
        id_vars="Nghiệp vụ bảo hiểm",
        value_vars=cot_nam_phi_nv,
        var_name="Cột gốc",
        value_name="Phí BH gốc"
    )

    bang_phibhg_nv_long["Năm"] = (
        bang_phibhg_nv_long["Cột gốc"]
        .astype(str)
        .str.extract(r"(20\d{2})")
    )

    bang_phibhg_nv_long["Năm"] = pd.to_numeric(
        bang_phibhg_nv_long["Năm"],
        errors="coerce"
    )

    bang_phibhg_nv_long = (
        bang_phibhg_nv_long
        .dropna(subset=["Năm"])
        .sort_values(["Nghiệp vụ bảo hiểm", "Năm"])
        .reset_index(drop=True)
    )

    bang_plot_phi_nv = bang_phibhg_nv_long.pivot_table(
        index="Năm",
        columns="Nghiệp vụ bảo hiểm",
        values="Phí BH gốc",
        aggfunc="sum"
    ).sort_index()


    plt.figure(figsize=(13, 7))

    for col in bang_plot_phi_nv.columns:
        plt.plot(
            bang_plot_phi_nv.index,
            bang_plot_phi_nv[col],
            marker="o",
            label=col
        )

    plt.title("Tổng phí bảo hiểm gốc của 12 nghiệp vụ qua các năm")
    plt.xlabel("Năm")
    plt.ylabel("Phí bảo hiểm gốc (tỷ đồng)")

    plt.gca().yaxis.set_major_formatter(
        ticker.FuncFormatter(dinh_dang_so_truc_y)
    )

    plt.xticks(bang_plot_phi_nv.index)

    plt.legend(
        title="Nghiệp vụ bảo hiểm",
        bbox_to_anchor=(1.05, 1),
        loc="upper left"
    )

    plt.tight_layout()
    plt.savefig(f"analysis/media/reports/{reports_id}/lineplot_12_nghiep_vu_phi_bhg_all_years.png", dpi=300)
   


    # =====================================================
    # 8. LINE PLOT: BỒI THƯỜNG BH GỐC CỦA 12 NGHIỆP VỤ QUA CÁC NĂM
    # Chỉ lấy Bồi thường bảo hiểm gốc, không lấy TNGL
    # =====================================================

    bang_btbhg_nv = xoa_dong_tong_cu(
        bang_btbhg_nv,
        cot_ten="Nghiệp vụ bảo hiểm"
    )

    cot_nam_btbhg_nv = [
        col for col in bang_btbhg_nv.columns
        if col != "Nghiệp vụ bảo hiểm"
        and "bồi thường bảo hiểm gốc" in str(col).lower()
        and "trách nhiệm giữ lại" not in str(col).lower()
        and "tngl" not in str(col).lower()
        and pd.notna(lay_nam_tu_ten_cot(col))
    ]

    bang_btbhg_nv = chuyen_cot_tien_sang_so(
        bang_btbhg_nv,
        cot_nam_btbhg_nv
    )

    bang_btbhg_nv_long = bang_btbhg_nv.melt(
        id_vars="Nghiệp vụ bảo hiểm",
        value_vars=cot_nam_btbhg_nv,
        var_name="Cột gốc",
        value_name="Bồi thường BH gốc"
    )

    bang_btbhg_nv_long["Năm"] = (
        bang_btbhg_nv_long["Cột gốc"]
        .astype(str)
        .str.extract(r"(20\d{2})")
    )

    bang_btbhg_nv_long["Năm"] = pd.to_numeric(
        bang_btbhg_nv_long["Năm"],
        errors="coerce"
    )

    bang_btbhg_nv_long = (
        bang_btbhg_nv_long
        .dropna(subset=["Năm"])
        .sort_values(["Nghiệp vụ bảo hiểm", "Năm"])
        .reset_index(drop=True)
    )

    bang_plot_btbhg_nv = bang_btbhg_nv_long.pivot_table(
        index="Năm",
        columns="Nghiệp vụ bảo hiểm",
        values="Bồi thường BH gốc",
        aggfunc="sum"
    ).sort_index()

    bang_plot_btbhg_nv.to_excel("tong_btbhg_12_nghiep_vu_lineplot.xlsx")

    plt.figure(figsize=(13, 7))

    for col in bang_plot_btbhg_nv.columns:
        plt.plot(
            bang_plot_btbhg_nv.index,
            bang_plot_btbhg_nv[col],
            marker="o",
            label=col
        )

    plt.title("Bồi thường bảo hiểm gốc của 12 nghiệp vụ qua các năm")
    plt.xlabel("Năm")
    plt.ylabel("Bồi thường BH gốc (tỷ đồng)")

    plt.gca().yaxis.set_major_formatter(
        ticker.FuncFormatter(dinh_dang_so_truc_y)
    )

    plt.xticks(bang_plot_btbhg_nv.index)

    plt.legend(
        title="Nghiệp vụ bảo hiểm",
        bbox_to_anchor=(1.05, 1),
        loc="upper left"
    )

    plt.tight_layout()
    plt.savefig(f"analysis/media/reports/{reports_id}/lineplot_12_nghiep_vu_btbhg_all_years.png", dpi=300)
   




    # Nếu đang có sẵn bang_phibhg_dn thì dùng luôn
    bang_plot = bang_phibhg_dn.copy()

    # Bỏ dòng Tổng
    bang_plot = bang_plot[
        bang_plot["Doanh nghiệp"].astype(str).str.strip().str.upper() != "TỔNG"
    ].copy()

    cot_nam = [
         "Phí bảo hiểm gốc (*)/Năm 2018",
         "Phí bảo hiểm gốc (*)/Năm 2019",
        "Phí bảo hiểm gốc (*)/Năm 2020",
        "Phí bảo hiểm gốc (*)/Năm 2021",
        "Phí bảo hiểm gốc (*)/Năm 2022",
        "Phí bảo hiểm gốc (*)/Năm 2023",
        "Phí bảo hiểm gốc (*)/Năm 2024",
        "Phí bảo hiểm gốc (*)/Năm 2025"
    ]

    for col in cot_nam:
        bang_plot[col] = pd.to_numeric(bang_plot[col], errors="coerce")

    # Chia nhóm theo phí BH gốc năm 2025
    cot_xep_hang = "Phí bảo hiểm gốc (*)/Năm 2025"

    top_7 = (
        bang_plot
        .sort_values(cot_xep_hang, ascending=False)
        .head(7)
        .copy()
    )

    bottom_7 = (
        bang_plot
        .sort_values(cot_xep_hang, ascending=True)
        .head(7)
        .copy()
    )

    nam_hien_thi = ["2018","2019","2020", "2021", "2022", "2023", "2024", "2025"]


    # ===============================
    # Line plot top 16
    # ===============================
    plt.figure(figsize=(14, 8))

    for _, row in top_7.iterrows():
        plt.plot(
            nam_hien_thi,
            row[cot_nam].values,
            marker="o",
            linewidth=2,
            label=row["Doanh nghiệp"]
        )

    plt.title("Xu hướng phí BH gốc của 7 doanh nghiệp cao nhất")
    plt.xlabel("Năm")
    plt.ylabel("Phí BH gốc (tỷ đồng)")
    plt.gca().yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, pos: f"{x:,.0f}")
    )
    plt.grid(axis="y", linestyle="--", alpha=0.3)

    plt.legend(
        title="Doanh nghiệp",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        fontsize=8
    )

    plt.tight_layout()
    plt.savefig(f"analysis/media/reports/{reports_id}/lineplot_top_7_phi_bhg_dn.png", dpi=300)
    


    # ===============================
    # Line plot bottom 16
    # ===============================
    plt.figure(figsize=(14, 8))

    for _, row in bottom_7.iterrows():
        plt.plot(
            nam_hien_thi,
            row[cot_nam].values,
            marker="o",
            linewidth=2,
            label=row["Doanh nghiệp"]
        )

    plt.title("Xu hướng phí BH gốc của 7 doanh nghiệp thấp nhất")
    plt.xlabel("Năm")
    plt.ylabel("Phí BH gốc (tỷ đồng)")
    plt.gca().yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, pos: f"{x:,.0f}")
    )
    plt.grid(axis="y", linestyle="--", alpha=0.3)

    plt.legend(
        title="Doanh nghiệp",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        fontsize=8
    )

    plt.tight_layout()
    plt.savefig(f"analysis/media/reports/{reports_id}/lineplot_bottom_7_phi_bhg_dn.png", dpi=300)
    





    # Nếu đang có sẵn bang_phibhg_dn thì dùng luôn
    bang_plot = bang_btbhg.copy()

    # Bỏ dòng Tổng
    bang_plot = bang_plot[
        bang_plot["Doanh nghiệp"].astype(str).str.strip().str.upper() != "TỔNG"
    ].copy()

    cot_nam = [
         "Bồi thường bảo hiểm gốc/Năm 2018",
        "Bồi thường bảo hiểm gốc/Năm 2019",
        "Bồi thường bảo hiểm gốc/Năm 2020",
        "Bồi thường bảo hiểm gốc/Năm 2021",
        "Bồi thường bảo hiểm gốc/Năm 2022",
        "Bồi thường bảo hiểm gốc/Năm 2023",
        "Bồi thường bảo hiểm gốc/Năm 2024",
        "Bồi thường bảo hiểm gốc/Năm 2025"
    ]

    for col in cot_nam:
        bang_plot[col] = pd.to_numeric(bang_plot[col], errors="coerce")

    # Chia nhóm theo phí BH gốc năm 2025
    cot_xep_hang = "Bồi thường bảo hiểm gốc/Năm 2025"

    top_7 = (
        bang_plot
        .sort_values(cot_xep_hang, ascending=False)
        .head(7)
        .copy()
    )

    bottom_7 = (
        bang_plot
        .sort_values(cot_xep_hang, ascending=True)
        .head(7)
        .copy()
    )

    nam_hien_thi = ["2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025"]


    # ===============================
    # Line plot top 16
    # ===============================
    plt.figure(figsize=(14, 8))

    for _, row in top_7.iterrows():
        plt.plot(
            nam_hien_thi,
            row[cot_nam].values,
            marker="o",
            linewidth=2,
            label=row["Doanh nghiệp"]
        )

    plt.title("Xu hướng bồi thường BH gốc của 7 doanh nghiệp cao nhất")
    plt.xlabel("Năm")
    plt.ylabel("Bồi thường BH gốc (tỷ đồng)")
    plt.gca().yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, pos: f"{x:,.0f}")
    )
    plt.grid(axis="y", linestyle="--", alpha=0.3)

    plt.legend(
        title="Doanh nghiệp",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        fontsize=8
    )

    plt.tight_layout()
    plt.savefig(f"analysis/media/reports/{reports_id}/lineplot_top_7_bt_bhg_dn.png", dpi=300)
  


    # ===============================
    # Line plot bottom 16
    # ===============================
    plt.figure(figsize=(14, 8))

    for _, row in bottom_7.iterrows():
        plt.plot(
            nam_hien_thi,
            row[cot_nam].values,
            marker="o",
            linewidth=2,
            label=row["Doanh nghiệp"]
        )

    plt.title("Xu hướng bồi thường BH gốc của 7 doanh nghiệp thấp nhất")
    plt.xlabel("Năm")
    plt.ylabel("Bồi thường BH gốc (tỷ đồng)")
    plt.gca().yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, pos: f"{x:,.0f}")
    )
    plt.grid(axis="y", linestyle="--", alpha=0.3)

    plt.legend(
        title="Doanh nghiệp",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        fontsize=8
    )

    plt.tight_layout()
    plt.savefig(f"analysis/media/reports/{reports_id}/lineplot_bottom_7_bt_bhg_dn.png", dpi=300)
    