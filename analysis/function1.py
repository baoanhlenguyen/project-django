import pandas as pd
import matplotlib.ticker as ticker
import numpy as np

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
# HÀM CHUẨN HÓA DATAFRAME DICT
# =====================================================

def chuan_hoa_header(df_dict, keywords=["STT", "TT"]):
    """
    Tìm dòng chứa STT/TT trong từng DataFrame và dùng dòng đó làm header.
    Không xóa dòng/cột null.
    """
    result = {}

    keywords_clean = [str(k).strip().upper() for k in keywords]

    for sheet_name, df in df_dict.items():
        header_row = None

        for i, row in df.iterrows():
            values = (
                row
                .dropna()
                .astype(str)
                .str.strip()
                .str.upper()
                .tolist()
            )

            if any(keyword in values for keyword in keywords_clean):
                header_row = i
                break

        if header_row is None:
            print("Không tìm thấy header ở sheet:", sheet_name)
            result[sheet_name] = df.copy().reset_index(drop=True)
            continue

        new_df = df.iloc[header_row + 1:].copy()

        new_columns = []

        for col in df.iloc[header_row]:
            if pd.isna(col):
                new_columns.append(None)
            else:
                col_clean = str(col).split("\n")[0].strip()
                new_columns.append(col_clean if col_clean != "" else None)

        new_df.columns = new_columns
        new_df = new_df.reset_index(drop=True)

        result[sheet_name] = new_df

    return result


def chuan_hoa_header_2_dong(df_dict):
    """
    Nếu bảng có header 2 dòng thì gộp header cha/con.
    Ví dụ:
    Bảo hiểm gốc + Phí => Bảo hiểm gốc/Phí
    Không xóa dòng/cột null.
    """
    result = {}

    for sheet_name, df in df_dict.items():

        if df.empty:
            result[sheet_name] = df.copy()
            continue

        # Bắt cả NaN, None, chuỗi rỗng ở header
        header_has_blank = any(
            pd.isna(col) or str(col).strip() == ""
            for col in df.columns
        )

        first_row = df.iloc[0]

        first_row_only_str_or_nan = first_row.apply(
            lambda x: isinstance(x, str) or pd.isna(x)
        ).all()

        first_row_has_str = first_row.apply(
            lambda x: isinstance(x, str) and str(x).strip() != ""
        ).any()

        # Nếu không phải header 2 dòng thì giữ nguyên
        if not (header_has_blank and first_row_only_str_or_nan and first_row_has_str):
            new_df = df.copy().reset_index(drop=True)
            result[sheet_name] = new_df
            continue

        parent_headers = list(df.columns)
        child_headers = list(first_row)

        new_columns = []
        last_parent = None

        for parent, child in zip(parent_headers, child_headers):

            if pd.isna(parent) or str(parent).strip() == "":
                parent_clean = None
            else:
                parent_clean = str(parent).split("\n")[0].strip()
                if parent_clean:
                    last_parent = parent_clean

            if pd.isna(child) or str(child).strip() == "":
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
        new_df = new_df.reset_index(drop=True)

        result[sheet_name] = new_df

    return result


