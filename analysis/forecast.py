import pandas as pd
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from pmdarima import auto_arima

def model_gradientboosting_dn(reports_id, df_model):
    
    def tao_bang_model_pbhg(df):
        df = df.copy()
        df = df.sort_values(["Doanh nghiệp", "Năm"]).reset_index(drop=True)

        cot_so = [
            "Năm",
            "Phí BH gốc",
            "Bồi thường BH gốc",
            "Tỷ lệ bồi thường (%)",
            "Tăng/giảm phí BH gốc (%)",
            "Thị phần (%)"
        ]

        for col in cot_so:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # ===== FIX MOMENTUM (THÊM) =====
        df["Momentum 1Y (%)"] = df.groupby("Doanh nghiệp")["Phí BH gốc"].pct_change() * 100
        df["Momentum 2Y (%)"] = df.groupby("Doanh nghiệp")["Phí BH gốc"].pct_change(2) * 100

        if "Tăng/giảm phí BH gốc (%)" not in df.columns:
            df["Tăng/giảm phí BH gốc (%)"] = (
                df.groupby("Doanh nghiệp")["Phí BH gốc"].pct_change() * 100
            )

        df["Tổng phí thị trường"] = df.groupby("Năm")["Phí BH gốc"].transform("sum")

        if "Thị phần (%)" not in df.columns:
            df["Thị phần (%)"] = df["Phí BH gốc"] / df["Tổng phí thị trường"] * 100

        df["Phí BH gốc năm trước"] = df.groupby("Doanh nghiệp")["Phí BH gốc"].shift(1)
        df["Phí BH gốc 2 năm trước"] = df.groupby("Doanh nghiệp")["Phí BH gốc"].shift(2)

        df["Thị phần năm trước (%)"] = df.groupby("Doanh nghiệp")["Thị phần (%)"].shift(1)

        df["Thay đổi thị phần (điểm %)"] = df["Thị phần (%)"] - df["Thị phần năm trước (%)"]

        df["Thị phần TB 3 năm (%)"] = df.groupby("Doanh nghiệp")["Thị phần (%)"].transform(
            lambda x: x.rolling(3, min_periods=1).mean()
        )

        df["Xếp hạng thị phần"] = df.groupby("Năm")["Thị phần (%)"].rank(ascending=False)

        df["Log phí BH gốc"] = np.log1p(df["Phí BH gốc"])

        # ===== FIX: thêm short-term trend =====
        df["Tăng trưởng TB ngắn hạn (%)"] = df.groupby("Doanh nghiệp")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(2, min_periods=1).mean())

        df["Tăng trưởng phí TB 2 năm (%)"] = df.groupby("Doanh nghiệp")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(2, min_periods=1).mean())

        df["Tăng trưởng phí TB 3 năm (%)"] = df.groupby("Doanh nghiệp")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(3, min_periods=1).mean())

        df["Độ biến động tăng trưởng 3 năm"] = df.groupby("Doanh nghiệp")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(3, min_periods=2).std())

        df["Tỷ lệ bồi thường năm trước (%)"] = df.groupby("Doanh nghiệp")["Tỷ lệ bồi thường (%)"].shift(1)

        df["Tăng trưởng phí năm sau (%)"] = (
            df.groupby("Doanh nghiệp")["Phí BH gốc"].shift(-1) / df["Phí BH gốc"] - 1
        ) * 100

        df["Tăng trưởng phí năm sau (%)"] = df["Tăng trưởng phí năm sau (%)"].clip(-60, 100)

        return df


  
    df_model = tao_bang_model_pbhg(df_model)


    # ==============================
    # 2. FEATURES (GIỮ NGUYÊN + MOMENTUM)
    # ==============================

    feature_cols = [
        "Phí BH gốc",
        "Log phí BH gốc",
        "Phí BH gốc năm trước",
        "Phí BH gốc 2 năm trước",
        "Tăng/giảm phí BH gốc (%)",
        "Tăng trưởng phí TB 2 năm (%)",
        "Tăng trưởng phí TB 3 năm (%)",
        "Thị phần (%)",
        "Thị phần năm trước (%)",
        "Momentum 1Y (%)",
        
    ]


    # ==============================
    # 3. TRAIN DATA
    # ==============================

    train_df = df_model.dropna(subset=["Tăng trưởng phí năm sau (%)"]).copy()

    X = train_df[["Doanh nghiệp"] + feature_cols].copy()
    y = train_df["Tăng trưởng phí năm sau (%)"].copy()

    thi_phan_weight = train_df["Thị phần (%)"].copy()
    thi_phan_weight.name = "_thi_phan_weight"

    X = pd.get_dummies(X, columns=["Doanh nghiệp"], drop_first=True)

    data_train = pd.concat(
        [train_df[["Năm"]], X, y, thi_phan_weight],
        axis=1
    ).dropna()

    train_data = data_train[data_train["Năm"] <= 2023].copy()
    test_data = data_train[data_train["Năm"] >= 2024].copy()

    X_train = train_data.drop(columns=["Năm", "Tăng trưởng phí năm sau (%)", "_thi_phan_weight"])
    y_train = train_data["Tăng trưởng phí năm sau (%)"]

    X_test = test_data.drop(columns=["Năm", "Tăng trưởng phí năm sau (%)", "_thi_phan_weight"])
    y_test = test_data["Tăng trưởng phí năm sau (%)"]



    market_share = pd.to_numeric(
        train_data["_thi_phan_weight"],
        errors="coerce"
    ).replace([np.inf, -np.inf], np.nan)

    growth = pd.to_numeric(
        train_data["Tăng/giảm phí BH gốc (%)"],
        errors="coerce"
    ).replace([np.inf, -np.inf], np.nan)

    # Điền các giá trị lỗi
    market_share = market_share.fillna(0)
    growth = growth.fillna(0)

    # Tránh weight quá lớn do pct_change khi mẫu số gần 0
    growth = growth.clip(lower=-60, upper=100)

    mean_market_share = market_share.mean()

    # Tránh chia cho 0 hoặc NaN
    if not np.isfinite(mean_market_share) or mean_market_share <= 0:
        w_market = pd.Series(
            1.0,
            index=train_data.index,
            dtype="float64"
        )
    else:
        w_market = 1 + market_share / mean_market_share

    # Chỉ tăng trọng số cho tăng trưởng dương
    w_momentum = 1 + growth.clip(lower=0) / 8

    w_train = w_market * w_momentum

    # Làm sạch weight lần cuối
    w_train = (
        w_train
        .replace([np.inf, -np.inf], np.nan)
        .fillna(1.0)
        .clip(lower=0.1, upper=20.0)
        .astype("float64")
    )

    X_train = X_train.replace([np.inf, -np.inf], np.nan).fillna(0)
    X_test = X_test.replace([np.inf, -np.inf], np.nan).fillna(0)


    # ==============================
    # 6. MODEL 2 - HGBR (GIẢM REG + TĂNG SENSITIVITY)
    # ==============================

    model_gb = HistGradientBoostingRegressor(
        max_iter=400,
        learning_rate=0.03,
        max_leaf_nodes=31,
        l2_regularization=0.7,
        random_state=42
    )
    model_gb.fit(X_train, y_train, sample_weight=w_train.values)

    y_pred_gb = model_gb.predict(X_test)


    # ==============================
    # 7. ENSEMBLE (BÁM TREND HƠN)
    # ==============================

    y_pred =  y_pred_gb  # 🔥 FIX

    


    # ==============================
    # 8. PREDICT 2026
    # ==============================

    df_2025 = df_model[df_model["Năm"] == 2025].copy()

    X_2025 = df_2025[["Doanh nghiệp"] + feature_cols].copy()
    X_2025 = pd.get_dummies(X_2025, columns=["Doanh nghiệp"], drop_first=True)
    X_2025 = X_2025.reindex(columns=X_train.columns, fill_value=0)


    df_2025["Tăng trưởng GB (%)"] = model_gb.predict(X_2025)

    df_2025["Tăng trưởng dự báo thô (%)"] = (
     
        1 * df_2025["Tăng trưởng GB (%)"]
    )

    df_2025["Tăng trưởng lịch sử (%)"] = (
        0.7 * df_2025["Tăng trưởng phí TB 2 năm (%)"] +
        0.3 * df_2025["Tăng trưởng phí TB 3 năm (%)"]
    )

    # 🔥 FIX: blend lịch sử + model để bám trend gần hơn
    df_2025["Tăng trưởng dự báo cuối (%)"] = np.clip(
        0.7 * df_2025["Tăng trưởng dự báo thô (%)"] +
        0.3 * df_2025["Tăng trưởng lịch sử (%)"],
        -60,
        100
    )

    df_2025["Dự báo phí BH gốc 2026"] = (
        df_2025["Phí BH gốc"] *
        (1 + df_2025["Tăng trưởng dự báo cuối (%)"] / 100)
    )


    du_bao_2026 = df_2025[[
        "Doanh nghiệp",
        "Phí BH gốc",
        "Thị phần (%)",
        "Tăng trưởng phí TB 2 năm (%)",
        "Tăng trưởng phí TB 3 năm (%)",
        "Tăng trưởng GB (%)",
        "Tăng trưởng dự báo thô (%)",
        "Tăng trưởng dự báo cuối (%)",
        "Dự báo phí BH gốc 2026"
    ]]





    def tao_feature_tong(df):
        df = df.copy()
        df = df.sort_values("Năm").reset_index(drop=True)

        # =========================
        # BASIC FEATURES
        # =========================

        df["Log phí BH gốc"] = np.log1p(df["Phí BH gốc"])

        df["Phí BH gốc năm trước"] = df["Phí BH gốc"].shift(1)

        df["Phí BH gốc 2 năm trước"] = df["Phí BH gốc"].shift(2)

        # =========================
        # GROWTH FEATURES
        # =========================

        df["Tăng/giảm phí BH gốc (%)"] = df["Phí BH gốc"].pct_change() * 100

        df["Tăng trưởng phí TB 2 năm (%)"] = (
            df["Tăng/giảm phí BH gốc (%)"]
            .rolling(2, min_periods=1)
            .mean()
        )

        df["Tăng trưởng phí TB 3 năm (%)"] = (
            df["Tăng/giảm phí BH gốc (%)"]
            .rolling(3, min_periods=1)
            .mean()
        )

        # =========================
        # MOMENTUM
        # =========================

        df["Momentum 1Y (%)"] = df["Tăng/giảm phí BH gốc (%)"]

        df["Momentum 2Y (%)"] = df["Phí BH gốc"].pct_change(2) * 100

        # =========================
        # THỊ PHẦN (FIX QUAN TRỌNG)
        # =========================
        # Tổng thị trường luôn = 100%
        # nên phải thay bằng "proxy market share"

        df["Thị phần (%)"] = 100.0

        df["Thị phần năm trước (%)"] = 100.0

        df["Thay đổi thị phần (điểm %)"] = 0.0

        return df

    tong = df_model.groupby("Năm").agg({
        "Phí BH gốc": "sum",
        "Bồi thường BH gốc": "sum"
    }).reset_index()

    tong = tao_feature_tong(tong)
    tong_2025 = tong[tong["Năm"] == 2025].copy()

    # Feature đúng như lúc train
    X_2025 = tong_2025[feature_cols].fillna(0)

    X_2025 = df_2025[["Doanh nghiệp"] + feature_cols].copy()

    X_2025 = pd.get_dummies(X_2025, columns=["Doanh nghiệp"], drop_first=True)

    # QUAN TRỌNG NHẤT
    X_2025 = X_2025.reindex(columns=X_train.columns, fill_value=0)

    growth_gb = model_gb.predict(X_2025)[0]

    growth =  growth_gb

    # Quy đổi sang tổng phí 2026
    tong_2026 = (
        tong_2025["Phí BH gốc"].iloc[0]
        * (1 + growth / 100)
    )

    du_bao_2026.to_excel(f"analysis/media/reports/{reports_id}/du_bao_doanh_nghiep_gradient_boosting.xlsx")

