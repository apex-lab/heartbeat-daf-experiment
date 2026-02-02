from psychopy import visual, core

TEXT_SIZE = .1

def draw_fixation_cross(win):
	'''
	Displays a standalone fixation cross.

	Arguments
	---------
	win : psychopy.visual.Window
	'''
	cross = visual.TextStim(win, '+')
	cross.draw()
	win.flip()


def collect_response(win, resp_box, msg, keys):
	'''
	Arguments
	----------
	win : psychopy.visual.Window
	resp_box : util.cedrus.RBx20 or similar interface
	msg : str 
		Question to ask participant 
	keys : list of str
		Two response options

	Returns
	--------
	resp : dict
		Dictionary containing str-format response
	'''
	assert(len(keys) <= 2)
	if len(keys) == 2:
		msg += '''

		Press the leftmost key for %s, 
		or the key to its right for %s.
		'''%(keys[0], keys[1])
	elif len(keys) == 1:
		msg += '''

		Press the leftmost key to %s.
		'''%(keys[0])
	txt = visual.TextStim(win, msg, height = TEXT_SIZE, wrapWidth = 2)
	txt.draw()
	win.flip()
	if len(keys) == 2: 
		key_id, rt = resp_box.waitKeys(allowed = [1, 2])
	elif len(keys) == 1: 
		key_id, rt = resp_box.waitKeys(allowed = [1])
	key_idx = key_id - 1 # convert to zero-indexed
	win.flip() # clear screen
	return dict(response = keys[key_idx])

def _present_instruction(win, resp_box, msg):
	collect_response(win, resp_box, msg, ['continue'])

def present_instructions(win, resp_box):
	msg = '''
	Thank you for participating in our study. 

	Please read the following instructions carefully.
	'''
	_present_instruction(win, resp_box, msg)
	msg = '''
	In each trial of this experiment, you will hear
	noise for ~10 seconds followed by the sounds 
	of your own heart for ~20 seconds.
	'''
	_present_instruction(win, resp_box, msg)
	msg = '''
	The heart sounds will be played back to you either in
	real time or with a short delay. 

	You will be asked to discriminate, after each trial, 
	whether the heart sounds you hear are synchronous or delayed.

	The screen will indicate which keys on the response pad to
	use when reporting your discrimination judgment.
	'''
	_present_instruction(win, resp_box, msg)
	msg = '''
	This discrimination is quite difficult, and many 
	people end up guessing on most trials.

	That is okay. We would rather you guess than cheat!
	Please try to make this discrimination without, 
	for example, feeling your pulse with your finger. 
	'''
	_present_instruction(win, resp_box, msg)
	msg = '''
	Please try to stay as still as possible while sound is playing.
	Body movements can corrupt the physiological signals we are recording.

	If you need to adjust your position, you may do so whenever
	there is not any sound playing over your headphones.  
	'''
	_present_instruction(win, resp_box, msg)
	msg = '''
	Please let the experimenter know if you have 
	any questions at this time. 
	'''
	_present_instruction(win, resp_box, msg)
	msg = '''
	After this screen, the first trial will begin. 

	Please proceed when you are ready to begin the experiment.
	'''
	_present_instruction(win, resp_box, msg)