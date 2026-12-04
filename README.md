# Purpose
This is an experiment to re-purpose a useless machine box kit that can be controlled either by a button and quick double hand-clapping.

# Hardware
- A collision switch (3 pins)
- A motor: The machine uses Kitronik's motor driver board for Raspberry Pi Pico: www.kitronik.co.uk/5331
The driver code is supplied 
- An LED
- A microphone or loudness sensor (I happen to have a leftover keyestudio unit from another project)
- A useless machine box purchased from an online retailer. 

# Components and Wiring
| Device | Pico connection | Other connection | Resistor needed? |
|---|---|---|---|
| Start button | GP1 | GND | No, internal pull-up is used |
| Collision switch | GP0 | GND | No, internal pull-up is used |
| Keyestudio microphone signal | GP26 | AO or S | No |
| Keyestudio microphone power | 3V3 OUT | VCC or + | No |
| Keyestudio microphone ground | GND | GND or − | No |
| Collision LED | GP27 | LED long leg/anode (+) | Yes, 220–330 Ω in series |
| LED ground | GND | LED short leg/cathode (−) | No |
| Motor 1 | Motor-driver output M1 | Motor terminals | Controlled through motor driver |
| Motor power | Motor-driver power input | Suitable battery supply | Do not power from a Pico GPIO |

**Note:** GP1 is physical pin 2 on the Raspberry Pi Pico; The board can have two motors. Only Motor is needed. Motor 2 is unused at the moment.

```
                         RASPBERRY PI PICO

Start button:
GP1  ------------------- button ------------------- GND
                         No resistor required

Collision switch:
GP0  ---------------- collision switch ------------ GND
                         No resistor required

Keyestudio microphone:
GP26 <------------------ AO or S
3V3  ------------------> VCC or +
GND  ------------------> GND or -

Collision LED:
GP27 ---- 220-330 ohm resistor ---- LED long leg (+)
GND  ------------------------------ LED short leg (-)

Motor:
Motor 1 <-------------- Kitronik Motor 1 output
Battery --------------> Kitronik motor power input
```

# Main code 
See [stubborn.py](https://github.com/icaruszhu/Stubborn-Machine/blob/main/stubborn.py),  which can be saved as `code.py` on the pico board.
Make sure the Kitronink's driver code is in the same directory. 
