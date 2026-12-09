"""Full run for Paper 2 option 1: 100 simulated patients, 3 s measurement
segments, 50 control ticks, two setpoints, PI vs PI + watchdog."""

import dynamic_closed_loop as d

d.T_SEG = 3.0
d.BURN = 0.5
d.N_PAT = 100
d.STEPS = 50

if __name__ == "__main__":
    d.main()
