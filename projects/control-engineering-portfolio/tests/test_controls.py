import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from control_portfolio import rk4, simulate, metrics, nonlinear_reference, gp_predict
from motor_surrogate import synthetic_motor_map

class ControlsTests(unittest.TestCase):
    def test_zero_input_remains_at_equilibrium(self):
        np.testing.assert_array_equal(rk4(np.zeros(2),0,0,.01),np.zeros(2))

    def test_integrator_matches_analytic_second_order_step(self):
        state=np.zeros(2);dt=.002
        for _ in range(500): state=rk4(state,1,0,dt)
        z=.7;omega=4.;wd=omega*np.sqrt(1-z*z);t=1.
        exact=1-np.exp(-z*omega*t)*(np.cos(wd*t)+z/np.sqrt(1-z*z)*np.sin(wd*t))
        self.assertLess(abs(state[0]-exact),1e-7)

    def test_pid_tracks_reference_and_obeys_actuator_limit(self):
        run=simulate();self.assertTrue(np.isfinite(run).all())
        self.assertLess(abs(metrics(run)['final_mean_tracking_error']),.01)
        self.assertLessEqual(np.max(np.abs(run[:,4])),1.5)

    def test_unsettled_response_has_no_settling_time(self):
        run=simulate(scenario='sensor_bias')
        self.assertIsNone(metrics(run)['settling_time_2pct_s'])
        self.assertGreater(abs(metrics(run)['final_mean_tracking_error']),.05)

    def test_nonlinear_reference_satisfies_equilibrium(self):
        x=np.array([[-1.5,.35],[0,0],[1.5,-.35]])
        y=nonlinear_reference(x)
        np.testing.assert_allclose(y+.25*y**3,x[:,0]-x[:,1],atol=1e-12)

    def test_gp_reproduces_training_values(self):
        rng=np.random.default_rng(5);x=rng.uniform([-1,-.2],[1,.2],(40,2));y=nonlinear_reference(x)
        predicted,std=gp_predict(x,y,x)
        self.assertLess(np.max(abs(predicted-y)),.005)
        self.assertTrue(np.all(std>=0))

    def test_synthetic_motor_map_has_zero_torque_at_zero_q_current(self):
        points=np.array([[-1.0,0.0],[0.0,0.0],[1.0,0.0]])
        outputs=synthetic_motor_map(points)
        np.testing.assert_allclose(outputs[:,0],0.0,atol=1e-12)
        self.assertTrue(np.isfinite(outputs).all())

if __name__=='__main__': unittest.main()