# ===================================

def model_arima_dn(reports_id, df):
    
    df = df.sort_values(["Doanh nghiệp", "Năm"])

    forecast_result = []
    df = df.groupby("Doanh nghiệp").filter(
        lambda x: x["Phí BH gốc"].notna().all()
    )
    # Lấy danh sách doanh nghiệp
    companies = df["Doanh nghiệp"].unique()

    for company in companies:


        # Chuỗi thời gian của doanh nghiệp
        ts = (
            df[df["Doanh nghiệp"] == company]
            .set_index("Năm")["Phí BH gốc"]
            .astype(float)
        )

        # Tự chọn p,d,q
        auto_model = auto_arima(
            ts,
            seasonal=False,
            trace=False,
            error_action="ignore",
            suppress_warnings=True
        )

        order = auto_model.order

        # Huấn luyện ARIMA
        model = ARIMA(ts, order=order)
        result = model.fit()

        # Dự báo 1 năm
        forecast = result.forecast(steps=1)

        forecast_result.append({
            "Doanh nghiệp": company,
            "ARIMA": order,
            "Dự báo 2026": forecast.iloc[0]
        })

    # Kết quả
    forecast_df = pd.DataFrame(forecast_result)


    # Lưu Excel
    forecast_df.to_excel(f"analysis/media/reports/{reports_id}/du_bao_doanh_nghiep_arima_time_series.xlsx", index=False)



