from playwright.sync_api import sync_playwright
import fitz
import camelot
from PIL import Image
import pandas as pd
from io import BytesIO
import re
import pandas as pd
import os
import fitz
from io import BytesIO
from PIL import Image
from google import genai
def get_bieu2_image(doc):


    for page_idx, page in enumerate(doc):

        rects = page.search_for("Doanh thu phí bảo hiểm gốc theo nghiệp vụ giai đoạn")

        if not rects:
            continue

        title_rect = rects[0]

        # tìm ảnh đầu tiên nằm dưới Biểu 2
        for img in page.get_images(full=True):

            xref = img[0]

            for img_rect in page.get_image_rects(xref):

                if img_rect.y0 >= title_rect.y1:

                    # render đúng vùng ảnh ở độ phân giải cao
                    pix = page.get_pixmap(
                        matrix=fitz.Matrix(5, 5),
                        clip=img_rect,
                        alpha=False
                    )

                    return Image.open(BytesIO(pix.tobytes("png")))

        # nếu không có thì render ảnh đầu tiên của trang sau
        if page_idx + 1 < len(doc):

            next_page = doc[page_idx + 1]

            images = next_page.get_images(full=True)

            if images:

                xref = images[0][0]

                rect = next_page.get_image_rects(xref)[0]

                pix = next_page.get_pixmap(
                    matrix=fitz.Matrix(4, 4),
                    clip=rect,
                    alpha=False
                )

                return Image.open(BytesIO(pix.tobytes("png")))

    return None

from PIL import ImageEnhance

import re
import pandas as pd

def normalize_number(s):
    return int(s.replace(".", ""))


def text_to_df(text, year):

    lines = [x.strip() for x in text.split("\n") if x.strip()]

    rows = []

    i = 0

    while i + 2 < len(lines):

        prev = lines[i]
        name = lines[i + 1]
        now = lines[i + 2]

        # kiểm tra đúng pattern
        if (
            re.fullmatch(r"[\d.,]+", prev)
            and re.search(r"[A-Za-zÀ-ỹ]", name)
            and re.fullmatch(r"[\d.,]+", now)
        ):
            rows.append([
                name,
                normalize_number(now),
                normalize_number(prev),
            ])
            i += 3
        else:
            i += 1
    
    df = pd.DataFrame(
        rows,
        columns=[
            "Nghiệp vụ",
            f"Phí bảo hiểm gốc/Năm {year}",
            f"Phí bảo hiểm gốc/Năm {year-1}",
        ])
    
    mapping = {
               "BH hàng hoá vận chuyển": "Bảo hiểm hàng hoá vận chuyển",
               "BH sức khoẻ": "Bảo hiểm sức khoẻ",
               "BH tài sản và thiệt hại": "Bảo hiểm tài sản",
               "BH hàng hóa vận chuyển": "Bảo hiểm hàng hoá vận chuyển",
               "BH hàng không": "Bảo hiểm hàng không",
               "BH xe cơ giới": "Bảo hiểm xe cơ giới",
               "BH thiệt hại": "Bảo hiểm thiệt hại khác",
               "BH cháy, nổ": "Bảo hiểm cháy, nổ",
               "BH thân tàu và TNDS chủ tàu": "Bảo hiểm thân tàu và TNDS của chủ tàu",
               "BH trách  nhiệm": "Bảo hiểm trách nhiệm",
               "BH trách nhiệm": "Bảo hiểm trách nhiệm",
               "BH tín dụng và rủi ro tài chính": "Bảo hiểm tín dụng và rủi ro tài chính",
               "BH thiệt hại kinh doanh": "Bảo hiểm thiệt hại khác",
               "BH nông nghiệp": "Bảo hiểm nông nghiệp",
               "BH bảo lãnh": "Bảo hiểm bảo lãnh",
               "Bảo hiểm trách  nhiệm": "Bảo hiểm trách nhiệm",
               "Bảo hiểm hàng hóa vận chuyển": "Bảo hiểm hàng hoá vận chuyển",
               "Bảo hiểm thân tàu và TNDS chủ tàu": "Bảo hiểm thân tàu và TNDS của chủ tàu",
                 "Bảo hiểm tài sản và thiệt hại": "Bảo hiểm tài sản",
                 "Bảo hiểm tài sản và bảo hiểm thiệt hại khác": "Bảo hiểm tài sản",
                 "Bảo hiểm tài sản và bảo hiểm thiệt hại": "Bảo hiểm tài sản",
                 "Bảo hiểm thiệt hại kinh doanh": "Bảo hiểm thiệt hại khác",
               "TỔNG": "TỔNG"
            
           }
    
    df["Nghiệp vụ"] = (
        df["Nghiệp vụ"]
            .astype(str)
            .str.strip()
            .replace(mapping)
        )
    
        
    
    return df


    

