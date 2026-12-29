"""Compare two saved native copper states at identical coordinates and scale."""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
from PIL import Image, ImageDraw
import layers
from substrate import k,F,B


def compare(before,after,area,zoom,nets,head,before_label,after_label,scenes=(F,B)):
    highlights=nets.split(',')
    frame=60
    pad=12
    w=round((area[2]-area[0])*zoom)
    h=round((area[3]-area[1])*zoom)
    width=pad+len(scenes)*(w+pad)
    image=Image.new('RGB',(width,2*h+3*frame+2*pad),layers.DARK)
    brush=ImageDraw.Draw(image)
    title=layers.font(25,bold=True)
    label=layers.font(22)
    detail=layers.font(18)
    brush.text((pad+5,14),head,font=title,fill='#ffba65')
    brush.text((width-pad,16),f'{zoom} px/mm   |   component-side frame',
               font=detail,fill=layers.CUE,anchor='ra')
    for i,(board,summary) in enumerate(((before,before_label),(after,after_label))):
        y=frame+i*(h+frame+pad)
        for j,lid in enumerate(scenes):
            x=pad+j*(w+pad)
            layer=board.GetLayerName(lid)
            brush.rectangle((x,y,x+w-1,y+frame-1),fill='#263b50')
            brush.text((x+14,y+17),layer,font=label,fill='#ffffff')
            brush.text((x+w-14,y+19),summary,font=detail,fill=layers.CUE,anchor='ra')
            picture=layers.render(board,lid,zoom,area,highlight=highlights)
            image.paste(picture,(x,y+frame))
    return image


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('first',type=Path)
    ap.add_argument('revision',type=Path)
    ap.add_argument('destination',type=Path)
    ap.add_argument('--third',action='store_true',help='Second refinement, SPI and WD_KICK')
    a=ap.parse_args()
    first=k.LoadBoard(str(a.first.resolve()))
    revision=k.LoadBoard(str(a.revision.resolve()))
    if a.third:
        spi=compare(first,revision,(66,24,99,52),30,'SCLK_P,STATUS_P,DIN_P,CS_N_P',
                    'Processor to FPGA   /   four SPI paths',
                    '01   First connected','03   Dedicated fanout and taps')
        spi.save(a.destination/'SPI-detail.png')
        watchdog=compare(first,revision,(91,43,115,57),50,'WD_KICK',
                         'Watchdog   /   approach to U1802',
                         '01   First connected','03   Continuous diagonal',(B,))
        watchdog.save(a.destination/'Watchdog-detail.png')
        return
    figure=compare(first,revision,(44,8,69,29),32,'CLK_FB',
                   'Clock feedback   /   TP1941 to U1807',
                   '01   First connected','02   Changed TP1941 approach')
    figure.save(a.destination/'Clock-detail.png')


if __name__=='__main__':
    main()
