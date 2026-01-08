import network
import time
from machine import Pin, ADC, PWM
import dht
from umqtt.simple import MQTTClient

# -----------------------
# MQTT Server Parameters
# -----------------------
MQTT_CLIENT_ID = "esp32-wokwi"
MQTT_BROKER    = "8c46cc89f2b5429696d94f42c2d6dc19.s1.eu.hivemq.cloud"
MQTT_PORT      = 8883
MQTT_USER      = "janela"
MQTT_PASSWORD  = "senha123"

MQTT_TOPIC_DATA = b"wokwi/janela"

# -----------------------
# Pinos e sensores
# -----------------------
LED_PIN = 14
LIGHT_SENSOR_PIN = 34
DHT_PIN = 15
SERVO_PIN = 32
BUTTON_PIN = 13

led = Pin(LED_PIN, Pin.OUT)
sensor = dht.DHT22(Pin(DHT_PIN))

light_sensor = ADC(Pin(LIGHT_SENSOR_PIN))
light_sensor.atten(ADC.ATTN_11DB)
light_sensor.width(ADC.WIDTH_12BIT)

servo = PWM(Pin(SERVO_PIN), freq=50)
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)


def set_servo_angle(angle):
    duty = int((angle / 180 * 102) + 26)
    servo.duty(duty)

# -----------------------
# Conexão WiFi
# -----------------------
print("Connecting to WiFi", end="")
sta_if = network.WLAN(network.STA_IF)
sta_if.active(True)
sta_if.connect("Wokwi-GUEST", "")
while not sta_if.isconnected():
    print(".", end="")
    time.sleep(0.1)
print(" Connected!")

# -----------------------
# Conexão MQTT (TLS)
# -----------------------
print("Connecting to MQTT server...")

client = MQTTClient(
    MQTT_CLIENT_ID,
    MQTT_BROKER,
    port=MQTT_PORT,
    user=MQTT_USER,
    password=MQTT_PASSWORD,
    ssl=True,
    ssl_params={"server_hostname": MQTT_BROKER}  # SNI obrigatório!
)

client.connect()
print("Connected!")

# -----------------------
# Loop principal
# -----------------------
while True:
    try:
        sensor.measure()
        temperatura = round(sensor.temperature(), 1)
        umidade = round(sensor.humidity(), 1)
        luminosidade = light_sensor.read()

        led.value(1 if umidade < 40 else 0)

        if umidade > 70 or luminosidade < 1000:
            set_servo_angle(0)
            status = "Fechada"
        else:
            set_servo_angle(90)
            status = "Aberta"

        data = {
            "comando": "DADOS",
            "temperatura": temperatura,
            "umidade": umidade,
            "luminosidade": luminosidade,
            "janela": status,
            "timestamp": time.localtime()
        }

        client.publish(MQTT_TOPIC_DATA, str(data))
        print("Enviado:", data)

        if button.value() == 0:
            aviso = {"comando": "GERAR_RELATORIO"}
            client.publish(MQTT_TOPIC_DATA, str(aviso))
            print("Enviado:", aviso)
            break

        time.sleep(5)

    except Exception as e:
        print("Erro:", e)
        time.sleep(5)
