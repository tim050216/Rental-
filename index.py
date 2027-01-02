from contextlib import closing
from functools import lru_cache
from flask import Flask, abort, render_template, jsonify, request, redirect, url_for
import json
import re
import requests
from geopy.exc import GeopyError
from geopy.geocoders import Nominatim
import os
from werkzeug.utils import secure_filename
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
import sqlite3
import osmnx as ox
import networkx as nx
from shapely.geometry import Point
from shapely.ops import nearest_points



# index.py와 같은 폴더의 .env를 읽어서 os.getenv()로 쓸 수 있게 함
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))




app = Flask(__name__)

# 지도 서버가 응답하지 않을 때 페이지가 몇 분씩 멈추지 않도록 10초까지만 기다립니다.
ox.settings.requests_timeout = 10
# 요청 문구를 기본값(180)으로 유지해야 cache 폴더에 저장된 데이터를 다시 쓸 수 있습니다.
ox.settings.overpass_settings = '[out:json][timeout:180]{maxsize}'
ox.settings.overpass_rate_limit = False

database_db = os.getenv("SUPABASE_DB_URL")


def get_db():
  # Supabase(PostgreSQL) 연결
  if not database_db:
    raise RuntimeError(".env에서 SUPABASE_DB_URL을 찾을 수 없습니다.")
  return psycopg2.connect(database_db, connect_timeout=10)


def init_db():
  conn = get_db()
  try:
    cursor = conn.cursor()

    cursor.execute("""
      CREATE TABLE IF NOT EXISTS rent_list (
        id SERIAL PRIMARY KEY,
        address TEXT,
        payment INTEGER,
        type_room TEXT,
        utility TEXT,
        depositcheck TEXT,
        depositfees INTEGER,
        introduction TEXT,
        avaliable_date TEXT,
        gender TEXT,
        contact TEXT,
        phone_number TEXT,
        in_person_viewing TEXT,
        photos TEXT,
        latitude DOUBLE PRECISION,
        longitude DOUBLE PRECISION,
        status TEXT DEFAULT 'pending'
      )
    """)

    cursor.execute("""
      CREATE TABLE IF NOT EXISTS report_api (
        id SERIAL PRIMARY KEY,
        report_type TEXT,
        report_reason TEXT,
        incident_date TEXT
      )
    """)

    # 예전에 만든 테이블에 없는 컬럼이 있으면 추가 (PostgreSQL은 IF NOT EXISTS 지원)
    cursor.execute("ALTER TABLE rent_list ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'pending'")
    cursor.execute("UPDATE rent_list SET status = 'pending' WHERE status IS NULL")
    cursor.execute("ALTER TABLE rent_list ADD COLUMN IF NOT EXISTS phone_number TEXT")
    cursor.execute("ALTER TABLE rent_list ADD COLUMN IF NOT EXISTS in_person_viewing TEXT")

    conn.commit()
  finally:
    conn.close()


@app.route('/')
def index():
  return render_template('Koreanplatform.html')

picture_folders = "static/uploads"

if not os.path.exists(picture_folders):
  os.makedirs(picture_folders)

try:
  init_db()
except Exception as e:
  # DB에 접속 못 해도 서버는 뜨도록 하고, 원인만 출력
  print(f"init_db 실패: {e}")

@app.route('/data-api' , methods = ["POST"])

