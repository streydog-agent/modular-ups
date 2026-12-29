"""Generate direct views of the native occupied assembly for review."""
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent


def render():
    target=HERE/'Review'
    target.mkdir(exist_ok=True)
    for label,side,width,z,angles in [
            ('top','top',2400,'1.46','0,0,0'),
            ('bottom','bottom',2400,'1.46','0,0,0'),
            ('assembly','top',2200,'1.18','324,0,17')]:
        print('Rendering',label,flush=True)
        subprocess.run(['kicad-cli','pcb','render','--quality','high','--side',side,
                        '--width',str(width),'--height','1500','--zoom',z,'--rotate',angles,
                        '--background','opaque','-o',str(target/f'Power-{label}.png'),
                        'Power.kicad_pcb'],cwd=HERE,check=True)


if __name__=='__main__':
    render()