def bo_dong_theo_stt(df_dict, ten_cot_stt=None):
    """
    Bỏ các dòng không phải dữ liệu thật dựa vào cột STT/TT.

    Logic:
    - Nếu truyền ten_cot_stt thì dùng cột đó.
    - Nếu không truyền thì tự tìm cột STT hoặc TT.
    - Nếu không tìm thấy STT/TT thì dùng cột đầu tiên.
    - Chỉ giữ dòng mà giá trị ở cột STT/TT chuyển được sang số.
    - Do đó bỏ được: TT, STT, NaN, rỗng, 'CÔNG TY BẢO HIỂM...'
    """
    result = {}

    for sheet_name, df in df_dict.items():

        if df.empty:
            result[sheet_name] = df.copy()
            continue

        new_df = df.copy()

        # chuẩn hóa tên cột để tìm STT/TT kể cả có khoảng trắng, xuống dòng
        col_map = {
            str(col).strip().upper(): col
            for col in new_df.columns
            if not pd.isna(col)
        }

        if ten_cot_stt is not None:
            ten_cot_stt_clean = str(ten_cot_stt).strip().upper()

            if ten_cot_stt_clean in col_map:
                cot_stt = col_map[ten_cot_stt_clean]
            else:
                print(f"Không tìm thấy cột {ten_cot_stt} ở sheet {sheet_name}, dùng cột đầu tiên")
                cot_stt = new_df.columns[0]

        else:
            if "STT" in col_map:
                cot_stt = col_map["STT"]
            elif "TT" in col_map:
                cot_stt = col_map["TT"]
            else:
                print(f"Không tìm thấy cột STT/TT ở sheet {sheet_name}, dùng cột đầu tiên")
                cot_stt = new_df.columns[0]

        stt_clean = (
            new_df[cot_stt]
            .astype(str)
            .str.strip()
            .str.upper()
        )

        # Chuyển sang số. Dòng nào không chuyển được thì thành NaN.
        stt_numeric = pd.to_numeric(stt_clean, errors="coerce")

        # Chỉ giữ dòng có STT/TT là số
        mask_giu_lai = stt_numeric.notna()

        new_df = new_df[mask_giu_lai].copy()
        new_df = new_df.reset_index(drop=True)

        result[sheet_name] = new_df

    return result


def reset_index_dict(df_dict, start_from_1=False):
    """
    Reset index cho tất cả DataFrame trong dict.
    """
    result = {}

    for sheet_name, df in df_dict.items():
        new_df = df.reset_index(drop=True)

        if start_from_1:
            new_df.index = new_df.index + 1

        result[sheet_name] = new_df

    return result


def doi_null_thanh_0(df_dict):
    """
    Đổi toàn bộ NaN/null trong tất cả DataFrame thành 0.
    Nên chạy sau bước bo_dong_theo_stt().
    """
    result = {}

    for sheet_name, df in df_dict.items():
        result[sheet_name] = df.fillna(0)

    return result

def doi_null_thanh_0(df_dict):
    result = {}

    for sheet_name, df in df_dict.items():
        new_df = df.copy()

        # đổi chuỗi rỗng hoặc toàn khoảng trắng thành NaN
        new_df = new_df.replace(r"^\s*$", pd.NA, regex=True)

        # đổi NaN/None thành 0
        new_df = new_df.fillna(0)

        result[sheet_name] = new_df

    return result