# when we get the information from the HTML 
def get_data():
  
  try:
    images_list = []
    # this is to avoid error 
    lat = 0 
    lon = 0
    monthly_fee = 0
    depositfee = 0 


    if request.method == "POST":
      addr = request.form.get('address')
      monthly_fee = int(request.form.get('monthly_rent'))
      room_type = request.form.get('room_type')
      utility_fee = request.form.get("utility_included")
      depositcheck = request.form.get('checkdeposit')
      depositfee = int(request.form.get('deposit'))
      introduction = request.form.get("Introduction")
      avaliable_date = request.form.get("avaliable_date")
      genders = request.form.get("gender")
      contact = request.form.get('contact')
      in_person_viewing = request.form.get('in_person_viewing')
      images = request.files.getlist("room_photos") 
   
    geolocator = Nominatim(user_agent = "project_for_Canada")

    try:
      location = geolocator.geocode(addr, timeout = 10)

      if location:
        lat = location.latitude
        lon = location.longitude

        print(f"위도 : {lat}")
        print(f"경도 : {lon}")
      
      else:
        print("위도와 경도를 찾을 수 없습니다")
        lat = 0
        lon = 0

    except Exception as e:
      print(f"geocode : {e}")
      lat = 0 
      lon = 0


    for image in images:
      if image.filename:  
        filename = secure_filename(image.filename)
        images_list.append(filename)
        save_path = os.path.join(picture_folders,filename)
        image.save(save_path)
        print(f"{filename}이 저장되었습니다")
    

    print(images)
    print('address:' +  addr)

    application_List = {
      "address" : addr,
      "payment" : monthly_fee,
      "TypeRoom" : room_type,
      "Utility" : utility_fee,
      "depositcheck" : depositcheck,
      "depositfees" : depositfee,
      'introduction' : introduction,
      'avaliable_date' : avaliable_date,
      'gender' : genders,
      'contact' : contact,
      'in_person_viewing' : in_person_viewing,
      'photos' : images_list,
      'latitude' : lat,
      'longitude' : lon,
     
    }   

    data_path = "before_rent_lists.json"


    if os.path.exists(data_path):
      
      with open(data_path, 'r' , encoding = 'utf-8') as f:
        rent_list = json.load(f)

    else:
      rent_list = []
    
    rent_list.append(application_List)
    
    
    with open(data_path, 'w', encoding = "utf-8") as f:
      json.dump(rent_list, f, ensure_ascii=False, indent = 4)  
      
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute ("""
      INSERT INTO rent_list (
        address,
        payment,
        type_room,
        utility,
        depositcheck,
        depositfees,
        introduction,
        avaliable_date,
        gender,
        contact,
        in_person_viewing,
        photos,
        latitude,
        longitude,  
        status
                
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
      """ ,(
    addr,
    monthly_fee,
    room_type,
    utility_fee,
    depositcheck,
    depositfee,
    introduction,
    avaliable_date,
    genders,
    contact,
    in_person_viewing,
    json.dumps(images_list, ensure_ascii=False),
    lat,
    lon,
    'pending'
    ))

    conn.commit()
    conn.close()

    return jsonify(result='success')
  
  except Exception as e:
    print(f"Error in get_data: {e}")
    return jsonify(result='error', message=str(e)), 500

@app.route("/admin/login")
def admin():
  return render_template('admin_login.html')

@app.route("/admin/dashbord")
def admin_dashbord():
  
  return render_template("admin_dashbord.html")





@app.route("/admin-login", methods = ["POST"]) 
def admin_login():

  data = request.get_json()

  username = data.get('username')
  password = data.get('password')
  
  if username == "yk0216" and password == "kwon36270216":
    return jsonify({"result" : "success"})
  
  else:
    return jsonify({"result" : "error"}), 401




@app.route("/admin/pending", methods = ['GET'])
def admin_pending():
  
  conn = get_db()

  # RealDictCursor: 결과를 {컬럼명: 값} dict로 받음 (sqlite3.Row 대신)
  cursor = conn.cursor(cursor_factory=RealDictCursor)

  # PostgreSQL에서 "pending"은 컬럼 이름이 되므로 문자열은 꼭 '작은따옴표'
  cursor.execute(
    """
      SELECT * FROM rent_list
      WHERE status = 'pending'
      ORDER BY id DESC
    """
  )

  rows = cursor.fetchall()
  conn.close()

  pending_list = [dict(row) for row in rows]
  
  return jsonify(pending_list)

@app.route("/admin/approve/<int:item_id>", methods=["POST"])
def admin_approve(item_id):
  
  conn = get_db()
  cursor = conn.cursor()

  cursor.execute(
    """
      UPDATE rent_list
      SET status = 'approved'
      WHERE id = %s AND status = 'pending'
    """,
    (item_id,)
  )

  conn.commit()
  updated_rows = cursor.rowcount
  conn.close()

  if updated_rows == 0:
    return jsonify({"result": "error", "message": "Item not found or already approved"}), 404

  return jsonify({"result": "success", "id": item_id})


