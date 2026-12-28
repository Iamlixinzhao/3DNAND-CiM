#!/usr/bin/env python3
"""Exhaustive 2-bit sanity check of the full bit-pair probability recurrence."""
import itertools
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import ndtri

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent / "bias_sigma_study"))
from fast_solver import BETA, LAMBDA, VBL, VHIGH, VTH_H, VTH_L, sensed_on

IS=100e-9
N=2
Z=(-1.,1.)


def transition(s,g,vt):
    if not np.isfinite(s) or s>VBL:return math.inf
    u=g-vt-s
    if u<=0:return math.inf
    edge=.5*BETA*u*u*(1+LAMBDA*u)
    if IS>edge:
        d=(IS/(.5*BETA*u*u)-1)/LAMBDA
    else:
        lo,hi=0.,u
        for _ in range(48):
            d=(lo+hi)/2
            amp=BETA*(u*d-.5*d*d)*(1+LAMBDA*d)
            if amp<IS:lo=d
            else:hi=d
        d=(lo+hi)/2
    out=s+d
    return out if out<=VBL else math.inf


def check(v,sigma):
    def bit(s,z,bad):
        s=transition(s,v+sigma*z,VTH_H if bad else VTH_L)
        return transition(s,VHIGH,VTH_L if bad else VTH_H)

    @lru_cache(None)
    def q(n,h,s):
        if not np.isfinite(s) or s>VBL:return 0.
        if n==0:return float(h==0)
        result=0.
        if h<n:
            result+=(n-h)/n*sum(q(n-1,h,bit(s,z,False)) for z in Z)/len(Z)
        if h>0:
            result+=h/n*sum(q(n-1,h-1,bit(s,z,True)) for z in Z)/len(Z)
        return result

    rows=[]
    for h in range(N+1):
        outcomes=[]
        for bad in itertools.combinations(range(1,N+1),h):
            gates=np.array([v+sigma*np.array(z) for z in itertools.product(Z,repeat=N)])
            outcomes.extend(sensed_on(gates,set(bad),IS).tolist())
        direct=float(np.mean(outcomes))
        recur=q(N,h,0.)
        assert abs(direct-recur)<1e-12,(v,sigma,h,direct,recur)
        rows.append(dict(V0=v,sigma=sigma,h=h,enumerated_probability=direct,
                         recurrence_probability=recur,decisions=len(outcomes)))
    return rows


if __name__=="__main__":
    rows=[]
    for v,s in ((5.32,.015),(5.34,.030),(5.3956,.060),(5.465,.060)):
        rows.extend(check(v,s))
    eta=np.sqrt(2*IS/(BETA*(1+LAMBDA*VBL)))
    z=float(ndtri(.05**(1/128)))
    result=dict(scope="2-bit exhaustive check only; not 128-bit numerical optimization",
                comparisons=rows,all_match=True,
                gaussian_necessary_bound=dict(N=128,pmin=.05,eta_lambda_V=float(eta),
                    sigma_multiplier=z,V0_lower_at_sigma_0_06_V=float(VTH_H+eta+.06*z)))
    (ROOT / "full_bit_recurrence_sanity.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
