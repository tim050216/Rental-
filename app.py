from flask import Flask, render_template, jsonify, request, redirect, url_for
import json
from geopy.geocoders import Nominatim
import os
from werkzeug.utils import secure_filename


app = Flask(__name__)

geolocator = Nominatim(user_agent = "rent_list")


@app.route('/')
def index():
  return render_template('Koreanplatform.html')

picture_folders = "static/uploads"

if not os.path.exists(picture_folders):
  os.makedirs(picture_folders)
    

@app.route('/data-api' , methods = ["POST"])

# when we get the information from the HTML 
def get_data():
  
  images_list = []
  # this is to avoid error 
  lat = 0 
  lon = 0
 
  if request.method == "POST":
    addr = request.form.get('address')
    monthly_fee = request.form.get('monthly_rent')
    room_type = request.form.get('room_type')
    utility_fee = request.form.get("utility_included")
    depositcheck = request.form.get('checkdeposit')
    depositfee = request.form.get('deposit')
    introduction = request.form.get("Introduction")
    avaliable_date = request.form.get("avaliable_date")
    genders = request.form.get("gender")
    contact = request.form.get('contact')
    images = request.files.getlist("room_photos") 
    location = geolocator.geocode(addr)

    if location: 
      lat = location.latitude
      lon = location.longitude
      
    else: 
      print('위도와 경도를 찾을 수 없습니다.')

    for image in images:
      if image.filename:  
        filename = secure_filename(image.filename)
        images_list.append(filename)
        save_path = os.path.join(picture_folders,filename)
        image.save(save_path)
        print(f"{filename}이 저장되었습니다")
          
    print('address:' + addr)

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
      'photos' : images_list,
      'latitude' : lat,
      'longitude' : lon
    }

    data_path = "rent_lists.json"
  
    if os.path.exists(data_path):
      with open(data_path, 'r' , encoding = 'utf-8') as f:
        rent_list = json.load(f)

    else:
      rent_list = []
    
    rent_list.append(application_List)
    
    
    with open(data_path, 'w', encoding = "utf-8") as f:
      json.dump(rent_list, f, ensure_ascii=False, indent = 4)  




    return jsonify(result='success')
  

@app.route('/give-api', methods = ["GET"])

def give_api():
  rent_list = []
  data_folder = 'data'
  if os.path.exists(data_folder):
    for filename in os.listdir(data_folder):
      if filename.endswith('.json'):
        filepath = os.path.join(data_folder, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
          try:
            data = json.load(f)
            if isinstance(data, list):
              rent_list.extend(data)
            else:
              rent_list.append(data)
          except json.JSONDecodeError:
            pass  # Skip invalid JSON
  # Also include rent_lists.json if exists
  if os.path.exists('rent_lists.json'):
    with open('rent_lists.json', 'r', encoding='utf-8') as f:
      try:
        data = json.load(f)
        if isinstance(data, list):
          rent_list.extend(data)
      except json.JSONDecodeError:
        pass
  return jsonify(rent_list)

  

if __name__ == "__main__":
  app.run(host="127.0.0.1", port=8000, debug=True)  