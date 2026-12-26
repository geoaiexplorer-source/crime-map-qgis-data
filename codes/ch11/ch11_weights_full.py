# -*- coding: utf-8 -*-
# 11장 자동화: 가중치를 바꿔 가며 범죄 취약 환경 지수 지도를 한 번에 만든다.
# 원본 자료는 고치지 않고, 결과는 모두 'automation_result' 폴더에 새로 저장한다.

# ───────── 여기만 바꾸면 된다 ─────────
folder = r"C:\QGIS_Data\Lab11"                     # Lab11 자료가 있는 폴더

scores = {110: 0.4,                      # 주거지역
          120: 0.3,                      # 공업지역
          130: 1.0,                      # 상업지역
          140: 0.9,                      # 문화·체육·휴양지역
          150: 0.8,                      # 교통지역
          160: 0.5}                      # 공공시설지역

weights = [0.2, 0.4, 0.6, 0.8]           # 불쾌지수의 가중치 (토지피복은 1에서 뺀 값)
base = 0.4                               # 비교의 기준이 되는 가중치 (책의 실습값)
# ─────────────────────────────────────

import os
import numpy as np
import processing
from qgis.core import *
from qgis.PyQt.QtGui import QFont

out = os.path.join(folder, "automation_result")
os.makedirs(out, exist_ok=True)
src = lambda name: os.path.join(folder, name)
for name in ["서울시_8월기온.tif", "서울시_8월습도.tif", "서울시_토지피복.tif", "서울시_100M.shp"]:
    if not os.path.exists(src(name)):
        raise FileNotFoundError(f"파일이 없습니다. folder를 확인하세요: {src(name)}")

# 1. 불쾌지수 래스터 (Step 1의 16~18번)
di = processing.run("gdal:rastercalculator", {
    "INPUT_A": src("서울시_8월기온.tif"), "BAND_A": 1,
    "INPUT_B": src("서울시_8월습도.tif"), "BAND_B": 1,
    "FORMULA": "0.81*A+0.01*B*(0.99*A-14.3)+46.3",
    "RTYPE": 5, "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]

# 2. 토지피복 코드를 점수로 재분류 (Step 3의 5~8번)
table = [v for code, s in scores.items() for v in (code, code, s)]
lc = processing.run("native:reclassifybytable", {
    "INPUT_RASTER": src("서울시_토지피복.tif"), "RASTER_BAND": 1, "TABLE": table,
    "RANGE_BOUNDARIES": 2, "NODATA_FOR_MISSING": True, "DATA_TYPE": 5,
    "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]

# 3. 100m 격자마다 평균 (Step 2의 3~5번, Step 3의 10번)
grid = src("서울시_100M.shp")
for raster, prefix in [(di, "DI_"), (lc, "LC_")]:
    grid = processing.run("native:zonalstatisticsfb", {
        "INPUT": grid, "INPUT_RASTER": raster, "RASTER_BAND": 1,
        "COLUMN_PREFIX": prefix, "STATISTICS": [0, 1, 2],
        "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]

# 4. 표준화하고, 가중치마다 지수 열을 하나씩 만든다 (Step 2의 6번, Step 3의 13번)
name_of = lambda w: f"risk_{round(w * 100):02d}"
formulas = {"Discm_scor": '("DI_mean"-minimum("DI_mean"))/(maximum("DI_mean")-minimum("DI_mean"))'}
for w in weights:
    formulas[name_of(w)] = f'"Discm_scor"*{w} + "LC_mean"*{round(1 - w, 4)}'
for field, formula in formulas.items():
    grid = processing.run("native:fieldcalculator", {
        "INPUT": grid, "FIELD_NAME": field, "FIELD_TYPE": 0, "FORMULA": formula,
        "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
gpkg = os.path.join(out, "risk_by_weight.gpkg")
project = QgsProject.instance()
for old in [l.id() for l in project.mapLayers().values() if l.source().startswith(gpkg)]:
    project.removeMapLayer(old)          # 다시 실행할 때 앞서 만든 레이어를 정리한다
processing.run("native:savefeatures", {"INPUT": grid, "OUTPUT": gpkg})

# 5. 가중치마다 지도를 만들고 PNG로 저장한다
def save_map(layer, title, png):
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()          # A4 가로
    def put(item, x, y, w, h):
        layout.addLayoutItem(item)
        item.attemptMove(QgsLayoutPoint(x, y))
        item.attemptResize(QgsLayoutSize(w, h))
    m = QgsLayoutItemMap(layout)
    put(m, 10, 22, 215, 180)
    m.setLayers([layer])
    m.setCrs(layer.crs())
    m.zoomToExtent(layer.extent())
    text = QgsLayoutItemLabel(layout)
    text.setText(title)
    form = QgsTextFormat()
    form.setFont(QFont("Malgun Gothic"))
    form.setSize(16)
    text.setTextFormat(form)
    put(text, 10, 8, 270, 12)
    legend = QgsLayoutItemLegend(layout)
    legend.setAutoUpdateModel(False)
    legend.model().rootGroup().clear()
    legend.model().rootGroup().addLayer(layer)
    put(legend, 228, 90, 60, 60)
    bar = QgsLayoutItemScaleBar(layout)
    bar.setLinkedMap(m)
    bar.setStyle("Single Box")
    bar.setUnits(QgsUnitTypes.DistanceKilometers)
    bar.setUnitLabel("km")
    bar.setUnitsPerSegment(4)
    bar.setNumberOfSegments(2)
    bar.setNumberOfSegmentsLeft(0)
    put(bar, 226, 180, 55, 15)
    options = QgsLayoutExporter.ImageExportSettings()
    options.dpi = 200
    QgsLayoutExporter(layout).exportToImage(png, options)

for w in weights:
    title = f"불쾌지수 {w:.1f}, 토지피복 {1 - w:.1f}"
    layer = QgsVectorLayer(gpkg, title, "ogr")
    layer.setSubsetString(f'"{name_of(w)}" IS NOT NULL')   # 자료가 없는 격자는 뺀다
    symbol = QgsFillSymbol.createSimple({"outline_style": "no"})
    style = QgsGraduatedSymbolRenderer(name_of(w))
    style.setSourceSymbol(symbol)
    style.setClassificationMethod(QgsClassificationQuantile())
    style.updateClasses(layer, 4)
    style.updateColorRamp(QgsStyle.defaultStyle().colorRamp("Reds"))
    layer.setRenderer(style)
    project.addMapLayer(layer)
    save_map(layer, "범죄 취약 환경 지수: " + title, os.path.join(out, name_of(w) + ".png"))

# 6. 검증: 가중치를 바꿔도 상위 25%에 남는 격자는 얼마나 되는가
ready = QgsVectorLayer(gpkg, "check", "ogr")
rows = list(ready.getFeatures(f'"{name_of(weights[0])}" IS NOT NULL'))
column = lambda f: np.array([r[f] for r in rows], dtype=float)
top = lambda v: v >= np.quantile(v, 0.75)
b = column("Discm_scor") * base + column("LC_mean") * (1 - base)
print(f"전체 격자 {ready.featureCount():,}개, 지수가 계산된 격자 {len(rows):,}개")
print("불쾌지수  토지피복   최솟값   최댓값   상위 25%가 기준과 겹치는 비율")
for w in weights:
    v = column(name_of(w))
    same = (top(v) & top(b)).sum() / top(b).sum() * 100
    print(f"  {w:.1f}       {1 - w:.1f}      {v.min():.3f}    {v.max():.3f}    {same:.1f}%")
print("저장한 곳:", out)
