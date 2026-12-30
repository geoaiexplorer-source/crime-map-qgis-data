# 실습 코드

『지도(Map)는 범죄를 알고 있다』 7장, 11장, 12장 실습에서 쓰는 Python 코드입니다.
실습 데이터는 [Releases](https://github.com/geoaiexplorer-source/crime-map-qgis-data/releases)에서 장별 zip 파일로 내려받습니다.

## 실행 방법

1. QGIS에서 [Plugins] > [Python Console]을 열고 [Show Editor] 버튼을 누릅니다.
2. [Open Script]로 `.py` 파일을 열고 [Run Script]를 누릅니다.
3. 파일 이름 앞의 번호 순서대로 실행합니다.

필요한 라이브러리는 OSGeo4W Shell에서 한 번만 설치합니다.

```
python -m pip install libpysal esda geopandas matplotlib
python -m pip install statsmodels spreg mgwr
```

첫 줄은 7장과 12장, 둘째 줄은 12장에 필요합니다. 11장은 따로 설치할 것이 없습니다.

## 7장: 핫스팟과 공간 군집 분석 (`ch07`)

| 파일 | 내용 |
|---|---|
| `1_Morans_I.py` | Global Moran's I와 Moran Scatter Plot |
| `2_Getis_Ord_Gi.py` | Getis-Ord Gi* 핫스팟 분석 |

- 책의 Step 2에서 `Chicago_crime_num.shp`를 먼저 만듭니다.
- 코드의 `실행파일주소`를 자신의 폴더 경로로 바꿉니다.
- `2_Getis_Ord_Gi.py`는 `1_Morans_I.py`를 실행한 같은 콘솔에서 이어서 실행합니다.
- 결과: Moran's I 0.4196, Hotspot 126개, Coldspot 116개, Not Significant 549개

## 11장: 가중치를 바꾸는 자동화 (`ch11`)

| 파일 | 내용 |
|---|---|
| `ch11_weights_short.py` | 11장 실습을 마친 뒤, 지수를 계산한 격자 레이어를 선택하고 실행합니다. 가중치마다 지도를 하나씩 만듭니다. |
| `ch11_weights_full.py` | Lab11 자료로 처음부터 끝까지 계산하고 지도를 PNG로 저장합니다. 맨 위의 `folder`를 자신의 폴더로 바꿉니다. |

- `ch11_weights_full.py`의 토지피복 점수는 공업지역 0.3, 공공시설지역 0.5입니다.

## 12장: 공간회귀 참고 코드 (`ch12`)

책의 프롬프트에 있는 조건대로 작성한 참고 코드입니다. 생성형 AI의 답변은 달라질 수 있으므로, 받은 코드가 실행되지 않거나 결과가 책과 다를 때 비교해 보세요.

| 파일 | 내용 | 책과 비교할 값 |
|---|---|---|
| `1_OLS.py` | OLS | R² 0.2446, AIC 1842.64 |
| `2_Morans_I.py` | OLS 잔차의 Moran's I | I 0.0582, p 0.001 |
| `3_SLM.py` | 공간시차모델 | ρ 0.2029, AIC 1825.69 |
| `4_SEM.py` | 공간오차모델 | λ 0.1897, AIC 1830.06 |
| `5_Morans_I_2.py` | 세 모델의 잔차 비교 | I 0.0582, -0.0125, -0.0023 |
| `6_GWR.py` | GWR | 대역폭 101, AICc 1761.96 |
| `7_MGWR.py` | MGWR | 대역폭 101~1,109, AICc 1756.34 |

- `중구_변수.gpkg`를 불러와 레이어를 선택한 뒤 실행합니다.
- 결과는 이 레이어에 새 필드로 저장됩니다. 원본을 남기려면 파일을 복사해 두고 실행하세요.
- `2_Morans_I.py`는 난수 시드를 정하지 않아 Z-score가 실행할 때마다 조금 다릅니다.
- `6_GWR.py`와 `7_MGWR.py`는 몇 분 걸릴 수 있습니다. 그동안 QGIS가 멈춘 것처럼 보일 수 있습니다.
- `7_MGWR.py`를 실행하면 모든 변수가 0인 격자(관측값이 없는 격자)에서는 t값(`m_t_*`)이 비어 있습니다. `mgwr`가 변수값으로 나누는 계산을 하기 때문이며, 회귀계수(`m_b_*`)에는 영향이 없습니다.
