# 7장 Step 3 (3~6번): Getis-Ord Gi* 핫스팟 분석
# 1_Morans_I.py를 실행한 같은 Python Console에서 이어서 실행한다.
# (앞에서 만든 gdf, w, y를 그대로 사용한다.)
# '실행파일주소'를 자신의 파일이 있는 폴더 경로로 바꾼 뒤 실행한다.

# Gi* 통계량 계산 (seed는 실행할 때마다 같은 결과가 나오도록 고정한다)
gi_star = G_Local(y, w, transform="B", star=True,
                  permutations=999, n_jobs=1, seed=12345)

# 결과값을 컬럼에 추가
gdf['G'] = gi_star.Gs
gdf['GI_Z'] = gi_star.Zs
gdf['GI_P'] = gi_star.p_sim.astype(float).round(3)  # 0.05와 정확히 비교하기 위해 소수점 3자리로 맞춘다


# Hotspot, Coldspot, 유의하지 않은 지역으로 분류
def classify_hotspot(row):
    if row['GI_P'] <= 0.05:
        if row['GI_Z'] > 0:
            return 'Hotspot'
        elif row['GI_Z'] < 0:
            return 'Coldspot'
    return 'Not Significant'


gdf['Gi_Bin'] = gdf.apply(classify_hotspot, axis=1)

# 저장하고 QGIS에 불러오기
out_path = r"실행파일주소\Chicago_crime_Hotspot_pyqgis.shp"
gdf.to_file(out_path, driver="ESRI Shapefile")
iface.addVectorLayer(out_path, "Chicago_crime_Hotspot_pyqgis", "ogr")
