"""Explicitly equivalent reconstruction on top of SHA-verified author simulator."""
import numpy as np
from smartgrid_env import SmartGridCyberEnv,BENIGN,COMPROMISED,DECEPTIVE,QUARANTINED,safe_float
from corrected_metrics import mttc,fpr,rrl,dus
class CorrectedEnv(SmartGridCyberEnv):
    def __init__(self,*args,train_stats,dt,record=False,gan_original=None,gan_inject=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.feature_means,self.feature_stds=train_stats
        self.dt=dt;self.record=record;self.gan_original=gan_original;self.gan_inject=gan_inject;self.policy_alert=None
        self.traffic_rng=np.random.default_rng(self.seed+700001);self.gan_rng=np.random.default_rng(self.seed+800001)
        self.flow_rows=[r for _,r in self.dataset.iterrows()];self.tape=None;self._cached_step=None
        self.weights=np.array([self.graph.nodes[j]['vulnerability'] for j in range(self.node_count)])
        self.criticality=np.array([self.graph.nodes[j]['criticality'] for j in range(self.node_count)])
    def reset(self):
        self.attack_events=[];self.recovery_events=[];self.pending={};self.disruptions={};self.step_events=[];self.decoy_events=[]
        self.active_steps=np.zeros(self.node_count,dtype=int);self.interactions=np.zeros(self.node_count,dtype=int);self.confidence_sum=np.zeros(self.node_count)
        self.prev_active=np.zeros(self.node_count,dtype=bool);self._interaction=None;self._cached_step=None
        self.tape=self.traffic_rng.integers(len(self.flow_rows),size=self.max_steps+1)
        return super().reset()
    def _current_flow(self):
        if self._cached_step==self.step_id:return self._cached_row
        row=self.flow_rows[int(self.tape[min(self.step_id,self.max_steps)])]
        if self.gan_inject and self.use_gan and int(row['label'])==1:
            counts=np.bincount(self.node_states,minlength=4)/self.node_count;p=counts[counts>0];h=float(-np.sum(p*np.log(p))/np.log(4));g=self.config['gan']
            if self.gan_rng.random()<g['max_attack_injection_rate']*(1-np.exp(-g['entropy_sensitivity']*h)):
                row=row.copy();row.loc[self.feature_cols]=self.gan_original[self.gan_rng.integers(len(self.gan_original))]
        self._cached_step=self.step_id;self._cached_row=row;return row
    def _estimate_threat_score(self,row):
        keys=['payload_anomaly_score','attack_pressure','protocol_entropy','payload_entropy','recent_alert_density','lateral_scan_score','dos_burst_score','spoofing_consistency_gap','covert_channel_score','telemetry_deviation']
        return float(np.clip(np.mean([safe_float(row.get(k,0)) for k in keys]),0,1))
    def _estimate_detection_score(self,row,action_name,threat_score):
        return float(self.policy_alert) if self.policy_alert is not None else super()._estimate_detection_score(row,action_name,threat_score)
    def _apply_action(self,action_name,source_node,target_node,threat_score,is_attack):
        before=self.node_states.copy();start=self.compromise_start_time.copy()
        result=super()._apply_action(action_name,source_node,target_node,threat_score,False)
        mask=(before==COMPROMISED)&(self.node_states==DECEPTIVE);self.node_states[mask]=COMPROMISED;self.compromise_start_time[mask]=start[mask]
        return result
    def _rotate_decoys(self):
        before=self.node_states.copy();start=self.compromise_start_time.copy();super()._rotate_decoys()
        mask=(before==COMPROMISED)&(self.node_states==DECEPTIVE);self.node_states[mask]=COMPROMISED;self.compromise_start_time[mask]=start[mask]
    def _propagate_attack(self,source_node,target_node,attack_type,threat_score,action_effect):
        key=(int(source_node),int(target_node),str(attack_type));end=self.step_id+1;target=int(target_node);before=self.node_states.copy()
        start=self.pending.setdefault(key,self.step_id)
        decoys=np.flatnonzero(before==DECEPTIVE);n=len(decoys)
        p_direct=float(np.clip(.55+self.deception_level*.35+threat_score*.10,0,.98)) if target in decoys else 0.
        attraction=float(np.clip(.20+self.deception_level*.55+(n/self.node_count)*.45,0,.85));p_redirect=(1-p_direct)*attraction*.45/n if n else 0.
        success,capture=super()._propagate_attack(source_node,target_node,attack_type,threat_score,action_effect)
        if capture:
            j=int(self.memory_bank[-1]['target']);self._interaction=(j,(p_direct if j==target else 0)+p_redirect)
        elif target in decoys:self._interaction=(target,p_direct+p_redirect)
        if success or capture or before[target]==QUARANTINED:
            self.attack_events.append({'source':key[0],'target':target,'attack_type':key[2],'start':start,'end':end,'outcome':'compromise' if success else 'capture' if capture else 'blocked','new_compromise':bool(success and before[target]!=COMPROMISED)})
            self.pending.pop(key,None)
        if success and before[target]!=COMPROMISED and self.criticality[target]>.70:self.disruptions.setdefault(target,end)
        return success,capture
    def step(self,action):
        self._interaction=None;step=self.step_id
        state,reward,done,info=super().step(action)
        for node,start in list(self.disruptions.items()):
            if self.node_states[node]==BENIGN:
                self.recovery_events.append({'node':int(node),'start':start,'end':self.step_id,'outcome':'restored'});del self.disruptions[node]
        active=self.node_states==DECEPTIVE;new=active&~self.prev_active
        self.active_steps[new]=0;self.interactions[new]=0;self.confidence_sum[new]=0;self.active_steps[active]+=1
        if self._interaction is not None:
            j,p=self._interaction
            if active[j]:self.interactions[j]+=1;self.confidence_sum[j]+=p
            if self.record:self.decoy_events.append({'cycle':self.step_id,'node':j,'confidence_proxy':p,'active_after_cycle':bool(active[j])})
        self.prev_active=active.copy();y=self.attack_labels[-1];s=self.attack_confidence_scores[-1]
        if self.record:self.step_events.append({'cycle':self.step_id,'traffic_id':int(self.flow_rows[int(self.tape[step])]['timestamp_id']),'label':int(y),'alert':float(s),'action':info['action'],'node_states':self.node_states.tolist(),'reward':float(reward)})
        self.policy_alert=None;return state,reward,done,info
    def measure_dus(self):return dus(np.flatnonzero(self.node_states==DECEPTIVE),self.active_steps,self.confidence_sum,self.interactions)
    def exposure(self):return float(self.weights[(self.node_states==BENIGN)|(self.node_states==COMPROMISED)].sum())
    def metrics_corrected(self):
        return {'MTTC':mttc(self.attack_events,self.dt),'FPR':fpr(self.attack_labels,self.attack_confidence_scores),'RRL':rrl(self.recovery_events,self.dt),'DUS':self.measure_dus(),'exposure':self.exposure(),'successful_attacks':sum(e['outcome']=='compromise' for e in self.attack_events),'open_attacks':len(self.pending),'restored_critical_services':len(self.recovery_events),'unrestored_critical_services':len(self.disruptions),'steps':self.step_id,'seconds':self.step_id*self.dt}
