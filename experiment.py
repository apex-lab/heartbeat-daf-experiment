from psychopy import visual, core
import numpy as np
import os

from util.audio import AuditoryFeedback
from util.labjack import EventChannel
from util.logging import TSVLogger
from util.cedrus import RBx20
from util.helpers import (
	draw_fixation_cross, 
	collect_response,
	present_instructions
	)


TRIALS_PER_COND = 50
MIN_BASELINE_DUR = 10.
TRIAL_DUR = 20. 
TRIAL_PADDING_MAX = 1. # padding of baseline duration

TIME_BETWEEN_TRIALS = .5

# NOTE: volume units not comparable across heart and noise
NOISE_GAIN = .05 # volume of pink noise during baseline
HEART_GAIN = 30. # volume of heart sound playback
DELAY = .050 # audio delay on delay trials, in seconds

SCREEN_SIZE = (1920, 1080)
CEDRUS_BOX_SERIAL_NUM = 'FTDKOH6W'
LOG_FIELDS = [
	'onset', 'duration',
	'trial', 'event',
	'delay',
	'response', 'uncertainty'
	]


def trial(trial_num, delay, win, audio, resp_box, event_chan, log):
	'''
	This function runs a single trial of the experiment. First, pink
	noise plays for a baseline period that's as long as the actual trial.
	The pink noise is meant to ensure people can't faintly hear the sound
	of their own heart in the buildup to the audio playback. Next, the
	participants' heart sound is played to them either in (very nearly)
	realtime or with a delay. Participants are then asked to judge
	whether the heart sounds were synchronous or delayed realtive to
	their actual heartbeat.

	Parameters
	-------------
	trial_num : int
	delay : float
		The delay between auditory playback of heartbeat sounds and
		the actual heartbeat for this trial. This should be 0 in
		synchronous condition and nonzero in delay condition(s).
	win : psychopy.visual.Window
	audio : util.audio.AuditoryFeedback
		Controller for the realtime audio. At trial start (i.e. when input),
		this should have both the gain of both heart sounds and pink noise
		set to zero, such that no sounds is yet playing to the participant.
	resp_box : util.cedrus.RBx20
		Response pad for collecting participant responses. Code could easily
		be modified to use other response devices, like a keyboard. But the
		sound booth our participants will be in is very small, so we'll give
		them a small button pad that sits on their leg.
	event_chan : util.labjack.EventChannel
		This object controls a voltage recorded by the electrophysiology
		amplifier, which is used to mark event times in the recording.
		We used an analog channel on a labjack U6 device for this.
	log : util.logging.TSVLogger
		Object that records trial metadata in a BIDS-like .tsv file.
	'''
	# setup
	audio.set_delay(delay)
	rng = np.random.default_rng(trial_num) # slightly vary duration per trial
	padding = rng.uniform(0, TRIAL_PADDING_MAX)
	# start pre-trial baseline interval with pink noise
	draw_fixation_cross(win)
	t0 = event_chan.set_value(1.)
	audio.set_noise_gain(NOISE_GAIN)
	core.wait(MIN_BASELINE_DUR + padding)
	# now begin heart sound playback
	ev_code = 2. if delay == 0. else 3.
	t1 = event_chan.set_value(ev_code)
	audio.set_noise_gain(0.)
	audio.set_heart_gain(HEART_GAIN)
	core.wait(TRIAL_DUR)
	# stop trial
	event_chan.set_value(0.)
	audio.set_heart_gain(0.)
	# record participant judgment of synchrony & metadata
	msg = 'Were the heart sounds synchronous to your heartbeat, or delayed?'
	keys = ['synchronous', 'delayed'] # response options
	resp = collect_response(win, resp_box, msg, keys)
	log.write(
		onset = t0, duration = MIN_BASELINE_DUR + padding, delay = delay,
		trial = trial_num, event = 'baseline'
		)
	log.write(
		onset = t1, duration = TRIAL_DUR, delay = delay,
		trial = trial_num, event = 'heartbeat',
		**resp # include participant response fields
		)
	return None # end of trial



## Setup
# first, experimenter inputs subject identifier from Terminal
sub_num = int(input("Enter subject number: "))
sub_id = '%02d'%sub_num # string-formatted subject ID
# then we initialize helper objects
log = TSVLogger(
	sub_id, 'heartbeatDiscrimination',
	LOG_FIELDS, dir = 'logs' # raises exception is subject exists already
	)
win = visual.Window(
    size = SCREEN_SIZE,
    units = 'norm',
    screen = -1,
    allowGUI = False
    )
resp_box = RBx20(serial_num = CEDRUS_BOX_SERIAL_NUM)
event_chan = EventChannel()
audio = AuditoryFeedback(driver = 'jack', heart_gain = 0., noise_gain = 0.)


## Pseudo-randomly assign trials to conditions
rng = np.random.default_rng(sub_num)
conditions = TRIALS_PER_COND*['synchronous'] + TRIALS_PER_COND*['delayed']
rng.shuffle(conditions)

present_instructions(win, resp_box)

## Run experiment
for i, condition in enumerate(conditions):
	trial_num = i + 1 # so that trial numbers start with 1, not zero
	if condition == 'synchronous':
		delay = 0.
	else:
		delay = DELAY
	core.wait(TIME_BETWEEN_TRIALS)
	trial(trial_num, delay, win, audio, resp_box, event_chan, log)

# clean up and end experiment
event_chan.close()
log.close()
audio.stop()
win.close()