def rent_photos(value):
  if isinstance(value, str):
    try:
      value = json.loads(value)
    except json.JSONDecodeError:
      return []
  if not isinstance(value, list):
    return []
  return [photo for photo in value if isinstance(photo, str) and photo.strip()]



def crime_rate(mean, std, x):
  if pd.isna(x) or pd.isna(mean) or pd.isna(std) or std == 0:
    return "데이터 없음"

  z_score = (x - mean) / std

  if z_score >= 3:
    return "매우높음"

  elif z_score >= 2:
    return "높음"

  elif z_score >= 1:
    return "약간 높음"

  elif z_score >= -1:
    return "보통"

  else:
    return '낮음'


def crime_percent(mean, x):
  if pd.isna(x) or pd.isna(mean) or mean == 0:
    return ""

  percent = round((x - mean) / mean * 100)

  if percent == 0:
    return "평균과 비슷"
  return f"평균보다 {abs(percent)}% {'높음' if percent > 0 else '낮음'}"


try:
  with closing(get_db()) as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
    
    cursor.execute("""
      SELECT stop_id, stop_name, stop_lat AS latitude, stop_lon AS longitude,
             location_type, parent_station
      FROM "TTC_stop"  
    """)

    latlons = cursor.fetchall()
    stop_columns = [desc[0] for desc in cursor.description]
    ttc_stop_df = pd.DataFrame(latlons, columns= stop_columns)

    street_station = ttc_stop_df[
      (ttc_stop_df['location_type'] == 0) & 
      (ttc_stop_df["parent_station"].isna()) &
      # 역 연결이 빠진 지하철 승강장이 버스 정류장으로 섞이지 않게 합니다.
      (~ttc_stop_df["stop_name"].str.contains(" Station - .*Platform", na=False))]


    
    LRT_and_subway_station = ttc_stop_df[ttc_stop_df['location_type'] == 1]

    
    print("street bus", len(street_station))
    print('LRT and Subway_station', len(LRT_and_subway_station))

    

except (psycopg2.Error, RuntimeError):
  latlons = None
  app.logger.exception("TTC 정류장 좌표를 불러오지 못했습니다.")




# make_ttc_frequency.py가 만든 파일: 정류장마다 노선별 평균 배차 간격(분)
FREQUENCY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ttc_frequency.csv")


def load_bus_frequency():
  try:
    df = pd.read_csv(FREQUENCY_FILE, keep_default_na=False)
  except OSError:
    app.logger.warning("ttc_frequency.csv가 없어 배차 간격을 표시하지 않습니다.")
    return {}

  frequency = {}
  for row in df.to_dict("records"):
    frequency.setdefault(row.pop("stop_id"), []).append(row)
  return frequency


bus_frequency = load_bus_frequency()


def coordinates_to_float(record):
    if pd.isna(record["latitude"]) or pd.isna(record["longitude"]):
        return None
    return {
        "latitude": float(record["latitude"]),
        "longitude": float(record["longitude"]),
    }


def TTC_TYPE(ttc_route_df):
    route_type = pd.to_numeric(ttc_route_df["route_type"], errors="coerce")
    subway = ttc_route_df[route_type == 1]
    street_car = ttc_route_df[route_type == 0]
    bus = ttc_route_df[route_type == 3]

    return {
        "subway": subway,
        "street_car": street_car,
        "bus": bus,
    }


# 같은 매물의 도보 지도는 한 번만 만들고 재사용합니다. (최근 50곳까지 기억)
@lru_cache(maxsize=50)
def walk_graph(latitude, longitude, distance):
    return ox.graph_from_point(
        (latitude, longitude),
        dist=distance,
        network_type="walk"
    )


