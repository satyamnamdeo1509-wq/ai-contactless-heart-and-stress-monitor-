import numpy as np

from heart_platform.physiology.rppg import estimate_hr


def test_estimator_rejects_short_signal():
    assert estimate_hr([0, 1], [[100, 80, 65],[101, 82, 65]])['status'] == 'insufficient_samples'


def test_estimator_handles_clean_synthetic_pulse():
    t=np.arange(0, 32, 1/30)
    f=1.2  # 72 BPM
    wave=np.sin(2*np.pi*f*t)
    rgb=np.column_stack([120+0.6*wave,90+1.6*wave,68+0.2*wave])
    result=estimate_hr(t,rgb)
    assert result['status']=='experimental_estimate',result
    assert abs(result['hr_bpm']-72) < 3,result


def test_bad_time_order_is_rejected():
    t=np.arange(0,32,1/30)
    rgb=np.ones((len(t),3))*90
    t[-1]=1
    assert estimate_hr(t,rgb)['status']=='insufficient_duration_or_bad_timestamps'