def model_gradientboosting_nv(reports_id, df_model):
    def tao_bang_model_pbhg_nv(df):
        df = df.copy()
        df = df.sort_values(["Nghiệp vụ bảo hiểm", "Năm"]).reset_index(drop=True)

        cot_so = [
            "Năm",
            "Phí BH gốc",
            "Bồi thường BH gốc",
            "Tỷ lệ bồi thường (%)",
            "Tăng/giảm phí BH gốc (%)",
            "Thị phần (%)"
        ]

        for col in cot_so:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # ===== FIX MOMENTUM (THÊM) =====
        df["Momentum 1Y (%)"] = df.groupby("Nghiệp vụ bảo hiểm")["Phí BH gốc"].pct_change() * 100
        df["Momentum 2Y (%)"] = df.groupby("Nghiệp vụ bảo hiểm")["Phí BH gốc"].pct_change(2) * 100

        if "Tăng/giảm phí BH gốc (%)" not in df.columns:
            df["Tăng/giảm phí BH gốc (%)"] = (
                df.groupby("Nghiệp vụ bảo hiểm")["Phí BH gốc"].pct_change() * 100
            )

        df["Tổng phí thị trường"] = df.groupby("Năm")["Phí BH gốc"].transform("sum")

        if "Thị phần (%)" not in df.columns:
            df["Thị phần (%)"] = df["Phí BH gốc"] / df["Tổng phí thị trường"] * 100

        df["Phí BH gốc năm trước"] = df.groupby("Nghiệp vụ bảo hiểm")["Phí BH gốc"].shift(1)
        df["Phí BH gốc 2 năm trước"] = df.groupby("Nghiệp vụ bảo hiểm")["Phí BH gốc"].shift(2)

        df["Thị phần năm trước (%)"] = df.groupby("Nghiệp vụ bảo hiểm")["Thị phần (%)"].shift(1)

        df["Thay đổi thị phần (điểm %)"] = df["Thị phần (%)"] - df["Thị phần năm trước (%)"]

        df["Thị phần TB 3 năm (%)"] = df.groupby("Nghiệp vụ bảo hiểm")["Thị phần (%)"].transform(
            lambda x: x.rolling(3, min_periods=1).mean()
        )

        df["Xếp hạng thị phần"] = df.groupby("Năm")["Thị phần (%)"].rank(ascending=False)

        df["Log phí BH gốc"] = np.log1p(df["Phí BH gốc"])

        # ===== FIX: thêm short-term trend =====
        df["Tăng trưởng TB ngắn hạn (%)"] = df.groupby("Nghiệp vụ bảo hiểm")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(2, min_periods=1).mean())

        df["Tăng trưởng phí TB 2 năm (%)"] = df.groupby("Nghiệp vụ bảo hiểm")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(2, min_periods=1).mean())

        df["Tăng trưởng phí TB 3 năm (%)"] = df.groupby("Nghiệp vụ bảo hiểm")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(3, min_periods=1).mean())

        df["Độ biến động tăng trưởng 3 năm"] = df.groupby("Nghiệp vụ bảo hiểm")[
            "Tăng/giảm phí BH gốc (%)"
        ].transform(lambda x: x.rolling(3, min_periods=2).std())

        df["Tỷ lệ bồi thường năm trước (%)"] = df.groupby("Nghiệp vụ bảo hiểm")["Tỷ lệ bồi thường (%)"].shift(1)

        df["Tăng trưởng phí năm sau (%)"] = (
            df.groupby("Nghiệp vụ bảo hiểm")["Phí BH gốc"].shift(-1) / df["Phí BH gốc"] - 1
        ) * 100

        df["Tăng trưởng phí năm sau (%)"] = df["Tăng trưởng phí năm sau (%)"].clip(-60, 100)

        return df


   
    df_model = tao_bang_model_pbhg_nv(df_model)


    # ==============================
    # 2. FEATURES (GIỮ NGUYÊN + MOMENTUM)
    # ==============================

    feature_cols = [
        "Phí BH gốc",
        "Log phí BH gốc",
        "Phí BH gốc năm trước",
        "Phí BH gốc 2 năm trước",
        "Tăng/giảm phí BH gốc (%)",
        "Tăng trưởng phí TB 2 năm (%)",
        "Tăng trưởng phí TB 3 năm (%)",
        "Thị phần (%)",
        "Thị phần năm trước (%)",
        "Momentum 1Y (%)",
        
    ]


    # ==============================
    # 3. TRAIN DATA
    # ==============================

    train_df = df_model.dropna(subset=["Tăng trưởng phí năm sau (%)"]).copy()

    X = train_df[["Nghiệp vụ bảo hiểm"] + feature_cols].copy()
    y = train_df["Tăng trưởng phí năm sau (%)"].copy()

    thi_phan_weight = train_df["Thị phần (%)"].copy()
    thi_phan_weight.name = "_thi_phan_weight"

    X = pd.get_dummies(X, columns=["Nghiệp vụ bảo hiểm"], drop_first=True)

    data_train = pd.concat(
        [train_df[["Năm"]], X, y, thi_phan_weight],
        axis=1
    ).dropna()

    train_data = data_train[data_train["Năm"] <= 2023].copy()
    test_data = data_train[data_train["Năm"] >= 2024].copy()

    X_train = train_data.drop(columns=["Năm", "Tăng trưởng phí năm sau (%)", "_thi_phan_weight"])
    y_train = train_data["Tăng trưởng phí năm sau (%)"]

    X_test = test_data.drop(columns=["Năm", "Tăng trưởng phí năm sau (%)", "_thi_phan_weight"])
    y_test = test_data["Tăng trưởng phí năm sau (%)"]


    # ==============================
    # 4. WEIGHT (FIX QUAN TRỌNG)
    # ==============================

   # ==============================
