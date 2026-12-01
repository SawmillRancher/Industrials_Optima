"""Print key rows of a recalculated HXL model (label lookup by row key). Usage: python3 review.py <recalculated.xlsx>"""
import sys, openpyxl
import fw, build
from spec import scen_layout, build_spec
from spec2 import build_spec2
scen_layout(build.V0); build_spec(build.V0); build_spec2(build.V0); fw.number_rows(8)
R = fw.R
wb = openpyxl.load_workbook(sys.argv[1], data_only=True); ws = wb['Model']
cols = ['BU', 'BV', 'BW', 'BX', 'BY', 'BZ', 'CA', 'CB', 'CC', 'CD', 'CE']
print('%-12s' % '', *['%8s' % ws[c + '6'].value for c in cols])
for k in ['is_rev','g_rev_g','cm_ca_g','cm_dso_g','ep_ca_g','ep_dso_g','cal_g','cal_m','cm_m','ep_m','corp','g_adj','g_adjm','is_gm','is_op','is_int','is_etr','is_ni','e_adjni','e_eps','eps_dil','sh_dil','d_dda','r_adj','cf_wc','cf_cfo','cf_capex','fcf','cf_bb','cf_div','cf_debt','cf_end','bs_ar','bs_inv','bs_ppe','bs_ta','bs_eq','bs_chk','ds_rev','ds_total','ds_head','lv_x','lev_bb','bb_sh','bb_end','ra_roic','rn_ronta','v_ev','v_eveb','v_pea','v_fcfy','cal_fcf_d','cal_rev_chk','cal_eps_chk','dps']:
    r = R[k]; vals = []
    for c in cols:
        v = ws[f'{c}{r}'].value
        vals.append('%8.3f' % v if isinstance(v, (int, float)) and abs(v) < 5 else ('%8.1f' % v if isinstance(v, (int, float)) else '%8s' % str(v)[:8]))
    print('%-12s' % k, *vals)
d = wb['DCF']; print('DCF', [(a, round(d[a].value, 3) if isinstance(d[a].value, float) else d[a].value) for a in ('C13', 'C45', 'C46', 'C47', 'C48', 'C51', 'C53', 'C55', 'C88', 'C99', 'C108', 'N42')])
b = wb['Bull-Base-Bear']; print('BBB', [(a, round(b[a].value, 3) if isinstance(b[a].value, float) else b[a].value) for a in ('C9', 'H9', 'H12', 'H23', 'G27', 'H27', 'H28', 'H39', 'H44')])
