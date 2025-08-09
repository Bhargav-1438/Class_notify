from flask import Flask, render_template, request, redirect
import csv, os, json, datetime
from twilio.rest import Client

app = Flask(__name__)

# Twilio Config (use Render env vars)
ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE = os.getenv("TWILIO_PHONE")
PASSWORD = os.getenv("ACCESS_PASSWORD", "WizBoCSEg2025")  # Default for testing

client = Client(ACCOUNT_SID, AUTH_TOKEN)

CONTACTS_FILE = "contacts.csv"
TIMETABLE_FILE = "timetable.json"

# Ensure CSV exists
if not os.path.exists(CONTACTS_FILE):
    with open(CONTACTS_FILE, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["name", "phone"])

# Routes
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        section = request.form.get("section")
        if section != "yes":
            return render_template("denied.html")
        password = request.form.get("password")
        if password != PASSWORD:
            return render_template("denied.html", message="Incorrect password")
        return render_template("form.html")
    return render_template("index.html")

@app.route('/register', methods=['POST'])
def register():
    name = request.form['name']
    phone = request.form['phone']

    # Save to CSV
    file_exists = os.path.isfile('contacts.csv')
    with open('contacts.csv', 'a', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['name', 'phone'])
        if not file_exists:
            writer.writeheader()
        writer.writerow({'name': name, 'phone': phone})

    # Print to logs (for Render dashboard)
    print(f"✅ New registration saved: {name}, {phone}")

    return f"""
    <html>
    <body style="font-family: Arial; text-align: center; margin-top: 50px;">
        <h2>✅ Successfully Registered!</h2>
        <p>Name: {name}</p>
        <p>Phone: {phone}</p>
        <a href="/">Go Back</a>
    </body>
    </html>
    """


# Send SMS function
def send_sms(to, body):
    message = client.messages.create(
        body=body,
        from_=TWILIO_PHONE,
        to=to
    )
    print(f"✅ SMS sent to {to}: {body}")

# Load timetable
def load_timetable():
    with open(TIMETABLE_FILE, 'r') as file:
        return json.load(file)

# Send reminders (triggered manually or via cron)
@app.route("/send_reminders")
def send_reminders():
    contacts = []
    with open(CONTACTS_FILE, 'r') as file:
        reader = csv.DictReader(file)
        contacts = list(reader)

    timetable = load_timetable()
    now = datetime.datetime.now()
    today = now.strftime("%A")
    schedule_today = timetable.get(today, [])

    for session in schedule_today:
        class_time = datetime.datetime.strptime(session["start"], "%H:%M").time()
        notify_time = (datetime.datetime.combine(now.date(), class_time) - datetime.timedelta(minutes=10)).time()

        if notify_time <= now.time() <= (datetime.datetime.combine(now.date(), notify_time) + datetime.timedelta(seconds=59)).time():
            for contact in contacts:
                msg = f"🔔 Heads up! You have '{session['subject']}' at {session['start']}."
                send_sms(contact['phone'], msg)
    return "Reminders sent (if applicable)."

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=10000)
