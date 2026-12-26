# 7장 Step 2 (13~19번): Global Moran's I와 Moran Scatter Plot
# 먼저 Step 2의 1~5번에서 'Chicago_crime_num.shp'를 만들어 둔다.
# '실행파일주소'를 자신의 파일이 있는 폴더 경로로 바꾼 뒤 실행한다.

import geopandas as gpd
from libpysal.weights import Queen
from esda.moran import Moran
from esda.getisord import G_Local
import numpy as np

# 트랙별 범죄 건수 데이터 불러오기
shp_path = r"실행파일주소\Chicago_crime_num.shp"
gdf = gpd.read_file(shp_path)

# 필요한 컬럼만 남기고 결측값 제거
gdf = gdf[['geometry', 'Crime_num']].copy()
gdf = gdf.dropna(subset=['Crime_num'])

# Queen 공간가중행렬 생성과 행 표준화
w = Queen.from_dataframe(gdf)
w.transform = "r"

# 범죄 건수를 NumPy 배열로 추출
y = gdf['Crime_num'].values

# Global Moran's I 계산
moran = Moran(y, w)
print("Global Moran's I :", moran.I)
print("Expected I :", moran.EI)
print("Z-score :", moran.z_norm)
print("P-value :", moran.p_norm)

# Moran Scatter Plot
import matplotlib.pyplot as plt

lag = w.sparse @ y
slope, intercept = np.polyfit(y, lag, 1)

plt.figure(figsize=(6, 6))
plt.scatter(y, lag)
plt.plot(y, slope*y + intercept, color="red",
         label=f"Slope = {slope:.3f}")
plt.axhline(lag.mean(), linestyle="--")
plt.axvline(y.mean(), linestyle="--")
plt.xlabel("Crime_num")
plt.ylabel("Spatial Lag")
plt.title("Global Moran's I Scatter Plot")
plt.legend()
plt.show()
