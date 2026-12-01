"""New, synthetic controls demonstrations; not recovered historical project code."""
from __future__ import annotations
import csv
import hashlib
import json
import math
import platform
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import numpy as np
from motor_surrogate import run_motor_surrogate

ROOT = Path(__file__).resolve().parents[1]


def plant_rhs(state, command, load, omega=4.0, damping=0.7):
    """Normalized second-order position model: y''+2*z*w*y'+w²*y=w²*(u-load)."""
    y, v = state
    return np.array([v, omega**2 * (command - load - y) - 2*damping*omega*v])


def rk4(state, command, load, dt):
    k1=plant_rhs(state,command,load)
    k2=plant_rhs(state+dt*k1/2,command,load)
    k3=plant_rhs(state+dt*k2/2,command,load)
    k4=plant_rhs(state+dt*k3,command,load)
    return state+dt*(k1+2*k2+2*k3+k4)/6


def simulate(kp=1.8, ki=1.2, kd=0.22, dt=0.01, duration=18.0, scenario='nominal'):
    """Sampled PID with derivative-on-measurement and conditional integration."""
    if dt <= 0 or duration <= dt:
        raise ValueError('Require 0 < dt < duration')
    if scenario not in ('nominal','load_step','sensor_bias','actuator_loss'):
        raise ValueError('Unknown scenario')
    time=np.arange(round(duration/dt)+1)*dt
    state=np.zeros(2); integral=0.0; prev_measured=0.0; deriv=0.0
    rows=[]; saturation=1.5; tau=0.05
    for t in time:
        target=float(t>=1.0)
        load=0.2 if scenario=='load_step' and t>=9 else 0.0
        bias=0.1 if scenario=='sensor_bias' and t>=9 else 0.0
        gain=0.65 if scenario=='actuator_loss' and t>=9 else 1.0
        measured=state[0]+bias
        raw_deriv=(measured-prev_measured)/dt
        deriv += dt/(tau+dt)*(raw_deriv-deriv)
        error=target-measured
        proposed=integral+error*dt
        raw=kp*error+ki*proposed-kd*deriv
        # Integrate while unsaturated, or when the error unwinds saturation.
        if abs(raw)<=saturation or (raw>saturation and error<0) or (raw<-saturation and error>0):
            integral=proposed
        command=float(np.clip(kp*error+ki*integral-kd*deriv,-saturation,saturation))
        rows.append([t,target,state[0],measured,command,load,gain])
        state=rk4(state,command*gain,load,dt)
        prev_measured=measured
    return np.asarray(rows)


def metrics(data):
    t,ref,y,measured,u,load,gain=data.T
    mask=t>=1; e=ref[mask]-y[mask]
    outside=np.flatnonzero(np.abs(e)>0.02)
    settling=None
    if len(outside)==0:
        settling=0.0
    elif outside[-1] < len(e)-1:
        settling=float(t[mask][outside[-1]+1]-1)
    tail=t>=t[-1]-2.0
    return {
        'overshoot_percent':float(max(0,np.max(y[mask])-1)*100),
        'settling_time_2pct_s':settling,
        'integral_absolute_error':float(np.trapezoid(np.abs(e),t[mask]) if hasattr(np,'trapezoid') else np.trapz(np.abs(e),t[mask])),
        'final_mean_tracking_error':float(np.mean(ref[tail]-y[tail])),
        'final_mean_sensor_error':float(np.mean(ref[tail]-measured[tail])),
        'saturation_fraction':float(np.mean(np.abs(u[mask])>=1.5-1e-9)),
    }


def nonlinear_reference(points):
    """Static normalized equilibrium y+0.25*y³=u-load; monotone bisection."""
    points=np.asarray(points); target=points[:,0]-points[:,1]
    low=np.full(len(points),-3.0);high=np.full(len(points),3.0)
    for _ in range(64):
        mid=(low+high)/2
        below=mid+0.25*mid**3 < target
        low=np.where(below,mid,low);high=np.where(below,high,mid)
    return (low+high)/2


def kernel(x,z):
    scale=np.array([0.9,0.4])
    sq=np.sum(((x[:,None,:]-z[None,:,:])/scale)**2,axis=2)
    return np.exp(-0.5*sq)


def gp_predict(train_x,train_y,test_x):
    """Exact GP, zero mean, fixed RBF kernel; no hyperparameter optimization."""
    k=kernel(train_x,train_x)+1e-6*np.eye(len(train_x))
    chol=np.linalg.cholesky(k)
    alpha=np.linalg.solve(chol.T,np.linalg.solve(chol,train_y))
    cross=kernel(train_x,test_x)
    mean=cross.T@alpha
    v=np.linalg.solve(chol,cross)
    variance=np.maximum(0.0,1.0-np.sum(v*v,axis=0))
    return mean,np.sqrt(variance)


def csv_write(path,columns,rows):
    with path.open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(columns);writer.writerows(rows)