# 4. SAMPLE WEIGHT AN TOÀN
# ==============================

    market_share = pd.to_numeric(
        train_data["_thi_phan_weight"],
        errors="coerce"
    ).replace([np.inf, -np.inf], np.nan)

    growth = pd.to_numeric(
        train_data["Tăng/giảm phí BH gốc (%)"],
        errors="coerce"
    ).replace([np.inf, -np.inf], np.nan)

    # Điền các giá trị lỗi
    market_share = market_share.fillna(0)
    growth = growth.fillna(0)

    # Tránh weight quá lớn do pct_change khi mẫu số gần 0
    growth = growth.clip(lower=-60, upper=100)

    mean_market_share = market_share.mean()

    # Tránh chia cho 0 hoặc NaN
    if not np.isfinite(mean_market_share) or mean_market_share <= 0:
        w_market = pd.Series(
            1.0,
            index=train_data.index,
            dtype="float64"
        )
    else:
        w_market = 1 + market_share / mean_market_share

    # Chỉ tăng trọng số cho tăng trưởng dương
    w_momentum = 1 + growth.clip(lower=0) / 8

    w_train = w_market * w_momentum

    # Làm sạch weight lần cuối
    w_train = (
        w_train
        .replace([np.inf, -np.inf], np.nan)
        .fillna(1.0)
        .clip(lower=0.1, upper=20.0)
        .astype("float64")
    )

    X_train = X_train.replace([np.inf, -np.inf], np.nan).fillna(0)
    X_test = X_test.replace([np.inf, -np.inf], np.nan).fillna(0)
    



  


    # ==============================
    # 6. MODEL 2 - HGBR (GIẢM REG + TĂNG SENSITIVITY)
    # ==============================

    model_gb = HistGradientBoostingRegressor(
        max_iter=400,
        learning_rate=0.08,
        max_leaf_nodes=31,
        l2_regularization=0.7,
        random_state=42
    )
    model_gb.fit(X_train, y_train, sample_weight=w_train.values)

    y_pred_gb = model_gb.predict(X_test)


    # ==============================
    # 7. ENSEMBLE (BÁM TREND HƠN)
    # ==============================

    y_pred =  y_pred_gb  # 🔥 FIX



    # ==============================
    # 8. PREDICT 2026
    # ==============================

    df_2025 = df_model[df_model["Năm"] == 2025].copy()

    X_2025 = df_2025[["Nghiệp vụ bảo hiểm"] + feature_cols].copy()
    X_2025 = pd.get_dummies(X_2025, columns=["Nghiệp vụ bảo hiểm"], drop_first=True)
    X_2025 = X_2025.reindex(columns=X_train.columns, fill_value=0)


    df_2025["Tăng trưởng GB (%)"] = model_gb.predict(X_2025)

    df_2025["Tăng trưởng dự báo thô (%)"] = (
       
        df_2025["Tăng trưởng GB (%)"]
    )

    df_2025["Tăng trưởng lịch sử (%)"] = (
        0.7 * df_2025["Tăng trưởng phí TB 2 năm (%)"] +
        0.3 * df_2025["Tăng trưởng phí TB 3 năm (%)"]
    )

    # 🔥 FIX: blend lịch sử + model để bám trend gần hơn
    df_2025["Tăng trưởng dự báo cuối (%)"] = np.clip(
        0.7 * df_2025["Tăng trưởng dự báo thô (%)"] +
        0.3 * df_2025["Tăng trưởng lịch sử (%)"],
        -60,
        100
    )

    df_2025["Dự báo phí BH gốc 2026"] = (
        df_2025["Phí BH gốc"] *
        (1 + df_2025["Tăng trưởng dự báo cuối (%)"] / 100)
    )


    du_bao_2026 = df_2025[[
        "Nghiệp vụ bảo hiểm",
        "Phí BH gốc",
        "Thị phần (%)",
        "Tăng trưởng phí TB 2 năm (%)",
        "Tăng trưởng phí TB 3 năm (%)",
        "Tăng trưởng GB (%)",
        "Tăng trưởng dự báo thô (%)",
        "Tăng trưởng dự báo cuối (%)",
        "Dự báo phí BH gốc 2026"
    ]]





    def tao_feature_tong(df):
        df = df.copy()
        df = df.sort_values("Năm").reset_index(drop=True)

        # =========================
        # BASIC FEATURES
        # =========================

        df["Log phí BH gốc"] = np.log1p(df["Phí BH gốc"])

        df["Phí BH gốc năm trước"] = df["Phí BH gốc"].shift(1)

        df["Phí BH gốc 2 năm trước"] = df["Phí BH gốc"].shift(2)

        # =========================
        # GROWTH FEATURES
        # =========================

        df["Tăng/giảm phí BH gốc (%)"] = df["Phí BH gốc"].pct_change() * 100

        df["Tăng trưởng phí TB 2 năm (%)"] = (
            df["Tăng/giảm phí BH gốc (%)"]
            .rolling(2, min_periods=1)
            .mean()
        )

        df["Tăng trưởng phí TB 3 năm (%)"] = (
            df["Tăng/giảm phí BH gốc (%)"]
            .rolling(3, min_periods=1)
            .mean()
        )

        # =========================
        # MOMENTUM
        # =========================

        df["Momentum 1Y (%)"] = df["Tăng/giảm phí BH gốc (%)"]

        df["Momentum 2Y (%)"] = df["Phí BH gốc"].pct_change(2) * 100

        # =========================
        # THỊ PHẦN (FIX QUAN TRỌNG)
        # =========================
        # Tổng thị trường luôn = 100%
        # nên phải thay bằng "proxy market share"

        df["Thị phần (%)"] = 100.0

        df["Thị phần năm trước (%)"] = 100.0

        df["Thay đổi thị phần (điểm %)"] = 0.0

        return df

    tong = df_model.groupby("Năm").agg({
        "Phí BH gốc": "sum",
        "Bồi thường BH gốc": "sum"
    }).reset_index()

    tong = tao_feature_tong(tong)
    tong_2025 = tong[tong["Năm"] == 2025].copy()

    X_2025 = tong_2025[feature_cols].fillna(0)

    X_2025 = df_2025[["Nghiệp vụ bảo hiểm"] + feature_cols].copy()

    X_2025 = pd.get_dummies(X_2025, columns=["Nghiệp vụ bảo hiểm"], drop_first=True)

    # QUAN TRỌNG NHẤT
    X_2025 = X_2025.reindex(columns=X_train.columns, fill_value=0)

  
    growth_gb = model_gb.predict(X_2025)[0]

    growth =  growth_gb

    # Quy đổi sang tổng phí 2026
    tong_2026 = (
        tong_2025["Phí BH gốc"].iloc[0]
        * (1 + growth / 100)
    )
    du_bao_2026.to_excel(f"analysis/media/reports/{reports_id}/du_bao_nghiep_vu_gradient_boosting.xlsx")


