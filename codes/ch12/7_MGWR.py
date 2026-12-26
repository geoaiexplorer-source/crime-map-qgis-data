# 12장 Step 3: 다중척도 지리가중회귀(MGWR)
# 컴퓨터에 따라 몇 분 이상 걸릴 수 있다. 실행하는 동안 QGIS가 멈춘 것처럼 보여도 기다린다.
# QGIS에서 '중구_변수' 레이어를 선택한 뒤 Python Console 편집기에서 실행한다.

import numpy as np
from mgwr.sel_bw import Sel_BW
from mgwr.gwr import MGWR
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
if np.isnan(coords).any():
    raise RuntimeError("격자 중심점 좌표에 NaN이 있습니다.")

# 변수별 최적 대역폭 탐색
print("MGWR 변수별 대역폭을 탐색하고 있습니다...")
selector = Sel_BW(coords, y, X, multi=True, kernel="gaussian", fixed=False, n_jobs=1)
bws = selector.search(criterion="AICc", multi_bw_min=[100],
                      tol_multi=0.0001, max_iter_multi=50)

# MGWR 추정
print("MGWR 모형을 추정하고 있습니다...")
mgwr = MGWR(coords, y, X, selector, kernel="gaussian", fixed=False, n_jobs=1).fit()
n = len(features)

# 예측값과 잔차 계산
pred = (np.column_stack([np.ones(n), X]) * mgwr.params).sum(axis=1)
resid = y.flatten() - pred
if resid.std(ddof=1) == 0:
    raise RuntimeError("잔차의 표준편차가 0입니다.")

results = {
    "m_pred": pred,
    "m_resid": resid,
    "m_stdres": resid / resid.std(ddof=1),
}
for j, s in enumerate(suffixes):
    results[f"m_b_{s}"] = mgwr.params[:, j]
    results[f"m_t_{s}"] = mgwr.tvalues[:, j]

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
print("MGWR 분석 결과 (Gaussian, adaptive)")
print("=" * 78)
print(f"N           : {n}")
print(f"R²          : {mgwr.R2:.4f}")
print(f"Adjusted R² : {mgwr.adj_R2:.4f}")
print(f"AIC         : {mgwr.aic:.2f}")
print(f"AICc        : {mgwr.aicc:.2f}")
print(f"BIC         : {mgwr.bic:.2f}")
print(f"Sigma²      : {float(mgwr.sigma2):.4f}")
print(f"Total ENP   : {float(mgwr.ENP):.4f}")
print("-" * 78)
print(f"{'Variable':<16}{'Bandwidth':>10}{'Ratio':>9}{'ENP_j':>10}   Scale")
for label, b, enp in zip(labels, bws, mgwr.ENP_j):
    ratio = b / n
    scale = ("Nearly global" if ratio >= 0.9 else
             "Broad regional" if ratio >= 0.5 else "Local")
    print(f"{label:<16}{int(b):>10}{ratio:>9.1%}{enp:>10.4f}   {scale}")
print("※ Scale은 표본 수 대비 대역폭에 따른 설명용 분류이다.")
print("-" * 78)
print(f"{'국지계수':<14}{'Min':>9}{'Median':>9}{'Max':>9}{'Mean':>9}{'Std':>9}   |t|>=1.96")
for j, label in enumerate(labels):
    b = mgwr.params[:, j]
    count = int((np.abs(mgwr.tvalues[:, j]) >= 1.96).sum())
    print(f"{label:<16}{b.min():>9.4f}{np.median(b):>9.4f}{b.max():>9.4f}"
          f"{b.mean():>9.4f}{b.std(ddof=1):>9.4f}   {count}/{n} ({count / n:.1%})")
print("※ |t|>=1.96은 다중검정을 보정하지 않은 참고값이다.")

print("-" * 78)
for label, v in (("예측값", pred), ("잔차", resid)):
    print(f"{label}: Min {v.min():.4f}, Median {np.median(v):.4f}, Max {v.max():.4f}, "
          f"Mean {v.mean():.4f}, Std {v.std(ddof=1):.4f}")
print("저장 완료: m_pred, m_resid, m_stdres, m_b_*, m_t_*")
