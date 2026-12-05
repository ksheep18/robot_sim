import time
import sys
import RPi.GPIO as GPIO
import paho.mqtt.client as mqtt
import json
import math

sys.path.insert(0, '../utilities')
import adc_utils
import pwm_utils

PHOTORESISTOR_CHANNEL = 0
SPEED = 0.5

# this callback runs once when the client connects with the broker
def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT broker with result code {rc}")
    print('Subscribing to topic ', sub_topic_name)
    client.subscribe(sub_topic_name)

# this callback runs whenever a message is received
def on_message(client, userdata, msg):
    # decode received msg and get button state and direction value
    data = json.loads(msg.payload.decode())
    
    # set current states
    global curr_button_state
    curr_button_state = data["button_state"]
    global curr_dir_value
    curr_dir_value = data["direction_value"]
    
def transmit(x, y, heading):
    # if heading is negative, add 360 to make it positive
    if heading < 0:
        display_heading = heading + 360
    else:
        display_heading = heading
    
    # create payload for x, y, and heading and publish to topic
    payload = {'x_position': x, 'y_position': y, 'heading': display_heading}
    client.publish(pub_topic_name, payload=json.dumps(payload), qos=0, retain=False)
    
def get_photoresistor_voltage():
    # read photoresistor value from ADC
    value = adc_utils.read_adc(PHOTORESISTOR_CHANNEL)
    # convert to voltage
    voltage = value / (4095 / 3.3)
    
    return voltage

# calculates heading in degrees from dir_val [-13, 13]
def calc_heading(dir_val):
    # 13 dir vals represent 135 degrees
    return dir_val * (135 / 13)

# calibrate the photoresistor
def calibrate():
    print("Calibrating...")

    # wait for user input (enter), read photoresistor voltage
    print("Calibrating darkest value...")
    input("Make maximum dark conditions (ie cover the photoresistor) and press enter.")
    v_dark = get_photoresistor_voltage()

    # wait for user input (enter), read photoresistor voltage
    print("Calibrating brightest value...")
    input("Make maximum bright conditions (ie shine a flashlight on the photoresistor) and press enter.")
    v_bright = get_photoresistor_voltage()

    return v_bright, v_dark

# setup GPIO board
GPIO.setmode(GPIO.BOARD)

# set up ADC for photoresistor reading
adc_utils.initialize_adc()

# if calibrate flag is set, calibrate photoresistor
if "--calibrate" or "-c" in sys.arv:
    phr_v_bright, phr_v_dark = calibrate()
else:
    # set defaults for photoresistor voltage range
    phr_v_bright = 0.5
    phr_v_dark = 2.8

# calculate photoresistor voltage range
phr_v_range = phr_v_dark - phr_v_bright

# create and initialize PWM for LED
light_pwm = pwm_utils.HW_PWM(2000)  # 2 kHz frequency
light_pwm.set_duty_cycle(0)  # start with LED off

# create button state and dir value
curr_button_state = None
curr_dir_value = None

# create topic names from cmd line args
robot_name = sys.argv[1] 
controller_name = sys.argv[2] 

pub_topic_name = robot_name + '/robot/position_update'
sub_topic_name = controller_name + '/remote_control/remote_control_update'

# initialize MQTT server
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect("broker.emqx.io", 1883, 60)
client.loop_start()

# initialize x, y, and heading values
x = 0.0
y = 0.0
heading = 0.0

try:
    # infinite loop
    while True:
        # if controller button is pressed
        if curr_button_state:
            # robot should be moving
            # update x, y, and heading values
            heading = calc_heading(curr_dir_value)
            
            x += (SPEED / 10) * math.cos(math.radians(heading))
            y += (SPEED / 10) * math.sin(math.radians(heading))
        
            # transmit new positions
            transmit(x, y, heading)
        
        # get new photoresistor voltage
        curr_photo_volt = get_photoresistor_voltage()
                
        # dim LED based on photoresistor voltage
        photo_percent = ((curr_photo_volt - phr_v_bright) / phr_v_range) * 100
        light_pwm.set_duty_cycle(photo_percent)

        # delay function (1 time every 10 sec)
        time.sleep(0.1)
        
# when ctrl+c is pressed
except KeyboardInterrupt:
    # print exit message and exit
    print('Got Keyboard Interrupt. Cleaning up and exiting')
    
    # cleanup the ADC and PWM
    adc_utils.cleanup()
    light_pwm.cleanup()
    
    # exit the program
    sys.exit()