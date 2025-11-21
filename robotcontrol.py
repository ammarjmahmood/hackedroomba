from flask import Flask, Response, render_template_string, jsonify, request
import RPi.GPIO as GPIO
import cv2
import time
import threading

app = Flask(__name__)

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

ENA = 13
IN1 = 19
IN2 = 26
ENB = 12
IN3 = 20
IN4 = 21

TRIG = 23
ECHO = 24

SAFE_DISTANCE = 20

LEFT_MOTOR_CALIBRATION = 1.0
RIGHT_MOTOR_CALIBRATION = 0.85

GPIO.setup(ENA, GPIO.OUT)
GPIO.setup(IN1, GPIO.OUT)
GPIO.setup(IN2, GPIO.OUT)
GPIO.setup(ENB, GPIO.OUT)
GPIO.setup(IN3, GPIO.OUT)
GPIO.setup(IN4, GPIO.OUT)
GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)

pwm_a = GPIO.PWM(ENA, 1000)
pwm_b = GPIO.PWM(ENB, 1000)
pwm_a.start(0)
pwm_b.start(0)

camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
camera.set(cv2.CAP_PROP_FPS, 30)

current_distance = 0
object_detected = False
autonomous_mode = False
last_control_time = time.time()

def get_distance():
    GPIO.output(TRIG, False)
    time.sleep(0.00001)
    GPIO.output(TRIG, True)
    time.sleep(0.00001)
    GPIO.output(TRIG, False)
    
    timeout = time.time() + 0.1
    pulse_start = time.time()
    pulse_end = time.time()
    
    while GPIO.input(ECHO) == 0:
        pulse_start = time.time()
        if pulse_start > timeout:
            return 0
    
    while GPIO.input(ECHO) == 1:
        pulse_end = time.time()
        if pulse_end > timeout:
            return 0
    
    pulse_duration = pulse_end - pulse_start
    distance = pulse_duration * 17150
    distance = round(distance, 2)
    
    if distance > 400:
        return 0
    
    return distance

def set_motor(in1, in2, pwm, speed, calibration=1.0):
    speed = int(speed * calibration)
    if speed > 0:
        GPIO.output(in1, GPIO.HIGH)
        GPIO.output(in2, GPIO.LOW)
        pwm.ChangeDutyCycle(min(abs(speed), 100))
    elif speed < 0:
        GPIO.output(in1, GPIO.LOW)
        GPIO.output(in2, GPIO.HIGH)
        pwm.ChangeDutyCycle(min(abs(speed), 100))
    else:
        GPIO.output(in1, GPIO.LOW)
        GPIO.output(in2, GPIO.LOW)
        pwm.ChangeDutyCycle(0)

def do_180_turn():
    set_motor(IN1, IN2, pwm_a, 80, LEFT_MOTOR_CALIBRATION)
    set_motor(IN3, IN4, pwm_b, -80, RIGHT_MOTOR_CALIBRATION)
    time.sleep(1.0)
    set_motor(IN1, IN2, pwm_a, 0, LEFT_MOTOR_CALIBRATION)
    set_motor(IN3, IN4, pwm_b, 0, RIGHT_MOTOR_CALIBRATION)
    time.sleep(0.5)

def distance_monitor():
    global current_distance, object_detected
    while True:
        try:
            dist = get_distance()
            current_distance = dist
            
            if autonomous_mode and dist > 5 and dist < SAFE_DISTANCE and dist < 400:
                if not object_detected:
                    object_detected = True
                    do_180_turn()
            else:
                object_detected = False
            
            time.sleep(0.1)
        except Exception as e:
            print(f"Distance error: {e}")
            time.sleep(0.1)

def motor_timeout_monitor():
    global last_control_time
    while True:
        try:
            if time.time() - last_control_time > 0.5:
                set_motor(IN1, IN2, pwm_a, 0, LEFT_MOTOR_CALIBRATION)
                set_motor(IN3, IN4, pwm_b, 0, RIGHT_MOTOR_CALIBRATION)
            time.sleep(0.1)
        except Exception as e:
            print(f"Timeout monitor error: {e}")
            time.sleep(0.1)

