from flask import Flask, render_template, jsonify, request, redirect, url_for
import json
from geopy.geocoders import Nominatim
import os
from werkzeug.utils import secure_filename
import sqlite3


app = Flask(__name__)


def init_db():
  conn = sqlite3.connect('my_database.db')
  cursor = conn.cursor()

  cursor.execute("""
    CREATE TABLE IF NOT EXISTS rent_list (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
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
      latitude REAL,
      longitude REAL,
      status TEXT DEFAULT 'pending'
      
                 )
                 
                 """) 
  
  cursor.execute("""
      CREATE TABLE IF NOT EXISTS report_api (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_type TEXT,
        report_reason TEXT,
        incident_date TEXT
                  )    
        
                  """)




  conn.commit()

  cursor.execute("PRAGMA table_info(rent_list)")
  columns = {row[1] for row in cursor.fetchall()}

  if 'status' not in columns:
    cursor.execute("ALTER TABLE rent_list ADD COLUMN status TEXT DEFAULT 'pending'") 
    cursor.execute("UPDATE rent_list SET status = 'pending' WHERE status IS NULL")
    conn.commit()

  if 'phone_number' not in columns:
    cursor.execute("ALTER TABLE rent_list ADD COLUMN phone_number TEXT")
    conn.commit()

  if 'in_person_viewing' not in columns:
    cursor.execute("ALTER TABLE rent_list ADD COLUMN in_person_viewing TEXT")
    conn.commit()

  conn.close()


@app.route('/')
def index():
  return render_template('Koreanplatform.html')

picture_folders = "static/uploads"

if not os.path.exists(picture_folders):
  os.makedirs(picture_folders)

init_db()  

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
      
    conn = sqlite3.connect('my_database.db')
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
                
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
  
  conn = sqlite3.connect('my_database.db')  

  conn.row_factory = sqlite3.Row

  cursor = conn.cursor()

  cursor.execute(
    """
      SELECT * FROM rent_list
      WHERE status = "pending"
      ORDER BY id DESC

   """
  )

  rows = cursor.fetchall()
  conn.close()

  pending_list = [dict(row) for row in rows]
  
  return jsonify(pending_list)

@app.route("/admin/approve/<int:item_id>", methods=["POST"])
def admin_approve(item_id):
  
  conn = sqlite3.connect('my_database.db')
  cursor = conn.cursor()

  cursor.execute(
    """
      UPDATE rent_list
      SET status = 'approved'
      WHERE id = ? AND status = 'pending'
    """,
    (item_id,)
  )

  conn.commit()
  updated_rows = cursor.rowcount
  conn.close()

  if updated_rows == 0:
    return jsonify({"result": "error", "message": "Item not found or already approved"}), 404

  return jsonify({"result": "success", "id": item_id})


@app.route('/give-api', methods = ["GET"])
def give_api():
  
  conn = sqlite3.connect('my_database.db')
 
  conn.row_factory = sqlite3.Row

  cursor = conn.cursor()
  
  cursor.execute("""
    SELECT * FROM rent_list WHERE status = 'approved'
                 
                 """)
  rows = cursor.fetchall()
  conn.close()

  rent_lists = []

  for row in rows:
      rent_item = dict(row)

      try:
        rent_item["photos"] = json.loads(rent_item["photos"]) if rent_item["photos"] else []
      except (TypeError, json.JSONDecodeError):
        rent_item["photos"] = []

      rent_lists.append(rent_item)

  return jsonify(rent_lists)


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

  conn = sqlite3.connect('my_database.db') 
  cursor = conn.cursor()
  
  cursor.execute("""
    INSERT INTO report_api (
      report_type,
      report_reason,
      incident_date                            
          ) VALUES (?, ?, ?)              
   """, (
      
      type_report,
      reason_report,
      incident_date

   )
   )

  conn.commit()
  conn.close()

  return jsonify({"result": "success"})


if __name__ == "__main__":
  app.run(host="127.0.0.1", port=8000, debug=True)  
