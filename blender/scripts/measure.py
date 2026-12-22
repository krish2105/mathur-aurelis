"""Print the real size of each study: blender -b --python measure.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np
from aurelis.car import Car
for n in ('executive', 'futuristic', 'timeless'):
    P = Car(n).c.A['P']
    print('DIM %s length %.0f width %.0f height %.0f mm' % (n, 1e3 * np.ptp(P[:, 0]), 2e3 * P[:, 1].max(), 1e3 * P[:, 2].max()))