def model_arima_nv(reports_id, df):
    # Sắp xếp dữ liệu
    df = df.sort_values(["Nghiệp vụ bảo hiểm", "Năm"])

    forecast_result = []
    df = df.groupby("Nghiệp vụ bảo hiểm").filter(
        lambda x: x["Phí BH gốc"].notna().all()
    )
    # Lấy danh sách doanh nghiệp
    companies = df["Nghiệp vụ bảo hiểm"].unique()

    for company in companies:

        

        # Chuỗi thời gian của doanh nghiệp
        ts = (
            df[df["Nghiệp vụ bảo hiểm"] == company]
            .set_index("Năm")["Phí BH gốc"]
            .astype(float)
        )

        # Tự chọn p,d,q
        auto_model = auto_arima(
            ts,
            seasonal=False,
            trace=False,
            error_action="ignore",
            suppress_warnings=True
        )

        order = auto_model.order

        # Huấn luyện ARIMA
        model = ARIMA(ts, order=order)
        result = model.fit()

        # Dự báo 1 năm
        forecast = result.forecast(steps=1)

        forecast_result.append({
            "Nghiệp vụ bảo hiểm": company,
            "ARIMA": order,
            "Dự báo 2026": forecast.iloc[0]
        })

    # Kết quả
    forecast_df = pd.DataFrame(forecast_result)

    

    # Lưu Excel
    forecast_df.to_excel(f"analysis/media/reports/{reports_id}/du_bao_nghiep_vu_arima_time_series.xlsx", index=False)




