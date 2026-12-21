"""Delayed fixed raw messages; learned receiver, capacity-matched own-history control."""
from contextlib import contextmanager
from pathlib import Path
import sys
import numpy as np
import torch
from torch import nn
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'goal_loss_pilot'))
import run_goal_loss as G
import adapter as AD
import actor as ACT
EP,C,CL,PL,DEV=G.EP,G.C,G.CL,G.PL,G.DEV
L=AD.LOCAL2_DIM;MESSAGE=4*L;WIDTH=L+MESSAGE
MODE=None;ZERO=False
BASE_GOAL=G.GR.GoalLossAdapter
BASE_CODE=G.GR.code_identity
FILES=(Path(__file__),HERE/'run_communication.py',HERE/'PROTOCOL.json')
LOADED={p.name:C.paths.sha_lf(p) for p in FILES}

def source():
 if {p.name:C.paths.sha_lf(p) for p in FILES}!=LOADED:raise RuntimeError('Communication code/protocol changed')
 p=C.paths.read_json(HERE/'PROTOCOL.json')
 if p['folds']!=['S2','S3'] or p['modes']!=['self','peer'] or p['arms']!=list(EP.ARMS) or p['seeds']!=list(range(5)) or p['cells']!=40 or p['penalty']!=5:raise RuntimeError('Protocol disagrees with implementation')
 return {'communication':LOADED,'base':BASE_CODE()}

class MessageMixin:
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs)
  if MODE not in ('self','peer'):raise RuntimeError('Message adapter requires a mode binding')
  self.message_mode=MODE;self.local=np.zeros((4,WIDTH),np.float32);self.message_cache=np.zeros((4,MESSAGE),np.float32);self.message_stamp=-1
 def __setstate__(self,state):
  if state['message_mode']!=MODE:raise RuntimeError('Resumed message mode differs')
  if hasattr(super(),'__setstate__'):super().__setstate__(state)
  else:self.__dict__.update(state)
 def reset(self,*args,**kwargs):
  self.message_cache=np.zeros((4,MESSAGE),np.float32);self.message_stamp=-1
  return super().reset(*args,**kwargs)
 def _build(self):
  super()._build()
  self.local[:,L:]=0 if ZERO or self.env.T!=self.message_stamp+1 else self.message_cache
 def step(self,actions):
  previous=self.local[:,:L].copy();self.message_stamp=int(self.env.T)
  payload=np.zeros((4,4,L),np.float32)
  for receiver in range(4):
   for sender in range(4):
    if receiver!=sender:payload[receiver,sender]=previous[sender if self.message_mode=='peer' else receiver]
  self.message_cache=payload.reshape(4,MESSAGE)
  return super().step(actions)
 def critic_input(self,centralised):
  local=self.local
  try:
   self.local=local[:,:L]
   return super().critic_input(centralised)
  finally:self.local=local

class MessageTraining(MessageMixin,BASE_GOAL):pass
class MessageEvaluation(MessageMixin,AD.Adapter):pass
class MessageDiagnostic(MessageMixin,EP.AR.DiagAdapter):pass

class MessageActor(ACT.TwoStreamGatedActor):
 def __init__(self):
  super().__init__(True)
  self.message_branch=nn.Sequential(nn.Linear(MESSAGE,32),nn.Tanh(),nn.Linear(32,6))
  nn.init.zeros_(self.message_branch[-1].weight);nn.init.zeros_(self.message_branch[-1].bias)
 def forward(self,local,h,mask,sighted,recent=None,return_gate=False):
  if local.shape[-1]!=WIDTH:raise ValueError('Actor message input width differs')
  base=super().forward(local[:,:L],h,mask,sighted,recent=recent,return_gate=return_gate)
  residual=self.message_branch(local[:,L:])
  return (base[0]+residual,base[1]) if return_gate else base+residual

def build_actor(fusion):
 if fusion!='gmu':raise ValueError('Communication pilot has Transformer history arms only')
 return MessageActor()

@contextmanager
def binding(fold,mode):
 global MODE,ZERO
 if fold not in ('S2','S3') or mode not in ('self','peer'):raise ValueError('Unknown fold/mode')
 home=C.paths.RESULTS/('goal_loss_transfer' if fold=='S2' else 'exploration_pilot')
 values=[(EP,'FOLD',fold),(EP,'ENCODER_HOME',home),(EP,'ENCODER_RECORDS',home/'encoders'),(EP,'ENCODER_TRAINED',home/'encoders_trained'),
  (EP.T,'LOCAL2_DIM',WIDTH),(EP.T,'build_actor',build_actor),(G.GR,'GoalLossAdapter',MessageTraining),
  (EP.EV,'Adapter',MessageEvaluation),(EP.AR,'DiagAdapter',MessageDiagnostic),
  (G.GR,'code_identity',lambda:{'communication':source(),'fold':fold,'mode':mode})]
 old=[(o,n,getattr(o,n)) for o,n,_ in values];previous=(MODE,ZERO);MODE,ZERO=mode,False
 for o,n,v in values:setattr(o,n,v)
 try:yield
 finally:
  for o,n,v in reversed(old):setattr(o,n,v)
  MODE,ZERO=previous
