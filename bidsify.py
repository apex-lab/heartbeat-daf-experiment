import bioread
import numpy as np
import pandas as pd
import os
import re
import json
import wave
import argparse
from pathlib import Path
import warnings

from mne_bids import BIDSPath
from bids import BIDSLayout

PHYSIO_DIR = 'heartbeat-daf'
LOG_DIR = 'logs'
BIDS_ROOT = 'bids_dataset'

sub_num = lambda f: int(re.findall(r'sub(\w+)\.acq', f)[0])

def convert_physio(sub, fpath, events):

    ## load physio data
    data = bioread.read(fpath)
    physio = dict(
        ecg = data.named_channels["ECG - ECG100C"].data,
        icg = data.named_channels["impedance - Magnitude, EBI100C"].data,
        stethescope = data.named_channels["stethescope - TSD108 - Physiological So"].data,
        trigger = data.named_channels["event - Custom, AMI / HLT - A 4"].data
    )
    physio = pd.DataFrame(physio)
    fs = data.named_channels["ECG - ECG100C"].samples_per_second
    physio.insert(0, 'timestamp', np.arange(physio.shape[0]) / fs)

    ## align events with physio data
    del events['uncertainty'] # empty column
    trigger = physio.trigger.to_numpy()
    trigger = np.round(trigger)
    baseline_starts = physio.timestamp[np.where((trigger == 1) & (np.roll(trigger, 1) == 0))[0]].to_numpy()
    if sub == 10: # trigger dropped due to AcqKnowledge error
        baseline_starts = np.insert(baseline_starts, 71, np.nan)
    trial_starts = np.where(np.isin(trigger, [2, 3]) & (np.roll(trigger, 1) == 1))[0]
    conds = trigger[trial_starts + 5] # + 5 samps to skip 1->2->3 transition
    trial_starts = physio.timestamp[trial_starts].to_numpy()
    trial_ends = physio.timestamp[np.where(np.isin(np.roll(trigger, 1), [2, 3]) & np.isin(trigger, [0, 1]))[0]].to_numpy()
    # check that all events are accounted for
    assert(baseline_starts.size == trial_starts.size)
    assert(baseline_starts.size == trial_ends.size)
    assert(baseline_starts.size == events.trial.unique().size)
    # check that conditions in event log match triggers in recording
    delays = events[events.event == 'heartbeat'].delay
    assert(np.all(delays[conds == 2] == 0))
    assert(np.all(delays[conds == 3] == 0.05))
    # fix an anamoly
    if sub == 10: # remove timing information for trials affected by
        baseline_starts[70:72] = np.nan # the ~35s segment that
        trial_starts[70:72] = np.nan # AcqKnowledge randomly dropped
        trial_ends[70:72] = np.nan
    # replace timing information in event file with recorded triggers
    trial_durs = trial_ends - trial_starts
    baseline_durs = trial_starts - baseline_starts
    events.loc[events.event == 'baseline', 'onset'] = baseline_starts
    events.loc[events.event == 'baseline', 'duration'] = baseline_durs
    events.loc[events.event == 'heartbeat', 'onset'] = trial_starts
    events.loc[events.event == 'heartbeat', 'duration'] = trial_durs

    ## make physio sidecar
    info = dict()
    info['SamplingFrequency'] = fs
    info['StartTime'] = physio.timestamp.iloc[0]
    info['Columns'] = physio.columns.tolist()
    info['PhysioType'] = 'generic'
    info['Manufacturer'] = 'Biopac'
    info['ManufacturersModelName'] = 'MP150'
    info['SoftwareVersions'] = 'AcqKnowledge'
    info['line_freq'] = 60.
    info['timestamp'] = dict(
        Description = 'Time elapsed since start of recording, disregarding any discontinuities if present (see participants.tsv)',
        Units = 'seconds'
    )
    info['ecg'] = dict(
        Description = 'Lead II electrocardiogram measurement collected with ECG100C module',
        Units = data.named_channels["ECG - ECG100C"].units,
        low_cutoff = 0.5,
        high_cutoff = 35.,
        notch = 60.,
        gain = 1000.
    )
    info['icg'] = dict(
        Description = 'Thoracic impedance magnitude (Zo) collected with EBI100C module, with inner spot electrodes on jugular notch & xiphoid process and outer electrodes on spine',
        Units = data.named_channels["impedance - Magnitude, EBI100C"].units,
        low_cutoff = 'n/a',
        high_cutoff = 10.,
        carrier_freq_kHz = 50.,
        magnitude_range_OhmPerVolt = 5.
    )
    info['stethescope'] = dict(
        Description = 'Heart sounds recorded using DA100C module and Biopac TSD108 contact microphone as stethescope, placed on Aortic auscultation area (right 2nd ICS)',
        Units = data.named_channels["stethescope - TSD108 - Physiological So"].units,
        low_cutoff = .05,
        high_cutoff = 300.,
        notch = 'n/a',
        gain = 50.
    )
    info['trigger'] = dict(
        Description = 'Voltage from LabJack U6 communicated event timing information from experiment control computer. Voltage was set to 1 during baseline periods, 2 during synchrony trials, and 3 during delay trials; set to 0 otherwise.',
        Units = data.named_channels["event - Custom, AMI / HLT - A 4"].units
    )
    ## make events sidecar
    ev_info = dict()
    ev_info['trial'] = dict(
        Description = 'The trial number event is associated with'
    )
    ev_info['event'] = dict(
        Description = "The type of event. During 'baseline', participant hears pink noise. During 'heartbeat', the participant hears their own heart sounds."
    )
    ev_info['delay'] = dict(
        Description = "The added delay with which participants' heart sounds are played back to them on this trial. Note that there is an intrinsic hardware delay of about 8ms in addition to this imposed delay."
    )
    ev_info['response'] = dict(
        Description = 'Participants were asked, after each trial, to judge whether heart sounds were synchronous or delayed relative to their actual heartbeat.'
    )

    ## finally, save
    bids_path = BIDSPath(
        root = BIDS_ROOT,
        subject = str(sub),
        datatype = 'beh',
        task = 'heartbeatDiscrimination',
        suffix = 'physio',
        extension = '.tsv.gz',
        check = False # or will get mad about 'func' type b/c it's expecting EEG
    )
    bids_path.mkdir()
    f = str(bids_path.fpath)
    physio.to_csv(f, sep = '\t', index = False, header = False, na_rep = 'n/a', compression = 'gzip')
    # write sidecar file with metadata
    json_fpath = f.replace('tsv.gz', 'json')
    json_f = open(json_fpath, 'w')
    json.dump(info, json_f, indent = 4)
    json_f.close()
    # write events
    events_fpath = f.replace('_physio.tsv.gz', '_events.tsv')
    events.to_csv(events_fpath, sep = '\t', index = False, na_rep = 'n/a')
    # also save column definitions for events file
    info_fpath = events_fpath.replace('tsv', 'json')
    json_f = open(info_fpath, 'w')
    json.dump(ev_info, json_f, indent = 4)
    json_f.close()

def main():
    layout = BIDSLayout(LOG_DIR, validate = False)
    fnames = [f for f in os.listdir(PHYSIO_DIR) if '.acq' in f]
    fnames.sort(key = sub_num)
    for f in fnames:
        sub = sub_num(f)
        print('Starting sub-%d...'%sub)
        fpath = os.path.join(PHYSIO_DIR, f)
        events = layout.get(subject = '%02d'%sub)[0].get_df()
        try:
            convert_physio(sub, fpath, events)
        except:
            raise Exception('Failed on sub-%d!'%sub)
        print('Done with sub-%d.'%sub)

if __name__ == '__main__':
    main()
