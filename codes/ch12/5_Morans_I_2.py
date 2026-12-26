# 12장 Step 2: OLS·SLM·SEM 잔차의 Moran's I 비교
# 1_OLS.py, 3_SLM.py, 4_SEM.py를 먼저 실행해 잔차 필드를 만들어 둔다.
# QGIS에서 '중구_변수' 레이어를 선택한 뒤 Python Console 편집기에서 실행한다.

import numpy as np
from shapely import wkb
from libpysal.weights import Queen
from esda.moran import Moran
from qgis.core import NULL

resid_fields = {"OLS": "ols_stdres", "SLM": "slm_stdres", "SEM": "sem_fstd"}

# 활성 레이어와 객체 불러오기
layer = iface.activeLayer()
if layer is None:
    raise RuntimeError("'중구_변수' 레이어를 선택한 뒤 실행하십시오.")

missing = [n for n in resid_fields.values() if layer.fields().indexOf(n) < 0]
if missing:
    raise RuntimeError(f"레이어에 없는 필드: {missing}")

features = list(layer.getFeatures())
if not features:
    raise RuntimeError("레이어에 객체가 없습니다.")

if any(f[n] is None or f[n] == NULL for f in features for n in resid_fields.values()):
    raise RuntimeError("잔차에 결측치(NULL)가 있습니다.")

# 같은 객체 순서로 Queen 공간가중행렬 생성과 행 표준화
geoms = [wkb.loads(bytes(f.geometry().asWkb())) for f in features]
w = Queen.from_iterable(geoms)
w.transform = "r"

print("=" * 64)
print("OLS·SLM·SEM 잔차 공간자기상관 재검정")
print("=" * 64)
print(f"{'Model':<8}{'Residual field':<18}{'Moran I':>10}{'Z-score':>12}{'P-value':>12}")
print("-" * 64)

np.random.seed(42)
for model, field in resid_fields.items():
    values = np.array([f[field] for f in features], dtype=float)
    mi = Moran(values, w, permutations=999)
    print(f"{model:<8}{field:<18}{mi.I:>10.4f}{mi.z_sim:>12.4f}{mi.p_sim:>12.4f}")
    if mi.p_sim < 0.05:
        print("   → 유의한 공간자기상관이 탐지됨")
    else:
        print("   → 유의한 공간자기상관이 탐지되지 않음")

print("-" * 64)
print(f"Islands: {w.islands}")
print("공간가중행렬: Queen, 행 표준화 / 순열검정: 999회, seed=42")