def doi_ten_doanh_nghiep_dict(df_dict, cot_ten_dn=None):
    rename_map = {
        "Bảo hiểm Bảo Việt": "Bảo Việt",
        "Pjico": "PJICO",
        "Bảo hiểm PVI": "PVI",
        "PAC": "Phú Hưng",
        "VNI": "DBV",
        "Xuân Thành": "BH LP Bank",
        "Groupama": "TIC",
        "SGI": "Bảo lãnh Seoul"
    }

    result = {}

    possible_cols = [
        "Tên công ty",
        "Doanh nghiệp",
        "Tên doanh nghiệp",
        "Công ty",
        "Company",
        "Companies"
    ]

    for sheet_name, df in df_dict.items():
        new_df = df.copy()

        # Nếu user truyền tên cột cụ thể
        if cot_ten_dn is not None:
            col_dn = cot_ten_dn

            if col_dn not in new_df.columns:
                print(f"Không tìm thấy cột {col_dn} ở sheet {sheet_name}")
                result[sheet_name] = new_df
                continue

        # Nếu không truyền, tự tìm cột doanh nghiệp
        else:
            col_dn = None

            for col in possible_cols:
                if col in new_df.columns:
                    col_dn = col
                    break

            if col_dn is None:
                print(f"Không tìm thấy cột tên doanh nghiệp ở sheet {sheet_name}")
                print("Các cột hiện có:", list(new_df.columns))
                result[sheet_name] = new_df
                continue

        # Chuẩn hóa tên doanh nghiệp
        new_df[col_dn] = (
            new_df[col_dn]
            .astype(str)
            .str.replace("\n", " ", regex=False)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

        # Đổi tên theo mapping
        new_df[col_dn] = new_df[col_dn].replace(rename_map)

        result[sheet_name] = new_df

    return result


import re
import pandas as pd

import re
import pandas as pd


def sua_cac_cot_so_bi_gop(df_dict, bo_qua_so_0=True):
    """
    Sửa lỗi Camelot đọc gộp 2 cột số liền nhau.

    Logic:
    - Quét từng cặp cột liền nhau trong mỗi DataFrame.
    - Nếu ô bên phải chứa đúng 2 số.
    - Và ô bên trái đang rỗng / NaN / 0.
    - Thì tách 2 số đó vào 2 cột.

    Không cần biết tên cột là Năm 2020, Năm 2021 hay gì khác.
    """

    result = {}

    for sheet_name, df in df_dict.items():
        new_df = df.copy()

        n_cols = new_df.shape[1]

        if n_cols < 2:
            result[sheet_name] = new_df
            continue

        for i in range(n_cols - 1):
            cot_trai = new_df.columns[i]
            cot_phai = new_df.columns[i + 1]

            for idx in new_df.index:
                val_trai = new_df.at[idx, cot_trai]
                val_phai = new_df.at[idx, cot_phai]

                val_trai_str = str(val_trai).strip()
                val_phai_str = str(val_phai).strip()

                # ô trái được coi là trống/lỗi
                trai_dang_trong = (
                    pd.isna(val_trai)
                    or val_trai_str == ""
                    or val_trai_str.upper() == "NAN"
                    or val_trai_str.upper() == "NONE"
                    or (bo_qua_so_0 and val_trai_str == "0")
                )

                if not trai_dang_trong:
                    continue

                # tìm số trong ô phải
                # bắt được: 1.242.290, 17,10%, 0,00%, 326, 6
                numbers = re.findall(
                    r"\d+(?:[.,]\d+)*(?:%)?",
                    val_phai_str
                )

                # nếu ô phải chứa đúng 2 số thì tách
                if len(numbers) == 2:
                    new_df.at[idx, cot_trai] = numbers[0]
                    new_df.at[idx, cot_phai] = numbers[1]

        result[sheet_name] = new_df

    return result

def chuyen_so_viet_nam(x, loai="tien"):
  if pd.isna(x):
    return np.nan

  # Nếu đã là số (int, float)
  if isinstance(x, (int, float, np.integer, np.floating)):
    v = float(x)
    if loai == "ty_le":
      if abs(v) > 1:
        return v / 100
      return v
    if loai == "tien":
      s = str(x)
      if "." in s:
        phan_thap_phan = s.split(".")[-1]
        if len(phan_thap_phan) == 3:
          return float(s.replace(".", ""))
      return v
    return v

  # Chuyển về string
  s = str(x).strip()
  s = s.replace("\xa0", "").replace(" ", "").replace("\n", "")

  if s == "" or s.lower() in ["nan", "none", "-", "--"]:
    return np.nan

  is_negative = False
  if s.startswith("(") and s.endswith(")"):
    is_negative = True
    s = s[1:-1]

  co_phan_tram = "%" in s
  s = s.replace("%", "")

  # Bỏ ký tự không phải số, dấu . , -
  s = re.sub(r"[^0-9,\.\-]", "", s)

  if s == "" or s == "-":
    return np.nan

  # =====================================================
  # TỶ LỆ
  # =====================================================
  if loai == "ty_le":
    if "." in s and "," in s:
      last_dot = s.rfind(".")
      last_comma = s.rfind(",")
      if last_comma > last_dot:
        s = s.replace(".", "").replace(",", ".")
      else:
        s = s.replace(",", "")
    elif "," in s:
      s = s.replace(",", ".")

    try:
      v = float(s)
    except:
      return np.nan

    if is_negative:
      v = -abs(v)
    if co_phan_tram or abs(v) > 1:
      return v / 100
    return v

  # =====================================================
  # TIỀN TỆ (Đã sửa logic xử lý dấu chấm)
  # =====================================================
  if loai == "tien":
    # Có cả . và ,
    if "." in s and "," in s:
      last_dot = s.rfind(".")
      last_comma = s.rfind(",")
      if last_comma > last_dot:
        # Dấu phẩy ở cuối -> dấu phẩy là thập phân, dấu chấm là hàng nghìn
        s = s.replace(".", "").replace(",", ".")
      else:
        # Dấu chấm ở cuối -> dấu chấm là thập phân, dấu phẩy là hàng nghìn
        s = s.replace(",", "")

    # Chỉ có dấu phẩy: Coi là phân cách hàng nghìn -> bỏ đi
    elif "," in s:
      s = s.replace(",", "")

    # Chỉ có dấu chấm: Kiểm tra số ký tự phía sau dấu chấm
    elif "." in s:
      phan_thap_phan = s.split(".")[-1]
      if len(phan_thap_phan) == 3:
        # Đúng 3 ký tự (vd: 2.490) -> Coi là dấu hàng nghìn, bỏ đi
        s = s.replace(".", "")
      else:
        # Khác 3 ký tự (vd: 2230.0 hoặc 2.49) -> Giữ nguyên (coi là dấu thập phân float)
        pass

    try:
      v = float(s)
    except:
      return np.nan

    if is_negative:
      v = -abs(v)

    return v

  return np.nan

def chuyen_so_ca_df(df):
    df = df.copy()

    cot_bo_qua = [
        "Doanh nghiệp",
        "Nghiệp vụ bảo hiểm",
        "STT",
        "TT"
    ]

    for col in df.columns:
        col_lower = str(col).lower()

        # Bỏ qua cột tên / mã / thứ tự
        if col in cot_bo_qua:
            continue

        # Cột tỷ lệ / %
        if (
            "thị phần" in col_lower
            or "tăng trưởng" in col_lower
            or "% tăng giảm" in col_lower
            or "tăng giảm (%)" in col_lower
            or "%" in col_lower
        ):
            df[col] = df[col].apply(
                lambda x: chuyen_so_viet_nam(x, loai="ty_le")
            )

        # Cột tiền / giá trị
        elif (
            "phí bảo hiểm gốc" in col_lower
            or "bồi thường" in col_lower
            or "doanh thu" in col_lower
            or "phí" in col_lower
        ):
            df[col] = df[col].apply(
                lambda x: chuyen_so_viet_nam(x, loai="tien")
            )

        # Cột khác thì thử chuyển số thường, nhưng không ép nếu toàn text
        else:
            try:
                df[col] = pd.to_numeric(df[col], errors="ignore")
            except:
                pass

    return df

def format_cot_nam(df):
    df = df.copy()

    for col in df.columns:
        if str(col).strip().lower() == "năm":
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.replace(".0", "", regex=False)
                .str.strip()
            )

            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            ).astype("Int64")

    return df