def bieu2_to_df(doc):
 
    client =  genai.Client(api_key= "")
    img = get_bieu2_image(doc)
    prompt = """
    Đây là biểu đồ cột về doanh thu phí bảo hiểm gốc theo nghiệp vụ trong 2 năm, năm nay và năm trước

    Hãy:
    - Trích xuất tên nghiệp vụ kèm theo doanh thu phí bảo hiểm gốc của mỗi nghiệp vụ trong 2 năm 
    - Không giải thích.
    - Không markdown.
    - text trả về theo đúng format:
    {phí bảo hiểm gốc năm trước của nghiệp vụ 1}
    {nghiệp vụ 1}
    {phí bảo hiểm gốc năm nay của nghiệp vụ 1}
    {phí bảo hiểm gốc năm trước của nghiệp vụ 2}
    {nghiệp vụ 2}
    ....
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            prompt,
            img
        ]
    )

    return response.text
    

def doi_ten_dn(df):
   
   
    if "Tên doanh" in df.columns:
        col = "Tên doanh"
    elif "Tên doanh nghiệp" in df.columns:
        col = "Tên doanh nghiệp"
    
    elif "Tên công ty" in df.columns:
        col = "Tên công ty"
   

    mapping = {
        "Bảo hiểm Bảo Việt": "Bảo Việt",
        "Bảo hiểm Bảo \nViệt": "Bảo Việt",
        "LPBI": "BH LP Bank",
        "Pjico": "PJICO",
        "Bảo hiểm PVI": "PVI",
        "BVTM": "TMIV",
        "PAC": "Phú Hưng",
        "VNI": "DBV",
        "Xuân Thành": "BH LP Bank",
        "SGI": "Bảo lãnh Seoul",
        "Groupama": "TIC",
        "Tasco":"TIC",
        "XTI":"BH LP Bank",
    }

    df = df.copy()

    df[col] = (
        df[col]
        .astype(str)
        .str.strip()
        .replace(mapping)
    )

    return df
def filter_tables(tables, min_rows=2, min_cols=2):
    valid_tables = []

    for table in tables:
        df = table.df

        rows, cols = df.shape

        if rows >= min_rows and cols >= min_cols:
            valid_tables.append(table)

    return valid_tables

def extract_bang4(doc, pdf_path, year):
   
  

    target_page = None

    # Tìm trang chứa "Bảng 4"
    for i, page in enumerate(doc):

        text = page.get_text()

        if "Bảng 4" in text:
            target_page = i + 1
          
            break

    if target_page is None:
     
        return None

    # Đọc bảng ở trang chứa Bảng 4
    tables = camelot.read_pdf(
        pdf_path,
        pages=str(target_page),
        flavor="hybrid",
        

        
     
    
    )

    tables = filter_tables(
    tables,
    min_rows=2,
    min_cols=2
)
  
    target_idx = None

    for idx, table in enumerate(tables):

        text = " ".join(table.df.astype(str).stack()).lower()

        if "nghiệp vụ" in text and "bồi thường" in text:
            target_idx = idx
            break

    if target_idx is None:
     
        return None

    df = tables[target_idx].df


    # Chỉ nối với trang sau nếu:
    # - bảng hiện tại là bảng cuối của trang
    # - và số dòng còn thiếu
    if len(df) < 12 and target_idx == len(tables) - 1:

        next_page = target_page + 1

        

        next_tables = camelot.read_pdf(
            pdf_path,
            pages=str(next_page),
            flavor="lattice",
        )

        next_tables = filter_tables(
            next_tables,
            min_rows=2,
            min_cols=2
        )

        if len(next_tables) > 0:
        
            # Bảng đầu trang sau
            df_next = next_tables[0].df
           
            # Xóa 2 dòng đầu của bảng sau
            df_next = df_next.drop(df_next.index[:2])

            # Nối 2 bảng
            df = pd.concat(
                [df, df_next],
                ignore_index=True
            )
          
    # Lấy dòng đầu làm header
    df.columns = df.iloc[0]

    # Xóa dòng header khỏi dữ liệu
    df = df.drop(df.index[0])
    
    df_dict = {
        "df1": df
    }

    df_dict = chuan_hoa_header_2_dong(df_dict)

    df = df_dict["df1"]
    mapping = {
            "BH hàng hoá vận chuyển": "Bảo hiểm hàng hoá vận chuyển",
            "BH sức khoẻ": "Bảo hiểm sức khoẻ",
            "BH tài sản và thiệt hại": "Bảo hiểm tài sản",
            "BH hàng hóa vận chuyển": "Bảo hiểm hàng hoá vận chuyển",
            "BH hàng không": "Bảo hiểm hàng không",
            "BH xe cơ giới": "Bảo hiểm xe cơ giới",
            "BH cháy, nổ": "Bảo hiểm cháy, nổ",
            "BH thân tàu và TNDS chủ tàu": "Bảo hiểm thân tàu và TNDS của chủ tàu",
            "BH trách  nhiệm": "Bảo hiểm trách nhiệm",
            "BH trách nhiệm": "Bảo hiểm trách nhiệm",
            "BH tín dụng và rủi ro tài chính": "Bảo hiểm tín dụng và rủi ro tài chính",
            "BH thiệt hại kinh doanh": "Bảo hiểm thiệt hại khác",
            "BH nông nghiệp": "Bảo hiểm nông nghiệp",
            "BH bảo lãnh": "Bảo hiểm bảo lãnh",
            "Bảo hiểm trách  nhiệm": "Bảo hiểm trách nhiệm",
            "Bảo hiểm hàng hóa vận chuyển": "Bảo hiểm hàng hoá vận chuyển",
            "Bảo hiểm thân tàu và TNDS chủ tàu": "Bảo hiểm thân tàu và TNDS của chủ tàu",
            "Bảo hiểm tài sản và thiệt hại": "Bảo hiểm tài sản",
            "Bảo hiểm tài sản và bảo hiểm thiệt hại": "Bảo hiểm thiệt hại",
            "Bảo hiểm thiệt hại kinh doanh": "Bảo hiểm thiệt hại khác",
            "TỔNG": "TỔNG"
         
        }

    df["Nghiệp vụ"] = (
        df["Nghiệp vụ"]
        .astype(str)
        .str.strip()
        .replace(mapping)
    )

    
    return redistribute(df)

def extract_phu_luc_3(doc, pdf_path, year):

  

    target_page = None

    # =========================
    # tìm trang chứa Phụ lục 3
    # =========================
    for i, page in enumerate(doc):

        text = page.get_text().lower()

        if "phụ lục 3" in text:
            target_page = i + 1

            break


    if target_page is None:
       
        return None


    # =========================
    # đọc bảng trang đầu
    # =========================
    tables = camelot.read_pdf(
        pdf_path,
        pages=str(target_page),
        flavor="lattice"
    )

    tables = filter_tables(
    tables,
    min_rows=2,
    min_cols=2
)


    if len(tables) == 0:
       
        return None


    df = tables[0].df


    # =========================
    # kiểm tra trang kế tiếp
    # =========================
    next_page = target_page + 1


    if next_page <= len(doc):

        next_text = doc[next_page - 1].get_text().lower()


        # không phải Phụ lục 4 -> bảng còn tiếp
        if "phụ lục 4" not in next_text:

           


            next_tables = camelot.read_pdf(
                pdf_path,
                pages=str(next_page),
                flavor="hybrid"
            )
            next_tables = filter_tables(
    next_tables,
    min_rows=2,
    min_cols=2
)

            if len(next_tables) > 0:

                df_next = next_tables[0].df


                # bỏ 2 dòng header lặp
                df_next = df_next.drop(
                    df_next.index[:2]
                )


                df = pd.concat(
                    [
                        df,
                        df_next
                    ],
                    ignore_index=True
                )


    # =========================
    # cắt dòng "công ty bảo hiểm nhân thọ"
    # bỏ luôn dòng này
    # =========================

    stop_idx = None

    stop_keywords = {
        "công ty bảo hiểm nhân thọ",
        "doanh nghiệp bảo hiểm nhân thọ"
    }

    for i, row in df.iterrows():
        if any(
            str(x).strip().lower() in stop_keywords
            for x in row
        ):
            stop_idx = i
            break

    
    if stop_idx is not None:

      
        df = df.iloc[:stop_idx]

    df.columns = df.iloc[0]

    # Xóa dòng header khỏi dữ liệu
    df = df.drop(df.index[0])
    # =========================
    # chuẩn hóa header 2 dòng
    # =========================

    df_dict = {
        "df1": df
    }


    df_dict = chuan_hoa_header_2_dong(
        df_dict
    )
    
    

    df = df_dict["df1"]
    
    if any(
            ("doanh" in str(x).strip().lower()) or
            ("công ty" in str(x).strip().lower())
            for x in df.iloc[0]
        ):
            df = df.drop(index=0).reset_index(drop=True)
    
    df = redistribute(df)
   
    df = doi_ten_dn(df)
 
    
    cols_keep = []

    for col in df.columns:
            col_str = str(col).strip()

            # giữ cột không có năm (TT, Doanh nghiệp...)
            if "năm" not in col_str.lower():
                cols_keep.append(col)
            # giữ cột của năm cần lấy
            elif re.search(rf"năm\s*{year}\b", col_str.lower()):
                cols_keep.append(col)

    df = df[cols_keep]
   

        # =========================
        # đổi tên cột giống file 2022
        # =========================
    rename_map = {}

    for col in df.columns:

            col_str = str(col).strip().lower()

            if "tên công ty" in col_str or "tên doanh" in col_str:
                rename_map[col] = "Doanh nghiệp"

            elif "phí bảo hiểm" in col_str:
                rename_map[col] = f"Phí bảo hiểm gốc (*)/Năm {year}"

            elif "thị phần" in col_str:
                rename_map[col] = f"Thị phần/Năm {year}"

            elif ("bồi thường" in col_str) or ("trả tiền" in col_str):
                rename_map[col] = f"Bồi thường bảo hiểm gốc/Năm {year}"

    df = df.rename(columns=rename_map)
    return df

def redistribute(df):
    """
    Redistribute lại các dòng bị lệch cột.

    Chỉ xử lý những dòng có ô rỗng ("") hoặc NaN.

    Cách làm:
    - Gộp toàn bộ giá trị trong dòng.
    - Nếu trong một ô có nhiều giá trị cách nhau bởi khoảng trắng thì tách ra.
    - Nếu tổng số giá trị sau khi tách đúng bằng số cột thì ghi đè lại dòng đó.
    """

    n_cols = len(df.columns)

    for idx in df.index:

        row = df.loc[idx]
       # Xử lý riêng dòng TỔNG
        if any(str(x).strip().upper() == "TỔNG" for x in row):

            values = [""]   # STT luôn để trống

            for cell in row:

                if pd.isna(cell):
                    continue

                cell = str(cell).strip()

                if cell == "" or cell.upper() == "TỔNG":
                    continue

                parts = re.split(r"\s{2,}|\t+", cell)

                if len(parts) == 1 and re.search(r"\d", cell):

                    parts = re.split(r"\s+", cell)

                    if not any(re.fullmatch(r"[\d.,%]+", p) for p in parts):
                        parts = [cell]

                values.extend(parts)

            # Chèn TỔNG vào cột Doanh nghiệp (cột thứ 2)
            values.insert(1, "TỔNG")

            if len(values) == n_cols:
                df.loc[idx] = values

            continue

        values = []

        for cell in row:

            if pd.isna(cell):
                continue

            cell = str(cell).strip()

            if cell == "":
                continue

            # Tách theo khoảng trắng liên tiếp
            parts = re.split(r"\s{2,}|\t+", cell)

            # Nếu không tách được bằng nhiều khoảng trắng
            # nhưng trong ô có cả chữ và số thì thử tách theo 1 khoảng trắng
            if len(parts) == 1:

                # Có chứa ít nhất một số
                if re.search(r"\d", cell):

                    parts = re.split(r"\s+", cell)

                    # Nếu sau khi tách có phần tử không phải số
                    # thì giữ nguyên ô
                    if not any(re.fullmatch(r"[\d.,%]+", p) for p in parts):
                        parts = [cell]

            values.extend(parts)

        # Chỉ redistribute nếu đủ đúng số cột
        if len(values) == n_cols:
            df.loc[idx] = values

    return df

def chuan_hoa_header_2_dong(df_dict):
    
    result = {}

    for sheet_name, df in df_dict.items():

        if df.empty:
            result[sheet_name] = df.copy()
            continue

        # Chỉ kiểm tra header có NaN hay không
        header_has_nan = any(
    pd.isna(col) or str(col).strip() == ""
    for col in df.columns
)

        if not header_has_nan:
            new_df = df.copy()
            new_df = new_df.dropna(how="all")
            new_df = new_df.dropna(axis=1, how="all")
            new_df = new_df.reset_index(drop=True)
            result[sheet_name] = new_df
            continue

        parent_headers = list(df.columns)
        child_headers = list(df.iloc[0])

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
                    col_name = f"{parent_clean}/{child_clean}"

            elif parent_clean and not child_clean:
                col_name = parent_clean

            elif not parent_clean and child_clean:
                if last_parent:
                    col_name = f"{last_parent}/{child_clean}"
                else:
                    col_name = child_clean

            else:
                col_name = None

            new_columns.append(col_name)

        # Bỏ dòng header thứ 2
        new_df = df.iloc[1:].copy()
        new_df.columns = new_columns

        new_df = new_df.dropna(how="all")
        new_df = new_df.dropna(axis=1, how="all")
        new_df = new_df.reset_index(drop=True)

        result[sheet_name] = new_df
  
    return result
def clean_nv(df, year):
        
       
        rename_map = {}
        prev_year = year - 1
        for col in df.columns:
            c_upper = str(col)
            c = str(col).strip().lower()
    
            if "nghiệp vụ" in c:
                rename_map[col] = "Nghiệp vụ bảo hiểm"
    
            elif "phí bảo hiểm" in c and str(year) in c:
                rename_map[col] = f"Phí bảo hiểm gốc/Năm {year}"
            elif "bồi thường" in c and "thuộc" in c and str(year) in c:
                rename_map[col] = f"Bồi thường thuộc trách nhiệm giữ lại/Năm {year}"

            elif "bồi thường" in c and str(year) in c:
                rename_map[col] = f"Bồi thường bảo hiểm gốc/Năm {year}"
    
          

            elif str(year) not in c:
                rename_map[col] = c_upper + "/Năm " + str(year)
    
        df = df.rename(columns=rename_map)
    
    
        # =========================
        # lấy dữ liệu năm hiện tại và năm trước
        # =========================
        premium_now_col = next(
            c for c in df.columns
            if "phí bảo hiểm gốc" in c.lower()
            and f"năm {year}" in c.lower()
        )
    
        premium_prev_col = next(
            c for c in df.columns
            if "phí bảo hiểm gốc" in c.lower()
            and str(prev_year) in c.lower()
        )
    
        # chuyển về số
        for col in [premium_now_col, premium_prev_col]:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.replace(" ", "", regex=False)
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")
    
    
        # =========================
        # tính tăng / giảm
        # =========================
        df[f"Tăng/giảm/Năm {year}"] = (
            df[premium_now_col] - df[premium_prev_col]
        )
    
        df[f"Tăng trưởng (%)/ Năm {year}"] = (
            df[f"Tăng/giảm/Năm {year}"]
            / df[premium_prev_col]
            * 100
        ).round(2)
    
    
        # nếu năm trước = 0
        df.loc[
            df[premium_prev_col] == 0,
            f"Tăng trưởng (%)/ Năm {year}"
        ] = None
    
    
        # =========================
        # thêm STT
        # =========================
        df.insert(
            0,
            "STT",
            range(1, len(df) + 1)
        )
    
    
        # =========================
        # đổi tên nghiệp vụ
        # =========================
 
        
    
    
        # =========================
        # chỉ giữ đúng các cột output
        # =========================
        df = df[
            [
                "STT",
                "Nghiệp vụ bảo hiểm",
                f"Phí bảo hiểm gốc/Năm {year}",
                f"Tăng/giảm/Năm {year}",
                f"Tăng trưởng (%)/ Năm {year}",
                f"Bồi thường bảo hiểm gốc/Năm {year}",
                f"Bồi thường thuộc trách nhiệm giữ lại/Năm {year}",
            ]
        ]
        return df
def crawl(url, year_start, year_end, report_id):
    print("Bắt đầu crawl")
    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        page = browser.new_page()
        for year in range(year_start,year_end):
         
            page.goto(
                f"{url}-nam-{year}",
                
                wait_until="domcontentloaded"
            )
            

            # chờ nút download xuất hiện
            page.wait_for_selector(
                ".toolbarButton.download.hiddenMediumView.vue-pdf-app-icon.download-button"
            )

            # click và bắt file tải xuống
            with page.expect_download() as download_info:
                page.click(
                    ".toolbarButton.download.hiddenMediumView.vue-pdf-app-icon.download-button"
                )

            download = download_info.value

            pdf_path = download.path()
            doc = fitz.open(pdf_path)


            print(f"Download xong: {year}")
    
            df1 = extract_bang4(doc, pdf_path, year)
        
            df2 = extract_phu_luc_3(doc, pdf_path, year)
            df3 = text_to_df(bieu2_to_df(doc), year)
           
        
            
            df1 = pd.merge(
                df1,
                df3,
                on=["Nghiệp vụ"],
                how="outer"
            ).fillna("-")


            
            df1 = df1.rename(columns={
                "Nghiệp vụ": "Nghiệp vụ bảo hiểm"

            })

        
            df1.columns = df1.columns.str.replace("\n", "", regex=False)
            if not df1.columns.str.contains(
            "Bồi thường thuộc trách nhiệm giữ lại",
            regex=False
        ).any():
                df1.columns = df1.columns.str.replace(
                "Bồi thường thuộc",
                "Bồi thường thuộc trách nhiệm giữ lại",
                regex=False
            )
            
            df1 = clean_nv(df1, year)

            folder = f"analysis/media/reports/{report_id}"

            os.makedirs(folder, exist_ok=True)

            
            df1.to_csv(
                            os.path.join(folder, f"nghiep_vu_{year}.csv"),
                            index=False,
                            encoding="utf-8-sig"
                        )
            df2.to_csv(
                            os.path.join(folder, f"doanh_nghiep_{year}.csv"),
                            index=False,
                            encoding="utf-8-sig"
                                    )
            
                
        browser.close()  
    return folder

