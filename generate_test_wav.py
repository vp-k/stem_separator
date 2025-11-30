import wave
import math
import struct

sample_rate = 44100
duration = 1.0 # seconds
frequency = 440.0 # Hz

with wave.open('test.wav', 'w') as obj:
    obj.setnchannels(1) # mono
    obj.setsampwidth(2) # 2 bytes per sample
    obj.setframerate(sample_rate)
    
    for i in range(int(sample_rate * duration)):
        value = int(32767.0 * math.sin(2.0 * math.pi * frequency * i / sample_rate))
        data = struct.pack('<h', value)
        obj.writeframesraw(data)