def format_ty_dong_df(df, cot_bo_qua=None, lam_tron=0):
    df = df.copy()
    print("ĐANG CHẠY HÀM FORMAT, lam_tron =", lam_tron)
    if cot_bo_qua is None:
        cot_bo_qua = [
            "Doanh nghiệp",
            "Nghiệp vụ bảo hiểm",
            "Năm",
            "Loại bồi thường"
        ]

    for col in df.columns:
        if col in cot_bo_qua:
            continue

        # Chỉ xử lý cột số
        df[col] = pd.to_numeric(df[col], errors="coerce")

        if pd.api.types.is_numeric_dtype(df[col]):
            df[col] = (df[col] / 1000).round(lam_tron)

    return df

def ham_phu_thuoc(df, ten_dn):

    """
    Phân tích biến động tỷ lệ bồi thường/phí BH gốc của 1 doanh nghiệp.

    Input df cần có cột:
    - Doanh nghiệp
    - Năm
    - Phí BH gốc
    - Bồi thường BH gốc
    - Tỷ lệ bồi thường (%)

    Output:
    - 5 dòng cho các cặp năm: 2021/2020 đến 2025/2024
    - Tăng/giảm phí
    - Tăng/giảm bồi thường
    - Tăng/giảm tỷ lệ bồi thường
    - Tỷ trọng đóng góp của phí và bồi thường vào biến động tỷ lệ
    """

    data = df[df["Doanh nghiệp"] == ten_dn].copy()

    data = data.sort_values("Năm").reset_index(drop=True)

    # Đảm bảo là số
    for col in ["Năm", "Phí BH gốc", "Bồi thường BH gốc", "Tỷ lệ bồi thường (%)"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    ket_qua = []

    for nam in range(2021, 2026):
        dong_truoc = data[data["Năm"] == nam - 1]
        dong_sau = data[data["Năm"] == nam]

        if dong_truoc.empty or dong_sau.empty:
            continue

        phi_0 = dong_truoc["Phí BH gốc"].iloc[0]
        phi_1 = dong_sau["Phí BH gốc"].iloc[0]

        bt_0 = dong_truoc["Bồi thường BH gốc"].iloc[0]
        bt_1 = dong_sau["Bồi thường BH gốc"].iloc[0]

        tyle_0 = dong_truoc["Tỷ lệ bồi thường (%)"].iloc[0]
        tyle_1 = dong_sau["Tỷ lệ bồi thường (%)"].iloc[0]

        # Nếu có số 0 hoặc NaN thì bỏ qua để tránh chia lỗi
        if (
            pd.isna(phi_0) or pd.isna(phi_1) or
            pd.isna(bt_0) or pd.isna(bt_1) or
            pd.isna(tyle_0) or pd.isna(tyle_1) or
            phi_0 <= 0 or phi_1 <= 0 or
            bt_0 <= 0 or bt_1 <= 0 or
            tyle_0 <= 0 or tyle_1 <= 0
        ):
            ket_qua.append({
                "Doanh nghiệp": ten_dn,
                "Giai đoạn": f"{nam}/{nam-1}",
                "Năm trước": nam - 1,
                "Năm sau": nam,
                "Tăng/giảm phí BH gốc (%)": np.nan,
                "Tăng/giảm bồi thường BH gốc (%)": np.nan,
                "Tăng/giảm tỷ lệ bồi thường (%)": np.nan,
                "Phụ thuộc vào phí BH gốc (%)": np.nan,
                "Phụ thuộc vào bồi thường BH gốc (%)": np.nan,
                "Yếu tố chính": "Thiếu dữ liệu hoặc có giá trị bằng 0"
            })
            continue

        # Tăng/giảm thông thường theo %
        tang_phi = (phi_1 / phi_0 - 1) * 100
        tang_bt = (bt_1 / bt_0 - 1) * 100
        tang_tyle = (tyle_1 / tyle_0 - 1) * 100

        # Phân rã bằng log-change:
        # log(tỷ lệ) = log(bồi thường) - log(phí)
        tac_dong_bt = np.log(bt_1 / bt_0)
        tac_dong_phi = -np.log(phi_1 / phi_0)

        tong_tac_dong_tuyet_doi = abs(tac_dong_bt) + abs(tac_dong_phi)

        if tong_tac_dong_tuyet_doi == 0:
            phu_thuoc_bt = 0
            phu_thuoc_phi = 0
        else:
            phu_thuoc_bt = abs(tac_dong_bt) / tong_tac_dong_tuyet_doi * 100
            phu_thuoc_phi = 100 - phu_thuoc_bt

        if phu_thuoc_bt > phu_thuoc_phi:
            yeu_to_chinh = "Bồi thường BH gốc"
        elif phu_thuoc_phi > phu_thuoc_bt:
            yeu_to_chinh = "Phí BH gốc"
        else:
            yeu_to_chinh = "Cân bằng"

        ket_qua.append({
            "Doanh nghiệp": ten_dn,
            "Giai đoạn": f"{nam-1}/{nam}",
            "Tăng/giảm phí BH gốc (%)": tang_phi,
            "Tăng/giảm bồi thường BH gốc (%)": tang_bt,
            "Tăng/giảm tỷ lệ bồi thường (%)": tang_tyle,
            "Phụ thuộc vào phí BH gốc (%)": phu_thuoc_phi,
            "Phụ thuộc vào bồi thường BH gốc (%)": phu_thuoc_bt,
           
        })

    ket_qua_df = pd.DataFrame(ket_qua)

    cot_lam_tron = [
        "Doanh nghiệp",
        "Giai đoạn",
        "Tăng/giảm tỷ lệ bồi thường (%)",
        "Tăng/giảm phí BH gốc (%)",
        "Tăng/giảm bồi thường BH gốc (%)",
        "Phụ thuộc vào phí BH gốc (%)",
        "Phụ thuộc vào bồi thường BH gốc (%)",
        
    ]

    for col in cot_lam_tron:
        if col in ket_qua_df.columns:
            ket_qua_df[col] = ket_qua_df[col].round(2)

    return ket_qua_df

def ham_phu_thuoc_nv(df, ten_nv):

    """
    Phân tích biến động tỷ lệ bồi thường/phí BH gốc của 1 doanh nghiệp.

    Input df cần có cột:
    - Doanh nghiệp
    - Năm
    - Phí BH gốc
    - Bồi thường BH gốc
    - Tỷ lệ bồi thường (%)

    Output:
    - 5 dòng cho các cặp năm: 2021/2020 đến 2025/2024
    - Tăng/giảm phí
    - Tăng/giảm bồi thường
    - Tăng/giảm tỷ lệ bồi thường
    - Tỷ trọng đóng góp của phí và bồi thường vào biến động tỷ lệ
    """

    data = df[df["Nghiệp vụ bảo hiểm"] == ten_nv].copy()

    data = data.sort_values("Năm").reset_index(drop=True)

    # Đảm bảo là số
    for col in ["Năm", "Phí BH gốc", "Bồi thường BH gốc", "Tỷ lệ bồi thường (%)"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    ket_qua = []

    for nam in range(2021, 2026):
        dong_truoc = data[data["Năm"] == nam - 1]
        dong_sau = data[data["Năm"] == nam]

        if dong_truoc.empty or dong_sau.empty:
            continue

        phi_0 = dong_truoc["Phí BH gốc"].iloc[0]
        phi_1 = dong_sau["Phí BH gốc"].iloc[0]

        bt_0 = dong_truoc["Bồi thường BH gốc"].iloc[0]
        bt_1 = dong_sau["Bồi thường BH gốc"].iloc[0]

        tyle_0 = dong_truoc["Tỷ lệ bồi thường (%)"].iloc[0]
        tyle_1 = dong_sau["Tỷ lệ bồi thường (%)"].iloc[0]

        # Nếu có số 0 hoặc NaN thì bỏ qua để tránh chia lỗi
        if (
            pd.isna(phi_0) or pd.isna(phi_1) or
            pd.isna(bt_0) or pd.isna(bt_1) or
            pd.isna(tyle_0) or pd.isna(tyle_1) or
            phi_0 <= 0 or phi_1 <= 0 or
            bt_0 <= 0 or bt_1 <= 0 or
            tyle_0 <= 0 or tyle_1 <= 0
        ):
            ket_qua.append({
                "Nghiệp vụ": ten_nv,
                "Giai đoạn": f"{nam}/{nam-1}",
                "Năm trước": nam - 1,
                "Năm sau": nam,
                "Tăng/giảm phí BH gốc (%)": np.nan,
                "Tăng/giảm bồi thường BH gốc (%)": np.nan,
                "Tăng/giảm tỷ lệ bồi thường (%)": np.nan,
                "Phụ thuộc vào phí BH gốc (%)": np.nan,
                "Phụ thuộc vào bồi thường BH gốc (%)": np.nan,
                "Yếu tố chính": "Thiếu dữ liệu hoặc có giá trị bằng 0"
            })
            continue

        # Tăng/giảm thông thường theo %
        tang_phi = (phi_1 / phi_0 - 1) * 100
        tang_bt = (bt_1 / bt_0 - 1) * 100
        tang_tyle = (tyle_1 / tyle_0 - 1) * 100

        # Phân rã bằng log-change:
        # log(tỷ lệ) = log(bồi thường) - log(phí)
        tac_dong_bt = np.log(bt_1 / bt_0)
        tac_dong_phi = -np.log(phi_1 / phi_0)

        tong_tac_dong_tuyet_doi = abs(tac_dong_bt) + abs(tac_dong_phi)

        if tong_tac_dong_tuyet_doi == 0:
            phu_thuoc_bt = 0
            phu_thuoc_phi = 0
        else:
            phu_thuoc_bt = abs(tac_dong_bt) / tong_tac_dong_tuyet_doi * 100
            phu_thuoc_phi = 100 - phu_thuoc_bt

        if phu_thuoc_bt > phu_thuoc_phi:
            yeu_to_chinh = "Bồi thường BH gốc"
        elif phu_thuoc_phi > phu_thuoc_bt:
            yeu_to_chinh = "Phí BH gốc"
        else:
            yeu_to_chinh = "Cân bằng"

        ket_qua.append({
            "Nghiệp vụ": ten_nv,
            "Giai đoạn": f"{nam-1}/{nam}",
           
            "Tăng/giảm tỷ lệ bồi thường (%)": tang_tyle,
            "Phụ thuộc vào phí BH gốc (%)": phu_thuoc_phi,
            "Phụ thuộc vào bồi thường BH gốc (%)": phu_thuoc_bt,
           
        })

    ket_qua_df = pd.DataFrame(ket_qua)

    cot_lam_tron = [
        "Nghiệp vụ",
        "Giai đoạn",
         "Tăng/giảm tỷ lệ bồi thường (%)",
        "Phụ thuộc vào phí BH gốc (%)",
        "Phụ thuộc vào bồi thường BH gốc (%)",
        
    ]

    for col in cot_lam_tron:
        if col in ket_qua_df.columns:
            ket_qua_df[col] = ket_qua_df[col].round(2)

    return ket_qua_df


def tinh_tb_phu_thuoc_dn(df):
    """
    Apply ham_phu_thuoc() cho toàn bộ doanh nghiệp.
    Return 2 giá trị trung bình:
    - Trung bình phụ thuộc vào phí BH gốc (%)
    - Trung bình phụ thuộc vào bồi thường BH gốc (%)
    """

    ds_dn = (
        df["Doanh nghiệp"]
        .dropna()
        .astype(str)
        .str.strip()
        .unique()
    )

    list_ket_qua = []

    for dn in ds_dn:
        ket_qua_dn = ham_phu_thuoc(df, dn)

        if ket_qua_dn is not None and not ket_qua_dn.empty:
            list_ket_qua.append(ket_qua_dn)

    if len(list_ket_qua) == 0:
        return pd.DataFrame({
            "Trung bình phụ thuộc vào phí BH gốc (%)": [np.nan],
            "Trung bình phụ thuộc vào bồi thường BH gốc (%)": [np.nan]
        })

    ket_qua_all = pd.concat(
        list_ket_qua,
        axis=0,
        ignore_index=True
    )

    tb_phi = ket_qua_all["Phụ thuộc vào phí BH gốc (%)"].mean()
    tb_bt = ket_qua_all["Phụ thuộc vào bồi thường BH gốc (%)"].mean()

    output = pd.DataFrame({
        "Trung bình phụ thuộc vào phí BH gốc (%)": [round(tb_phi, 2)],
        "Trung bình phụ thuộc vào bồi thường BH gốc (%)": [round(tb_bt, 2)]
    })

    return output

def tinh_tb_phu_thuoc_nv(df):
    """
    Apply ham_phu_thuoc_nv() cho toàn bộ nghiệp vụ.
    Return 2 giá trị trung bình:
    - Trung bình phụ thuộc vào phí BH gốc (%)
    - Trung bình phụ thuộc vào bồi thường BH gốc (%)
    """

    ds_nv = (
        df["Nghiệp vụ bảo hiểm"]
        .dropna()
        .astype(str)
        .str.strip()
        .unique()
    )

    list_ket_qua = []

    for nv in ds_nv:
        ket_qua_nv = ham_phu_thuoc_nv(df, nv)

        if ket_qua_nv is not None and not ket_qua_nv.empty:
            list_ket_qua.append(ket_qua_nv)

    if len(list_ket_qua) == 0:
        return pd.DataFrame({
            "Trung bình phụ thuộc vào phí BH gốc (%)": [np.nan],
            "Trung bình phụ thuộc vào bồi thường BH gốc (%)": [np.nan]
        })

    ket_qua_all = pd.concat(
        list_ket_qua,
        axis=0,
        ignore_index=True
    )

    tb_phi = ket_qua_all["Phụ thuộc vào phí BH gốc (%)"].mean()
    tb_bt = ket_qua_all["Phụ thuộc vào bồi thường BH gốc (%)"].mean()

    output = pd.DataFrame({
        "Trung bình phụ thuộc vào phí BH gốc (%)": [round(tb_phi, 2)],
        "Trung bình phụ thuộc vào bồi thường BH gốc (%)": [round(tb_bt, 2)]
    })

    return output