def TTC_STOP(latlondict, latlons):
    latlondict = coordinates_to_float(latlondict)
    if latlondict is None:
        return []

    latitude = latlondict["latitude"]
    longitude = latlondict["longitude"]
    max_distance = 500

    # 직선거리부터 확인해 도보 거리를 계산할 정류장을 고릅니다.
    candidates = []
    for record in latlons:
        stop = coordinates_to_float(record)
        if stop is None:
            continue
        stop["id"] = record.get("stop_id")
        stop["name"] = record["stop_name"]
        direct_distance = ox.distance.great_circle(
            latitude, longitude, stop["latitude"], stop["longitude"]
        )
        if direct_distance <= max_distance:
            candidates.append(stop)

    if not candidates:
        return []

    G = walk_graph(latitude, longitude, max_distance)

    start_node = ox.distance.nearest_nodes(G, X=longitude, Y=latitude)

    distances = nx.single_source_dijkstra_path_length(
        G,
        start_node,
        cutoff=max_distance,
        weight="length"
    )


    stop_nodes = ox.distance.nearest_nodes(
        G,
        X=[stop["longitude"] for stop in candidates],
        Y=[stop["latitude"] for stop in candidates],
    )
    nearby_stops = []
    for stop, stop_node in zip(candidates, stop_nodes):
        distance = distances.get(stop_node)
        if distance is not None:
            nearby_stops.append({
                "id": stop["id"],
                "name": stop["name"],
                "latitude": stop["latitude"],
                "longitude": stop["longitude"],
                "distance": distance
            })

    return nearby_stops


def nearby_places(rent):
    # 매물 주변 500m의 마트, 학교, 대학교를 OpenStreetMap에서 찾습니다.
    try:
        places = ox.features_from_point(
            (rent["latitude"], rent["longitude"]),
            tags={"shop": ["supermarket", "grocery"], "amenity": ["school", "university", "college"]},
            dist=500
        )
    except ox._errors.InsufficientResponseError:
        return [], [], []  # 주변에 하나도 없는 경우

    df = places.reindex(columns=["name", "amenity"])
    is_school = df["amenity"] == "school"
    is_university = df["amenity"].isin(["university", "college"])

    # 캠퍼스는 넓어서 중심 대신 매물에서 가장 가까운 지점까지 잽니다.
    home = Point(rent["longitude"], rent["latitude"])
    points = [
        nearest_points(place, home)[0] if university else place.representative_point()
        for place, university in zip(places.geometry, is_university)
    ]
    df["stop_name"] = df["name"].fillna("")
    df["latitude"] = [point.y for point in points]
    df["longitude"] = [point.x for point in points]

    markets = TTC_STOP(rent, df[~is_school & ~is_university].to_dict("records"))
    schools = TTC_STOP(rent, df[is_school].to_dict("records"))
    universities = TTC_STOP(rent, df[is_university & df["name"].notna()].to_dict("records"))
    return markets, schools, universities


@app.route('/rent/<int:rent_id>')
def rent_detail(rent_id):
  conn = get_db()

  try:
    cursor = conn.cursor()
    cursor.execute("""
      SELECT * FROM rent_list
      WHERE id = %s AND status = 'approved'
    """, (rent_id,))

    location = cursor.fetchone()
    if location is None:
      abort(404)

    columns = [col[0] for col in cursor.description]
    rent = dict(zip(columns, location))

    cursor.execute('SELECT * FROM "TTC_route"')
    route_columns = [desc[0] for desc in cursor.description]
    ttc_route_df = pd.DataFrame(cursor.fetchall(), columns=route_columns)
    ttc_type = TTC_TYPE(ttc_route_df)

    

    
  finally:
    conn.close()

  latitude = rent["latitude"]
  longitude = rent["longitude"]
  has_location = pd.notna(latitude) and pd.notna(longitude) and (latitude, longitude) != (0, 0)

  rent["photos"] = rent_photos(rent["photos"])

  area_name = request.args.get("area_name", "").strip()
  assault = breakenter = robbery = "데이터 없음"
  assault_percent = breakenter_percent = robbery_percent = ""

  if area_name:
    try:
      crime_df = pd.read_csv(os.environ["FILE_PATH"], index_col="NEIGHBOURHOOD_NAME")
      row = crime_df.loc[area_name]
      mean = crime_df.mean(numeric_only=True)
      std = crime_df.std(numeric_only=True)
      assault = crime_rate(mean["ASSAULT_RATE_2025"], std["ASSAULT_RATE_2025"], row["ASSAULT_RATE_2025"])
      breakenter = crime_rate(mean["BREAKENTER_RATE_2025"], std["BREAKENTER_RATE_2025"], row["BREAKENTER_RATE_2025"])
      robbery = crime_rate(mean["ROBBERY_RATE_2025"], std["ROBBERY_RATE_2025"], row["ROBBERY_RATE_2025"])
      assault_percent = crime_percent(mean["ASSAULT_RATE_2025"], row["ASSAULT_RATE_2025"])
      breakenter_percent = crime_percent(mean["BREAKENTER_RATE_2025"], row["BREAKENTER_RATE_2025"])
      robbery_percent = crime_percent(mean["ROBBERY_RATE_2025"], row["ROBBERY_RATE_2025"])
    except (OSError, ValueError, KeyError) as error:
      app.logger.warning("매물 지역의 범죄율을 찾지 못했습니다: %s", error)

  return render_template(
    "rent_detail.html", rent=rent, area_name=area_name,
    has_location=has_location,
     assault=assault, breakenter=breakenter, robbery=robbery,
    assault_percent=assault_percent, breakenter_percent=breakenter_percent,
    robbery_percent=robbery_percent
  )


