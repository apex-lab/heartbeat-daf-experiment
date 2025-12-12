from psychopy import core
import u6 # installed by `pip install LabJackPython`

class EventChannel:

    def __init__(self, firstFound = True, serial = None):
        self.d = u6.U6(firstFound = firstFound, serial = serial)
        self.d.getCalibrationData()
        self.clock = core.Clock()
        self.clock.reset() # start time at zero
        self.set_value(0)

    def set_analog_output_in_bits(self, bit_value):
        '''
        Parameters
        -----------
        bit_value : int
            8-bit integer, i.e. 0-255
        '''
        assert(type(bit_value) is int)
        assert(bit_value <= 255)
        assert(bit_value >= 0)
        out = self.d.getFeedback(u6.DAC0_8(bit_value))
        return out

    def set_analog_output_as_voltage(self, v):
        '''
        Sets voltage on DAC0 channel of labjack U6.

        Parameters
        -----------
        v : float
            Output voltage in range 0-4.95 V
        '''
        assert(v >= 0)
        assert(v <= 4.95)
        b = self.d.voltageToDACBits(volts = v, dacNumber = 0, is16Bits = False)
        out = self.set_analog_output_in_bits(b)
        return out

    def set_value(self, value):
        '''
        Like set_analog_output_as_voltage, sets the output voltage of
        labjack's DAC0 channel, but it returns a timestamp instead of
        the labjack device feedback.

        Parameters
        -----------
        voltage : float
            Output voltage in range 0-4.95 V

        Returns
        -----------
        time : float
            Time in seconds since EventChannel initialization
        '''
        self.set_analog_output_as_voltage(value)
        return self.clock.getTime()

    def close(self):
        self.d.close()

    def __del__(self):
        self.close()
