from flask import Flask,request,jsonify
from flask_restful import Api,Resource
from pymongo import MongoClient
import bcrypt
import numpy as np
import requests

from keras.applications import InceptionV3
from keras.applications.inception_v3 import preprocess_input
from keras.applications import imagenet_utils
from tensorflow.keras.preprocessing.image import img_to_array
from PIL import Image
from io import BytesIO




app = Flask(__name__)
api = Api(app)

#load the pre trained model
pretrained_model = InceptionV3(weights="imagenet")

#initialize mongo client
client = MongoClient("mongodb://db:27017")

#reate new db and collection

db = client.ImageRecognition
users = db["Users"]

def user_exists(username):
    # if users.find({"Username":username}).count() == 0:
    if users.count_documents({"Username":username}) == 0:
        return False
    else:
        return True

class Register(Resource):
    def post(self):
        #Step 1 is to get posted data by the user
        postedData = request.get_json()

        #Get the data
        username = postedData["username"]
        password = postedData["password"] #"123xyz"

        if user_exists(username):
            retJson = {
                'status':301,
                'msg': 'Invalid Username'
            }
            return jsonify(retJson)

        hashed_pw = bcrypt.hashpw(password.encode('utf8'), bcrypt.gensalt())

        #Store username and pw into the database
        users.insert_one({
            "Username": username,
            "Password": hashed_pw,
            "Tokens":4
        })

        retJson = {
            "status": 200,
            "msg": "You successfully signed up for the API"
        }
        return jsonify(retJson)
    
def verify_pw(username, password):
    if not user_exists(username):
        return False
    
    hashed_pw = users.find({
        "Username" : username
    })[0]["Password"]

    if bcrypt.hashpw(password.encode('utf8'),hashed_pw) == hashed_pw:
       return True
    else:
        return False
    
    

def verify_credentials(username,password):
    if not user_exists(username):
        return generate_return_dictionary(301,"Invalid Username"), True
    
    correct_pw = verify_pw(username,password)

    if not correct_pw:
        return generate_return_dictionary(302,"Invalid Password"), True
    
    return None,False
def generate_return_dictionary(status,msg):
    ret_json = {
        "status":status,
        "msg" : msg
    }
    return ret_json

class Classify(Resource):
    def post(self):
        # get the posted data

        postedData = request.get_json()

        # we get credentials and URL

        username = postedData["username"]
        password = postedData["password"]
        url = postedData["url"] 


        #verify the credentials

        ret_json, error = verify_credentials(username,password)
        if error:
            return jsonify(ret_json)
        
        #check if the user has tokens

        tokens = users.find({
            "Username": username
        })[0]["Tokens"]

        if tokens == 0:
            return jsonify(generate_return_dictionary(303,"Not Enough tokens"))

        #classify the image

        if not url:
            return jsonify(({"error":"No url provided"}),400)
        
        #load image from URL
        response = request.get(url)
        img = Image.open(BytesIO(response.content))

        #pre processing the image
        img = img.resize((299,299))
        img_array = img_to_array(img)
        img_array = np.expand_dims(img_array, axis= 0)
        img_array = preprocess_input(img_array)

        #make predictions
        predictions = pretrained_model.predict(img_array)
        actual_prediction = imagenet_utils.decode_predictions(prediction, top=5)

        # return the classification result
        ret_json = {}
        for pred in actual_prediction[0]:
            ret_json[pred[2]] = float(pred[2]*100)

        #reduce tokens
        users.update_one({
            "Username" : username
        },{
            "$set":{
                "Tokens": tokens-1
            }
        })

        return jsonify(ret_json)
    

class Refill(Resource):
    def post(self):
        #get posted data
        postedData = request.get_json()

        #get credentials
        username = postedData["username"]
        password = postedData["admin_pw"]
        amount = posted_data["amount"]

        #check if user exists
        if not user_exists(username):
            return jsonify(generate_return_dictionary(301,"Invalid Username"))
        
        #check for admin password

        correct_pw = "abc123"
        if not password == correct_pw:
            return jsonify(generate_return_dictionary(302, "Invalid Password"))


        #update the token and response

        users.update_one({
            "Username":username
        },{
            "$set":{
                "Tokens":amount
            }
        })
        return jsonify(generate_return_dictionary(200, "Refilled "))




    
api.add_resource(Register, '/register')
api.add_resource(Classify, '/classify')
api.add_resource(Refill, '/refill')

if __name__ == '__main__':
    app.run(host = '0.0.0.0')