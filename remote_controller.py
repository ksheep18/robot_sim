import time
import sys
import RPi.GPIO as GPIO
import paho.mqtt.client as mqtt
import json

sys.path.insert(0, '../utilities')
import adc_utils
import pwm_utils

BUTTON_0_PIN = 16
POTENTIOMETER_CHANNEL = 1

# this callback runs once when the client connects with the broker
def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT broker with result code {rc}")
    print('Subscribing to topic ', sub_topic_name)
    client.subscribe(sub_topic_name)

# this callback runs whenever a message is received
def on_message(client, userdata, msg):
    # decode received msg and get x, y, and heading
    data = json.loads(msg.payload.decode())
    x = data["x_position"]
    y = data["y_position"]
    heading = data["heading"]
    
    # display received values to screen
    print(f"{x} {y} {heading}")

def transmit(button_level, direction_value):
    if button_level == GPIO.HIGH:
        button_state = True
    else:
        button_state = False
    
    # create payload for angle and button state and publish to topic
    payload = {'button_state': button_state, 'direction_value': direction_value}
    client.publish(pub_topic_name, payload=json.dumps(payload), qos=0, retain=False)

def get_direction_value():
   # read potentiometer value from ADC
    pot_value = adc_utils.read_adc(POTENTIOMETER_CHANNEL)
    
    # get angle values in range [-13, 13] 
    dir_value = ((pot_value // 152) - 13) * -1
    
    return dir_value

# setup GPIO board
GPIO.setmode(GPIO.BOARD)

# initialize button and prev_button_level
GPIO.setup(BUTTON_0_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
prev_button_level = GPIO.LOW

# set up ADC and get initial direction value
adc_utils.initialize_adc()
prev_dir_val = get_direction_value()

# create topic names from cmd line args
controller_name = sys.argv[1] 
robot_name = sys.argv[2] 

pub_topic_name = controller_name + '/remote_control/remote_control_update'
sub_topic_name = robot_name + '/robot/position_update'

# initialize MQTT server
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect("broker.emqx.io", 1883, 60)
client.loop_start()

try:
    # inifinte loop
    while True:
        # get current button level
        button_level = GPIO.input(BUTTON_0_PIN)
        
        if button_level == GPIO.HIGH:
            # button is pressed
            curr_dir_val = get_direction_value()
            
            # if button was just pressed or direction value has changed 
            if prev_button_level == GPIO.LOW or prev_dir_val != curr_dir_val:
                # transmit state and direction value
                transmit(button_level, curr_dir_val)
            
            # update dir value to current value for next iteration
            prev_dir_val = curr_dir_val
            
        # else means button level has to be low
        # if button was just released
        elif button_level == GPIO.LOW and prev_button_level == GPIO.HIGH:
            # need to transmit state and direction value
            curr_dir_value = get_direction_value()
            transmit(button_level, curr_dir_val)
            
            # update dir value to current value for next iteration
            prev_dir_val = curr_dir_value

        # update prev_button_level to current button level for next iteration
        prev_button_level = button_level

        # debouncing, delay function
        time.sleep(0.01)
        
# when ctrl+c is pressed
except KeyboardInterrupt:
    # print exit message
    print('Got Keyboard Interrupt. Cleaning up and exiting')
    
    #cleanup the ADC
    adc_utils.cleanup()
    
    # exit the program
    sys.exit()