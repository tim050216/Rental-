# TTC 시간표(.env의 TTC_FINAL)로 정류장마다 버스가 평균 몇 분 간격으로 오는지 계산해
# ttc_frequency.csv로 저장합니다. 시간표 파일이 바뀌었을 때만 다시 실행하면 됩니다.
#   python make_ttc_frequency.py
import os

import pandas as pd
from dotenv import load_dotenv

load_dotenv()
TTC_FINAL = os.getenv("TTC_FINAL")
if not TTC_FINAL:
    raise ValueError(".env 파일에 TTC_FINAL 경로를 설정해 주세요.")

WEEKDAY, SATURDAY, SUNDAY = 1, 2, 3
# 이름: (운행일, 시간대, 전체 길이(분))
PERIODS = {
    "rush": ([WEEKDAY], [7, 8], 2 * 60),
    "day": ([WEEKDAY], range(9, 16), 7 * 60),
    "evening": ([WEEKDAY], range(19, 24), 5 * 60),
    "weekend": ([SATURDAY, SUNDAY], range(9, 19), 2 * 10 * 60),
}

times = pd.read_csv(
    TTC_FINAL,
    usecols=["trip_id", "arrival_time", "stop_id", "stop_sequence", "pickup_type",
             "route_id", "trip_headsign", "service_id", "stop_name", "parent_station"],
    dtype={"arrival_time": "category", "trip_headsign": "category", "stop_name": "category"},
)

# 종점에 도착하는 버스와 승차할 수 없는 버스는 뺍니다.
last_stop = times.groupby("trip_id")["stop_sequence"].transform("max")
times = times[(times["stop_sequence"] < last_stop) & (times["pickup_type"] == 0)]
times["hour"] = times["arrival_time"].map(lambda text: int(text.split(":")[0])).astype(int)

# "East - 39A Finch East towards Neilson" -> 방향 "East", 노선 "39 Finch East"
signs = pd.DataFrame({"sign": times["trip_headsign"].cat.categories})
parts = signs["sign"].str.extract(r"(?i)^(?:(east|west|north|south) - )?(.*?)(?: short turn.*| replacement bus.*| towards.*)?$")
signs["direction"] = parts[0].fillna("").str.capitalize()
signs["route"] = parts[1].str.replace(r"^(\d+)[A-Z] ", r"\1 ", regex=True).str.strip()
signs = signs.set_index("sign")
times["direction"] = times["trip_headsign"].map(signs["direction"]).astype(str)
times["route"] = times["trip_headsign"].map(signs["route"]).astype(str)
# 같은 노선인데 표기가 조금 다르면 가장 많이 쓰인 이름으로 통일합니다.
trips = times.drop_duplicates("trip_id")
times["route"] = times["route_id"].map(trips.groupby("route_id")["route"].agg(lambda names: names.mode()[0]))

# 지하철 · LRT는 승강장 대신 역 하나로 묶고, 방향에는 종착역을 적습니다.
is_line = times["route"].str.startswith("Line ")
platforms = times[is_line].drop_duplicates("stop_id").set_index("stop_id")
station_names = platforms["stop_name"].astype(str).str.split(" Station").str[0]
# 원본에 역 연결이 빠진 승강장은 이름이 같은 역에 연결합니다.
same_name = platforms["parent_station"].groupby(station_names).first()
stations = platforms["parent_station"].fillna(station_names.map(same_name)).fillna(platforms.index.to_series())
times.loc[is_line, "stop_id"] = times.loc[is_line, "stop_id"].map(stations).astype(int)
times.loc[is_line, "direction"] = (
    times.loc[is_line, "trip_headsign"].astype(str).str.split(" towards ").str[-1].str.removesuffix(" Station")
)

keys = ["stop_id", "route_id", "route", "direction"]
result = times[keys].drop_duplicates().set_index(keys)
for name, (services, hours, minutes) in PERIODS.items():
    rows = times[times["service_id"].isin(services) & times["hour"].isin(hours)]
    result[name] = (minutes / rows.groupby(keys)["trip_id"].nunique()).round()

result = result.reset_index().sort_values(["stop_id", "route_id", "direction"]).drop(columns="route_id")
FOLDER = os.path.dirname(os.path.abspath(__file__))
result.to_csv(os.path.join(FOLDER, "ttc_frequency.csv"), index=False, float_format="%.0f")
print(f"정류장 {result['stop_id'].nunique()}곳, {len(result)}줄을 저장했습니다.")