# 시간이 걸리는 주변 정보는 페이지가 뜬 뒤 rent-detail.js가 따로 요청합니다.
@app.get('/rent/<int:rent_id>/nearby/<any(ttc, places):kind>')
def rent_nearby(rent_id, kind):
  with closing(get_db()) as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
    cursor.execute("""
      SELECT latitude, longitude FROM rent_list
      WHERE id = %s AND status = 'approved'
    """, (rent_id,))
    rent = cursor.fetchone()

  if rent is None:
    abort(404)

  try:
    if kind == "ttc":
      street_stops = TTC_STOP(rent, street_station.to_dict("records"))
      stations = TTC_STOP(rent, LRT_and_subway_station.to_dict("records"))
      for stop in street_stops + stations:
        stop["routes"] = bus_frequency.get(stop["id"], [])
      return jsonify({
        "street_stops": street_stops,
        "stations": stations,
      })

    markets, schools, universities = nearby_places(rent)
    return jsonify({"markets": markets, "schools": schools, "universities": universities})
  except Exception:
    app.logger.exception("매물 %s의 주변 정보(%s)를 조회하지 못했습니다.", rent_id, kind)
    return jsonify({"error": "주변 정보를 불러오지 못했습니다"}), 503


@app.get('/give-api')
def give_api():
  with closing(get_db()) as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
    cursor.execute("SELECT * FROM rent_list WHERE status = 'approved'")
    rent_lists = cursor.fetchall()

  for rent in rent_lists:
    rent["photos"] = rent_photos(rent["photos"])
    rent["detail_url"] = url_for("rent_detail", rent_id=rent["id"])
  return jsonify(rent_lists)


# 주소 검색 범위: 광역 토론토(GTA)의 남서쪽과 북동쪽 (위도, 경도)
SEARCH_AREA = [(43.1, -80.2), (44.4, -78.7)]


def short_address(location):
  # 긴 주소를 "7440 Bathurst Street"와 "Vaughan, Ontario L4J 7M1" 두 줄로 줄입니다.
  parts = location.raw.get("address", {})
  street = " ".join(filter(None, [parts.get("house_number"), parts.get("road")]))
  city = next((parts[key] for key in ("city", "town", "village", "municipality") if parts.get(key)), "")
  region = " ".join(filter(None, [parts.get("state"), parts.get("postcode")]))

  # 역이나 학교처럼 이름이 있는 곳은 이름을 먼저 보여줍니다.
  title = location.raw.get("name") or street or location.address.split(",")[0]
  details = [street, city, region]
  return title, ", ".join(part for part in details if part and part != title)


@lru_cache(maxsize=500)
def find_address(address):
  geolocator = Nominatim(user_agent="project_for_Canada")
  location = geolocator.geocode(
    address, timeout=10, country_codes="ca", viewbox=SEARCH_AREA, bounded=True,
    addressdetails=True
  )
  if location is None:
    return None
  title, detail = short_address(location)
  return {"title": title, "detail": detail, "latitude": location.latitude, "longitude": location.longitude}