def chart(path,title,x,series,xlabel='Time (s)',ylabel='Normalized value'):
    """Dependency-light SVG line chart with labels, axes and legend."""
    w,h=900,460;left,right,top,bottom=78,30,70,85
    lo=min(float(np.min(v)) for _,v in series);hi=max(float(np.max(v)) for _,v in series)
    pad=max((hi-lo)*0.08,0.04);lo-=pad;hi+=pad
    xmin,xmax=float(np.min(x)),float(np.max(x))
    if xmax<=xmin: raise ValueError('Chart requires a nonzero x range')
    sx=lambda z:left+(float(z)-xmin)/(xmax-xmin)*(w-left-right)
    sy=lambda z:h-bottom-(float(z)-lo)/(hi-lo)*(h-top-bottom)
    pieces=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
      '<rect width="100%" height="100%" fill="#FBFCFD"/>',
      f'<text x="{left}" y="32" font-family="sans-serif" font-size="20" fill="#172D49">{escape(title)}</text>']
    for i in range(6):
        val=lo+(hi-lo)*i/5;y=sy(val);xx=xmin+(xmax-xmin)*i/5
        pieces += [f'<path d="M{left},{y} H{w-right}" stroke="#dce3ea"/>',
          f'<text x="{left-10}" y="{y+4}" text-anchor="end" font-family="sans-serif" font-size="12">{val:.2f}</text>',
          f'<text x="{sx(xx)}" y="{h-bottom+22}" text-anchor="middle" font-family="sans-serif" font-size="12">{xx:.1f}</text>']
    colors=['#172D49','#28789C','#BD6B1B','#6B5285']
    for i,(label,values) in enumerate(series):
        color=colors[i%len(colors)]
        points=' '.join(f'{sx(a):.2f},{sy(b):.2f}' for a,b in zip(x,values))
        pieces += [f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/>',
          f'<text x="{left+i*210}" y="{h-20}" fill="{color}" font-family="sans-serif" font-size="12">{escape(label)}</text>']
    pieces += [f'<text x="{w/2}" y="{h-44}" text-anchor="middle" font-family="sans-serif" font-size="13">{escape(xlabel)}</text>',
      f'<text transform="translate(19,{h/2}) rotate(-90)" text-anchor="middle" font-family="sans-serif" font-size="13">{escape(ylabel)}</text>', '</svg>']
    path.write_text('\n'.join(pieces))


def main():
    out=ROOT/'results';out.mkdir(exist_ok=True)
    columns=['time_s','reference','true_output','measured_output','command','load','actuator_gain']
    baseline=simulate();csv_write(out/'pid_baseline.csv',columns,baseline)
    chart(out/'pid_baseline.svg','Reconstruction: normalized actuator step response',baseline[:,0],[('Reference',baseline[:,1]),('True output',baseline[:,2]),('Command',baseline[:,4])])
    sweep=[]
    for kp in [1.0,1.8,2.6]:
      for ki in [0.6,1.2,1.8]:
        run=simulate(kp=kp,ki=ki,scenario='load_step')
        row={'kp':kp,'ki':ki,'kd':0.22,**metrics(run)};sweep.append(row)
    csv_write(out/'pid_sweep.csv',list(sweep[0]),[list(row.values()) for row in sweep])
    faults={}
    for scenario in ['nominal','load_step','sensor_bias','actuator_loss']:
        run=simulate(scenario=scenario)
        faults[scenario]=metrics(run)
        csv_write(out/f'fault_{scenario}.csv',columns,run)
        chart(out/f'fault_{scenario}.svg',f'Reconstruction: {scenario.replace("_"," ")}',run[:,0],[('Reference',run[:,1]),('True output',run[:,2]),('Measured output',run[:,3])])
    rng=np.random.default_rng(20261005)
    train=rng.uniform([-1.5,-0.35],[1.5,0.35],size=(100,2))
    test=rng.uniform([-1.5,-0.35],[1.5,0.35],size=(150,2))
    train_y=nonlinear_reference(train);truth=nonlinear_reference(test)
    prediction,std=gp_predict(train,train_y,test)
    rmse=float(np.sqrt(np.mean((prediction-truth)**2)))
    max_error=float(np.max(np.abs(prediction-truth)))
    csv_write(out/'gp_train.csv',['command','load','reference_output'],np.column_stack([train,train_y]))
    csv_write(out/'gp_test.csv',['command','load','reference_output','prediction','posterior_std'],np.column_stack([test,truth,prediction,std]))
    grid=np.column_stack([np.linspace(-1.5,1.5,201),np.zeros(201)])
    pred,_=gp_predict(train,train_y,grid)
    chart(out/'gp_slice.svg','Reconstruction: nonlinear equilibrium surrogate',grid[:,0],[('Reference equilibrium',nonlinear_reference(grid)),('GP prediction',pred)],'Normalized command','Normalized equilibrium output')
    motor=run_motor_surrogate(out,gp_predict,csv_write,chart)
    summary={'provenance':'New AI-assisted reconstruction; synthetic model and results, not original project evidence.',
        'pid_baseline':metrics(baseline),'fault_scenarios':faults,
        'gp':{'seed':20261005,'train_points':100,'test_points':150,'test_rmse':rmse,'test_max_absolute_error':max_error},
        'motor_surrogate':motor,
        'model':{'type':'normalized second-order position plant','omega':4,'damping':0.7,'dt_s':0.01,'duration_s':18,'reference_step_s':1,'event_time_s':9,'command_limit':1.5,'derivative_filter_tau_s':0.05}}
    (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir()) if p.is_file() and p.name!='manifest.json'}
    manifest={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),'numpy':np.__version__,
        'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'command':'python src/control_portfolio.py','artifact_sha256':artifacts}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__': main()
