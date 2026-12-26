# -*- coding: utf-8 -*-
# 11장 자동화 Note의 코드: 11.4절 실습을 마친 뒤, 지수를 계산한 격자 레이어를 선택하고 실행한다.
import numpy as np
from qgis.core import *

layer = iface.activeLayer()              # 지수를 계산한 격자 레이어
weights = [0.2, 0.4, 0.6, 0.8]           # 불쾌지수의 가중치

# 1. 가중치마다 지도를 하나씩 만든다
for w in weights:
    formula = f'"Discm_scor"*{w} + "LC_mean"*{1 - w:.1f}'
    copy = layer.clone()
    copy.setName(f"불쾌지수 {w:.1f}, 토지피복 {1 - w:.1f}")
    style = QgsGraduatedSymbolRenderer(formula)
    style.setSourceSymbol(QgsFillSymbol.createSimple({"outline_style": "no"}))
    style.setClassificationMethod(QgsClassificationQuantile())
    style.updateClasses(copy, 4)
    style.updateColorRamp(QgsStyle.defaultStyle().colorRamp("Reds"))
    copy.setRenderer(style)
    QgsProject.instance().addMapLayer(copy)

# 2. 결과를 검증한다
rows = [(f["Discm_scor"], f["LC_mean"], f["Crime_risk"])
        for f in layer.getFeatures('"Crime_risk" IS NOT NULL')]
d, c, risk = np.array(rows, dtype=float).T
print("격자 수:", len(rows))
print("실습 결과와의 최대 차이:", abs(d*0.4 + c*0.6 - risk).max())
top = risk >= np.quantile(risk, 0.75)
for w in weights:
    v = d*w + c*(1 - w)
    same = top & (v >= np.quantile(v, 0.75))
    print(f"{w:.1f}: 상위 25%가 겹치는 비율 {same.sum()/top.sum():.1%}")
