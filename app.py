import serial, re, MySQLdb
import paho.mqtt.publish as publish
BLYNK_AUTH = "nijBQsbBe1RHosfawEM0E-HZOHQo_Mwv"
from Adafruit_IO import Client
AIO_USERNAME ="evetran"
AIO_KEY = "aio_QoDh011INxb18RdPcYieJLNARjkN"
aio = Client(AIO_USERNAME, AIO_KEY)
from flask import Flask, render_template
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

app = Flask(__name__)

device = '/dev/ttyACM0'
ser = serial.Serial(device, 9600, timeout=1)

sensors = {
    1: {'name': 'Temperature', 'state': 0},
    2: {'name': 'Humidity', 'state': 0},
    3: {'name': 'Blue LED', 'state': 0},
    4: {'name': 'Yellow LED', 'state': 0},
    5: {'name': 'Red LED', 'state': 0},
    6: {'name': 'Buzzer', 'state': 0},
}

database = {
    1: {'name': 'Database', 'state': 0},
    2: [],
}

def read_sensor_data():
    data = ser.readline().decode('utf-8').strip()
    match = re.search(r'<(.*?)>', data)
    if match:
        parts = match.group(1).split(',')
        for part in parts:
            if '=' in part:
                key, value = part.split('=')
                key = key.strip()
                value = value.strip()
                try:
                    if key == 'temperature': sensors[1]['state'] = float(value)
                    elif key == 'humidity': sensors[2]['state'] = float(value)
                    elif key == 'blue_led': sensors[3]['state'] = int(value)
                    elif key == 'yellow_led': sensors[4]['state'] = int(value)
                    elif key == 'red_led': sensors[5]['state'] = int(value)
                    elif key == 'buzzer': sensors[6]['state'] = int(value)
                except ValueError:
                    pass
def send_to_blynk():
    try:
        payload = {
            "V0": sensors[1]['state'],    #Temperature
            "V1": sensors[2]['state'],    #Humidity
            "V2": sensors[3]['state'],    #Blue LED
            "V3": sensors[4]['state'],    #Yellow LED
            "V4": sensors[5]['state'],    #Red LED
            "V5": sensors[6]['state'],    #Buzzer
        }

        publish.single(
            topic=f"v1/{BLYNK_AUTH}/publish",
            payload=str(payload),
            hostname="blynk.cloud",
            port=1883,
            auth={'username': BLYNK_AUTH},
            client_id=BLYNK_AUTH
        )
        print("Data sent to Blynk successfully!")
    except Exception as e:
        print("Error occured sending to Blynk:", e)
def send_to_adafruit():
    try:
       aio.send('temperature', sensors[1]['state'])
       aio.send('humidity', sensors[2]['state'])
       aio.send('blue_led', sensors[3]['state'])
       aio.send('yellow_led', sensors[4]['state'])
       aio.send('red_led', sensors[5]['state'])
       aio.send('buzzer', sensors[6]['state'])
       print("Data successfully sent to Adafruit IO!")
    except Exception as e:
       print("Error sending data to Adafruit IO:", e)

def connect_db():
    return MySQLdb.connect("localhost", "minh", "minh", "sensor_data")

@app.route("/")
def index():
    read_sensor_data()
    return render_template('index.html', sensors=sensors, database=database)

@app.route("/getData")
def getData():
    read_sensor_data()
    send_to_blynk()
    send_to_adafruit()
    return render_template('index.html', sensors=sensors, database=database)

@app.route("/automatically")
def automatic():
    scheduler = BackgroundScheduler()
    scheduler.add_job(read_sensor_data, trigger=IntervalTrigger(seconds=2))
    scheduler.start()
    ser.write(b"auto\n")
    return render_template('index.html', sensors=sensors, database=database)

@app.route("/storeData")
def storeData():
    read_sensor_data()
    send_to_blynk()
    send_to_adafruit()
    database[1]['state'] = 1
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sensor_data (temperature, humidity, blue_led, yellow_led, red_led, buzzer)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, (
        sensors[1]['state'], sensors[2]['state'],
        sensors[3]['state'], sensors[4]['state'],
        sensors[5]['state'], sensors[6]['state']
    ))
    conn.commit()
    cursor.execute("""
        SELECT temperature, humidity, blue_led, yellow_led, red_led, buzzer, time_stamp
        FROM sensor_data ORDER BY dataID DESC LIMIT 10
    """)
    database[2] = [
        {
            'temperature': row[0], 'humidity': row[1],
            'blue_led': row[2], 'yellow_led': row[3],
            'red_led': row[4], 'buzzer': row[5],
            'time_stamp': row[6]
        } for row in cursor.fetchall()
    ]
    cursor.close()
    conn.close()
    return render_template('index.html', sensors=sensors, database=database)

@app.route("/noStoreData")
def noStoreData():
    database[1]['state'] = 0
    ser.write(b"3\n")
    return render_template('index.html', sensors=sensors, database=database)

@app.route("/getDatabase")
def getDatabase():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT temperature, humidity, blue_led, yellow_led, red_led, buzzer, time_stamp
        FROM sensor_data ORDER BY dataID DESC LIMIT 10
    """)
    database[2] = [
        {
            'temperature': row[0], 'humidity': row[1],
            'blue_led': row[2], 'yellow_led': row[3],
            'red_led': row[4], 'buzzer': row[5],
            'time_stamp': row[6]
        } for row in cursor.fetchall()
    ]
    cursor.close()
    conn.close()
    return render_template('index.html', sensors=sensors, database=database)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)