# 12장 Step 3: 지리가중회귀(GWR)
# QGIS에서 '중구_변수' 레이어를 선택한 뒤 Python Console 편집기에서 실행한다.

import numpy as np
from mgwr.sel_bw import Sel_BW
from mgwr.gwr import GWR
from qgis.core import NULL, QgsField, edit
from qgis.PyQt.QtCore import QVariant

y_field = "z_Crime"
x_fields = [
    "z_Pop", "z_Bell", "z_CCTV", "z_Busstop",
    "z_Commercial", "z_Conveni", "z_Lodging"
]
labels = ["Intercept", "Population", "Safety Bell", "CCTV",
          "Bus Stop", "Commercial", "Convenience", "Lodging"]
suffixes = ["int", "pop", "bell", "cctv", "bus", "comm", "conv", "lodg"]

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

y = np.array([f[y_field] for f in features], dtype=float).reshape(-1, 1)
X = np.array([[f[n] for n in x_fields] for f in features], dtype=float)

# 격자 중심점 좌표
points = [f.geometry().centroid().asPoint() for f in features]
coords = np.array([[p.x(), p.y()] for p in points])

# 최적 대역폭 탐색
print("GWR 최적 대역폭을 탐색하고 있습니다...")
selector = Sel_BW(coords, y, X, kernel="gaussian", fixed=False, n_jobs=1)
bw = selector.search(criterion="AICc", bw_min=100)

# GWR 추정
print("GWR 모형을 추정하고 있습니다...")
gwr = GWR(coords, y, X, bw, kernel="gaussian", fixed=False, n_jobs=1).fit()
n = len(features)
local_r2 = gwr.localR2.flatten()

results = {
    "g_pred": gwr.predy.flatten(),
    "g_resid": gwr.resid_response.flatten(),
    "g_stdres": gwr.std_res.flatten(),
    "g_localr2": local_r2,
}
for j, s in enumerate(suffixes):
    results[f"g_b_{s}"] = gwr.params[:, j]
    results[f"g_t_{s}"] = gwr.tvalues[:, j]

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
print("=" * 78)
print("GWR 분석 결과")
print("=" * 78)
print(f"N           : {n}")
print("Kernel      : Gaussian (adaptive)")
print(f"Bandwidth   : {int(bw)}개 이웃")
print(f"R²          : {gwr.R2:.4f}")
print(f"Adjusted R² : {gwr.adj_R2:.4f}")
print(f"AIC         : {gwr.aic:.2f}")
print(f"AICc        : {gwr.aicc:.2f}")
print(f"BIC         : {gwr.bic:.2f}")
print("-" * 78)
print(f"{'국지계수':<14}{'Min':>9}{'Median':>9}{'Max':>9}{'Mean':>9}{'Std':>9}   |t|>=1.96")
for j, label in enumerate(labels):
    b = gwr.params[:, j]
    count = int((np.abs(gwr.tvalues[:, j]) >= 1.96).sum())
    print(f"{label:<16}{b.min():>9.4f}{np.median(b):>9.4f}{b.max():>9.4f}"
          f"{b.mean():>9.4f}{b.std(ddof=1):>9.4f}   {count}/{n} ({count / n:.1%})")
print("※ |t|>=1.96은 다중검정을 보정하지 않은 참고값이다.")

print("-" * 78)
q1, q2, q3 = np.percentile(local_r2, [25, 50, 75])
print(f"Local R²    : Min {local_r2.min():.4f}, Q1 {q1:.4f}, Median {q2:.4f}, "
      f"Q3 {q3:.4f}, Max {local_r2.max():.4f}, Mean {local_r2.mean():.4f}")
print("저장 완료: g_pred, g_resid, g_stdres, g_localr2, g_b_*, g_t_*")
