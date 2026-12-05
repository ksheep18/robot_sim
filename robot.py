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
    else: display_heading = heading
    
    # create payload for x, y, and heading and publish to topic
    payload = {'x_position': x, 'y_position': y, 'heading': display_heading}
    client.publish(pub_topic_name, payload=json.dumps(payload), qos=0, retain=False)
    
def get_photoresistor_voltage():
    # read photoresistor value from ADC
    value = adc_utils.read_adc(PHOTORESISTOR_CHANNEL)
    # convert to voltage
    voltage = value / (4095 / 3.3)
    
    return voltage

# calculates headaing in degrees from dir_val [-13, 13]
def calc_heading(dir_val):
    return dir_val * (135 / 13)

# setup GPIO board
GPIO.setmode(GPIO.BOARD)

# create button state and dir value
curr_button_state = None
curr_dir_value = None

# create and initalize PWM for LED
light_pwm = pwm_utils.HW_PWM(2000)  # 2 kHz frequency
light_pwm.set_duty_cycle(0)  # start with LED off

# set up ADC for photoresistor reading
adc_utils.initialize_adc()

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
    # inifinte loop
    while True:
        # if controller button is pressed
        if curr_button_state == True:
            # robot should be moving
            # update x, y, and heading values
            heading = calc_heading(curr_dir_value)
            
            x += (SPEED / 10) * math.cos(math.radians(heading))
            y += (SPEED / 10) * math.sin(math.radians(heading))
        
            # transmit new positions
            transmit(x, y, heading)
        
        # get new photoresistor voltage
        curr_photo_volt = get_photoresistor_voltage()
                
        # turn LED on or off depending on photoresistor voltage
        # if the current voltage is greater than 1.65V, turn off LED
        if curr_photo_volt > 1.65: 
            light_pwm.set_duty_cycle(0)  # turn off LED
        # otherwise turn on the LED
        else:
            light_pwm.set_duty_cycle(100)  # turn on LED
            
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