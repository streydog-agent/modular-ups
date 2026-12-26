#!/usr/bin/python3
"""Use only in a disposable clone to refresh all board outputs and evidence."""
from boards import HERE, write
from crosscheck import review
from drawing import drawings
from export import export_all
from inspect_boards import generate
from pin_review import examine
import stencil_review
import sourcing
from verify import check

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Do not disable Python assertions')
    export_all()
    scenes=generate()
    review(scenes)
    sourcing.build()
    drawings(scenes)
    stencil_review.generate()
    write(HERE/'Stock.csv','board ref candidate pin design_name net library family pin_source stock_name check library_sha256 release',examine())
    check(native=True, record=True)
