from . import app
import os
import json
import pymongo
from flask import jsonify, request, make_response, abort, url_for  # noqa; F401
from pymongo import MongoClient
from bson import json_util
from pymongo.errors import OperationFailure
from pymongo.results import InsertOneResult
from bson.objectid import ObjectId
import sys

SITE_ROOT = os.path.realpath(os.path.dirname(__file__))
json_url = os.path.join(SITE_ROOT, "data", "songs.json")
songs_list: list = json.load(open(json_url))

# client = MongoClient(
#     f"mongodb://{app.config['MONGO_USERNAME']}:{app.config['MONGO_PASSWORD']}@localhost")
mongodb_service = os.environ.get('MONGODB_SERVICE')
mongodb_username = os.environ.get('MONGODB_USERNAME')
mongodb_password = os.environ.get('MONGODB_PASSWORD')
mongodb_port = os.environ.get('MONGODB_PORT')

print(f'The value of MONGODB_SERVICE is: {mongodb_service}')

if mongodb_service == None:
    app.logger.error('Missing MongoDB server in the MONGODB_SERVICE variable')
    # abort(500, 'Missing MongoDB server in the MONGODB_SERVICE variable')
    sys.exit(1)

if mongodb_username and mongodb_password:
    url = f"mongodb://{mongodb_username}:{mongodb_password}@{mongodb_service}"
else:
    url = f"mongodb://{mongodb_service}"


print(f"connecting to url: {url}")

try:
    client = MongoClient(url)
except OperationFailure as e:
    app.logger.error(f"Authentication error: {str(e)}")

db = client.songs
db.songs.drop()
db.songs.insert_many(songs_list)

def parse_json(data):
    return json.loads(json_util.dumps(data))

######################################################################
# INSERT CODE HERE
######################################################################
######################################################################
# INSERT CODE HERE
######################################################################

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "OK"}), 200


@app.route('/count', methods=['GET'])
def count():
    """Return the count of songs in the database"""
    try:
        # Count all documents in the songs collection
        song_count = db.songs.count_documents({})
        return jsonify({"count": song_count}), 200
    except Exception as e:
        app.logger.error(f"Error counting songs: {str(e)}")
        return jsonify({"error": "Failed to count songs"}), 500
@app.route('/song', methods=['GET'])
def songs():
    """Get all songs from the database"""
    try:
        # Find all documents in the songs collection
        songs_cursor = db.songs.find({})
        
        # Convert cursor to a list and parse it to JSON-serializable format
        songs_list = list(songs_cursor)
        
        # Return the songs as a JSON response
        return jsonify({"songs": parse_json(songs_list)}), 200
    except Exception as e:
        app.logger.error(f"Error fetching songs: {str(e)}")
        return jsonify({"error": "Failed to fetch songs"}), 500

@app.route('/song/<id>', methods=['GET'])
def get_song_by_id(id):
    """Get a specific song by its id"""
    try:
        # Convert id to integer if it's a string
        try:
            song_id = int(id)
        except ValueError:
            return jsonify({"message": "Invalid song id"}), 400
        
        # Find the song by id
        song = db.songs.find_one({"id": song_id})
        
        # Check if song was found
        if song is None:
            return jsonify({"message": "song with id not found"}), 404
        
        # Return the song as JSON
        return jsonify(parse_json(song)), 200
    except Exception as e:
        app.logger.error(f"Error fetching song by id: {str(e)}")
        return jsonify({"error": "Failed to fetch song"}), 500


@app.route('/song', methods=['POST'])
def create_song():
    """Create a new song in the database"""
    try:
        # Extract song data from request body
        song_data = request.get_json()
        
        # Check if required fields are present
        if not song_data or 'id' not in song_data:
            return jsonify({"error": "Missing required field: id"}), 400
        
        # Check if a song with the same id already exists
        existing_song = db.songs.find_one({"id": song_data['id']})
        if existing_song:
            return jsonify({"Message": f"song with id {song_data['id']} already present"}), 302
        
        # Insert the new song into the database
        result = db.songs.insert_one(song_data)
        
        # Return success response with the inserted song's MongoDB _id
        return jsonify({
            "message": "Song created successfully",
            "id": str(result.inserted_id)
        }), 201
    except Exception as e:
        app.logger.error(f"Error creating song: {str(e)}")
        return jsonify({"error": "Failed to create song"}), 500


@app.route('/song/<int:id>', methods=['PUT'])
def update_song(id):
    """Update an existing song by its id"""
    try:
        # Extract updated song data from request body
        updated_data = request.get_json()
        
        # Check if request body is present
        if not updated_data:
            return jsonify({"error": "No data provided"}), 400
        
        # Check if the song exists in the database
        existing_song = db.songs.find_one({"id": id})
        if existing_song is None:
            return jsonify({"message": "song not found"}), 404
        
        # Update the song using $set operator
        # This updates only the fields provided in the request
        result = db.songs.update_one(
            {"id": id},
            {"$set": updated_data}
        )
        
        # Check if the update was successful
        if result.modified_count > 0:
            # Fetch the updated song to return it
            updated_song = db.songs.find_one({"id": id})
            return jsonify(parse_json(updated_song)), 200
        else:
            # No changes were made (data might be the same)
            return jsonify({"message": "No changes made to the song"}), 200
            
    except Exception as e:
        app.logger.error(f"Error updating song: {str(e)}")
        return jsonify({"error": "Failed to update song"}), 500


@app.route('/song/<int:id>', methods=['DELETE'])
def delete_song(id):
    """Delete a song by its id"""
    try:
        # Delete the song from the database
        result = db.songs.delete_one({"id": id})
        
        # Check if any document was deleted
        if result.deleted_count == 0:
            return jsonify({"message": "song not found"}), 404
        
        # Song was successfully deleted, return 204 No Content
        return '', 204
        
    except Exception as e:
        app.logger.error(f"Error deleting song: {str(e)}")
        return jsonify({"error": "Failed to delete song"}), 500