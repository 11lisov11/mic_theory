import numpy as np
import pytest
from scipy.optimize import linprog
from control.series_diagnosis import Sample, choose, pairs, interval, decide
from tools.mic_impedance import fit
from tools.mic_observer_audit import AuditBank, Meter, sim
from control.current_only_induction_ekf import ObserverMotor
from control.current_fault_bank import derivative

M = ObserverMotor(8., 20., .485, .484, .482, .00008, .00012, 1)


def test_exact_projection_against_linear_program():
    rng = np.random.default_rng(313)
    for _ in range(16):
        t = np.arange(10)*.005
        x = rng.uniform(-2,2,10)
        cells = [(1, 1 if i%2 else -1) for i in range(10)]
        obs = [Sample(t[i], x[i], cells[i]) for i in range(10)]
        cand = pairs(obs, .02, 1.2)
        y = .36*x + rng.uniform(-.02,.02,10) + np.array([c[1] for c in cells])
        lo, hi = interval(cand, y)
        # Fit slope and ten unrestricted offsets with only adjacent drift bounds.
        a = np.c_[x, np.eye(10)]
        d = np.c_[np.zeros(8), np.eye(10)[2:]-np.eye(10)[:-2]]
        mat = np.vstack((a,-a,d,-d))
        rhs = np.r_[y+.02, .02-y, np.full(16,.012)]
        for direction, value in ((1,lo),(-1,hi)):
            r = linprog(np.r_[direction,np.zeros(10)], A_ub=mat, b_ub=rhs,
                        bounds=(None,None), method="highs")
            assert r.success and abs(r.x[0]-value)<1e-8
        assert lo <= .36 <= hi


def test_no_cross_polarity_and_no_excitation():
    c = pairs([Sample(0,1,(1,1)), Sample(1,-1,(-1,-1)), Sample(2,1,(1,1))], .01,0)
    assert len(c)==1
    assert decide(interval(c,[0,2,0]),.4)=="uncertain"
    assert decide(interval(c,[0,2,.1]),.4)=="inconsistent"
    assert decide(interval([],[]),.4)=="uncertain"


def test_boundary_touch_and_opposite_current_order():
    c = pairs([Sample(0,2,(1,-1)), Sample(1,1,(1,-1))],.05,0)
    assert decide(interval(c,[0,-.1]),.2)=="uncertain"
    assert decide(interval(c,[0,-.2]),.2)=="inverter"
    assert decide(interval(c,[0,.03]),.2)=="motor"
    assert decide(interval(c,[0,.03]),.2,.15)=="uncertain"
    assert decide(interval(c,[0,-.4]),.2)=="inconsistent"
    with pytest.raises(ValueError):
        interval(c,[0,float("nan")])


def test_selection_trades_time_for_span():
    p=pairs([Sample(t,x,(1,-1)) for t,x in [(0,1),(.01,1.9),(1,2)]], .01,1.)
    assert choose(p,"radius")[0].j==1
    assert choose(p,"span")[0].j==2
    with pytest.raises(ValueError):
        pairs([Sample(0,1,(1,1))]*2,.01,0)


def test_impedance_and_missing_information():
    f=np.array([1.,3.,7.,13.,21.,37.])
    s=2j*np.pi*f
    assert fit(f,8.+.03*s,.02)["label"]=="ambiguous_RL"
    found=fit(f,8.+.03*s+.3*s/(1+.04*s),.02)
    assert found["tau_s"]==.04 and abs(found["rs_total_ohm"]-8)<1e-8
    with pytest.raises(ValueError):
        fit(f[:3],s[:3],.02)


def test_resistive_columns_and_null_direction():
    x=np.zeros((8,13))
    x[7,:2]=[.61,-.27]
    x[7,6],x[7,12]=.2,-.1
    u=np.array([12.,5.])
    _, jac=derivative(x,u,M)
    for k in (6,12):
        dx=np.zeros_like(x)
        dx[7,k]=1e-6
        fd=(derivative(x+dx,u,M)[0]-derivative(x-dx,u,M)[0])/(2e-6)
        np.testing.assert_allclose(fd[7],jac[7,:,k],rtol=2e-7,atol=1e-7)
    np.testing.assert_allclose(jac[7,:,6]*np.exp(-.2),jac[7,:,12]*np.exp(.1),atol=1e-9)
    old, new = AuditBank(M,False), AuditBank(M,True)
    assert old.p[7,6,6]+old.p[7,12,12]==new.p[7,6,6]
    assert not new.p[7,12].any()
    assert not new.q[7,12]


