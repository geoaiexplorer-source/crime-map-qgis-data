# 12장 Step 1: OLS 분석
# QGIS에서 '중구_변수' 레이어를 선택한 뒤 Python Console 편집기에서 실행한다.

import numpy as np
import statsmodels.api as sm
from qgis.core import NULL, QgsField, edit
from qgis.PyQt.QtCore import QVariant

y_field = "z_Crime"
x_fields = [
    "z_Pop", "z_Bell", "z_CCTV", "z_Busstop",
    "z_Commercial", "z_Conveni", "z_Lodging"
]

# 활성 레이어와 객체 불러오기
layer = iface.activeLayer()
if layer is None:
    raise RuntimeError("'중구_변수' 레이어를 선택한 뒤 실행하십시오.")

missing = [n for n in [y_field] + x_fields if layer.fields().indexOf(n) < 0]
if missing:
    raise RuntimeError(f"레이어에 없는 필드: {missing}")

features = list(layer.getFeatures())
if not features:
    raise RuntimeError("레이어에 객체가 없습니다.")

if any(f[n] is None or f[n] == NULL for f in features for n in [y_field] + x_fields):
    raise RuntimeError("변수에 결측치(NULL)가 있습니다.")

y = np.array([f[y_field] for f in features], dtype=float)
X = np.array([[f[n] for n in x_fields] for f in features], dtype=float)

# OLS 추정 (상수항 포함)
ols = sm.OLS(y, sm.add_constant(X)).fit()

results = {
    "ols_pred": ols.fittedvalues,
    "ols_resid": ols.resid,
    "ols_stdres": ols.get_influence().resid_studentized_internal,
}

# 없는 필드만 추가하고 객체 ID에 맞춰 저장
with edit(layer):
    new = [QgsField(name, QVariant.Double) for name in results
           if layer.fields().indexOf(name) < 0]
    if new:
        layer.dataProvider().addAttributes(new)
        layer.updateFields()
    idx = {name: layer.fields().indexOf(name) for name in results}
    for i, f in enumerate(features):
        for name, values in results.items():
            layer.changeAttributeValue(f.id(), idx[name], float(values[i]))

# 결과 출력
print("=" * 52)
print("OLS 분석 결과")
print("=" * 52)
print(f"{'Variable':<16}{'Coef.':>12}{'t':>10}{'p':>10}")
for n, b, t, p in zip(["Constant"] + x_fields, ols.params, ols.tvalues, ols.pvalues):
    print(f"{n:<16}{b:>12.4f}{t:>10.3f}{p:>10.4f}")
print("-" * 52)
print(f"N           : {int(ols.nobs)}")
print(f"R²          : {ols.rsquared:.4f}")
print(f"Adjusted R² : {ols.rsquared_adj:.4f}")
print(f"AIC         : {ols.aic:.2f}")
print(f"BIC         : {ols.bic:.2f}")
print("저장 완료: " + ", ".join(results))