@app.get("/search-address")
def search_address():
  # 사용자가 입력한 주소를 가져옵니다. 없으면 빈 글자를 씁니다.
  address = request.args.get("address", "")
  # 단어로 나눴다가 한 칸씩 띄어 다시 붙여서 필요 없는 공백을 없앱니다.
  words = address.split()
  address = " ".join(words)

  if not address or len(address) > 200:
    return jsonify({"error": "주소를 200자 이내로 입력해주세요."}), 400

  try:
    result = find_address(address)
  except GeopyError:
    app.logger.exception("주소를 검색하지 못했습니다.")
    return jsonify({"error": "주소 검색 서버에 연결하지 못했습니다. 잠시 후 다시 시도해주세요."}), 503

  if result is None:
    return jsonify({"error": "주소를 찾지 못했습니다. 영문 도로명 주소로 검색해주세요."}), 404
  return jsonify(result)


@app.route("/report-api", methods = ["POST"])
def report_api():
  data = request.get_json(silent=True)

  if data is None:
    data = request.form

  type_report = data.get('report_type')
  reason_report = data.get('report_reason')
  incident_date = data.get('incident_date')

  if not type_report:
    return jsonify({"result": "error", "message": "report_type is required"}), 400

  conn = get_db()
  cursor = conn.cursor()

  cursor.execute("""
    INSERT INTO report_api (
      report_type,
      report_reason,
      incident_date
          ) VALUES (%s, %s, %s)            
   """, (
      
      type_report,
      reason_report,
      incident_date

   )
   )

  conn.commit()
  conn.close()

  return jsonify({"result": "success"})


def parse_price(value):
  # "3,680" -> (3680, False),  "3680 (E)" -> (3680, True),  빈 값 -> (None, False)
  if value is None:
    return None, False
  text = str(value).strip()
  estimated = "(E)" in text.upper()
  digits = re.sub(r"[^\d.]", "", text.upper().replace("(E)", ""))
  if not digits:
    return None, False
  return float(digits), estimated


def build_chart_data(columns, rows):
  # 첫 컬럼(Types)은 이름, 나머지 중 "_1"로 끝나지 않는 분기 컬럼만 그래프에 사용
  if not columns:
    return {"quarters": [], "series": []}

  quarter_idx = [i for i, c in enumerate(columns) if i > 0 and not str(c).endswith("_1")]
  quarters = [columns[i] for i in quarter_idx]

  series = []
  for row in rows:
    points = []
    for i in quarter_idx:
      price, estimated = parse_price(row[i])
      points.append({"value": price, "estimated": estimated})
    if any(p["value"] is not None for p in points):
      series.append({"name": str(row[0]).strip(), "points": points})

  return {"quarters": quarters, "series": series}


@app.route("/kpi", methods = ['GET'])
def kpi():

  rows, columns, error = [], [], None

  conn = None
  try:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
      SELECT * FROM statistics
      """
    )
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
  except (psycopg2.Error, RuntimeError) as e:
    # e.g. relation "statistics" does not exist
    error = str(e).strip()
  finally:
    if conn:
      conn.close()

  df_table = pd.DataFrame(rows, columns = columns)

  print(df_table) 




  
  
  return render_template(
    "kpi.html",
    chart = build_chart_data(columns, rows),
    columns = df_table.columns.tolist(),
    rows = df_table.values.tolist(),
    total_rows = len(df_table),
    total_columns = len(df_table.columns),
    error = error
  )


@app.route('/area')
def area():
    try:
        response = requests.get(
            "https://gis.toronto.ca/arcgis/rest/services/cot_geospatial26/FeatureServer/71/query",
            params={
                "where": "1=1",
                "outFields": "AREA_NAME",
                "outSR": 4326,      # 위도·경도로 받기
                "f": "geojson",
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        return {"error": "토론토시 서버에서 받지 못했습니다"}, 502

    if not isinstance(data, dict) or not data.get("features"):
        return {"error": "경계 데이터가 없습니다"}, 502

    return data



if __name__ == "__main__":
  app.run(host="127.0.0.1", port=8000, debug=True, extra_files=[FREQUENCY_FILE])  
