from corrected_metrics import mttc,fpr,rrl,dus,asr
import pytest

def test_clock_and_history():
    e=[{'start':1,'end':6,'outcome':'compromise'},{'start':8,'end':10,'outcome':'capture'},{'start':8,'end':11,'outcome':'compromise'}]
    assert mttc(e,.9)==pytest.approx(3.6)
    assert mttc([], .9) is None

def test_alert_once():
    assert fpr([0,0,1],[.1,.8,.9])==50
    assert fpr([1],[.9]) is None
    with pytest.raises(ValueError):fpr([0],[])

def test_recovery():
    assert rrl([{'start':1,'end':3,'outcome':'restored'}],.9)==pytest.approx(1.8)
    assert rrl([], .9) is None

def test_dus():
    assert dus([0,1],[10,10],[1.6,0],[2,0])==pytest.approx(.08)
    assert dus([],[],[],[])==0

def test_asr():
    assert asr(10,6)==40
    assert asr(10,12)==-20
    assert asr(0,0) is None
