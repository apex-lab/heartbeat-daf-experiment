from util.audio import AuditoryFeedback
audio = AuditoryFeedback(driver = 'jack', heart_gain = 30.)
buffersize = audio.server.getBufferSize()
try:
	assert(buffersize == 128)
except:
	raise Exception('Audio buffer size is %d, not 128 as expected. \nYou probably did not start Jack from Ubuntu Studio Controls.'%buffersize)
input('Press ENTER when setup is complete.')
audio.stop()