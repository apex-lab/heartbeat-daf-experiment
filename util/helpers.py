from psychopy import visual, core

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
	assert(len(keys) == 2)
	msg += '''

	Press the leftmost key for for %s, or the key to its right for %s.
	'''%keys
	txt = TextStim(win, msg)
	txt.draw()
	win.flip()
	key_id, rt = resp_box.waitKeys(allowed = [1, 2])
	key_idx = key_id - 1 # convert to zero-indexed
	win.flip() # clear screen
	return dict(response = keys[key_idx])