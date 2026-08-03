import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.ticker as ticker
import re
import pandas as pd
from functools import reduce

def excel(report_id, year_start, year_end):
    def chuan_hoa_nghiep_vu(text):
        """
        Chuẩn hóa tên nghiệp vụ để join.

        Giữ đúng phần tiếng Việt trước dấu "/".
        Đổi "BH ..." thành "Bảo hiểm ...".
        Chuẩn hóa các tên nhìn giống nhau nhưng khác dấu/cách ghi.
        """
        if pd.isna(text):
            return text

        text = str(text)

        # bỏ dấu xuống dòng, dấu ngoặc kép, khoảng trắng thừa
        text = (
            text.replace("\n", " ")
                .replace("\xa0", " ")
                .replace('"', "")
                .strip()
        )

        text = re.sub(r"\s+", " ", text)

        # chỉ giữ phần trước dấu /
        text = text.split("/")[0].strip()

        # sửa một số lỗi gõ thường gặp
        text = text.replace("BH tải sản", "Bảo hiểm tài sản")
        text = text.replace("BH tải sản khác", "Bảo hiểm tài sản")
        text = text.replace("Bảo hiểm tài sản và thiệt hại", "Bảo hiểm tài sản")
        # đổi các viết tắt đặc biệt trước
        text = re.sub(r"^BHBB\b", "Bảo hiểm bắt buộc", text)
        text = re.sub(r"^BHTNDS\b", "Bảo hiểm trách nhiệm dân sự", text)

        # đổi BH ở đầu câu thành Bảo hiểm
        text = re.sub(r"^BH\b", "Bảo hiểm", text)

        # chuẩn hóa khoảng trắng lần cuối
        text = re.sub(r"\s+", " ", text).strip()

        # Map các cách ghi khác nhau về 12 nghiệp vụ tổng dùng để join
        map_ten_nghiep_vu = {
            "Bảo hiểm sức khỏe": "Bảo hiểm sức khoẻ",

            "Bảo hiểm cháy, nổ": "Bảo hiểm cháy nổ",
        



            "Bảo hiểm hàng hóa vận chuyển": "Bảo hiểm hàng hoá vận chuyển",

            "Bảo hiểm thân tàu và TNDS chủ tàu": "Bảo hiểm thân tàu và TNDS của chủ tàu",

            "Bảo hiểm thiệt hại kinh doanh": "Bảo hiểm thiệt hại khác",

            "Bảo hiểm tín dụng và RR tài chính": "Bảo hiểm tín dụng và rủi ro tài chính",

            "Bảo hiểm bảo lãnh ": "Bảo hiểm bảo lãnh",
        }

        text = map_ten_nghiep_vu.get(text, text)

        return text


    def chuan_hoa_ten_cot_df(df):
        """
        Chuẩn hóa tên cột trong 1 DataFrame.
        Mục đích: tránh lỗi do cột có xuống dòng, khoảng trắng thừa, hoặc NaN.
        """
        df = df.copy()

        df.columns = [
            "" if pd.isna(col)
            else re.sub(r"\s+", " ", str(col).replace("\n", " ")).strip()
            for col in df.columns
        ]

        return df


    def dam_bao_cot_nghiep_vu_bao_hiem(df, ten_bang=""):
        """
        Đảm bảo bảng có cột tên chuẩn là 'Nghiệp vụ bảo hiểm'.

        Có sheet dùng tên 'Nghiệp vụ', có sheet dùng 'Nghiệp vụ bảo hiểm',
        hoặc tên cột bị xuống dòng/khoảng trắng. Hàm này tự tìm và rename về tên chuẩn.
        """
        df = chuan_hoa_ten_cot_df(df)

        if "Nghiệp vụ bảo hiểm" in df.columns:
            return df

        # tìm cột nào có chứa chữ "nghiệp vụ"
        for col in df.columns:
            col_clean = str(col).lower().strip()
            if "nghiệp vụ" in col_clean:
                df = df.rename(columns={col: "Nghiệp vụ bảo hiểm"})
                return df


        return df


    def them_key_nghiep_vu(df, ten_bang=""):
        """
        Tạo key_nghiep_vu để join thay vì join trực tiếp bằng tên nghiệp vụ gốc.

        Cột gốc 'Nghiệp vụ bảo hiểm' vẫn được giữ nguyên để xuất ra file.
        """
        df = dam_bao_cot_nghiep_vu_bao_hiem(df, ten_bang)

        if "Nghiệp vụ bảo hiểm" not in df.columns:
            return df

        df["key_nghiep_vu"] = df["Nghiệp vụ bảo hiểm"].apply(chuan_hoa_nghiep_vu)

        return df


    def bo_cot_rong_va_cot_thua(df):
        """
        Bỏ cột rỗng/cột thừa sau khi đọc từ Excel/PDF.
        Không đổi tên biến gốc, chỉ làm sạch DataFrame.
        """
        df = chuan_hoa_ten_cot_df(df)

        # bỏ cột Unnamed hoặc tên cột rỗng
        df = df.loc[:, ~pd.Index(df.columns).astype(str).str.contains("^Unnamed", case=False, na=False)]
        df = df.loc[:, ~pd.Index(df.columns).astype(str).isin(["", "None", "nan", "NaN"])]

        # bỏ cột toàn NaN
        df = df.dropna(axis=1, how="all")

        return df


    def chuan_bi_bang_nghiep_vu_truoc_join(df, ten_bang=""):
        """
        Chuẩn bị bảng nghiệp vụ trước khi join:
        - chuẩn hóa tên cột
        - đảm bảo có 'Nghiệp vụ bảo hiểm'
        - tạo key_nghiep_vu
        - bỏ cột TT/STT và cột rỗng
        """
        cot_can_xoa = ["TT", "TT_x", "TT_y", "STT", "STT_x", "STT_y"]

        df = bo_cot_rong_va_cot_thua(df)
        df = df.drop(columns=[col for col in cot_can_xoa if col in df.columns], errors="ignore")
        df = them_key_nghiep_vu(df, ten_bang)
        if "2025" not in ten_bang:
            df = df.drop("Nghiệp vụ bảo hiểm", axis = 1)
        return df






    # =====================================================
    # HÀM HỖ TRỢ VẼ BIỂU ĐỒ
    # =====================================================

    def format_y_ty_dong(ax):
        """
        Format trục Y theo tỷ đồng.
        Giả định dữ liệu gốc đang là triệu đồng.
        Muốn ra tỷ đồng thì chia 1_000.
        """
        ax.yaxis.set_major_formatter(
            ticker.FuncFormatter(lambda x, pos: f"{x / 1_000:,.0f}")
        )
        ax.set_ylabel("Giá trị (tỷ đồng)")


    def them_so_dau_cot(ax):
        """
        Thêm số trên đầu cột cho bar chart thường.
        Giá trị hiển thị theo tỷ đồng.
        """
        for container in ax.containers:
            ax.bar_label(
                container,
                labels=[
                    f"{v / 1_000:,.0f}" if v != 0 else ""
                    for v in container.datavalues
                ],
                fontsize=8,
                padding=3
            )


    def them_so_dau_cot_stacked(ax, x_pos, total_values):
        """
        Thêm số tổng trên đầu cột stacked bar.
        Giá trị hiển thị theo tỷ đồng.
        """
        for i, total in enumerate(total_values):
            if total != 0:
                ax.text(
                    x_pos[i],
                    total,
                    f"{total / 1_000:,.0f}",
                    ha="center",
                    va="bottom",
                    fontsize=8
                )


    # =====================================================
    # HÀM CHUẨN HÓA FILE EXCEL
    # =====================================================

    def chuan_hoa_header(df_dict, keywords=["STT", "TT"]):
        result = {}

        for sheet_name, df in df_dict.items():
            header_row = None

            for i, row in df.iterrows():
                values = row.dropna().astype(str).str.strip().tolist()

                if any(keyword in values for keyword in keywords):
                    header_row = i
                    break

            if header_row is None:
                print("Không tìm thấy header ở sheet:", sheet_name)
                continue

            new_df = df.iloc[header_row + 1:].copy()

            new_df.columns = [
                col if pd.isna(col) else str(col).split("\n")[0].strip()
                for col in df.iloc[header_row]
            ]

            new_df = new_df.dropna(how="all")
            new_df = new_df.dropna(axis=1, how="all")
            new_df = new_df.reset_index(drop=True)

            result[sheet_name] = new_df

        return result


    def chuan_hoa_header_2_dong(df_dict):
        result = {}

        for sheet_name, df in df_dict.items():

            if df.empty:
                result[sheet_name] = df.copy()
                continue

            header_has_nan = pd.Index(df.columns).isna().any()

            first_row = df.iloc[0]

            first_row_only_str_or_nan = first_row.apply(
                lambda x: isinstance(x, str) or pd.isna(x)
            ).all()

            first_row_has_str = first_row.apply(
                lambda x: isinstance(x, str)
            ).any()

            if not (header_has_nan and first_row_only_str_or_nan and first_row_has_str):
                new_df = df.copy()
                new_df = new_df.dropna(how="all")
                new_df = new_df.dropna(axis=1, how="all")
                new_df = new_df.reset_index(drop=True)
                result[sheet_name] = new_df
                continue

            parent_headers = list(df.columns)
            child_headers = list(first_row)

            new_columns = []
            last_parent = None

            for parent, child in zip(parent_headers, child_headers):

                if pd.isna(parent):
                    parent_clean = None
                else:
                    parent_clean = str(parent).split("\n")[0].strip()
                    if parent_clean:
                        last_parent = parent_clean

                if pd.isna(child):
                    child_clean = None
                else:
                    child_clean = str(child).split("\n")[0].strip()

                if parent_clean and child_clean:
                    if parent_clean == child_clean:
                        col_name = parent_clean
                    else:
                        col_name = parent_clean + "/" + child_clean

                elif parent_clean and not child_clean:
                    col_name = parent_clean

                elif not parent_clean and child_clean:
                    if last_parent:
                        col_name = last_parent + "/" + child_clean
                    else:
                        col_name = child_clean

                else:
                    col_name = None

                new_columns.append(col_name)

            new_df = df.iloc[1:].copy()
            new_df.columns = new_columns

            new_df = new_df.dropna(how="all")
            new_df = new_df.dropna(axis=1, how="all")
            new_df = new_df.reset_index(drop=True)

            result[sheet_name] = new_df

        return result


    def reset_index_dict(df_dict, start_from_1=False):
        result = {}

        for sheet_name, df in df_dict.items():
            new_df = df.reset_index(drop=True)

            if start_from_1:
                new_df.index = new_df.index + 1

            result[sheet_name] = new_df

        return result


    def bo_dong_1_neu_stt_none(df_dict, ten_cot_stt="STT"):
        result = {}

        for sheet_name, df in df_dict.items():

            if df.empty:
                result[sheet_name] = df.copy()
                continue

            if ten_cot_stt not in df.columns:
                result[sheet_name] = df.copy()
                continue

            stt_dong_dau = df.iloc[0][ten_cot_stt]

            if pd.isna(stt_dong_dau):
                new_df = df.iloc[1:].copy()
            else:
                new_df = df.copy()

            new_df = new_df.reset_index(drop=True)

            result[sheet_name] = new_df

        return result


    # =====================================================
    # ĐỌC VÀ CHUẨN HÓA FILE
    # =====================================================

    df_12t = pd.read_excel("analysis/Output 12T 2025 copy.xlsx", sheet_name=None)

    df_12t = {
        ten_bang.strip(): bang
        for ten_bang, bang in df_12t.items()
    }

    df_12t = chuan_hoa_header(df_12t)
    df_12t = chuan_hoa_header_2_dong(df_12t)
    df_12t = bo_dong_1_neu_stt_none(df_12t)
    df_12t = reset_index_dict(df_12t)


    # =====================================================
    # JOIN BẢNG NGHIỆP VỤ
    # =====================================================

    # Chuẩn hóa 3 sheet nghiệp vụ trước khi join.
    # Không join trực tiếp bằng "Nghiệp vụ bảo hiểm" vì có sheet tên cột bị lệch.
    df_12t["1 PNT"] = them_key_nghiep_vu(df_12t["1 PNT"], "1 PNT")
    df_12t["2 PNT"] = them_key_nghiep_vu(df_12t["2 PNT"], "2 PNT")
    df_12t["5 PNT"] = them_key_nghiep_vu(df_12t["5 PNT"], "5 PNT")

    # Khi merge, bỏ cột "Nghiệp vụ bảo hiểm" ở bảng phải để tránh sinh _x/_y.
    bang_nghiep_vu_2025 = pd.merge(
        df_12t["1 PNT"],
        df_12t["2 PNT"].drop(columns=["Nghiệp vụ bảo hiểm"], errors="ignore"),
        on="key_nghiep_vu",
        how="left"
    )

    bang_nghiep_vu_2025 = pd.merge(
        bang_nghiep_vu_2025,
        df_12t["5 PNT"].drop(columns=["Nghiệp vụ bảo hiểm"], errors="ignore"),
        on="key_nghiep_vu",
        how="left"
    )

    # Xuất b
    # =====================================================
    # LỌC BẢNG NGHIỆP VỤ THEO ĐÚNG 12 NGHIỆP VỤ PHÂN TÍCH
    # =====================================================


    # =====================================================
    # LỌC TRỰC TIẾP bang_nghiep_vu_join THEO ĐÚNG 12 NGHIỆP VỤ
    # =====================================================

    # Chuẩn hóa tên nghiệp vụ trực tiếp trong bảng gốc
    bang_nghiep_vu_2025["Nghiệp vụ bảo hiểm"] = (
        bang_nghiep_vu_2025["Nghiệp vụ bảo hiểm"]
        .astype(str)
        .str.split("/")
        .str[0]
        .str.replace('"', "", regex=False)
        .str.strip()
    )

    # Map tên đầy đủ về tên ngắn nếu cần
    bang_nghiep_vu_2025["Nghiệp vụ bảo hiểm"] = (
        bang_nghiep_vu_2025["Nghiệp vụ bảo hiểm"]
        .apply(chuan_hoa_nghiep_vu)
    )


    # Danh sách đúng 12 nghiệp vụ cần giữ
    ds_12_nghiep_vu = [
        "Bảo hiểm sức khoẻ",
        "Bảo hiểm xe cơ giới",
        "Bảo hiểm cháy nổ",
        "Bảo hiểm tài sản",
        "Bảo hiểm thân tàu và TNDS của chủ tàu",
        "Bảo hiểm hàng hoá vận chuyển",
        "Bảo hiểm trách nhiệm",
        "Bảo hiểm thiệt hại khác",
        "Bảo hiểm tín dụng và rủi ro tài chính",
        "Bảo hiểm hàng không",
        "Bảo hiểm nông nghiệp",
        "Bảo hiểm bảo lãnh"
    ]

    # Lọc trực tiếp bằng cách gán lại vào chính biến bang_nghiep_vu_join
    bang_nghiep_vu_2025 = bang_nghiep_vu_2025[
        bang_nghiep_vu_2025["Nghiệp vụ bảo hiểm"].isin(ds_12_nghiep_vu)
    ].copy()

    # Sắp xếp theo đúng thứ tự trong list
    bang_nghiep_vu_2025["Nghiệp vụ bảo hiểm"] = pd.Categorical(
        bang_nghiep_vu_2025["Nghiệp vụ bảo hiểm"],
        categories=ds_12_nghiep_vu,
        ordered=True
    )

    bang_nghiep_vu_2025 = (
        bang_nghiep_vu_2025
        .sort_values("Nghiệp vụ bảo hiểm")
        .reset_index(drop=True)
    )

    # =====================================================
    # JOIN BẢNG DOANH NGHIỆP
    # =====================================================

    bang_doanh_nghiep_2025 = pd.merge(
        df_12t["3 PNT"],
        df_12t["6 PNT"],
        on="Doanh nghiệp",
        how="left"
    )

    bang_doanh_nghiep_2025 = pd.merge(
        bang_doanh_nghiep_2025,
        df_12t["7A PNT"],
        on="Doanh nghiệp",
        how="left"
    )

    bang_doanh_nghiep_2025 = pd.merge(
        bang_doanh_nghiep_2025,
        df_12t["4 PNT"],
        on="Doanh nghiệp",
        how="left"
    )

    bang_doanh_nghiep_2025 = bang_doanh_nghiep_2025[bang_doanh_nghiep_2025["Doanh nghiệp"] != "TGCI"]
    cot_can_xoa = ["TT", "TT_x", "TT_y", "STT", "STT_x", "STT_y"]


    bang_doanh_nghiep_2025 = bang_doanh_nghiep_2025.drop(
        columns=[col for col in cot_can_xoa if col in bang_doanh_nghiep_2025.columns],
        errors="ignore"
    )

    bang_doanh_nghiep = {2025: bang_doanh_nghiep_2025}
    folder = f"analysis/media/reports/{report_id}"

    for year in range(year_start, year_end):

            file_name = folder + "/"+ f"doanh_nghiep_{year}.csv"

            df = pd.read_csv(file_name, dtype=str)

            df = df.drop(
                columns=[col for col in cot_can_xoa if col in df.columns],
                errors="ignore"
            )
      
            

            bang_doanh_nghiep[year] = df

    bang_doanh_nghiep_join = reduce(
            lambda left, right: pd.merge(
                left,
                right,
                on="Doanh nghiệp",
                how="outer"
            ),
            bang_doanh_nghiep.values()
        )




    bang_doanh_nghiep_join = bang_doanh_nghiep_join.rename(columns={
        "Phí bảo hiểm gốc (*)/Kỳ báo cáo": "Phí bảo hiểm gốc (*)/Năm 2025",
        "Bồi thường bảo hiểm gốc" : "Bồi thường bảo hiểm gốc/Năm 2025",
        "Thị phần(%)": "Thị phần/Năm 2025"
    })

    bang_doanh_nghiep_join = bang_doanh_nghiep_join.drop(columns=["Doanh nghiệp/Bồi thường bảo hiểm gốc", "Phí bảo hiểm gốc (*)/Cùng kỳ năm trước","Phí bảo hiểm gốc (*)"])



    




    cot_can_xoa = ["TT", "TT_x", "TT_y", "STT", "STT_x", "STT_y"]

    # Chuẩn bị bảng 2025 trước khi join với các năm cũ.
    # Lưu ý: bang_nghiep_vu_2025 đã có key_nghiep_vu từ bước trên.
    bang_nghiep_vu_2025 = chuan_bi_bang_nghiep_vu_truoc_join(bang_nghiep_vu_2025, "bang_nghiep_vu_2025")


    bang_nghiep_vu = {2025: bang_nghiep_vu_2025}
    for year in range(year_start, year_end):

            file_name = file_name = folder + "/"+ f"nghiep_vu_{year}.csv"

            df = pd.read_csv(file_name, dtype = str)

            df = chuan_bi_bang_nghiep_vu_truoc_join(df, file_name)
        
            bang_nghiep_vu[year] = df
        # Bỏ cột tên nghiệp vụ gốc ở các bảng bên phải để tránh bị sinh cột _x/_y khi merge.


    bang_nghiep_vu_join = reduce(
            lambda l, r: l.merge(r, on="key_nghiep_vu"),
            bang_nghiep_vu.values(),

        )

    bang_nghiep_vu_join = bang_nghiep_vu_join.drop(columns=["key_nghiep_vu"], errors="ignore")

    bang_doanh_nghiep_join = bang_doanh_nghiep_join[bang_doanh_nghiep_join["Doanh nghiệp"] != "(*): Đây là phí bảo hiểm sau khi đã trừ hoàn, giảm phí"]

    bang_doanh_nghiep_join.to_csv("raw1.csv")
    return(bang_doanh_nghiep_join, bang_nghiep_vu_join)
    