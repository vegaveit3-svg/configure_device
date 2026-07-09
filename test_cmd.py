import serial
import serial.tools.list_ports
import time

try:
    s = serial.Serial()
    s.port = "COM15"
    s.baudrate = 9600
    s.timeout = 2
    s.dtr = False
    s.rts = False
    s.open()
    time.sleep(0.5)
    s.reset_input_buffer()
    
    commands = [b"?\n", b"AT\n", b"READ\n", b"DUMP\n", b"GET_DATA\r\n"]
    for cmd in commands:
        s.write(cmd)
        time.sleep(0.5)
        resp = s.read(1024)
        print(f"Cmd {cmd}: {resp.decode(errors='replace')}")
    
    s.close()
except Exception as e:
    print(f"Error: {e}")
