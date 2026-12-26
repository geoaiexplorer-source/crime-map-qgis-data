# 12장 Step 1: OLS 표준화 잔차의 Global Moran's I
# 1_OLS.py를 먼저 실행해 ols_stdres 필드를 만들어 둔다.
# QGIS에서 '중구_변수' 레이어를 선택한 뒤 Python Console 편집기에서 실행한다.

import numpy as np
from shapely import wkb
from libpysal.weights import Queen
from esda.moran import Moran

# 활성 레이어와 객체 불러오기
layer = iface.activeLayer()
if layer is None:
    raise RuntimeError("'중구_변수' 레이어를 선택한 뒤 실행하십시오.")

missing = [n for n in ["ols_stdres"] if layer.fields().indexOf(n) < 0]
if missing:
    raise RuntimeError(f"레이어에 없는 필드: {missing}")

features = list(layer.getFeatures())
if not features:
    raise RuntimeError("레이어에 객체가 없습니다.")

resid = np.array([f["ols_stdres"] for f in features], dtype=float)

# 같은 객체 순서로 Queen 공간가중행렬 생성과 행 표준화
geoms = [wkb.loads(bytes(f.geometry().asWkb())) for f in features]
w = Queen.from_iterable(geoms)
w.transform = "r"

# 순열검정 999회 (시드를 정하지 않아 Z-score는 실행할 때마다 조금 달라진다)
mi = Moran(resid, w, permutations=999)

print("=" * 40)
print("OLS 표준화 잔차 Moran's I")
print("=" * 40)
print(f"Moran's I  : {mi.I:.4f}")
print(f"Expected I : {mi.EI:.4f}")
print(f"Z-score    : {mi.z_sim:.4f}")
print(f"P-value    : {mi.p_sim:.4f}")
print(f"Islands    : {w.islands}")
