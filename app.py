from flask import Flask, render_template, request, redirect, url_for, jsonify, send_from_directory, current_app
from werkzeug.utils import secure_filename
from pymongo import MongoClient
import os, datetime

app = Flask(__name__)

MONGO_URI = os.environ.get('MONGO_URI')
MONGO_DB = os.environ.get('MONGO_DB', 'marine_platform')

if not MONGO_URI:
    # For local testing fallback (not for production)
    MONGO_URI = "mongodb://localhost:27017/"

client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

UPLOAD_FOLDER = os.path.join('static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def seed_data():
    # Seed ingestion
    if db.ingestion.count_documents({}) == 0:
        db.ingestion.insert_many([
            {'filename':'sample_coral.csv','description':'Coral survey','timestamp': datetime.datetime(2025,1,1)},
            {'filename':'sample_plankton.csv','description':'Plankton survey','timestamp': datetime.datetime(2025,1,5)},
            {'filename':'sample_fish.csv','description':'Fish abundance','timestamp': datetime.datetime(2025,1,10)}
        ])
    # Seed otolith
    if db.otolith.count_documents({}) == 0:
        db.otolith.insert_many([
            {'species':'Tuna','length_mm':34,'location':'Atlantic','timestamp': datetime.datetime(2025,1,2)},
            {'species':'Salmon','length_mm':31,'location':'Pacific','timestamp': datetime.datetime(2025,1,6)},
            {'species':'Cod','length_mm':28,'location':'North Sea','timestamp': datetime.datetime(2025,1,12)}
        ])
    # Seed edna
    if db.edna.count_documents({}) == 0:
        db.edna.insert_many([
            {'sample_id':'E1','species_detected':['Shark','Tuna'],'location':'Bay of Bengal','timestamp': datetime.datetime(2025,1,3)},
            {'sample_id':'E2','species_detected':['Anchovy'],'location':'Arabian Sea','timestamp': datetime.datetime(2025,1,7)},
            {'sample_id':'E3','species_detected':['Mackerel','Sardine'],'location':'Indian Ocean','timestamp': datetime.datetime(2025,1,13)}
        ])

# run seeder at startup (safe - idempotent)
try:
    seed_data()
except Exception as e:
    current_app = None
    print('Seed error:', e)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ingest', methods=['GET','POST'])
def ingest():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        file = request.files.get('file')
        filename = None
        if file:
            filename = secure_filename(file.filename)
            path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(path)
        db.ingestion.insert_one({'title':title,'description':description,'filename':filename,'timestamp': datetime.datetime.utcnow()})
        return redirect(url_for('ingest'))
    items = list(db.ingestion.find({}, {'_id':0}).sort('timestamp', -1))
    return render_template('ingest.html', items=items)

@app.route('/otolith', methods=['GET','POST'])
def otolith():
    if request.method == 'POST':
        species = request.form.get('species')
        length_mm = request.form.get('length_mm')
        file = request.files.get('file')
        filename = None
        if file:
            filename = secure_filename(file.filename)
            path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(path)
        db.otolith.insert_one({'species':species,'length_mm': float(length_mm) if length_mm else None,'filename':filename,'timestamp': datetime.datetime.utcnow()})
        return redirect(url_for('otolith'))
    items = list(db.otolith.find({}, {'_id':0}).sort('timestamp', -1))
    return render_template('otolith.html', items=items)

@app.route('/edna', methods=['GET','POST'])
def edna():
    if request.method == 'POST':
        sample_id = request.form.get('sample_id')
        species_list = request.form.get('species_detected')
        species_arr = [s.strip() for s in species_list.split(',')] if species_list else []
        db.edna.insert_one({'sample_id':sample_id,'species_detected':species_arr,'timestamp': datetime.datetime.utcnow()})
        return redirect(url_for('edna'))
    items = list(db.edna.find({}, {'_id':0}).sort('timestamp', -1))
    return render_template('edna.html', items=items)

@app.route('/visualization')
def visualization():
    return render_template('visualization.html')

@app.route('/api/visualization_data')
def api_visualization_data():
    ingestion = list(db.ingestion.find({}, {'_id':0}))
    otolith = list(db.otolith.find({}, {'_id':0}))
    edna = list(db.edna.find({}, {'_id':0}))
    # counts
    ingestion_count = db.ingestion.count_documents({})
    otolith_count = db.otolith.count_documents({})
    edna_count = db.edna.count_documents({})
    # species distribution
    species_counts = {}
    for doc in otolith:
        sp = doc.get('species','Unknown')
        species_counts[sp] = species_counts.get(sp,0) + 1
    for doc in edna:
        for sp in doc.get('species_detected', []):
            species_counts[sp] = species_counts.get(sp,0) + 1
    # ingestion time series (by date)
    ts = {}
    for doc in ingestion:
        ts_key = doc.get('timestamp')
        if not ts_key:
            continue
        # convert to ISO date string
        if hasattr(ts_key, 'isoformat'):
            date_str = ts_key.date().isoformat()
        else:
            try:
                date_str = str(ts_key)[:10]
            except:
                date_str = "unknown"
        ts[date_str] = ts.get(date_str, 0) + 1
    timeseries = sorted([{'date':k,'count':v} for k,v in ts.items()], key=lambda x: x['date'])
    return jsonify({'ingestion_count': ingestion_count, 'otolith_count': otolith_count, 'edna_count': edna_count, 'species_counts': species_counts, 'timeseries': timeseries})

# serve uploaded files
@app.route('/static/uploads/<path:filename>')
def uploaded(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
