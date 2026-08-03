
from .excel import excel
from .taodb import taodb
from .eda import eda
from .forecast import model_arima_dn, model_arima_nv, model_gradientboosting_dn, model_gradientboosting_nv



def analyse(year_start, year_end, report_id): 
    folder = f"analysis/media/reports/{report_id}"
    bang_doanh_nghiep_join, bang_nghiep_vu_join = excel(report_id, year_start, year_end)
    bang_btbhg, bang_btbhg_nv,  bang_phibhg_dn, bang_phibhg_nv, ty_le_bt_dn, ty_le_bt_nv = taodb( report_id, bang_nghiep_vu_join, bang_doanh_nghiep_join)
    eda(bang_btbhg, bang_btbhg_nv,  bang_phibhg_dn, bang_phibhg_nv, report_id)
    model_arima_dn(report_id, ty_le_bt_dn)
    model_gradientboosting_dn(report_id, ty_le_bt_dn)
    model_gradientboosting_nv(report_id, ty_le_bt_nv)
    model_arima_nv(report_id, ty_le_bt_nv)



    return folder