def test_simpson_per_line_with_unbalanced_interval():
    m=Meter(M)
    for _ in range(20):
        m.step(np.array([11.,0.]), 0., 2e-6)
    np.testing.assert_allclose(m.squares*M.rs, m.copper*np.array([4.,1.,1.])/6, rtol=1e-7)


def test_flux_coordinate_consistency_and_power_balance():
    # Independent voltage/flux and power identities sampled off the controller trajectory.
    rng=np.random.default_rng(29)
    obj=sim.SwitchedInduction(M)
    for _ in range(80):
        x=rng.normal(size=8)
        x[2:4]*=.15
        x[4]*=100
        u=rng.normal(size=2)*30
        load=rng.uniform(-.5,.5)
        dx=obj.derivative(x,u,load,False,2e-6)
        i=x[:2]
        ir=(x[2:4]-M.lm*i)/M.lr
        dir_=(dx[2:4]-M.lm*dx[:2])/M.lr
        dpsi=M.ls*dx[:2]+M.lm*dir_
        np.testing.assert_allclose(dpsi,u-M.rs*i,atol=1e-9)
        w=x[4]
        loss=1.5*(M.rs*(i@i)+M.rr*(ir@ir))+M.friction*w*w
        store=1.5*(i@dpsi+ir@dx[2:4])+M.inertia*w*dx[4]
        assert abs(1.5*(u@i)-loss-load*w-store)<1e-8


def test_equal_work_and_feasibility():
    from tools.mic_equal_work import grid, MOTOR
    for cap in (None,MOTOR["psi_sat"]):
        r = list(grid(cap))
        assert len(r)==360
        for i in range(0,len(r),5):
            fixed,three,robust,ideal,naive = r[i:i+5]
            assert robust["feasible"] and ideal["feasible"]
            assert not robust["stator_over"] and not ideal["stator_over"]
            assert len({s["work_j"] for s in r[i:i+5] if s["feasible"]})==1
            assert ideal["losses_j"]<=robust["losses_j"]+1e-10
            for s in (fixed,three):
                if s["feasible"]:
                    assert robust["losses_j"]<=s["losses_j"]+1e-10
            if cap:
                assert robust["psi_wb"]<=cap+1e-12


def test_signed_skew():
    from research.current_basis.bench import stand
    for skew in (2,-2):
        assert stand.simulate(skew=skew,bus="shared",duration=.01)["rms0"]>0
        assert stand.simulate(skew=skew,bus="floating",duration=.01)["rms0"]==0
    with pytest.raises(ValueError):
        stand.simulate(skew=-51,bus="shared",duration=.01)


def test_default_bank_never_splits_identical_columns():
    b=sim.CurrentFaultBank(M)
    assert b.series_mode=="effective"
    for _ in range(40):
        b.predict([2.,.3], 98e-6)
        b.begin_aperture()
        b.predict([2.,.3],2e-6,aperture_active=True)
        b.correct_aperture(np.array([.02,-.03]),np.eye(2)*.001,score=True)
        assert b.x[7,12]==0 and not b.p[7,12].any()
    b.samples=220
    b.weights[:]=0.
    b.weights[7]=1.
    b.nis[7]=0.
    assert b.decision()["label"]=="uncertain"
    with pytest.raises(ValueError):
        sim.CurrentFaultBank(M,series_mode="invalid")


def test_equal_hypotheses_at_minimax_boundary():
    obs = [Sample(i*.02,v,(1,1)) for i,v in enumerate([.1,.7,.32,.1])]
    p=pairs(obs,.02,1.2)
    change=2*choose(p,"radius")[0].radius
    v=[change*s.current/2 for s in obs]
    assert decide(interval(p,v),change)=="uncertain"
    assert decide(interval(p,[0.]*len(obs)),change+.01)=="motor"


def test_registered_comparison_has_expected_denominators():
    import csv
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]/"research/mic_validation"
    with (root/"classifications.csv").open() as f:
        rows=list(csv.DictReader(f))
    for row in rows:
        assert sum(int(row[k]) for k in ("wrong","correct","uncertain","inconsistent"))==int(row["n"])
    for delta in (".2",".6","1.2"):
        sample={t["method"]:t for t in rows if float(t["delta_ohm"])==float(delta)
                and t["hidden_proportional_error"]=="0"}
        assert sample["radius"]["guaranteed"]==sample["all"]["guaranteed"]
        assert all(int(t["wrong"])==0 for t in sample.values())
