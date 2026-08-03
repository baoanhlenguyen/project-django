import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.ticker as ticker
from .function1 import  chuyen_so_ca_df, chuyen_so_viet_nam, format_cot_nam, format_ty_dong_df
import re
def taodb(report_id, bang_nghiep_vu_join, bang_doanh_nghiep_join):
    bang_doanh_nghiep_join = chuyen_so_ca_df(bang_doanh_nghiep_join)
    bang_nghiep_vu_join = chuyen_so_ca_df(bang_nghiep_vu_join)
    bang_doanh_nghiep_join = bang_doanh_nghiep_join[
        ~bang_doanh_nghiep_join["Doanh nghiệp"]
        .str.upper()
        .isin(["TGCI", "TCGI", "TỔNG", "TONG", "TOTAL"])
    ].copy()
    

    bang_doanh_nghiep_join = format_ty_dong_df(bang_doanh_nghiep_join, lam_tron = 2)
    bang_doanh_nghiep_join = bang_doanh_nghiep_join.drop(columns=["Phí bảo hiểm gốc (*)/% tăng giảm", "Phí bảo hiểm gốc (*)", "Doanh nghiệp/Phí bảo hiểm gốc (*)", "Phí bảo hiểm gốc (*)/Cùng kỳ năm trước"],
                                                        errors="ignore")
    bang_doanh_nghiep_join = bang_doanh_nghiep_join[sorted(bang_doanh_nghiep_join.columns)]

    cot_phi_goc =  ["Doanh nghiệp"]+ [
        col for col in bang_doanh_nghiep_join.columns
        if "phí bảo hiểm gốc" in str(col).lower() and "năm" in str(col).lower()
    ]
    bang_phibhg_dn = bang_doanh_nghiep_join[cot_phi_goc]

    

    cot_dn_2025 =  ["Doanh nghiệp"]+[
        col for col in bang_doanh_nghiep_join.columns
        if "năm" not in str(col).lower() and str(col).lower() != "Doanh nghiệp"
    ]

    bang_datadn_2025 = bang_doanh_nghiep_join[cot_dn_2025]
  

    cot_btbhg = ["Doanh nghiệp"]+ [
        col for col in bang_doanh_nghiep_join.columns
        if ("bồi thường" in str(col).lower() and "năm" in str(col).lower())
    ]

    bang_btbhg = bang_doanh_nghiep_join[cot_btbhg]
  

    bang_nghiep_vu_join["Phí bảo hiểm gốc/Năm 2025"] = (bang_nghiep_vu_join["Phí bảo hiểm gốc (*)"]/1000).round(0)

    bang_nghiep_vu_join["Tăng/giảm/Năm 2025"] = bang_nghiep_vu_join["Phí bảo hiểm gốc/Năm 2025"] - bang_nghiep_vu_join["Phí bảo hiểm gốc/Năm 2024"]
    bang_nghiep_vu_join["Tăng trưởng (%)/Năm 2025"] = bang_nghiep_vu_join["% tăng trưởng"]
    bang_nghiep_vu_join = bang_nghiep_vu_join.drop(columns=["Phí bảo hiểm gốc (*)/Cùng kỳ năm trước", "Phí bảo hiểm gốc (*)/% tăng giảm","Phí bảo hiểm gốc (*)/ Năm 2025","Bồi thường thuộc TNGL/Năm 2025","Phí bảo hiểm gốc (*)/Năm 2025", "Phí bảo hiểm gốc (*)", "Phí bảo hiểm gốc (*)/Kỳ báo cáo", "Tỉ trọng"],
                                                        errors="ignore")

    bang_nghiep_vu_join["Bồi thường bảo hiểm gốc/Năm 2025"] = (bang_nghiep_vu_join["Bồi thường bảo hiểm gốc"]/1000).round(0)
    bang_nghiep_vu_join["Bồi thường thuộc trách nhiệm giữ lại/Năm 2025"] = (bang_nghiep_vu_join["Bồi thường thuộc TNGL"]/1000).round(0)
    bang_nghiep_vu_join = bang_nghiep_vu_join[sorted(bang_nghiep_vu_join.columns)]

    cot_phi_goc_nv =  ["Nghiệp vụ bảo hiểm"]+ [
        col for col in bang_nghiep_vu_join.columns
        if "phí bảo hiểm gốc" in str(col).lower() and "năm" in str(col).lower()
    ]
    bang_phibhg_nv = bang_nghiep_vu_join[cot_phi_goc_nv]

  

    cot_nv_2025 =  ["Nghiệp vụ bảo hiểm"] + [
        col for col in bang_nghiep_vu_join.columns
        if "năm" not in str(col).lower() and str(col).lower() != "nghiệp vụ bảo hiểm"
    ]
    bang_datanv_2025 = bang_nghiep_vu_join[cot_nv_2025]
  



    cot_btbhg_nv = ["Nghiệp vụ bảo hiểm"]+ [
        col for col in bang_nghiep_vu_join.columns
        if ("bồi thường" in str(col).lower() and "năm" in str(col).lower())
    ]

    bang_btbhg_nv = bang_nghiep_vu_join[cot_btbhg_nv]


    # =====================================================
    # LONG FORMAT BẢNG PHÍ BH GỐC DOANH NGHIỆP
    # Output: pbhg_l.xlsx
    # Format: Doanh nghiệp | Năm | Phí BHG
    # =====================================================

    bang_phibhg_dn_l = bang_phibhg_dn.copy()

    bang_phibhg_dn_l["Doanh nghiệp"] = (
        bang_phibhg_dn_l["Doanh nghiệp"]
        .astype(str)
        .str.replace("\n", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    bang_phibhg_dn_l = bang_phibhg_dn_l[
        ~bang_phibhg_dn_l["Doanh nghiệp"]
        .str.upper()
        .isin(["TGCI", "TCGI", "TỔNG", "TONG", "TOTAL"])
    ].copy()

    cot_phi_bhg_dn = [
        col for col in bang_phibhg_dn_l.columns
        if col != "Doanh nghiệp"
        and "phí bảo hiểm gốc" in str(col).lower()
        and "năm" in str(col).lower()
    ]



    bang_phibhg_dn_l = bang_phibhg_dn_l.melt(
        id_vars="Doanh nghiệp",
        value_vars=cot_phi_bhg_dn,
        var_name="Cột gốc",
        value_name="Phí BHG"
    )

    bang_phibhg_dn_l["Năm"] = (
        bang_phibhg_dn_l["Cột gốc"]
        .astype(str)
        .str.extract(r"(20\d{2})")
    )

    bang_phibhg_dn_l["Năm"] = pd.to_numeric(
        bang_phibhg_dn_l["Năm"],
        errors="coerce"
    )

    bang_phibhg_dn_l = bang_phibhg_dn_l[
        ["Doanh nghiệp", "Năm", "Phí BHG"]
    ].copy()

    bang_phibhg_dn_l = (
        bang_phibhg_dn_l
        .dropna(subset=["Năm"])
        .sort_values(["Doanh nghiệp", "Năm"])
        .reset_index(drop=True)
    )

    bang_phibhg_dn_l["Năm"] = bang_phibhg_dn_l["Năm"].astype(int)
    bang_phibhg_dn_l = format_cot_nam(bang_phibhg_dn_l)


    # =====================================================
    # LONG FORMAT BẢNG BỒI THƯỜNG BH GỐC DOANH NGHIỆP
    # Output: btbhg_l.xlsx
    # Format: Doanh nghiệp | Năm | Bồi thường BHG
    # =====================================================

    bang_btbhg_l = bang_btbhg.copy()

    bang_btbhg_l["Doanh nghiệp"] = (
        bang_btbhg_l["Doanh nghiệp"]
        .astype(str)
        .str.replace("\n", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    bang_btbhg_l = bang_btbhg_l[
        ~bang_btbhg_l["Doanh nghiệp"]
        .str.upper()
        .isin(["TGCI", "TCGI", "TỔNG", "TONG", "TOTAL"])
    ].copy()

    cot_btbhg_dn = [
        col for col in bang_btbhg_l.columns
        if col != "Doanh nghiệp"
        and "bồi thường" in str(col).lower()
        and "năm" in str(col).lower()
    ]


    bang_btbhg_l = bang_btbhg_l.melt(
        id_vars="Doanh nghiệp",
        value_vars=cot_btbhg_dn,
        var_name="Cột gốc",
        value_name="Bồi thường BHG"
    )

    bang_btbhg_l["Năm"] = (
        bang_btbhg_l["Cột gốc"]
        .astype(str)
        .str.extract(r"(20\d{2})")
    )

    bang_btbhg_l["Năm"] = pd.to_numeric(
        bang_btbhg_l["Năm"],
        errors="coerce"
    )

    bang_btbhg_l = bang_btbhg_l[
        ["Doanh nghiệp", "Năm", "Bồi thường BHG"]
    ].copy()

    bang_btbhg_l = (
        bang_btbhg_l
        .dropna(subset=["Năm"])
        .sort_values(["Doanh nghiệp", "Năm"])
        .reset_index(drop=True)
    )

    bang_btbhg_l["Năm"] = bang_btbhg_l["Năm"].astype(int)
    bang_btbhg_l = format_cot_nam(bang_btbhg_l)

    bang_so_dn = pd.merge(bang_btbhg_l, bang_phibhg_dn_l, on=['Doanh nghiệp', 'Năm'], how='inner')

    # =====================================================
    # LONG FORMAT BẢNG PHÍ BH GỐC NGHIỆP VỤ
    # Output: pbhg_nv_l.xlsx
    # Format: Nghiệp vụ bảo hiểm | Năm | Phí BHG
    # =====================================================

    bang_phibhg_nv_l = bang_phibhg_nv.copy()

    bang_phibhg_nv_l["Nghiệp vụ bảo hiểm"] = (
        bang_phibhg_nv_l["Nghiệp vụ bảo hiểm"]
        .astype(str)
        .str.replace("\n", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    bang_phibhg_nv_l = bang_phibhg_nv_l[
        ~bang_phibhg_nv_l["Nghiệp vụ bảo hiểm"]
        .str.upper()
        .isin(["TỔNG", "TONG", "TOTAL"])
    ].copy()

    cot_phi_bhg_nv = [
        col for col in bang_phibhg_nv_l.columns
        if col != "Nghiệp vụ bảo hiểm"
        and "phí bảo hiểm gốc" in str(col).lower()
        and "năm" in str(col).lower()
    ]



    bang_phibhg_nv_l = bang_phibhg_nv_l.melt(
        id_vars="Nghiệp vụ bảo hiểm",
        value_vars=cot_phi_bhg_nv,
        var_name="Cột gốc",
        value_name="Số tiền"
    )

    bang_phibhg_nv_l["Năm"] = (
        bang_phibhg_nv_l["Cột gốc"]
        .astype(str)
        .str.extract(r"(20\d{2})")
    )

    bang_phibhg_nv_l["Năm"] = pd.to_numeric(
        bang_phibhg_nv_l["Năm"],
        errors="coerce"
    )

    bang_phibhg_nv_l = bang_phibhg_nv_l[
        ["Nghiệp vụ bảo hiểm", "Năm", "Số tiền"]
    ].copy()

    bang_phibhg_nv_l = (
        bang_phibhg_nv_l
        .dropna(subset=["Năm"])
        .sort_values(["Nghiệp vụ bảo hiểm", "Năm"])
        .reset_index(drop=True)
    )

    bang_phibhg_nv_l["Năm"] = bang_phibhg_nv_l["Năm"].astype(int)
    bang_phibhg_nv_l = format_cot_nam(bang_phibhg_nv_l)
   


    # =====================================================
    # LONG FORMAT BẢNG BỒI THƯỜNG NGHIỆP VỤ
    # Output: btbhg_nv_l.xlsx
    # Format: Nghiệp vụ bảo hiểm | Năm | Loại bồi thường | Giá trị
    # Vì bảng này có cả:
    # - Bồi thường bảo hiểm gốc
    # - Bồi thường thuộc trách nhiệm giữ lại / TNGL
    # =====================================================

    bang_btbhg_nv_l = bang_btbhg_nv.copy()

    bang_btbhg_nv_l["Nghiệp vụ bảo hiểm"] = (
        bang_btbhg_nv_l["Nghiệp vụ bảo hiểm"]
        .astype(str)
        .str.replace("\n", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    bang_btbhg_nv_l = bang_btbhg_nv_l[
        ~bang_btbhg_nv_l["Nghiệp vụ bảo hiểm"]
        .str.upper()
        .isin(["TỔNG", "TONG", "TOTAL"])
    ].copy()

    cot_btbhg_nv = [
        col for col in bang_btbhg_nv_l.columns
        if col != "Nghiệp vụ bảo hiểm"
        and "bồi thường" in str(col).lower()
        and "năm" in str(col).lower()
    ]


    bang_btbhg_nv_l = bang_btbhg_nv_l.melt(
        id_vars="Nghiệp vụ bảo hiểm",
        value_vars=cot_btbhg_nv,
        var_name="Cột gốc",
        value_name= "Số tiền"
    )

    bang_btbhg_nv_l["Năm"] = (
        bang_btbhg_nv_l["Cột gốc"]
        .astype(str)
        .str.extract(r"(20\d{2})")
    )

    bang_btbhg_nv_l["Năm"] = pd.to_numeric(
        bang_btbhg_nv_l["Năm"],
        errors="coerce"
    )

    bang_btbhg_nv_l["Loại bồi thường"] = np.where(
        bang_btbhg_nv_l["Cột gốc"]
        .astype(str)
        .str.lower()
        .str.contains("bồi thường bảo hiểm gốc"),
        "Bồi thường bảo hiểm gốc",
        "Bồi thường thuộc trách nhiệm giữ lại"
    )

    bang_btbhg_nv_l = bang_btbhg_nv_l[
        ["Nghiệp vụ bảo hiểm", "Loại bồi thường","Năm", "Số tiền"]
    ].copy()


    bang_btbhg_nv_l = (
        bang_btbhg_nv_l
        .dropna(subset=["Năm"])
        .sort_values(["Nghiệp vụ bảo hiểm", "Loại bồi thường", "Năm"])
        .reset_index(drop=True)
    )

    bang_btbhg_nv_l["Năm"] = bang_btbhg_nv_l["Năm"].astype(int)
    bang_btbhg_nv_l = format_cot_nam(bang_btbhg_nv_l)



    


    # =====================================================
    # HÀM DÙNG CHUNG
    # =====================================================

    def lay_nam(col):
        match = re.search(r"(20\d{2})", str(col))
        if match:
            return match.group(1)
        return None


    def chuyen_sang_so(series):
        """
        Dùng cho dữ liệu đã là số hoặc text dạng 56,676.77.
        Không nhân/chia đơn vị.
        """
        return pd.to_numeric(
            series.astype(str)
            .str.replace(",", "", regex=False)
            .str.strip(),
            errors="coerce"
        )


    def xoa_dong_tong(df, cot_ten):
        df = df.copy()

        df[cot_ten] = (
            df[cot_ten]
            .astype(str)
            .str.replace("\n", " ", regex=False)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

        df = df[
            ~df[cot_ten]
            .str.upper()
            .isin(["TỔNG", "TONG", "TOTAL", "TGCI", "TCGI"])
        ].copy()

        return df


    def chuyen_bang_rong_sang_long(df, cot_ten, ten_gia_tri):
        """
        Chuyển bảng dạng rộng:
        Doanh nghiệp | Phí/Năm 2020 | Phí/Năm 2021 ...

        Sang dạng long:
        Doanh nghiệp | Năm | Giá trị
        """

        df = xoa_dong_tong(df, cot_ten)

        cot_nam = [
            col for col in df.columns
            if col != cot_ten and lay_nam(col) is not None
        ]

        for col in cot_nam:
            df[col] = chuyen_sang_so(df[col])

        df_long = df.melt(
            id_vars=cot_ten,
            value_vars=cot_nam,
            var_name="Cột gốc",
            value_name=ten_gia_tri
        )

        df_long["Năm"] = df_long["Cột gốc"].apply(lay_nam)

        df_long = df_long.drop(columns=["Cột gốc"])

        df_long = df_long.dropna(subset=["Năm"])

        df_long["Năm"] = df_long["Năm"].astype(int)

        return df_long


    # =====================================================
    # 1. TỶ LỆ BỒI THƯỜNG / PHÍ GỐC THEO DOANH NGHIỆP
    # =====================================================

    phi_dn_long = chuyen_bang_rong_sang_long(
        df=bang_phibhg_dn,
        cot_ten="Doanh nghiệp",
        ten_gia_tri="Phí BH gốc"
    )

    bt_dn_long = chuyen_bang_rong_sang_long(
        df=bang_btbhg,
        cot_ten="Doanh nghiệp",
        ten_gia_tri="Bồi thường BH gốc"
    )

    ty_le_bt_dn = pd.merge(
        phi_dn_long,
        bt_dn_long,
        on=["Doanh nghiệp", "Năm"],
        how="inner"
    )

    ty_le_bt_dn["Tỷ lệ bồi thường"] = (
        ty_le_bt_dn["Bồi thường BH gốc"] /
        ty_le_bt_dn["Phí BH gốc"]
    )

    ty_le_bt_dn["Tỷ lệ bồi thường (%)"] = (
        ty_le_bt_dn["Tỷ lệ bồi thường"] * 100
    ).round(2)

    ty_le_bt_dn = ty_le_bt_dn[
        [
            "Doanh nghiệp",
            "Năm",
            "Phí BH gốc",
            "Bồi thường BH gốc",
            "Tỷ lệ bồi thường",
            "Tỷ lệ bồi thường (%)"
        ]
    ].sort_values(["Doanh nghiệp", "Năm"]).reset_index(drop=True)


    # =====================================================
    # 2. TỶ LỆ BỒI THƯỜNG / PHÍ GỐC THEO NGHIỆP VỤ
    # =====================================================

    phi_nv_long = chuyen_bang_rong_sang_long(
        df=bang_phibhg_nv,
        cot_ten="Nghiệp vụ bảo hiểm",
        ten_gia_tri="Phí BH gốc"
    )

    bt_nv_long = chuyen_bang_rong_sang_long(
        df=bang_btbhg_nv,
        cot_ten="Nghiệp vụ bảo hiểm",
        ten_gia_tri="Bồi thường BH gốc"
    )

    ty_le_bt_nv = pd.merge(
        phi_nv_long,
        bt_nv_long,
        on=["Nghiệp vụ bảo hiểm", "Năm"],
        how="inner"
    )

    ty_le_bt_nv["Tỷ lệ bồi thường"] = (
        ty_le_bt_nv["Bồi thường BH gốc"] /
        ty_le_bt_nv["Phí BH gốc"]
    )

    ty_le_bt_nv["Tỷ lệ bồi thường (%)"] = (
        ty_le_bt_nv["Tỷ lệ bồi thường"] * 100
    ).round(2)

    ty_le_bt_nv = ty_le_bt_nv[
        [
            "Nghiệp vụ bảo hiểm",
            "Năm",
            "Phí BH gốc",
            "Bồi thường BH gốc",
            "Tỷ lệ bồi thường",
            "Tỷ lệ bồi thường (%)"
        ]
    ].sort_values(["Nghiệp vụ bảo hiểm", "Năm"]).reset_index(drop=True)


    # =====================================================
    # 3. KIỂM TRA KẾT QUẢ
    # =====================================================



   



    # ===============================
    # 1. HÀM CHUYỂN SỐ
    # ===============================


    # ===============================
    # 2. ĐỌC FILE
    # ===============================
 
  


    # =====================================================
    # 1. HÀM CHUYỂN SỐ
    # =====================================================

    
    def lay_nam(col):
        match = re.search(r"(20\d{2})", str(col))
        if match:
            return int(match.group(1))
        return None


    def chuan_hoa_ten_nv(df):
        df = df.copy()

        df["Nghiệp vụ bảo hiểm"] = (
            df["Nghiệp vụ bảo hiểm"]
            .astype(str)
            .str.replace("\n", " ", regex=False)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

        df = df[
            ~df["Nghiệp vụ bảo hiểm"]
            .str.upper()
            .isin(["TỔNG", "TONG", "TOTAL"])
        ].copy()

        return df


    # =====================================================
    # 2. ĐỌC FILE DẠNG TEXT ĐỂ KHÔNG MẤT DẤU . ,
    # =====================================================

    bang_phibhg_nv = chuan_hoa_ten_nv(bang_phibhg_nv)
    bang_btbhg_nv = chuan_hoa_ten_nv(bang_btbhg_nv)


    # =====================================================
    # 3. CHỌN CỘT PHÍ BH GỐC
    # =====================================================

    cot_phi = [
        col for col in bang_phibhg_nv.columns
        if "phí bảo hiểm gốc" in str(col).lower()
        and lay_nam(col) is not None
    ]

    # Chuyển số
    for col in cot_phi:
        bang_phibhg_nv[col] = bang_phibhg_nv[col].apply(chuyen_so_viet_nam)


    # =====================================================
    # 4. CHỌN CỘT BỒI THƯỜNG BH GỐC
    # KHÔNG LẤY BỒI THƯỜNG TNGL
    # =====================================================

    cot_btbhg = [
        col for col in bang_btbhg_nv.columns
        if "bồi thường bảo hiểm gốc" in str(col).lower()
        and "trách nhiệm giữ lại" not in str(col).lower()
        and "tngl" not in str(col).lower()
        and lay_nam(col) is not None
    ]

    # Chuyển số
    for col in cot_btbhg:
        bang_btbhg_nv[col] = bang_btbhg_nv[col].apply(chuyen_so_viet_nam)


    # =====================================================
    # 5. CHUYỂN PHÍ SANG LONG
    # =====================================================

    phi_long = bang_phibhg_nv.melt(
        id_vars="Nghiệp vụ bảo hiểm",
        value_vars=cot_phi,
        var_name="Cột phí",
        value_name="Phí BH gốc"
    )

    phi_long["Năm"] = phi_long["Cột phí"].apply(lay_nam)

    phi_long = phi_long.drop(columns=["Cột phí"])


    # =====================================================
    # 6. CHUYỂN BỒI THƯỜNG SANG LONG
    # =====================================================

    bt_long = bang_btbhg_nv.melt(
        id_vars="Nghiệp vụ bảo hiểm",
        value_vars=cot_btbhg,
        var_name="Cột bồi thường",
        value_name="Bồi thường BH gốc"
    )

    bt_long["Năm"] = bt_long["Cột bồi thường"].apply(lay_nam)

    bt_long = bt_long.drop(columns=["Cột bồi thường"])


    # =====================================================
    # 7. GỘP TRƯỜNG HỢP BỊ TRÙNG NGHIỆP VỤ + NĂM
    # =====================================================

    phi_long = (
        phi_long
        .groupby(["Nghiệp vụ bảo hiểm", "Năm"], as_index=False)["Phí BH gốc"]
        .sum()
    )

    bt_long = (
        bt_long
        .groupby(["Nghiệp vụ bảo hiểm", "Năm"], as_index=False)["Bồi thường BH gốc"]
        .sum()
    )


    # =====================================================
    # 8. MERGE PHÍ VÀ BỒI THƯỜNG
    # =====================================================

    ty_le_bt_nv = pd.merge(
        phi_long,
        bt_long,
        on=["Nghiệp vụ bảo hiểm", "Năm"],
        how="inner"
    )

    ty_le_bt_nv["Tỷ lệ bồi thường (%)"] = (
        ty_le_bt_nv["Bồi thường BH gốc"]
        / ty_le_bt_nv["Phí BH gốc"]
        * 100
    )

    ty_le_bt_nv["Tỷ lệ bồi thường (%)"] = (
        ty_le_bt_nv["Tỷ lệ bồi thường (%)"]
        .replace([np.inf, -np.inf], np.nan)
        .round(2)
    )



    # =====================================================
    # 9. PIVOT THÀNH BẢNG VẼ LINE PLOT
    # =====================================================

    bang_plot_ty_le_nv = ty_le_bt_nv.pivot_table(
        index="Năm",
        columns="Nghiệp vụ bảo hiểm",
        values="Tỷ lệ bồi thường (%)",
        aggfunc="mean"
    ).sort_index()


    # Tính tổng phí BH gốc theo nghiệp vụ qua tất cả các năm
    tong_phi_theo_nv = (
        phi_long
        .groupby("Nghiệp vụ bảo hiểm", as_index=False)["Phí BH gốc"]
        .sum()
        .sort_values("Phí BH gốc", ascending=False)
    )

    # Nhóm 1: top 6 nghiệp vụ có phí BH gốc cao nhất
    nhom_1 = tong_phi_theo_nv.head(6)["Nghiệp vụ bảo hiểm"].tolist()

    # Nhóm 2: các nghiệp vụ còn lại
    nhom_2 = tong_phi_theo_nv.iloc[6:]["Nghiệp vụ bảo hiểm"].tolist()




    # =====================================================
    # 11. HÀM VẼ LINE PLOT
    # =====================================================

    def ve_lineplot_ty_le(df_plot, ds_nv, title, filename):
        plt.figure(figsize=(12, 7))

        for col in ds_nv:
            if col in df_plot.columns:
                plt.plot(
                    df_plot.index,
                    df_plot[col],
                    marker="o",
                    linewidth=2,
                    label=col
                )

        plt.title(title)
        plt.xlabel("Năm")
        plt.ylabel("Tỷ lệ bồi thường (%)")

        plt.gca().yaxis.set_major_formatter(
            ticker.FuncFormatter(lambda x, pos: f"{x:.0f}%")
        )

        plt.xticks(df_plot.index)
        plt.grid(axis="y", linestyle="--", alpha=0.3)

        plt.legend(
            title="Nghiệp vụ bảo hiểm",
            bbox_to_anchor=(1.02, 1),
            loc="upper left",
            fontsize=8
        )

        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches="tight")
    


    # =====================================================
    # 12. VẼ 2 BIỂU ĐỒ
    # =====================================================

    ve_lineplot_ty_le(
        bang_plot_ty_le_nv,
        nhom_1,
        "Nhóm 1",
        f"analysis/media/reports/{report_id}/lineplot_nhom_1.png"
    )

    ve_lineplot_ty_le(
        bang_plot_ty_le_nv,
        nhom_2,
        "Nhóm 2",
        f"analysis/media/reports/{report_id}/lineplot_nhom_2.png"
    )

    # =====================================================
    



  


    # =====================================================
    # 1. COPY BẢNG
    # =====================================================

    phi_df = bang_phibhg_dn.copy()
    bt_df = bang_btbhg.copy()

    # Bỏ dòng rỗng nếu có
    phi_df = phi_df[phi_df["Doanh nghiệp"].notna()].copy()
    bt_df = bt_df[bt_df["Doanh nghiệp"].notna()].copy()


    # =====================================================
    # 2. CHỌN CỘT PHÍ VÀ CỘT BỒI THƯỜNG
    # =====================================================

    cot_phi_dn = [
        col for col in phi_df.columns
        if "phí bảo hiểm gốc" in str(col).lower()
        and lay_nam(col) is not None
    ]

    cot_bt_dn = [
        col for col in bt_df.columns
        if "bồi thường bảo hiểm gốc" in str(col).lower()
        and lay_nam(col) is not None
    ]




    # =====================================================
    # 3. ÉP SỐ NHẸ, KHÔNG ĐỔI ĐƠN VỊ
    # =====================================================

    for col in cot_phi_dn:
        phi_df[col] = pd.to_numeric(phi_df[col], errors="coerce")

    for col in cot_bt_dn:
        bt_df[col] = pd.to_numeric(bt_df[col], errors="coerce")


    # =====================================================
    # 4. CHUYỂN PHÍ SANG LONG
    # =====================================================

    phi_dn_long = phi_df.melt(
        id_vars="Doanh nghiệp",
        value_vars=cot_phi_dn,
        var_name="Cột phí",
        value_name="Phí BH gốc"
    )

    phi_dn_long["Năm"] = phi_dn_long["Cột phí"].apply(lay_nam)
    phi_dn_long = phi_dn_long.drop(columns=["Cột phí"])


    # =====================================================
    # 5. CHUYỂN BỒI THƯỜNG SANG LONG
    # =====================================================

    bt_dn_long = bt_df.melt(
        id_vars="Doanh nghiệp",
        value_vars=cot_bt_dn,
        var_name="Cột bồi thường",
        value_name="Bồi thường BH gốc"
    )

    bt_dn_long["Năm"] = bt_dn_long["Cột bồi thường"].apply(lay_nam)
    bt_dn_long = bt_dn_long.drop(columns=["Cột bồi thường"])


    # =====================================================
    # 6. GỘP TRÙNG DOANH NGHIỆP + NĂM
    # =====================================================

    phi_dn_long = (
        phi_dn_long
        .groupby(["Doanh nghiệp", "Năm"], as_index=False)["Phí BH gốc"]
        .sum(min_count=1)
    )

    bt_dn_long = (
        bt_dn_long
        .groupby(["Doanh nghiệp", "Năm"], as_index=False)["Bồi thường BH gốc"]
        .sum(min_count=1)
    )


    # =====================================================
    # 7. MERGE PHÍ VÀ BỒI THƯỜNG
    # =====================================================

    ty_le_bt_dn = pd.merge(
        phi_dn_long,
        bt_dn_long,
        on=["Doanh nghiệp", "Năm"],
        how="inner"
    )

    ty_le_bt_dn["Tỷ lệ bồi thường (%)"] = np.where(
        ty_le_bt_dn["Phí BH gốc"] > 0,
        ty_le_bt_dn["Bồi thường BH gốc"] / ty_le_bt_dn["Phí BH gốc"] * 100,
        np.nan
    )

    ty_le_bt_dn["Tỷ lệ bồi thường (%)"] = (
        ty_le_bt_dn["Tỷ lệ bồi thường (%)"]
        .replace([np.inf, -np.inf], np.nan)
        .round(2)
    )





    # =====================================================
    # 8. CHIA NHÓM DOANH NGHIỆP THEO PHÍ BH GỐC NĂM 2025
    # NHÓM 1 = TOP 7 CAO NHẤT NĂM 2025
    # NHÓM 2 = 7 THẤP NHẤT NĂM 2025
    # =====================================================

    phi_2025 = phi_dn_long[
        phi_dn_long["Năm"] == 2025
    ].copy()

    # Bỏ doanh nghiệp không có phí hoặc phí <= 0 năm 2025
    phi_2025 = phi_2025[
        phi_2025["Phí BH gốc"].notna() &
        (phi_2025["Phí BH gốc"] > 0)
    ].copy()

    # Sắp xếp theo phí BH gốc năm 2025
    phi_2025 = phi_2025.sort_values(
        "Phí BH gốc",
        ascending=False
    )

    nhom_1_dn = phi_2025.head(7)["Doanh nghiệp"].tolist()
    nhom_2_dn = phi_2025.tail(7)["Doanh nghiệp"].tolist()




    # =====================================================
    # 9. PIVOT THÀNH BẢNG VẼ
    # =====================================================

    bang_plot_ty_le_dn = ty_le_bt_dn.pivot_table(
        index="Năm",
        columns="Doanh nghiệp",
        values="Tỷ lệ bồi thường (%)",
        aggfunc="mean"
    ).sort_index()



    def ve_lineplot_ty_le_dn(df_plot, ds_dn, title, filename):
        plt.figure(figsize=(12, 7))

        for dn in ds_dn:
            if dn in df_plot.columns:
                plt.plot(
                    df_plot.index,
                    df_plot[dn],
                    marker="o",
                    linewidth=2,
                    label=dn
                )

        plt.title(title)
        plt.xlabel("Năm")
        plt.ylabel("Tỷ lệ bồi thường (%)")

        plt.gca().yaxis.set_major_formatter(
            ticker.FuncFormatter(lambda x, pos: f"{x:.0f}%")
        )

        plt.xticks(df_plot.index)
        plt.grid(axis="y", linestyle="--", alpha=0.3)

        plt.legend(
            title="Doanh nghiệp",
            bbox_to_anchor=(1.02, 1),
            loc="upper left",
            fontsize=8
        )

        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches="tight")
        

    ve_lineplot_ty_le_dn(
        bang_plot_ty_le_dn,
        nhom_1_dn,
        "Nhóm 1",
        f"analysis/media/reports/{report_id}/lineplot_ty_le_bt_phi_nhom_1_dn.png"
    )

    ve_lineplot_ty_le_dn(
        bang_plot_ty_le_dn,
        nhom_2_dn,
        "Nhóm 2",
        f"analysis/media/reports/{report_id}/lineplot_ty_le_bt_phi_nhom_2_dn.png"
    )


    ty_le_bt_dn = ty_le_bt_dn.sort_values(["Doanh nghiệp", "Năm"]).reset_index(drop=True)

    # Tăng/giảm phí BH gốc so với năm trước
    ty_le_bt_dn["Tăng/giảm phí BH gốc (%)"] = (
        ty_le_bt_dn
        .groupby("Doanh nghiệp")["Phí BH gốc"]
        .pct_change() * 100
    )

    # Tăng/giảm bồi thường BH gốc so với năm trước
    ty_le_bt_dn["Tăng/giảm bồi thường BH gốc (%)"] = (
        ty_le_bt_dn
        .groupby("Doanh nghiệp")["Bồi thường BH gốc"]
        .pct_change() * 100
    )

    ty_le_bt_dn["Tăng/giảm phí BH gốc (%)"] = ty_le_bt_dn["Tăng/giảm phí BH gốc (%)"].round(2)
    ty_le_bt_dn["Tăng/giảm bồi thường BH gốc (%)"] = ty_le_bt_dn["Tăng/giảm bồi thường BH gốc (%)"].round(2)

    def tinh_thi_phan_tu_phi(df):
        df = df.copy()

        # Đảm bảo Phí BH gốc là số
        df["Phí BH gốc"] = pd.to_numeric(df["Phí BH gốc"], errors="coerce")

        # Tính tổng phí toàn thị trường theo từng năm
        df["Tổng phí thị trường"] = (
            df.groupby("Năm")["Phí BH gốc"]
            .transform("sum")
        )

        # Tính thị phần từng doanh nghiệp trong từng năm
        df["Thị phần (%)"] = (
            df["Phí BH gốc"] / df["Tổng phí thị trường"] * 100
        )
        df = df.drop(columns = ["Tổng phí thị trường"])

        df["Thị phần (%)"] = df["Thị phần (%)"].round(2)

        return df

    ty_le_bt_dn = tinh_thi_phan_tu_phi(ty_le_bt_dn)




    ty_le_bt_nv = tinh_thi_phan_tu_phi(ty_le_bt_nv)



    return bang_btbhg, bang_btbhg_nv,  bang_phibhg_dn, bang_phibhg_nv, ty_le_bt_dn, ty_le_bt_nv