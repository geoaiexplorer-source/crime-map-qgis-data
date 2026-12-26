# 12장 Step 2: 공간오차모델(SEM)
# QGIS에서 '중구_변수' 레이어를 선택한 뒤 Python Console 편집기에서 실행한다.

import numpy as np
from shapely import wkb
from libpysal.weights import Queen
from spreg import ML_Error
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

y = np.array([f[y_field] for f in features], dtype=float).reshape(-1, 1)
X = np.array([[f[n] for n in x_fields] for f in features], dtype=float)

# 같은 객체 순서로 Queen 공간가중행렬 생성과 행 표준화
geoms = [wkb.loads(bytes(f.geometry().asWkb())) for f in features]
w = Queen.from_iterable(geoms)
w.transform = "r"

# SEM 추정
sem = ML_Error(y, X, w=w, name_y=y_field, name_x=x_fields)

# 원시 잔차에서 공간오차 성분을 뺀 필터링 잔차 계산
resid = sem.u.flatten()
if len(resid) != len(features):
    raise ValueError("객체 수와 잔차 수가 다릅니다.")
lam = float(np.asarray(sem.lam).item())
fresid = resid - lam * (w.sparse @ resid)

results = {
    "sem_pred": sem.predy.flatten(),
    "sem_resid": resid,
    "sem_stdres": resid / resid.std(ddof=1),
    "sem_fresid": fresid,
    "sem_fstd": fresid / fresid.std(ddof=1),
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
print("SEM 분석 결과")
print("=" * 52)
print(f"{'Variable':<16}{'Coef.':>12}{'z':>10}{'p':>10}")
names = ["Constant"] + x_fields + ["Lambda"]
for n, b, (z, p) in zip(names, sem.betas.flatten(), sem.z_stat):
    print(f"{n:<16}{b:>12.4f}{z:>10.3f}{p:>10.4f}")
print("-" * 52)
print(f"N              : {sem.n}")
print(f"Pseudo R²      : {sem.pr2:.4f}")
print(f"Log-Likelihood : {float(sem.logll):.2f}")
print(f"AIC            : {float(sem.aic):.2f}")
print(f"BIC            : {float(sem.schwarz):.2f}")
print("저장 완료: " + ", ".join(results))
