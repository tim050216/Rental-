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

  # request method == "POST" we get value from HTML each Item are from HTML 
  print('get_data() called -- incoming request will be inspected')
  try:
    print('request.method ->', request.method)
    print('request.form keys ->', list(request.form.keys()))
    print('request.files keys ->', list(request.files.keys()))
  except Exception as e:
    print('debug print failed:', e)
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



    print('adress : ' + addr) 
    print('monthly payment :' + monthly_fee) 


    return jsonify(result='success')
  

@app.route('/give-api', methods = ["GET"])

def give_api():
  if os.path.exists('rent_lists.json'):
    with open('rent_lists.json', 'r', encoding = "utf-8") as f: 
      rent_list = json.load(f)  
    return jsonify(rent_list)

  else:
    rent_list = []
    return jsonify(rent_list)

  

if __name__ == "__main__":
  app.run(host="127.0.0.1", port=8000, debug=True)  