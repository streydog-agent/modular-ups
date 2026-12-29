"""3.3 V fan-out. Separate supply takeoffs for the two floating drivers."""
from board import *


def install(d):
    n='V3V3'
    d.via(n,79.8,8.85)
    d.track(n,F,.38,'C305.1',(79.8,8.85))
    # Left branch to U90137. Continue down the input side behind the
    # battery copper to the two voltage buffers, clear of the shunts.
    d.track(n,B,.32,(79.8,8.85),(76.9,5.95),(16.5,5.95),(1.25,21.20),
            (1.25,22.6),(2.10,23.45),(3.,23.45))
    d.track(n,B,.30,(37.2,5.95),(37.2,14.65),(33.6,18.25),(33.6,26.8),(31.,29.4),(31.,50.),
            (33.55,52.55),(33.55,55.45))
    d.track(n,B,.30,'C311.1',(34.65,58.),(33.45,59.2),(33.45,66.4))
    d.track(n,B,.2,(33.45,66.4),(34.,66.95),(34.,68.7),(35.,69.7))
    d.via(n,35.,69.7)
    d.track(n,F,.26,(35.,69.7),(35.,76.4))
    d.via(n,35.,76.4)
    d.track(n,B,.3,(35.,76.4),(35.,94.75))
    # Right branch to the high-voltage divider. No supply wire crosses
    # the controller, either bridge or either leg's Kelvin pickup.
    d.track(n,B,.30,(79.8,8.85),(79.8,11.5),(90.60,22.30),(92.30,22.30),
            (95.2,25.2),(95.2,26.1),(96.05,26.95))
    d.track(n,B,.25,'R8206.1',(85.6,39.575),(85.6,35.1),(90.45,30.25),
            (94.1,30.25),(96.15,28.20),'C312.1')
    d.track(n,B,.30,'C312.1',(97.90,26.95),(100.2,29.25),(120.0,29.25),(121.5,30.75),
            (121.5,70.))
    d.via(n,121.5,70.)
    d.track(n,I2,.30,(121.5,70.),(121.5,86.),(123.5,88.),(148.7,88.),(155.2,81.5))
    d.track(n,I2,.30,(121.5,83.60),(117.6,83.60))
    d.via(n,117.6,83.60)
    d.track(n,B,.30,(117.6,83.60),(117.6,84.55))
    d.via(n,155.2,81.5)
    d.track(n,B,.3,(155.2,81.5),(156.2,82.5))