def generate_frames():
    while True:
        success, frame = camera.read()
        if not success:
            break
        
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/')
def index():
    return render_template_string('''
<!DOCTYPE html>
<html>
<head>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<style>
body{
    margin:0;
    padding:0;
    background:#1a1a1a;
    color:#fff;
    font-family:Arial,sans-serif;
    overflow-x:hidden;
}
.header{
    background:#000;
    padding:15px;
    display:flex;
    justify-content:space-between;
    align-items:center;
    border-bottom:2px solid #0f0;
    flex-wrap:wrap;
}
.header h1{
    margin:0;
    font-size:24px;
}
.mode-btn{
    padding:12px 24px;
    font-size:16px;
    border:none;
    border-radius:8px;
    cursor:pointer;
    font-weight:bold;
    transition:all 0.3s;
}
.mode-off{background:#666;color:#fff}
.mode-on{background:#0f0;color:#000}
.video-container{
    width:100%;
    max-width:800px;
    margin:20px auto;
    position:relative;
    background:#000;
    border:2px solid #333;
    border-radius:10px;
    overflow:hidden;
}
.video-container img{
    width:100%;
    height:auto;
    display:block;
}
.overlay{
    position:absolute;
    top:10px;
    left:10px;
    background:rgba(0,0,0,0.7);
    padding:10px;
    border-radius:5px;
    font-size:18px;
}
.warning{
    position:absolute;
    top:10px;
    right:10px;
    background:#ff0;
    color:#000;
    padding:10px 20px;
    border-radius:5px;
    font-weight:bold;
    font-size:16px;
    display:none;
    animation:blink 1s infinite;
}
@keyframes blink{
    0%,50%{opacity:1}
    51%,100%{opacity:0.3}
}
.controls-container{
    display:flex;
    justify-content:center;
    gap:30px;
    flex-wrap:wrap;
    padding:20px;
    margin-bottom:50px;
}
.joystick-wrapper{
    display:flex;
    flex-direction:column;
    align-items:center;
}
.joystick{
    width:180px;
    height:280px;
    background:linear-gradient(145deg,#2a2a2a,#1a1a1a);
    border:3px solid #0f0;
    border-radius:20px;
    position:relative;
    touch-action:none;
    box-shadow:0 8px 16px rgba(0,0,0,0.5);
}
.stick{
    width:60px;
    height:60px;
    background:radial-gradient(circle,#0f0,#0a0);
    border:2px solid #fff;
    border-radius:50%;
    position:absolute;
    top:110px;
    left:60px;
    box-shadow:0 4px 8px rgba(0,255,0,0.5);
    transition:all 0.1s;
}
.label{
    font-size:20px;
    font-weight:bold;
    margin-bottom:10px;
    color:#0f0;
    text-shadow:0 0 10px #0f0;
}
.info{
    margin-top:20px;
    text-align:center;
    font-size:18px;
    color:#0f0;
}
.status{
    margin-top:10px;
    text-align:center;
    font-size:16px;
    color:#888;
}
.mode-status{
    text-align:center;
    font-size:14px;
    margin-top:5px;
    color:#888;
}
</style>
</head>
<body>
<div class='header'>
<h1>🤖 ROBOT CONTROL CENTER 🤖</h1>
<button id='modeBtn' class='mode-btn mode-off' onclick='toggleMode()'>MANUAL MODE</button>
</div>

<div class='mode-status' id='modeStatus'>Autonomous obstacle avoidance: OFF</div>

<div class='video-container'>
<img src='/video_feed' alt='Camera Feed'>
<div class='overlay'>
<div id='distance'>Distance: -- cm</div>
</div>
<div class='warning' id='warning'>⚠️ OBJECT DETECTED ⚠️</div>
</div>

<div class='controls-container'>
<div class='joystick-wrapper'>
<div class='label'>LEFT MOTOR</div>
<div class='joystick' id='leftJoy'>
<div class='stick' id='leftStick'></div>
</div>
</div>
<div class='joystick-wrapper'>
<div class='label'>RIGHT MOTOR</div>
<div class='joystick' id='rightJoy'>
<div class='stick' id='rightStick'></div>
</div>
</div>
</div>

<div class='info' id='info'>L: 0% | R: 0%</div>
<div class='status' id='status'>Motors Stopped</div>

<script>
let leftJoy=document.getElementById('leftJoy');
let rightJoy=document.getElementById('rightJoy');
let leftStick=document.getElementById('leftStick');
let rightStick=document.getElementById('rightStick');
let info=document.getElementById('info');
let distanceDiv=document.getElementById('distance');
let warning=document.getElementById('warning');
let status=document.getElementById('status');
let modeBtn=document.getElementById('modeBtn');
let modeStatus=document.getElementById('modeStatus');

let leftY=0;
let rightY=0;
let leftTouch=null;
let rightTouch=null;
let controlInterval=null;
let isAutonomous=false;

function toggleMode(){
isAutonomous=!isAutonomous;
fetch('/autonomous?mode='+(isAutonomous?'1':'0'))
.then(()=>{
if(isAutonomous){
modeBtn.textContent='AUTONOMOUS MODE';
modeBtn.className='mode-btn mode-on';
modeStatus.textContent='Autonomous obstacle avoidance: ON';
modeStatus.style.color='#0f0';
}else{
modeBtn.textContent='MANUAL MODE';
modeBtn.className='mode-btn mode-off';
modeStatus.textContent='Autonomous obstacle avoidance: OFF';
modeStatus.style.color='#888';
}
});
}

function updateStick(joy,stick,clientY){
let rect=joy.getBoundingClientRect();
let y=clientY-rect.top;
let centerY=140;
let maxDist=100;
let dy=y-centerY;
if(dy<-maxDist)dy=-maxDist;
if(dy>maxDist)dy=maxDist;
stick.style.top=(centerY+dy-30)+'px';
return Math.round(-dy*100/maxDist);
}

function sendControl(){
fetch('/control?left='+leftY+'&right='+rightY);
info.textContent='L: '+leftY+'% | R: '+rightY+'%';
if(leftY===0&&rightY===0){
status.textContent='Motors Stopped';
status.style.color='#888';
}else{
status.textContent='Motors Running';
status.style.color='#0f0';
}
}

function resetStick(stick){
stick.style.top='110px';
}

function isInside(joy,touch){
let rect=joy.getBoundingClientRect();
return touch.clientX>=rect.left&&touch.clientX<=rect.right&&touch.clientY>=rect.top&&touch.clientY<=rect.bottom;
}

function stopControlUpdates(){
if(controlInterval){
clearInterval(controlInterval);
controlInterval=null;
}
}

function startControlUpdates(){
if(!controlInterval){
controlInterval=setInterval(sendControl,100);
}
}

function updateDistance(){
fetch('/distance')
.then(response=>response.json())
.then(data=>{
if(data.distance>0){
distanceDiv.textContent='Distance: '+data.distance.toFixed(1)+' cm';
if(data.distance<20&&isAutonomous){
warning.style.display='block';
}else{
warning.style.display='none';
}
}else{
distanceDiv.textContent='Distance: -- cm';
warning.style.display='none';
}
});
}

setInterval(updateDistance,200);

document.addEventListener('touchstart',function(e){
for(let i=0;i<e.changedTouches.length;i++){
let touch=e.changedTouches[i];
if(isInside(leftJoy,touch)&&leftTouch===null){
leftTouch=touch.identifier;
leftY=updateStick(leftJoy,leftStick,touch.clientY);
startControlUpdates();
e.preventDefault();
}else if(isInside(rightJoy,touch)&&rightTouch===null){
rightTouch=touch.identifier;
rightY=updateStick(rightJoy,rightStick,touch.clientY);
startControlUpdates();
e.preventDefault();
}
}
});

document.addEventListener('touchmove',function(e){
for(let i=0;i<e.touches.length;i++){
let touch=e.touches[i];
if(touch.identifier===leftTouch){
leftY=updateStick(leftJoy,leftStick,touch.clientY);
e.preventDefault();
}else if(touch.identifier===rightTouch){
rightY=updateStick(rightJoy,rightStick,touch.clientY);
e.preventDefault();
}
}
});

document.addEventListener('touchend',function(e){
for(let i=0;i<e.changedTouches.length;i++){
let touch=e.changedTouches[i];
if(touch.identifier===leftTouch){
leftTouch=null;
resetStick(leftStick);
leftY=0;
sendControl();
if(rightTouch===null){
stopControlUpdates();
}
}else if(touch.identifier===rightTouch){
rightTouch=null;
resetStick(rightStick);
rightY=0;
sendControl();
if(leftTouch===null){
stopControlUpdates();
}
}
}
});

document.addEventListener('mousedown',function(e){
let rect;
rect=leftJoy.getBoundingClientRect();
if(e.clientX>=rect.left&&e.clientX<=rect.right&&e.clientY>=rect.top&&e.clientY<=rect.bottom){
leftTouch='mouse';
startControlUpdates();
}
rect=rightJoy.getBoundingClientRect();
if(e.clientX>=rect.left&&e.clientX<=rect.right&&e.clientY>=rect.top&&e.clientY<=rect.bottom){
rightTouch='mouse';
startControlUpdates();
}
});

document.addEventListener('mousemove',function(e){
if(leftTouch==='mouse'){
let rect=leftJoy.getBoundingClientRect();
if(e.clientX>=rect.left&&e.clientX<=rect.right&&e.clientY>=rect.top&&e.clientY<=rect.bottom){
leftY=updateStick(leftJoy,leftStick,e.clientY);
}
}
if(rightTouch==='mouse'){
let rect=rightJoy.getBoundingClientRect();
if(e.clientX>=rect.left&&e.clientX<=rect.right&&e.clientY>=rect.top&&e.clientY<=rect.bottom){
rightY=updateStick(rightJoy,rightStick,e.clientY);
}
}
});

document.addEventListener('mouseup',function(){
if(leftTouch==='mouse'){
leftTouch=null;
resetStick(leftStick);
leftY=0;
sendControl();
if(rightTouch===null){
stopControlUpdates();
}
}
if(rightTouch==='mouse'){
rightTouch=null;
resetStick(rightStick);
rightY=0;
sendControl();
if(leftTouch===null){
stopControlUpdates();
}
}
});
</script>
</body>
</html>
''')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/control')
def control():
    global last_control_time
    left_speed = int(request.args.get('left', 0))
    right_speed = int(request.args.get('right', 0))
    
    left_speed = max(-100, min(100, left_speed))
    right_speed = max(-100, min(100, right_speed))
    
    set_motor(IN1, IN2, pwm_a, left_speed, LEFT_MOTOR_CALIBRATION)
    set_motor(IN3, IN4, pwm_b, right_speed, RIGHT_MOTOR_CALIBRATION)
    
    last_control_time = time.time()
    
    return 'OK'

@app.route('/distance')
def distance():
    return jsonify({'distance': current_distance})

@app.route('/autonomous')
def autonomous():
    global autonomous_mode
    mode = request.args.get('mode', '0')
    autonomous_mode = (mode == '1')
    print(f"Autonomous mode: {'ON' if autonomous_mode else 'OFF'}")
    return 'OK'

if __name__ == '__main__':
    distance_thread = threading.Thread(target=distance_monitor, daemon=True)
    distance_thread.start()
    
    timeout_thread = threading.Thread(target=motor_timeout_monitor, daemon=True)
    timeout_thread.start()
    
    try:
        app.run(host='0.0.0.0', port=5000, threaded=True)
    except KeyboardInterrupt:
        camera.release()
        pwm_a.stop()
        pwm_b.stop()
        GPIO.cleanup()